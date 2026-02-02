# Theme Switcher Feature

## Overview
Added a theme switcher button that allows users to toggle between two color themes:
- **Cream Theme** (light): Soft beige/cream colors for reduced eye strain (#f5f1e8)
- **Blue Theme**: Modern soft blue tones with cyan accents (#e8f2f7, #0891b2)

## Changes Made

### 1. Blue Theme Colors (modern_theme.py)
Added complete blue color palette:
```python
"blue": {
    "bg_primary": "#e8f2f7",      # Soft blue background
    "bg_secondary": "#dce9f1",     # Lighter blue
    "bg_tertiary": "#d0e3ec",      # Even lighter
    "accent_primary": "#0891b2",   # Cyan accent
    # ... 50+ color definitions
}
```

### 2. Theme Switcher Button (ModernTopBar)
- Added 🎨 button in top bar
- Positioned between "Add PDFs" and "View Toggle" buttons
- Tooltip: "تغيير المظهر" (Change Theme)

### 3. Theme Switching Logic (ModernMainWindow)
- `_toggle_theme()`: Toggles between "light" and "blue"
- `_apply_theme()`: Applies current theme to all components
- Updates status bar colors dynamically
- Updates sidebar app title colors
- Shows notification when theme changes

### 4. Dynamic Theme Updates
- Sidebar receives theme parameter
- App title color updates with theme
- Status bar colors update automatically
- Library count label color updates

## How It Works

1. **User clicks 🎨 button**
2. Current theme toggles: light ↔ blue
3. All UI components refresh with new colors:
   - Background colors
   - Text colors
   - Accent colors
   - Borders and shadows
4. Status bar shows: "تم التبديل إلى المظهر الأزرق/الكريمي"

## Theme Colors Comparison

### Cream Theme (light)
- Primary BG: #f5f1e8 (warm cream)
- Secondary BG: #ede8dd (lighter cream)
- Accent: #6366f1 (indigo)
- Text: #2d2a26 (dark brown)

### Blue Theme
- Primary BG: #e8f2f7 (soft blue)
- Secondary BG: #dce9f1 (lighter blue)
- Accent: #0891b2 (cyan)
- Text: #1e3a4c (dark blue)

## Files Modified
1. `src/ui/modern_main_window.py` - Added button and switching logic
2. `src/ui/modern_theme.py` - Added blue theme colors

## Future Enhancements
- Save theme preference to config file
- Add more theme options (dark, green, purple, etc.)
- Add theme preview in settings
- Add keyboard shortcut for theme switching (Ctrl+T)
