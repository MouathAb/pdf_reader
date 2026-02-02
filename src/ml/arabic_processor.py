"""Arabic text preprocessing utilities."""

import re
from typing import List, Set
import logging

logger = logging.getLogger(__name__)


# Arabic stopwords (common words to filter out)
ARABIC_STOPWORDS = {
    'في', 'من', 'إلى', 'على', 'إن', 'أن', 'كان', 'التي', 'الذي', 'هذا', 'هذه',
    'ذلك', 'تلك', 'هو', 'هي', 'هم', 'هن', 'أنت', 'أنتم', 'نحن', 'أنا',
    'ما', 'لا', 'لم', 'لن', 'قد', 'كل', 'بعض', 'كذلك', 'أيضا', 'حيث',
    'عند', 'عن', 'بعد', 'قبل', 'فوق', 'تحت', 'بين', 'مع', 'ضد', 'دون',
    'خلال', 'حول', 'له', 'لها', 'لهم', 'بها', 'به', 'فيها', 'فيه', 'منها',
    'منه', 'عليه', 'عليها', 'إليه', 'إليها', 'هنا', 'هناك', 'هنالك',
    'أم', 'أو', 'لكن', 'بل', 'لأن', 'حتى', 'كي', 'لو', 'إذا', 'سوف'
}

# Arabic diacritics (تشكيل)
ARABIC_DIACRITICS = re.compile(r'[\u064B-\u065F\u0670]')

# Normalization mappings
ARABIC_NORMALIZATION = {
    'أ': 'ا', 'إ': 'ا', 'آ': 'ا', 'ٱ': 'ا',  # Alef variations
    'ة': 'ه',  # Taa marbuta to haa
    'ى': 'ي',  # Alef maksura to yaa
}


class ArabicTextProcessor:
    """Handles Arabic text preprocessing for NLP tasks."""
    
    def __init__(self, remove_stopwords: bool = True, 
                 normalize: bool = True,
                 min_word_length: int = 2):
        """Initialize Arabic text processor.
        
        Args:
            remove_stopwords: Whether to remove stopwords
            normalize: Whether to normalize characters
            min_word_length: Minimum word length to keep
        """
        self.remove_stopwords = remove_stopwords
        self.normalize = normalize
        self.min_word_length = min_word_length
        self.stopwords = ARABIC_STOPWORDS
    
    def remove_diacritics(self, text: str) -> str:
        """Remove Arabic diacritics (تشكيل).
        
        Args:
            text: Input text
            
        Returns:
            Text without diacritics
        """
        return ARABIC_DIACRITICS.sub('', text)
    
    def normalize_arabic(self, text: str) -> str:
        """Normalize Arabic characters.
        
        Args:
            text: Input text
            
        Returns:
            Normalized text
        """
        if not self.normalize:
            return text
        
        for old, new in ARABIC_NORMALIZATION.items():
            text = text.replace(old, new)
        
        return text
    
    def tokenize(self, text: str) -> List[str]:
        """Tokenize Arabic text.
        
        Args:
            text: Input text
            
        Returns:
            List of tokens
        """
        # Remove punctuation and non-Arabic characters (keep Arabic and numbers)
        text = re.sub(r'[^\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\s\d]', ' ', text)
        
        # Split on whitespace
        tokens = text.split()
        
        # Filter by length
        tokens = [t for t in tokens if len(t) >= self.min_word_length]
        
        return tokens
    
    def remove_stopwords_from_tokens(self, tokens: List[str]) -> List[str]:
        """Remove stopwords from token list.
        
        Args:
            tokens: List of tokens
            
        Returns:
            Filtered tokens
        """
        if not self.remove_stopwords:
            return tokens
        
        return [t for t in tokens if t not in self.stopwords]
    
    def preprocess(self, text: str) -> str:
        """Full preprocessing pipeline.
        
        Args:
            text: Input text
            
        Returns:
            Preprocessed text
        """
        if not text:
            return ""
        
        # Convert to lowercase (for Arabic, this mainly affects English words)
        text = text.lower()
        
        # Remove diacritics
        text = self.remove_diacritics(text)
        
        # Normalize characters
        text = self.normalize_arabic(text)
        
        # Tokenize
        tokens = self.tokenize(text)
        
        # Remove stopwords
        tokens = self.remove_stopwords_from_tokens(tokens)
        
        # Rejoin
        return ' '.join(tokens)
    
    def extract_keywords(self, text: str, top_n: int = 20) -> List[str]:
        """Extract keywords from text by frequency.
        
        Args:
            text: Input text
            top_n: Number of top keywords to return
            
        Returns:
            List of keywords
        """
        # Preprocess
        processed = self.preprocess(text)
        tokens = processed.split()
        
        # Count frequencies
        freq = {}
        for token in tokens:
            freq[token] = freq.get(token, 0) + 1
        
        # Sort by frequency
        sorted_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        
        return [word for word, count in sorted_words[:top_n]]
    
    def is_arabic_text(self, text: str) -> bool:
        """Check if text contains significant Arabic content.
        
        Args:
            text: Input text
            
        Returns:
            True if text is primarily Arabic
        """
        if not text:
            return False
        
        # Count Arabic characters
        arabic_chars = len(re.findall(r'[\u0600-\u06FF]', text))
        total_chars = len(re.sub(r'\s', '', text))
        
        if total_chars == 0:
            return False
        
        # Consider Arabic if > 50% of non-space characters are Arabic
        return (arabic_chars / total_chars) > 0.5


def create_arabic_processor(**kwargs) -> ArabicTextProcessor:
    """Factory function to create ArabicTextProcessor.
    
    Args:
        **kwargs: Arguments to pass to ArabicTextProcessor
        
    Returns:
        ArabicTextProcessor instance
    """
    return ArabicTextProcessor(**kwargs)
