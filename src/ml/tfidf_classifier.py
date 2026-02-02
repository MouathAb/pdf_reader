"""TF-IDF based classification for Arabic PDFs."""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from typing import List, Dict, Tuple
import logging
import json
from pathlib import Path

from .arabic_processor import ArabicTextProcessor

logger = logging.getLogger(__name__)


class TfidfClassifier:
    """TF-IDF based document classifier for Arabic text."""
    
    def __init__(self, subjects_config: Dict[str, List[str]], 
                 min_confidence: float = 0.3):
        """Initialize TF-IDF classifier.
        
        Args:
            subjects_config: Dict mapping subject names to keyword lists
            min_confidence: Minimum confidence threshold
        """
        self.subjects = subjects_config
        self.min_confidence = min_confidence
        self.arabic_processor = ArabicTextProcessor()
        self.vectorizer = None
        self.subject_vectors = {}
        
        # Build subject templates
        self._build_subject_templates()
    
    def _build_subject_templates(self):
        """Build TF-IDF vectors for each subject based on keywords."""
        # Create expanded templates by repeating keywords
        templates = {}
        for subject, keywords in self.subjects.items():
            if not keywords:
                # Empty keywords list (for "other" category)
                templates[subject] = ""
                continue
            
            # Expand keywords to create a representative document
            # Repeat each keyword multiple times to emphasize importance
            expanded = ' '.join(keywords) * 5
            templates[subject] = expanded
        
        # Remove empty templates
        valid_templates = {k: v for k, v in templates.items() if v}
        
        if not valid_templates:
            logger.warning("No valid subject templates found")
            return
        
        # Create TF-IDF vectorizer
        self.vectorizer = TfidfVectorizer(
            max_features=1000,
            ngram_range=(1, 2),  # Unigrams and bigrams
            min_df=1,
            max_df=0.9,
            sublinear_tf=True  # Use log scaling
        )
        
        # Fit vectorizer on all templates
        subject_names = list(valid_templates.keys())
        subject_texts = [valid_templates[name] for name in subject_names]
        
        try:
            # Fit and transform
            vectors = self.vectorizer.fit_transform(subject_texts)
            
            # Store vectors
            for i, subject_name in enumerate(subject_names):
                self.subject_vectors[subject_name] = vectors[i]
            
            logger.info(f"Built TF-IDF templates for {len(subject_names)} subjects")
        
        except Exception as e:
            logger.error(f"Error building subject templates: {e}")
    
    def classify(self, text: str) -> Tuple[str, float]:
        """Classify text into a subject category.
        
        Args:
            text: Text to classify
            
        Returns:
            Tuple of (subject_name, confidence_score)
        """
        if not text or not self.subject_vectors:
            return ("متنوع", 0.0)  # Default to "miscellaneous"
        
        try:
            # Preprocess text
            processed_text = self.arabic_processor.preprocess(text)
            
            if not processed_text:
                return ("متنوع", 0.0)
            
            # Transform text to TF-IDF vector
            text_vector = self.vectorizer.transform([processed_text])
            
            # Calculate similarity with each subject
            similarities = {}
            for subject_name, subject_vector in self.subject_vectors.items():
                similarity = cosine_similarity(text_vector, subject_vector)[0][0]
                similarities[subject_name] = similarity
            
            # Get best match
            best_subject = max(similarities, key=similarities.get)
            best_confidence = similarities[best_subject]
            
            # Check minimum confidence
            if best_confidence < self.min_confidence:
                return ("متنوع", best_confidence)
            
            return (best_subject, best_confidence)
        
        except Exception as e:
            logger.error(f"Error classifying text: {e}")
            return ("متنوع", 0.0)
    
    def classify_with_scores(self, text: str, top_n: int = 3) -> List[Tuple[str, float]]:
        """Classify text and return top N matches with scores.
        
        Args:
            text: Text to classify
            top_n: Number of top matches to return
            
        Returns:
            List of (subject_name, confidence_score) tuples
        """
        if not text or not self.subject_vectors:
            return [("متنوع", 0.0)]
        
        try:
            # Preprocess text
            processed_text = self.arabic_processor.preprocess(text)
            
            if not processed_text:
                return [("متنوع", 0.0)]
            
            # Transform text to TF-IDF vector
            text_vector = self.vectorizer.transform([processed_text])
            
            # Calculate similarity with each subject
            similarities = {}
            for subject_name, subject_vector in self.subject_vectors.items():
                similarity = cosine_similarity(text_vector, subject_vector)[0][0]
                similarities[subject_name] = similarity
            
            # Sort by similarity
            sorted_subjects = sorted(
                similarities.items(), 
                key=lambda x: x[1], 
                reverse=True
            )
            
            return sorted_subjects[:top_n]
        
        except Exception as e:
            logger.error(f"Error classifying text: {e}")
            return [("متنوع", 0.0)]
    
    def classify_by_keywords(self, text: str) -> Tuple[str, float, Dict[str, int]]:
        """Classify by simple keyword matching (faster, more interpretable).
        
        Args:
            text: Text to classify
            
        Returns:
            Tuple of (subject, confidence, keyword_matches)
        """
        text_lower = text.lower()
        
        # Count keyword matches for each subject
        matches = {}
        for subject, keywords in self.subjects.items():
            count = 0
            matched_keywords = {}
            
            for keyword in keywords:
                keyword_lower = keyword.lower()
                occurrences = text_lower.count(keyword_lower)
                if occurrences > 0:
                    matched_keywords[keyword] = occurrences
                    count += occurrences
            
            if count > 0:
                matches[subject] = {
                    'count': count,
                    'keywords': matched_keywords
                }
        
        if not matches:
            return ("متنوع", 0.0, {})
        
        # Find subject with most matches
        best_subject = max(matches, key=lambda k: matches[k]['count'])
        total_words = len(text.split())
        
        # Calculate confidence (normalized by text length)
        confidence = min(1.0, matches[best_subject]['count'] / (total_words * 0.1))
        
        return (best_subject, confidence, matches[best_subject]['keywords'])
    
    def hybrid_classify(self, text: str) -> Dict[str, any]:
        """Hybrid classification combining TF-IDF and keyword matching.
        
        Args:
            text: Text to classify
            
        Returns:
            Dictionary with classification results
        """
        # Get TF-IDF classification
        tfidf_subject, tfidf_conf = self.classify(text)
        
        # Get keyword-based classification
        keyword_subject, keyword_conf, matched_keywords = self.classify_by_keywords(text)
        
        # Combine results (weighted average)
        if tfidf_subject == keyword_subject:
            # Agreement - boost confidence
            final_confidence = min(1.0, (tfidf_conf * 0.6 + keyword_conf * 0.4) * 1.2)
            final_subject = tfidf_subject
        else:
            # Disagreement - use higher confidence
            if tfidf_conf > keyword_conf:
                final_subject = tfidf_subject
                final_confidence = tfidf_conf * 0.9  # Slight penalty
            else:
                final_subject = keyword_subject
                final_confidence = keyword_conf * 0.9
        
        return {
            'subject': final_subject,
            'confidence': final_confidence,
            'method': 'hybrid',
            'tfidf_result': (tfidf_subject, tfidf_conf),
            'keyword_result': (keyword_subject, keyword_conf),
            'matched_keywords': matched_keywords
        }


def load_subjects_from_config(config_path: str = None) -> Dict[str, List[str]]:
    """Load subject definitions from config file.
    
    Args:
        config_path: Path to subjects config file
        
    Returns:
        Dictionary mapping subjects to keywords
    """
    if config_path is None:
        # Use default subjects from config.yaml
        config_path = Path(__file__).parent.parent.parent / "config.yaml"
    
    try:
        import yaml
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        subjects = {}
        for subject_config in config.get('classification', {}).get('subjects', []):
            name = subject_config.get('name')
            keywords = subject_config.get('keywords', [])
            if name:
                subjects[name] = keywords
        
        return subjects
    
    except Exception as e:
        logger.error(f"Error loading subjects config: {e}")
        # Return default subjects
        return {
            "دين": ["قرآن", "حديث", "فقه"],
            "علوم": ["علم", "بحث", "دراسة"],
            "متنوع": []
        }


def create_classifier(config_path: str = None) -> TfidfClassifier:
    """Factory function to create TfidfClassifier.
    
    Args:
        config_path: Path to config file
        
    Returns:
        TfidfClassifier instance
    """
    subjects = load_subjects_from_config(config_path)
    return TfidfClassifier(subjects)
