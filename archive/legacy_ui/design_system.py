"""
Design System for Arabic PDF Organizer

Centralized color palette, typography, spacing, and component styles
for consistent UI/UX across the application.
"""

from PyQt6.QtGui import QColor, QFont
from PyQt6.QtCore import Qt


class Colors:
    """Application color palette."""
    
    # Primary - Knowledge & Growth
    PRIMARY = "#2E7D32"
    PRIMARY_LIGHT = "#4CAF50"
    PRIMARY_DARK = "#1B5E20"
    
    # Accent - Energy & Action
    ACCENT = "#FF9800"
    ACCENT_LIGHT = "#FFB74D"
    
    # Backgrounds - Comfortable Reading
    BG_PRIMARY = "#FAFAFA"
    BG_SECONDARY = "#FFFFFF"
    BG_TERTIARY = "#F5F5F5"
    
    # Text - Clear Hierarchy
    TEXT_PRIMARY = "#212121"
    TEXT_SECONDARY = "#757575"
    TEXT_DISABLED = "#BDBDBD"
    TEXT_INVERSE = "#FFFFFF"
    
    # Semantic - Status
    SUCCESS = "#4CAF50"
    WARNING = "#FFC107"
    ERROR = "#F44336"
    INFO = "#2196F3"
    
    # Categories
    CATEGORY_SCIENCE = "#1E88E5"
    CATEGORY_LITERATURE = "#8E24AA"
    CATEGORY_RELIGION = "#00897B"
    CATEGORY_HISTORY = "#D84315"
    CATEGORY_TECHNOLOGY = "#5E35B1"
    CATEGORY_OTHER = "#757575"
    
    # Borders & Dividers
    BORDER_LIGHT = "#E0E0E0"
    BORDER_MEDIUM = "#BDBDBD"
    DIVIDER = "#EEEEEE"
    
    @classmethod
    def get_category_color(cls, category: str) -> str:
        """Get color for PDF category."""
        category_lower = category.lower()
        
        if 'علم' in category_lower or 'science' in category_lower:
            return cls.CATEGORY_SCIENCE
        elif 'أدب' in category_lower or 'literature' in category_lower:
            return cls.CATEGORY_LITERATURE
        elif 'دين' in category_lower or 'religion' in category_lower:
            return cls.CATEGORY_RELIGION
        elif 'تاريخ' in category_lower or 'history' in category_lower:
            return cls.CATEGORY_HISTORY
        elif 'تقن' in category_lower or 'technology' in category_lower:
            return cls.CATEGORY_TECHNOLOGY
        else:
            return cls.CATEGORY_OTHER


class Fonts:
    """Typography settings."""
    
    # Font families (Arabic-first)
    ARABIC_PRIMARY = "Dubai"
    ARABIC_SECONDARY = "Segoe UI"
    ARABIC_DISPLAY = "Sakkal Majalla"
    
    # Weights
    LIGHT = 300
    REGULAR = 400
    MEDIUM = 500
    SEMIBOLD = 600
    BOLD = 700
    
    # Sizes (pt)
    DISPLAY = 32
    H1 = 24
    H2 = 20
    H3 = 18
    BODY = 16
    BODY_SMALL = 14
    CAPTION = 12
    
    @classmethod
    def get_font(cls, size: int = BODY, weight: int = REGULAR, family: str = None) -> QFont:
        """
        Get QFont with specified properties.
        
        Args:
            size: Font size in pt
            weight: Font weight (300-700)
            family: Font family or None for default
        
        Returns:
            QFont instance
        """
        font = QFont(family or cls.ARABIC_PRIMARY, size)
        font.setWeight(cls._qt_weight(weight))
        return font
    
    @staticmethod
    def _qt_weight(weight: int) -> QFont.Weight:
        """Convert numeric weight to Qt weight."""
        if weight <= 300:
            return QFont.Weight.Light
        elif weight <= 400:
            return QFont.Weight.Normal
        elif weight <= 500:
            return QFont.Weight.Medium
        elif weight <= 600:
            return QFont.Weight.DemiBold
        else:
            return QFont.Weight.Bold


