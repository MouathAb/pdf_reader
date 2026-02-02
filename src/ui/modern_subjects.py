"""Modern subjects view with category cards."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QScrollArea, QGridLayout, QPushButton
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap, QImage
import logging
import fitz  # PyMuPDF

from .modern_theme import COLORS, SPACING, RADIUS, FONT_SIZES
from .modern_home import PDFCard

logger = logging.getLogger(__name__)


class SubjectCard(QFrame):
    """Card for a subject category."""
    
    clicked = pyqtSignal(str)  # subject name
    
    def __init__(self, subject, count, theme="light", parent=None):
        super().__init__(parent)
        self.subject = subject
        self.count = count
        self.theme = theme
        self.setObjectName("SubjectCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._setup_ui()
        self._apply_styles()
    
    def _setup_ui(self):
        """Setup card UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Icon/Emoji for subject
        icon_map = {
            "دين": "📿",
            "علوم": "🔬",
            "تاريخ": "📜",
            "جغرافيا": "🌍",
            "رياضيات": "🔢",
            "لغة": "📚",
            "فلسفة": "🤔",
            "فن": "🎨",
            "رياضة": "⚽",
            "اقتصاد": "💰",
        }
        icon = icon_map.get(self.subject, "📄")
        
        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 48px;")
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_label)
        
        # Subject name
        name_label = QLabel(self.subject)
        name_label.setStyleSheet(f"""
            font-size: 18px;
            font-weight: 600;
            color: {COLORS[self.theme]['text_primary']};
        """)
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(name_label)
        
        # Count
        count_label = QLabel(f"{self.count} ملف")
        count_label.setStyleSheet(f"""
            font-size: 14px;
            color: {COLORS[self.theme]['text_secondary']};
        """)
        count_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(count_label)
    
    def _apply_styles(self):
        """Apply card styling."""
        self.setStyleSheet(f"""
            QFrame#SubjectCard {{
                background-color: {COLORS[self.theme]['surface']};
                border: 2px solid {COLORS[self.theme]['border_subtle']};
                border-radius: {RADIUS['lg']};
            }}
            QFrame#SubjectCard:hover {{
                border-color: {COLORS[self.theme]['accent_primary']};
                background-color: {COLORS[self.theme]['bg_hover']};
            }}
        """)
    
    def mousePressEvent(self, event):
        """Handle click."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.subject)
        super().mousePressEvent(event)


class SubjectPDFCard(QFrame):
    """Enhanced PDF card for subject view with thumbnail and details."""
    
    clicked = pyqtSignal(dict)
    
    def __init__(self, pdf_data, theme="light", parent=None):
        super().__init__(parent)
        self.pdf_data = pdf_data
        self.theme = theme
        self.setObjectName("SubjectPDFCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._setup_ui()
        self._apply_styles()
    
    def _setup_ui(self):
        """Setup card UI with thumbnail."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)
        
        # Thumbnail
        thumbnail_label = QLabel()
        thumbnail_label.setFixedSize(120, 160)
        thumbnail_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        thumbnail_label.setStyleSheet(f"""
            background-color: {COLORS[self.theme]['bg_secondary']};
            border: 2px solid {COLORS[self.theme]['border_subtle']};
            border-radius: {RADIUS['md']};
        """)
        
        # Load thumbnail
        pdf_path = self.pdf_data.get('path') or self.pdf_data.get('file_path')
        if pdf_path:
            try:
                doc = fitz.open(pdf_path)
                if len(doc) > 0:
                    page = doc[0]
                    # Render at higher DPI for better quality
                    pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5))
                    img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)
                    pixmap = QPixmap.fromImage(img)
                    thumbnail_label.setPixmap(pixmap.scaled(
                        120, 160,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation
                    ))
                doc.close()
            except Exception as e:
                logger.debug(f"Could not generate thumbnail: {e}")
                thumbnail_label.setText("📄")
                thumbnail_label.setStyleSheet(thumbnail_label.styleSheet() + "font-size: 48px;")
        else:
            thumbnail_label.setText("📄")
            thumbnail_label.setStyleSheet(thumbnail_label.styleSheet() + "font-size: 48px;")
        
        layout.addWidget(thumbnail_label)
        
        # Content area
        content_layout = QVBoxLayout()
        content_layout.setSpacing(8)
        
        # Title
        title = self.pdf_data.get('title') or self.pdf_data.get('filename', 'Untitled')
        title_label = QLabel(title)
        title_label.setWordWrap(True)
        title_label.setStyleSheet(f"""
            font-size: 16px;
            font-weight: 600;
            color: {COLORS[self.theme]['text_primary']};
        """)
        content_layout.addWidget(title_label)
        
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
        meta_layout.setSpacing(16)
        
        # Pages
        if self.pdf_data.get('page_count'):
            pages = QLabel(f"📖 {self.pdf_data['page_count']} صفحة")
            pages.setStyleSheet(f"""
                font-size: 13px;
                color: {COLORS[self.theme]['text_secondary']};
            """)
            meta_layout.addWidget(pages)
        
        # Size
        if self.pdf_data.get('file_size'):
            size_mb = self.pdf_data['file_size'] / (1024 * 1024)
            size = QLabel(f"💾 {size_mb:.1f} MB")
            size.setStyleSheet(f"""
                font-size: 13px;
                color: {COLORS[self.theme]['text_secondary']};
            """)
            meta_layout.addWidget(size)
        
        # Date added
        if self.pdf_data.get('indexed_at'):
            date = QLabel(f"📅 {self.pdf_data['indexed_at'][:10]}")
            date.setStyleSheet(f"""
                font-size: 13px;
                color: {COLORS[self.theme]['text_secondary']};
            """)
            meta_layout.addWidget(date)
        
        meta_layout.addStretch()
        content_layout.addLayout(meta_layout)
        
        # Confidence badge if available
        if self.pdf_data.get('confidence'):
            confidence = self.pdf_data['confidence']
            confidence_pct = int(confidence * 100)
            
            confidence_layout = QHBoxLayout()
            confidence_label = QLabel(f"🎯 دقة التصنيف: {confidence_pct}%")
            confidence_label.setStyleSheet(f"""
                font-size: 12px;
                color: {COLORS[self.theme]['text_tertiary']};
            """)
            confidence_layout.addWidget(confidence_label)
            confidence_layout.addStretch()
            content_layout.addLayout(confidence_layout)
        
        # Extract preview if available
        if self.pdf_data.get('extracted_text'):
            preview_text = self.pdf_data['extracted_text'][:150] + "..." if len(self.pdf_data.get('extracted_text', '')) > 150 else self.pdf_data.get('extracted_text', '')
            if preview_text.strip():
                preview_label = QLabel(preview_text)
                preview_label.setWordWrap(True)
                preview_label.setStyleSheet(f"""
                    font-size: 12px;
                    color: {COLORS[self.theme]['text_tertiary']};
                    padding: 8px;
                    background-color: {COLORS[self.theme]['bg_secondary']};
                    border-radius: {RADIUS['sm']};
                    line-height: 1.4;
                """)
                content_layout.addWidget(preview_label)
        
        content_layout.addStretch()
        layout.addLayout(content_layout, stretch=1)
    
    def _apply_styles(self):
        """Apply card styling."""
        self.setStyleSheet(f"""
            QFrame#SubjectPDFCard {{
                background-color: {COLORS[self.theme]['surface']};
                border: 2px solid {COLORS[self.theme]['border_subtle']};
                border-radius: {RADIUS['lg']};
            }}
            QFrame#SubjectPDFCard:hover {{
                border-color: {COLORS[self.theme]['accent_primary']};
                background-color: {COLORS[self.theme]['bg_hover']};
            }}
        """)
    
    def mousePressEvent(self, event):
        """Handle click."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.pdf_data)
        super().mousePressEvent(event)


class ModernSubjectsView(QWidget):
    """Modern subjects/categories view."""
    
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.current_theme = "light"
        self.current_subject = None
        self._setup_ui()
        self._load_subjects()
    
    def _setup_ui(self):
        """Setup UI."""
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(24, 24, 24, 24)
        self.main_layout.setSpacing(24)
        
        # Header with back button and subject title
        self.header_layout = QHBoxLayout()
        
        self.back_btn = QPushButton("◀️ رجوع إلى المواضيع")
        self.back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.back_btn.setMinimumHeight(40)
        self.back_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['light']['bg_secondary']};
                color: {COLORS['light']['text_primary']};
                border: none;
                border-radius: {RADIUS['md']};
                padding: 0 16px;
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {COLORS['light']['bg_hover']};
            }}
        """)
        self.back_btn.clicked.connect(self._show_subjects)
        self.back_btn.hide()
        self.header_layout.addWidget(self.back_btn)
        
        # Subject title (shown when viewing subject PDFs)
        self.subject_title = QLabel()
        self.subject_title.setStyleSheet(f"""
            font-size: {FONT_SIZES['xxl']};
            font-weight: 700;
            color: {COLORS['light']['text_primary']};
            margin-right: 16px;
        """)
        self.subject_title.hide()
        self.header_layout.addWidget(self.subject_title)
        
        self.header_layout.addStretch()
        
        # Refresh button
        self.refresh_btn = QPushButton("🔄 تحديث")
        self.refresh_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_btn.setMinimumHeight(40)
        self.refresh_btn.setToolTip("تحديث قائمة المواضيع (Refresh subjects)")
        self.refresh_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['light']['accent_primary']};
                color: white;
                border: none;
                border-radius: {RADIUS['md']};
                padding: 0 16px;
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {COLORS['light']['accent_hover']};
            }}
        """)
        self.refresh_btn.clicked.connect(self._refresh_view)
        self.header_layout.addWidget(self.refresh_btn)
        
        self.main_layout.addLayout(self.header_layout)
        
        # Content area
        self.content_scroll = QScrollArea()
        self.content_scroll.setWidgetResizable(True)
        self.content_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.content_scroll.setStyleSheet("QScrollArea { background-color: transparent; border: none; }")
        
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setSpacing(16)
        
        self.content_scroll.setWidget(self.content_widget)
        self.main_layout.addWidget(self.content_scroll)
    
    def _load_subjects(self):
        """Load and display subjects in grid."""
        try:
            # Clear content
            while self.content_layout.count():
                item = self.content_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            
            # Get subjects with counts
            cursor = self.db.execute("""
                SELECT c.subject, COUNT(*) as count
                FROM classifications c
                JOIN pdfs p ON c.pdf_id = p.id
                GROUP BY c.subject
                ORDER BY count DESC
            """)
            
            subjects = cursor.fetchall()
            
            if not subjects:
                no_data = QLabel("لا توجد مواضيع بعد")
                no_data.setAlignment(Qt.AlignmentFlag.AlignCenter)
                no_data.setStyleSheet(f"""
                    font-size: 18px;
                    color: {COLORS['light']['text_secondary']};
                    padding: 48px;
                """)
                self.content_layout.addWidget(no_data)
                return
            
            # Create grid container for subjects
            grid_container = QWidget()
            grid_layout = QGridLayout(grid_container)
            grid_layout.setSpacing(16)
            
            # Display subject cards in grid
            cols = 4
            for idx, row in enumerate(subjects):
                subject = row['subject']
                count = row['count']
                
                card = SubjectCard(subject, count, self.current_theme, self)
                card.clicked.connect(self._show_subject_pdfs)
                
                grid_row = idx // cols
                grid_col = idx % cols
                grid_layout.addWidget(card, grid_row, grid_col)
            
            self.content_layout.addWidget(grid_container)
            self.content_layout.addStretch()
        
        except Exception as e:
            logger.error(f"Error loading subjects: {e}")
    
    def _show_subject_pdfs(self, subject):
        """Show PDFs for a specific subject in enhanced list view."""
        self.current_subject = subject
        self.back_btn.show()
        
        # Update subject title with icon
        icon_map = {
            "دين": "📿", "علوم": "🔬", "تاريخ": "📜", "جغرافيا": "🌍",
            "رياضيات": "🔢", "لغة": "📚", "فلسفة": "🤔", "فن": "🎨",
            "رياضة": "⚽", "اقتصاد": "💰", "قانون": "⚖️", "تقنية": "💻",
            "طب": "🏥", "تعليم": "🎓", "سياسة": "🏛️"
        }
        icon = icon_map.get(subject, "📄")
        self.subject_title.setText(f"{icon} {subject}")
        self.subject_title.show()
        
        try:
            # Clear content
            while self.content_layout.count():
                item = self.content_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            
            # Get PDFs for this subject with all details
            cursor = self.db.execute("""
                SELECT DISTINCT
                    p.*,
                    c.subject,
                    c.confidence
                FROM pdfs p
                JOIN classifications c ON p.id = c.pdf_id
                WHERE c.subject = ?
                ORDER BY p.indexed_at DESC
            """, (subject,))
            
            pdfs = [dict(row) for row in cursor.fetchall()]
            
            if not pdfs:
                no_data = QLabel(f"لا توجد ملفات في موضوع {subject}")
                no_data.setAlignment(Qt.AlignmentFlag.AlignCenter)
                no_data.setStyleSheet(f"""
                    font-size: 16px;
                    color: {COLORS['light']['text_secondary']};
                    padding: 48px;
                """)
                self.content_layout.addWidget(no_data)
                return
            
            # Add count header
            count_label = QLabel(f"📚 {len(pdfs)} ملف في هذا الموضوع")
            count_label.setStyleSheet(f"""
                font-size: 15px;
                font-weight: 600;
                color: {COLORS['light']['text_secondary']};
                padding: 8px 0;
            """)
            self.content_layout.addWidget(count_label)
            
            # Display enhanced PDF cards in vertical list
            for pdf in pdfs:
                card = SubjectPDFCard(pdf, self.current_theme, self)
                card.clicked.connect(self._on_pdf_clicked)
                self.content_layout.addWidget(card)
            
            # Add stretch at bottom
            self.content_layout.addStretch()
        
        except Exception as e:
            logger.error(f"Error loading subject PDFs: {e}")
    
    def _show_subjects(self):
        """Return to subjects view."""
        self.current_subject = None
        self.back_btn.hide()
        self.subject_title.hide()
        self._load_subjects()
    
    def _refresh_view(self):
        """Refresh the current view (subjects or subject PDFs)."""
        if self.current_subject:
            # Refresh subject PDFs view
            self._show_subject_pdfs(self.current_subject)
        else:
            # Refresh subjects grid
            self._load_subjects()
        logger.debug("Subjects view refreshed")
    
    def _on_pdf_clicked(self, pdf_data):
        """Handle PDF click."""
        main_window = self.window()
        if hasattr(main_window, 'pdf_viewer'):
            import os
            pdf_path = pdf_data.get('path') or pdf_data.get('file_path')
            if pdf_path and os.path.exists(pdf_path):
                main_window.pdf_viewer.load_pdf(pdf_path, pdf_data.get('id'))
                main_window.content_stack.setCurrentWidget(main_window.pdf_viewer)
                main_window.top_bar.set_title(pdf_data.get('filename', 'PDF'))
    
    def set_theme(self, theme):
        """Update theme."""
        self.current_theme = theme
        if self.current_subject:
            self._show_subject_pdfs(self.current_subject)
        else:
            self._load_subjects()

