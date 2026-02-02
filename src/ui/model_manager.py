"""Model Manager Dialog for selecting and downloading AI models."""

import sys
import logging
from pathlib import Path
from typing import Optional, Dict
import urllib.request
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QRadioButton, QButtonGroup,
    QProgressBar, QFrame, QMessageBox, QWidget, QScrollArea
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont

from .modern_theme import COLORS, SPACING, RADIUS

logger = logging.getLogger(__name__)

MODELS = {
    'tinyllama': {
        'name': 'TinyLlama 1.1B',
        'size': '637MB',
        'url': 'https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF/resolve/main/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf',
        'filename': 'tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf',
        'speed': '⚡⚡⚡ سريع جداً',
        'quality': '⭐⭐⭐ جيد',
        'description': 'نموذج سريع ومناسب للاستخدام العام'
    },
    'llama32-1b': {
        'name': 'Llama-3.2-1B-Instruct',
        'size': '770MB',
        'url': 'https://huggingface.co/bartowski/Llama-3.2-1B-Instruct-GGUF/resolve/main/Llama-3.2-1B-Instruct-Q4_K_M.gguf',
        'filename': 'Llama-3.2-1B-Instruct-Q4_K_M.gguf',
        'speed': '⚡⚡ سريع',
        'quality': '⭐⭐⭐⭐ ممتاز',
        'description': 'موصى به - دعم ممتاز للعربية'
    },
    'llama32-3b': {
        'name': 'Llama-3.2-3B-Instruct',
        'size': '1.9GB',
        'url': 'https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF/resolve/main/Llama-3.2-3B-Instruct-Q4_K_M.gguf',
        'filename': 'Llama-3.2-3B-Instruct-Q4_K_M.gguf',
        'speed': '⚡ متوسط',
        'quality': '⭐⭐⭐⭐⭐ ممتاز جداً',
        'description': 'أفضل جودة - للملخصات التفصيلية'
    },
    'jais-7b': {
        'name': 'JAIS 7B (نموذج عربي متقدم)',
        'size': '2.8GB',
        'url': 'https://huggingface.co/mradermacher/Jais-Inception-7b-V0.2-GGUF/resolve/main/Jais-Inception-7b-V0.2.Q2_K.gguf?download=true',
        'filename': 'Jais-Inception-7b-V0.2.Q2_K.gguf',
        'speed': '⚡⚡ سريع (يتطلب 3GB+ RAM)',
        'quality': '⭐⭐⭐⭐⭐ ممتاز للعربية',
        'description': 'نموذج JAIS 7B للغة العربية - نسخة Q2_K (2.8GB)'
    }
}


