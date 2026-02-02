"""Test PDF processor module."""

import pytest
import os
from src.core.pdf_processor import PDFProcessor


def test_pdf_processor_initialization():
    """Test PDFProcessor initialization."""
    processor = PDFProcessor(thumbnail_size=(200, 280))
    assert processor.thumbnail_size == (200, 280)


def test_is_valid_pdf():
    """Test PDF validation."""
    processor = PDFProcessor()
    
    # This test requires actual PDF files in tests/fixtures/
    # Skip if no fixtures available
    fixtures_dir = os.path.join(os.path.dirname(__file__), 'fixtures')
    if not os.path.exists(fixtures_dir):
        pytest.skip("No test fixtures available")


# Add more tests as needed