class Spacing:
    """Spacing scale."""
    
    XS = 4
    SM = 8
    MD = 16
    LG = 24
    XL = 32
    XXL = 48


class BorderRadius:
    """Border radius values."""
    
    SMALL = 4
    MEDIUM = 8
    LARGE = 12
    ROUND = 999


class Animation:
    """Animation timing."""
    
    FAST = 150  # ms
    NORMAL = 250  # ms
    SLOW = 400  # ms


class Shadows:
    """Box shadow definitions for QSS."""
    
    CARD = "0px 2px 8px rgba(0, 0, 0, 0.08)"
    CARD_HOVER = "0px 4px 16px rgba(0, 0, 0, 0.12)"
    MODAL = "0px 8px 32px rgba(0, 0, 0, 0.16)"


class StyleSheets:
    """Pre-built QSS stylesheets."""
    
    @staticmethod
    def get_main_stylesheet() -> str:
        """Get main application stylesheet."""
        return f"""
        /* Global Styles */
        * {{
            font-family: "{Fonts.ARABIC_PRIMARY}", "{Fonts.ARABIC_SECONDARY}";
            font-size: {Fonts.BODY}pt;
        }}
        
        QMainWindow {{
            background-color: {Colors.BG_PRIMARY};
        }}
        
        /* Primary Button */
        QPushButton {{
            background-color: {Colors.PRIMARY};
            color: {Colors.TEXT_INVERSE};
            border: none;
            border-radius: {BorderRadius.SMALL}px;
            padding: 12px 24px;
            font-weight: {Fonts.MEDIUM};
            font-size: {Fonts.BODY}pt;
        }}
        
        QPushButton:hover {{
            background-color: {Colors.PRIMARY_DARK};
        }}
        
        QPushButton:pressed {{
            background-color: {Colors.PRIMARY_DARK};
        }}
        
        QPushButton:disabled {{
            background-color: {Colors.TEXT_DISABLED};
        }}
        
        /* Secondary Button */
        QPushButton[class="secondary"] {{
            background-color: transparent;
            color: {Colors.PRIMARY};
            border: 2px solid {Colors.PRIMARY};
        }}
        
        QPushButton[class="secondary"]:hover {{
            background-color: {Colors.PRIMARY};
            color: {Colors.TEXT_INVERSE};
        }}
        
        /* Icon Button */
        QPushButton[class="icon"] {{
            background-color: transparent;
            border: none;
            padding: 8px;
            border-radius: {BorderRadius.ROUND}px;
        }}
        
        QPushButton[class="icon"]:hover {{
            background-color: {Colors.BG_TERTIARY};
        }}
        
        /* Search Input */
        QLineEdit {{
            background-color: {Colors.BG_SECONDARY};
            border: 2px solid {Colors.BORDER_LIGHT};
            border-radius: {BorderRadius.LARGE}px;
            padding: 12px 20px;
            font-size: {Fonts.BODY}pt;
            color: {Colors.TEXT_PRIMARY};
        }}
        
        QLineEdit:focus {{
            border-color: {Colors.PRIMARY};
        }}
        
        QLineEdit::placeholder {{
            color: {Colors.TEXT_DISABLED};
        }}
        
        /* Cards */
        QFrame[class="card"] {{
            background-color: {Colors.BG_SECONDARY};
            border-radius: {BorderRadius.MEDIUM}px;
            border: 1px solid {Colors.BORDER_LIGHT};
        }}
        
        QFrame[class="card"]:hover {{
            border-color: {Colors.PRIMARY_LIGHT};
        }}
        
        /* Lists */
        QListWidget {{
            background-color: {Colors.BG_SECONDARY};
            border: 1px solid {Colors.BORDER_LIGHT};
            border-radius: {BorderRadius.SMALL}px;
            outline: none;
        }}
        
        QListWidget::item {{
            padding: {Spacing.MD}px;
            border-bottom: 1px solid {Colors.DIVIDER};
        }}
        
        QListWidget::item:hover {{
            background-color: {Colors.BG_TERTIARY};
        }}
        
        QListWidget::item:selected {{
            background-color: {Colors.PRIMARY};
            color: {Colors.TEXT_INVERSE};
        }}
        
        /* Scrollbars */
        QScrollBar:vertical {{
            border: none;
            background-color: {Colors.BG_TERTIARY};
            width: 12px;
            border-radius: 6px;
        }}
        
        QScrollBar::handle:vertical {{
            background-color: {Colors.BORDER_MEDIUM};
            border-radius: 6px;
            min-height: 20px;
        }}
        
        QScrollBar::handle:vertical:hover {{
            background-color: {Colors.PRIMARY_LIGHT};
        }}
        
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            border: none;
            background: none;
        }}
        
        /* Labels */
        QLabel {{
            color: {Colors.TEXT_PRIMARY};
        }}
        
        QLabel[class="secondary"] {{
            color: {Colors.TEXT_SECONDARY};
        }}
        
        QLabel[class="heading"] {{
            font-size: {Fonts.H1}pt;
            font-weight: {Fonts.BOLD};
        }}
        
        /* Combo Box */
        QComboBox {{
            background-color: {Colors.BG_SECONDARY};
            border: 1px solid {Colors.BORDER_LIGHT};
            border-radius: {BorderRadius.SMALL}px;
            padding: 8px 12px;
        }}
        
        QComboBox:hover {{
            border-color: {Colors.PRIMARY};
        }}
        
        QComboBox::drop-down {{
            border: none;
        }}
        
        /* Checkboxes */
        QCheckBox {{
            spacing: 8px;
        }}
        
        QCheckBox::indicator {{
            width: 20px;
            height: 20px;
            border-radius: 4px;
            border: 2px solid {Colors.BORDER_MEDIUM};
        }}
        
        QCheckBox::indicator:checked {{
            background-color: {Colors.PRIMARY};
            border-color: {Colors.PRIMARY};
        }}
        
        /* Tooltips */
        QToolTip {{
            background-color: {Colors.TEXT_PRIMARY};
            color: {Colors.TEXT_INVERSE};
            border: none;
            padding: 8px 12px;
            border-radius: {BorderRadius.SMALL}px;
        }}
        """
    
    @staticmethod
    def get_card_style() -> str:
        """Get card widget style."""
        return f"""
        QFrame {{
            background-color: {Colors.BG_SECONDARY};
            border-radius: {BorderRadius.MEDIUM}px;
            border: 1px solid {Colors.BORDER_LIGHT};
        }}
        """
    
    @staticmethod
    def get_stat_card_style() -> str:
        """Get statistic card style."""
        return f"""
        QFrame {{
            background-color: {Colors.BG_SECONDARY};
            border-radius: {BorderRadius.MEDIUM}px;
            border: 2px solid {Colors.PRIMARY_LIGHT};
            padding: {Spacing.LG}px;
        }}
        """


class Icons:
    """Icon names (using emoji or icon fonts)."""
    
    PDF = "📄"
    FOLDER = "📁"
    STAR = "⭐"
    STAR_OUTLINE = "☆"
    SEARCH = "🔍"
    SETTINGS = "⚙️"
    USER = "👤"
    HOME = "🏠"
    BOOK = "📚"
    TRENDING = "📊"
    CLOCK = "🕐"
    DOWNLOAD = "📥"
    CLOSE = "✕"
    BACK = "←"
    FORWARD = "→"
    ADD = "+"
    MENU = "☰"


# Convenience functions

def apply_global_styles(app):
    """
    Apply global stylesheet to application.
    
    Args:
        app: QApplication instance
    """
    app.setStyleSheet(StyleSheets.get_main_stylesheet())


def create_card_widget():
    """
    Create a styled card frame.
    
    Returns:
        QFrame with card styling
    """
    from PyQt6.QtWidgets import QFrame
    
    card = QFrame()
    card.setProperty("class", "card")
    card.setStyleSheet(StyleSheets.get_card_style())
    return card
