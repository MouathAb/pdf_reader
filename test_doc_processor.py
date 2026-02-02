#!/usr/bin/env python3
"""Test document processor with different file formats."""

import sys
from pathlib import Path

# Add parent to path to allow proper imports
sys.path.insert(0, str(Path(__file__).parent))

from src.core.document_processor import DocumentProcessor

def test_processor():
    """Test the document processor."""
    processor = DocumentProcessor()
    
    print("Document Processor Test")
    print("=" * 50)
    print(f"Supported formats: {processor.SUPPORTED_FORMATS}")
    print(f"\nDependency status:")
    print(f"  python-docx: {processor.has_docx}")
    print(f"  odfpy: {processor.has_odf}")
    print(f"  pypandoc: {processor.has_pandoc}")
    
    print("\n" + "=" * 50)
    if not (processor.has_docx or processor.has_odf or processor.has_pandoc):
        print("⚠️  No document processing libraries installed!")
        print("\nInstall with: pip install python-docx odfpy pypandoc")
    else:
        print("✅ Dependencies available!")
    
    print("\nTo test actual file processing:")
    print("  1. Add a .docx file and call: processor.process_document('file.docx')")
    print("  2. Add a .odt file and call: processor.process_document('file.odt')")
    print("  3. Add a .doc file and call: processor.process_document('file.doc')")
    print("  4. Add a .pdf file and call: processor.process_document('file.pdf')")

if __name__ == "__main__":
    test_processor()
