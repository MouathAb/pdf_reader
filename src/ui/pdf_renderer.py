"""
PDFRenderer - Core PDF page rendering widget with PyMuPDF
Handles page rendering, zoom, highlights, and text extraction
Optimized for Arabic RTL content
"""

from PyQt6.QtWidgets import QWidget, QVBoxLayout
from PyQt6.QtCore import Qt, QRect, pyqtSignal, QSize, QPoint
from PyQt6.QtGui import QPixmap, QPainter, QColor, QPen, QImage, QWheelEvent, QMouseEvent
from typing import List, Tuple, Optional
import fitz  # PyMuPDF
from datetime import datetime


class TextHighlight:
    """Represents a text highlight overlay."""
    def __init__(self, rect: QRect, color: QColor, text: str = ""):
        self.rect = rect
        self.color = color
        self.text = text


class PDFRenderer(QWidget):
    """
    Widget for rendering PDF pages with PyMuPDF.
    Supports zoom, highlighting, and text extraction.
    """
    
    page_changed = pyqtSignal(int)  # Emits page number
    text_selected = pyqtSignal(str)  # Emits selected text
    
    # Zoom levels: 50%, 75%, 100%, 125%, 150%, 200%, 300%
    ZOOM_LEVELS = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0]
    BASE_DPI = 150  # Base resolution for rendering
    
    def __init__(self, doc: fitz.Document, parent=None):
        super().__init__(parent)
        
        self.doc = doc
        self.current_page = 0
        self.zoom_level = 1.0  # 100%
        self.zoom_index = 2  # Index in ZOOM_LEVELS
        
        # Rendering state
        self.page_pixmap: Optional[QPixmap] = None
        self.page_cache = {}  # Dict[int, QPixmap] - Cache rendered pages
        
        # Highlights
        self.highlights: List[TextHighlight] = []
        
        # Text selection
        self.selection_start: Optional[QPoint] = None
        self.selection_end: Optional[QPoint] = None
        self.is_selecting = False
        
        # Word positions for current page (for click-to-select)
        self.word_positions = []  # List of (word, QRect)
        
        # Setup
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        
        # Render first page
        if len(self.doc) > 0:
            self.render_page(0)
    
    def render_page(self, page_num: int, force_refresh: bool = False):
        """
        Render a specific page at current zoom level.
        
        Args:
            page_num: Page index (0-based)
            force_refresh: Skip cache and re-render
        """
        if page_num < 0 or page_num >= len(self.doc):
            return
        
        self.current_page = page_num
        
        # Check cache first
        cache_key = f"{page_num}_{self.zoom_level}"
        if not force_refresh and cache_key in self.page_cache:
            self.page_pixmap = self.page_cache[cache_key]
            self.update_size()
            self.update()
            self.page_changed.emit(page_num)
            return
        
        # Render page with PyMuPDF
        page = self.doc[page_num]
        
        # Calculate zoom matrix
        zoom_matrix = fitz.Matrix(self.zoom_level, self.zoom_level)
        
        # Render to pixmap
        # alpha=False for better performance (no transparency)
        pix = page.get_pixmap(matrix=zoom_matrix, alpha=False)
        
        # Convert PyMuPDF pixmap to QPixmap
        img_data = pix.tobytes("ppm")
        qimage = QImage.fromData(img_data)
        self.page_pixmap = QPixmap.fromImage(qimage)
        
        # Cache the rendered page
        self.page_cache[cache_key] = self.page_pixmap
        
        # Limit cache size (keep only 5 pages)
        if len(self.page_cache) > 5:
            # Remove oldest entries
            keys_to_remove = list(self.page_cache.keys())[:-5]
            for key in keys_to_remove:
                del self.page_cache[key]
        
        # Extract word positions for text selection
        self._extract_word_positions(page)
        
        # Update widget size
        self.update_size()
        self.update()
        
        # Emit signal
        self.page_changed.emit(page_num)
    
    def _extract_word_positions(self, page: fitz.Page):
        """Extract all words with their bounding boxes for selection."""
        self.word_positions = []
        
        # Get text as dictionary with position info
        text_dict = page.get_text("dict")
        
        for block in text_dict["blocks"]:
            if block["type"] == 0:  # Text block
                for line in block["lines"]:
                    for span in line["spans"]:
                        text = span["text"]
                        bbox = span["bbox"]  # (x0, y0, x1, y1)
                        
                        # Convert PDF coordinates to widget coordinates
                        widget_rect = self._pdf_to_widget_coords(bbox)
                        
                        # Split into words
                        words = text.split()
                        if len(words) == 1:
                            self.word_positions.append((text, widget_rect))
                        else:
                            # Approximate word positions (for multi-word spans)
                            word_width = widget_rect.width() / len(words)
                            for i, word in enumerate(words):
                                word_rect = QRect(
                                    widget_rect.x() + int(i * word_width),
                                    widget_rect.y(),
                                    int(word_width),
                                    widget_rect.height()
                                )
                                self.word_positions.append((word, word_rect))
    
    def _pdf_to_widget_coords(self, bbox: Tuple[float, float, float, float]) -> QRect:
        """Convert PDF coordinates to widget coordinates."""
        x0, y0, x1, y1 = bbox
        return QRect(
            int(x0 * self.zoom_level),
            int(y0 * self.zoom_level),
            int((x1 - x0) * self.zoom_level),
            int((y1 - y0) * self.zoom_level)
        )
    
    def update_size(self):
        """Update widget size to match rendered page."""
        if self.page_pixmap:
            self.setFixedSize(self.page_pixmap.size())
    
    def paintEvent(self, event):
        """Draw the PDF page and overlays."""
        if not self.page_pixmap:
            return
        
        painter = QPainter(self)
        
        # Draw page pixmap
        painter.drawPixmap(0, 0, self.page_pixmap)
        
        # Draw highlights
        painter.setOpacity(0.4)
        for highlight in self.highlights:
            painter.fillRect(highlight.rect, highlight.color)
        
        # Draw selection rectangle
        if self.is_selecting and self.selection_start and self.selection_end:
            painter.setOpacity(0.3)
            selection_rect = QRect(self.selection_start, self.selection_end).normalized()
            painter.fillRect(selection_rect, QColor(33, 150, 243))  # Blue
        
        painter.end()
    
    # Zoom Methods
    
    def zoom_in(self):
        """Increase zoom level."""
        if self.zoom_index < len(self.ZOOM_LEVELS) - 1:
            self.zoom_index += 1
            self.zoom_level = self.ZOOM_LEVELS[self.zoom_index]
            self.render_page(self.current_page, force_refresh=True)
    
    def zoom_out(self):
        """Decrease zoom level."""
        if self.zoom_index > 0:
            self.zoom_index -= 1
            self.zoom_level = self.ZOOM_LEVELS[self.zoom_index]
            self.render_page(self.current_page, force_refresh=True)
    
    def set_zoom(self, zoom_level: float):
        """Set specific zoom level."""
        # Find closest zoom level
        closest_idx = min(range(len(self.ZOOM_LEVELS)),
                         key=lambda i: abs(self.ZOOM_LEVELS[i] - zoom_level))
        self.zoom_index = closest_idx
        self.zoom_level = self.ZOOM_LEVELS[closest_idx]
        self.render_page(self.current_page, force_refresh=True)
    
    def zoom_to_fit_width(self, viewport_width: int):
        """Calculate zoom to fit page width to viewport."""
        if self.current_page >= len(self.doc):
            return
        
        page = self.doc[self.current_page]
        page_width = page.rect.width
        
        # Calculate zoom level (with padding)
        target_zoom = (viewport_width - 40) / page_width
        self.zoom_level = max(0.5, min(3.0, target_zoom))  # Clamp between 50% and 300%
        
        # Update zoom index to closest preset
        closest_idx = min(range(len(self.ZOOM_LEVELS)),
                         key=lambda i: abs(self.ZOOM_LEVELS[i] - self.zoom_level))
        self.zoom_index = closest_idx
        
        self.render_page(self.current_page, force_refresh=True)
    
    def zoom_to_fit_page(self, viewport_width: int, viewport_height: int):
        """Calculate zoom to fit entire page in viewport."""
        if self.current_page >= len(self.doc):
            return
        
        page = self.doc[self.current_page]
        page_width = page.rect.width
        page_height = page.rect.height
        
        # Calculate zoom to fit both dimensions
        zoom_width = (viewport_width - 40) / page_width
        zoom_height = (viewport_height - 40) / page_height
        
        self.zoom_level = max(0.5, min(3.0, min(zoom_width, zoom_height)))
        
        # Update zoom index
        closest_idx = min(range(len(self.ZOOM_LEVELS)),
                         key=lambda i: abs(self.ZOOM_LEVELS[i] - self.zoom_level))
        self.zoom_index = closest_idx
        
        self.render_page(self.current_page, force_refresh=True)
    
    def get_zoom_percentage(self) -> int:
        """Get current zoom as percentage (e.g., 100, 150)."""
        return int(self.zoom_level * 100)
    
    # Navigation Methods
    
    def next_page(self):
        """Go to next page."""
        if self.current_page < len(self.doc) - 1:
            self.render_page(self.current_page + 1)
    
    def previous_page(self):
        """Go to previous page."""
        if self.current_page > 0:
            self.render_page(self.current_page - 1)
    
    def goto_page(self, page_num: int):
        """Jump to specific page."""
        self.render_page(page_num)
    
    # Highlight Methods
    
    def highlight_word(self, word: str, color: QColor = QColor(255, 235, 59)):
        """
        Highlight all occurrences of a word on current page.
        
        Args:
            word: Word to highlight
            color: Highlight color (default: yellow)
        """
        self.clear_highlights()
        
        page = self.doc[self.current_page]
        
        # Search for word (case-insensitive for Arabic)
        instances = page.search_for(word)
        
        for inst in instances:
            # Convert to widget coordinates
            widget_rect = self._pdf_to_widget_coords(
                (inst.x0, inst.y0, inst.x1, inst.y1)
            )
            highlight = TextHighlight(widget_rect, color, word)
            self.highlights.append(highlight)
        
        self.update()
    
    def highlight_area(self, rect: QRect, color: QColor = QColor(76, 175, 80)):
        """Add a highlight at specific rectangle."""
        highlight = TextHighlight(rect, color)
        self.highlights.append(highlight)
        self.update()
    
    def clear_highlights(self):
        """Remove all highlights."""
        self.highlights.clear()
        self.update()
    
    # Text Selection Methods
    
    def get_selected_text(self) -> str:
        """Get text within selection rectangle."""
        if not self.selection_start or not self.selection_end:
            return ""
        
        selection_rect = QRect(self.selection_start, self.selection_end).normalized()
        
        # Find words within selection
        selected_words = []
        for word, rect in self.word_positions:
            if selection_rect.intersects(rect):
                selected_words.append(word)
        
        return " ".join(selected_words)
    
    def get_word_at_position(self, pos: QPoint) -> str:
        """Get word at mouse position."""
        for word, rect in self.word_positions:
            if rect.contains(pos):
                return word
        return ""
    
    # Mouse Event Handlers
    
    def mousePressEvent(self, event: QMouseEvent):
        """Start text selection."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_selecting = True
            self.selection_start = event.pos()
            self.selection_end = event.pos()
            self.update()
    
    def mouseMoveEvent(self, event: QMouseEvent):
        """Update selection rectangle."""
        if self.is_selecting:
            self.selection_end = event.pos()
            self.update()
    
    def mouseReleaseEvent(self, event: QMouseEvent):
        """Finish text selection."""
        if event.button() == Qt.MouseButton.LeftButton and self.is_selecting:
            self.is_selecting = False
            
            # Get selected text
            selected = self.get_selected_text()
            if selected:
                self.text_selected.emit(selected)
            
            # Clear selection visuals
            self.selection_start = None
            self.selection_end = None
            self.update()
    
    def wheelEvent(self, event: QWheelEvent):
        """Handle mouse wheel for zoom (with Ctrl) or scroll."""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            # Ctrl + Wheel = Zoom
            delta = event.angleDelta().y()
            if delta > 0:
                self.zoom_in()
            else:
                self.zoom_out()
            event.accept()
        else:
            # Normal scroll - pass to parent
            super().wheelEvent(event)
    
    # Utility Methods
    
    def get_page_count(self) -> int:
        """Get total number of pages."""
        return len(self.doc)
    
    def get_current_page(self) -> int:
        """Get current page number (0-based)."""
        return self.current_page
    
    def get_page_info(self) -> dict:
        """Get information about current page."""
        if self.current_page >= len(self.doc):
            return {}
        
        page = self.doc[self.current_page]
        return {
            "page_num": self.current_page,
            "width": page.rect.width,
            "height": page.rect.height,
            "rotation": page.rotation,
        }
    
    def search_text(self, query: str) -> List[Tuple[int, List[QRect]]]:
        """
        Search for text across all pages.
        
        Args:
            query: Search term
        
        Returns:
            List of (page_num, [rects]) tuples
        """
        results = []
        
        for page_num in range(len(self.doc)):
            page = self.doc[page_num]
            instances = page.search_for(query)
            
            if instances:
                # Convert to widget coordinates (at current zoom)
                widget_rects = [
                    self._pdf_to_widget_coords((inst.x0, inst.y0, inst.x1, inst.y1))
                    for inst in instances
                ]
                results.append((page_num, widget_rects))
        
        return results
    
    def extract_page_text(self, page_num: int = None) -> str:
        """Extract all text from a page."""
        if page_num is None:
            page_num = self.current_page
        
        if page_num < 0 or page_num >= len(self.doc):
            return ""
        
        page = self.doc[page_num]
        return page.get_text("text")
    
    def get_metadata(self) -> dict:
        """Get PDF metadata."""
        return {
            "title": self.doc.metadata.get("title", ""),
            "author": self.doc.metadata.get("author", ""),
            "subject": self.doc.metadata.get("subject", ""),
            "keywords": self.doc.metadata.get("keywords", ""),
            "creator": self.doc.metadata.get("creator", ""),
            "producer": self.doc.metadata.get("producer", ""),
            "creationDate": self.doc.metadata.get("creationDate", ""),
            "modDate": self.doc.metadata.get("modDate", ""),
            "page_count": len(self.doc),
        }
