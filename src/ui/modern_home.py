"""Modern home view with PDF cards and drag-drop."""

import os
import logging
from pathlib import Path
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QGridLayout, QMenu, QFileDialog,
    QMessageBox, QProgressDialog, QComboBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QMimeData, QThread, QSize, QPointF
from PyQt6.QtGui import QDrag, QPixmap, QPainter, QColor, QFont, QIcon, QPen, QPolygonF

from .modern_theme import COLORS, SPACING, RADIUS, FONT_SIZES
from ..core import PDFProcessor, FolderIndexer
from ..core.document_processor import DocumentProcessor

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
    
    if icon_type == "grid":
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


class PDFCard(QFrame):
    """Modern PDF card with thumbnail and enhanced visual design."""
    
    clicked = pyqtSignal(dict)
    context_menu_requested = pyqtSignal(dict, object)  # pdf_data, position
    
    def __init__(self, pdf_data, theme="light", parent=None):
        super().__init__(parent)
        self.pdf_data = pdf_data
        self.theme = theme
        self.setObjectName("PDFCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._setup_ui()
        self._apply_styles()
    
    def _setup_ui(self):
        """Setup card UI with thumbnail."""
        import fitz  # PyMuPDF
        from PyQt6.QtGui import QImage
        
        # Set size constraints for proper layout
        self.setMinimumWidth(300)
        self.setMaximumHeight(200)  # Increased to fit thumbnail with padding (140 + 16*2 + border/padding = 188)
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 8, 16, 16)
        layout.setSpacing(16)
        
        # Thumbnail
        thumbnail_label = QLabel()
        thumbnail_label.setFixedSize(100, 140)
        thumbnail_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        thumbnail_label.setScaledContents(False)
        thumbnail_label.setStyleSheet(f"""
            QLabel {{
                background-color: {COLORS[self.theme]['bg_secondary']};
                border: 2px solid {COLORS[self.theme]['border_default']};
                border-radius: {RADIUS['md']};
                padding: 4px;
            }}
        """)
        
        # Load thumbnail
        pdf_path = self.pdf_data.get('path') or self.pdf_data.get('file_path')
        if pdf_path:
            try:
                doc = fitz.open(pdf_path)
                if len(doc) > 0:
                    page = doc[0]
                    # Render at higher DPI for better quality
                    pix = page.get_pixmap(matrix=fitz.Matrix(1.2, 1.2))
                    img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)
                    pixmap = QPixmap.fromImage(img)
                    # Scale to fit within thumbnail with padding (100-8=92, 140-8=132)
                    thumbnail_label.setPixmap(pixmap.scaled(
                        92, 132,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation
                    ))
                doc.close()
            except Exception as e:
                logger.debug(f"Could not generate thumbnail: {e}")
                thumbnail_label.setText("📄")
                thumbnail_label.setStyleSheet(thumbnail_label.styleSheet() + "font-size: 42px;")
        else:
            thumbnail_label.setText("📄")
            thumbnail_label.setStyleSheet(thumbnail_label.styleSheet() + "font-size: 42px;")
        
        layout.addWidget(thumbnail_label)
        
        # Content area
        content_layout = QVBoxLayout()
        content_layout.setSpacing(8)
        
        # Title - prioritize filename over metadata title, remove extension
        filename = self.pdf_data.get('filename', 'Untitled')
        # Remove .pdf extension if present
        if filename.lower().endswith('.pdf'):
            display_name = filename[:-4]
        else:
            display_name = filename
        
        # Use custom title if it differs from filename, otherwise use cleaned filename
        custom_title = self.pdf_data.get('title')
        if custom_title and custom_title != filename and custom_title.strip():
            display_name = custom_title
            
        title_label = QLabel(display_name)
        title_label.setWordWrap(True)
        title_label.setStyleSheet(f"""
            font-size: 15px;
            font-weight: 600;
            color: {COLORS[self.theme]['text_primary']};
        """)
        content_layout.addWidget(title_label)
        
        # Subject tag
        if self.pdf_data.get('subject'):
            subject_tag = QLabel(f"📁 {self.pdf_data['subject']}")
            subject_tag.setStyleSheet(f"""
                background-color: {COLORS[self.theme]['accent_subtle']};
                color: {COLORS[self.theme]['accent_primary']};
                border-radius: {RADIUS['sm']};
                padding: 4px 10px;
                font-size: 12px;
                font-weight: 500;
            """)
            subject_tag.setMaximumWidth(200)
            content_layout.addWidget(subject_tag)
        
        # Author if available
        if self.pdf_data.get('author'):
            author_label = QLabel(f"✍️ {self.pdf_data['author']}")
            author_label.setStyleSheet(f"""
                font-size: 13px;
                color: {COLORS[self.theme]['text_secondary']};
            """)
            content_layout.addWidget(author_label)
        
        # Metadata row
        meta_layout = QHBoxLayout()
        meta_layout.setSpacing(12)
        
        # Page count
        if self.pdf_data.get('page_count'):
            pages_label = QLabel(f"📖 {self.pdf_data['page_count']} صفحة")
            pages_label.setStyleSheet(f"""
                color: {COLORS[self.theme]['text_secondary']};
                font-size: 12px;
            """)
            meta_layout.addWidget(pages_label)
        
        # File size
        if self.pdf_data.get('file_size'):
            size_mb = self.pdf_data['file_size'] / (1024 * 1024)
            size_label = QLabel(f"💾 {size_mb:.1f} MB")
            size_label.setStyleSheet(f"""
                color: {COLORS[self.theme]['text_secondary']};
                font-size: 12px;
            """)
            meta_layout.addWidget(size_label)
        
        # Date
        if self.pdf_data.get('indexed_at'):
            date_label = QLabel(f"📅 {self.pdf_data['indexed_at'][:10]}")
            date_label.setStyleSheet(f"""
                color: {COLORS[self.theme]['text_secondary']};
                font-size: 12px;
            """)
            meta_layout.addWidget(date_label)
        
        meta_layout.addStretch()
        content_layout.addLayout(meta_layout)
        
        # File location with clickable icon
        pdf_path = self.pdf_data.get('path') or self.pdf_data.get('file_path')
        if pdf_path:
            location_layout = QHBoxLayout()
            location_layout.setSpacing(6)
            
            # Folder icon button
            folder_btn = QPushButton("📍")
            folder_btn.setFixedSize(24, 24)
            folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            folder_btn.setToolTip("إظهار في المجلد")
            folder_btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: transparent;
                    border: none;
                    font-size: 14px;
                    padding: 0px;
                }}
                QPushButton:hover {{
                    background-color: {COLORS[self.theme]['bg_hover']};
                    border-radius: 4px;
                }}
            """)
            folder_btn.clicked.connect(lambda: self._open_folder_location(pdf_path))
            location_layout.addWidget(folder_btn)
            
            # Truncated path display
            max_path_length = 50
            display_path = pdf_path if len(pdf_path) <= max_path_length else "..." + pdf_path[-(max_path_length-3):]
            path_label = QLabel(display_path)
            path_label.setToolTip(pdf_path)  # Full path on hover
            path_label.setStyleSheet(f"""
                color: {COLORS[self.theme]['text_tertiary']};
                font-size: 10px;
                font-family: monospace;
            """)
            location_layout.addWidget(path_label)
            location_layout.addStretch()
            content_layout.addLayout(location_layout)
        
        # AI Classification status or extract preview
        if self.pdf_data.get('classification_method'):
            status_label = QLabel("✓ AI Classified")
            status_label.setStyleSheet(f"""
                background-color: {COLORS[self.theme]['success_bg']};
                color: {COLORS[self.theme]['success']};
                border-radius: {RADIUS['sm']};
                padding: 4px 10px;
                font-size: 11px;
                font-weight: 500;
            """)
            status_label.setMaximumWidth(150)
            content_layout.addWidget(status_label)
        
        content_layout.addStretch()
        layout.addLayout(content_layout, stretch=1)
    
    def _open_folder_location(self, pdf_path):
        """Open the folder containing this PDF file."""
        import subprocess
        import platform
        
        if not os.path.exists(pdf_path):
            QMessageBox.warning(self, "خطأ", "الملف غير موجود في الموقع المحدد")
            return
        
        try:
            system = platform.system()
            if system == "Windows":
                subprocess.run(['explorer', '/select,', os.path.normpath(pdf_path)])
            elif system == "Darwin":  # macOS
                subprocess.run(['open', '-R', pdf_path])
            elif system == "Linux":
                folder_path = os.path.dirname(pdf_path)
                subprocess.run(['xdg-open', folder_path])
            
            logger.info(f"Opened folder location for: {pdf_path}")
        except Exception as e:
            logger.error(f"Error opening folder location: {e}")
            QMessageBox.critical(self, "خطأ", f"فشل فتح الموقع: {str(e)}")
    
    def _apply_styles(self):
        """Apply card styling with enhanced borders."""
        self.setStyleSheet(f"""
            QFrame#PDFCard {{
                background-color: {COLORS[self.theme]['surface']};
                border: 2px solid {COLORS[self.theme]['border_subtle']};
                border-radius: {RADIUS['lg']};
            }}
            QFrame#PDFCard:hover {{
                border-color: {COLORS[self.theme]['accent_primary']};
                background-color: {COLORS[self.theme]['bg_hover']};
                border-width: 2px;
            }}
        """)
    
    def mousePressEvent(self, event):
        """Handle click."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.pdf_data)
        elif event.button() == Qt.MouseButton.RightButton:
            self.context_menu_requested.emit(self.pdf_data, event.globalPosition().toPoint())
        super().mousePressEvent(event)


