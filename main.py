"""
Modern PDF Reader - Main Application Entry Point
A modern, minimal desktop application for organizing PDFs with SaaS aesthetic.
"""

import sys
import logging
from pathlib import Path

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QFontDatabase

logger = logging.getLogger(__name__)


def setup_logging():
    """Setup logging configuration."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('pdf_reader.log'),
            logging.StreamHandler()
        ]
    )


def main():
    """Main application entry point."""
    try:
        # Setup logging
        setup_logging()
        logger.info("="*60)
        logger.info("Modern PDF Reader Starting (v2.0)")
        logger.info("="*60)
        
        # Create Qt application
        app = QApplication(sys.argv)
        
        # Set application properties
        app.setApplicationName("PDF Reader")
        app.setApplicationVersion("2.0 Modern")
        
        # Set default modern font
        app.setFont(QFont("Inter, SF Pro Display, Segoe UI", 14))
        
        # Import and create modern main window
        from src.ui.modern_main_window import ModernMainWindow
        
        window = ModernMainWindow()
        window.show()
        
        logger.info("Application window displayed")
        
        # Run application event loop
        exit_code = app.exec()
        
        logger.info(f"Application exited with code {exit_code}")
        return exit_code
    
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        print(f"Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
