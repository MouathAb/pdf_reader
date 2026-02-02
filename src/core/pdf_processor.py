"""PDF processing and text extraction module."""

import os
import fitz  # PyMuPDF
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
import logging
from datetime import datetime
from PIL import Image
import io
import re
import json

# OCR support
try:
    import pytesseract
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    pytesseract = None

logger = logging.getLogger(__name__)


class PDFProcessor:
    """Handles PDF file processing and text extraction."""
    
    def __init__(self, thumbnail_size: tuple = (200, 280), enable_ocr: bool = True):
        """Initialize PDF processor.
        
        Args:
            thumbnail_size: Tuple of (width, height) for thumbnails
            enable_ocr: Enable OCR for scanned PDFs (requires tesseract)
        """
        self.thumbnail_size = thumbnail_size
        self.enable_ocr = enable_ocr and OCR_AVAILABLE
        
        if enable_ocr and not OCR_AVAILABLE:
            logger.warning("OCR requested but pytesseract not available. Install with: pip install pytesseract")
    
    def extract_metadata(self, pdf_path: str) -> Dict[str, Any]:
        """Extract metadata from PDF.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Dictionary containing metadata
        """
        metadata = {
            'path': pdf_path,
            'filename': os.path.basename(pdf_path),
            'size_bytes': 0,
            'page_count': 0,
            'title': None,
            'author': None,
            'subject': None,
            'keywords': None,
            'creation_date': None,
            'modification_date': None,
            'extraction_status': 'pending',
            'error_message': None
        }
        
        try:
            # Get file size
            metadata['size_bytes'] = os.path.getsize(pdf_path)
            metadata['last_modified'] = datetime.fromtimestamp(
                os.path.getmtime(pdf_path)
            ).isoformat()
            
            # Open PDF
            doc = fitz.open(pdf_path)
            metadata['page_count'] = len(doc)
            
            # Extract metadata
            pdf_metadata = doc.metadata
            if pdf_metadata:
                metadata['title'] = pdf_metadata.get('title', '').strip() or None
                metadata['author'] = pdf_metadata.get('author', '').strip() or None
                metadata['subject'] = pdf_metadata.get('subject', '').strip() or None
                metadata['keywords'] = pdf_metadata.get('keywords', '').strip() or None
                
                # Parse dates
                creation_date = pdf_metadata.get('creationDate', '')
                if creation_date:
                    try:
                        # PyMuPDF format: D:YYYYMMDDHHmmSSOHH'mm'
                        if creation_date.startswith('D:'):
                            creation_date = creation_date[2:16]
                            metadata['creation_date'] = datetime.strptime(
                                creation_date, '%Y%m%d%H%M%S'
                            ).isoformat()
                    except:
                        pass
            
            doc.close()
            
        except Exception as e:
            logger.error(f"Error extracting metadata from {pdf_path}: {e}")
            metadata['error_message'] = str(e)
            metadata['extraction_status'] = 'failed'
        
        return metadata
    
    def extract_text(self, pdf_path: str, max_length: int = 1000000) -> Dict[str, Any]:
        """Extract text content from PDF.
        
        Args:
            pdf_path: Path to PDF file
            max_length: Maximum text length to extract
            
        Returns:
            Dictionary with extracted_text and text_length
        """
        result = {
            'extracted_text': '',
            'text_length': 0,
            'extraction_status': 'completed',
            'error_message': None,
            'ocr_used': False
        }
        
        try:
            doc = fitz.open(pdf_path)
            text_parts = []
            total_length = 0
            
            for page_num in range(len(doc)):
                if total_length >= max_length:
                    break
                
                page = doc[page_num]
                page_text = page.get_text()
                
                if page_text:
                    # Add page separator
                    if text_parts:
                        text_parts.append('\n\n')
                    
                    remaining = max_length - total_length
                    page_text = page_text[:remaining]
                    text_parts.append(page_text)
                    total_length += len(page_text)
            
            doc.close()
            
            result['extracted_text'] = ''.join(text_parts)
            result['text_length'] = len(result['extracted_text'])
            
            # If no text extracted and OCR is enabled, try OCR
            if result['text_length'] == 0 and self.enable_ocr:
                logger.info(f"No text found in {pdf_path}, attempting OCR...")
                ocr_result = self._extract_text_with_ocr(pdf_path, max_length)
                result.update(ocr_result)
            elif result['text_length'] == 0:
                logger.warning(f"No text extracted from {pdf_path} (might be scanned). Enable OCR to extract text from images.")
        
        except Exception as e:
            logger.error(f"Error extracting text from {pdf_path}: {e}")
            result['error_message'] = str(e)
            result['extraction_status'] = 'failed'
        
        return result
    
    def _extract_text_with_ocr(self, pdf_path: str, max_length: int = 1000000) -> Dict[str, Any]:
        """Extract text from PDF using OCR.
        
        Args:
            pdf_path: Path to PDF file
            max_length: Maximum text length to extract
            
        Returns:
            Dictionary with extracted_text and text_length
        """
        result = {
            'extracted_text': '',
            'text_length': 0,
            'extraction_status': 'completed',
            'error_message': None,
            'ocr_used': True
        }
        
        if not OCR_AVAILABLE:
            result['error_message'] = 'OCR not available (pytesseract not installed)'
            result['extraction_status'] = 'failed'
            return result
        
        try:
            doc = fitz.open(pdf_path)
            text_parts = []
            total_length = 0
            
            # Limit OCR to first 10 pages for performance
            max_pages = min(len(doc), 10)
            
            for page_num in range(max_pages):
                if total_length >= max_length:
                    break
                
                try:
                    page = doc[page_num]
                    
                    # Convert page to image
                    # Use lower DPI for faster OCR (150 is good balance)
                    zoom = 150 / 72  # 150 DPI
                    mat = fitz.Matrix(zoom, zoom)
                    pix = page.get_pixmap(matrix=mat, alpha=False)
                    
                    # Convert to PIL Image
                    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    
                    # Perform OCR
                    # Try Arabic + English languages
                    page_text = pytesseract.image_to_string(img, lang='ara+eng')
                    
                    if page_text.strip():
                        if text_parts:
                            text_parts.append('\n\n')
                        
                        remaining = max_length - total_length
                        page_text = page_text[:remaining]
                        text_parts.append(page_text)
                        total_length += len(page_text)
                        
                        logger.info(f"OCR extracted {len(page_text)} chars from page {page_num + 1}")
                
                except Exception as e:
                    logger.warning(f"OCR failed for page {page_num + 1}: {e}")
                    continue
            
            doc.close()
            
            result['extracted_text'] = ''.join(text_parts)
            result['text_length'] = len(result['extracted_text'])
            
            if result['text_length'] > 0:
                logger.info(f"OCR successfully extracted {result['text_length']} characters from {pdf_path}")
            else:
                logger.warning(f"OCR found no text in {pdf_path}")
        
        except Exception as e:
            logger.error(f"Error during OCR extraction from {pdf_path}: {e}")
            result['error_message'] = str(e)
            result['extraction_status'] = 'failed'
        
        return result
    
    def generate_thumbnail(self, pdf_path: str, output_path: str, 
                          page_num: int = 0) -> bool:
        """Generate thumbnail image from PDF page.
        
        Args:
            pdf_path: Path to PDF file
            output_path: Path to save thumbnail
            page_num: Page number to use (default: first page)
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Create output directory
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            doc = fitz.open(pdf_path)
            
            # Get first page
            if page_num >= len(doc):
                page_num = 0
            
            page = doc[page_num]
            
            # Calculate zoom to get desired thumbnail size
            page_width = page.rect.width
            page_height = page.rect.height
            
            zoom_x = self.thumbnail_size[0] / page_width
            zoom_y = self.thumbnail_size[1] / page_height
            zoom = min(zoom_x, zoom_y)
            
            # Render page to pixmap
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            
            # Convert to PIL Image
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            
            # Save as JPEG
            img.save(output_path, "JPEG", quality=85, optimize=True)
            
            doc.close()
            return True
        
        except Exception as e:
            logger.error(f"Error generating thumbnail for {pdf_path}: {e}")
            return False
    
    def process_pdf(self, pdf_path: str, thumbnail_dir: str = None) -> Dict[str, Any]:
        """Process a PDF file completely (metadata, text, thumbnail).
        
        Args:
            pdf_path: Path to PDF file
            thumbnail_dir: Directory to save thumbnails
            
        Returns:
            Complete PDF data dictionary
        """
        logger.info(f"Processing PDF: {pdf_path}")
        
        # Extract metadata
        pdf_data = self.extract_metadata(pdf_path)
        
        if pdf_data['extraction_status'] == 'failed':
            return pdf_data
        
        # Extract text
        text_data = self.extract_text(pdf_path)
        pdf_data.update(text_data)
        
        # Generate thumbnail
        if thumbnail_dir and pdf_data['extraction_status'] == 'completed':
            filename = os.path.basename(pdf_path)
            thumbnail_filename = f"{os.path.splitext(filename)[0]}.jpg"
            thumbnail_path = os.path.join(thumbnail_dir, thumbnail_filename)
            
            if self.generate_thumbnail(pdf_path, thumbnail_path):
                pdf_data['thumbnail_path'] = thumbnail_path
        
        return pdf_data
    
    def is_valid_pdf(self, pdf_path: str) -> bool:
        """Check if file is a valid PDF.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            True if valid PDF, False otherwise
        """
        try:
            doc = fitz.open(pdf_path)
            is_valid = doc.is_pdf
            doc.close()
            return is_valid
        except:
            return False
    
    def get_page_text(self, pdf_path: str, page_num: int) -> str:
        """Extract text from a specific page.
        
        Args:
            pdf_path: Path to PDF file
            page_num: Page number (0-indexed)
            
        Returns:
            Page text
        """
        try:
            doc = fitz.open(pdf_path)
            if page_num < len(doc):
                page = doc[page_num]
                text = page.get_text()
                doc.close()
                return text
            doc.close()
        except Exception as e:
            logger.error(f"Error getting page text: {e}")
        
        return ""
    
    def extract_words_with_positions(self, text: str) -> List[Tuple[str, int, int]]:
        """Extract words and their positions for highlighting.
        
        Args:
            text: Text to extract words from
            
        Returns:
            List of tuples: (word, start_position, length)
        """
        words = []
        
        # Arabic word pattern: one or more Arabic characters
        pattern = re.compile(r'[\u0600-\u06FF]+')
        
        for match in pattern.finditer(text):
            word = match.group()
            start = match.start()
            length = len(word)
            words.append((word, start, length))
        
        return words
    
    def extract_page_with_positions(self, pdf_path: str, page_num: int) -> Dict[str, Any]:
        """Extract page text with word positions for highlighting.
        
        Args:
            pdf_path: Path to PDF file
            page_num: Page number (0-indexed)
            
        Returns:
            Dictionary with page_text, word_count, and word_positions
        """
        result = {
            'page_text': '',
            'word_count': 0,
            'word_positions': []
        }
        
        try:
            doc = fitz.open(pdf_path)
            if page_num < len(doc):
                page = doc[page_num]
                page_text = page.get_text()
                
                result['page_text'] = page_text
                result['word_count'] = len(page_text.split())
                result['word_positions'] = self.extract_words_with_positions(page_text)
                
            doc.close()
        except Exception as e:
            logger.error(f"Error extracting page with positions: {e}")
        
        return result
    
    def index_pdf_for_search(self, pdf_path: str, pdf_id: int, 
                            db_manager) -> bool:
        """Complete indexing of PDF for search with word positions.
        
        Args:
            pdf_path: Path to PDF file
            pdf_id: PDF ID in database
            db_manager: DatabaseManager instance
            
        Returns:
            True if successful
        """
        try:
            from ..ml.arabic_processor import ArabicTextProcessor
            arabic_processor = ArabicTextProcessor(normalize=True)
            
            doc = fitz.open(pdf_path)
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                page_text = page.get_text()
                
                # Store page-level text
                word_count = len(page_text.split())
                db_manager.insert_pdf_page(
                    pdf_id, 
                    page_num + 1,  # 1-indexed
                    page_text,
                    word_count
                )
                
                # Extract word positions
                words_with_positions = self.extract_words_with_positions(page_text)
                
                for word, position, length in words_with_positions:
                    # Normalize word for searching
                    normalized = arabic_processor.normalize_arabic(
                        arabic_processor.remove_diacritics(word)
                    )
                    
                    # Insert word position
                    db_manager.insert_word_position(
                        pdf_id,
                        page_num + 1,
                        word,
                        position,
                        length,
                        normalized
                    )
            
            doc.close()
            return True
            
        except Exception as e:
            logger.error(f"Error indexing PDF for search: {e}")
            return False
    
    def search_in_pdf(self, pdf_path: str, query: str) -> list:
        """Search for text in PDF and return matches with page numbers.
        
        Args:
            pdf_path: Path to PDF file
            query: Search query
            
        Returns:
            List of matches with page numbers and context
        """
        matches = []
        
        try:
            doc = fitz.open(pdf_path)
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text()
                
                # Simple case-insensitive search
                query_lower = query.lower()
                text_lower = text.lower()
                
                start = 0
                while True:
                    index = text_lower.find(query_lower, start)
                    if index == -1:
                        break
                    
                    # Get context (50 chars before and after)
                    context_start = max(0, index - 50)
                    context_end = min(len(text), index + len(query) + 50)
                    context = text[context_start:context_end]
                    
                    matches.append({
                        'page': page_num + 1,  # 1-indexed for display
                        'position': index,
                        'context': context.strip()
                    })
                    
                    start = index + 1
            
            doc.close()
        
        except Exception as e:
            logger.error(f"Error searching in PDF: {e}")
        
        return matches


class FolderIndexer:
    """Handles recursive folder scanning and document indexing."""
    
    SUPPORTED_EXTENSIONS = ('.pdf', '.docx', '.doc', '.odt')
    
    def __init__(self, pdf_processor: PDFProcessor):
        """Initialize folder indexer.
        
        Args:
            pdf_processor: PDFProcessor instance
        """
        self.pdf_processor = pdf_processor
        # Import DocumentProcessor here to avoid circular import
        try:
            from .document_processor import DocumentProcessor
            self.doc_processor = DocumentProcessor()
        except ImportError:
            logger.warning("DocumentProcessor not available, only PDFs will be indexed")
            self.doc_processor = None
    
    def scan_folder(self, folder_path: str, recursive: bool = True) -> List[str]:
        """Scan folder for supported document files.
        
        Args:
            folder_path: Path to folder
            recursive: Whether to scan subfolders
            
        Returns:
            List of document file paths
        """
        doc_files = []
        
        try:
            if recursive:
                # Recursive scan
                for root, dirs, files in os.walk(folder_path):
                    for file in files:
                        if file.lower().endswith(self.SUPPORTED_EXTENSIONS):
                            file_path = os.path.join(root, file)
                            doc_files.append(file_path)
            else:
                # Single folder scan
                for file in os.listdir(folder_path):
                    if file.lower().endswith(self.SUPPORTED_EXTENSIONS):
                        file_path = os.path.join(folder_path, file)
                        if os.path.isfile(file_path):
                            doc_files.append(file_path)
        
        except Exception as e:
            logger.error(f"Error scanning folder {folder_path}: {e}")
        
        return doc_files
    
    def index_folder(self, folder_path: str, db_manager, 
                     thumbnail_dir: str, progress_callback=None) -> Dict[str, int]:
        """Index all supported documents in a folder.
        
        Args:
            folder_path: Path to folder
            db_manager: DatabaseManager instance
            thumbnail_dir: Directory for thumbnails
            progress_callback: Callback function(current, total, filename)
            
        Returns:
            Dictionary with statistics (processed, failed, skipped)
        """
        stats = {
            'processed': 0,
            'failed': 0,
            'skipped': 0,
            'total': 0
        }
        
        # Scan for documents
        doc_files = self.scan_folder(folder_path)
        stats['total'] = len(doc_files)
        
        logger.info(f"Found {len(doc_files)} document files")
        
        for i, file_path in enumerate(doc_files):
            file_ext = os.path.splitext(file_path)[1].lower()
            
            # Check if already indexed
            existing = db_manager.get_pdf_by_path(file_path)
            if existing:
                stats['skipped'] += 1
                if progress_callback:
                    progress_callback(i + 1, stats['total'], 
                                    os.path.basename(file_path))
                continue
            
            # Process document
            try:
                if file_ext == '.pdf':
                    # Use PDFProcessor for PDFs
                    pdf_data = self.pdf_processor.process_pdf(file_path, thumbnail_dir)
                    
                    if pdf_data['extraction_status'] == 'completed':
                        db_manager.insert_pdf(pdf_data)
                        stats['processed'] += 1
                    else:
                        stats['failed'] += 1
                
                elif file_ext in ('.docx', '.doc', '.odt') and self.doc_processor:
                    # Use DocumentProcessor for other formats
                    doc_data = self.doc_processor.process_document(file_path)
                    
                    if doc_data['extraction_status'] == 'completed':
                        # Convert to database format
                        pdf_data = {
                            'path': file_path,
                            'filename': os.path.basename(file_path),
                            'size_bytes': doc_data.get('size_bytes', os.path.getsize(file_path)),
                            'title': os.path.basename(file_path),
                            'author': '',
                            'subject': '',
                            'keywords': '',
                            'creator': '',
                            'producer': f"DocumentProcessor ({doc_data.get('format', 'unknown')})",
                            'creation_date': '',
                            'modification_date': '',
                            'page_count': doc_data.get('page_count', 1),
                            'has_images': False,
                            'has_text': True,
                            'extracted_text': doc_data.get('extracted_text', ''),
                            'text_length': doc_data.get('text_length', 0),
                            'word_count': doc_data.get('word_count', 0),
                            'extraction_status': 'completed',
                            'ocr_applied': False,
                            'language': 'ar',
                            'is_scanned': False,
                            'thumbnail_path': None
                        }
                        
                        db_manager.insert_pdf(pdf_data)
                        stats['processed'] += 1
                    else:
                        stats['failed'] += 1
                else:
                    # Unsupported format
                    logger.warning(f"Unsupported format: {file_ext}")
                    stats['skipped'] += 1
            
            except Exception as e:
                logger.error(f"Error indexing {file_path}: {e}")
                stats['failed'] += 1
            
            # Progress callback
            if progress_callback:
                progress_callback(i + 1, stats['total'], 
                                os.path.basename(file_path))
        
        return stats