class DropZone(QFrame):
    """Drag and drop zone for PDFs."""
    
    files_dropped = pyqtSignal(list)  # List of file paths
    
    def __init__(self, theme="light", parent=None):
        super().__init__(parent)
        self.theme = theme
        self.setAcceptDrops(True)
        self.setMinimumHeight(200)
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup drop zone UI."""
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Icon
        icon = QLabel("📁")
        icon.setStyleSheet("font-size: 64px;")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon)
        
        # Text
        text = QLabel("اسحب وأفلت ملفات PDF هنا")
        text.setStyleSheet(f"""
            font-size: 18px;
            font-weight: 500;
            color: {COLORS[self.theme]['text_secondary']};
            margin-top: 16px;
        """)
        text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(text)
        
        # Sub text
        subtext = QLabel("أو اضغط على زر إضافة ملفات PDF")
        subtext.setStyleSheet(f"""
            font-size: 14px;
            color: {COLORS[self.theme]['text_tertiary']};
            margin-top: 8px;
        """)
        subtext.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtext)
        
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS[self.theme]['bg_secondary']};
                border: 2px dashed {COLORS[self.theme]['border_default']};
                border-radius: {RADIUS['lg']};
            }}
        """)
    
    def dragEnterEvent(self, event):
        """Handle drag enter."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setStyleSheet(f"""
                QFrame {{
                    background-color: {COLORS[self.theme]['accent_subtle']};
                    border: 2px dashed {COLORS[self.theme]['accent_primary']};
                    border-radius: {RADIUS['lg']};
                }}
            """)
    
    def dragLeaveEvent(self, event):
        """Handle drag leave."""
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS[self.theme]['bg_secondary']};
                border: 2px dashed {COLORS[self.theme]['border_default']};
                border-radius: {RADIUS['lg']};
            }}
        """)
    
    def dropEvent(self, event):
        """Handle drop."""
        files = []
        supported_extensions = ('.pdf', '.docx', '.doc', '.odt')
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            if file_path.lower().endswith(supported_extensions):
                files.append(file_path)
        
        if files:
            self.files_dropped.emit(files)
        
        # Reset style
        self.dragLeaveEvent(event)


