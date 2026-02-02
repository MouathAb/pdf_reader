"""Document processing for multiple formats (PDF, DOCX, DOC, ODT)."""

import os
import fitz  # PyMuPDF for PDF
from pathlib import Path
from typing import Optional, Dict, Any, List
import logging
from datetime import datetime
from PIL import Image
import io

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Handles document processing for multiple file formats."""
    
    SUPPORTED_FORMATS = {
        '.pdf': 'PDF Document',
        '.docx': 'Word Document (DOCX)',
        '.doc': 'Word Document (DOC)',
        '.odt': 'OpenDocument Text'
    }
    
    def __init__(self, thumbnail_size: tuple = (200, 280)):
        """Initialize document processor.
        
        Args:
            thumbnail_size: Tuple of (width, height) for thumbnails
        """
        self.thumbnail_size = thumbnail_size
        self._check_dependencies()
    
    def _check_dependencies(self):
        """Check if required libraries are available."""
        self.has_docx = False
        self.has_odf = False
        self.has_pandoc = False
        
        try:
            import docx
            self.has_docx = True
        except ImportError:
            logger.warning("python-docx not available. DOCX support disabled.")
        
        try:
            from odf import text, teletype
            from odf.opendocument import load
            self.has_odf = True
        except ImportError:
            logger.warning("odfpy not available. ODT support disabled.")
        
        try:
            import pypandoc
            self.has_pandoc = True
        except ImportError:
            logger.warning("pypandoc not available. DOC conversion disabled.")
    
    def is_supported(self, file_path: str) -> bool:
        """Check if file format is supported.
        
        Args:
            file_path: Path to file
            
        Returns:
            True if supported, False otherwise
        """
        ext = os.path.splitext(file_path)[1].lower()
        return ext in self.SUPPORTED_FORMATS
    
    def get_file_type(self, file_path: str) -> str:
        """Get file type description.
        
        Args:
            file_path: Path to file
            
        Returns:
            File type description
        """
        ext = os.path.splitext(file_path)[1].lower()
        return self.SUPPORTED_FORMATS.get(ext, 'Unknown')
    
    def extract_text_from_docx(self, docx_path: str) -> str:
        """Extract text from DOCX file.
        
        Args:
            docx_path: Path to DOCX file
            
        Returns:
            Extracted text
        """
        if not self.has_docx:
            logger.error("python-docx not installed")
            return ""
        
        try:
            import docx
            doc = docx.Document(docx_path)
            text_parts = []
            
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)
            
            # Also extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            text_parts.append(cell.text)
            
            return '\n'.join(text_parts)
        
        except Exception as e:
            logger.error(f"Error extracting text from DOCX: {e}")
            return ""
    
    def extract_text_from_odt(self, odt_path: str) -> str:
        """Extract text from ODT file.
        
        Args:
            odt_path: Path to ODT file
            
        Returns:
            Extracted text
        """
        if not self.has_odf:
            logger.error("odfpy not installed")
            return ""
        
        try:
            from odf import text, teletype
            from odf.opendocument import load
            
            doc = load(odt_path)
            all_paras = doc.getElementsByType(text.P)
            text_parts = []
            
            for para in all_paras:
                para_text = teletype.extractText(para)
                if para_text.strip():
                    text_parts.append(para_text)
            
            return '\n'.join(text_parts)
        
        except Exception as e:
            logger.error(f"Error extracting text from ODT: {e}")
            return ""
    
    def extract_text_from_doc(self, doc_path: str) -> str:
        """Extract text from DOC file using pandoc.
        
        Args:
            doc_path: Path to DOC file
            
        Returns:
            Extracted text
        """
        if not self.has_pandoc:
            logger.error("pypandoc not installed. Cannot process DOC files.")
            return ""
        
        try:
            import pypandoc
            # Convert DOC to plain text using pandoc
            text = pypandoc.convert_file(doc_path, 'plain', format='doc')
            return text
        
        except Exception as e:
            logger.error(f"Error extracting text from DOC: {e}")
            # Fallback: try to read as DOCX (some .doc files are actually DOCX)
            try:
                return self.extract_text_from_docx(doc_path)
            except:
                return ""
    
    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text from PDF file.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Extracted text
        """
        try:
            doc = fitz.open(pdf_path)
            text_parts = []
            
            for page in doc:
                page_text = page.get_text()
                if page_text.strip():
                    text_parts.append(page_text)
            
            doc.close()
            return '\n'.join(text_parts)
        
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            return ""
    
    def extract_text(self, file_path: str) -> Dict[str, Any]:
        """Extract text from any supported document format.
        
        Args:
            file_path: Path to document file
            
        Returns:
            Dictionary with extracted text and metadata
        """
        if not os.path.exists(file_path):
            return {'text': '', 'error': 'File not found'}
        
        ext = os.path.splitext(file_path)[1].lower()
        text = ""
        
        try:
            if ext == '.pdf':
                text = self.extract_text_from_pdf(file_path)
            elif ext == '.docx':
                text = self.extract_text_from_docx(file_path)
            elif ext == '.odt':
                text = self.extract_text_from_odt(file_path)
            elif ext == '.doc':
                text = self.extract_text_from_doc(file_path)
            else:
                return {'text': '', 'error': f'Unsupported format: {ext}'}
            
            return {
                'text': text,
                'length': len(text),
                'word_count': len(text.split()),
                'format': self.get_file_type(file_path)
            }
        
        except Exception as e:
            logger.error(f"Error processing {file_path}: {e}")
            return {'text': '', 'error': str(e)}
    
    def process_document(self, file_path: str, thumbnail_dir: str = None) -> Dict[str, Any]:
        """Process document and extract all metadata.
        
        Args:
            file_path: Path to document file
            thumbnail_dir: Directory to save thumbnail
            
        Returns:
            Dictionary with all extracted data
        """
        try:
            # Basic file info
            file_stat = os.stat(file_path)
            filename = os.path.basename(file_path)
            
            # Extract text
            text_data = self.extract_text(file_path)
            
            # Generate thumbnail (only for PDF currently)
            thumbnail_path = None
            if file_path.lower().endswith('.pdf') and thumbnail_dir:
                thumbnail_path = self._generate_thumbnail(file_path, thumbnail_dir)
            
            # Count pages (PDF only, others default to 1)
            page_count = 1
            if file_path.lower().endswith('.pdf'):
                try:
                    doc = fitz.open(file_path)
                    page_count = len(doc)
                    doc.close()
                except:
                    pass
            
            return {
                'path': file_path,
                'filename': filename,
                'size_bytes': file_stat.st_size,
                'page_count': page_count,
                'extracted_text': text_data.get('text', ''),
                'text_length': text_data.get('length', 0),
                'word_count': text_data.get('word_count', 0),
                'thumbnail_path': thumbnail_path,
                'last_modified': datetime.fromtimestamp(file_stat.st_mtime).isoformat(),
                'format': self.get_file_type(file_path),
                'extraction_status': 'completed' if text_data.get('text') else 'failed',
                'error': text_data.get('error')
            }
        
        except Exception as e:
            logger.error(f"Error processing document {file_path}: {e}")
            return {
                'path': file_path,
                'filename': os.path.basename(file_path),
                'extraction_status': 'failed',
                'error': str(e)
            }
    
    def _generate_thumbnail(self, pdf_path: str, thumbnail_dir: str) -> Optional[str]:
        """Generate thumbnail for PDF first page.
        
        Args:
            pdf_path: Path to PDF file
            thumbnail_dir: Directory to save thumbnail
            
        Returns:
            Path to thumbnail file or None
        """
        try:
            os.makedirs(thumbnail_dir, exist_ok=True)
            
            doc = fitz.open(pdf_path)
            if len(doc) == 0:
                doc.close()
                return None
            
            # Get first page
            page = doc[0]
            
            # Render at 2x for better quality
            mat = fitz.Matrix(2, 2)
            pix = page.get_pixmap(matrix=mat)
            
            # Convert to PIL Image
            img_data = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_data))
            
            # Resize to thumbnail size
            img.thumbnail(self.thumbnail_size, Image.Resampling.LANCZOS)
            
            # Save thumbnail
            thumbnail_filename = f"{Path(pdf_path).stem}_thumb.png"
            thumbnail_path = os.path.join(thumbnail_dir, thumbnail_filename)
            img.save(thumbnail_path, "PNG")
            
            doc.close()
            return thumbnail_path
        
        except Exception as e:
            logger.error(f"Error generating thumbnail: {e}")
            return None
