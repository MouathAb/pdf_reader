"""Modern main window with sidebar navigation - SaaS aesthetic."""

import sys
import logging
from pathlib import Path
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QFileDialog, QMessageBox, QLabel,
    QFrame, QScrollArea, QStackedWidget, QSizePolicy
)
from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon, QFont

from .modern_theme import get_modern_stylesheet, COLORS, SPACING, RADIUS
from ..core import create_search_engine, create_stats_tracker
from ..database import DatabaseManager
from ..ml import create_classifier

logger = logging.getLogger(__name__)


class ModernSidebar(QFrame):
    """Modern sidebar with navigation."""
    
    navigate = pyqtSignal(str)  # Emit view name
    
    def __init__(self, parent=None, theme="light"):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(240)
        self.current_button = None
        self.theme = theme
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup sidebar UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 20, 12, 20)
        layout.setSpacing(8)
        
        # Logo/App Name
        self.app_title = QLabel("📚 قارئ PDF")
        self._update_app_title_style()
        layout.addWidget(self.app_title)
        
        layout.addSpacing(20)
        
        # Navigation sections
        self._add_section(layout, "الرئيسية")
        self.home_btn = self._add_nav_button(layout, "🏠", "الصفحة الرئيسية", "home")
        self.search_btn = self._add_nav_button(layout, "🔍", "البحث", "search")
        
        self._add_section(layout, "المكتبة")
        self.subjects_btn = self._add_nav_button(layout, "📑", "المواضيع", "subjects")
        self.favorites_btn = self._add_nav_button(layout, "⭐", "المفضلة", "favorites")
        self.recent_btn = self._add_nav_button(layout, "🕐", "الأخيرة", "recent")
        
        self._add_section(layout, "الإحصائيات")
        self.stats_btn = self._add_nav_button(layout, "📊", "الإحصائيات", "stats")
        
        layout.addStretch()
        
        # Settings at bottom
        self._add_section(layout, "الإعدادات")
        self.settings_btn = self._add_nav_button(layout, "⚙️", "الإعدادات", "settings")
        
        # Set home as default
        self.home_btn.setChecked(True)
        self.current_button = self.home_btn
    
    def _add_section(self, layout, title):
        """Add section header."""
        section = QLabel(title)
        section.setObjectName("SidebarSection")
        layout.addWidget(section)
    
    def _add_nav_button(self, layout, icon, text, view_name, checkable=True):
        """Add navigation button."""
        btn = QPushButton(f"{icon}  {text}")
        btn.setObjectName("SidebarItem")
        btn.setCheckable(checkable)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setMinimumHeight(40)
        
        if checkable:
            btn.clicked.connect(lambda: self._on_nav_click(btn, view_name))
        else:
            btn.clicked.connect(lambda: self.navigate.emit(view_name))
        
        layout.addWidget(btn)
        return btn
    
    def _on_nav_click(self, button, view_name):
        """Handle navigation click."""
        if self.current_button and self.current_button != button:
            self.current_button.setChecked(False)
        
        button.setChecked(True)
        self.current_button = button
        self.navigate.emit(view_name)
    
    def _update_app_title_style(self):
        """Update app title style based on theme."""
        self.app_title.setStyleSheet(f"""
            font-size: 20px;
            font-weight: 600;
            color: {COLORS[self.theme]['text_primary']};
            padding: 12px;
        """)
    
    def update_theme(self, theme):
        """Update theme."""
        self.theme = theme
        self._update_app_title_style()


class ModernTopBar(QFrame):
    """Modern top bar with centered search."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("TopBar")
        self.setMinimumHeight(70)
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup top bar UI."""
        layout = QHBoxLayout(self)
        layout.setContentsMargins(24, 12, 24, 12)
        
        # Left: Current view title
        self.title_label = QLabel("الصفحة الرئيسية")
        self.title_label.setStyleSheet(f"""
            font-size: 24px;
            font-weight: 600;
            color: {COLORS['light']['text_primary']};
        """)
        layout.addWidget(self.title_label)
        
        layout.addStretch()
        
        # Right: Actions
        self.add_btn = QPushButton("📥 إضافة ملفات PDF")
        self.add_btn.setObjectName("PrimaryButton")
        self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_btn.setMinimumHeight(40)
        self.add_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['light']['accent_primary']};
                color: white;
                border: none;
                border-radius: {RADIUS['md']};
                padding: 0 24px;
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {COLORS['light']['accent_hover']};
            }}
        """)
        layout.addWidget(self.add_btn)
        
        # Theme switcher button
        self.theme_btn = QPushButton("🎨")
        self.theme_btn.setObjectName("GhostButton")
        self.theme_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.theme_btn.setFixedSize(40, 40)
        self.theme_btn.setToolTip("تغيير المظهر")
        self.theme_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['light']['bg_tertiary']};
                border: 2px solid {COLORS['light']['border_default']};
                border-radius: {RADIUS['md']};
                font-size: 18px;
            }}
            QPushButton:hover {{
                background-color: {COLORS['light']['accent_subtle']};
                border-color: {COLORS['light']['accent_primary']};
            }}
        """)
        layout.addWidget(self.theme_btn)
        
        # View toggle
        view_toggle = QPushButton("⊞")
        view_toggle.setObjectName("GhostButton")
        view_toggle.setCursor(Qt.CursorShape.PointingHandCursor)
        view_toggle.setFixedSize(40, 40)
        view_toggle.setToolTip("تبديل العرض")
        layout.addWidget(view_toggle)
    
    def set_title(self, title):
        """Update title."""
        self.title_label.setText(title)
    
    def show_add_button(self, show=True):
        """Show or hide add button."""
        self.add_btn.setVisible(show)


