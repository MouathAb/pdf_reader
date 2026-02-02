"""
Home Screen

Main dashboard showing recent PDFs, starred items, and analytics.
"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QGridLayout
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from .design_system import Colors, Fonts, Spacing, Icons, BorderRadius
from typing import List, Dict, Optional


class StatCard(QFrame):
    """Statistic card widget."""
    
    clicked = pyqtSignal(str)  # Emits card type ('subjects', 'starred', 'stats')
    
    def __init__(self, icon: str, value: str, label: str, card_type: str, parent=None):
        super().__init__(parent)
        self.card_type = card_type
        self._setup_ui(icon, value, label)
        self._apply_styles()
    
    def _setup_ui(self, icon, value, label):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(Spacing.SM)
        
        # Icon
        icon_label = QLabel(icon)
        icon_label.setFont(QFont(Fonts.ARABIC_PRIMARY, 32))
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_label)
        
        # Value
        self.value_label = QLabel(value)
        self.value_label.setFont(Fonts.get_font(Fonts.H1, Fonts.BOLD))
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.value_label)
        
        # Label
        label_widget = QLabel(label)
        label_widget.setFont(Fonts.get_font(Fonts.BODY, Fonts.REGULAR))
        label_widget.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        label_widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label_widget)
        
        self.setCursor(Qt.CursorShape.PointingHandCursor)
    
    def _apply_styles(self):
        self.setStyleSheet(f"""
            StatCard {{
                background-color: {Colors.BG_SECONDARY};
                border-radius: {BorderRadius.MEDIUM}px;
                border: 2px solid {Colors.BORDER_LIGHT};
                min-height: 140px;
                min-width: 180px;
            }}
            StatCard:hover {{
                border-color: {Colors.PRIMARY};
            }}
        """)
    
    def mousePressEvent(self, event):
        """Handle click."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.card_type)
    
    def update_value(self, value: str):
        """Update displayed value."""
        self.value_label.setText(value)


class PDFListItem(QFrame):
    """PDF list item widget."""
    
    clicked = pyqtSignal(int)  # Emits pdf_id
    
    def __init__(self, pdf_data: Dict, parent=None):
        super().__init__(parent)
        self.pdf_id = pdf_data['id']
        self._setup_ui(pdf_data)
        self._apply_styles()
    
    def _setup_ui(self, pdf_data):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(Spacing.MD, Spacing.MD, Spacing.MD, Spacing.MD)
        layout.setSpacing(Spacing.MD)
        
        # Icon
        icon_label = QLabel(Icons.PDF)
        icon_label.setFont(QFont(Fonts.ARABIC_PRIMARY, 24))
        layout.addWidget(icon_label)
        
        # Content
        content_layout = QVBoxLayout()
        content_layout.setSpacing(Spacing.XS)
        
        # Filename
        filename = pdf_data.get('filename', 'Unknown')
        filename_label = QLabel(filename)
        filename_label.setFont(Fonts.get_font(Fonts.BODY, Fonts.SEMIBOLD))
        filename_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY};")
        content_layout.addWidget(filename_label)
        
        # Metadata
        metadata_parts = []
        if 'subject' in pdf_data and pdf_data['subject']:
            metadata_parts.append(pdf_data['subject'])
        if 'page_count' in pdf_data:
            metadata_parts.append(f"{pdf_data['page_count']} صفحة")
        if 'last_opened' in pdf_data and pdf_data['last_opened']:
            metadata_parts.append(f"آخر قراءة: {self._format_time(pdf_data['last_opened'])}")
        
        metadata = " • ".join(metadata_parts)
        metadata_label = QLabel(metadata)
        metadata_label.setFont(Fonts.get_font(Fonts.BODY_SMALL, Fonts.REGULAR))
        metadata_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        content_layout.addWidget(metadata_label)
        
        layout.addLayout(content_layout, 1)
        
        # Badge (open count)
        if 'open_count' in pdf_data and pdf_data['open_count']:
            badge = QLabel(f"فُتح {pdf_data['open_count']} مرة")
            badge.setFont(Fonts.get_font(Fonts.CAPTION, Fonts.MEDIUM))
            badge.setStyleSheet(f"""
                background-color: {Colors.PRIMARY_LIGHT};
                color: {Colors.TEXT_INVERSE};
                padding: 4px 12px;
                border-radius: {BorderRadius.ROUND}px;
            """)
            layout.addWidget(badge)
        
        self.setCursor(Qt.CursorShape.PointingHandCursor)
    
    def _apply_styles(self):
        self.setStyleSheet(f"""
            PDFListItem {{
                background-color: {Colors.BG_SECONDARY};
                border-radius: {BorderRadius.SMALL}px;
                border: 1px solid {Colors.BORDER_LIGHT};
            }}
            PDFListItem:hover {{
                background-color: {Colors.BG_TERTIARY};
                border-color: {Colors.PRIMARY_LIGHT};
            }}
        """)
    
    def mousePressEvent(self, event):
        """Handle click."""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.pdf_id)
    
    @staticmethod
    def _format_time(timestamp: str) -> str:
        """Format timestamp to relative time."""
        from datetime import datetime
        try:
            dt = datetime.fromisoformat(timestamp)
            now = datetime.now()
            diff = now - dt
            
            if diff.days == 0:
                hours = diff.seconds // 3600
                if hours == 0:
                    minutes = diff.seconds // 60
                    return f"منذ {minutes} دقيقة" if minutes > 0 else "الآن"
                return f"منذ {hours} ساعة"
            elif diff.days == 1:
                return "أمس"
            elif diff.days < 7:
                return f"منذ {diff.days} أيام"
            elif diff.days < 30:
                weeks = diff.days // 7
                return f"منذ {weeks} أسبوع"
            else:
                months = diff.days // 30
                return f"منذ {months} شهر"
        except:
            return timestamp


