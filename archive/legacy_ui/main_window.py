"""Main application window with Arabic RTL support."""

import sys
import logging
from pathlib import Path
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QPushButton, QFileDialog, QMessageBox,
    QStatusBar, QLabel, QProgressBar
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QIcon, QFont

from ..core import PDFProcessor, FolderIndexer, create_search_engine, create_stats_tracker
from ..database import DatabaseManager
from ..database.backup_manager import BackupManager
from ..database.large_library_optimizer import LargeLibraryOptimizer
from ..database.export_import_manager import ExportImportManager
from ..ml import create_hybrid_classifier
from .search_view import SearchView
from .stats_dashboard import StatsDashboard
from .pdf_viewer import PDFViewer

logger = logging.getLogger(__name__)


class IndexingThread(QThread):
    """Background thread for PDF indexing."""
    
    progress = pyqtSignal(int, int, str)  # current, total, filename
    finished = pyqtSignal(dict)  # statistics
    error = pyqtSignal(str)  # error message
    
    def __init__(self, folder_path, db_manager, thumbnail_dir, classifier):
        super().__init__()
        self.folder_path = folder_path
        self.db_manager = db_manager
        self.thumbnail_dir = thumbnail_dir
        self.classifier = classifier
    
    def run(self):
        """Run indexing in background."""
        try:
            # Index PDFs
            pdf_processor = PDFProcessor()
            indexer = FolderIndexer(pdf_processor)
            
            stats = indexer.index_folder(
                self.folder_path,
                self.db_manager,
                self.thumbnail_dir,
                progress_callback=self.progress.emit
            )
            
            # Classify indexed PDFs
            if stats['processed'] > 0:
                self.classify_pdfs()
            
            self.finished.emit(stats)
        
        except Exception as e:
            logger.error(f"Indexing error: {e}")
            self.error.emit(str(e))
    
    def classify_pdfs(self):
        """Classify all unclassified PDFs."""
        # Get PDFs without classification
        cursor = self.db_manager.execute(
            """
            SELECT p.id, p.extracted_text
            FROM pdfs p
            LEFT JOIN classifications c ON p.id = c.pdf_id
            WHERE c.id IS NULL AND p.extraction_status = 'completed'
            LIMIT 1000
            """
        )
        
        unclassified = cursor.fetchall()
        
        for row in unclassified:
            pdf_id = row['id']
            text = row['extracted_text'] or ''
            
            if text:
                # Classify
                result = self.classifier.classify(text)
                
                if isinstance(result, dict):
                    subject = result['subject']
                    confidence = result['confidence']
                    method = result['method']
                else:
                    subject, confidence = result
                    method = 'tfidf'
                
                # Save classification
                self.db_manager.insert_classification(
                    pdf_id, subject, confidence, method
                )


