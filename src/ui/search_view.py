"""Search view with advanced results display and highlighting."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit,
    QPushButton, QListWidget, QListWidgetItem, QLabel,
    QComboBox, QTextEdit, QFrame, QScrollArea, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QIcon, QFont, QTextCharFormat, QColor, QTextCursor, QPalette
import logging

logger = logging.getLogger(__name__)


class SearchResultCard(QFrame):
    """Enhanced search result card with better visual presentation."""
    
    clicked = pyqtSignal(dict)
    starred_toggled = pyqtSignal(int, bool)
    
    def __init__(self, result: dict, rank: int, parent=None):
        """Initialize result card.
        
        Args:
            result: Search result dictionary
            rank: Result position (1-based)
            parent: Parent widget
        """
        super().__init__(parent)
        self.result = result
        self.rank = rank
        self._is_starred = result.get('is_starred', False)
        self._setup_ui()
        self._apply_styles()
    
    def _setup_ui(self):
        """Setup UI components."""
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(16, 12, 16, 12)
        main_layout.setSpacing(12)
        
        # Rank badge (left side)
        rank_label = QLabel(f"#{self.rank}")
        rank_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        rank_label.setFixedSize(40, 40)
        rank_label.setStyleSheet("""
            QLabel {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #007acc, stop:1 #005a9e);
                color: white;
                border-radius: 20px;
                font-size: 14px;
                font-weight: bold;
            }
        """)
        main_layout.addWidget(rank_label, alignment=Qt.AlignmentFlag.AlignTop)
        
        # Content area
        content_layout = QVBoxLayout()
        content_layout.setSpacing(8)
        
        # Header: Title and star button
        header_layout = QHBoxLayout()
        header_layout.setSpacing(10)
        
        # Document icon and title
        title_container = QHBoxLayout()
        title_container.setSpacing(8)
        
        doc_icon = QLabel("📄")
        doc_icon.setStyleSheet("font-size: 20px;")
        title_container.addWidget(doc_icon)
        
        title_label = QLabel(self.result.get('title') or self.result['filename'])
        title_label.setWordWrap(True)
        title_font = QFont("Arial", 13, QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: #1a1a1a;")
        title_container.addWidget(title_label, stretch=1)
        
        header_layout.addLayout(title_container, stretch=1)
        
        # Star button
        self.star_btn = QPushButton("⭐" if self._is_starred else "☆")
        self.star_btn.setFixedSize(36, 36)
        self.star_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.star_btn.clicked.connect(self._on_star_clicked)
        self.star_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: 2px solid #e0e0e0;
                border-radius: 18px;
                font-size: 18px;
                padding: 0px;
            }
            QPushButton:hover {
                background-color: #fff9e6;
                border-color: #ffc107;
            }
        """)
        header_layout.addWidget(self.star_btn)
        
        content_layout.addLayout(header_layout)
        
        # Metadata row with pills
        metadata_layout = QHBoxLayout()
        metadata_layout.setSpacing(8)
        
        # Subject pill
        if self.result.get('subject'):
            subject_pill = QLabel(f"🏷️ {self.result['subject']}")
            subject_pill.setStyleSheet("""
                QLabel {
                    background-color: #e3f2fd;
                    color: #1976d2;
                    padding: 4px 12px;
                    border-radius: 12px;
                    font-size: 11px;
                    font-weight: bold;
                }
            """)
            metadata_layout.addWidget(subject_pill)
        
        # Page count
        if self.result.get('page_count'):
            pages_pill = QLabel(f"📖 {self.result['page_count']} صفحة")
            pages_pill.setStyleSheet("""
                QLabel {
                    background-color: #f5f5f5;
                    color: #616161;
                    padding: 4px 12px;
                    border-radius: 12px;
                    font-size: 11px;
                }
            """)
            metadata_layout.addWidget(pages_pill)
        
        # Relevance score
        if self.result.get('final_score'):
            score_percent = int(self.result['final_score'] * 100)
            if score_percent >= 80:
                bg_color = "#e8f5e9"
                text_color = "#2e7d32"
            elif score_percent >= 60:
                bg_color = "#fff9c4"
                text_color = "#f57f17"
            else:
                bg_color = "#fce4ec"
                text_color = "#c2185b"
            
            score_pill = QLabel(f"🎯 {score_percent}% مطابقة")
            score_pill.setStyleSheet(f"""
                QLabel {{
                    background-color: {bg_color};
                    color: {text_color};
                    padding: 4px 12px;
                    border-radius: 12px;
                    font-size: 11px;
                    font-weight: bold;
                }}
            """)
            metadata_layout.addWidget(score_pill)
        
        metadata_layout.addStretch()
        content_layout.addLayout(metadata_layout)
        
        # Snippet preview with highlighted text
        snippet = self.result.get('snippet', '')
        if snippet:
            snippet_frame = QFrame()
            snippet_frame.setStyleSheet("""
                QFrame {
                    background-color: #f8f9fa;
                    border-left: 3px solid #007acc;
                    border-radius: 4px;
                    padding: 4px;
                }
            """)
            snippet_layout = QVBoxLayout(snippet_frame)
            snippet_layout.setContentsMargins(12, 8, 12, 8)
            
            snippet_label = QLabel(snippet)
            snippet_label.setWordWrap(True)
            snippet_label.setTextFormat(Qt.TextFormat.RichText)
            snippet_label.setStyleSheet("""
                QLabel {
                    color: #424242;
                    font-size: 12px;
                    line-height: 1.5;
                }
            """)
            snippet_layout.addWidget(snippet_label)
            
            content_layout.addWidget(snippet_frame)
        
        # Footer with action buttons
        footer_layout = QHBoxLayout()
        footer_layout.setSpacing(10)
        
        # Open button
        open_btn = QPushButton("📂 فتح المستند")
        open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_btn.clicked.connect(lambda: self.clicked.emit(self.result))
        open_btn.setStyleSheet("""
            QPushButton {
                background-color: #007acc;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 8px 16px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #005a9e;
            }
            QPushButton:pressed {
                background-color: #004578;
            }
        """)
        footer_layout.addWidget(open_btn)
        
        # Additional info
        if self.result.get('indexed_at'):
            date_label = QLabel(f"📅 تم الفهرسة: {self.result['indexed_at'][:10]}")
            date_label.setStyleSheet("color: #9e9e9e; font-size: 10px;")
            footer_layout.addWidget(date_label)
        
        footer_layout.addStretch()
        content_layout.addLayout(footer_layout)
        
        main_layout.addLayout(content_layout, stretch=1)
    
    def _apply_styles(self):
        """Apply card styling."""
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet("""
            SearchResultCard {
                background-color: #f5f1e8;
                border: 1px solid #e0dace;
                border-radius: 8px;
            }
            SearchResultCard:hover {
                border-color: #007acc;
                background-color: #f9f6ed;
            }
        """)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
    
    def _on_star_clicked(self):
        """Handle star button click."""
        self._is_starred = not self._is_starred
        self.star_btn.setText("⭐" if self._is_starred else "☆")
        self.starred_toggled.emit(self.result['id'], self._is_starred)
    
    def mousePressEvent(self, event):
        """Handle card click."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.result)
        super().mousePressEvent(event)


class SearchView(QWidget):
    """Enhanced search interface with highlighting and suggestions."""
    
    pdf_opened = pyqtSignal(int, dict)  # Emit PDF ID and highlight positions
    
    def __init__(self, search_engine, stats_tracker, db_manager):
        """Initialize search view.
        
        Args:
            search_engine: AdvancedSearchEngine instance
            stats_tracker: StatsTracker instance
            db_manager: DatabaseManager instance
        """
        super().__init__()
        self.search_engine = search_engine
        self.stats_tracker = stats_tracker
        self.db = db_manager
        
        self.current_results = []
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)
        self.setLayout(layout)
        
        # Title with gradient background
        title_container = QFrame()
        title_container.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #007acc, stop:1 #00a8ff);
                border-radius: 8px;
                padding: 15px;
            }
        """)
        title_layout = QHBoxLayout(title_container)
        
        title_label = QLabel("🔍 البحث في المستندات")
        title_font = QFont("Arial", 18, QFont.Weight.Bold)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: white;")
        title_layout.addWidget(title_label)
        
        layout.addWidget(title_container)
        
        # Search bar with shadow effect
        search_container = QFrame()
        search_container.setStyleSheet("""
            QFrame {
                background-color: #f9f6ed;
                border-radius: 8px;
                border: 2px solid #e0dace;
            }
        """)
        search_layout = QHBoxLayout(search_container)
        search_layout.setContentsMargins(10, 5, 10, 5)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("ابحث في ملفات PDF... (استخدم \"عبارات\" أو title:عنوان)")
        self.search_input.setMinimumHeight(45)
        search_font = QFont("Arial", 13)
        self.search_input.setFont(search_font)
        self.search_input.returnPressed.connect(self.perform_search)
        self.search_input.setStyleSheet("""
            QLineEdit {
                border: none;
                padding: 8px;
                background: transparent;
            }
            QLineEdit:focus {
                outline: none;
            }
        """)
        search_layout.addWidget(self.search_input, stretch=3)
        
        # Search button
        search_btn = QPushButton("🔍 بحث")
        search_btn.setMinimumHeight(45)
        search_btn.setMinimumWidth(120)
        search_btn.setFont(QFont("Arial", 13, QFont.Weight.Bold))
        search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        search_btn.clicked.connect(self.perform_search)
        search_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #007acc, stop:1 #005a9e);
                color: white;
                border: none;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #0096e6, stop:1 #007acc);
            }
            QPushButton:pressed {
                background: #004578;
            }
        """)
        search_layout.addWidget(search_btn)
        
        layout.addWidget(search_container)
        
        # Filters row with modern design
        filters_container = QFrame()
        filters_container.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border-radius: 6px;
                padding: 10px;
            }
        """)
        filters_layout = QHBoxLayout(filters_container)
        filters_layout.setSpacing(15)
        
        # Subject filter
        subject_label = QLabel("🏷️ الموضوع:")
        subject_label.setStyleSheet("font-weight: bold; font-size: 12px;")
        filters_layout.addWidget(subject_label)
        
        self.subject_filter = QComboBox()
        self.subject_filter.setMinimumHeight(36)
        self.subject_filter.addItem("جميع المواضيع", None)
        self.load_subjects()
        self.subject_filter.setStyleSheet("""
            QComboBox {
                border: 1px solid #c9c4b8;
                border-radius: 4px;
                padding: 5px 10px;
                background-color: #f9f6ed;
            }
            QComboBox:hover {
                border-color: #007acc;
            }
            QComboBox::drop-down {
                border: none;
            }
        """)
        filters_layout.addWidget(self.subject_filter, stretch=1)
        
        # Starred filter
        self.starred_checkbox = QPushButton("⭐ المفضلة فقط")
        self.starred_checkbox.setCheckable(True)
        self.starred_checkbox.setMinimumHeight(36)
        self.starred_checkbox.setCursor(Qt.CursorShape.PointingHandCursor)
        self.starred_checkbox.setStyleSheet("""
            QPushButton {
                background-color: #f9f6ed;
                border: 1px solid #c9c4b8;
                border-radius: 4px;
                padding: 5px 15px;
                font-size: 12px;
            }
            QPushButton:hover {
                border-color: #ffc107;
                background-color: #fff9e6;
            }
            QPushButton:checked {
                background-color: #fff9e6;
                border-color: #ffc107;
                font-weight: bold;
            }
        """)
        filters_layout.addWidget(self.starred_checkbox)
        
        filters_layout.addStretch()
        
        layout.addWidget(filters_container)
        
        # Results header with count and sorting
        results_header_layout = QHBoxLayout()
        results_header_layout.setSpacing(15)
        
        self.results_label = QLabel("أدخل كلمة للبحث")
        results_label_font = QFont("Arial", 13, QFont.Weight.Bold)
        self.results_label.setFont(results_label_font)
        self.results_label.setStyleSheet("color: #1a1a1a;")
        results_header_layout.addWidget(self.results_label)
        
        results_header_layout.addStretch()
        
        # Sort options
        sort_label = QLabel("ترتيب حسب:")
        sort_label.setStyleSheet("font-size: 12px; color: #666;")
        results_header_layout.addWidget(sort_label)
        
        self.sort_combo = QComboBox()
        self.sort_combo.addItem("🎯 الأفضل", "relevance")
        self.sort_combo.addItem("📅 الأحدث", "date")
        self.sort_combo.addItem("🔤 الاسم", "name")
        self.sort_combo.currentIndexChanged.connect(self._on_sort_changed)
        self.sort_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #c9c4b8;
                border-radius: 4px;
                padding: 5px 10px;
                background-color: #f9f6ed;
                min-width: 120px;
            }
            QComboBox:hover {
                border-color: #007acc;
            }
        """)
        results_header_layout.addWidget(self.sort_combo)
        
        layout.addLayout(results_header_layout)
        
        # Results scroll area with cards
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: transparent;
                border: none;
            }
        """)
        
        self.results_container = QWidget()
        self.results_layout = QVBoxLayout(self.results_container)
        self.results_layout.setSpacing(12)
        self.results_layout.setContentsMargins(0, 0, 0, 0)
        self.results_layout.addStretch()
        
        scroll_area.setWidget(self.results_container)
        layout.addWidget(scroll_area, stretch=1)
        
        # Help text
        help_label = QLabel("💡 نصيحة: استخدم علامات التنصيص \"\" للبحث عن عبارة كاملة")
        help_label.setStyleSheet("color: #9e9e9e; font-size: 11px; padding: 10px;")
        layout.addWidget(help_label)
    
    def load_subjects(self):
        """Load subject filter options."""
        try:
            subjects = self.db.get_subject_counts()
            for subject, count in subjects.items():
                self.subject_filter.addItem(f"{subject} ({count})", subject)
        except Exception as e:
            logger.error(f"Error loading subjects: {e}")
    
    def perform_search(self):
        """Execute search with advanced ranking."""
        query = self.search_input.text().strip()
        if not query:
            return
        
        try:
            # Build filters
            filters = {}
            
            # Subject filter
            subject = self.subject_filter.currentData()
            if subject:
                filters['subject'] = subject
            
            # Starred filter
            if self.starred_checkbox.isChecked():
                filters['starred_only'] = True
            
            # Perform search
            logger.info(f"Searching for: {query} with filters: {filters}")
            results = self.search_engine.search(query, filters=filters, limit=50)
            
            # Store results
            self.current_results = results
            
            # Display results
            self.display_results(results, query)
            
        except Exception as e:
            logger.error(f"Search error: {e}")
            self.results_label.setText(f"خطأ في البحث: {str(e)}")
    
    def display_results(self, results: list, query: str):
        """Display search results with enhanced cards.
        
        Args:
            results: List of search results
            query: Search query
        """
        # Clear existing results
        while self.results_layout.count() > 1:  # Keep the stretch at the end
            item = self.results_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        if not results:
            # Show empty state
            empty_state = QFrame()
            empty_state.setStyleSheet("""
                QFrame {
                    background-color: #f9f6ed;
                    border: 2px dashed #c9c4b8;
                    border-radius: 8px;
                    padding: 40px;
                }
            """)
            empty_layout = QVBoxLayout(empty_state)
            empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            empty_icon = QLabel("🔍")
            empty_icon.setStyleSheet("font-size: 48px;")
            empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_layout.addWidget(empty_icon)
            
            empty_text = QLabel("لم يتم العثور على نتائج")
            empty_text.setFont(QFont("Arial", 16, QFont.Weight.Bold))
            empty_text.setStyleSheet("color: #666; margin-top: 10px;")
            empty_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_layout.addWidget(empty_text)
            
            empty_hint = QLabel("جرّب استخدام كلمات مفتاحية مختلفة أو قم بإزالة الفلاتر")
            empty_hint.setStyleSheet("color: #999; font-size: 12px; margin-top: 5px;")
            empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_layout.addWidget(empty_hint)
            
            self.results_layout.insertWidget(0, empty_state)
            self.results_label.setText("لم يتم العثور على نتائج")
            return
        
        # Update header
        self.results_label.setText(f"وجدت {len(results)} نتيجة")
        
        # Add result cards
        for idx, result in enumerate(results, 1):
            card = SearchResultCard(result, idx, self)
            card.clicked.connect(self._on_card_clicked)
            card.starred_toggled.connect(self._on_star_toggled)
            self.results_layout.insertWidget(idx - 1, card)
        
        logger.info(f"Displayed {len(results)} search results as cards")
    
    def _on_card_clicked(self, result: dict):
        """Handle card click.
        
        Args:
            result: Search result data
        """
        pdf_id = result['id']
        
        # Log click for ranking
        query = self.search_input.text().strip()
        # Find position of this result
        position = next(
            (i for i, r in enumerate(self.current_results) if r['id'] == pdf_id),
            0
        )
        self.search_engine.log_click(pdf_id, query, position)
        
        # Track open event
        self.stats_tracker.track_open(pdf_id)
        
        # Get highlight positions
        highlight_positions = result.get('highlight_positions', {})
        
        # Emit signal with highlight data
        self.pdf_opened.emit(pdf_id, highlight_positions)
        
        logger.info(f"Opening PDF {pdf_id} with highlights: {len(highlight_positions)} pages")
    
    def _on_star_toggled(self, pdf_id: int, is_starred: bool):
        """Handle star toggle.
        
        Args:
            pdf_id: PDF ID
            is_starred: New starred state
        """
        try:
            if is_starred:
                self.db.star_pdf(pdf_id)
                logger.info(f"Starred PDF {pdf_id}")
            else:
                self.db.unstar_pdf(pdf_id)
                logger.info(f"Unstarred PDF {pdf_id}")
        except Exception as e:
            logger.error(f"Error toggling star: {e}")
    
    def _on_sort_changed(self):
        """Handle sort option change."""
        if not self.current_results:
            return
        
        sort_type = self.sort_combo.currentData()
        
        # Sort results
        if sort_type == "relevance":
            # Already sorted by relevance
            pass
        elif sort_type == "date":
            self.current_results.sort(
                key=lambda x: x.get('indexed_at', ''),
                reverse=True
            )
        elif sort_type == "name":
            self.current_results.sort(
                key=lambda x: x.get('filename', '')
            )
        
        # Re-display
        query = self.search_input.text().strip()
        self.display_results(self.current_results, query)
    
    def refresh(self):
        """Refresh view."""
        self.load_subjects()