class ModernMainWindow(QMainWindow):
    """Modern main window with sidebar layout."""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("قارئ PDF - نسخة حديثة")
        self.setMinimumSize(1200, 800)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        # Theme
        self.current_theme = "light"
        
        # Initialize components
        self._init_components()
        self._setup_ui()
        self._apply_theme()
        
        # Show window
        self.showMaximized()
    
    def _init_components(self):
        """Initialize core components."""
        try:
            # Database (use data directory)
            from pathlib import Path
            data_dir = Path("data")
            data_dir.mkdir(exist_ok=True)
            
            self.db = DatabaseManager(str(data_dir / "pdf_library.db"))
            
            # Search engine
            self.search_engine = create_search_engine(self.db)
            
            # Stats tracker
            self.stats_tracker = create_stats_tracker(self.db)
            
            # Classifier (use absolute path to config)
            config_path = Path(__file__).parent.parent.parent / "config.yaml"
            self.classifier = create_classifier(str(config_path) if config_path.exists() else None)
            
            logger.info("Core components initialized")
        
        except Exception as e:
            logger.error(f"Initialization error: {e}")
            QMessageBox.critical(self, "Error", f"Failed to initialize: {e}")
            sys.exit(1)
    
    def _setup_ui(self):
        """Setup modern UI layout."""
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        
        # Main layout
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Sidebar
        self.sidebar = ModernSidebar(self, self.current_theme)
        self.sidebar.navigate.connect(self._on_navigate)
        main_layout.addWidget(self.sidebar)
        
        # Right side container
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)
        
        # Top bar
        self.top_bar = ModernTopBar(self)
        right_layout.addWidget(self.top_bar)
        
        # Content area (stacked widget for different views)
        self.content_stack = QStackedWidget()
        right_layout.addWidget(self.content_stack)
        
        # Add views (will implement these)
        self._create_views()
        
        main_layout.addWidget(right_container, stretch=1)
        
        # Status bar
        self._create_status_bar()
        
        # Connect Add PDFs button
        self.top_bar.add_btn.clicked.connect(self.home_view.open_add_pdfs_dialog)
        
        # Connect theme button
        self.top_bar.theme_btn.clicked.connect(self._toggle_theme)
    
    def _create_views(self):
        """Create all views."""
        # Home view
        from .modern_home import ModernHomeView
        self.home_view = ModernHomeView(self.db, self.stats_tracker, self.classifier, self)
        self.content_stack.addWidget(self.home_view)
        
        # Search view
        from .modern_search import ModernSearchView
        self.search_view = ModernSearchView(self.search_engine, self.stats_tracker, self.db, self)
        self.content_stack.addWidget(self.search_view)
        
        # Subjects view
        from .modern_subjects import ModernSubjectsView
        self.subjects_view = ModernSubjectsView(self.db, self)
        self.content_stack.addWidget(self.subjects_view)
        
        # Stats view
        from .modern_stats import ModernStatsView
        self.stats_view = ModernStatsView(self.db, self.stats_tracker, self)
        self.content_stack.addWidget(self.stats_view)
        
        # PDF Viewer (full screen when opened)
        from .pdf_viewer import PDFViewer
        from ..ai import LLMService
        
        # Initialize LLM service
        self.llm_service = LLMService()
        
        self.pdf_viewer = PDFViewer(self.stats_tracker, self.llm_service, self.db)
        self.content_stack.addWidget(self.pdf_viewer)
    
    def _create_status_bar(self):
        """Create modern status bar."""
        status = self.statusBar()
        status.setStyleSheet(f"""
            QStatusBar {{
                background-color: {COLORS[self.current_theme]['bg_secondary']};
                border-top: 1px solid {COLORS[self.current_theme]['border_subtle']};
                padding: 8px 24px;
            }}
        """)
        
        # Privacy indicator
        privacy_label = QLabel("🔒 معالجة محلية فقط")
        privacy_label.setStyleSheet(f"""
            color: {COLORS[self.current_theme]['success']};
            font-size: 12px;
            font-weight: 500;
        """)
        status.addPermanentWidget(privacy_label)
        
        # Library count
        self.lib_count_label = QLabel()
        self._update_library_count()
        status.addPermanentWidget(self.lib_count_label)
    
    def _update_library_count(self):
        """Update library count in status bar."""
        try:
            count = self.db.execute("SELECT COUNT(*) FROM pdfs").fetchone()[0]
            self.lib_count_label.setText(f"📚 {count} ملف")
            self.lib_count_label.setStyleSheet(f"""
                color: {COLORS[self.current_theme]['text_secondary']};
                font-size: 12px;
            """)
        except Exception as e:
            logger.error(f"Error updating library count: {e}")
    
    def _on_navigate(self, view_name):
        """Handle navigation."""
        view_titles = {
            "home": ("الصفحة الرئيسية", 0),
            "search": ("البحث", 1),
            "subjects": ("المواضيع", 2),
            "stats": ("الإحصائيات", 3),
            "favorites": ("المفضلة", 0),  # Show home view with filter
            "recent": ("الأخيرة", 0),  # Show home view with filter
        }
        
        if view_name in view_titles:
            title, index = view_titles[view_name]
            self.top_bar.set_title(title)
            self.content_stack.setCurrentIndex(index)
            
            # Show/hide add button based on view
            if view_name in ["home", "favorites", "recent"]:
                self.top_bar.show_add_button(view_name == "home")
            else:
                self.top_bar.show_add_button(False)
            
            # Apply filters for favorites/recent
            if view_name == "favorites":
                self.home_view.filter_favorites()
            elif view_name == "recent":
                self.home_view.filter_recent()
            elif view_name == "home":
                self.home_view.clear_filter()
        elif view_name == "settings":
            self._show_settings()
    
    def _apply_theme(self):
        """Apply current theme."""
        self.setStyleSheet(get_modern_stylesheet(self.current_theme))
        
        # Update status bar colors
        if hasattr(self, 'statusBar'):
            self.statusBar().setStyleSheet(f"""
                QStatusBar {{
                    background-color: {COLORS[self.current_theme]['bg_secondary']};
                    border-top: 1px solid {COLORS[self.current_theme]['border_subtle']};
                    padding: 8px 24px;
                }}
            """)
        
        # Update library count label color
        if hasattr(self, 'lib_count_label'):
            self.lib_count_label.setStyleSheet(f"""
                color: {COLORS[self.current_theme]['text_secondary']};
                font-size: 12px;
            """)
        
        # Update sidebar app title color
        if hasattr(self, 'sidebar'):
            # Force sidebar to refresh its stylesheet
            self.sidebar.setStyleSheet(self.sidebar.styleSheet())
    
    def _toggle_theme(self):
        """Toggle between light (cream) and blue themes."""
        # Toggle theme
        self.current_theme = "blue" if self.current_theme == "light" else "light"
        
        # Apply new theme
        self._apply_theme()
        
        # Update sidebar theme
        if hasattr(self, 'sidebar'):
            self.sidebar.update_theme(self.current_theme)
        
        # Show notification
        theme_name = "الأزرق" if self.current_theme == "blue" else "الكريمي"
        self.statusBar().showMessage(f"تم التبديل إلى المظهر {theme_name}", 2000)
    
    def _show_settings(self):
        """Show settings dialog."""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QPushButton, QLabel
        
        dialog = QDialog(self)
        dialog.setWindowTitle("الإعدادات")
        dialog.setMinimumSize(400, 300)
        layout = QVBoxLayout(dialog)
        
        layout.addWidget(QLabel("الإعدادات - قريباً"))
        
        close_btn = QPushButton("إغلاق")
        close_btn.clicked.connect(dialog.close)
        layout.addWidget(close_btn)
        
        dialog.exec()
    
    def refresh_data(self):
        """Refresh all views."""
        self.home_view._load_pdfs()
        self._update_library_count()
    
    def closeEvent(self, event):
        """Handle window close."""
        # Clean up
        if hasattr(self, 'pdf_viewer'):
            self.pdf_viewer.close()
        
        if hasattr(self, 'db'):
            self.db.close()
        
        event.accept()
