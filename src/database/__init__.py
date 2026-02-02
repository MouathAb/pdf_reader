"""Database package initialization."""

from .db_manager import DatabaseManager
from .models import (
    PDF,
    Classification,
    UsageStats,
    StarredPDF,
    SearchResult,
    PDFStatsSummary
)

__all__ = [
    'DatabaseManager',
    'PDF',
    'Classification',
    'UsageStats',
    'StarredPDF',
    'SearchResult',
    'PDFStatsSummary'
]
