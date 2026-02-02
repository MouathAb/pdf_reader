"""Database models for PDF Organizer."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List


@dataclass
class PDF:
    """Represents a PDF document."""
    id: Optional[int] = None
    path: str = ""
    filename: str = ""
    size_bytes: int = 0
    page_count: int = 0
    
    # Metadata
    title: Optional[str] = None
    author: Optional[str] = None
    subject: Optional[str] = None
    keywords: Optional[str] = None
    creation_date: Optional[str] = None
    modification_date: Optional[str] = None
    
    # Content
    extracted_text: Optional[str] = None
    text_length: int = 0
    
    # Processing
    thumbnail_path: Optional[str] = None
    indexed_at: Optional[datetime] = None
    last_modified: Optional[datetime] = None
    extraction_status: str = "pending"
    error_message: Optional[str] = None
    
    # Classification (from join)
    classification: Optional[str] = None
    confidence: float = 0.0
    
    def to_dict(self):
        """Convert to dictionary for database insertion."""
        return {
            'path': self.path,
            'filename': self.filename,
            'size_bytes': self.size_bytes,
            'page_count': self.page_count,
            'title': self.title,
            'author': self.author,
            'subject': self.subject,
            'keywords': self.keywords,
            'creation_date': self.creation_date,
            'modification_date': self.modification_date,
            'extracted_text': self.extracted_text,
            'text_length': self.text_length,
            'thumbnail_path': self.thumbnail_path,
            'last_modified': self.last_modified,
            'extraction_status': self.extraction_status,
            'error_message': self.error_message
        }


@dataclass
class Classification:
    """Represents a PDF classification."""
    id: Optional[int] = None
    pdf_id: int = 0
    subject: str = ""
    confidence: float = 0.0
    method: str = "tfidf"
    classified_at: Optional[datetime] = None


@dataclass
class UsageStats:
    """Represents usage statistics for a PDF."""
    id: Optional[int] = None
    pdf_id: int = 0
    event_type: str = ""  # open, read, search_result
    timestamp: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    metadata: Optional[str] = None


@dataclass
class StarredPDF:
    """Represents a starred/favorited PDF."""
    id: Optional[int] = None
    pdf_id: int = 0
    starred_at: Optional[datetime] = None
    notes: Optional[str] = None


@dataclass
class SearchResult:
    """Represents a search result."""
    pdf: PDF
    relevance_score: float = 0.0
    snippet: str = ""
    highlight_positions: List[int] = field(default_factory=list)


@dataclass
class PDFStatsSummary:
    """Summary statistics for a PDF."""
    pdf_id: int
    filename: str
    path: str
    open_count: int = 0
    read_count: int = 0
    total_read_seconds: int = 0
    last_accessed: Optional[datetime] = None
    is_starred: bool = False
