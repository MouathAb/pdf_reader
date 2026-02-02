"""
Modern Design System - SaaS Aesthetic
Inspired by Notion, Linear, Raycast

Color Palette, Typography, and Component Styles
"""

# ============================================================================
# COLOR SYSTEM
# ============================================================================

COLORS = {
    # Light Mode (Cream/Beige)
    "light": {
        # Backgrounds - Soft cream/beige for reduced eye strain
        "bg_primary": "#f5f1e8",
        "bg_secondary": "#ede8dd",
        "bg_tertiary": "#e8e3d8",
        "bg_hover": "#e0dace",
        "bg_active": "#d8d3c8",
        
        # Surfaces
        "surface": "#f5f1e8",
        "surface_raised": "#f9f6ed",
        "surface_overlay": "#f9f6ed",
        
        # Borders
        "border_subtle": "#e0dace",
        "border_default": "#c9c4b8",
        "border_strong": "#a8a399",
        
        # Text - Adjusted for cream background
        "text_primary": "#2d2a26",
        "text_secondary": "#5c5850",
        "text_tertiary": "#8b8680",
        "text_inverse": "#f5f1e8",
        
        # Accent
        "accent_primary": "#6366f1",
        "accent_hover": "#4f46e5",
        "accent_active": "#4338ca",
        "accent_subtle": "#eef2ff",
        
        # Status
        "success": "#10b981",
        "success_bg": "#d1fae5",
        "warning": "#f59e0b",
        "warning_bg": "#fef3c7",
        "error": "#ef4444",
        "error_bg": "#fee2e2",
        "info": "#3b82f6",
        "info_bg": "#dbeafe",
        
        # Sidebar
        "sidebar_bg": "#ede8dd",
        "sidebar_hover": "#e0dace",
        "sidebar_active": "#d8d3c8",
        
        # Shadow
        "shadow_sm": "0 1px 2px rgba(0, 0, 0, 0.04)",
        "shadow_md": "0 4px 6px rgba(0, 0, 0, 0.07)",
        "shadow_lg": "0 10px 15px rgba(0, 0, 0, 0.1)",
        "shadow_xl": "0 20px 25px rgba(0, 0, 0, 0.15)",
    },
    
    # Blue Theme
    "blue": {
        # Backgrounds - Soft blue tones
        "bg_primary": "#e8f2f7",
        "bg_secondary": "#dce9f1",
        "bg_tertiary": "#d0e3ec",
        "bg_hover": "#c4dce7",
        "bg_active": "#b8d5e2",
        
        # Surfaces
        "surface": "#e8f2f7",
        "surface_raised": "#f0f7fa",
        "surface_overlay": "#f0f7fa",
        
        # Borders
        "border_subtle": "#c4dce7",
        "border_default": "#a8c8d8",
        "border_strong": "#7fa8bd",
        
        # Text - Adjusted for blue background
        "text_primary": "#1a2b35",
        "text_secondary": "#3d5463",
        "text_tertiary": "#6b8493",
        "text_inverse": "#e8f2f7",
        
        # Accent
        "accent_primary": "#0891b2",
        "accent_hover": "#0e7490",
        "accent_active": "#155e75",
        "accent_subtle": "#cffafe",
        
        # Status
        "success": "#10b981",
        "success_bg": "#d1fae5",
        "warning": "#f59e0b",
        "warning_bg": "#fef3c7",
        "error": "#ef4444",
        "error_bg": "#fee2e2",
        "info": "#0891b2",
        "info_bg": "#cffafe",
        
        # Sidebar
        "sidebar_bg": "#dce9f1",
        "sidebar_hover": "#c4dce7",
        "sidebar_active": "#b8d5e2",
        
        # Shadow
        "shadow_sm": "0 1px 2px rgba(8, 145, 178, 0.06)",
        "shadow_md": "0 4px 6px rgba(8, 145, 178, 0.1)",
        "shadow_lg": "0 10px 15px rgba(8, 145, 178, 0.15)",
        "shadow_xl": "0 20px 25px rgba(8, 145, 178, 0.2)",
    },
    
    # Dark Mode
    "dark": {
        # Backgrounds
        "bg_primary": "#0a0a0a",
        "bg_secondary": "#141414",
        "bg_tertiary": "#1a1a1a",
        "bg_hover": "#262626",
        "bg_active": "#2a2a2a",
        
        # Surfaces
        "surface": "#141414",
        "surface_raised": "#1a1a1a",
        "surface_overlay": "#262626",
        
        # Borders
        "border_subtle": "#262626",
        "border_default": "#404040",
        "border_strong": "#525252",
        
        # Text
        "text_primary": "#fafafa",
        "text_secondary": "#a3a3a3",
        "text_tertiary": "#737373",
        "text_inverse": "#0a0a0a",
        
        # Accent
        "accent_primary": "#818cf8",
        "accent_hover": "#a5b4fc",
        "accent_active": "#c7d2fe",
        "accent_subtle": "#312e81",
        
        # Status
        "success": "#34d399",
        "success_bg": "#064e3b",
        "warning": "#fbbf24",
        "warning_bg": "#78350f",
        "error": "#f87171",
        "error_bg": "#7f1d1d",
        "info": "#60a5fa",
        "info_bg": "#1e3a8a",
        
        # Sidebar
        "sidebar_bg": "#0f0f0f",
        "sidebar_hover": "#1a1a1a",
        "sidebar_active": "#262626",
        
        # Shadow
        "shadow_sm": "0 1px 2px rgba(0, 0, 0, 0.3)",
        "shadow_md": "0 4px 6px rgba(0, 0, 0, 0.4)",
        "shadow_lg": "0 10px 15px rgba(0, 0, 0, 0.5)",
        "shadow_xl": "0 20px 25px rgba(0, 0, 0, 0.6)",
    }
}