class StarredPDFCard(QFrame):
    """Small card for starred PDF."""
    
    clicked = pyqtSignal(int)
    
    def __init__(self, pdf_data: Dict, parent=None):
        super().__init__(parent)
        self.pdf_id = pdf_data['id']
        self._setup_ui(pdf_data)
        self._apply_styles()
    
    def _setup_ui(self, pdf_data):
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(Spacing.XS)
        
        # Icon with star
        icon_container = QLabel(f"{Icons.PDF}{Icons.STAR}")
        icon_container.setFont(QFont(Fonts.ARABIC_PRIMARY, 32))
        icon_container.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_container)
        
        # Filename (truncated)
        filename = pdf_data.get('filename', 'Unknown')
        if len(filename) > 15:
            filename = filename[:12] + "..."
        
        filename_label = QLabel(filename)
        filename_label.setFont(Fonts.get_font(Fonts.BODY_SMALL, Fonts.MEDIUM))
        filename_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        filename_label.setWordWrap(True)
        layout.addWidget(filename_label)
        
        self.setCursor(Qt.CursorShape.PointingHandCursor)
    
    def _apply_styles(self):
        self.setStyleSheet(f"""
            StarredPDFCard {{
                background-color: {Colors.BG_SECONDARY};
                border-radius: {BorderRadius.MEDIUM}px;
                border: 1px solid {Colors.BORDER_LIGHT};
                min-width: 120px;
                min-height: 120px;
                max-width: 120px;
                max-height: 120px;
            }}
            StarredPDFCard:hover {{
                border-color: {Colors.ACCENT};
            }}
        """)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.pdf_id)


