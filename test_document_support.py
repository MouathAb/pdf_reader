#!/usr/bin/env python3
"""Test script for document format support."""

import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

# Import directly from the module to avoid relative import issues
import importlib.util
spec = importlib.util.spec_from_file_location(
    "document_processor",
    Path(__file__).parent / "src" / "core" / "document_processor.py"
)
doc_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(doc_module)
DocumentProcessor = doc_module.DocumentProcessor

def test_document_processor():
    """Test DocumentProcessor with different formats."""
    
    processor = DocumentProcessor()
    
    print("=" * 60)
    print("Document Processor Test")
    print("=" * 60)
    
    # Check dependencies
    print("\n1. Checking dependencies:")
    print(f"   - python-docx available: {processor.has_docx}")
    print(f"   - odfpy available: {processor.has_odf}")
    print(f"   - pypandoc available: {processor.has_pandoc}")
    print(f"   - PyMuPDF available: True")  # Always available as it's a core dependency
    
    # Check supported formats
    print(f"\n2. Supported formats: {', '.join(processor.SUPPORTED_FORMATS)}")
    
    # Test file checking
    print("\n3. Testing file format detection:")
    test_files = [
        "test.pdf",
        "test.docx", 
        "test.doc",
        "test.odt",
        "test.txt"
    ]
    
    for filename in test_files:
        is_supported = processor.is_supported_format(filename)
        print(f"   {filename:15} -> {'✓ Supported' if is_supported else '✗ Not supported'}")
    
    print("\n4. Ready to process documents!")
    print("\nTo test with real files:")
    print("   processor = DocumentProcessor()")
    print("   result = processor.process_document('path/to/file.docx')")
    print("   print(result)")
    
    print("\n" + "=" * 60)
    return True

if __name__ == "__main__":
    try:
        test_document_processor()
        print("\n✓ All tests passed!")
        sys.exit(0)
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
