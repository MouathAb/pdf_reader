"""Modern search view with Google-like search bar."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QScrollArea, QGridLayout
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QPixmap
import logging
import os

from .modern_theme import COLORS, SPACING, RADIUS, FONT_SIZES
from .modern_home import PDFCard

logger = logging.getLogger(__name__)


class SearchResultCard(QFrame):
    """Enhanced search result card with preview and metadata."""
    
    clicked = pyqtSignal(dict)
    
    def __init__(self, result_data, query, theme="light", parent=None):
        super().__init__(parent)
        self.result_data = result_data
        self.query = query
        self.theme = theme
        self.setObjectName("SearchResultCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._setup_ui()
        self._apply_styles()
    
    def _setup_ui(self):
        """Setup card UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)
        
        # Thumbnail preview
        thumbnail_label = QLabel()
        thumbnail_path = self.result_data.get('thumbnail_path')
        if thumbnail_path and os.path.exists(thumbnail_path):
            pixmap = QPixmap(thumbnail_path).scaled(80, 100, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            thumbnail_label.setPixmap(pixmap)
        else:
            thumbnail_label.setText("📄")
            thumbnail_label.setStyleSheet(f"""
                font-size: 48px;
                color: {COLORS[self.theme]['accent_primary']};
                background-color: {COLORS[self.theme]['accent_subtle']};
                border-radius: {RADIUS['md']};
                padding: 16px;
            """)
            thumbnail_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        thumbnail_label.setFixedSize(80, 100)
        layout.addWidget(thumbnail_label)
        
        # Content column
        content_layout = QVBoxLayout()
        content_layout.setSpacing(8)
        
        # Title with match indicator
        title_layout = QHBoxLayout()
        title_label = QLabel(self.result_data.get('filename', 'Untitled'))
        title_label.setStyleSheet(f"""
            font-size: 16px;
            font-weight: 600;
            color: {COLORS[self.theme]['text_primary']};
        """)
        title_label.setWordWrap(False)
        title_layout.addWidget(title_label, stretch=1)
        
        # Relevance score badge
        rank = self.result_data.get('rank', 0)
        if rank > 0:
            rank_badge = QLabel(f"#{rank}")
            rank_badge.setStyleSheet(f"""
                background-color: {COLORS[self.theme]['accent_primary']};
                color: white;
                border-radius: 10px;
                padding: 2px 8px;
                font-size: 11px;
                font-weight: 700;
            """)
            rank_badge.setFixedHeight(20)
            title_layout.addWidget(rank_badge)
        
        content_layout.addLayout(title_layout)
        
        # Metadata pills
        meta_layout = QHBoxLayout()
        meta_layout.setSpacing(8)
        
        # Subject pill
        subject = self.result_data.get('subject', 'غير مصنف')
        subject_pill = QLabel(f"📂 {subject}")
        subject_pill.setStyleSheet(f"""
            background-color: {COLORS[self.theme]['bg_secondary']};
            color: {COLORS[self.theme]['text_secondary']};
            border-radius: {RADIUS['sm']};
            padding: 4px 10px;
            font-size: 12px;
        """)
        meta_layout.addWidget(subject_pill)
        
        # Pages
        pages = self.result_data.get('page_count', 0)
        if pages:
            pages_pill = QLabel(f"📃 {pages} صفحة")
            pages_pill.setStyleSheet(subject_pill.styleSheet())
            meta_layout.addWidget(pages_pill)
        
        # Match quality
        score = self.result_data.get('score', 0)
        if score > 0:
            match_quality = "🟢 تطابق عالي" if score > 10 else "🟡 تطابق متوسط"
            quality_pill = QLabel(match_quality)
            quality_pill.setStyleSheet(subject_pill.styleSheet())
            meta_layout.addWidget(quality_pill)
        
        meta_layout.addStretch()
        content_layout.addLayout(meta_layout)
        
        # Snippet preview
        snippet = self._create_snippet()
        if snippet:
            snippet_label = QLabel(snippet)
            snippet_label.setWordWrap(True)
            snippet_label.setMaximumHeight(60)
            snippet_label.setStyleSheet(f"""
                font-size: 13px;
                color: {COLORS[self.theme]['text_secondary']};
                line-height: 1.5;
            """)
            content_layout.addWidget(snippet_label)
        
        content_layout.addStretch()
        layout.addLayout(content_layout, stretch=1)
    
    def _create_snippet(self):
        """Create text snippet with highlighted query."""
        text = self.result_data.get('extracted_text', '')
        if not text or not self.query:
            return ""
        
        # Find query in text
        query_lower = self.query.lower()
        text_lower = text.lower()
        pos = text_lower.find(query_lower)
        
        if pos == -1:
            # Just return first 150 chars
            return text[:150] + "..."
        
        # Extract context around match
        start = max(0, pos - 50)
        end = min(len(text), pos + len(self.query) + 100)
        snippet = text[start:end]
        
        if start > 0:
            snippet = "..." + snippet
        if end < len(text):
            snippet = snippet + "..."
        
        return snippet
    
    def _apply_styles(self):
        """Apply card styling."""
        self.setStyleSheet(f"""
            QFrame#SearchResultCard {{
                background-color: {COLORS[self.theme]['surface']};
                border: 2px solid {COLORS[self.theme]['border_subtle']};
                border-radius: {RADIUS['lg']};
            }}
            QFrame#SearchResultCard:hover {{
                border-color: {COLORS[self.theme]['accent_primary']};
                background-color: {COLORS[self.theme]['bg_hover']};
            }}
        """)
    
    def mousePressEvent(self, event):
        """Handle click."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.result_data)
        super().mousePressEvent(event)


class ModernSearchView(QWidget):
    """Modern search view with instant results."""
    
    def __init__(self, search_engine, stats_tracker, db, parent=None):
        super().__init__(parent)
        self.search_engine = search_engine
        self.stats_tracker = stats_tracker
        self.db = db
        self.current_theme = "light"
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup search UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(24)
        
        # Search bar
        search_container = QFrame()
        search_container.setObjectName("SearchContainer")
        search_layout = QHBoxLayout(search_container)
        search_layout.setContentsMargins(16, 16, 16, 16)
        search_layout.setSpacing(12)
        
        # Search input
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("ابحث في جميع ملفات PDF...")
        self.search_input.setMinimumHeight(48)
        self.search_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLORS['light']['bg_secondary']};
                border: 2px solid {COLORS['light']['border_default']};
                border-radius: {RADIUS['md']};
                padding: 0 16px;
                font-size: 16px;
                color: {COLORS['light']['text_primary']};
            }}
            QLineEdit:focus {{
                border-color: {COLORS['light']['accent_primary']};
                background-color: {COLORS['light']['surface']};
            }}
        """)
        self.search_input.returnPressed.connect(self._perform_search)
        search_layout.addWidget(self.search_input, stretch=1)
        
        # Search button
        search_btn = QPushButton("🔍 بحث")
        search_btn.setMinimumHeight(48)
        search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        search_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['light']['accent_primary']};
                color: white;
                border: none;
                border-radius: {RADIUS['md']};
                padding: 0 32px;
                font-size: 16px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: {COLORS['light']['accent_hover']};
            }}
        """)
        search_btn.clicked.connect(self._perform_search)
        search_layout.addWidget(search_btn)
        
        search_container.setStyleSheet(f"""
            QFrame#SearchContainer {{
                background-color: {COLORS['light']['surface']};
                border-radius: {RADIUS['lg']};
                border: 1px solid {COLORS['light']['border_subtle']};
            }}
        """)
        
        layout.addWidget(search_container)
        
        # Results header
        self.results_label = QLabel("")
        self.results_label.setStyleSheet(f"""
            font-size: 14px;
            color: {COLORS['light']['text_secondary']};
            font-weight: 500;
        """)
        layout.addWidget(self.results_label)
        
        # Results scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background-color: transparent; border: none; }")
        
        # Results container
        self.results_widget = QWidget()
        self.results_layout = QGridLayout(self.results_widget)
        self.results_layout.setSpacing(16)
        self.results_layout.setContentsMargins(0, 0, 0, 0)
        # Set column stretch for 2-column grid
        self.results_layout.setColumnStretch(0, 1)
        self.results_layout.setColumnStretch(1, 1)
        
        scroll.setWidget(self.results_widget)
        layout.addWidget(scroll)
    
    def _perform_search(self):
        """Perform search."""
        query = self.search_input.text().strip()
        if not query:
            return
        
        try:
            # Clear previous results
            while self.results_layout.count():
                item = self.results_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            
            # Perform search
            results = self.search_engine.search(query, limit=50)
            
            # Update results label
            self.results_label.setText(f"وجدنا {len(results)} نتيجة لـ \"{query}\"")
            
            if not results:
                no_results = QLabel("لا توجد نتائج")
                no_results.setAlignment(Qt.AlignmentFlag.AlignCenter)
                no_results.setStyleSheet(f"""
                    font-size: 18px;
                    color: {COLORS['light']['text_secondary']};
                    padding: 48px;
                """)
                self.results_layout.addWidget(no_results, 0, 0, 1, 2)
                return
            
            # Display results using PDFCard in 2-column grid
            for idx, result in enumerate(results):
                # Add rank to result data for display
                result['rank'] = idx + 1
                
                # Create PDFCard (same as home view)
                card = PDFCard(result, self.current_theme, self)
                card.clicked.connect(self._on_result_clicked)
                card.context_menu_requested.connect(self._show_context_menu)
                
                # Add to grid (2 columns)
                row = idx // 2
                col = idx % 2
                self.results_layout.addWidget(card, row, col)
        
        except Exception as e:
            logger.error(f"Search error: {e}")
            self.results_label.setText(f"خطأ في البحث: {str(e)}")
    
    def _on_result_clicked(self, pdf_data):
        """Handle result click."""
        # Get parent window and open PDF
        main_window = self.window()
        if hasattr(main_window, 'pdf_viewer'):
            import os
            pdf_path = pdf_data.get('path') or pdf_data.get('file_path')
            if pdf_path and os.path.exists(pdf_path):
                main_window.pdf_viewer.load_pdf(pdf_path, pdf_data.get('id'))
                main_window.content_stack.setCurrentWidget(main_window.pdf_viewer)
                main_window.top_bar.set_title(pdf_data.get('filename', 'PDF'))
    
    def _show_context_menu(self, pdf_data, position):
        """Show context menu for PDF (delegate to parent)."""
        # Get the home view's context menu handler
        main_window = self.window()
        if hasattr(main_window, 'home_view') and hasattr(main_window.home_view, '_show_context_menu'):
            main_window.home_view._show_context_menu(pdf_data, position)
    
    def set_theme(self, theme):
        """Update theme."""
        self.current_theme = theme

