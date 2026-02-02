"""Modern statistics view with usage analytics."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, 
    QScrollArea, QGridLayout
)
from PyQt6.QtCore import Qt
import logging
from datetime import datetime, timedelta

from .modern_theme import COLORS, SPACING, RADIUS, FONT_SIZES

logger = logging.getLogger(__name__)


class StatCard(QFrame):
    """Card displaying a single statistic."""
    
    def __init__(self, title, value, icon="📊", theme="light", parent=None):
        super().__init__(parent)
        self.theme = theme
        self.setObjectName("StatCard")
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)
        
        # Icon
        icon_label = QLabel(icon)
        icon_label.setStyleSheet("font-size: 36px;")
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_label)
        
        # Value
        value_label = QLabel(str(value))
        value_label.setStyleSheet(f"""
            font-size: 32px;
            font-weight: 700;
            color: {COLORS[theme]['accent_primary']};
        """)
        value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(value_label)
        
        # Title
        title_label = QLabel(title)
        title_label.setStyleSheet(f"""
            font-size: 14px;
            color: {COLORS[theme]['text_secondary']};
        """)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)
        
        self._apply_styles()
    
    def _apply_styles(self):
        """Apply card styling."""
        self.setStyleSheet(f"""
            QFrame#StatCard {{
                background-color: {COLORS[self.theme]['surface']};
                border: 2px solid {COLORS[self.theme]['border_subtle']};
                border-radius: {RADIUS['lg']};
            }}
        """)


class TopPDFCard(QFrame):
    """Card for top read PDF."""
    
    def __init__(self, rank, title, reading_time, theme="light", parent=None):
        super().__init__(parent)
        self.theme = theme
        self.setObjectName("TopPDFCard")
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)
        
        # Rank badge
        rank_label = QLabel(str(rank))
        rank_label.setFixedSize(40, 40)
        rank_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        rank_label.setStyleSheet(f"""
            background-color: {COLORS[theme]['accent_primary']};
            color: white;
            border-radius: 20px;
            font-size: 18px;
            font-weight: 700;
        """)
        layout.addWidget(rank_label)
        
        # Title
        title_label = QLabel(title)
        title_label.setStyleSheet(f"""
            font-size: 15px;
            color: {COLORS[theme]['text_primary']};
        """)
        title_label.setWordWrap(True)
        layout.addWidget(title_label, 1)
        
        # Reading time
        time_label = QLabel(reading_time)
        time_label.setStyleSheet(f"""
            font-size: 14px;
            color: {COLORS[theme]['text_secondary']};
            font-weight: 600;
        """)
        layout.addWidget(time_label)
        
        self._apply_styles()
    
    def _apply_styles(self):
        """Apply card styling."""
        self.setStyleSheet(f"""
            QFrame#TopPDFCard {{
                background-color: {COLORS[self.theme]['surface']};
                border: 1px solid {COLORS[self.theme]['border_subtle']};
                border-radius: {RADIUS['md']};
            }}
        """)


class ModernStatsView(QWidget):
    """Modern statistics and analytics view."""
    
    def __init__(self, db, stats_tracker, parent=None):
        super().__init__(parent)
        self.db = db
        self.stats_tracker = stats_tracker
        self.current_theme = "light"
        self._setup_ui()
        self._load_stats()
    
    def _setup_ui(self):
        """Setup UI."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(24)
        
        # Header
        header = QLabel("إحصائيات المكتبة")
        header.setStyleSheet(f"""
            font-size: {FONT_SIZES['xxl']};
            font-weight: 700;
            color: {COLORS['light']['text_primary']};
        """)
        main_layout.addWidget(header)
        
        # Scroll area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background-color: transparent; border: none; }")
        
        scroll_widget = QWidget()
        self.scroll_layout = QVBoxLayout(scroll_widget)
        self.scroll_layout.setSpacing(24)
        
        # Stats cards container
        self.stats_container = QWidget()
        self.stats_grid = QGridLayout(self.stats_container)
        self.stats_grid.setSpacing(16)
        self.scroll_layout.addWidget(self.stats_container)
        
        # Top PDFs section
        top_pdfs_header = QLabel("الملفات الأكثر قراءة حسب الوقت")
        top_pdfs_header.setStyleSheet(f"""
            font-size: 20px;
            font-weight: 600;
            color: {COLORS['light']['text_primary']};
            margin-top: 16px;
        """)
        self.scroll_layout.addWidget(top_pdfs_header)
        
        self.top_pdfs_container = QWidget()
        self.top_pdfs_layout = QVBoxLayout(self.top_pdfs_container)
        self.top_pdfs_layout.setSpacing(8)
        self.scroll_layout.addWidget(self.top_pdfs_container)
        
        self.scroll_layout.addStretch()
        
        scroll.setWidget(scroll_widget)
        main_layout.addWidget(scroll)
    
    def _load_stats(self):
        """Load and display statistics."""
        try:
            # Clear previous stats
            while self.stats_grid.count():
                item = self.stats_grid.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            
            # Total PDFs
            total_pdfs = self.db.execute("SELECT COUNT(*) FROM pdfs").fetchone()[0]
            
            # Total subjects
            total_subjects = self.db.execute(
                "SELECT COUNT(DISTINCT subject) FROM classifications"
            ).fetchone()[0]
            
            # Favorites count
            favorites = self.db.execute(
                "SELECT COUNT(*) FROM starred_pdfs"
            ).fetchone()[0]
            
            # Recent (last 7 days)
            seven_days_ago = (datetime.now() - timedelta(days=7)).isoformat()
            recent = self.db.execute(
                "SELECT COUNT(*) FROM pdfs WHERE indexed_at >= ?",
                (seven_days_ago,)
            ).fetchone()[0]
            
            # Total pages
            total_pages = self.db.execute(
                "SELECT SUM(page_count) FROM pdfs WHERE page_count IS NOT NULL"
            ).fetchone()[0] or 0
            
            # Create stat cards
            stats = [
                ("📚", total_pdfs, "إجمالي الملفات"),
                ("📂", total_subjects, "المواضيع"),
                ("⭐", favorites, "المفضلة"),
                ("🆕", recent, "إضافات الأسبوع"),
                ("📄", total_pages, "إجمالي الصفحات"),
            ]
            
            for idx, (icon, value, title) in enumerate(stats):
                card = StatCard(title, value, icon, self.current_theme, self)
                row = idx // 3
                col = idx % 3
                self.stats_grid.addWidget(card, row, col)
            
            # Load top PDFs
            self._load_top_pdfs()
        
        except Exception as e:
            logger.error(f"Error loading stats: {e}")
    
    def _load_top_pdfs(self):
        """Load and display most read PDFs by time spent."""
        try:
            # Clear previous
            while self.top_pdfs_layout.count():
                item = self.top_pdfs_layout.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            
            # Get top 10 most read by time
            most_read = self.stats_tracker.get_most_read(limit=10)
            
            if not most_read:
                no_data = QLabel("لا توجد بيانات لعرضها\nابدأ بقراءة ملفات PDF لرؤية الإحصائيات")
                no_data.setStyleSheet(f"""
                    font-size: 15px;
                    color: {COLORS[self.current_theme]['text_secondary']};
                    padding: 24px;
                """)
                no_data.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self.top_pdfs_layout.addWidget(no_data)
                return
            
            # Display top PDFs with reading time
            for idx, pdf in enumerate(most_read, 1):
                filename = pdf.get('filename', 'Unknown')
                total_seconds = pdf.get('total_read_seconds', 0)
                
                # Format reading time
                if total_seconds >= 3600:
                    hours = total_seconds / 3600
                    time_str = f"{hours:.1f} ساعة"
                elif total_seconds >= 60:
                    minutes = total_seconds / 60
                    time_str = f"{minutes:.0f} دقيقة"
                else:
                    time_str = f"{total_seconds} ثانية"
                
                card = TopPDFCard(idx, filename, time_str, self.current_theme, self)
                self.top_pdfs_layout.addWidget(card)
        
        except Exception as e:
            logger.error(f"Error loading top PDFs: {e}")
    
    def set_theme(self, theme):
        """Update theme."""
        self.current_theme = theme
        self._load_stats()