class ModernHomeView(QWidget):
    """Modern home view with grid layout."""
    
    def __init__(self, db, stats_tracker, classifier, parent=None):
        super().__init__(parent)
        self.db = db
        self.stats_tracker = stats_tracker
        self.classifier = classifier
        self.current_theme = "light"
        self.view_mode = "grid"  # grid or list
        self.current_filter = None  # None, 'favorites', 'recent'
        self.subject_filter = None  # For filtering by subject
        self._setup_ui()
        self._load_pdfs()
    
    def _setup_ui(self):
        """Setup UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(24)
        
        # Header with view toggle
        header_layout = QHBoxLayout()
        
        # View mode toggle
        view_toggle = QHBoxLayout()
        view_toggle.setSpacing(4)
        
        self.grid_btn = QPushButton()
        self.grid_btn.setIcon(create_icon("grid", "white", 32))
        self.grid_btn.setIconSize(QSize(20, 20))
        self.grid_btn.setCheckable(True)
        self.grid_btn.setChecked(True)
        self.grid_btn.setFixedSize(36, 36)
        self.grid_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.grid_btn.setToolTip("عرض شبكي (Grid View)")
        self.grid_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS[self.current_theme]['accent_primary']};
                border: none;
                border-radius: 4px;
                padding: 8px;
            }}
            QPushButton:hover {{
                background-color: {COLORS[self.current_theme]['accent_hover']};
            }}
            QPushButton:checked {{
                background-color: {COLORS[self.current_theme]['accent_primary']};
            }}
            QPushButton:!checked {{
                background-color: {COLORS[self.current_theme]['surface']};
            }}
        """)
        self.grid_btn.clicked.connect(lambda: self._set_view_mode("grid"))
        view_toggle.addWidget(self.grid_btn)
        
        self.list_btn = QPushButton()
        self.list_btn.setIcon(create_icon("list", COLORS[self.current_theme]['text_secondary'], 32))
        self.list_btn.setIconSize(QSize(20, 20))
        self.list_btn.setCheckable(True)
        self.list_btn.setFixedSize(36, 36)
        self.list_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.list_btn.setToolTip("عرض قائمة (List View)")
        self.list_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS[self.current_theme]['surface']};
                border: none;
                border-radius: 4px;
                padding: 8px;
            }}
            QPushButton:hover {{
                background-color: {COLORS[self.current_theme]['accent_hover']};
            }}
            QPushButton:checked {{
                background-color: {COLORS[self.current_theme]['accent_primary']};
            }}
            QPushButton:!checked {{
                background-color: {COLORS[self.current_theme]['surface']};
            }}
        """)
        self.list_btn.clicked.connect(lambda: self._set_view_mode("list"))
        view_toggle.addWidget(self.list_btn)
        
        header_layout.addLayout(view_toggle)
        header_layout.addStretch()
        
        # Subject filter (shown only when in favorites view)
        self.subject_filter_combo = QComboBox()
        self.subject_filter_combo.setMinimumWidth(150)
        self.subject_filter_combo.setStyleSheet(f"""
            QComboBox {{
                background-color: {COLORS[self.current_theme]['surface']};
                color: {COLORS[self.current_theme]['text_primary']};
                border: 1px solid {COLORS[self.current_theme]['border_default']};
                border-radius: 4px;
                padding: 6px 10px;
                font-size: 13px;
            }}
            QComboBox:hover {{
                border-color: {COLORS[self.current_theme]['accent_primary']};
            }}
            QComboBox::drop-down {{
                border: none;
            }}
            QComboBox QAbstractItemView {{
                background-color: {COLORS[self.current_theme]['surface']};
                color: {COLORS[self.current_theme]['text_primary']};
                selection-background-color: {COLORS[self.current_theme]['accent_primary']};
                border: 1px solid {COLORS[self.current_theme]['border_default']};
            }}
        """)
        self.subject_filter_combo.currentTextChanged.connect(self._on_subject_filter_changed)
        self.subject_filter_combo.hide()  # Hidden by default
        header_layout.addWidget(self.subject_filter_combo)
        
        layout.addLayout(header_layout)
        
        # Content scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background-color: transparent; border: none; }")
        
        # Content widget
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setSpacing(16)
        
        # Drop zone (shown when no PDFs)
        self.drop_zone = DropZone(self.current_theme, self)
        self.drop_zone.files_dropped.connect(self._on_files_dropped)
        self.content_layout.addWidget(self.drop_zone)
        
        # Grid container for PDF cards
        self.cards_container = QWidget()
        self.grid_layout = QGridLayout(self.cards_container)
        self.grid_layout.setSpacing(16)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)
        self.cards_container.hide()
        self.content_layout.addWidget(self.cards_container)
        
        self.content_layout.addStretch()
        
        scroll.setWidget(self.content_widget)
        layout.addWidget(scroll)
    
    def _set_view_mode(self, mode):
        """Change view mode."""
        self.view_mode = mode
        self.grid_btn.setChecked(mode == "grid")
        self.list_btn.setChecked(mode == "list")
        self._load_pdfs()
    
    def _load_pdfs(self):
        """Load and display PDFs."""
        try:
            # Clear existing cards
            while self.grid_layout.count():
                item = self.grid_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            
            # Build query based on filter
            if self.current_filter == 'favorites':
                if self.subject_filter and self.subject_filter != "الكل":
                    query = f"""
                        SELECT DISTINCT p.*, 
                               (SELECT subject FROM classifications WHERE pdf_id = p.id ORDER BY confidence DESC LIMIT 1) as subject,
                               (SELECT confidence FROM classifications WHERE pdf_id = p.id ORDER BY confidence DESC LIMIT 1) as confidence,
                               (SELECT method FROM classifications WHERE pdf_id = p.id ORDER BY confidence DESC LIMIT 1) as classification_method
                        FROM pdfs p
                        INNER JOIN starred_pdfs sp ON p.id = sp.pdf_id
                        WHERE EXISTS (
                            SELECT 1 FROM classifications c 
                            WHERE c.pdf_id = p.id AND c.subject = '{self.subject_filter}'
                        )
                        ORDER BY sp.starred_at DESC
                        LIMIT 50
                    """
                else:
                    query = """
                        SELECT DISTINCT p.*, 
                               (SELECT subject FROM classifications WHERE pdf_id = p.id ORDER BY confidence DESC LIMIT 1) as subject,
                               (SELECT confidence FROM classifications WHERE pdf_id = p.id ORDER BY confidence DESC LIMIT 1) as confidence,
                               (SELECT method FROM classifications WHERE pdf_id = p.id ORDER BY confidence DESC LIMIT 1) as classification_method
                        FROM pdfs p
                        INNER JOIN starred_pdfs sp ON p.id = sp.pdf_id
                        ORDER BY sp.starred_at DESC
                        LIMIT 50
                    """
            elif self.current_filter == 'recent':
                query = """
                    SELECT DISTINCT p.*,
                           (SELECT subject FROM classifications WHERE pdf_id = p.id ORDER BY confidence DESC LIMIT 1) as subject,
                           (SELECT confidence FROM classifications WHERE pdf_id = p.id ORDER BY confidence DESC LIMIT 1) as confidence,
                           (SELECT method FROM classifications WHERE pdf_id = p.id ORDER BY confidence DESC LIMIT 1) as classification_method,
                           us.last_opened
                    FROM pdfs p
                    INNER JOIN (
                        SELECT pdf_id, MAX(timestamp) as last_opened
                        FROM usage_stats
                        WHERE event_type = 'open'
                        GROUP BY pdf_id
                    ) us ON p.id = us.pdf_id
                    ORDER BY us.last_opened DESC
                    LIMIT 50
                """
            else:
                query = """
                    SELECT DISTINCT p.*,
                           (SELECT subject FROM classifications WHERE pdf_id = p.id ORDER BY confidence DESC LIMIT 1) as subject,
                           (SELECT confidence FROM classifications WHERE pdf_id = p.id ORDER BY confidence DESC LIMIT 1) as confidence,
                           (SELECT method FROM classifications WHERE pdf_id = p.id ORDER BY confidence DESC LIMIT 1) as classification_method
                    FROM pdfs p
                    ORDER BY p.indexed_at DESC
                    LIMIT 50
                """
            
            # Get PDFs
            cursor = self.db.execute(query)
            
            pdfs = [dict(row) for row in cursor.fetchall()]
            
            # Filter out PDFs that don't exist and remove them from database
            valid_pdfs = []
            missing_pdf_ids = []
            for pdf in pdfs:
                pdf_path = pdf.get('path') or pdf.get('file_path')
                if pdf_path and os.path.exists(pdf_path):
                    valid_pdfs.append(pdf)
                else:
                    missing_pdf_ids.append(pdf['id'])
                    logger.info(f"PDF file not found, will be removed: {pdf_path}")
            
            # Remove missing PDFs from database
            if missing_pdf_ids:
                try:
                    for pdf_id in missing_pdf_ids:
                        self.db.execute("DELETE FROM pdfs WHERE id = ?", (pdf_id,))
                    self.db.commit()
                    logger.info(f"Removed {len(missing_pdf_ids)} missing PDFs from database")
                except Exception as e:
                    logger.error(f"Error removing missing PDFs: {e}")
            
            pdfs = valid_pdfs
            
            if not pdfs:
                # Show appropriate message based on filter
                if self.current_filter == 'favorites':
                    empty_label = QLabel("⭐ لا توجد ملفات مفضلة")
                    empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    empty_label.setStyleSheet(f"""
                        font-size: 18px;
                        color: {COLORS[self.current_theme]['text_secondary']};
                        padding: 48px;
                    """)
                    self.grid_layout.addWidget(empty_label, 0, 0)
                    self.drop_zone.hide()
                    self.cards_container.show()
                else:
                    self.drop_zone.show()
                    self.cards_container.hide()
                return
            
            self.drop_zone.hide()
            self.cards_container.show()
            
            # Display cards
            if self.view_mode == "grid":
                # Adjust columns based on window width - cards are wider now with thumbnails
                cols = 2  # Changed from 3 to 2 for wider cards with thumbnails
                for idx, pdf in enumerate(pdfs):
                    row = idx // cols
                    col = idx % cols
                    card = PDFCard(pdf, self.current_theme, self)
                    card.clicked.connect(self._on_pdf_clicked)
                    card.context_menu_requested.connect(self._show_context_menu)
                    self.grid_layout.addWidget(card, row, col)
                
                # Set column stretch to make cards expand equally
                self.grid_layout.setColumnStretch(0, 1)
                self.grid_layout.setColumnStretch(1, 1)
            else:
                # List view (one per row) - cards stretch to full width
                for idx, pdf in enumerate(pdfs):
                    card = PDFCard(pdf, self.current_theme, self)
                    card.clicked.connect(self._on_pdf_clicked)
                    card.context_menu_requested.connect(self._show_context_menu)
                    self.grid_layout.addWidget(card, idx, 0)
                
                # Make list view cards stretch to full width
                self.grid_layout.setColumnStretch(0, 1)
        
        except Exception as e:
            logger.error(f"Error loading PDFs: {e}")
    
    def _on_pdf_clicked(self, pdf_data):
        """Handle PDF card click."""
        # Get parent window
        main_window = self.window()
        
        # Load PDF in viewer
        if hasattr(main_window, 'pdf_viewer'):
            pdf_path = pdf_data.get('path') or pdf_data.get('file_path')
            if pdf_path and os.path.exists(pdf_path):
                main_window.pdf_viewer.load_pdf(pdf_path, pdf_data.get('id'))
                main_window.content_stack.setCurrentWidget(main_window.pdf_viewer)
                main_window.top_bar.set_title(pdf_data.get('filename', 'PDF'))
            else:
                QMessageBox.warning(self, "خطأ", "الملف غير موجود!")
                logger.warning(f"PDF not found: {pdf_path}")
    
    def _show_context_menu(self, pdf_data, position):
        """Show context menu for PDF."""
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{
                background-color: {COLORS[self.current_theme]['surface_overlay']};
                border: 1px solid {COLORS[self.current_theme]['border_subtle']};
                border-radius: {RADIUS['md']};
                padding: 8px;
            }}
            QMenu::item {{
                padding: 10px 20px;
                border-radius: {RADIUS['sm']};
            }}
            QMenu::item:selected {{
                background-color: {COLORS[self.current_theme]['bg_hover']};
            }}
        """)
        
        # Check if PDF is favorited
        pdf_id = pdf_data.get('id')
        is_favorited = False
        if pdf_id:
            cursor = self.db.execute("SELECT id FROM starred_pdfs WHERE pdf_id = ?", (pdf_id,))
            is_favorited = cursor.fetchone() is not None
        
        # Actions
        open_action = menu.addAction("📂 فتح")
        show_location_action = menu.addAction("📍 إظهار في المجلد")
        move_action = menu.addAction("📁 نقل إلى مجلد آخر")
        favorite_action = menu.addAction("⭐ إزالة من المفضلة" if is_favorited else "⭐ إضافة إلى المفضلة")
        rename_action = menu.addAction("✏️ إعادة تسمية")
        subjects_action = menu.addAction("🏷️ إدارة المواضيع")
        reclassify_action = menu.addAction("🤖 إعادة تصنيف")
        menu.addSeparator()
        delete_action = menu.addAction("🗑️ حذف")
        
        action = menu.exec(position)
        
        if action == open_action:
            self._on_pdf_clicked(pdf_data)
        elif action == show_location_action:
            self._show_in_folder(pdf_data)
        elif action == move_action:
            self._move_pdf(pdf_data)
        elif action == favorite_action:
            self._toggle_favorite(pdf_data)
        elif action == rename_action:
            self._rename_pdf(pdf_data)
        elif action == subjects_action:
            self._manage_subjects(pdf_data)
        elif action == reclassify_action:
            self._reclassify_pdf(pdf_data)
        elif action == delete_action:
            self._delete_pdf(pdf_data)
    
    def _rename_pdf(self, pdf_data):
        """Rename PDF file and update database."""
        from PyQt6.QtWidgets import QInputDialog
        import os
        
        # Get current filename without extension
        current_filename = pdf_data.get('filename', '')
        if current_filename.lower().endswith('.pdf'):
            current_name = current_filename[:-4]
        else:
            current_name = current_filename
        
        new_name, ok = QInputDialog.getText(
            self, "إعادة تسمية الملف", 
            "الاسم الجديد (بدون .pdf):", 
            text=current_name
        )
        
        if ok and new_name and new_name.strip():
            new_name = new_name.strip()
            
            # Ensure .pdf extension
            if not new_name.lower().endswith('.pdf'):
                new_filename = new_name + '.pdf'
            else:
                new_filename = new_name
            
            # Get old and new paths
            old_path = pdf_data.get('path') or pdf_data.get('file_path')
            if not old_path or not os.path.exists(old_path):
                QMessageBox.warning(self, "خطأ", "الملف الأصلي غير موجود")
                return
            
            # Create new path
            directory = os.path.dirname(old_path)
            new_path = os.path.join(directory, new_filename)
            
            # Check if new name already exists
            if os.path.exists(new_path) and new_path != old_path:
                QMessageBox.warning(self, "خطأ", "يوجد ملف بهذا الاسم بالفعل")
                return
            
            try:
                # Rename the actual file
                os.rename(old_path, new_path)
                
                # Update database with new path and filename
                self.db.execute(
                    "UPDATE pdfs SET path = ?, filename = ?, title = ? WHERE id = ?",
                    (new_path, new_filename, new_name, pdf_data['id'])
                )
                self.db.commit()
                
                # Reload view
                self._load_pdfs()
                
                QMessageBox.information(self, "نجح", f"تم إعادة تسمية الملف إلى:\n{new_filename}")
                logger.info(f"Renamed PDF file from {old_path} to {new_path}")
                
            except PermissionError:
                QMessageBox.critical(self, "خطأ", "ليس لديك صلاحية لإعادة تسمية هذا الملف")
                logger.error(f"Permission denied renaming {old_path}")
            except OSError as e:
                QMessageBox.critical(self, "خطأ", f"فشل إعادة تسمية الملف:\n{str(e)}")
                logger.error(f"Error renaming file: {e}")
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"فشل إعادة التسمية: {str(e)}")
                logger.error(f"Error renaming PDF: {e}")
    
    def _move_pdf(self, pdf_data):
        """Move PDF file to another folder."""
        import os
        import shutil
        
        # Get current file path
        old_path = pdf_data.get('path') or pdf_data.get('file_path')
        if not old_path or not os.path.exists(old_path):
            QMessageBox.warning(self, "خطأ", "الملف الأصلي غير موجود")
            return
        
        # Get current directory for initial directory
        current_dir = os.path.dirname(old_path)
        filename = pdf_data.get('filename', os.path.basename(old_path))
        
        # Open folder selection dialog
        new_folder = QFileDialog.getExistingDirectory(
            self,
            "اختر المجلد الجديد",
            current_dir,
            QFileDialog.Option.ShowDirsOnly
        )
        
        if not new_folder:
            # User cancelled
            return
        
        # Create new path
        new_path = os.path.join(new_folder, filename)
        
        # Check if file already exists in destination
        if os.path.exists(new_path):
            reply = QMessageBox.question(
                self,
                "تأكيد الاستبدال",
                f"يوجد ملف بنفس الاسم في المجلد المحدد:\n{filename}\n\nهل تريد الاستبدال؟",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        
        try:
            # Move the file
            shutil.move(old_path, new_path)
            
            # Update database with new path
            self.db.execute(
                "UPDATE pdfs SET path = ? WHERE id = ?",
                (new_path, pdf_data['id'])
            )
            self.db.commit()
            
            # Reload view
            self._load_pdfs()
            
            QMessageBox.information(
                self, 
                "نجح", 
                f"تم نقل الملف إلى:\n{new_folder}"
            )
            logger.info(f"Moved PDF from {old_path} to {new_path}")
            
        except PermissionError:
            QMessageBox.critical(self, "خطأ", "ليس لديك صلاحية لنقل هذا الملف")
            logger.error(f"Permission denied moving {old_path}")
        except shutil.Error as e:
            QMessageBox.critical(self, "خطأ", f"فشل نقل الملف:\n{str(e)}")
            logger.error(f"Error moving file: {e}")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل نقل الملف: {str(e)}")
            logger.error(f"Error moving PDF: {e}")
    
    def _reclassify_pdf(self, pdf_data):
        """Reclassify PDF."""
        try:
            # Get text
            text = pdf_data.get('extracted_text', '')
            if not text:
                QMessageBox.warning(self, "تحذير", "لا يوجد نص مستخرج لإعادة التصنيف")
                return
            
            # Classify
            result = self.classifier.classify(text)
            if isinstance(result, dict):
                subject = result['subject']
                confidence = result['confidence']
                method = result['method']
            else:
                subject, confidence = result
                method = 'tfidf'
            
            # Update classification
            self.db.execute(
                """
                INSERT OR REPLACE INTO classifications (pdf_id, subject, confidence, method, classified_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (pdf_data['id'], subject, confidence, method)
            )
            self.db.commit()
            
            self._load_pdfs()
            QMessageBox.information(self, "تم", f"تم إعادة التصنيف إلى: {subject}")
            logger.info(f"Reclassified PDF {pdf_data['id']} as {subject}")
        
        except Exception as e:
            logger.error(f"Error reclassifying PDF: {e}")
            QMessageBox.critical(self, "خطأ", f"فشل إعادة التصنيف: {str(e)}")
    
    def _toggle_favorite(self, pdf_data):
        """Toggle PDF favorite status."""
        try:
            pdf_id = pdf_data.get('id')
            if not pdf_id:
                return
            
            # Check current status
            cursor = self.db.execute("SELECT id FROM starred_pdfs WHERE pdf_id = ?", (pdf_id,))
            is_favorited = cursor.fetchone() is not None
            
            if is_favorited:
                # Remove from favorites
                self.db.execute("DELETE FROM starred_pdfs WHERE pdf_id = ?", (pdf_id,))
                QMessageBox.information(self, "تم", "تمت إزالة الملف من المفضلة")
            else:
                # Add to favorites
                self.db.execute(
                    "INSERT INTO starred_pdfs (pdf_id) VALUES (?)",
                    (pdf_id,)
                )
                QMessageBox.information(self, "تم", "تمت إضافة الملف إلى المفضلة")
            
            self.db.commit()
            self._load_pdfs()
            
        except Exception as e:
            logger.error(f"Error toggling favorite: {e}")
            QMessageBox.critical(self, "خطأ", f"فشل تحديث المفضلة: {str(e)}")
    
    def _manage_subjects(self, pdf_data):
        """Manage PDF subjects."""
        from .subject_dialog import SubjectDialog
        
        dialog = SubjectDialog(self.db, pdf_data, self)
        if dialog.exec():
            self._load_pdfs()
    
    def _show_in_folder(self, pdf_data):
        """Show PDF file in its folder location."""
        import subprocess
        import platform
        
        pdf_path = pdf_data.get('path') or pdf_data.get('file_path')
        if not pdf_path:
            QMessageBox.warning(self, "خطأ", "لم يتم العثور على مسار الملف")
            return
        
        if not os.path.exists(pdf_path):
            QMessageBox.warning(self, "خطأ", "الملف غير موجود في الموقع المحدد")
            return
        
        try:
            system = platform.system()
            if system == "Windows":
                # Windows: Open Explorer and select the file
                subprocess.run(['explorer', '/select,', os.path.normpath(pdf_path)])
            elif system == "Darwin":  # macOS
                # macOS: Open Finder and select the file
                subprocess.run(['open', '-R', pdf_path])
            elif system == "Linux":
                # Linux: Open file manager in the directory
                folder_path = os.path.dirname(pdf_path)
                subprocess.run(['xdg-open', folder_path])
            
            logger.info(f"Opened folder location for: {pdf_path}")
        except Exception as e:
            logger.error(f"Error opening folder location: {e}")
            QMessageBox.critical(self, "خطأ", f"فشل فتح الموقع: {str(e)}")
    
    def _delete_pdf(self, pdf_data):
        """Delete PDF."""
        from PyQt6.QtWidgets import QMessageBox
        
        reply = QMessageBox.question(
            self, "تأكيد الحذف",
            f"هل تريد حذف:\n{pdf_data.get('filename')}?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.execute("DELETE FROM pdfs WHERE id = ?", (pdf_data['id'],))
                self.db.commit()
                self._load_pdfs()
                logger.info(f"Deleted PDF {pdf_data['id']}")
            except Exception as e:
                logger.error(f"Error deleting PDF: {e}")
                QMessageBox.critical(self, "خطأ", f"فشل الحذف: {str(e)}")
    
    def _on_files_dropped(self, file_paths):
        """Handle dropped files."""
        self._process_pdfs(file_paths)
    
    def open_add_pdfs_dialog(self):
        """Open dialog to add documents (PDFs or other supported formats) or directories."""
        from PyQt6.QtWidgets import QInputDialog
        
        # Ask user: directory or files
        items = ["مجلد كامل", "ملفات (PDF, Word, ODT)"]
        item, ok = QInputDialog.getItem(self, "إضافة ملفات", 
                                         "اختر نوع الإضافة:", items, 0, False)
        
        if not ok:
            return
        
        if item == "مجلد كامل":
            # Select directory
            directory = QFileDialog.getExistingDirectory(
                self, "اختر مجلد"
            )
            if directory:
                self._index_directory(directory)
        else:
            # Select files
            files, _ = QFileDialog.getOpenFileNames(
                self, 
                "اختر ملفات (PDF, DOCX, DOC, ODT)", 
                "", 
                "Documents (*.pdf *.docx *.doc *.odt);;PDF Files (*.pdf);;Word Documents (*.docx *.doc);;OpenDocument (*.odt);;All Files (*)"
            )
            if files:
                self._process_pdfs(files)
    
    def _process_pdfs(self, file_paths):
        """Process and index documents (PDFs and other supported formats) with progress dialog."""
        if not file_paths:
            return
        
        # Create progress dialog
        progress = QProgressDialog("جاري معالجة الملفات...", "إلغاء", 0, len(file_paths), self)
        progress.setWindowTitle("فهرسة الملفات")
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        
        # Create processors
        pdf_processor = PDFProcessor(enable_ocr=True)
        doc_processor = DocumentProcessor()
        success_count = 0
        
        for idx, file_path in enumerate(file_paths):
            if progress.wasCanceled():
                break
            
            file_name = Path(file_path).name
            file_ext = Path(file_path).suffix.lower()
            progress.setLabelText(f"معالجة: {file_name}")
            progress.setValue(idx)
            
            try:
                # Check if already exists
                existing = self.db.get_pdf_by_path(file_path)
                if existing:
                    logger.info(f"Document already indexed: {file_path}")
                    continue
                
                # Process based on file type
                if file_ext == '.pdf':
                    # Use PDFProcessor for PDFs (maintains existing functionality)
                    pdf_data = pdf_processor.process_pdf(file_path, thumbnail_dir=None)
                    
                    if pdf_data['extraction_status'] == 'completed':
                        # Insert into database
                        pdf_id = self.db.insert_pdf(pdf_data)
                        
                        # Classify if we have text
                        if pdf_data.get('extracted_text') and self.classifier:
                            result = self.classifier.classify(pdf_data['extracted_text'])
                            if isinstance(result, dict):
                                subject = result['subject']
                                confidence = result['confidence']
                                method = result.get('method', 'tfidf')
                            else:
                                subject, confidence = result
                                method = 'tfidf'
                            
                            # Save classification
                            self.db.execute(
                                """
                                INSERT INTO classifications (pdf_id, subject, confidence, method, classified_at)
                                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                                """,
                                (pdf_id, subject, confidence, method)
                            )
                            self.db.commit()
                        
                        success_count += 1
                        logger.info(f"Indexed PDF: {file_path} (ID: {pdf_id})")
                    else:
                        logger.warning(f"Failed to extract from: {file_path}")
                
                elif file_ext in ('.docx', '.doc', '.odt'):
                    # Use DocumentProcessor for other formats
                    doc_data = doc_processor.process_document(file_path)
                    
                    if doc_data['extraction_status'] == 'completed':
                        # Convert to database format (compatible with existing schema)
                        pdf_data = {
                            'path': file_path,
                            'filename': file_name,
                            'size_bytes': doc_data.get('size_bytes', os.path.getsize(file_path)),
                            'title': file_name,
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
                            'language': 'ar',  # Can be detected if needed
                            'is_scanned': False,
                            'thumbnail_path': None
                        }
                        
                        # Insert into database
                        pdf_id = self.db.insert_pdf(pdf_data)
                        
                        # Classify if we have text
                        if pdf_data.get('extracted_text') and self.classifier:
                            result = self.classifier.classify(pdf_data['extracted_text'])
                            if isinstance(result, dict):
                                subject = result['subject']
                                confidence = result['confidence']
                                method = result.get('method', 'tfidf')
                            else:
                                subject, confidence = result
                                method = 'tfidf'
                            
                            # Save classification
                            self.db.execute(
                                """
                                INSERT INTO classifications (pdf_id, subject, confidence, method, classified_at)
                                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                                """,
                                (pdf_id, subject, confidence, method)
                            )
                            self.db.commit()
                        
                        success_count += 1
                        logger.info(f"Indexed document: {file_path} (ID: {pdf_id})")
                    else:
                        error_msg = doc_data.get('error', 'Unknown error')
                        logger.warning(f"Failed to extract from: {file_path} - {error_msg}")
                        QMessageBox.warning(self, "خطأ", f"فشل معالجة {file_name}: {error_msg}")
            
            except Exception as e:
                logger.error(f"Error processing {file_path}: {e}")
                QMessageBox.warning(self, "خطأ", f"فشل معالجة {file_name}: {str(e)}")
        
        progress.setValue(len(file_paths))
        
        # Reload PDFs
        self._load_pdfs()
        
        # Update parent window stats
        if hasattr(self.window(), 'refresh_data'):
            self.window().refresh_data()
        
        QMessageBox.information(self, "تم", f"تمت فهرسة {success_count} من {len(file_paths)} ملف بنجاح!")
    
    def _index_directory(self, directory):
        """Index all supported documents in a directory."""
        # Create progress dialog
        progress = QProgressDialog("جاري البحث عن الملفات...", "إلغاء", 0, 100, self)
        progress.setWindowTitle("فهرسة المجلد")
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        
        try:
            # Create processor and indexer
            processor = PDFProcessor(enable_ocr=True)
            indexer = FolderIndexer(processor)
            
            # Progress callback
            def on_progress(current, total, filename):
                if progress.wasCanceled():
                    return
                progress.setMaximum(total)
                progress.setValue(current)
                progress.setLabelText(f"معالجة: {filename} ({current}/{total})")
            
            # Index directory
            results = indexer.index_folder(
                directory,
                self.db,
                thumbnail_dir=None,
                progress_callback=on_progress
            )
            
            # Classify all newly indexed documents
            if results['processed'] > 0 and self.classifier:
                progress.setLabelText("جاري التصنيف...")
                
                # Get unclassified documents
                cursor = self.db.execute(
                    """
                    SELECT p.id, p.extracted_text
                    FROM pdfs p
                    LEFT JOIN classifications c ON p.id = c.pdf_id
                    WHERE c.id IS NULL AND p.extraction_status = 'completed'
                    AND p.extracted_text IS NOT NULL
                    """
                )
                
                unclassified = cursor.fetchall()
                for row in unclassified:
                    pdf_id = row['id']
                    text = row['extracted_text']
                    
                    try:
                        result = self.classifier.classify(text)
                        if isinstance(result, dict):
                            subject = result['subject']
                            confidence = result['confidence']
                            method = result.get('method', 'tfidf')
                        else:
                            subject, confidence = result
                            method = 'tfidf'
                        
                        self.db.execute(
                            """
                            INSERT INTO classifications (pdf_id, subject, confidence, method, classified_at)
                            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                            """,
                            (pdf_id, subject, confidence, method)
                        )
                    except Exception as e:
                        logger.error(f"Error classifying document {pdf_id}: {e}")
                
                self.db.commit()
            
            progress.close()
            
            # Show results
            success = results.get('processed', 0)
            failed = results.get('failed', 0)
            skipped = results.get('skipped', 0)
            
            msg = f"تمت الفهرسة!\n\n"
            msg += f"✅ نجح: {success}\n"
            if failed:
                msg += f"❌ فشل: {failed}\n"
            if skipped:
                msg += f"⏭️ تم تخطيه: {skipped}\n"
            
            QMessageBox.information(self, "نتيجة الفهرسة", msg)
            
            # Reload PDFs
            self._load_pdfs()
            
            # Update parent window stats
            if hasattr(self.window(), 'refresh_data'):
                self.window().refresh_data()
        
        except Exception as e:
            progress.close()
            logger.error(f"Error indexing directory: {e}")
            QMessageBox.critical(self, "خطأ", f"فشل فهرسة المجلد: {str(e)}")
    
    def filter_favorites(self):
        """Filter to show only favorites."""
        self.current_filter = 'favorites'
        self._populate_subject_filter()
        self.subject_filter_combo.show()
        self._load_pdfs()
    
    def filter_recent(self):
        """Filter to show only recent."""
        self.current_filter = 'recent'
        self.subject_filter_combo.hide()
        self._load_pdfs()
    
    def clear_filter(self):
        """Clear all filters."""
        self.current_filter = None
        self.subject_filter = None
        self.subject_filter_combo.hide()
        self._load_pdfs()
    
    def _populate_subject_filter(self):
        """Populate subject filter dropdown with subjects from favorited PDFs."""
        try:
            # Get all subjects from favorited PDFs
            cursor = self.db.execute("""
                SELECT DISTINCT c.subject
                FROM classifications c
                INNER JOIN starred_pdfs sp ON c.pdf_id = sp.pdf_id
                WHERE c.subject IS NOT NULL
                ORDER BY c.subject
            """)
            subjects = [row[0] for row in cursor.fetchall()]
            
            # Populate combo box
            self.subject_filter_combo.blockSignals(True)
            self.subject_filter_combo.clear()
            self.subject_filter_combo.addItem("الكل")
            for subject in subjects:
                self.subject_filter_combo.addItem(subject)
            self.subject_filter_combo.blockSignals(False)
            
        except Exception as e:
            logger.error(f"Error populating subject filter: {e}")
    
    def _on_subject_filter_changed(self, text):
        """Handle subject filter change."""
        if text == "الكل":
            self.subject_filter = None
        else:
            self.subject_filter = text
        self._load_pdfs()
    
    def set_theme(self, theme):
        """Update theme."""
        self.current_theme = theme
        self._load_pdfs()
