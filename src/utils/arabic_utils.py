"""Arabic text utility functions."""

import re


def is_arabic(text: str) -> bool:
    """Check if text contains Arabic characters.
    
    Args:
        text: Input text
        
    Returns:
        True if Arabic content detected
    """
    arabic_pattern = re.compile(r'[\u0600-\u06FF]')
    return bool(arabic_pattern.search(text))


def clean_arabic_text(text: str) -> str:
    """Clean Arabic text (remove extra spaces, etc.).
    
    Args:
        text: Input text
        
    Returns:
        Cleaned text
    """
    # Remove multiple spaces
    text = re.sub(r'\s+', ' ', text)
    
    # Trim
    text = text.strip()
    
    return text


def truncate_arabic(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to specified length.
    
    Args:
        text: Input text
        max_length: Maximum length
        suffix: Suffix to add if truncated
        
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)].strip() + suffix
