"""PDF viewer component with search highlighting and AI summary."""

import fitz  # PyMuPDF
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QLabel, QScrollArea, QSpinBox, QToolBar, QToolButton, QFrame
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QRectF, QSize, QPointF
from PyQt6.QtGui import QPixmap, QImage, QPainter, QPen, QColor, QFont, QIcon, QPolygonF
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


def create_icon(icon_type, color="white", size=32):
    """Create a simple icon as QIcon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    
    pen = QPen(QColor(color))
    pen.setWidth(3)
    painter.setPen(pen)
    
    if icon_type == "zoom_out":
        # Draw minus sign
        painter.drawLine(8, size//2, size-8, size//2)
    elif icon_type == "zoom_in":
        # Draw plus sign
        painter.drawLine(8, size//2, size-8, size//2)
        painter.drawLine(size//2, 8, size//2, size-8)
    elif icon_type == "fit_width":
        # Draw arrows pointing left and right
        painter.drawLine(4, size//2, size-4, size//2)
        # Left arrow
        painter.drawLine(4, size//2, 8, size//2-4)
        painter.drawLine(4, size//2, 8, size//2+4)
        # Right arrow
        painter.drawLine(size-4, size//2, size-8, size//2-4)
        painter.drawLine(size-4, size//2, size-8, size//2+4)
    elif icon_type == "star":
        # Draw star perfectly centered
        import math
        painter.setBrush(QColor(color))
        painter.setPen(Qt.PenStyle.NoPen)
        
        center_x = size / 2.0
        center_y = size / 2.0
        outer_radius = size * 0.4
        inner_radius = size * 0.16
        
        points = []
        for i in range(10):
            angle = math.pi * 2 * i / 10 - math.pi / 2
            radius = outer_radius if i % 2 == 0 else inner_radius
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            points.append(QPointF(x, y))
        
        painter.drawPolygon(QPolygonF(points))
    elif icon_type == "grid":
        # Draw 2x2 grid
        spacing = size // 3
        for i in range(2):
            for j in range(2):
                x = spacing // 2 + i * spacing
                y = spacing // 2 + j * spacing
                painter.fillRect(x, y, spacing - 4, spacing - 4, QColor(color))
    elif icon_type == "list":
        # Draw horizontal lines
        for i in range(3):
            y = size // 4 + i * (size // 4)
            painter.drawLine(4, y, size - 4, y)
    
    painter.end()
    return QIcon(pixmap)


class PDFViewer(QWidget):
    """Built-in PDF viewer with continuous scrolling, search highlighting, and AI summary."""
    
    page_changed = pyqtSignal(int)  # Emit when visible page changes
    
    def __init__(self, stats_tracker, llm_service, db_manager):
        """Initialize PDF viewer.
        
        Args:
            stats_tracker: StatsTracker instance
            llm_service: LLMService instance for AI summaries
            db_manager: DatabaseManager instance
        """
        super().__init__()
        self.stats_tracker = stats_tracker
        self.llm_service = llm_service
        self.db_manager = db_manager
        self.current_pdf_path = None
        self.current_pdf_id = None
        self.current_pdf_text = None
        self.current_page = 0
        self.doc = None
        self.page_count = 0
        
        # Highlight positions: {page_number: [{'word', 'position', 'length'}, ...]}
        self.highlight_positions = {}
        
        # Zoom level
        self.zoom_level = 1.5
        
        # Store page widgets for continuous scrolling
        self.page_widgets = []
        
        # Timer for tracking read time
        self.read_timer = QTimer()
        self.read_timer.timeout.connect(self.update_read_time)
        self.read_start_time = None
        
        # AI summary panel
        self.summary_panel = None
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI."""
        # Main horizontal layout to hold PDF viewer and summary panel
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        self.setLayout(main_layout)
        
        # Left side: PDF viewer
        viewer_widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        viewer_widget.setLayout(layout)
        
        # Subjects panel at top
        self.subjects_panel = QFrame()
        self.subjects_panel.setObjectName("SubjectsPanel")
        self.subjects_panel.setStyleSheet("""
            QFrame#SubjectsPanel {
                background-color: #f8f9fa;
                border-bottom: 2px solid #e0e0e0;
                padding: 12px 20px;
            }
        """)
        subjects_layout = QHBoxLayout(self.subjects_panel)
        subjects_layout.setSpacing(12)
        subjects_layout.setContentsMargins(20, 12, 20, 12)
        
        subjects_label = QLabel("🏷️ المواضيع:")
        subjects_label.setStyleSheet("font-weight: 600; font-size: 13px; color: #333;")
        subjects_layout.addWidget(subjects_label)
        
        # Subjects tags container
        self.subjects_container = QWidget()
        self.subjects_tags_layout = QHBoxLayout(self.subjects_container)
        self.subjects_tags_layout.setSpacing(8)
        self.subjects_tags_layout.setContentsMargins(0, 0, 0, 0)
        subjects_layout.addWidget(self.subjects_container)
        
        subjects_layout.addStretch()
        
        # Manage subjects button
        manage_subjects_btn = QPushButton("✏️ إدارة")
        manage_subjects_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        manage_subjects_btn.setStyleSheet("""
            QPushButton {
                background-color: #007acc;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 16px;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #005a9e;
            }
        """)
        manage_subjects_btn.clicked.connect(self._manage_subjects)
        subjects_layout.addWidget(manage_subjects_btn)
        
        self.subjects_panel.hide()  # Hidden until PDF is loaded
        layout.addWidget(self.subjects_panel)
        
        # Toolbar with modern design
        toolbar = QFrame()
        toolbar.setStyleSheet("""
            QFrame {
                background-color: #2d2d30;
                border-bottom: 2px solid #007acc;
                padding: 8px;
            }
        """)
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setSpacing(10)
        
        # Page navigation
        prev_btn = QPushButton("◀️ السابقة")
        prev_btn.setToolTip("الصفحة السابقة")
        prev_btn.clicked.connect(self.prev_page)
        prev_btn.setMinimumWidth(100)
        prev_btn.setFixedHeight(40)
        prev_btn.setStyleSheet("""
            QPushButton {
                background-color: #3e3e42;
                color: white;
                border: none;
                border-radius: 4px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #007acc;
            }
            QPushButton:pressed {
                background-color: #005a9e;
            }
        """)
        toolbar_layout.addWidget(prev_btn)
        
        # Page indicator
        page_info_container = QFrame()
        page_info_container.setStyleSheet("""
            QFrame {
                background-color: #3e3e42;
                border-radius: 4px;
                padding: 5px 10px;
            }
        """)
        page_info_layout = QHBoxLayout(page_info_container)
        page_info_layout.setSpacing(5)
        page_info_layout.setContentsMargins(10, 5, 10, 5)
        
        page_label = QLabel("صفحة")
        page_label.setStyleSheet("color: #d0d0d0; font-size: 12px;")
        page_info_layout.addWidget(page_label)
        
        self.page_input = QSpinBox()
        self.page_input.setMinimum(1)
        self.page_input.setValue(1)
        self.page_input.setMaximum(1)
        self.page_input.valueChanged.connect(self.go_to_page)
        self.page_input.setStyleSheet("""
            QSpinBox {
                background-color: #252526;
                color: white;
                border: 1px solid #007acc;
                border-radius: 3px;
                padding: 5px;
                min-width: 60px;
                font-size: 12px;
                font-weight: bold;
            }
            QSpinBox::up-button, QSpinBox::down-button {
                background-color: #007acc;
                width: 16px;
            }
            QSpinBox::up-button:hover, QSpinBox::down-button:hover {
                background-color: #005a9e;
            }
        """)
        page_info_layout.addWidget(self.page_input)
        
        of_label = QLabel("من")
        of_label.setStyleSheet("color: #d0d0d0; font-size: 12px;")
        page_info_layout.addWidget(of_label)
        
        self.total_pages_label = QLabel("0")
        self.total_pages_label.setStyleSheet("color: white; font-size: 12px; font-weight: bold;")
        page_info_layout.addWidget(self.total_pages_label)
        
        toolbar_layout.addWidget(page_info_container)
        
        # Next page
        next_btn = QPushButton("التالية ▶️")
        next_btn.setToolTip("الصفحة التالية")
        next_btn.clicked.connect(self.next_page)
        next_btn.setMinimumWidth(100)
        next_btn.setFixedHeight(40)
        next_btn.setStyleSheet(prev_btn.styleSheet())
        toolbar_layout.addWidget(next_btn)
        
        toolbar_layout.addStretch()
        
        # Zoom controls
        zoom_out_btn = QPushButton()
        zoom_out_btn.setIcon(create_icon("zoom_out", "white", 32))
        zoom_out_btn.setIconSize(QSize(24, 24))
        zoom_out_btn.setToolTip("تصغير (Zoom Out)")
        zoom_out_btn.clicked.connect(self.zoom_out)
        zoom_out_btn.setFixedSize(40, 40)
        zoom_out_btn.setStyleSheet("""
            QPushButton {
                background-color: #3e3e42;
                border: none;
                border-radius: 4px;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #007acc;
            }
        """)
        toolbar_layout.addWidget(zoom_out_btn)
        
        self.zoom_label = QLabel("150%")
        self.zoom_label.setMinimumWidth(70)
        self.zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.zoom_label.setStyleSheet("""
            color: white;
            font-size: 13px;
            font-weight: bold;
            background-color: #3e3e42;
            border-radius: 4px;
            padding: 8px;
        """)
        toolbar_layout.addWidget(self.zoom_label)
        
        zoom_in_btn = QPushButton()
        zoom_in_btn.setIcon(create_icon("zoom_in", "white", 32))
        zoom_in_btn.setIconSize(QSize(24, 24))
        zoom_in_btn.setToolTip("تكبير (Zoom In)")
        zoom_in_btn.clicked.connect(self.zoom_in)
        zoom_in_btn.setFixedSize(40, 40)
        zoom_in_btn.setStyleSheet("""
            QPushButton {
                background-color: #3e3e42;
                border: none;
                border-radius: 4px;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #007acc;
            }
        """)
        toolbar_layout.addWidget(zoom_in_btn)
        
        # Fit width button
        fit_width_btn = QPushButton()
        fit_width_btn.setIcon(create_icon("fit_width", "white", 32))
        fit_width_btn.setIconSize(QSize(24, 24))
        fit_width_btn.setToolTip("ملائمة العرض (Fit Width)")
        fit_width_btn.clicked.connect(self.fit_to_width)
        fit_width_btn.setFixedSize(40, 40)
        fit_width_btn.setStyleSheet("""
            QPushButton {
                background-color: #3e3e42;
                border: none;
                border-radius: 4px;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #007acc;
            }
        """)
        toolbar_layout.addWidget(fit_width_btn)
        
        toolbar_layout.addStretch()
        
        # Folder location button
        self.folder_btn = QPushButton("📍")
        self.folder_btn.setFixedSize(40, 40)
        self.folder_btn.setToolTip("إظهار في المجلد (Show in folder)")
        self.folder_btn.clicked.connect(self._open_folder_location)
        self.folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.folder_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px;
                font-size: 18px;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.1);
            }
            QPushButton:pressed {
                background-color: rgba(255, 255, 255, 0.2);
            }
        """)
        toolbar_layout.addWidget(self.folder_btn)
        
        # Toggle AI Summary button
        self.toggle_summary_btn = QPushButton("🤖")
        self.toggle_summary_btn.setFixedSize(40, 40)
        self.toggle_summary_btn.setToolTip("إظهار/إخفاء ملخص AI (Toggle AI Summary)")
        self.toggle_summary_btn.clicked.connect(self._toggle_summary_panel)
        self.toggle_summary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_summary_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px;
                font-size: 18px;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.1);
            }
            QPushButton:pressed {
                background-color: rgba(255, 255, 255, 0.2);
            }
        """)
        toolbar_layout.addWidget(self.toggle_summary_btn)
        
        # Star button - just icon, no background
        self.star_btn = QPushButton()
        self.star_btn.setFlat(True)
        self.star_icon_normal = create_icon("star", "#ffc107", 32)
        self.star_icon_hover = create_icon("star", "#ffffff", 32)
        self.star_btn.setIcon(self.star_icon_normal)
        self.star_btn.setIconSize(QSize(32, 32))
        self.star_btn.setToolTip("إضافة إلى المفضلة (Favorite)")
        self.star_btn.clicked.connect(self.toggle_star)
        self.star_btn.setFixedSize(32, 32)
        self.star_btn.setStyleSheet("""
            QPushButton {
                background: none;
                background-color: transparent;
                border: none;
                padding: 0px;
                margin: 0px;
            }
            QPushButton:hover {
                background: none;
                background-color: transparent;
            }
            QPushButton:pressed {
                background: none;
                background-color: transparent;
            }
        """)
        self.star_btn.enterEvent = lambda e: self.star_btn.setIcon(self.star_icon_hover)
        self.star_btn.leaveEvent = lambda e: self.star_btn.setIcon(self.star_icon_normal)
        toolbar_layout.addWidget(self.star_btn)
        
        layout.addWidget(toolbar)
        
        # Continuous scroll area for all pages
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: #3e3e42;
                border: none;
            }
        """)
        
        # Container for all pages
        self.pages_container = QWidget()
        self.pages_layout = QVBoxLayout(self.pages_container)
        self.pages_layout.setSpacing(20)
        self.pages_layout.setContentsMargins(20, 20, 20, 20)
        self.pages_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
        
        self.scroll_area.setWidget(self.pages_container)
        self.scroll_area.verticalScrollBar().valueChanged.connect(self._on_scroll)
        
        layout.addWidget(self.scroll_area)
        
        # Add viewer widget to main layout
        main_layout.addWidget(viewer_widget)
        
        # Right side: AI Summary Panel
        from .ai_summary_panel import AISummaryPanel
        self.summary_panel = AISummaryPanel(self.llm_service, self.db_manager)
        main_layout.addWidget(self.summary_panel)
    
    def _on_scroll(self, value):
        """Track which page is currently visible."""
        if not self.page_widgets:
            return
        
        # Find the page widget that's most visible in the viewport
        viewport_center = self.scroll_area.viewport().height() // 2
        scroll_pos = value + viewport_center
        
        current_pos = 0
        for i, page_widget in enumerate(self.page_widgets):
            widget_height = page_widget.height() + 20  # Include spacing
            if current_pos <= scroll_pos < current_pos + widget_height:
                if self.current_page != i:
                    self.current_page = i
                    self.page_input.blockSignals(True)
                    self.page_input.setValue(i + 1)
                    self.page_input.blockSignals(False)
                    self.page_changed.emit(i + 1)
                break
            current_pos += widget_height
    
    def load_pdf(self, pdf_path: str, pdf_id: int, 
                highlight_positions: Dict[int, List[Dict]] = None):
        """Load PDF file with optional highlighting and display all pages.
        
        Args:
            pdf_path: Path to PDF file
            pdf_id: PDF ID
            highlight_positions: Dict mapping page_number to list of word positions
        """
        try:
            # Close previous PDF
            if self.doc:
                self.doc.close()
            
            # End previous read session
            if self.current_pdf_id:
                self.stats_tracker.end_read_session(self.current_pdf_id)
            
            # Clear previous pages
            self._clear_pages()
            
            # Open new PDF
            self.doc = fitz.open(pdf_path)
            self.current_pdf_path = pdf_path
            self.current_pdf_id = pdf_id
            self.current_page = 0
            self.page_count = len(self.doc)
            
            # Store highlight positions
            self.highlight_positions = highlight_positions or {}
            
            # Update page controls
            self.page_input.setMaximum(self.page_count)
            self.page_input.setValue(1)
            self.total_pages_label.setText(str(self.page_count))
            
            # Track open event (for recent PDFs tracking)
            self.stats_tracker.track_open(pdf_id)
            
            # Start read session (tracks time spent, not just opens)
            self.stats_tracker.start_read_session(pdf_id)
            self.read_timer.start(1000)
            
            # Display all pages
            self._display_all_pages()
            
            # Update star button state
            self._update_star_button()
            
            # Load and display subjects
            self._load_subjects()
            
            # Extract text and trigger AI summary
            self._extract_and_summarize()
            
            self.subjects_panel.show()
            
            # Scroll to first highlight if available
            if self.highlight_positions:
                first_highlight_page = min(self.highlight_positions.keys())
                self.go_to_page(first_highlight_page)
            
            logger.info(f"Loaded PDF: {pdf_path} ({self.page_count} pages) with {len(self.highlight_positions)} highlighted pages")
        
        except Exception as e:
            logger.error(f"Error loading PDF: {e}")
            error_label = QLabel(f"خطأ في تحميل PDF:\n{e}")
            error_label.setStyleSheet("color: white; padding: 20px;")
            error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.pages_layout.addWidget(error_label)
    
    def _clear_pages(self):
        """Clear all page widgets."""
        while self.pages_layout.count():
            item = self.pages_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.page_widgets.clear()
    
    def _display_all_pages(self):
        """Display all pages in continuous scrolling view."""
        if not self.doc:
            return
        
        logger.info(f"Rendering {self.page_count} pages...")
        
        for page_idx in range(self.page_count):
            page_num = page_idx + 1
            
            # Create frame for page
            page_frame = QFrame()
            page_frame.setStyleSheet("""
                QFrame {
                    background-color: #f9f6ed;
                    border: 1px solid #c9c4b8;
                    border-radius: 4px;
                }
            """)
            page_frame_layout = QVBoxLayout(page_frame)
            page_frame_layout.setContentsMargins(0, 0, 0, 0)
            page_frame_layout.setSpacing(0)
            
            # Page number badge
            page_badge = QLabel(f"صفحة {page_num}")
            page_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            page_badge.setStyleSheet("""
                QLabel {
                    background-color: #007acc;
                    color: white;
                    padding: 6px;
                    font-size: 11px;
                    font-weight: bold;
                    border-radius: 0px;
                }
            """)
            page_frame_layout.addWidget(page_badge)
            
            # Render page
            page_label = self._render_page(page_idx)
            page_frame_layout.addWidget(page_label)
            
            # Add to layout
            self.pages_layout.addWidget(page_frame)
            self.page_widgets.append(page_frame)
        
        logger.info(f"Successfully rendered all {self.page_count} pages")
    
    def _render_page(self, page_idx: int) -> QLabel:
        """Render a single page.
        
        Args:
            page_idx: Page index (0-based)
            
        Returns:
            QLabel with rendered page
        """
        page = self.doc[page_idx]
        page_num = page_idx + 1
        
        # Apply highlights if available
        if page_num in self.highlight_positions:
            self._apply_highlights(page, self.highlight_positions[page_num])
        
        # Render page
        mat = fitz.Matrix(self.zoom_level, self.zoom_level)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        
        # Convert to QPixmap
        img_format = QImage.Format.Format_RGB888
        img = QImage(pix.samples, pix.width, pix.height, 
                    pix.stride, img_format)
        pixmap = QPixmap.fromImage(img)
        
        # Create label
        page_label = QLabel()
        page_label.setPixmap(pixmap)
        page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        return page_label
    
    def display_page(self):
        """Refresh current page display (for backward compatibility)."""
        if self.page_widgets and 0 <= self.current_page < len(self.page_widgets):
            # Just update the specific page
            page_frame = self.page_widgets[self.current_page]
            # Find the page label in the frame
            page_label = page_frame.findChild(QLabel, "", Qt.FindChildOption.FindDirectChildrenOnly)
            if page_label and page_label.text() != f"صفحة {self.current_page + 1}":
                new_page_label = self._render_page(self.current_page)
                # Replace the old label
                layout = page_frame.layout()
                layout.replaceWidget(layout.itemAt(1).widget(), new_page_label)
                layout.itemAt(1).widget().deleteLater()
            
            # Emit page changed signal
            self.page_changed.emit(self.current_page + 1)
            
            logger.debug(f"Refreshed page {self.current_page + 1}")
    
    def _apply_highlights(self, page: fitz.Page, positions: List[Dict]):
        """Apply highlight annotations to page.
        
        Args:
            page: PyMuPDF page object
            positions: List of word positions to highlight
        """
        # Remove existing highlights
        for annot in page.annots():
            if annot.type[0] == 8:  # Highlight annotation
                page.delete_annot(annot)
        
        # Add new highlights
        for pos_info in positions:
            word = pos_info['word']
            
            # Search for word instances on page
            instances = page.search_for(word)
            
            for inst in instances:
                # Add yellow highlight
                highlight = page.add_highlight_annot(inst)
                highlight.set_colors({"stroke": (1, 1, 0)})  # Yellow
                highlight.update()
        
        logger.debug(f"Applied {len(positions)} highlights to page")
    
    def next_page(self):
        """Scroll to next page."""
        if self.current_page < self.page_count - 1:
            self.go_to_page(self.current_page + 2)  # +2 because go_to_page expects 1-indexed
    
    def prev_page(self):
        """Scroll to previous page."""
        if self.current_page > 0:
            self.go_to_page(self.current_page)  # current_page is already the previous one (0-indexed)
    
    def go_to_page(self, page_num: int):
        """Scroll to specific page.
        
        Args:
            page_num: Page number (1-indexed)
        """
        if 1 <= page_num <= self.page_count:
            page_idx = page_num - 1
            
            if page_idx < len(self.page_widgets):
                # Calculate scroll position for this page
                scroll_pos = 0
                for i in range(page_idx):
                    scroll_pos += self.page_widgets[i].height() + 20  # Include spacing
                
                # Scroll to page
                self.scroll_area.verticalScrollBar().setValue(scroll_pos)
                
                # Update current page
                self.current_page = page_idx
                self.page_input.blockSignals(True)
                self.page_input.setValue(page_num)
                self.page_input.blockSignals(False)
                self.page_changed.emit(page_num)
    
    def zoom_in(self):
        """Increase zoom level and re-render all pages."""
        self.zoom_level = min(3.0, self.zoom_level + 0.25)
        self.zoom_label.setText(f"{int(self.zoom_level * 100)}%")
        self._refresh_all_pages()
    
    def zoom_out(self):
        """Decrease zoom level and re-render all pages."""
        self.zoom_level = max(0.5, self.zoom_level - 0.25)
        self.zoom_label.setText(f"{int(self.zoom_level * 100)}%")
        self._refresh_all_pages()
    
    def fit_to_width(self):
        """Fit pages to viewport width."""
        if not self.doc or not self.page_count:
            return
        
        # Get first page dimensions
        page = self.doc[0]
        page_width = page.rect.width
        viewport_width = self.scroll_area.viewport().width() - 60  # Account for margins
        
        # Calculate zoom level
        self.zoom_level = viewport_width / page_width
        self.zoom_level = max(0.5, min(3.0, self.zoom_level))
        self.zoom_label.setText(f"{int(self.zoom_level * 100)}%")
        self._refresh_all_pages()
    
    def _refresh_all_pages(self):
        """Re-render all pages with new zoom level."""
        if not self.doc or not self.page_widgets:
            return
        
        # Store current scroll position ratio
        scrollbar = self.scroll_area.verticalScrollBar()
        scroll_ratio = scrollbar.value() / max(1, scrollbar.maximum()) if scrollbar.maximum() > 0 else 0
        
        # Re-render each page
        for page_idx, page_frame in enumerate(self.page_widgets):
            new_page_label = self._render_page(page_idx)
            
            # Replace the page label in the frame
            layout = page_frame.layout()
            if layout.count() > 1:
                old_widget = layout.itemAt(1).widget()
                layout.replaceWidget(old_widget, new_page_label)
                old_widget.deleteLater()
        
        # Restore scroll position
        QTimer.singleShot(100, lambda: scrollbar.setValue(int(scroll_ratio * scrollbar.maximum())))
    
    def toggle_star(self):
        """Toggle star status."""
        if not self.current_pdf_id:
            return
        
        try:
            # Check if already starred
            cursor = self.stats_tracker.db.execute(
                "SELECT id FROM starred_pdfs WHERE pdf_id = ?",
                (self.current_pdf_id,)
            )
            is_starred = cursor.fetchone() is not None
            
            if is_starred:
                # Unstar
                self.stats_tracker.db.execute(
                    "DELETE FROM starred_pdfs WHERE pdf_id = ?",
                    (self.current_pdf_id,)
                )
                self.star_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #3e3e42;
                        color: #999;
                        border: none;
                        border-radius: 4px;
                        font-size: 20px;
                    }
                    QPushButton:hover {
                        background-color: #ffc107;
                        color: white;
                    }
                """)
                self.star_btn.setToolTip("إضافة إلى المفضلة")
            else:
                # Star
                self.stats_tracker.db.execute(
                    "INSERT INTO starred_pdfs (pdf_id) VALUES (?)",
                    (self.current_pdf_id,)
                )
                self.star_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #ffc107;
                        color: white;
                        border: none;
                        border-radius: 4px;
                        font-size: 20px;
                    }
                    QPushButton:hover {
                        background-color: #ffca28;
                    }
                """)
                self.star_btn.setToolTip("إزالة من المفضلة")
            
            self.stats_tracker.db.commit()
            
        except Exception as e:
            logger.error(f"Error toggling star: {e}")
    
    def _open_folder_location(self):
        """Open the folder containing the current PDF file."""
        import subprocess
        import platform
        import os
        from PyQt6.QtWidgets import QMessageBox
        
        if not self.current_pdf_path:
            QMessageBox.warning(self, "خطأ", "لا يوجد ملف مفتوح حالياً")
            return
        
        if not os.path.exists(self.current_pdf_path):
            QMessageBox.warning(self, "خطأ", "الملف غير موجود في الموقع المحدد")
            return
        
        try:
            system = platform.system()
            if system == "Windows":
                # Windows: Open Explorer and select the file
                subprocess.run(['explorer', '/select,', os.path.normpath(self.current_pdf_path)])
            elif system == "Darwin":  # macOS
                # macOS: Open Finder and select the file
                subprocess.run(['open', '-R', self.current_pdf_path])
            elif system == "Linux":
                # Linux: Open file manager in the directory
                folder_path = os.path.dirname(self.current_pdf_path)
                subprocess.run(['xdg-open', folder_path])
            
            logger.info(f"Opened folder location for: {self.current_pdf_path}")
        except Exception as e:
            logger.error(f"Error opening folder location: {e}")
            QMessageBox.critical(self, "خطأ", f"فشل فتح الموقع: {str(e)}")
    
    def _toggle_summary_panel(self):
        """Toggle visibility of AI summary panel."""
        if self.summary_panel:
            is_visible = self.summary_panel.isVisible()
            self.summary_panel.setVisible(not is_visible)
            
            # Update button appearance to indicate state
            if is_visible:
                # Panel is being hidden
                self.toggle_summary_btn.setStyleSheet("""
                    QPushButton {
                        background-color: rgba(255, 255, 255, 0.1);
                        color: #999;
                        border: none;
                        border-radius: 4px;
                        padding: 8px;
                        font-size: 18px;
                    }
                    QPushButton:hover {
                        background-color: rgba(255, 255, 255, 0.2);
                        color: white;
                    }
                """)
                self.toggle_summary_btn.setToolTip("إظهار ملخص AI (Show AI Summary)")
                logger.debug("AI summary panel hidden")
            else:
                # Panel is being shown
                self.toggle_summary_btn.setStyleSheet("""
                    QPushButton {
                        background-color: transparent;
                        color: white;
                        border: none;
                        border-radius: 4px;
                        padding: 8px;
                        font-size: 18px;
                    }
                    QPushButton:hover {
                        background-color: rgba(255, 255, 255, 0.1);
                    }
                    QPushButton:pressed {
                        background-color: rgba(255, 255, 255, 0.2);
                    }
                """)
                self.toggle_summary_btn.setToolTip("إخفاء ملخص AI (Hide AI Summary)")
                logger.debug("AI summary panel shown")
    
    def _update_star_button(self):
        """Update star button to reflect current state."""
        if not self.current_pdf_id:
            return
        
        try:
            cursor = self.stats_tracker.db.execute(
                "SELECT id FROM starred_pdfs WHERE pdf_id = ?",
                (self.current_pdf_id,)
            )
            is_starred = cursor.fetchone() is not None
            
            if is_starred:
                self.star_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #ffc107;
                        color: white;
                        border: none;
                        border-radius: 4px;
                        font-size: 20px;
                    }
                    QPushButton:hover {
                        background-color: #ff9800;
                        color: white;
                    }
                """)
                self.star_btn.setToolTip("إزالة من المفضلة")
            else:
                self.star_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #3e3e42;
                        color: #999;
                        border: none;
                        border-radius: 4px;
                        font-size: 20px;
                    }
                    QPushButton:hover {
                        background-color: #ffc107;
                        color: white;
                    }
                """)
                self.star_btn.setToolTip("إضافة إلى المفضلة")
        except Exception as e:
            logger.error(f"Error updating star button: {e}")
    
    def _load_subjects(self):
        """Load and display subjects for current PDF."""
        if not self.current_pdf_id:
            return
        
        try:
            # Clear previous subjects
            while self.subjects_tags_layout.count():
                item = self.subjects_tags_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            
            # Get subjects for this PDF
            cursor = self.stats_tracker.db.execute(
                "SELECT DISTINCT subject FROM classifications WHERE pdf_id = ?",
                (self.current_pdf_id,)
            )
            subjects = [row['subject'] for row in cursor.fetchall()]
            
            if subjects:
                for subject in subjects:
                    subject_tag = QLabel(subject)
                    subject_tag.setStyleSheet("""
                        QLabel {
                            background-color: #007acc;
                            color: white;
                            border-radius: 12px;
                            padding: 4px 12px;
                            font-size: 12px;
                            font-weight: 500;
                        }
                    """)
                    self.subjects_tags_layout.addWidget(subject_tag)
            else:
                no_subjects = QLabel("لا توجد مواضيع")
                no_subjects.setStyleSheet("color: #888; font-size: 12px; font-style: italic;")
                self.subjects_tags_layout.addWidget(no_subjects)
                
        except Exception as e:
            logger.error(f"Error loading subjects: {e}")
    
    def _manage_subjects(self):
        """Open subject management dialog."""
        if not self.current_pdf_id:
            return
        
        try:
            from .subject_dialog import SubjectDialog
            
            # Get PDF data
            cursor = self.stats_tracker.db.execute(
                "SELECT * FROM pdfs WHERE id = ?",
                (self.current_pdf_id,)
            )
            pdf_data = dict(cursor.fetchone())
            
            # Open dialog
            dialog = SubjectDialog(self.stats_tracker.db, pdf_data, self)
            if dialog.exec():
                # Reload subjects
                self._load_subjects()
                
        except Exception as e:
            logger.error(f"Error managing subjects: {e}")
    
    def update_read_time(self):
        """Update read time tracking."""
        # Timer ticks every second while PDF is open
        pass
    
    def _extract_and_summarize(self):
        """Extract text from PDF and trigger AI summarization."""
        if not self.doc or not self.current_pdf_id:
            return
        
        try:
            # Extract full text from PDF
            text_parts = []
            for page_num in range(len(self.doc)):
                page = self.doc[page_num]
                text_parts.append(page.get_text())
            
            self.current_pdf_text = "\n\n".join(text_parts)
            
            # Trigger summary generation in panel
            if self.summary_panel and self.current_pdf_text.strip():
                self.summary_panel.load_summary_for_pdf(
                    self.current_pdf_id,
                    self.current_pdf_text
                )
        
        except Exception as e:
            logger.error(f"Error extracting text for summary: {e}")
    
    def closeEvent(self, event):
        """Handle widget close."""
        if self.current_pdf_id:
            self.stats_tracker.end_read_session(self.current_pdf_id)
        
        if self.doc:
            self.doc.close()
        
        self.read_timer.stop()
        event.accept()
