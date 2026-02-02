#!/usr/bin/env python3
"""Test folder indexing with document support."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.core.pdf_processor import PDFProcessor, FolderIndexer

def test_folder_scan():
    """Test scanning a folder for documents."""
    test_folder = "/Users/mouath.aouayeb/Desktop/me/admin_phd"
    
    processor = PDFProcessor(enable_ocr=True)
    indexer = FolderIndexer(processor)
    
    print("Folder Indexing Test")
    print("=" * 60)
    print(f"Scanning: {test_folder}")
    print(f"Supported extensions: {indexer.SUPPORTED_EXTENSIONS}")
    print()
    
    # Scan for files
    files = indexer.scan_folder(test_folder, recursive=False)
    
    print(f"Found {len(files)} files:")
    print("-" * 60)
    
    # Group by extension
    by_ext = {}
    for file in files:
        ext = Path(file).suffix.lower()
        if ext not in by_ext:
            by_ext[ext] = []
        by_ext[ext].append(Path(file).name)
    
    for ext, filenames in sorted(by_ext.items()):
        print(f"\n{ext.upper()} files ({len(filenames)}):")
        for name in filenames[:5]:  # Show first 5
            print(f"  - {name}")
        if len(filenames) > 5:
            print(f"  ... and {len(filenames) - 5} more")
    
    print("\n" + "=" * 60)
    print(f"✅ Scan complete! Ready to index {len(files)} documents")

if __name__ == "__main__":
    test_folder_scan()
