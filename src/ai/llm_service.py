"""Local LLM service for PDF summarization using llama.cpp."""

import logging
from pathlib import Path
from typing import Optional, Dict, Any, Callable
import hashlib
from datetime import datetime

try:
    from llama_cpp import Llama
    LLAMA_AVAILABLE = True
except ImportError:
    LLAMA_AVAILABLE = False
    logging.warning("llama-cpp-python not installed. LLM features will be disabled.")

logger = logging.getLogger(__name__)


class LLMService:
    """Service for local LLM-based PDF summarization."""
    
    # Model configurations
    MODELS = {
        'tinyllama': 'tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf',
        'llama32-1b': 'Llama-3.2-1B-Instruct-Q4_K_M.gguf',
        'llama32-3b': 'Llama-3.2-3B-Instruct-Q4_K_M.gguf',
        'jais-7b': 'Jais-Inception-7b-V0.2.Q2_K.gguf',
    }
    
    def __init__(self, model_path: Optional[str] = None, cache_dir: Optional[str] = None):
        """Initialize LLM service.
        
        Args:
            model_path: Path to GGUF model file
            cache_dir: Directory for model cache
        """
        self.model_path = model_path
        self.cache_dir = cache_dir or Path.home() / '.pdf_reader' / 'models'
        self.model: Optional[Llama] = None
        self.is_loaded = False
        self.current_model_id = None
        
        if not LLAMA_AVAILABLE:
            logger.warning("llama-cpp-python not available")
            return
        
        # Create cache directory
        Path(self.cache_dir).mkdir(parents=True, exist_ok=True)
    
    def get_selected_model_path(self) -> Optional[str]:
        """Get the path to the currently selected model from config.
        
        Returns:
            Path to model file or None
        """
        config_file = Path(self.cache_dir) / 'current_model.txt'
        
        # Check config file
        if config_file.exists():
            model_id = config_file.read_text().strip()
            if model_id in self.MODELS:
                model_path = Path(self.cache_dir) / self.MODELS[model_id]
                if model_path.exists():
                    self.current_model_id = model_id
                    return str(model_path)
        
        # Fallback: look for any available model (prefer Llama-3.2)
        model_files = list(Path(self.cache_dir).glob('*.gguf'))
        if model_files:
            # Prioritize Llama-3.2 models
            llama32_models = [f for f in model_files if 'Llama-3.2' in f.name or 'llama-3.2' in f.name.lower()]
            if llama32_models:
                return str(llama32_models[0])
            return str(model_files[0])
        
        return None
    
    def load_model(self, progress_callback: Optional[Callable[[str], None]] = None) -> bool:
        """Load the LLM model.
        
        Args:
            progress_callback: Optional callback for progress updates
            
        Returns:
            True if model loaded successfully
        """
        if not LLAMA_AVAILABLE:
            return False
        
        if self.is_loaded:
            return True
        
        try:
            if progress_callback:
                progress_callback("جاري تحميل نموذج الذكاء الاصطناعي...")
            
            # Look for model file
            if not self.model_path or not Path(self.model_path).exists():
                self.model_path = self.get_selected_model_path()
                
                if not self.model_path:
                    logger.error("No GGUF model found. Please download a model.")
                    if progress_callback:
                        progress_callback("لم يتم العثور على نموذج الذكاء الاصطناعي")
                    return False
                
                logger.info(f"Using model: {self.model_path}")
            
            if progress_callback:
                progress_callback("تحميل النموذج...")
            
            # Load model with optimized settings for summarization
            self.model = Llama(
                model_path=self.model_path,
                n_ctx=4096,  # Context window (increased for better quality)
                n_threads=4,  # CPU threads
                n_batch=512,  # Batch size
                verbose=False
            )
            
            self.is_loaded = True
            logger.info("LLM model loaded successfully")
            
            if progress_callback:
                progress_callback("تم تحميل النموذج بنجاح")
            
            return True
        
        except Exception as e:
            logger.error(f"Failed to load LLM model: {e}")
            if progress_callback:
                progress_callback(f"خطأ في تحميل النموذج: {str(e)}")
            return False
    
    def unload_model(self):
        """Unload the model to free memory."""
        if self.model:
            del self.model
            self.model = None
            self.is_loaded = False
            self.current_model_id = None
            logger.info("LLM model unloaded")
    
    def reload_model(self, progress_callback: Optional[Callable[[str], None]] = None) -> bool:
        """Reload the model (useful after model selection change).
        
        Args:
            progress_callback: Optional callback for progress updates
            
        Returns:
            True if model loaded successfully
        """
        self.unload_model()
        self.model_path = None  # Force reload from config
        return self.load_model(progress_callback)
    
    def chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 100) -> list[str]:
        """Split text into overlapping chunks.
        
        Args:
            text: Input text
            chunk_size: Target size of each chunk in characters
            overlap: Overlap between chunks
            
        Returns:
            List of text chunks
        """
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence endings near the chunk boundary
                for i in range(end, max(start + chunk_size - 200, start), -1):
                    if text[i] in '.!?؟':
                        end = i + 1
                        break
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - overlap
        
        return chunks
    
    def summarize_chunk(self, text: str, max_length: int = 150) -> str:
        """Summarize a single text chunk.
        
        Args:
            text: Text to summarize
            max_length: Maximum summary length in words
            
        Returns:
            Summary text
        """
        if not self.is_loaded or not self.model:
            return ""
        
        try:
            # Create prompt for summarization in Arabic with Llama 3.2 format (no begin_of_text as it's auto-added)
            prompt = f"""<|start_header_id|>user<|end_header_id|>

لخص هذا النص بالعربية بشكل واضح ومختصر:

{text[:2000]}

الملخص:<|eot_id|><|start_header_id|>assistant<|end_header_id|>

"""
            
            # Generate summary
            response = self.model(
                prompt,
                max_tokens=200,
                temperature=0.3,
                top_p=0.9,
                repeat_penalty=1.1,
                stop=["<|eot_id|>", "<|end_of_text|>"],
                echo=False
            )
            
            summary = response['choices'][0]['text'].strip()
            return summary
        
        except Exception as e:
            logger.error(f"Error summarizing chunk: {e}")
            return ""
    
    def generate_summary(
        self,
        text: str,
        progress_callback: Optional[Callable[[int, str], None]] = None
    ) -> Dict[str, Any]:
        """Generate comprehensive summary of document.
        
        Args:
            text: Document text
            progress_callback: Optional callback(progress_percent, status_message)
            
        Returns:
            Dictionary with summary components
        """
        if not self.is_loaded:
            if not self.load_model(
                lambda msg: progress_callback(0, msg) if progress_callback else None
            ):
                return self._get_error_summary()
        
        try:
            if progress_callback:
                progress_callback(10, "تحليل المستند...")
            
            # Generate in Arabic
            language = 'ar'
            
            # For short documents, summarize directly
            if len(text) < 3000:
                if progress_callback:
                    progress_callback(50, "إنشاء الملخص...")
                
                summary_text = self._generate_direct_summary(text, language)
                key_points = self._extract_key_points(summary_text, language)
                
                if progress_callback:
                    progress_callback(100, "اكتمل!")
                
                return {
                    'overview': summary_text,
                    'key_points': key_points,
                    'language': language,
                    'document_type': self._detect_document_type(text),
                    'generated_at': datetime.now().isoformat()
                }
            
            # For long documents, use map-reduce approach
            if progress_callback:
                progress_callback(20, "تقسيم المستند...")
            
            chunks = self.chunk_text(text, chunk_size=2000, overlap=200)
            chunk_summaries = []
            
            # Summarize each chunk
            for i, chunk in enumerate(chunks[:10]):  # Limit to first 10 chunks
                if progress_callback:
                    progress = 20 + int((i / min(len(chunks), 10)) * 60)
                    progress_callback(progress, f"معالجة الجزء {i+1}/{min(len(chunks), 10)}...")
                
                chunk_summary = self.summarize_chunk(chunk)
                if chunk_summary:
                    chunk_summaries.append(chunk_summary)
            
            # Combine chunk summaries
            if progress_callback:
                progress_callback(85, "دمج الملخصات...")
            
            combined_text = " ".join(chunk_summaries)
            final_summary = self._generate_direct_summary(combined_text, 'ar')
            key_points = self._extract_key_points(final_summary, 'ar')
            
            if progress_callback:
                progress_callback(100, "اكتمل!")
            
            return {
                'overview': final_summary,
                'key_points': key_points,
                'language': language,
                'document_type': self._detect_document_type(text),
                'chunks_processed': len(chunk_summaries),
                'generated_at': datetime.now().isoformat()
            }
        
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return self._get_error_summary()
    
    def _generate_direct_summary(self, text: str, language: str) -> str:
        """Generate direct summary for short text."""
        if not self.model:
            return ""
        
        # Generate summary in Arabic with Llama 3.2 format (no begin_of_text as it's auto-added)
        prompt = f"""<|start_header_id|>user<|end_header_id|>

لخص النص التالي بالعربية في 3-5 جمل واضحة:

{text[:2000]}

الملخص:<|eot_id|><|start_header_id|>assistant<|end_header_id|>

"""
        
        try:
            response = self.model(
                prompt,
                max_tokens=250,
                temperature=0.3,
                top_p=0.9,
                repeat_penalty=1.1,
                stop=["<|eot_id|>", "<|end_of_text|>"],
                echo=False
            )
            
            return response['choices'][0]['text'].strip()
        except Exception as e:
            logger.error(f"Error in direct summary: {e}")
            return ""
    
    def _extract_key_points(self, summary: str, language: str) -> list[str]:
        """Extract key points from summary."""
        if not self.model:
            return []
        
        # First try to extract points already in the summary
        import re
        points = []
        
        # Look for numbered or bulleted lists in the summary
        lines = summary.split('\n')
        for line in lines:
            line = line.strip()
            # Match patterns like "1.", "•", "*", "-" at start
            if re.match(r'^[\d]+[\.\)]\s+', line) or line.startswith(('•', '*', '-', '–')):
                # Remove the bullet/number
                clean_line = re.sub(r'^[\d]+[\.\)]\s+|^[•\*\-–]\s+', '', line).strip()
                # Remove markdown bold markers
                clean_line = re.sub(r'\*\*(.*?)\*\*', r'\1', clean_line)
                # Remove colons at the end of headers
                clean_line = re.sub(r':\s*$', '', clean_line)
                if clean_line and len(clean_line) > 15:
                    points.append(clean_line)
        
        # If we found points in the summary, return them
        if len(points) >= 3:
            return points[:3]
        
        # Otherwise, ask the model to extract key points
        prompt = f"""<|start_header_id|>user<|end_header_id|>

استخرج 3 نقاط رئيسية من هذا الملخص بالعربية. اكتب كل نقطة في سطر جديد تبدأ بـ •

{summary[:800]}

النقاط الرئيسية:<|eot_id|><|start_header_id|>assistant<|end_header_id|>

"""
        
        try:
            response = self.model(
                prompt,
                max_tokens=200,
                temperature=0.3,
                repeat_penalty=1.1,
                stop=["<|eot_id|>", "<|end_of_text|>"],
                echo=False
            )
            
            text = response['choices'][0]['text'].strip()
            
            # Parse bullet points - more flexible parsing
            points = []
            for line in text.split('\n'):
                line = line.strip()
                # Remove numbering like "1.", "2.", etc.
                line = re.sub(r'^\d+[\.\)]\s*', '', line)
                # Check for bullet points or just non-empty lines
                if line and (line.startswith('-') or line.startswith('•') or line.startswith('*')):
                    point = line.lstrip('-•* ').strip()
                    if point and len(point) > 5:  # Minimum length to avoid junk
                        points.append(point)
                elif line and len(line) > 10 and not line.endswith(':'):
                    # Also accept plain lines that look like points
                    points.append(line)
            
            return points[:3] if points else []
        except Exception as e:
            logger.error(f"Error extracting key points: {e}")
            return []
    
    def _detect_language(self, sample: str) -> str:
        """Detect document language from sample text."""
        # Simple heuristic: check for Arabic characters
        arabic_chars = sum(1 for c in sample if '\u0600' <= c <= '\u06FF')
        total_chars = sum(1 for c in sample if c.isalpha())
        
        if total_chars > 0 and arabic_chars / total_chars > 0.3:
            return 'ar'
        return 'en'
    
    def _detect_document_type(self, text: str) -> str:
        """Detect document type from content."""
        text_lower = text.lower()[:1000]
        
        # Simple keyword-based detection
        if any(word in text_lower for word in ['abstract', 'introduction', 'methodology', 'conclusion', 'references']):
            return 'research_paper'
        elif any(word in text_lower for word in ['report', 'executive summary', 'findings']):
            return 'report'
        elif any(word in text_lower for word in ['contract', 'agreement', 'terms', 'legal']):
            return 'legal'
        elif any(word in text_lower for word in ['patient', 'medical', 'diagnosis', 'treatment']):
            return 'medical'
        else:
            return 'general'
    
    def _get_error_summary(self) -> Dict[str, Any]:
        """Return error summary structure."""
        return {
            'overview': 'فشل في إنشاء الملخص. تأكد من تثبيت نموذج الذكاء الاصطناعي.',
            'key_points': [],
            'language': 'ar',
            'document_type': 'unknown',
            'error': True,
            'generated_at': datetime.now().isoformat()
        }
    
    def get_text_hash(self, text: str) -> str:
        """Generate hash for text caching.
        
        Args:
            text: Input text
            
        Returns:
            SHA256 hash
        """
        return hashlib.sha256(text.encode('utf-8')).hexdigest()
