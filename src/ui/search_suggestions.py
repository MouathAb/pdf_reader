"""Search suggestions and autocomplete widget."""

from PyQt6.QtWidgets import (QLineEdit, QListWidget, QListWidgetItem, QVBoxLayout,
                             QWidget, QCompleter)
from PyQt6.QtCore import Qt, pyqtSignal, QStringListModel, QTimer
from PyQt6.QtGui import QFont
import logging

logger = logging.getLogger(__name__)


class SearchBar(QLineEdit):
    """Search input with autocomplete suggestions."""
    
    # Signal emitted when user selects a suggestion or presses Enter
    searchTriggered = pyqtSignal(str)
    
    def __init__(self, search_engine, parent=None):
        """Initialize search bar.
        
        Args:
            search_engine: AdvancedSearchEngine instance
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.search_engine = search_engine
        
        # Setup UI
        self.setPlaceholderText("ابحث في المستندات...")
        self.setMinimumHeight(40)
        
        # Setup font for Arabic
        font = QFont("Arial", 12)
        self.setFont(font)
        
        # Debounce timer for suggestions
        self.suggestion_timer = QTimer()
        self.suggestion_timer.setSingleShot(True)
        self.suggestion_timer.timeout.connect(self._update_suggestions)
        
        # Completer for autocomplete
        self.completer = QCompleter()
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.completer.setMaxVisibleItems(5)
        
        # Arabic-friendly completer
        completer_font = QFont("Arial", 11)
        self.completer.popup().setFont(completer_font)
        self.completer.popup().setStyleSheet("""
            QListView {
                background-color: #f5f1e8;
                border: 1px solid #c9c4b8;
                padding: 5px;
                direction: rtl;
            }
            QListView::item {
                padding: 8px;
                border-radius: 4px;
            }
            QListView::item:hover {
                background-color: #e8f4f8;
            }
            QListView::item:selected {
                background-color: #007acc;
                color: white;
            }
        """)
        
        self.setCompleter(self.completer)
        
        # Connect signals
        self.textChanged.connect(self._on_text_changed)
        self.returnPressed.connect(self._on_return_pressed)
        self.completer.activated.connect(self._on_suggestion_selected)
        
        # Suggestions model
        self.suggestions_model = QStringListModel()
        self.completer.setModel(self.suggestions_model)
    
    def _on_text_changed(self, text: str):
        """Handle text changed event.
        
        Args:
            text: Current text
        """
        # Debounce suggestion updates
        if len(text) >= 2:
            self.suggestion_timer.start(300)  # 300ms delay
        else:
            self.suggestion_timer.stop()
            self.suggestions_model.setStringList([])
    
    def _update_suggestions(self):
        """Update autocomplete suggestions."""
        query = self.text().strip()
        
        if len(query) < 2:
            return
        
        try:
            # Get suggestions from search engine
            suggestions = self.search_engine.get_search_suggestions(
                query,
                limit=5
            )
            
            # Update completer model
            self.suggestions_model.setStringList(suggestions)
            
            # Show completer if we have suggestions
            if suggestions:
                self.completer.complete()
            
            logger.debug(f"Updated suggestions for '{query}': {suggestions}")
            
        except Exception as e:
            logger.error(f"Error updating suggestions: {e}")
    
    def _on_return_pressed(self):
        """Handle Enter key press."""
        query = self.text().strip()
        if query:
            self.searchTriggered.emit(query)
    
    def _on_suggestion_selected(self, text: str):
        """Handle suggestion selection.
        
        Args:
            text: Selected suggestion
        """
        self.setText(text)
        self.searchTriggered.emit(text)


class SearchSuggestionsWidget(QWidget):
    """Advanced search widget with suggestions dropdown."""
    
    suggestionSelected = pyqtSignal(str)
    
    def __init__(self, search_engine, parent=None):
        """Initialize suggestions widget.
        
        Args:
            search_engine: AdvancedSearchEngine instance
            parent: Parent widget
        """
        super().__init__(parent)
        
        self.search_engine = search_engine
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup UI components."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Search input
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("ابحث في المستندات...")
        self.search_input.setMinimumHeight(40)
        
        # Setup Arabic font
        font = QFont("Arial", 12)
        self.search_input.setFont(font)
        
        layout.addWidget(self.search_input)
        
        # Suggestions list (hidden by default)
        self.suggestions_list = QListWidget()
        self.suggestions_list.setFont(QFont("Arial", 11))
        self.suggestions_list.setMaximumHeight(200)
        self.suggestions_list.hide()
        
        # RTL layout for suggestions
        self.suggestions_list.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        # Style suggestions list
        self.suggestions_list.setStyleSheet("""
            QListWidget {
                background-color: #f5f1e8;
                border: 1px solid #c9c4b8;
                border-top: none;
                direction: rtl;
            }
            QListWidget::item {
                padding: 10px;
                border-bottom: 1px solid #e8e3d8;
            }
            QListWidget::item:hover {
                background-color: #e8f4f8;
            }
            QListWidget::item:selected {
                background-color: #007acc;
                color: white;
            }
        """)
        
        layout.addWidget(self.suggestions_list)
        
        # Setup timer for debouncing
        self.suggestion_timer = QTimer()
        self.suggestion_timer.setSingleShot(True)
        self.suggestion_timer.timeout.connect(self._fetch_suggestions)
        
        # Connect signals
        self.search_input.textChanged.connect(self._on_text_changed)
        self.search_input.returnPressed.connect(self._on_return_pressed)
        self.suggestions_list.itemClicked.connect(self._on_suggestion_clicked)
        
        # Install event filter to hide suggestions on focus loss
        self.search_input.installEventFilter(self)
    
    def _on_text_changed(self, text: str):
        """Handle text change with debouncing."""
        if len(text) >= 2:
            self.suggestion_timer.start(300)  # 300ms delay
        else:
            self.suggestions_list.hide()
            self.suggestion_timer.stop()
    
    def _fetch_suggestions(self):
        """Fetch and display suggestions."""
        query = self.search_input.text().strip()
        
        if len(query) < 2:
            self.suggestions_list.hide()
            return
        
        try:
            # Get suggestions
            suggestions = self.search_engine.get_search_suggestions(
                query,
                limit=5
            )
            
            # Update list
            self.suggestions_list.clear()
            
            if suggestions:
                for suggestion in suggestions:
                    item = QListWidgetItem(suggestion)
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight)
                    self.suggestions_list.addItem(item)
                
                self.suggestions_list.show()
            else:
                self.suggestions_list.hide()
            
        except Exception as e:
            logger.error(f"Error fetching suggestions: {e}")
            self.suggestions_list.hide()
    
    def _on_return_pressed(self):
        """Handle Enter key."""
        query = self.search_input.text().strip()
        if query:
            self.suggestions_list.hide()
            self.suggestionSelected.emit(query)
    
    def _on_suggestion_clicked(self, item: QListWidgetItem):
        """Handle suggestion click."""
        text = item.text()
        self.search_input.setText(text)
        self.suggestions_list.hide()
        self.suggestionSelected.emit(text)
    
    def eventFilter(self, obj, event):
        """Event filter to handle focus loss."""
        if obj == self.search_input:
            if event.type() == event.Type.FocusOut:
                # Hide suggestions when focus is lost
                # Use a timer to allow clicking on suggestions
                QTimer.singleShot(200, self.suggestions_list.hide)
        
        return super().eventFilter(obj, event)
    
    def text(self) -> str:
        """Get current search text."""
        return self.search_input.text()
    
    def setText(self, text: str):
        """Set search text."""
        self.search_input.setText(text)
    
    def clear(self):
        """Clear search input."""
        self.search_input.clear()
        self.suggestions_list.hide()
