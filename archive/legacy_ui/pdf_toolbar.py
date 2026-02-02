"""
PDFToolbar - Top toolbar for PDF reader with navigation, zoom, and star button
Optimized for Arabic RTL layout
"""

from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QPushButton, QLabel,
    QComboBox, QLineEdit, QToolButton, QFrame
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QIcon, QFont
from typing import Optional
import sys
sys.path.append('..')
from analytics.local_analytics import LocalAnalytics


class StarButton(QPushButton):
    """
    Animated star/favorite button with analytics integration.
    """
    
    star_toggled = pyqtSignal(bool)  # Emits True if starred, False if unstarred
    
    def __init__(self, pdf_id: int, analytics: LocalAnalytics, parent=None):
        super().__init__(parent)
        
        self.pdf_id = pdf_id
        self.analytics = analytics
        self.is_starred = False
        
        # Check current star status from database
        self._load_star_status()
        
        # Setup button
        self.setFixedSize(44, 44)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clicked.connect(self.toggle_star)
        
        # Update appearance
        self.update_appearance()
    
    def _load_star_status(self):
        """Load star status from database."""
        try:
            result = self.analytics.db.execute(
                "SELECT is_starred FROM starred_pdfs WHERE pdf_id = ?",
                (self.pdf_id,)
            ).fetchone()
            self.is_starred = result and result[0] == 1
        except:
            self.is_starred = False
    
    def toggle_star(self):
        """Toggle star status with animation."""
        if self.is_starred:
            # Unstar
            self.analytics.track_unstar(self.pdf_id)
            self.is_starred = False
        else:
            # Star
            self.analytics.track_star(self.pdf_id)
            self.is_starred = True
        
        # Update appearance
        self.update_appearance()
        
        # Animate
        self.animate_bounce()
        
        # Emit signal
        self.star_toggled.emit(self.is_starred)
    
    def update_appearance(self):
        """Update button icon and style."""
        if self.is_starred:
            # Filled star (yellow/gold)
            self.setText("★")
            self.setStyleSheet("""
                QPushButton {
                    background-color: #FFD700;
                    color: white;
                    border: none;
                    border-radius: 22px;
                    font-size: 24px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #FFC107;
                }
                QPushButton:pressed {
                    background-color: #FFB300;
                }
            """)
            self.setToolTip("إلغاء التفضيل")
        else:
            # Empty star (gray)
            self.setText("☆")
            self.setStyleSheet("""
                QPushButton {
                    background-color: #F5F5F5;
                    color: #9E9E9E;
                    border: 2px solid #E0E0E0;
                    border-radius: 22px;
                    font-size: 24px;
                }
                QPushButton:hover {
                    background-color: #EEEEEE;
                    color: #757575;
                    border-color: #BDBDBD;
                }
                QPushButton:pressed {
                    background-color: #E0E0E0;
                }
            """)
            self.setToolTip("إضافة إلى المفضلة")
    
    def animate_bounce(self):
        """Bounce animation on click."""
        # Scale up animation
        anim = QPropertyAnimation(self, b"size")
        anim.setDuration(150)
        anim.setStartValue(QSize(44, 44))
        anim.setEndValue(QSize(52, 52))
        anim.setEasingCurve(QEasingCurve.Type.OutBack)
        anim.start()
        
        # Scale back down
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(150, lambda: self._scale_back())
    
    def _scale_back(self):
        """Scale back to normal size."""
        anim = QPropertyAnimation(self, b"size")
        anim.setDuration(150)
        anim.setStartValue(self.size())
        anim.setEndValue(QSize(44, 44))
        anim.setEasingCurve(QEasingCurve.Type.InBack)
        anim.start()