class DownloadThread(QThread):
    """Thread for downloading models."""
    
    progress = pyqtSignal(int, str)  # percent, status
    finished = pyqtSignal(bool, str)  # success, message
    
    def __init__(self, url: str, filepath: Path):
        super().__init__()
        self.url = url
        self.filepath = filepath
        
    def run(self):
        """Download the model file with resume capability and better timeout handling."""
        max_retries = 3
        retry_count = 0
        
        while retry_count < max_retries:
            try:
                import urllib.request
                import socket
                
                self.progress.emit(0, "جاري الاتصال بالخادم...")
                
                # Check if partial download exists
                start_byte = 0
                if self.filepath.exists():
                    start_byte = self.filepath.stat().st_size
                    logger.info(f"Resuming download from {start_byte} bytes")
                
                # Create request with headers for resume support
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
                    'Connection': 'keep-alive',
                    'Accept-Encoding': 'identity'
                }
                
                if start_byte > 0:
                    headers['Range'] = f'bytes={start_byte}-'
                
                req = urllib.request.Request(self.url, headers=headers)
                
                # Set socket timeout to prevent hanging
                socket.setdefaulttimeout(60)
                
                # Download with retry logic
                with urllib.request.urlopen(req) as response:
                    # Get total size
                    if start_byte > 0:
                        # For resumed downloads, check Content-Range header
                        content_range = response.headers.get('Content-Range', '')
                        if content_range:
                            total_size = int(content_range.split('/')[-1])
                        else:
                            total_size = int(response.headers.get('Content-Length', 0)) + start_byte
                    else:
                        total_size = int(response.headers.get('Content-Length', 0))
                    
                    downloaded = start_byte
                    chunk_size = 8192 * 32  # 256KB chunks for better speed
                    mode = 'ab' if start_byte > 0 else 'wb'
                    
                    with open(self.filepath, mode) as f:
                        last_update = 0
                        while True:
                            try:
                                chunk = response.read(chunk_size)
                                if not chunk:
                                    break
                                f.write(chunk)
                                f.flush()  # Ensure data is written
                                downloaded += len(chunk)
                                
                                # Update progress every 1MB to reduce UI overhead
                                if downloaded - last_update > 1024 * 1024:
                                    if total_size > 0:
                                        percent = min(int(downloaded * 100 / total_size), 100)
                                        downloaded_mb = downloaded / (1024 * 1024)
                                        total_mb = total_size / (1024 * 1024)
                                        status = f"{downloaded_mb:.1f}MB / {total_mb:.1f}MB"
                                        self.progress.emit(percent, status)
                                        last_update = downloaded
                            except socket.timeout:
                                logger.warning("Socket timeout during chunk read, retrying...")
                                raise
                
                # Verify download completed
                if total_size > 0 and downloaded < total_size:
                    raise Exception(f"Incomplete download: {downloaded}/{total_size} bytes")
                
                self.finished.emit(True, "تم التحميل بنجاح!")
                return
                
            except (socket.timeout, TimeoutError) as e:
                retry_count += 1
                logger.warning(f"Download timeout (attempt {retry_count}/{max_retries}): {e}")
                
                if retry_count < max_retries:
                    self.progress.emit(0, f"انقطع الاتصال، إعادة المحاولة ({retry_count}/{max_retries})...")
                    import time
                    time.sleep(2)  # Wait before retry
                    continue
                else:
                    logger.error(f"Download failed after {max_retries} attempts")
                    if self.filepath.exists():
                        self.filepath.unlink()
                    self.finished.emit(False, "فشل التحميل: انقطع الاتصال بعد عدة محاولات")
                    return
                    
            except Exception as e:
                logger.error(f"Download failed: {e}")
                # Only clean up if not a timeout (preserve partial download for resume)
                if not isinstance(e, (socket.timeout, TimeoutError)):
                    if self.filepath.exists():
                        self.filepath.unlink()
                self.finished.emit(False, f"فشل التحميل: {str(e)}")
                return



