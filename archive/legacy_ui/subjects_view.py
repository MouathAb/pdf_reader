"""
Subjects View Screen

Browse and organize PDFs by category.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QGridLayout,
    QListWidget, QListWidgetItem, QComboBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from .design_system import Colors, Fonts, Spacing, Icons, BorderRadius
from typing import List, Dict


class CategoryCard(QFrame):
    """Category card widget."""
    
    clicked = pyqtSignal(str)  # Emits category name
    
    def __init__(self, category: str, pdf_count: int, last_added: str = "", parent=None):
        super().__init__(parent)
        self.category = category
        self._setup_ui(category, pdf_count, last_added)
        self._apply_styles(category)
    
    def _setup_ui(self, category, pdf_count, last_added):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(Spacing.MD)
        
        # Icon
        icon = self._get_category_icon(category)
        icon_label = QLabel(icon)
        icon_label.setFont(QFont(Fonts.ARABIC_PRIMARY, 48))
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_label)
        
        # Category name
        name_label = QLabel(category)
        name_label.setFont(Fonts.get_font(Fonts.H3, Fonts.BOLD))
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(name_label)
        
        # PDF count
        count_label = QLabel(f"{pdf_count} ملفاً")
        count_label.setFont(Fonts.get_font(Fonts.BODY, Fonts.REGULAR))
        count_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        count_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(count_label)
        
        # Last added
        if last_added:
            last_label = QLabel(f"آخر إضافة: {last_added}")
            last_label.setFont(Fonts.get_font(Fonts.BODY_SMALL, Fonts.REGULAR))
            last_label.setStyleSheet(f"color: {Colors.TEXT_DISABLED};")
            last_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(last_label)
        
        self.setCursor(Qt.CursorShape.PointingHandCursor)
    
    def _apply_styles(self, category):
        color = Colors.get_category_color(category)
        self.setStyleSheet(f"""
            CategoryCard {{
                background-color: {Colors.BG_SECONDARY};
                border-radius: {BorderRadius.MEDIUM}px;
                border: 2px solid {color};
                min-height: 200px;
                min-width: 200px;
            }}
            CategoryCard:hover {{
                border-width: 3px;
                background-color: {Colors.BG_TERTIARY};
            }}
        """)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.category)
    
    @staticmethod
    def _get_category_icon(category: str) -> str:
        """Get icon for category."""
        category_lower = category.lower()
        if 'علم' in category_lower or 'science' in category_lower:
            return "🔬"
        elif 'أدب' in category_lower or 'literature' in category_lower:
            return "📖"
        elif 'دين' in category_lower or 'religion' in category_lower:
            return "🕌"
        elif 'تاريخ' in category_lower or 'history' in category_lower:
            return "🏛️"
        elif 'تقن' in category_lower or 'technology' in category_lower:
            return "💻"
        else:
            return "📚"


class AddCategoryCard(QFrame):
    """Add new category card."""
    
    clicked = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()
        self._apply_styles()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(Spacing.MD)
        
        # Plus icon
        icon_label = QLabel(Icons.ADD)
        icon_label.setFont(QFont(Fonts.ARABIC_PRIMARY, 64))
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_label)
        
        # Text
        text_label = QLabel("إضافة موضوع\nجديد")
        text_label.setFont(Fonts.get_font(Fonts.H3, Fonts.MEDIUM))
        text_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        text_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        layout.addWidget(text_label)
        
        self.setCursor(Qt.CursorShape.PointingHandCursor)
    
    def _apply_styles(self):
        self.setStyleSheet(f"""
            AddCategoryCard {{
                background-color: {Colors.BG_SECONDARY};
                border-radius: {BorderRadius.MEDIUM}px;
                border: 2px dashed {Colors.BORDER_MEDIUM};
                min-height: 200px;
                min-width: 200px;
            }}
            AddCategoryCard:hover {{
                border-color: {Colors.PRIMARY};
                background-color: {Colors.BG_TERTIARY};
            }}
        """)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()


class SubjectsViewScreen(QWidget):
    """Subjects view with category grid."""
    
    # Signals
    category_clicked = pyqtSignal(str)
    add_category_clicked = pyqtSignal()
    back_clicked = pyqtSignal()
    
    def __init__(self, db_manager, parent=None):
        super().__init__(parent)
        self.db = db_manager
        self._setup_ui()
        self.load_categories()
    
    def _setup_ui(self):
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(Spacing.XXL, Spacing.LG, Spacing.XXL, Spacing.LG)
        main_layout.setSpacing(Spacing.LG)
        
        # Header
        header_layout = QHBoxLayout()
        
        # Title
        title = QLabel("المواضيع")
        title.setFont(Fonts.get_font(Fonts.H1, Fonts.BOLD))
        header_layout.addWidget(title)
        
        header_layout.addStretch()
        
        # Search button
        search_btn = QPushButton(f"{Icons.SEARCH} بحث")
        search_btn.setFont(Fonts.get_font(Fonts.BODY, Fonts.MEDIUM))
        header_layout.addWidget(search_btn)
        
        main_layout.addLayout(header_layout)
        
        # Scroll area for grid
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        
        scroll_widget = QWidget()
        self.grid_layout = QGridLayout(scroll_widget)
        self.grid_layout.setSpacing(Spacing.LG)
        
        scroll.setWidget(scroll_widget)
        main_layout.addWidget(scroll)
    
    def load_categories(self):
        """Load categories from database."""
        # Clear grid
        while self.grid_layout.count():
            child = self.grid_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        
        # Get categories
        cursor = self.db.execute("""
            SELECT 
                c.subject as category,
                COUNT(c.pdf_id) as pdf_count,
                MAX(p.indexed_at) as last_added
            FROM classifications c
            JOIN pdfs p ON c.pdf_id = p.id
            GROUP BY c.subject
            ORDER BY pdf_count DESC
        """)
        
        categories = [dict(row) for row in cursor.fetchall()]
        
        # Add category cards
        row, col = 0, 0
        max_cols = 3
        
        for cat in categories:
            card = CategoryCard(
                cat['category'],
                cat['pdf_count'],
                self._format_date(cat.get('last_added', ''))
            )
            card.clicked.connect(self.category_clicked.emit)
            self.grid_layout.addWidget(card, row, col)
            
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
        
        # Add "Add Category" card
        add_card = AddCategoryCard()
        add_card.clicked.connect(self.add_category_clicked.emit)
        self.grid_layout.addWidget(add_card, row, col)
        
        # Fill remaining with stretch
        self.grid_layout.setRowStretch(row + 1, 1)
    
    @staticmethod
    def _format_date(date_str: str) -> str:
        """Format date to relative time."""
        from datetime import datetime
        try:
            dt = datetime.fromisoformat(date_str)
            now = datetime.now()
            diff = now - dt
            
            if diff.days == 0:
                return "اليوم"
            elif diff.days == 1:
                return "أمس"
            elif diff.days < 7:
                return f"منذ {diff.days} أيام"
            elif diff.days < 30:
                return f"منذ {diff.days // 7} أسبوع"
            else:
                return f"منذ {diff.days // 30} شهر"
        except:
            return ""


class CategoryDetailScreen(QWidget):
    """Detail view for a specific category."""
    
    # Signals
    pdf_clicked = pyqtSignal(int)
    back_clicked = pyqtSignal()
    add_pdf_clicked = pyqtSignal(str)  # category name
    
    def __init__(self, db_manager, category: str, parent=None):
        super().__init__(parent)
        self.db = db_manager
        self.category = category
        self._setup_ui()
        self.load_pdfs()
    
    def _setup_ui(self):
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(Spacing.XXL, Spacing.LG, Spacing.XXL, Spacing.LG)
        main_layout.setSpacing(Spacing.LG)
        
        # Header
        header_layout = QHBoxLayout()
        
        # Back button
        back_btn = QPushButton(f"{Icons.BACK}")
        back_btn.setFont(Fonts.get_font(Fonts.H2, Fonts.BOLD))
        back_btn.setProperty("class", "icon")
        back_btn.clicked.connect(self.back_clicked.emit)
        header_layout.addWidget(back_btn)
        
        # Breadcrumb
        breadcrumb = QLabel(f"المواضيع ← {self.category}")
        breadcrumb.setFont(Fonts.get_font(Fonts.H2, Fonts.BOLD))
        header_layout.addWidget(breadcrumb)
        
        header_layout.addStretch()
        
        # Add PDF button
        add_btn = QPushButton(f"{Icons.ADD} إضافة ملف")
        add_btn.clicked.connect(lambda: self.add_pdf_clicked.emit(self.category))
        header_layout.addWidget(add_btn)
        
        main_layout.addLayout(header_layout)
        
        # Controls
        controls_layout = QHBoxLayout()
        
        # PDF count
        self.count_label = QLabel("0 ملفاً")
        self.count_label.setFont(Fonts.get_font(Fonts.BODY, Fonts.MEDIUM))
        self.count_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        controls_layout.addWidget(self.count_label)
        
        controls_layout.addStretch()
        
        # Sort dropdown
        sort_label = QLabel("ترتيب حسب:")
        sort_label.setFont(Fonts.get_font(Fonts.BODY, Fonts.REGULAR))
        controls_layout.addWidget(sort_label)
        
        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["التاريخ", "الاسم", "مرات الفتح", "عدد الصفحات"])
        self.sort_combo.currentTextChanged.connect(self.load_pdfs)
        controls_layout.addWidget(self.sort_combo)
        
        main_layout.addLayout(controls_layout)
        
        # PDF list
        self.pdf_list = QListWidget()
        self.pdf_list.setSpacing(Spacing.SM)
        self.pdf_list.itemClicked.connect(self._on_item_clicked)
        main_layout.addWidget(self.pdf_list)
    
    def load_pdfs(self):
        """Load PDFs for this category."""
        self.pdf_list.clear()
        
        # Determine sort
        sort_by = "p.indexed_at DESC"
        sort_text = self.sort_combo.currentText()
        if sort_text == "الاسم":
            sort_by = "p.filename ASC"
        elif sort_text == "مرات الفتح":
            sort_by = "open_count DESC"
        elif sort_text == "عدد الصفحات":
            sort_by = "p.page_count DESC"
        
        # Query PDFs
        cursor = self.db.execute(f"""
            SELECT 
                p.id, p.filename, p.title, p.path, p.page_count,
                COUNT(po.id) as open_count,
                MAX(po.opened_at) as last_opened
            FROM pdfs p
            JOIN classifications c ON p.id = c.pdf_id
            LEFT JOIN pdf_opens po ON p.id = po.pdf_id
            WHERE c.subject = ?
            GROUP BY p.id
            ORDER BY {sort_by}
        """, (self.category,))
        
        pdfs = [dict(row) for row in cursor.fetchall()]
        
        # Update count
        self.count_label.setText(f"{len(pdfs)} ملفاً")
        
        # Add to list
        for pdf in pdfs:
            self._add_pdf_item(pdf)
        
        if not pdfs:
            # Empty state
            item = QListWidgetItem("لا توجد ملفات في هذا الموضوع")
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(Colors.TEXT_DISABLED)
            self.pdf_list.addItem(item)
    
    def _add_pdf_item(self, pdf: Dict):
        """Add PDF to list."""
        from .home_screen import PDFListItem
        
        item = QListWidgetItem(self.pdf_list)
        item.setData(Qt.ItemDataRole.UserRole, pdf['id'])
        
        widget = PDFListItem(pdf)
        widget.clicked.connect(self.pdf_clicked.emit)
        
        item.setSizeHint(widget.sizeHint())
        self.pdf_list.addItem(item)
        self.pdf_list.setItemWidget(item, widget)
    
    def _on_item_clicked(self, item):
        """Handle item click."""
        pdf_id = item.data(Qt.ItemDataRole.UserRole)
        if pdf_id:
            self.pdf_clicked.emit(pdf_id)