class PageNavigator(QWidget):
    """
    Page navigation control with prev/next buttons and page input.
    RTL-aware: Previous on right, Next on left for Arabic reading.
    """
    
    page_changed = pyqtSignal(int)  # Emits 0-based page number
    
    def __init__(self, total_pages: int, parent=None):
        super().__init__(parent)
        
        self.total_pages = total_pages
        self.current_page = 0
        
        # Layout
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        
        # Next button (on LEFT for RTL)
        self.next_btn = QPushButton("←")
        self.next_btn.setFixedSize(36, 36)
        self.next_btn.setToolTip("الصفحة التالية")
        self.next_btn.clicked.connect(self.next_page)
        self.next_btn.setStyleSheet(self._button_style())
        layout.addWidget(self.next_btn)
        
        # Page info label
        self.page_label = QLabel()
        self.page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.page_label.setFixedWidth(120)
        self.page_label.setStyleSheet("""
            QLabel {
                font-family: 'Dubai';
                font-size: 16px;
                color: #424242;
                padding: 4px 12px;
                background-color: #F5F5F5;
                border-radius: 4px;
            }
        """)
        layout.addWidget(self.page_label)
        
        # Previous button (on RIGHT for RTL)
        self.prev_btn = QPushButton("→")
        self.prev_btn.setFixedSize(36, 36)
        self.prev_btn.setToolTip("الصفحة السابقة")
        self.prev_btn.clicked.connect(self.previous_page)
        self.prev_btn.setStyleSheet(self._button_style())
        layout.addWidget(self.prev_btn)
        
        # Update display
        self.update_page_display()
    
    def _button_style(self) -> str:
        """Get button stylesheet."""
        return """
            QPushButton {
                background-color: #F5F5F5;
                color: #424242;
                border: 1px solid #E0E0E0;
                border-radius: 18px;
                font-size: 18px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #EEEEEE;
                border-color: #BDBDBD;
            }
            QPushButton:pressed {
                background-color: #E0E0E0;
            }
            QPushButton:disabled {
                background-color: #FAFAFA;
                color: #BDBDBD;
                border-color: #EEEEEE;
            }
        """
    
    def set_page(self, page_num: int):
        """Set current page (0-based)."""
        if 0 <= page_num < self.total_pages:
            self.current_page = page_num
            self.update_page_display()
    
    def next_page(self):
        """Go to next page."""
        if self.current_page < self.total_pages - 1:
            self.current_page += 1
            self.update_page_display()
            self.page_changed.emit(self.current_page)
    
    def previous_page(self):
        """Go to previous page."""
        if self.current_page > 0:
            self.current_page -= 1
            self.update_page_display()
            self.page_changed.emit(self.current_page)
    
    def update_page_display(self):
        """Update page label and button states."""
        # Update label (1-based for display)
        self.page_label.setText(f"صفحة {self.current_page + 1} من {self.total_pages}")
        
        # Enable/disable buttons
        self.prev_btn.setEnabled(self.current_page > 0)
        self.next_btn.setEnabled(self.current_page < self.total_pages - 1)


class ZoomControl(QWidget):
    """
    Zoom control with - / % / + buttons.
    """
    
    zoom_in_clicked = pyqtSignal()
    zoom_out_clicked = pyqtSignal()
    zoom_fit_clicked = pyqtSignal()  # Fit to width
    zoom_changed = pyqtSignal(float)  # Emits zoom level (e.g., 1.5 for 150%)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.current_zoom = 100  # Percentage
        
        # Layout
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        
        # Zoom out button
        self.zoom_out_btn = QPushButton("−")
        self.zoom_out_btn.setFixedSize(36, 36)
        self.zoom_out_btn.setToolTip("تصغير (Ctrl + -)")
        self.zoom_out_btn.clicked.connect(self.zoom_out_clicked)
        self.zoom_out_btn.setStyleSheet(self._button_style())
        layout.addWidget(self.zoom_out_btn)
        
        # Zoom percentage label (clickable to fit width)
        self.zoom_label = QPushButton()
        self.zoom_label.setFixedWidth(70)
        self.zoom_label.setFixedHeight(36)
        self.zoom_label.setToolTip("ملائمة العرض")
        self.zoom_label.clicked.connect(self.zoom_fit_clicked)
        self.zoom_label.setStyleSheet("""
            QPushButton {
                font-family: 'Dubai';
                font-size: 15px;
                color: #424242;
                background-color: #F5F5F5;
                border: 1px solid #E0E0E0;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #EEEEEE;
                border-color: #BDBDBD;
            }
        """)
        layout.addWidget(self.zoom_label)
        
        # Zoom in button
        self.zoom_in_btn = QPushButton("+")
        self.zoom_in_btn.setFixedSize(36, 36)
        self.zoom_in_btn.setToolTip("تكبير (Ctrl + +)")
        self.zoom_in_btn.clicked.connect(self.zoom_in_clicked)
        self.zoom_in_btn.setStyleSheet(self._button_style())
        layout.addWidget(self.zoom_in_btn)
        
        # Update display
        self.update_zoom_display()
    
    def _button_style(self) -> str:
        """Get button stylesheet."""
        return """
            QPushButton {
                background-color: #F5F5F5;
                color: #424242;
                border: 1px solid #E0E0E0;
                border-radius: 18px;
                font-size: 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #EEEEEE;
                border-color: #BDBDBD;
            }
            QPushButton:pressed {
                background-color: #E0E0E0;
            }
            QPushButton:disabled {
                background-color: #FAFAFA;
                color: #BDBDBD;
            }
        """
    
    def set_zoom(self, zoom_percentage: int):
        """Set zoom percentage."""
        self.current_zoom = zoom_percentage
        self.update_zoom_display()
    
    def update_zoom_display(self):
        """Update zoom label."""
        self.zoom_label.setText(f"%{self.current_zoom}")
        
        # Enable/disable buttons
        self.zoom_out_btn.setEnabled(self.current_zoom > 50)
        self.zoom_in_btn.setEnabled(self.current_zoom < 300)