class ModelCard(QFrame):
    """Card displaying model information."""
    
    def __init__(self, model_id: str, model_info: Dict, parent=None):
        super().__init__(parent)
        self.model_id = model_id
        self.model_info = model_info
        self.is_selected = False
        self._setup_ui()
        
    def _setup_ui(self):
        """Setup the UI."""
        self.setObjectName("ModelCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._update_style()
        
        # Main layout
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(20, 16, 20, 16)
        main_layout.setSpacing(16)
        
        # Left: Radio button
        self.radio = QRadioButton()
        self.radio.setStyleSheet(f"""
            QRadioButton::indicator {{
                width: 20px;
                height: 20px;
            }}
            QRadioButton::indicator::unchecked {{
                border: 2px solid {COLORS['light']['border_default']};
                border-radius: 10px;
                background-color: white;
            }}
            QRadioButton::indicator::checked {{
                border: 2px solid {COLORS['light']['accent_primary']};
                border-radius: 10px;
                background-color: {COLORS['light']['accent_primary']};
            }}
            QRadioButton::indicator::checked::after {{
                width: 8px;
                height: 8px;
                border-radius: 4px;
                background-color: white;
            }}
        """)
        main_layout.addWidget(self.radio, 0, Qt.AlignmentFlag.AlignTop)
        
        # Middle: Content
        content_layout = QVBoxLayout()
        content_layout.setSpacing(8)
        
        # Model name with badge if recommended
        name_layout = QHBoxLayout()
        name_layout.setSpacing(8)
        
        name_label = QLabel(self.model_info['name'])
        name_label.setStyleSheet(f"""
            font-size: 16px;
            font-weight: 600;
            color: {COLORS['light']['text_primary']};
        """)
        name_layout.addWidget(name_label)
        
        # Add "موصى به" badge for llama32-1b
        if self.model_id == 'llama32-1b':
            badge = QLabel("موصى به")
            badge.setStyleSheet(f"""
                background-color: {COLORS['light']['accent_primary']};
                color: white;
                padding: 2px 8px;
                border-radius: 10px;
                font-size: 11px;
                font-weight: 600;
            """)
            name_layout.addWidget(badge)
        
        name_layout.addStretch()
        content_layout.addLayout(name_layout)
        
        # Description
        desc = QLabel(self.model_info['description'])
        desc.setWordWrap(True)
        desc.setStyleSheet(f"""
            color: {COLORS['light']['text_secondary']};
            font-size: 13px;
            line-height: 1.4;
        """)
        content_layout.addWidget(desc)
        
        # Specs row
        specs_layout = QHBoxLayout()
        specs_layout.setSpacing(12)
        
        # Speed
        speed_label = QLabel(self.model_info['speed'])
        speed_label.setStyleSheet(f"""
            color: {COLORS['light']['text_tertiary']};
            font-size: 12px;
        """)
        specs_layout.addWidget(speed_label)
        
        # Quality
        quality_label = QLabel(self.model_info['quality'])
        quality_label.setStyleSheet(f"""
            color: {COLORS['light']['text_tertiary']};
            font-size: 12px;
        """)
        specs_layout.addWidget(quality_label)
        
        # Size
        size_label = QLabel(f"📦 {self.model_info['size']}")
        size_label.setStyleSheet(f"""
            color: {COLORS['light']['text_tertiary']};
            font-size: 12px;
            font-weight: 500;
        """)
        specs_layout.addWidget(size_label)
        
        specs_layout.addStretch()
        content_layout.addLayout(specs_layout)
        
        main_layout.addLayout(content_layout, 1)
        
        # Right: Status indicator
        self.status_widget = QWidget()
        status_layout = QVBoxLayout(self.status_widget)
        status_layout.setContentsMargins(0, 0, 0, 0)
        status_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.status_label = QLabel()
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status_layout.addWidget(self.status_label)
        
        main_layout.addWidget(self.status_widget, 0, Qt.AlignmentFlag.AlignCenter)
        
        self.update_status()
        
        # Connect click to select
        self.radio.toggled.connect(self._on_toggled)
    
    def _update_style(self):
        """Update card style based on selection."""
        if self.is_selected:
            self.setStyleSheet(f"""
                QFrame#ModelCard {{
                    background-color: {COLORS['light']['accent_subtle']};
                    border: 2px solid {COLORS['light']['accent_primary']};
                    border-radius: {RADIUS['lg']};
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QFrame#ModelCard {{
                    background-color: {COLORS['light']['surface_raised']};
                    border: 2px solid {COLORS['light']['border_subtle']};
                    border-radius: {RADIUS['lg']};
                }}
                QFrame#ModelCard:hover {{
                    border-color: {COLORS['light']['border_default']};
                    background-color: {COLORS['light']['bg_hover']};
                }}
            """)
    
    def _on_toggled(self, checked):
        """Handle radio button toggle."""
        self.is_selected = checked
        self._update_style()
    
    def mousePressEvent(self, event):
        """Handle mouse press to select card."""
        self.radio.setChecked(True)
        super().mousePressEvent(event)
    
    def update_status(self):
        """Update download status."""
        models_dir = Path.home() / '.pdf_reader' / 'models'
        filepath = models_dir / self.model_info['filename']
        
        # Check if model needs conversion
        needs_conversion = self.model_info.get('url') == 'needs_conversion'
        
        if filepath.exists():
            self.status_label.setText("✓")
            self.status_label.setStyleSheet(f"""
                color: {COLORS['light']['success']};
                font-size: 32px;
                font-weight: bold;
                padding: 8px;
            """)
            self.status_widget.setToolTip("تم التحميل")
        elif needs_conversion:
            self.status_label.setText("🔄")
            self.status_label.setStyleSheet(f"""
                color: {COLORS['light']['warning']};
                font-size: 28px;
                padding: 8px;
            """)
            self.status_widget.setToolTip("يتطلب تحويل من HuggingFace")
        else:
            self.status_label.setText("⬇")
            self.status_label.setStyleSheet(f"""
                color: {COLORS['light']['text_tertiary']};
                font-size: 28px;
                padding: 8px;
            """)
            self.status_widget.setToolTip("سيتم التحميل عند التطبيق")


class ModelManagerDialog(QDialog):
    """Dialog for managing AI models."""
    
    model_changed = pyqtSignal(str)  # Emit selected model ID
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("إدارة نماذج الذكاء الاصطناعي")
        self.setMinimumSize(700, 600)
        self.setMaximumWidth(900)
        self.models_dir = Path.home() / '.pdf_reader' / 'models'
        self.models_dir.mkdir(parents=True, exist_ok=True)
        
        self.download_thread = None
        self.model_cards = {}
        self.button_group = QButtonGroup(self)
        
        self._setup_ui()
        self._load_current_selection()
    
    def _setup_ui(self):
        """Setup the UI."""
        # Set dialog style
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {COLORS['light']['bg_primary']};
            }}
        """)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(24)
        
        # Header with icon
        header_layout = QHBoxLayout()
        
        icon_label = QLabel("🤖")
        icon_label.setStyleSheet("font-size: 32px;")
        header_layout.addWidget(icon_label)
        
        header_text_layout = QVBoxLayout()
        header_text_layout.setSpacing(4)
        
        header = QLabel("اختر نموذج الذكاء الاصطناعي")
        header.setStyleSheet(f"""
            font-size: 24px;
            font-weight: 700;
            color: {COLORS['light']['text_primary']};
        """)
        header_text_layout.addWidget(header)
        
        subtitle = QLabel("سيتم تحميل النموذج تلقائياً عند الحاجة")
        subtitle.setStyleSheet(f"""
            font-size: 14px;
            color: {COLORS['light']['text_secondary']};
        """)
        header_text_layout.addWidget(subtitle)
        
        header_layout.addLayout(header_text_layout)
        header_layout.addStretch()
        
        layout.addLayout(header_layout)
        
        # Scroll area for model cards
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: transparent;
            }
        """)
        
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setSpacing(12)
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        
        # Model cards
        for model_id, model_info in MODELS.items():
            card = ModelCard(model_id, model_info)
            self.model_cards[model_id] = card
            self.button_group.addButton(card.radio)
            scroll_layout.addWidget(card)
        
        scroll_layout.addStretch()
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll, 1)
        
        # Progress bar (hidden initially)
        self.progress_container = QFrame()
        self.progress_container.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['light']['bg_secondary']};
                border: 1px solid {COLORS['light']['border_subtle']};
                border-radius: {RADIUS['md']};
                padding: 16px;
            }}
        """)
        progress_layout = QVBoxLayout(self.progress_container)
        progress_layout.setSpacing(8)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        
        progress_header = QHBoxLayout()
        download_icon = QLabel("📥")
        download_icon.setStyleSheet("font-size: 18px;")
        progress_header.addWidget(download_icon)
        
        self.progress_label = QLabel("جاري التحميل...")
        self.progress_label.setStyleSheet(f"""
            color: {COLORS['light']['text_primary']};
            font-size: 14px;
            font-weight: 500;
        """)
        progress_header.addWidget(self.progress_label)
        progress_header.addStretch()
        progress_layout.addLayout(progress_header)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimumHeight(10)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                border: none;
                border-radius: 5px;
                background-color: {COLORS['light']['bg_tertiary']};
                text-align: center;
                font-size: 12px;
                font-weight: 500;
                color: {COLORS['light']['text_primary']};
            }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {COLORS['light']['accent_primary']},
                    stop:1 {COLORS['light']['accent_hover']});
                border-radius: 5px;
            }}
        """)
        progress_layout.addWidget(self.progress_bar)
        
        self.progress_container.hide()
        layout.addWidget(self.progress_container)
        
        # Separator
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setStyleSheet(f"""
            background-color: {COLORS['light']['border_subtle']};
            max-height: 1px;
        """)
        layout.addWidget(separator)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.setSpacing(12)
        
        # Info text
        info_label = QLabel("💡 النماذج الأكبر تحتاج RAM أكثر")
        info_label.setStyleSheet(f"""
            color: {COLORS['light']['text_tertiary']};
            font-size: 12px;
        """)
        button_layout.addWidget(info_label)
        
        button_layout.addStretch()
        
        self.cancel_btn = QPushButton("إلغاء")
        self.cancel_btn.setMinimumWidth(100)
        self.cancel_btn.setMinimumHeight(40)
        self.cancel_btn.clicked.connect(self.reject)
        self.cancel_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {COLORS['light']['text_secondary']};
                border: 2px solid {COLORS['light']['border_default']};
                border-radius: {RADIUS['md']};
                padding: 0 20px;
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {COLORS['light']['bg_hover']};
                border-color: {COLORS['light']['text_secondary']};
            }}
        """)
        button_layout.addWidget(self.cancel_btn)
        
        self.apply_btn = QPushButton("✓ تطبيق واستخدام")
        self.apply_btn.setMinimumWidth(140)
        self.apply_btn.setMinimumHeight(40)
        self.apply_btn.clicked.connect(self._on_apply)
        self.apply_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['light']['accent_primary']};
                color: white;
                border: none;
                border-radius: {RADIUS['md']};
                padding: 0 24px;
                font-size: 14px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: {COLORS['light']['accent_hover']};
            }}
            QPushButton:disabled {{
                background-color: {COLORS['light']['bg_tertiary']};
                color: {COLORS['light']['text_tertiary']};
            }}
        """)
        button_layout.addWidget(self.apply_btn)
        
        layout.addLayout(button_layout)
    
    def _load_current_selection(self):
        """Load and select the current model."""
        # Check config file for current model
        config_file = self.models_dir / 'current_model.txt'
        current_model = None
        
        if config_file.exists():
            current_model = config_file.read_text().strip()
        
        # If no config, select first available model
        if not current_model:
            for model_id, model_info in MODELS.items():
                filepath = self.models_dir / model_info['filename']
                if filepath.exists():
                    current_model = model_id
                    break
        
        # Select the radio button
        if current_model and current_model in self.model_cards:
            self.model_cards[current_model].radio.setChecked(True)
        elif self.model_cards:
            # Default to llama32-1b
            self.model_cards['llama32-1b'].radio.setChecked(True)
    
    def _get_selected_model(self) -> Optional[str]:
        """Get the selected model ID."""
        for model_id, card in self.model_cards.items():
            if card.radio.isChecked():
                return model_id
        return None
    
    def _on_apply(self):
        """Handle apply button click."""
        selected = self._get_selected_model()
        if not selected:
            QMessageBox.warning(self, "تحذير", "الرجاء اختيار نموذج")
            return
        
        model_info = MODELS[selected]
        filepath = self.models_dir / model_info['filename']
        
        # Check if model needs to be downloaded or converted
        if not filepath.exists():
            needs_conversion = model_info.get('url') == 'needs_conversion'
            
            if needs_conversion:
                # Model needs conversion from HuggingFace
                reply = QMessageBox.question(
                    self,
                    "تحويل النموذج",
                    f"النموذج '{model_info['name']}' يتطلب تحويل من HuggingFace.\n"
                    f"الحجم النهائي: {model_info['size']}\n\n"
                    "متطلبات التحويل:\n"
                    "• llama.cpp مثبت في ~/llama.cpp\n"
                    "• مكتبة huggingface_hub\n"
                    "• ~3GB مساحة مؤقتة\n\n"
                    "هل تريد المتابعة؟",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                
                if reply == QMessageBox.StandardButton.Yes:
                    self._start_conversion(selected, model_info, filepath)
            else:
                # Regular download
                reply = QMessageBox.question(
                    self,
                    "تحميل النموذج",
                    f"النموذج '{model_info['name']}' غير موجود.\n"
                    f"الحجم: {model_info['size']}\n\n"
                    "هل تريد تحميله الآن؟",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                
                if reply == QMessageBox.StandardButton.Yes:
                    self._start_download(selected, model_info, filepath)
            return
        
        # Model exists, save selection and close
        self._save_selection(selected)
        self.model_changed.emit(selected)
        self.accept()
    
    def _start_conversion(self, model_id: str, model_info: Dict, filepath: Path):
        """Start converting a model from HuggingFace."""
        try:
            from ..ai.model_converter import ModelConverter
            from PyQt6.QtCore import QThread, pyqtSignal
            
            self.progress_container.show()
            self.progress_label.setText(f"جاري تحويل {model_info['name']}...")
            self.progress_bar.setValue(0)
            
            # Disable buttons during conversion
            self.apply_btn.setEnabled(False)
            self.cancel_btn.setEnabled(False)
            
            # Create conversion thread
            class ConversionThread(QThread):
                progress = pyqtSignal(str, int)
                finished = pyqtSignal(bool, str)
                
                def __init__(self, models_dir):
                    super().__init__()
                    self.models_dir = models_dir
                
                def run(self):
                    try:
                        converter = ModelConverter(self.models_dir)
                        result = converter.convert_arabiangpt(
                            progress_callback=lambda msg, pct: self.progress.emit(msg, pct)
                        )
                        if result:
                            self.finished.emit(True, "تم التحويل بنجاح!")
                        else:
                            self.finished.emit(False, "فشل التحويل")
                    except Exception as e:
                        self.finished.emit(False, f"خطأ: {str(e)}")
            
            self.conversion_thread = ConversionThread(self.models_dir)
            self.conversion_thread.progress.connect(
                lambda msg, pct: self._on_conversion_progress(msg, pct)
            )
            self.conversion_thread.finished.connect(
                lambda success, msg: self._on_conversion_finished(success, msg, model_id)
            )
            self.conversion_thread.start()
            
        except ImportError as e:
            QMessageBox.critical(
                self,
                "خطأ",
                f"فشل استيراد المكتبات المطلوبة:\n{str(e)}\n\n"
                "الرجاء تثبيت: pip install huggingface_hub"
            )
            self.apply_btn.setEnabled(True)
            self.cancel_btn.setEnabled(True)
    
    def _on_conversion_progress(self, message: str, percent: int):
        """Handle conversion progress update."""
        self.progress_label.setText(message)
        self.progress_bar.setValue(percent)
    
    def _on_conversion_finished(self, success: bool, message: str, model_id: str):
        """Handle conversion completion."""
        self.progress_container.hide()
        self.apply_btn.setEnabled(True)
        self.cancel_btn.setEnabled(True)
        
        if success:
            # Update status
            if model_id in self.model_cards:
                self.model_cards[model_id].update_status()
            
            # Save selection
            self._save_selection(model_id)
            self.model_changed.emit(model_id)
            
            QMessageBox.information(self, "نجح", message)
            self.accept()
        else:
            QMessageBox.critical(self, "خطأ", message)
    
    def _start_download(self, model_id: str, model_info: Dict, filepath: Path):
        """Start downloading a model."""
        self.progress_container.show()
        self.progress_label.setText(f"جاري تحميل {model_info['name']}...")
        self.progress_bar.setValue(0)
        
        # Disable buttons during download
        self.apply_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        
        # Start download thread
        self.download_thread = DownloadThread(model_info['url'], filepath)
        self.download_thread.progress.connect(self._on_download_progress)
        self.download_thread.finished.connect(
            lambda success, msg: self._on_download_finished(success, msg, model_id)
        )
        self.download_thread.start()
    
    def _on_download_progress(self, percent: int, status: str):
        """Handle download progress update."""
        self.progress_bar.setValue(percent)
        self.progress_label.setText(f"جاري التحميل... {status}")
    
    def _on_download_finished(self, success: bool, message: str, model_id: str):
        """Handle download completion."""
        self.apply_btn.setEnabled(True)
        self.cancel_btn.setEnabled(True)
        
        if success:
            self.progress_label.setText("✅ " + message)
            self.model_cards[model_id].update_status()
            
            # Save selection and close
            self._save_selection(model_id)
            self.model_changed.emit(model_id)
            
            QMessageBox.information(
                self,
                "نجح",
                f"تم تحميل النموذج بنجاح!\n\n{message}"
            )
            self.accept()
        else:
            self.progress_label.setText("❌ " + message)
            QMessageBox.critical(
                self,
                "خطأ",
                f"فشل تحميل النموذج:\n\n{message}"
            )
            self.progress_container.hide()
    
    def _save_selection(self, model_id: str):
        """Save the selected model to config."""
        config_file = self.models_dir / 'current_model.txt'
        config_file.write_text(model_id)
        logger.info(f"Saved model selection: {model_id}")