class SectionHeader(QWidget):
    """Section header with title and "View All" link."""
    
    view_all_clicked = pyqtSignal(str)  # Emits section type
    
    def __init__(self, title: str, section_type: str, parent=None):
        super().__init__(parent)
        self.section_type = section_type
        self._setup_ui(title)
    
    def _setup_ui(self, title):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Title
        title_label = QLabel(title)
        title_label.setFont(Fonts.get_font(Fonts.H2, Fonts.BOLD))
        layout.addWidget(title_label)
        
        layout.addStretch()
        
        # View All button
        view_all_btn = QPushButton("عرض الكل ←")
        view_all_btn.setFont(Fonts.get_font(Fonts.BODY, Fonts.MEDIUM))
        view_all_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {Colors.PRIMARY};
                border: none;
                padding: 4px 8px;
            }}
            QPushButton:hover {{
                color: {Colors.PRIMARY_DARK};
                text-decoration: underline;
            }}
        """)
        view_all_btn.clicked.connect(lambda: self.view_all_clicked.emit(self.section_type))
        view_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        layout.addWidget(view_all_btn)


class HomeScreen(QWidget):
    """Main home screen with dashboard."""
    
    # Signals
    pdf_clicked = pyqtSignal(int)
    navigate_to = pyqtSignal(str)  # 'subjects', 'starred', 'search'
    
    def __init__(self, analytics, parent=None):
        super().__init__(parent)
        self.analytics = analytics
        self._setup_ui()
        self.load_data()
    
    def _setup_ui(self):
        # Main layout
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(Spacing.XXL, Spacing.LG, Spacing.XXL, Spacing.LG)
        main_layout.setSpacing(Spacing.XL)
        
        # Scroll area for content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setSpacing(Spacing.XL)
        
        # Stat cards
        self.stat_cards_layout = QHBoxLayout()
        self.stat_cards_layout.setSpacing(Spacing.LG)
        
        self.subjects_card = StatCard(Icons.BOOK, "0", "المواضيع", "subjects")
        self.subjects_card.clicked.connect(self._on_card_clicked)
        self.stat_cards_layout.addWidget(self.subjects_card)
        
        self.starred_card = StatCard(Icons.STAR, "0", "المفضلة", "starred")
        self.starred_card.clicked.connect(self._on_card_clicked)
        self.stat_cards_layout.addWidget(self.starred_card)
        
        self.total_card = StatCard(Icons.TRENDING, "0", "إجمالي الملفات", "stats")
        self.total_card.clicked.connect(self._on_card_clicked)
        self.stat_cards_layout.addWidget(self.total_card)
        
        self.stat_cards_layout.addStretch()
        
        scroll_layout.addLayout(self.stat_cards_layout)
        
        # Most Opened section
        most_opened_header = SectionHeader("الأكثر فتحاً هذا الأسبوع", "most_opened")
        most_opened_header.view_all_clicked.connect(self._on_view_all)
        scroll_layout.addWidget(most_opened_header)
        
        self.most_opened_layout = QVBoxLayout()
        self.most_opened_layout.setSpacing(Spacing.SM)
        scroll_layout.addLayout(self.most_opened_layout)
        
        # Starred section
        starred_header = SectionHeader("المفضلة", "starred")
        starred_header.view_all_clicked.connect(self._on_view_all)
        scroll_layout.addWidget(starred_header)
        
        self.starred_scroll = QScrollArea()
        self.starred_scroll.setFixedHeight(160)
        self.starred_scroll.setWidgetResizable(True)
        self.starred_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.starred_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        starred_container = QWidget()
        self.starred_layout = QHBoxLayout(starred_container)
        self.starred_layout.setSpacing(Spacing.MD)
        self.starred_layout.addStretch()
        
        self.starred_scroll.setWidget(starred_container)
        scroll_layout.addWidget(self.starred_scroll)
        
        # Recently Added section
        recent_header = SectionHeader("المضافة حديثاً", "recent")
        recent_header.view_all_clicked.connect(self._on_view_all)
        scroll_layout.addWidget(recent_header)
        
        self.recent_layout = QVBoxLayout()
        self.recent_layout.setSpacing(Spacing.SM)
        scroll_layout.addLayout(self.recent_layout)
        
        scroll_layout.addStretch()
        
        scroll.setWidget(scroll_widget)
        main_layout.addWidget(scroll)
    
    def load_data(self):
        """Load dashboard data."""
        try:
            # Get dashboard data from analytics
            dashboard = self.analytics.get_dashboard_data()
            
            # Update stat cards
            overview = dashboard.get('overview', {})
            self.subjects_card.update_value(str(overview.get('total_pdfs', 0)))
            self.starred_card.update_value(str(overview.get('starred_count', 0)))
            self.total_card.update_value(str(overview.get('total_pdfs', 0)))
            
            # Load most opened PDFs
            self._load_most_opened(dashboard.get('most_opened', []))
            
            # Load starred PDFs
            self._load_starred(dashboard.get('starred', []))
            
            # Load recent PDFs (use most_opened for now)
            self._load_recent(dashboard.get('most_opened', [])[:3])
            
        except Exception as e:
            print(f"Error loading dashboard data: {e}")
    
    def _load_most_opened(self, pdfs: List[Dict]):
        """Load most opened PDFs."""
        # Clear existing
        while self.most_opened_layout.count():
            child = self.most_opened_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        
        # Add PDFs (limit to 5)
        for pdf in pdfs[:5]:
            item = PDFListItem(pdf)
            item.clicked.connect(self.pdf_clicked.emit)
            self.most_opened_layout.addWidget(item)
        
        if not pdfs:
            empty_label = QLabel("لا توجد ملفات محفوظة")
            empty_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.most_opened_layout.addWidget(empty_label)
    
    def _load_starred(self, pdfs: List[Dict]):
        """Load starred PDFs."""
        # Clear existing
        while self.starred_layout.count() > 1:  # Keep stretch
            child = self.starred_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        
        # Add starred PDFs (limit to 8)
        for pdf in pdfs[:8]:
            card = StarredPDFCard(pdf)
            card.clicked.connect(self.pdf_clicked.emit)
            self.starred_layout.insertWidget(self.starred_layout.count() - 1, card)
        
        if not pdfs:
            empty_label = QLabel("لا توجد ملفات مفضلة")
            empty_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.starred_layout.insertWidget(0, empty_label)
    
    def _load_recent(self, pdfs: List[Dict]):
        """Load recently added PDFs."""
        # Clear existing
        while self.recent_layout.count():
            child = self.recent_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        
        # Add PDFs (limit to 3)
        for pdf in pdfs[:3]:
            item = PDFListItem(pdf)
            item.clicked.connect(self.pdf_clicked.emit)
            self.recent_layout.addWidget(item)
        
        if not pdfs:
            empty_label = QLabel("لا توجد ملفات مضافة حديثاً")
            empty_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.recent_layout.addWidget(empty_label)
    
    def _on_card_clicked(self, card_type: str):
        """Handle stat card click."""
        self.navigate_to.emit(card_type)
    
    def _on_view_all(self, section_type: str):
        """Handle 'View All' click."""
        self.navigate_to.emit(section_type)
    
    def refresh(self):
        """Refresh dashboard data."""
        self.load_data()