# ============================================================================
# TYPOGRAPHY
# ============================================================================

FONTS = {
    "sans": "Inter, SF Pro Display, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif",
    "mono": "SF Mono, Consolas, Monaco, monospace",
    "arabic": "Cairo, Tajawal, SF Arabic, sans-serif",
}

FONT_SIZES = {
    "xs": "11px",
    "sm": "12px",
    "base": "14px",
    "lg": "16px",
    "xl": "18px",
    "xxl": "20px",
    "2xl": "24px",
    "3xl": "30px",
    "4xl": "36px",
}

FONT_WEIGHTS = {
    "normal": "400",
    "medium": "500",
    "semibold": "600",
    "bold": "700",
}

# ============================================================================
# SPACING
# ============================================================================

SPACING = {
    "xs": "4px",
    "sm": "8px",
    "md": "12px",
    "lg": "16px",
    "xl": "24px",
    "2xl": "32px",
    "3xl": "48px",
}

# ============================================================================
# BORDER RADIUS
# ============================================================================

RADIUS = {
    "sm": "6px",
    "md": "8px",
    "lg": "12px",
    "xl": "16px",
    "full": "9999px",
}

# ============================================================================
# MODERN STYLESHEET GENERATOR
# ============================================================================

def get_modern_stylesheet(theme="light"):
    """Generate complete modern stylesheet for the application."""
    c = COLORS[theme]
    
    return f"""
    /* ========================================================================
       GLOBAL STYLES
       ======================================================================== */
    
    * {{
        font-family: {FONTS['sans']};
    }}
    
    QWidget {{
        background-color: {c['bg_primary']};
        color: {c['text_primary']};
        font-size: {FONT_SIZES['base']};
    }}
    
    /* ========================================================================
       MAIN WINDOW
       ======================================================================== */
    
    QMainWindow {{
        background-color: {c['bg_primary']};
        border: none;
    }}
    
    /* ========================================================================
       SIDEBAR
       ======================================================================== */
    
    #Sidebar {{
        background-color: {c['sidebar_bg']};
        border-right: 1px solid {c['border_subtle']};
        padding: {SPACING['lg']};
    }}
    
    #SidebarItem {{
        background-color: transparent;
        border: none;
        border-radius: {RADIUS['md']};
        padding: {SPACING['md']} {SPACING['lg']};
        text-align: left;
        color: {c['text_secondary']};
        font-size: {FONT_SIZES['base']};
        font-weight: {FONT_WEIGHTS['medium']};
    }}
    
    #SidebarItem:hover {{
        background-color: {c['sidebar_hover']};
        color: {c['text_primary']};
    }}
    
    #SidebarItem:checked {{
        background-color: {c['sidebar_active']};
        color: {c['accent_primary']};
        font-weight: {FONT_WEIGHTS['semibold']};
    }}
    
    #SidebarSection {{
        color: {c['text_tertiary']};
        font-size: {FONT_SIZES['xs']};
        font-weight: {FONT_WEIGHTS['semibold']};
        text-transform: uppercase;
        letter-spacing: 0.5px;
        padding: {SPACING['md']} {SPACING['lg']};
        margin-top: {SPACING['xl']};
    }}
    
    /* ========================================================================
       SEARCH BAR (Google-like)
       ======================================================================== */
    
    #SearchContainer {{
        background-color: {c['surface']};
        border: 1px solid {c['border_default']};
        border-radius: {RADIUS['full']};
        padding: {SPACING['sm']} {SPACING['xl']};
    }}
    
    #SearchContainer:hover {{
        border-color: {c['border_strong']};
        box-shadow: {c['shadow_sm']};
    }}
    
    #SearchContainer:focus-within {{
        border-color: {c['accent_primary']};
        box-shadow: 0 0 0 3px {c['accent_subtle']};
    }}
    
    #SearchInput {{
        background-color: transparent;
        border: none;
        color: {c['text_primary']};
        font-size: {FONT_SIZES['base']};
        padding: {SPACING['sm']};
    }}
    
    #SearchInput::placeholder {{
        color: {c['text_tertiary']};
    }}
    
    /* ========================================================================
       PDF CARDS
       ======================================================================== */
    
    #PDFCard {{
        background-color: {c['surface']};
        border: 1px solid {c['border_subtle']};
        border-radius: {RADIUS['lg']};
        padding: {SPACING['lg']};
        margin: {SPACING['sm']};
    }}
    
    #PDFCard:hover {{
        border-color: {c['border_default']};
        box-shadow: {c['shadow_md']};
        transform: translateY(-2px);
    }}
    
    #PDFCardTitle {{
        color: {c['text_primary']};
        font-size: {FONT_SIZES['lg']};
        font-weight: {FONT_WEIGHTS['semibold']};
        margin-bottom: {SPACING['sm']};
    }}
    
    #PDFCardMeta {{
        color: {c['text_secondary']};
        font-size: {FONT_SIZES['sm']};
    }}
    
    /* ========================================================================
       BUTTONS
       ======================================================================== */
    
    QPushButton {{
        background-color: {c['accent_primary']};
        color: {c['text_inverse']};
        border: none;
        border-radius: {RADIUS['md']};
        padding: {SPACING['md']} {SPACING['xl']};
        font-size: {FONT_SIZES['base']};
        font-weight: {FONT_WEIGHTS['medium']};
    }}
    
    QPushButton:hover {{
        background-color: {c['accent_hover']};
    }}
    
    QPushButton:pressed {{
        background-color: {c['accent_active']};
    }}
    
    QPushButton:disabled {{
        background-color: {c['bg_tertiary']};
        color: {c['text_tertiary']};
    }}
    
    #SecondaryButton {{
        background-color: {c['bg_secondary']};
        color: {c['text_primary']};
        border: 1px solid {c['border_default']};
    }}
    
    #SecondaryButton:hover {{
        background-color: {c['bg_hover']};
    }}
    
    #GhostButton {{
        background-color: transparent;
        color: {c['text_secondary']};
        border: none;
    }}
    
    #GhostButton:hover {{
        background-color: {c['bg_hover']};
        color: {c['text_primary']};
    }}
    
    /* ========================================================================
       TAGS / BADGES
       ======================================================================== */
    
    #Tag {{
        background-color: {c['accent_subtle']};
        color: {c['accent_primary']};
        border-radius: {RADIUS['sm']};
        padding: {SPACING['xs']} {SPACING['md']};
        font-size: {FONT_SIZES['xs']};
        font-weight: {FONT_WEIGHTS['medium']};
    }}
    
    #SuccessTag {{
        background-color: {c['success_bg']};
        color: {c['success']};
    }}
    
    #WarningTag {{
        background-color: {c['warning_bg']};
        color: {c['warning']};
    }}
    
    #ErrorTag {{
        background-color: {c['error_bg']};
        color: {c['error']};
    }}
    
    /* ========================================================================
       SCROLLBARS
       ======================================================================== */
    
    QScrollBar:vertical {{
        background-color: transparent;
        width: 8px;
        border: none;
    }}
    
    QScrollBar::handle:vertical {{
        background-color: {c['border_default']};
        border-radius: 4px;
        min-height: 30px;
    }}
    
    QScrollBar::handle:vertical:hover {{
        background-color: {c['border_strong']};
    }}
    
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    
    QScrollBar:horizontal {{
        background-color: transparent;
        height: 8px;
        border: none;
    }}
    
    QScrollBar::handle:horizontal {{
        background-color: {c['border_default']};
        border-radius: 4px;
        min-width: 30px;
    }}
    
    QScrollBar::handle:horizontal:hover {{
        background-color: {c['border_strong']};
    }}
    
    /* ========================================================================
       CONTEXT MENU
       ======================================================================== */
    
    QMenu {{
        background-color: {c['surface_overlay']};
        border: 1px solid {c['border_subtle']};
        border-radius: {RADIUS['md']};
        padding: {SPACING['sm']};
    }}
    
    QMenu::item {{
        background-color: transparent;
        color: {c['text_primary']};
        padding: {SPACING['md']} {SPACING['xl']};
        border-radius: {RADIUS['sm']};
        font-size: {FONT_SIZES['base']};
    }}
    
    QMenu::item:selected {{
        background-color: {c['bg_hover']};
    }}
    
    QMenu::separator {{
        height: 1px;
        background-color: {c['border_subtle']};
        margin: {SPACING['sm']} 0;
    }}
    
    /* ========================================================================
       COMBOBOX
       ======================================================================== */
    
    QComboBox {{
        background-color: {c['surface']};
        border: 1px solid {c['border_default']};
        border-radius: {RADIUS['md']};
        padding: {SPACING['md']} {SPACING['lg']};
        color: {c['text_primary']};
        font-size: {FONT_SIZES['base']};
    }}
    
    QComboBox:hover {{
        border-color: {c['border_strong']};
    }}
    
    QComboBox::drop-down {{
        border: none;
        padding-right: {SPACING['md']};
    }}
    
    /* ========================================================================
       TOOLTIPS
       ======================================================================== */
    
    QToolTip {{
        background-color: {c['surface_overlay']};
        color: {c['text_primary']};
        border: 1px solid {c['border_subtle']};
        border-radius: {RADIUS['sm']};
        padding: {SPACING['sm']} {SPACING['md']};
        font-size: {FONT_SIZES['sm']};
    }}
    
    /* ========================================================================
       ANIMATIONS
       ======================================================================== */
    
    * {{
        transition: all 0.15s cubic-bezier(0.4, 0, 0.2, 1);
    }}
    """

# ============================================================================
# COMPONENT HELPERS
# ============================================================================

def get_card_style(theme="light"):
    """Get modern card styling."""
    c = COLORS[theme]
    return f"""
        background-color: {c['surface']};
        border: 1px solid {c['border_subtle']};
        border-radius: {RADIUS['lg']};
        padding: {SPACING['lg']};
    """

def get_button_style(theme="light", variant="primary"):
    """Get modern button styling."""
    c = COLORS[theme]
    if variant == "primary":
        return f"""
            background-color: {c['accent_primary']};
            color: {c['text_inverse']};
            border: none;
            border-radius: {RADIUS['md']};
            padding: {SPACING['md']} {SPACING['xl']};
            font-weight: {FONT_WEIGHTS['medium']};
        """
    elif variant == "secondary":
        return f"""
            background-color: {c['bg_secondary']};
            color: {c['text_primary']};
            border: 1px solid {c['border_default']};
            border-radius: {RADIUS['md']};
            padding: {SPACING['md']} {SPACING['xl']};
        """
    else:  # ghost
        return f"""
            background-color: transparent;
            color: {c['text_secondary']};
            border: none;
            border-radius: {RADIUS['md']};
            padding: {SPACING['md']} {SPACING['xl']};
        """
