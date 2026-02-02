"""
PDFThumbnailBar - Sidebar with page thumbnails for quick navigation
Lazy loads thumbnails for performance with large PDFs
"""

from PyQt6.QtWidgets import (
    QWidget, QScrollArea, QVBoxLayout, QLabel, 
    QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize, QThread, pyqtSlot
from PyQt6.QtGui import QPixmap, QPainter, QPen, QColor, QImage
import fitz  # PyMuPDF
from typing import List, Optional


class ThumbnailGeneratorThread(QThread):
    """Background thread for generating thumbnails."""
    
    thumbnail_ready = pyqtSignal(int, QPixmap)  # page_num, pixmap
    
    def __init__(self, doc: fitz.Document, page_numbers: List[int]):
        super().__init__()
        self.doc = doc
        self.page_numbers = page_numbers
        self.thumbnail_size = 0.15  # 15% of original size
    
    def run(self):
        """Generate thumbnails in background."""
        for page_num in self.page_numbers:
            if page_num >= len(self.doc):
                continue
            
            page = self.doc[page_num]
            
            # Render at low resolution for performance
            zoom_matrix = fitz.Matrix(self.thumbnail_size, self.thumbnail_size)
            pix = page.get_pixmap(matrix=zoom_matrix, alpha=False)
            
            # Convert to QPixmap
            img_data = pix.tobytes("ppm")
            qimage = QImage.fromData(img_data)
            pixmap = QPixmap.fromImage(qimage)
            
            # Emit signal
            self.thumbnail_ready.emit(page_num, pixmap)


class ThumbnailItem(QFrame):
    """
    Individual thumbnail item with page preview and number.
    """
    
    clicked = pyqtSignal(int)  # Emits page number
    
    def __init__(self, page_num: int, parent=None):
        super().__init__(parent)
        
        self.page_num = page_num
        self.pixmap: Optional[QPixmap] = None
        self.is_current = False
        self.is_loading = True
        
        # Setup UI
        self.setFixedSize(180, 250)
        self.setFrameShape(QFrame.Shape.Box)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
        # Layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)
        
        # Thumbnail area
        self.thumbnail_label = QLabel()
        self.thumbnail_label.setFixedSize(170, 220)
        self.thumbnail_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumbnail_label.setStyleSheet("""
            QLabel {
                background-color: #F5F5F5;
                border: 1px solid #E0E0E0;
            }
        """)
        layout.addWidget(self.thumbnail_label)
        
        # Page number label
        self.page_label = QLabel(f"صفحة {page_num + 1}")
        self.page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.page_label.setStyleSheet("""
            QLabel {
                font-family: 'Dubai';
                font-size: 14px;
                color: #424242;
                background-color: transparent;
                border: none;
            }
        """)
        layout.addWidget(self.page_label)
        
        # Initial style
        self.update_style()
    
    def set_pixmap(self, pixmap: QPixmap):
        """Set the thumbnail pixmap."""
        self.pixmap = pixmap
        self.is_loading = False
        
        # Scale to fit label while maintaining aspect ratio
        scaled = pixmap.scaled(
            170, 220,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.thumbnail_label.setPixmap(scaled)
        self.update_style()
    
    def set_current(self, is_current: bool):
        """Mark as current page."""
        self.is_current = is_current
        self.update_style()
    
    def update_style(self):
        """Update visual style based on state."""
        if self.is_current:
            # Green border for current page
            self.setStyleSheet("""
                ThumbnailItem {
                    border: 3px solid #2E7D32;
                    border-radius: 4px;
                    background-color: #E8F5E9;
                }
            """)
            self.page_label.setStyleSheet("""
                QLabel {
                    font-family: 'Dubai';
                    font-size: 14px;
                    font-weight: bold;
                    color: #2E7D32;
                    background-color: transparent;
                    border: none;
                }
            """)
        elif self.is_loading:
            # Gray border while loading
            self.setStyleSheet("""
                ThumbnailItem {
                    border: 1px solid #BDBDBD;
                    border-radius: 4px;
                    background-color: white;
                }
            """)
        else:
            # Default border
            self.setStyleSheet("""
                ThumbnailItem {
                    border: 1px solid #E0E0E0;
                    border-radius: 4px;
                    background-color: white;
                }
                ThumbnailItem:hover {
                    border: 2px solid #2E7D32;
                    background-color: #F1F8F4;
                }
            """)
    
    def mousePressEvent(self, event):
        """Handle click."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.page_num)
        super().mousePressEvent(event)


class PDFThumbnailBar(QScrollArea):
    """
    Scrollable sidebar showing thumbnails of all pages.
    Lazy loads thumbnails for performance.
    """
    
    page_clicked = pyqtSignal(int)  # Emits page number when thumbnail clicked
    
    def __init__(self, doc: fitz.Document, parent=None):
        super().__init__(parent)
        
        self.doc = doc
        self.thumbnails: List[ThumbnailItem] = []
        self.current_page = 0
        
        # Generator thread
        self.generator_thread: Optional[ThumbnailGeneratorThread] = None
        
        # Setup UI
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setFixedWidth(200)
        
        # Style
        self.setStyleSheet("""
            QScrollArea {
                background-color: #FAFAFA;
                border: none;
                border-left: 1px solid #E0E0E0;
            }
        """)
        
        # Container widget
        self.container = QWidget()
        self.layout = QVBoxLayout(self.container)
        self.layout.setContentsMargins(10, 10, 10, 10)
        self.layout.setSpacing(15)
        self.layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        
        self.setWidget(self.container)
        
        # Create thumbnail items
        self.create_thumbnails()
        
        # Start generating thumbnails in background
        self.generate_thumbnails()
    
    def create_thumbnails(self):
        """Create placeholder thumbnail items for all pages."""
        for page_num in range(len(self.doc)):
            thumbnail = ThumbnailItem(page_num)
            thumbnail.clicked.connect(self.on_thumbnail_clicked)
            self.layout.addWidget(thumbnail)
            self.thumbnails.append(thumbnail)
        
        # Add stretch at bottom
        self.layout.addStretch()
    
    def generate_thumbnails(self):
        """Start background thread to generate thumbnails."""
        if self.generator_thread and self.generator_thread.isRunning():
            return
        
        # Generate all pages
        page_numbers = list(range(len(self.doc)))
        
        self.generator_thread = ThumbnailGeneratorThread(self.doc, page_numbers)
        self.generator_thread.thumbnail_ready.connect(self.on_thumbnail_ready)
        self.generator_thread.start()
    
    @pyqtSlot(int, QPixmap)
    def on_thumbnail_ready(self, page_num: int, pixmap: QPixmap):
        """Handle thumbnail generated in background."""
        if page_num < len(self.thumbnails):
            self.thumbnails[page_num].set_pixmap(pixmap)
    
    def on_thumbnail_clicked(self, page_num: int):
        """Handle thumbnail click."""
        self.set_current_page(page_num)
        self.page_clicked.emit(page_num)
    
    def set_current_page(self, page_num: int):
        """Highlight current page thumbnail."""
        if page_num < 0 or page_num >= len(self.thumbnails):
            return
        
        # Update previous current
        if 0 <= self.current_page < len(self.thumbnails):
            self.thumbnails[self.current_page].set_current(False)
        
        # Update new current
        self.current_page = page_num
        self.thumbnails[page_num].set_current(True)
        
        # Scroll to current thumbnail
        self.scroll_to_thumbnail(page_num)
    
    def scroll_to_thumbnail(self, page_num: int):
        """Scroll to make thumbnail visible."""
        if page_num < 0 or page_num >= len(self.thumbnails):
            return
        
        thumbnail = self.thumbnails[page_num]
        
        # Calculate vertical position
        y_position = thumbnail.y()
        
        # Scroll to center the thumbnail
        viewport_height = self.viewport().height()
        scroll_to = y_position - (viewport_height // 2) + (thumbnail.height() // 2)
        
        self.verticalScrollBar().setValue(scroll_to)
    
    def get_thumbnail_count(self) -> int:
        """Get total number of thumbnails."""
        return len(self.thumbnails)
    
    def clear_thumbnails(self):
        """Clear all thumbnails (for cleanup)."""
        # Stop generator thread
        if self.generator_thread and self.generator_thread.isRunning():
            self.generator_thread.quit()
            self.generator_thread.wait()
        
        # Remove all thumbnail widgets
        for thumbnail in self.thumbnails:
            thumbnail.deleteLater()
        
        self.thumbnails.clear()
    
    def reload_thumbnails(self):
        """Reload all thumbnails (e.g., after document change)."""
        self.clear_thumbnails()
        self.create_thumbnails()
        self.generate_thumbnails()


class CompactThumbnailBar(QScrollArea):
    """
    Compact horizontal thumbnail bar (for bottom of screen).
    Shows only 5-7 thumbnails at a time.
    """
    
    page_clicked = pyqtSignal(int)
    
    def __init__(self, doc: fitz.Document, parent=None):
        super().__init__(parent)
        
        self.doc = doc
        self.thumbnails: List[ThumbnailItem] = []
        self.current_page = 0
        
        # Setup UI
        self.setWidgetResizable(True)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setFixedHeight(120)
        
        # Style
        self.setStyleSheet("""
            QScrollArea {
                background-color: #FAFAFA;
                border: none;
                border-top: 1px solid #E0E0E0;
            }
        """)
        
        # Container with horizontal layout
        self.container = QWidget()
        from PyQt6.QtWidgets import QHBoxLayout
        self.layout = QHBoxLayout(self.container)
        self.layout.setContentsMargins(10, 5, 10, 5)
        self.layout.setSpacing(10)
        self.layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
        self.setWidget(self.container)
        
        # Create small thumbnails
        self.create_compact_thumbnails()
    
    def create_compact_thumbnails(self):
        """Create small thumbnail items."""
        for page_num in range(len(self.doc)):
            thumbnail = ThumbnailItem(page_num)
            thumbnail.setFixedSize(90, 110)  # Smaller size
            thumbnail.thumbnail_label.setFixedSize(80, 100)
            thumbnail.clicked.connect(self.on_thumbnail_clicked)
            self.layout.addWidget(thumbnail)
            self.thumbnails.append(thumbnail)
    
    def on_thumbnail_clicked(self, page_num: int):
        """Handle thumbnail click."""
        self.set_current_page(page_num)
        self.page_clicked.emit(page_num)
    
    def set_current_page(self, page_num: int):
        """Highlight current page."""
        if page_num < 0 or page_num >= len(self.thumbnails):
            return
        
        # Update previous
        if 0 <= self.current_page < len(self.thumbnails):
            self.thumbnails[self.current_page].set_current(False)
        
        # Update new
        self.current_page = page_num
        self.thumbnails[page_num].set_current(True)
        
        # Scroll horizontally to show current
        self.ensureWidgetVisible(self.thumbnails[page_num])
