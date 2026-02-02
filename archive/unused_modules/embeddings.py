"""Optional embeddings-based classification using sentence-transformers."""

import logging
from typing import List, Tuple, Optional, Dict
import numpy as np

logger = logging.getLogger(__name__)

# Try to import sentence-transformers (optional dependency)
try:
    from sentence_transformers import SentenceTransformer
    EMBEDDINGS_AVAILABLE = True
except ImportError:
    EMBEDDINGS_AVAILABLE = False
    logger.warning("sentence-transformers not available. Embeddings classification disabled.")


class EmbeddingsClassifier:
    """Semantic classification using sentence embeddings."""
    
    def __init__(self, model_name: str = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2",
                 subjects_config: Dict[str, List[str]] = None):
        """Initialize embeddings classifier.
        
        Args:
            model_name: Name of sentence-transformers model
            subjects_config: Dict mapping subject names to example keywords/phrases
        """
        if not EMBEDDINGS_AVAILABLE:
            raise ImportError("sentence-transformers is not installed")
        
        self.model_name = model_name
        self.model: Optional[SentenceTransformer] = None
        self.subjects = subjects_config or {}
        self.subject_embeddings = {}
        
    def load_model(self, cache_dir: str = None):
        """Load the sentence-transformers model.
        
        Args:
            cache_dir: Directory to cache the model
        """
        try:
            logger.info(f"Loading embeddings model: {self.model_name}")
            self.model = SentenceTransformer(
                self.model_name,
                cache_folder=cache_dir
            )
            logger.info("Embeddings model loaded successfully")
            
            # Generate subject embeddings
            self._generate_subject_embeddings()
        
        except Exception as e:
            logger.error(f"Error loading embeddings model: {e}")
            raise
    
    def _generate_subject_embeddings(self):
        """Generate embeddings for subject templates."""
        if not self.model or not self.subjects:
            return
        
        for subject, keywords in self.subjects.items():
            if not keywords:
                continue
            
            # Create subject description
            subject_text = f"{subject}: " + ", ".join(keywords)
            
            # Generate embedding
            embedding = self.model.encode(subject_text, convert_to_tensor=False)
            self.subject_embeddings[subject] = embedding
        
        logger.info(f"Generated embeddings for {len(self.subject_embeddings)} subjects")
    
    def classify(self, text: str, top_n: int = 1) -> List[Tuple[str, float]]:
        """Classify text using semantic similarity.
        
        Args:
            text: Text to classify
            top_n: Number of top matches to return
            
        Returns:
            List of (subject, confidence) tuples
        """
        if not self.model:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        
        if not text or not self.subject_embeddings:
            return [("متنوع", 0.0)]
        
        try:
            # Generate embedding for text
            text_embedding = self.model.encode(text[:1000], convert_to_tensor=False)
            
            # Calculate cosine similarity with each subject
            similarities = {}
            for subject, subject_embedding in self.subject_embeddings.items():
                # Cosine similarity
                similarity = np.dot(text_embedding, subject_embedding) / (
                    np.linalg.norm(text_embedding) * np.linalg.norm(subject_embedding)
                )
                similarities[subject] = float(similarity)
            
            # Sort by similarity
            sorted_subjects = sorted(
                similarities.items(),
                key=lambda x: x[1],
                reverse=True
            )
            
            return sorted_subjects[:top_n]
        
        except Exception as e:
            logger.error(f"Error in embeddings classification: {e}")
            return [("متنوع", 0.0)]
    
    def get_embedding(self, text: str) -> np.ndarray:
        """Get embedding vector for text.
        
        Args:
            text: Input text
            
        Returns:
            Embedding vector
        """
        if not self.model:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        
        return self.model.encode(text, convert_to_tensor=False)


class HybridClassifier:
    """Hybrid classifier combining TF-IDF and embeddings."""
    
    def __init__(self, tfidf_classifier, embeddings_classifier: Optional[EmbeddingsClassifier] = None):
        """Initialize hybrid classifier.
        
        Args:
            tfidf_classifier: TfidfClassifier instance
            embeddings_classifier: Optional EmbeddingsClassifier instance
        """
        self.tfidf_classifier = tfidf_classifier
        self.embeddings_classifier = embeddings_classifier
        self.use_embeddings = embeddings_classifier is not None
    
    def classify(self, text: str) -> Dict[str, any]:
        """Classify using hybrid approach.
        
        Args:
            text: Text to classify
            
        Returns:
            Dictionary with classification results
        """
        # Always get TF-IDF result (fast)
        tfidf_result = self.tfidf_classifier.hybrid_classify(text)
        
        # If TF-IDF confidence is high enough, skip embeddings
        if tfidf_result['confidence'] >= 0.7:
            return tfidf_result
        
        # If embeddings available and confidence is low, use embeddings
        if self.use_embeddings and tfidf_result['confidence'] < 0.6:
            try:
                embeddings_results = self.embeddings_classifier.classify(text, top_n=1)
                if embeddings_results:
                    emb_subject, emb_conf = embeddings_results[0]
                    
                    # Combine results
                    if emb_conf > tfidf_result['confidence']:
                        return {
                            'subject': emb_subject,
                            'confidence': emb_conf,
                            'method': 'embeddings',
                            'tfidf_fallback': tfidf_result
                        }
            except Exception as e:
                logger.error(f"Error in embeddings classification: {e}")
        
        return tfidf_result


def create_hybrid_classifier(config_path: str = None, 
                            use_embeddings: bool = False,
                            cache_dir: str = None):
    """Factory function to create a hybrid classifier.
    
    Args:
        config_path: Path to config file
        use_embeddings: Whether to use embeddings (requires model download)
        cache_dir: Directory to cache models
        
    Returns:
        HybridClassifier instance
    """
    from .tfidf_classifier import create_classifier, load_subjects_from_config
    
    # Create TF-IDF classifier
    tfidf_classifier = create_classifier(config_path)
    
    # Optionally create embeddings classifier
    embeddings_classifier = None
    if use_embeddings and EMBEDDINGS_AVAILABLE:
        try:
            subjects = load_subjects_from_config(config_path)
            embeddings_classifier = EmbeddingsClassifier(subjects_config=subjects)
            embeddings_classifier.load_model(cache_dir)
        except Exception as e:
            logger.warning(f"Failed to load embeddings classifier: {e}")
    
    return HybridClassifier(tfidf_classifier, embeddings_classifier)