class MainWindow(QMainWindow):
    """Main application window."""
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        
        # Initialize components
        self.db_manager = DatabaseManager(config['database']['path'])
        self.search_engine = create_search_engine(self.db_manager)
        self.stats_tracker = create_stats_tracker(self.db_manager)
        
        # Initialize storage managers
        self.backup_manager = BackupManager(config['database']['path'])
        self.optimizer = LargeLibraryOptimizer(self.db_manager)
        self.export_manager = ExportImportManager(self.db_manager)
        
        # Initialize classifier
        try:
            use_embeddings = config['classification'].get('use_embeddings', False)
            self.classifier = create_hybrid_classifier(
                use_embeddings=use_embeddings,
                cache_dir=config['cache']['models_path']
            )
        except Exception as e:
            logger.error(f"Error loading classifier: {e}")
            self.classifier = None
        
        self.indexing_thread = None
        
        # Setup UI
        self.init_ui()
        
        # Run auto-backup on startup
        self.run_auto_backup()
        
        # Optimize database if needed
        self.optimize_if_needed()
        
        # Load stylesheet
        self.load_stylesheet()
        
        logger.info("Application started")
    
    def init_ui(self):
        """Initialize user interface."""
        # Set window properties
        self.setWindowTitle(self.config['app']['name'])
        self.setGeometry(100, 100, 
                        self.config['ui']['window_width'],
                        self.config['ui']['window_height'])
        
        # Enable RTL layout for Arabic
        if self.config['ui']['rtl']:
            self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        
        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        layout = QVBoxLayout()
        central_widget.setLayout(layout)
        
        # Top toolbar
        toolbar_layout = self.create_toolbar()
        layout.addLayout(toolbar_layout)
        
        # Tab widget
        self.tab_widget = QTabWidget()
        layout.addWidget(self.tab_widget)
        
        # Create tabs
        self.create_tabs()
        
        # Status bar
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("جاهز")  # Ready in Arabic
        
        # Progress bar for indexing
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.statusBar.addPermanentWidget(self.progress_bar)
    
    def create_toolbar(self):
        """Create top toolbar."""
        toolbar = QHBoxLayout()
        
        # Index folder button
        self.index_btn = QPushButton("📁 فهرسة مجلد")  # Index Folder
        self.index_btn.clicked.connect(self.index_folder)
        toolbar.addWidget(self.index_btn)
        
        # Refresh button
        refresh_btn = QPushButton("🔄 تحديث")  # Refresh
        refresh_btn.clicked.connect(self.refresh_data)
        toolbar.addWidget(refresh_btn)
        
        # Backup button
        backup_btn = QPushButton("💾 نسخ احتياطي")  # Backup
        backup_btn.clicked.connect(self.show_backup_menu)
        toolbar.addWidget(backup_btn)
        
        # Settings button
        settings_btn = QPushButton("⚙️ إعدادات")  # Settings
        settings_btn.clicked.connect(self.show_settings)
        toolbar.addWidget(settings_btn)
        
        # Add stretch
        toolbar.addStretch()
        
        # Stats label
        self.stats_label = QLabel()
        self.update_stats_label()
        toolbar.addWidget(self.stats_label)
        
        return toolbar
    
    def create_tabs(self):
        """Create main tabs."""
        # Search tab
        self.search_view = SearchView(
            self.search_engine,
            self.stats_tracker,
            self.db_manager
        )
        self.search_view.pdf_opened.connect(self.open_pdf)
        self.tab_widget.addTab(self.search_view, "🔍 بحث")  # Search
        
        # Dashboard tab
        self.dashboard = StatsDashboard(
            self.stats_tracker,
            self.db_manager
        )
        self.dashboard.pdf_clicked.connect(self.open_pdf)
        self.tab_widget.addTab(self.dashboard, "📊 لوحة التحكم")  # Dashboard
        
        # PDF Viewer tab (initially empty)
        self.pdf_viewer = PDFViewer(self.stats_tracker)
        self.tab_widget.addTab(self.pdf_viewer, "📄 عارض PDF")  # PDF Viewer
    
    def load_stylesheet(self):
        """Load and apply stylesheet."""
        try:
            style_path = Path(__file__).parent / "resources" / "styles.qss"
            with open(style_path, 'r', encoding='utf-8') as f:
                self.setStyleSheet(f.read())
        except Exception as e:
            logger.warning(f"Could not load stylesheet: {e}")
    
    def index_folder(self):
        """Start folder indexing."""
        # Select folder
        folder = QFileDialog.getExistingDirectory(
            self,
            "اختر مجلد PDF",  # Select PDF folder
            "",
            QFileDialog.Option.ShowDirsOnly
        )
        
        if not folder:
            return
        
        # Confirm
        reply = QMessageBox.question(
            self,
            "تأكيد الفهرسة",  # Confirm indexing
            f"هل تريد فهرسة جميع ملفات PDF في:\n{folder}؟",  # Do you want to index all PDFs in:
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        # Start indexing thread
        thumbnail_dir = self.config['cache']['thumbnails_path']
        
        self.indexing_thread = IndexingThread(
            folder,
            self.db_manager,
            thumbnail_dir,
            self.classifier
        )
        
        self.indexing_thread.progress.connect(self.on_indexing_progress)
        self.indexing_thread.finished.connect(self.on_indexing_finished)
        self.indexing_thread.error.connect(self.on_indexing_error)
        
        # UI updates
        self.index_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.statusBar.showMessage("جاري الفهرسة...")  # Indexing...
        
        self.indexing_thread.start()
    
    def on_indexing_progress(self, current, total, filename):
        """Handle indexing progress update."""
        if total > 0:
            progress = int((current / total) * 100)
            self.progress_bar.setValue(progress)
        
        self.statusBar.showMessage(f"فهرسة: {filename} ({current}/{total})")
    
    def on_indexing_finished(self, stats):
        """Handle indexing completion."""
        self.index_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.statusBar.showMessage("اكتملت الفهرسة")  # Indexing complete
        
        # Show results
        message = f"""اكتملت الفهرسة!
        
معالج: {stats['processed']}
فشل: {stats['failed']}
متخطى: {stats['skipped']}
المجموع: {stats['total']}"""
        
        QMessageBox.information(self, "نتائج الفهرسة", message)
        
        # Refresh data
        self.refresh_data()
    
    def on_indexing_error(self, error):
        """Handle indexing error."""
        self.index_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.statusBar.showMessage("خطأ في الفهرسة")  # Indexing error
        
        QMessageBox.critical(
            self,
            "خطأ",  # Error
            f"حدث خطأ أثناء الفهرسة:\n{error}"
        )
    
    def refresh_data(self):
        """Refresh all data in tabs."""
        self.search_view.refresh()
        self.dashboard.refresh()
        self.update_stats_label()
    
    def update_stats_label(self):
        """Update statistics label."""
        stats = self.db_manager.get_database_stats()
        text = f"📚 {stats['total_pdfs']} ملف | "
        text += f"📄 {stats['total_pages']} صفحة | "
        text += f"💾 {stats['total_size_mb']} MB"
        self.stats_label.setText(text)
    
    def open_pdf(self, pdf_id):
        """Open PDF in viewer."""
        pdf = self.db_manager.get_pdf_by_id(pdf_id)
        if pdf:
            self.pdf_viewer.load_pdf(pdf['path'], pdf_id)
            self.tab_widget.setCurrentWidget(self.pdf_viewer)
    
    def show_settings(self):
        """Show settings dialog."""
        QMessageBox.information(
            self,
            "إعدادات",  # Settings
            "إعدادات التطبيق (قريباً)"  # App settings (coming soon)
        )
    
    def run_auto_backup(self):
        """Run automatic backup on startup."""
        try:
            backup_path = self.backup_manager.auto_backup()
            if backup_path:
                logger.info(f"Auto-backup created: {backup_path}")
        except Exception as e:
            logger.warning(f"Auto-backup failed: {e}")
    
    def optimize_if_needed(self):
        """Optimize database if library is large."""
        try:
            analysis = self.optimizer.analyze_library_size()
            if analysis['total_pdfs'] > 1000:
                logger.info(f"Optimizing database for {analysis['total_pdfs']} PDFs...")
                self.optimizer.optimize_database()
                self.optimizer.create_partitioning_indexes()
                logger.info("Database optimization complete")
        except Exception as e:
            logger.warning(f"Optimization failed: {e}")
    
    def show_backup_menu(self):
        """Show backup/export menu."""
        from PyQt6.QtWidgets import QMenu
        
        menu = QMenu(self)
        
        # Create backup action
        create_backup = menu.addAction("📦 إنشاء نسخة احتياطية")
        create_backup.triggered.connect(self.create_manual_backup)
        
        # List backups action
        list_backups = menu.addAction("📋 عرض النسخ الاحتياطية")
        list_backups.triggered.connect(self.list_backups)
        
        menu.addSeparator()
        
        # Export to JSON
        export_json = menu.addAction("📤 تصدير إلى JSON")
        export_json.triggered.connect(self.export_to_json)
        
        # Export to CSV
        export_csv = menu.addAction("📊 تصدير إلى CSV")
        export_csv.triggered.connect(self.export_to_csv)
        
        menu.addSeparator()
        
        # Import from JSON
        import_json = menu.addAction("📥 استيراد من JSON")
        import_json.triggered.connect(self.import_from_json)
        
        # Show menu at button position
        menu.exec(self.sender().mapToGlobal(self.sender().rect().bottomLeft()))
    
    def create_manual_backup(self):
        """Create manual backup."""
        try:
            backup_path = self.backup_manager.create_backup("manual")
            if backup_path:
                QMessageBox.information(
                    self,
                    "نجح",
                    f"تم إنشاء النسخة الاحتياطية:\n{backup_path}"
                )
            else:
                QMessageBox.warning(self, "خطأ", "فشل إنشاء النسخة الاحتياطية")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"خطأ في النسخ الاحتياطي:\n{e}")
    
    def list_backups(self):
        """List all available backups."""
        try:
            backups = self.backup_manager.list_backups()
            if not backups:
                QMessageBox.information(self, "النسخ الاحتياطية", "لا توجد نسخ احتياطية")
                return
            
            message = "النسخ الاحتياطية المتاحة:\n\n"
            for backup in backups[:10]:  # Show first 10
                message += f"• {backup['filename']} ({backup['size_mb']} MB)\n"
                message += f"  {backup['created'].strftime('%Y-%m-%d %H:%M')}\n\n"
            
            if len(backups) > 10:
                message += f"... و {len(backups) - 10} أخرى"
            
            QMessageBox.information(self, "النسخ الاحتياطية", message)
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"خطأ في عرض النسخ:\n{e}")
    
    def export_to_json(self):
        """Export library to JSON."""
        try:
            filename, _ = QFileDialog.getSaveFileName(
                self,
                "تصدير إلى JSON",
                "library_export.json",
                "JSON Files (*.json)"
            )
            
            if filename:
                success = self.export_manager.export_to_json(filename)
                if success:
                    QMessageBox.information(
                        self,
                        "نجح",
                        f"تم التصدير بنجاح إلى:\n{filename}"
                    )
                else:
                    QMessageBox.warning(self, "خطأ", "فشل التصدير")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"خطأ في التصدير:\n{e}")
    
    def export_to_csv(self):
        """Export library to CSV."""
        try:
            filename, _ = QFileDialog.getSaveFileName(
                self,
                "تصدير إلى CSV",
                "library_export.csv",
                "CSV Files (*.csv)"
            )
            
            if filename:
                success = self.export_manager.export_to_csv(filename)
                if success:
                    QMessageBox.information(
                        self,
                        "نجح",
                        f"تم التصدير بنجاح إلى:\n{filename}"
                    )
                else:
                    QMessageBox.warning(self, "خطأ", "فشل التصدير")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"خطأ في التصدير:\n{e}")
    
    def import_from_json(self):
        """Import library from JSON."""
        try:
            filename, _ = QFileDialog.getOpenFileName(
                self,
                "استيراد من JSON",
                "",
                "JSON Files (*.json)"
            )
            
            if filename:
                reply = QMessageBox.question(
                    self,
                    "تأكيد الاستيراد",
                    "هل تريد دمج البيانات مع المكتبة الحالية؟\n" +
                    "(لا = مسح البيانات الحالية)",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel
                )
                
                if reply == QMessageBox.StandardButton.Cancel:
                    return
                
                merge = reply == QMessageBox.StandardButton.Yes
                success = self.export_manager.import_from_json(filename, merge=merge)
                
                if success:
                    QMessageBox.information(self, "نجح", "تم الاستيراد بنجاح")
                    self.refresh_data()
                else:
                    QMessageBox.warning(self, "خطأ", "فشل الاستيراد")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"خطأ في الاستيراد:\n{e}")
    
    def closeEvent(self, event):
        """Handle application close."""
        # End any active read sessions
        for pdf_id in list(self.stats_tracker.active_sessions.keys()):
            self.stats_tracker.end_read_session(pdf_id)
        
        # Close database
        self.db_manager.close()
        
        event.accept()
