#!/usr/bin/env python3
"""Test processing a DOCX file."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.core.document_processor import DocumentProcessor

def test_docx_file():
    """Test processing the DOCX file."""
    docx_file = "/Users/mouath.aouayeb/Desktop/me/admin_phd/F02_INSA_Rennes_contrat_de_cession_de_droit_Doc-1.docx"
    
    processor = DocumentProcessor()
    
    print("Testing DOCX Processing")
    print("=" * 60)
    print(f"File: {Path(docx_file).name}")
    print(f"Dependencies: python-docx={processor.has_docx}")
    print()
    
    if not processor.has_docx:
        print("ERROR: python-docx not installed!")
        return
    
    print("Processing document...")
    result = processor.process_document(docx_file)
    
    print(f"\nStatus: {result['extraction_status']}")
    print(f"Format: {result.get('format', 'unknown')}")
    print(f"Text length: {result.get('text_length', 0)} characters")
    print(f"Word count: {result.get('word_count', 0)} words")
    
    if result['extraction_status'] == 'completed':
        text_preview = result.get('extracted_text', '')[:500]
        print(f"\nText preview (first 500 chars):")
        print("-" * 60)
        print(text_preview)
        print("-" * 60)
        print("\n✅ DOCX processing successful!")
    else:
        print(f"\n❌ Processing failed: {result.get('error', 'Unknown error')}")

if __name__ == "__main__":
    test_docx_file()
