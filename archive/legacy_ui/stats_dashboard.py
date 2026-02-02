"""Statistics dashboard."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QTabWidget, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal


class StatsDashboard(QWidget):
    """Dashboard showing statistics."""
    
    pdf_clicked = pyqtSignal(int)
    
    def __init__(self, stats_tracker, db_manager):
        super().__init__()
        self.stats_tracker = stats_tracker
        self.db = db_manager
        
        self.init_ui()
        self.load_data()
    
    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Overview stats
        overview = QHBoxLayout()
        
        self.total_label = QLabel()
        self.total_label.setObjectName("headerLabel")
        overview.addWidget(self.total_label)
        
        self.indexed_label = QLabel()
        overview.addWidget(self.indexed_label)
        
        self.starred_label = QLabel()
        overview.addWidget(self.starred_label)
        
        layout.addLayout(overview)
        
        # Tabs for different stats
        tabs = QTabWidget()
        
        # Most opened
        self.most_opened_list = QListWidget()
        self.most_opened_list.itemDoubleClicked.connect(self.on_pdf_clicked)
        tabs.addTab(self.most_opened_list, "🔥 الأكثر فتحاً")
        
        # Most read
        self.most_read_list = QListWidget()
        self.most_read_list.itemDoubleClicked.connect(self.on_pdf_clicked)
        tabs.addTab(self.most_read_list, "📖 الأكثر قراءة")
        
        # Most referenced
        self.most_ref_list = QListWidget()
        self.most_ref_list.itemDoubleClicked.connect(self.on_pdf_clicked)
        tabs.addTab(self.most_ref_list, "⭐ الأكثر إحالة")
        
        # Starred
        self.starred_list = QListWidget()
        self.starred_list.itemDoubleClicked.connect(self.on_pdf_clicked)
        tabs.addTab(self.starred_list, "💫 المفضلة")
        
        layout.addWidget(tabs)
    
    def load_data(self):
        """Load dashboard data."""
        stats = self.stats_tracker.get_overview_stats()
        
        self.total_label.setText(f"المجموع: {stats['total_pdfs']}")
        self.indexed_label.setText(f"مفهرس: {stats['indexed_pdfs']}")
        self.starred_label.setText(f"مفضل: {stats['starred_count']}")
        
        # Most opened
        self.most_opened_list.clear()
        for pdf in self.stats_tracker.get_most_opened(10):
            item = QListWidgetItem(
                f"{pdf['filename']}\n"
                f"فتح: {pdf['open_count']} مرة"
            )
            item.setData(Qt.ItemDataRole.UserRole, pdf['id'])
            self.most_opened_list.addItem(item)
        
        # Most read
        self.most_read_list.clear()
        for pdf in self.stats_tracker.get_most_read(10):
            hours = pdf['total_read_seconds'] / 3600
            item = QListWidgetItem(
                f"{pdf['filename']}\n"
                f"وقت القراءة: {hours:.1f} ساعة"
            )
            item.setData(Qt.ItemDataRole.UserRole, pdf['id'])
            self.most_read_list.addItem(item)
        
        # Most referenced
        self.most_ref_list.clear()
        for pdf in self.stats_tracker.get_most_referenced(10):
            item = QListWidgetItem(
                f"{pdf['filename']}\n"
                f"إحالات: {pdf['reference_count']}"
            )
            item.setData(Qt.ItemDataRole.UserRole, pdf['id'])
            self.most_ref_list.addItem(item)
        
        # Starred
        self.starred_list.clear()
        for pdf in self.db.get_starred_pdfs():
            item = QListWidgetItem(pdf['filename'])
            item.setData(Qt.ItemDataRole.UserRole, pdf['id'])
            self.starred_list.addItem(item)
    
    def on_pdf_clicked(self, item):
        """Handle PDF click."""
        pdf_id = item.data(Qt.ItemDataRole.UserRole)
        self.pdf_clicked.emit(pdf_id)
    
    def refresh(self):
        """Refresh dashboard."""
        self.load_data()