class PDFToolbar(QWidget):
    """
    Complete PDF reader toolbar with all controls.
    RTL-optimized layout: [Star] [Search] [Page Nav] [Zoom] [Title] [Back]
    """
    
    back_clicked = pyqtSignal()
    search_clicked = pyqtSignal()
    page_changed = pyqtSignal(int)  # Emits 0-based page number
    zoom_in_clicked = pyqtSignal()
    zoom_out_clicked = pyqtSignal()
    zoom_fit_clicked = pyqtSignal()
    star_toggled = pyqtSignal(bool)
    
    def __init__(
        self,
        pdf_id: int,
        total_pages: int,
        analytics: LocalAnalytics,
        pdf_title: str = "",
        parent=None
    ):
        super().__init__(parent)
        
        self.pdf_id = pdf_id
        self.total_pages = total_pages
        self.analytics = analytics
        self.pdf_title = pdf_title
        
        # Set RTL direction
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        # Setup UI
        self.setFixedHeight(70)
        self.setStyleSheet("""
            PDFToolbar {
                background-color: white;
                border-bottom: 1px solid #E0E0E0;
            }
        """)
        
        # Main layout
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(16)
        
        # Back button (leftmost in RTL = rightmost visually)
        self.back_btn = QPushButton("→ رجوع")
        self.back_btn.setFixedSize(100, 44)
        self.back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.back_btn.clicked.connect(self.back_clicked)
        self.back_btn.setStyleSheet("""
            QPushButton {
                font-family: 'Dubai';
                font-size: 16px;
                color: #424242;
                background-color: #F5F5F5;
                border: 1px solid #E0E0E0;
                border-radius: 8px;
                padding: 8px 16px;
            }
            QPushButton:hover {
                background-color: #EEEEEE;
                border-color: #BDBDBD;
            }
            QPushButton:pressed {
                background-color: #E0E0E0;
            }
        """)
        layout.addWidget(self.back_btn)
        
        # PDF Title
        self.title_label = QLabel(self.pdf_title or "قارئ PDF")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.title_label.setStyleSheet("""
            QLabel {
                font-family: 'Dubai';
                font-size: 20px;
                font-weight: bold;
                color: #212121;
            }
        """)
        layout.addWidget(self.title_label, stretch=1)
        
        # Zoom control
        self.zoom_control = ZoomControl()
        self.zoom_control.zoom_in_clicked.connect(self.zoom_in_clicked)
        self.zoom_control.zoom_out_clicked.connect(self.zoom_out_clicked)
        self.zoom_control.zoom_fit_clicked.connect(self.zoom_fit_clicked)
        layout.addWidget(self.zoom_control)
        
        # Separator
        separator1 = QFrame()
        separator1.setFrameShape(QFrame.Shape.VLine)
        separator1.setStyleSheet("QFrame { color: #E0E0E0; }")
        layout.addWidget(separator1)
        
        # Page navigator
        self.page_nav = PageNavigator(total_pages)
        self.page_nav.page_changed.connect(self.page_changed)
        layout.addWidget(self.page_nav)
        
        # Separator
        separator2 = QFrame()
        separator2.setFrameShape(QFrame.Shape.VLine)
        separator2.setStyleSheet("QFrame { color: #E0E0E0; }")
        layout.addWidget(separator2)
        
        # Search button
        self.search_btn = QPushButton("🔍")
        self.search_btn.setFixedSize(44, 44)
        self.search_btn.setToolTip("البحث في الملف (Ctrl + F)")
        self.search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.search_btn.clicked.connect(self.search_clicked)
        self.search_btn.setStyleSheet("""
            QPushButton {
                background-color: #F5F5F5;
                border: 1px solid #E0E0E0;
                border-radius: 22px;
                font-size: 20px;
            }
            QPushButton:hover {
                background-color: #EEEEEE;
                border-color: #BDBDBD;
            }
            QPushButton:pressed {
                background-color: #E0E0E0;
            }
        """)
        layout.addWidget(self.search_btn)
        
        # Star button (rightmost in RTL = leftmost visually)
        self.star_btn = StarButton(pdf_id, analytics)
        self.star_btn.star_toggled.connect(self.star_toggled)
        layout.addWidget(self.star_btn)
    
    def set_page(self, page_num: int):
        """Update page display."""
        self.page_nav.set_page(page_num)
    
    def set_zoom(self, zoom_percentage: int):
        """Update zoom display."""
        self.zoom_control.set_zoom(zoom_percentage)
    
    def set_title(self, title: str):
        """Update PDF title."""
        self.title_label.setText(title or "قارئ PDF")
    
    def get_star_status(self) -> bool:
        """Get current star status."""
        return self.star_btn.is_starred
