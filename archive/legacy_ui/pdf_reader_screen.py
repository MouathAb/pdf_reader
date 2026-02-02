"""
PDFReaderScreen - Complete PDF reader interface with Arabic RTL support
Integrates renderer, thumbnails, toolbar, and analytics tracking
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QScrollArea, QLabel, QMessageBox, QDialog,
    QDialogButtonBox, QTextEdit, QShortcut
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QKeySequence
import fitz  # PyMuPDF
from datetime import datetime
from typing import Optional, List
import sys
import os

# Import components
from .pdf_renderer import PDFRenderer
from .pdf_thumbnails import PDFThumbnailBar
from .pdf_toolbar import PDFToolbar

# Import analytics
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from analytics.local_analytics import LocalAnalytics


class SearchDialog(QDialog):
    """Dialog for searching text in PDF."""
    
    search_requested = pyqtSignal(str)  # Emits search query
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.setWindowTitle("البحث في الملف")
        self.setModal(False)
        self.setFixedSize(400, 150)
        
        # Layout
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        
        # Search label
        label = QLabel("ابحث عن:")
        label.setStyleSheet("font-family: 'Dubai'; font-size: 16px;")
        layout.addWidget(label)
        
        # Search input
        from PyQt6.QtWidgets import QLineEdit
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("أدخل النص للبحث...")
        self.search_input.setStyleSheet("""
            QLineEdit {
                font-family: 'Dubai';
                font-size: 16px;
                padding: 10px;
                border: 2px solid #E0E0E0;
                border-radius: 8px;
            }
            QLineEdit:focus {
                border-color: #2E7D32;
            }
        """)
        self.search_input.returnPressed.connect(self.on_search)
        layout.addWidget(self.search_input)
        
        # Buttons
        button_box = QDialogButtonBox()
        search_btn = button_box.addButton("بحث", QDialogButtonBox.ButtonRole.AcceptRole)
        cancel_btn = button_box.addButton("إلغاء", QDialogButtonBox.ButtonRole.RejectRole)
        
        search_btn.clicked.connect(self.on_search)
        cancel_btn.clicked.connect(self.reject)
        
        button_box.setStyleSheet("""
            QPushButton {
                font-family: 'Dubai';
                font-size: 15px;
                padding: 8px 24px;
                border-radius: 6px;
            }
        """)
        
        layout.addWidget(button_box)
    
    def on_search(self):
        """Emit search signal."""
        query = self.search_input.text().strip()
        if query:
            self.search_requested.emit(query)
            self.accept()


class PDFReaderScreen(QWidget):
    """
    Complete PDF reader screen with all features:
    - PDF rendering with PyMuPDF
    - RTL layout support
    - Page thumbnails sidebar
    - Zoom controls
    - Word highlighting
    - Star/favorite button
    - Analytics tracking
    """
    
    back_clicked = pyqtSignal()
    pdf_referenced = pyqtSignal(int, int)  # (source_pdf_id, target_pdf_id)
    
    def __init__(
        self,
        pdf_id: int,
        pdf_path: str,
        analytics: LocalAnalytics,
        parent=None
    ):
        super().__init__(parent)
        
        self.pdf_id = pdf_id
        self.pdf_path = pdf_path
        self.analytics = analytics
        
        # Session tracking
        self.session_start = datetime.now()
        self.session_id: Optional[int] = None
        self.max_page_reached = 0
        self.visited_pages = set()
        
        # Open PDF document
        try:
            self.doc = fitz.open(pdf_path)
        except Exception as e:
            QMessageBox.critical(
                self,
                "خطأ",
                f"فشل فتح ملف PDF:\n{str(e)}"
            )
            return
        
        # Get PDF metadata
        self.pdf_title = self.doc.metadata.get("title", "") or os.path.basename(pdf_path)
        
        # Set RTL layout direction
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        # Setup UI
        self.init_ui()
        
        # Setup keyboard shortcuts
        self.setup_shortcuts()
        
        # Track analytics - open event
        self.track_open()
        
        # Auto-save session periodically (every 30 seconds)
        self.session_timer = QTimer()
        self.session_timer.timeout.connect(self.update_session)
        self.session_timer.start(30000)  # 30 seconds
    
    def init_ui(self):
        """Initialize user interface."""
        # Main layout
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Toolbar
        self.toolbar = PDFToolbar(
            pdf_id=self.pdf_id,
            total_pages=len(self.doc),
            analytics=self.analytics,
            pdf_title=self.pdf_title
        )
        self.toolbar.back_clicked.connect(self.on_back_clicked)
        self.toolbar.search_clicked.connect(self.show_search_dialog)
        self.toolbar.page_changed.connect(self.on_page_changed)
        self.toolbar.zoom_in_clicked.connect(self.zoom_in)
        self.toolbar.zoom_out_clicked.connect(self.zoom_out)
        self.toolbar.zoom_fit_clicked.connect(self.zoom_fit_width)
        self.toolbar.star_toggled.connect(self.on_star_toggled)
        layout.addWidget(self.toolbar)
        
        # Content area with splitter (horizontal split)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Main viewport (left side - main reading area)
        self.viewport = QScrollArea()
        self.viewport.setWidgetResizable(False)
        self.viewport.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.viewport.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.viewport.setStyleSheet("""
            QScrollArea {
                background-color: #F5F5F5;
                border: none;
            }
        """)
        
        # PDF Renderer
        self.renderer = PDFRenderer(self.doc)
        self.renderer.page_changed.connect(self.on_renderer_page_changed)
        self.renderer.text_selected.connect(self.on_text_selected)
        self.viewport.setWidget(self.renderer)
        
        # Thumbnail bar (right side for RTL)
        self.thumbnail_bar = PDFThumbnailBar(self.doc)
        self.thumbnail_bar.page_clicked.connect(self.goto_page)
        
        # Add to splitter (left widget first, then right widget)
        self.splitter.addWidget(self.viewport)
        self.splitter.addWidget(self.thumbnail_bar)
        
        # Set splitter sizes: 80% viewport, 20% thumbnails
        total_width = 1000  # Default estimate
        self.splitter.setSizes([int(total_width * 0.8), int(total_width * 0.2)])
        
        layout.addWidget(self.splitter)
        
        # Status bar (optional - shows reading progress)
        self.create_status_bar()
    
    def create_status_bar(self):
        """Create bottom status bar with reading progress."""
        from PyQt6.QtWidgets import QProgressBar
        
        status_widget = QWidget()
        status_widget.setFixedHeight(40)
        status_widget.setStyleSheet("""
            QWidget {
                background-color: white;
                border-top: 1px solid #E0E0E0;
            }
        """)
        
        status_layout = QHBoxLayout(status_widget)
        status_layout.setContentsMargins(16, 8, 16, 8)
        
        # Reading progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximum(len(self.doc))
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #E0E0E0;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background-color: #2E7D32;
                border-radius: 4px;
            }
        """)
        status_layout.addWidget(self.progress_bar, stretch=1)
        
        # Progress label
        self.progress_label = QLabel()
        self.progress_label.setStyleSheet("""
            QLabel {
                font-family: 'Dubai';
                font-size: 14px;
                color: #757575;
                margin-right: 16px;
            }
        """)
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        status_layout.addWidget(self.progress_label)
        
        # Add to main layout
        self.layout().addWidget(status_widget)
        
        # Update initial progress
        self.update_progress()
    
    def setup_shortcuts(self):
        """Setup keyboard shortcuts."""
        # Page navigation
        QShortcut(QKeySequence(Qt.Key.Key_Left), self).activated.connect(self.next_page)  # RTL: left = next
        QShortcut(QKeySequence(Qt.Key.Key_Right), self).activated.connect(self.previous_page)  # RTL: right = prev
        QShortcut(QKeySequence(Qt.Key.Key_Home), self).activated.connect(lambda: self.goto_page(0))
        QShortcut(QKeySequence(Qt.Key.Key_End), self).activated.connect(lambda: self.goto_page(len(self.doc) - 1))
        QShortcut(QKeySequence(Qt.Key.Key_PageUp), self).activated.connect(self.previous_page)
        QShortcut(QKeySequence(Qt.Key.Key_PageDown), self).activated.connect(self.next_page)
        
        # Zoom
        QShortcut(QKeySequence.StandardKey.ZoomIn, self).activated.connect(self.zoom_in)
        QShortcut(QKeySequence.StandardKey.ZoomOut, self).activated.connect(self.zoom_out)
        QShortcut(QKeySequence("Ctrl+0"), self).activated.connect(self.zoom_reset)
        
        # Search
        QShortcut(QKeySequence.StandardKey.Find, self).activated.connect(self.show_search_dialog)
        
        # Fullscreen
        QShortcut(QKeySequence(Qt.Key.Key_F11), self).activated.connect(self.toggle_fullscreen)
    
    # Navigation Methods
    
    def goto_page(self, page_num: int):
        """Jump to specific page."""
        self.renderer.goto_page(page_num)
        self.toolbar.set_page(page_num)
        self.thumbnail_bar.set_current_page(page_num)
        
        # Track page visit
        self.visited_pages.add(page_num)
        if page_num > self.max_page_reached:
            self.max_page_reached = page_num
    
    def next_page(self):
        """Go to next page."""
        self.renderer.next_page()
    
    def previous_page(self):
        """Go to previous page."""
        self.renderer.previous_page()
    
    def on_page_changed(self, page_num: int):
        """Handle page change from toolbar."""
        self.goto_page(page_num)
    
    def on_renderer_page_changed(self, page_num: int):
        """Handle page change from renderer."""
        self.toolbar.set_page(page_num)
        self.thumbnail_bar.set_current_page(page_num)
        self.update_progress()
        
        # Track visit
        self.visited_pages.add(page_num)
        if page_num > self.max_page_reached:
            self.max_page_reached = page_num
    
    # Zoom Methods
    
    def zoom_in(self):
        """Increase zoom level."""
        self.renderer.zoom_in()
        self.toolbar.set_zoom(self.renderer.get_zoom_percentage())
    
    def zoom_out(self):
        """Decrease zoom level."""
        self.renderer.zoom_out()
        self.toolbar.set_zoom(self.renderer.get_zoom_percentage())
    
    def zoom_fit_width(self):
        """Fit page width to viewport."""
        viewport_width = self.viewport.viewport().width()
        self.renderer.zoom_to_fit_width(viewport_width)
        self.toolbar.set_zoom(self.renderer.get_zoom_percentage())
    
    def zoom_reset(self):
        """Reset zoom to 100%."""
        self.renderer.set_zoom(1.0)
        self.toolbar.set_zoom(100)
    
    # Search Methods
    
    def show_search_dialog(self):
        """Show search dialog."""
        dialog = SearchDialog(self)
        dialog.search_requested.connect(self.search_text)
        dialog.exec()
    
    def search_text(self, query: str):
        """Search for text in PDF."""
        # Clear previous highlights
        self.renderer.clear_highlights()
        
        # Search current page first
        current_page = self.renderer.get_current_page()
        self.renderer.highlight_word(query)
        
        # Show result message
        from PyQt6.QtGui import QColor
        results = self.renderer.search_text(query)
        total_results = sum(len(rects) for _, rects in results)
        
        if total_results > 0:
            QMessageBox.information(
                self,
                "نتائج البحث",
                f"تم العثور على {total_results} نتيجة في {len(results)} صفحة"
            )
        else:
            QMessageBox.information(
                self,
                "نتائج البحث",
                "لم يتم العثور على نتائج"
            )
    
    def on_text_selected(self, text: str):
        """Handle text selection."""
        # Could show context menu or copy to clipboard
        print(f"Selected text: {text}")
    
    # Analytics Methods
    
    def track_open(self):
        """Track PDF open event."""
        try:
            self.analytics.track_open(self.pdf_id)
            self.session_id = self.analytics.start_reading_session(self.pdf_id)
        except Exception as e:
            print(f"Analytics tracking error: {e}")
    
    def track_close(self):
        """Track PDF close event."""
        try:
            # Calculate duration
            duration = (datetime.now() - self.session_start).total_seconds()
            
            # Calculate completion percentage
            completion = (self.max_page_reached + 1) / len(self.doc) * 100
            
            # Track close
            self.analytics.track_close(self.pdf_id, int(duration))
            
            # End reading session
            if self.session_id:
                self.analytics.end_reading_session(
                    session_id=self.session_id,
                    pages_viewed=len(self.visited_pages),
                    max_page_reached=self.max_page_reached,
                    completion_percentage=completion
                )
        except Exception as e:
            print(f"Analytics tracking error: {e}")
    
    def update_session(self):
        """Update reading session (called periodically)."""
        try:
            if self.session_id:
                # Update session in database
                duration = (datetime.now() - self.session_start).total_seconds()
                completion = (self.max_page_reached + 1) / len(self.doc) * 100
                
                self.analytics.db.execute("""
                    UPDATE reading_sessions
                    SET duration_seconds = ?,
                        pages_viewed = ?,
                        max_page_reached = ?,
                        completion_percentage = ?
                    WHERE id = ?
                """, (int(duration), len(self.visited_pages), 
                      self.max_page_reached, completion, self.session_id))
                self.analytics.db.commit()
        except Exception as e:
            print(f"Session update error: {e}")
    
    def on_star_toggled(self, is_starred: bool):
        """Handle star button toggle."""
        # Analytics already tracked in StarButton
        # Could show notification or update UI
        pass
    
    # UI Methods
    
    def update_progress(self):
        """Update reading progress display."""
        current_page = self.renderer.get_current_page()
        total_pages = len(self.doc)
        
        # Update progress bar
        self.progress_bar.setValue(current_page + 1)
        
        # Update label
        pages_read = len(self.visited_pages)
        progress_pct = int((current_page + 1) / total_pages * 100)
        self.progress_label.setText(
            f"صفحة {current_page + 1} من {total_pages} • {pages_read} صفحة مقروءة • {progress_pct}%"
        )
    
    def on_back_clicked(self):
        """Handle back button."""
        self.back_clicked.emit()
    
    def toggle_fullscreen(self):
        """Toggle fullscreen mode."""
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()
    
    # Cleanup
    
    def closeEvent(self, event):
        """Handle window close."""
        # Stop session timer
        self.session_timer.stop()
        
        # Track close
        self.track_close()
        
        # Close PDF document
        self.doc.close()
        
        super().closeEvent(event)
    
    # Public Methods
    
    def load_with_search(self, search_term: str, page_num: int = 0):
        """Load PDF with search term highlighted on specific page."""
        self.goto_page(page_num)
        self.search_text(search_term)
    
    def get_current_page(self) -> int:
        """Get current page number (0-based)."""
        return self.renderer.get_current_page()
    
    def get_reading_stats(self) -> dict:
        """Get reading session statistics."""
        duration = (datetime.now() - self.session_start).total_seconds()
        completion = (self.max_page_reached + 1) / len(self.doc) * 100
        
        return {
            "duration_seconds": int(duration),
            "pages_viewed": len(self.visited_pages),
            "max_page_reached": self.max_page_reached,
            "completion_percentage": completion,
            "current_page": self.renderer.get_current_page(),
            "total_pages": len(self.doc),
        }
