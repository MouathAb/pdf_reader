"""AI Summary Panel UI Component."""

import json
import logging
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QTextEdit, QProgressBar, QMessageBox, QApplication
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from ..ai.llm_service import LLMService, LLAMA_AVAILABLE
from .modern_theme import COLORS, SPACING, RADIUS, FONT_SIZES

logger = logging.getLogger(__name__)


class SummaryWorker(QThread):
    """Background thread for generating summaries."""
    
    progress = pyqtSignal(int, str)  # progress_percent, status_message
    finished = pyqtSignal(dict)  # summary_data
    error = pyqtSignal(str)  # error_message
    
    def __init__(self, llm_service: LLMService, text: str):
        super().__init__()
        self.llm_service = llm_service
        self.text = text
    
    def run(self):
        """Run summarization in background."""
        try:
            summary = self.llm_service.generate_summary(
                self.text,
                progress_callback=self.progress.emit
            )
            
            if summary.get('error'):
                self.error.emit(summary.get('overview', 'Unknown error'))
            else:
                self.finished.emit(summary)
        
        except Exception as e:
            logger.error(f"Error in summary worker: {e}")
            self.error.emit(str(e))


class AISummaryPanel(QFrame):
    """Collapsible panel showing AI-generated PDF summary."""
    
    def __init__(self, llm_service: LLMService, db_manager, theme="light", parent=None):
        super().__init__(parent)
        self.llm_service = llm_service
        self.db_manager = db_manager
        self.theme = theme
        self.current_pdf_id = None
        self.current_text = None
        self.worker = None
        
        self.setObjectName("AISummaryPanel")
        self.setMaximumWidth(400)
        self.setMinimumWidth(300)
        
        self._setup_ui()
        self._apply_styles()
    
    def _setup_ui(self):
        """Setup panel UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)
        
        # Header
        header_layout = QHBoxLayout()
        
        title = QLabel("🤖 ملخص بالذكاء الاصطناعي")
        title.setStyleSheet(f"""
            font-size: 18px;
            font-weight: 600;
            color: {COLORS[self.theme]['text_primary']};
        """)
        header_layout.addWidget(title)
        
        # Collapse button (optional - for now always visible)
        header_layout.addStretch()
        
        layout.addLayout(header_layout)
        
        # Privacy notice
        privacy_label = QLabel("🔒 تتم المعالجة محليًا - بياناتك لا تغادر جهازك")
        privacy_label.setWordWrap(True)
        privacy_label.setStyleSheet(f"""
            font-size: 11px;
            color: {COLORS[self.theme]['text_tertiary']};
            background-color: {COLORS[self.theme]['bg_secondary']};
            padding: 8px;
            border-radius: {RADIUS['sm']};
        """)
        layout.addWidget(privacy_label)
        
        # Progress bar (hidden by default)
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid {COLORS[self.theme]['border_subtle']};
                border-radius: {RADIUS['sm']};
                background-color: {COLORS[self.theme]['bg_secondary']};
                text-align: center;
                height: 20px;
            }}
            QProgressBar::chunk {{
                background-color: {COLORS[self.theme]['accent_primary']};
                border-radius: {RADIUS['sm']};
            }}
        """)
        self.progress_bar.hide()
        layout.addWidget(self.progress_bar)
        
        # Status label
        self.status_label = QLabel("جاهز للتحليل")
        self.status_label.setWordWrap(True)
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet(f"""
            font-size: 13px;
            color: {COLORS[self.theme]['text_secondary']};
            padding: 12px;
        """)
        layout.addWidget(self.status_label)
        
        # Scroll area for summary content
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setStyleSheet("QScrollArea { background-color: transparent; border: none; }")
        self.scroll_area.hide()
        
        self.summary_widget = QWidget()
        self.summary_layout = QVBoxLayout(self.summary_widget)
        self.summary_layout.setSpacing(12)
        
        self.scroll_area.setWidget(self.summary_widget)
        layout.addWidget(self.scroll_area)
        
        # Action buttons
        self.button_layout = QHBoxLayout()
        self.button_layout.setSpacing(8)
        
        # Model selection button
        self.model_btn = QPushButton("⚙️ اختيار النموذج")
        self.model_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.model_btn.clicked.connect(self._open_model_manager)
        self._style_button(self.model_btn, secondary=True)
        self.button_layout.addWidget(self.model_btn)
        
        self.regenerate_btn = QPushButton("🔄 إعادة")
        self.regenerate_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.regenerate_btn.clicked.connect(self._regenerate_summary)
        self.regenerate_btn.hide()
        self._style_button(self.regenerate_btn, secondary=True)
        self.button_layout.addWidget(self.regenerate_btn)
        
        self.copy_btn = QPushButton("📋 نسخ")
        self.copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_btn.clicked.connect(self._copy_summary)
        self.copy_btn.hide()
        self._style_button(self.copy_btn, secondary=True)
        self.button_layout.addWidget(self.copy_btn)
        
        layout.addLayout(self.button_layout)
        layout.addStretch()
    
    def _apply_styles(self):
        """Apply panel styling."""
        self.setStyleSheet(f"""
            QFrame#AISummaryPanel {{
                background-color: {COLORS[self.theme]['surface']};
                border-left: 2px solid {COLORS[self.theme]['border_subtle']};
            }}
        """)
    
    def _style_button(self, button: QPushButton, secondary: bool = False):
        """Apply button styling."""
        if secondary:
            button.setStyleSheet(f"""
                QPushButton {{
                    background-color: {COLORS[self.theme]['bg_secondary']};
                    color: {COLORS[self.theme]['text_primary']};
                    border: 1px solid {COLORS[self.theme]['border_subtle']};
                    border-radius: {RADIUS['md']};
                    padding: 8px 16px;
                    font-size: 13px;
                    font-weight: 500;
                }}
                QPushButton:hover {{
                    background-color: {COLORS[self.theme]['bg_hover']};
                }}
            """)
        else:
            button.setStyleSheet(f"""
                QPushButton {{
                    background-color: {COLORS[self.theme]['accent_primary']};
                    color: white;
                    border: none;
                    border-radius: {RADIUS['md']};
                    padding: 8px 16px;
                    font-size: 13px;
                    font-weight: 500;
                }}
                QPushButton:hover {{
                    background-color: {COLORS[self.theme]['accent_hover']};
                }}
            """)
    
    def load_summary_for_pdf(self, pdf_id: int, pdf_text: str):
        """Load or generate summary for PDF.
        
        Args:
            pdf_id: PDF database ID
            pdf_text: Extracted PDF text
        """
        if not LLAMA_AVAILABLE:
            self._show_llm_not_available()
            return
        
        # Clear previous summary display first
        self._clear_display()
        
        self.current_pdf_id = pdf_id
        self.current_text = pdf_text
        
        # Check if summary exists in cache
        cached_summary = self._load_cached_summary(pdf_id, pdf_text)
        
        if cached_summary:
            self._display_summary(cached_summary)
        else:
            # Ask permission to generate and save
            self._ask_generate_permission()
    
    def _clear_display(self):
        """Clear the summary display."""
        # Hide scroll area and buttons
        self.scroll_area.hide()
        try:
            self.regenerate_btn.hide()
            self.copy_btn.hide()
        except RuntimeError:
            pass
        
        # Clear summary content
        while self.summary_layout.count():
            item = self.summary_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Show ready status
        self.status_label.setText("جاهز للتحليل")
        self.status_label.show()
        self.progress_bar.hide()
    
    def _load_cached_summary(self, pdf_id: int, pdf_text: str) -> dict:
        """Load summary from cache if available."""
        try:
            text_hash = self.llm_service.get_text_hash(pdf_text)
            
            cursor = self.db_manager.execute(
                """
                SELECT * FROM ai_summaries
                WHERE pdf_id = ? AND text_hash = ? AND user_approved = 1
                """,
                (pdf_id, text_hash)
            )
            
            row = cursor.fetchone()
            if row:
                return {
                    'overview': row['overview'],
                    'key_points': json.loads(row['key_points']) if row['key_points'] else [],
                    'language': row['language'],
                    'document_type': row['document_type'],
                    'generated_at': row['generated_at']
                }
        
        except Exception as e:
            logger.error(f"Error loading cached summary: {e}")
        
        return None
    
    def _ask_generate_permission(self):
        """Ask user permission to generate and save summary."""
        self.status_label.setText(
            "لم يتم العثور على ملخص محفوظ.\n"
            "هل تريد إنشاء ملخص جديد؟\n"
            "(سيتم حفظه محليًا لإعادة الاستخدام)"
        )
        self.status_label.show()
        
        # Create generate button
        generate_btn = QPushButton("✨ إنشاء ملخص")
        generate_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        generate_btn.clicked.connect(lambda: self._start_generation(save=True))
        self._style_button(generate_btn, secondary=False)
        
        # Create one-time button
        onetime_btn = QPushButton("إنشاء بدون حفظ")
        onetime_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        onetime_btn.clicked.connect(lambda: self._start_generation(save=False))
        self._style_button(onetime_btn, secondary=True)
        
        # Clear and add buttons
        while self.button_layout.count():
            item = self.button_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        self.button_layout.addWidget(generate_btn)
        self.button_layout.addWidget(onetime_btn)
    
    def _start_generation(self, save: bool = True):
        """Start summary generation.
        
        Args:
            save: Whether to save summary to database
        """
        # Check if model is loaded
        if not self.llm_service.is_loaded:
            reply = QMessageBox.question(
                self,
                "لم يتم اختيار نموذج",
                "لم يتم تحميل نموذج الذكاء الاصطناعي.\n\n"
                "هل تريد اختيار نموذج الآن؟",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                self._open_model_manager()
            return
        
        # Clear buttons
        while self.button_layout.count():
            item = self.button_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Add cancel button
        self.cancel_btn = QPushButton("⏹ إيقاف")
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.clicked.connect(self._cancel_generation)
        self._style_button(self.cancel_btn, secondary=True)
        self.button_layout.addWidget(self.cancel_btn)
        
        # Show progress
        self.status_label.setText("جاري تحليل المستند محليًا...")
        self.progress_bar.setValue(0)
        self.progress_bar.show()
        self.scroll_area.hide()
        
        # Start worker thread
        self.worker = SummaryWorker(self.llm_service, self.current_text)
        self.worker.progress.connect(self._update_progress)
        self.worker.finished.connect(lambda summary: self._on_summary_generated(summary, save))
        self.worker.error.connect(self._on_error)
        self.worker.start()
    
    def _cancel_generation(self):
        """Cancel ongoing summary generation."""
        if self.worker and self.worker.isRunning():
            self.worker.terminate()
            self.worker.wait()
            self.worker = None
        
        # Clear progress
        self.progress_bar.hide()
        self.status_label.setText("تم إلغاء العملية")
        
        # Clear cancel button and restore generate button
        while self.button_layout.count():
            item = self.button_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Restore the permission prompt
        self._ask_generate_permission()
    
    def _update_progress(self, percent: int, message: str):
        """Update progress bar and status."""
        self.progress_bar.setValue(percent)
        self.status_label.setText(message)
    
    def _on_summary_generated(self, summary: dict, save: bool):
        """Handle successful summary generation."""
        if save:
            self._save_summary(summary)
        
        self._display_summary(summary)
        
        # Hide progress
        self.progress_bar.hide()
        self.status_label.hide()
    
    def _on_error(self, error_message: str):
        """Handle generation error."""
        self.progress_bar.hide()
        self.status_label.setText(f"❌ خطأ: {error_message}")
        self.status_label.show()
    
    def _save_summary(self, summary: dict):
        """Save summary to database."""
        try:
            text_hash = self.llm_service.get_text_hash(self.current_text)
            
            self.db_manager.execute(
                """
                INSERT OR REPLACE INTO ai_summaries
                (pdf_id, text_hash, overview, key_points, language, document_type, chunks_processed, user_approved)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    self.current_pdf_id,
                    text_hash,
                    summary.get('overview', ''),
                    json.dumps(summary.get('key_points', []), ensure_ascii=False),
                    summary.get('language', 'en'),
                    summary.get('document_type', 'general'),
                    summary.get('chunks_processed', 0)
                )
            )
            
            logger.info(f"Summary saved for PDF {self.current_pdf_id}")
        
        except Exception as e:
            logger.error(f"Error saving summary: {e}")
    
    def _display_summary(self, summary: dict):
        """Display generated summary."""
        # Clear previous content
        while self.summary_layout.count():
            item = self.summary_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Document type badge
        doc_type = summary.get('document_type', 'general')
        type_labels = {
            'research_paper': '📄 بحث علمي',
            'report': '📊 تقرير',
            'legal': '⚖️ وثيقة قانونية',
            'medical': '🏥 طبي',
            'general': '📑 عام'
        }
        
        type_badge = QLabel(type_labels.get(doc_type, '📑 عام'))
        type_badge.setStyleSheet(f"""
            background-color: {COLORS[self.theme]['accent_subtle']};
            color: {COLORS[self.theme]['accent_primary']};
            border-radius: {RADIUS['sm']};
            padding: 4px 12px;
            font-size: 12px;
            font-weight: 500;
        """)
        self.summary_layout.addWidget(type_badge)
        
        # Key points section
        if summary.get('key_points'):
            points_label = QLabel("النقاط الرئيسية:")
            points_label.setStyleSheet(f"""
                font-size: 14px;
                font-weight: 600;
                color: {COLORS[self.theme]['text_primary']};
                margin-top: 8px;
            """)
            self.summary_layout.addWidget(points_label)
            
            for point in summary['key_points']:
                point_label = QLabel(f"• {point}")
                point_label.setWordWrap(True)
                point_label.setStyleSheet(f"""
                    font-size: 13px;
                    color: {COLORS[self.theme]['text_primary']};
                    padding: 4px 0 4px 8px;
                """)
                self.summary_layout.addWidget(point_label)
        
        # Overview section
        if summary.get('overview'):
            overview_label = QLabel("نظرة عامة:")
            overview_label.setStyleSheet(f"""
                font-size: 14px;
                font-weight: 600;
                color: {COLORS[self.theme]['text_primary']};
                margin-top: 12px;
            """)
            self.summary_layout.addWidget(overview_label)
            
            overview_text = QLabel(summary['overview'])
            overview_text.setWordWrap(True)
            overview_text.setStyleSheet(f"""
                font-size: 13px;
                color: {COLORS[self.theme]['text_primary']};
                line-height: 1.6;
                background-color: {COLORS[self.theme]['bg_secondary']};
                padding: 12px;
                border-radius: {RADIUS['md']};
            """)
            self.summary_layout.addWidget(overview_text)
        
        # Show scroll area and action buttons
        self.scroll_area.show()
        
        # Show buttons (they're always in button_layout, just hidden)
        try:
            self.model_btn.show()
            self.regenerate_btn.show()
            self.copy_btn.show()
        except RuntimeError:
            # Buttons were deleted, recreate them
            self._recreate_action_buttons()
    
    def _recreate_action_buttons(self):
        """Recreate action buttons if they were deleted."""
        # Clear button layout
        while self.button_layout.count():
            item = self.button_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Recreate buttons
        self.model_btn = QPushButton("⚙️ اختيار النموذج")
        self.model_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.model_btn.clicked.connect(self._open_model_manager)
        self._style_button(self.model_btn, secondary=True)
        self.button_layout.addWidget(self.model_btn)
        
        self.regenerate_btn = QPushButton("🔄 إعادة")
        self.regenerate_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.regenerate_btn.clicked.connect(self._regenerate_summary)
        self._style_button(self.regenerate_btn, secondary=True)
        self.button_layout.addWidget(self.regenerate_btn)
        
        self.copy_btn = QPushButton("📋 نسخ")
        self.copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_btn.clicked.connect(self._copy_summary)
        self._style_button(self.copy_btn, secondary=True)
        self.button_layout.addWidget(self.copy_btn)
    
    def _regenerate_summary(self):
        """Regenerate summary."""
        if self.current_pdf_id and self.current_text:
            self._start_generation(save=True)
    
    def _copy_summary(self):
        """Copy summary to clipboard."""
        try:
            # Clear previous content first
            summary_text = ""
            
            # Rebuild summary text from displayed widgets
            for i in range(self.summary_layout.count()):
                widget = self.summary_layout.itemAt(i).widget()
                if isinstance(widget, QLabel):
                    text = widget.text()
                    if text and not text.startswith('🔒'):  # Skip privacy notice
                        summary_text += text + "\n"
            
            if summary_text:
                clipboard = QApplication.clipboard()
                clipboard.setText(summary_text)
                
                # Show feedback
                self.status_label.setText("✅ تم نسخ الملخص")
                self.status_label.show()
                QThread.msleep(2000)
                self.status_label.hide()
        
        except Exception as e:
            logger.error(f"Error copying summary: {e}")
    
    def _open_model_manager(self):
        """Open model manager dialog."""
        try:
            from .model_manager import ModelManagerDialog
            
            dialog = ModelManagerDialog(self)
            dialog.model_changed.connect(self._on_model_changed)
            dialog.exec()
            
        except Exception as e:
            logger.error(f"Error opening model manager: {e}")
            QMessageBox.warning(
                self,
                "خطأ",
                f"فشل فتح مدير النماذج:\n{str(e)}"
            )
    
    def _on_model_changed(self, model_id: str):
        """Handle model selection change."""
        try:
            # Reload the model
            self.status_label.setText("جاري تحميل النموذج الجديد...")
            self.status_label.show()
            
            success = self.llm_service.reload_model(
                progress_callback=lambda msg: self.status_label.setText(msg)
            )
            
            if success:
                self.status_label.setText(f"✅ تم تحميل النموذج بنجاح")
                QMessageBox.information(
                    self,
                    "نجح",
                    "تم تغيير النموذج بنجاح!\n\n"
                    "يمكنك الآن إنشاء ملخصات جديدة باستخدام النموذج المحدث."
                )
            else:
                self.status_label.setText("❌ فشل تحميل النموذج")
                QMessageBox.warning(
                    self,
                    "تحذير",
                    "فشل تحميل النموذج الجديد.\n"
                    "يرجى التحقق من تنزيل النموذج."
                )
        
        except Exception as e:
            logger.error(f"Error changing model: {e}")
            QMessageBox.warning(
                self,
                "خطأ",
                f"فشل تغيير النموذج:\n{str(e)}"
            )
    
    def _show_llm_not_available(self):
        """Show message when LLM is not available."""
        self.status_label.setText(
            "⚠️ ميزة الذكاء الاصطناعي غير متوفرة\n\n"
            "يتطلب تثبيت: llama-cpp-python\n"
            "وتنزيل نموذج GGUF"
        )
        self.status_label.show()
