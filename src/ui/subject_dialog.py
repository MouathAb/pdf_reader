"""Subject management dialog for PDFs."""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QLineEdit, QMessageBox, QFrame
)
from PyQt6.QtCore import Qt
import logging

from .modern_theme import COLORS, SPACING, RADIUS

logger = logging.getLogger(__name__)


class SubjectDialog(QDialog):
    """Dialog for managing PDF subjects."""
    
    # Predefined subjects with emojis
    DEFAULT_SUBJECTS = [
        ("📿", "دين"),
        ("🔬", "علوم"),
        ("📜", "تاريخ"),
        ("🌍", "جغرافيا"),
        ("🔢", "رياضيات"),
        ("📚", "لغة"),
        ("🤔", "فلسفة"),
        ("🎨", "فن"),
        ("⚽", "رياضة"),
        ("💰", "اقتصاد"),
        ("⚖️", "قانون"),
        ("💻", "تقنية"),
        ("🏥", "طب"),
        ("🎓", "تعليم"),
        ("🏛️", "سياسة"),
    ]
    
    def __init__(self, db, pdf_data, parent=None):
        super().__init__(parent)
        self.db = db
        self.pdf_data = pdf_data
        self.pdf_id = pdf_data.get('id')
        self.current_subjects = []
        self._setup_ui()
        self._load_subjects()
    
    def _setup_ui(self):
        """Setup dialog UI."""
        self.setWindowTitle("إدارة المواضيع")
        self.setMinimumSize(600, 500)
        self.setModal(True)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)
        
        # Header
        header = QLabel(f"إدارة المواضيع لـ: {self.pdf_data.get('filename', 'PDF')}")
        header.setStyleSheet(f"""
            font-size: 18px;
            font-weight: 600;
            color: {COLORS['light']['text_primary']};
        """)
        header.setWordWrap(True)
        layout.addWidget(header)
        
        # Current subjects section
        current_label = QLabel("المواضيع الحالية:")
        current_label.setStyleSheet(f"""
            font-size: 14px;
            font-weight: 600;
            color: {COLORS['light']['text_primary']};
        """)
        layout.addWidget(current_label)
        
        self.current_list = QListWidget()
        self.current_list.setMaximumHeight(120)
        self.current_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {COLORS['light']['bg_secondary']};
                border: 1px solid {COLORS['light']['border_subtle']};
                border-radius: {RADIUS['md']};
                padding: 8px;
                font-size: 14px;
            }}
            QListWidget::item {{
                padding: 8px;
                border-radius: {RADIUS['sm']};
            }}
            QListWidget::item:selected {{
                background-color: {COLORS['light']['accent_primary']};
                color: white;
            }}
        """)
        layout.addWidget(self.current_list)
        
        # Remove button
        remove_btn = QPushButton("🗑️ إزالة المحدد")
        remove_btn.setMinimumHeight(36)
        remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        remove_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['light']['error']};
                color: white;
                border: none;
                border-radius: {RADIUS['md']};
                padding: 0 16px;
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: #dc2626;
            }}
        """)
        remove_btn.clicked.connect(self._remove_subject)
        layout.addWidget(remove_btn)
        
        # Available subjects section
        available_label = QLabel("المواضيع المتاحة:")
        available_label.setStyleSheet(current_label.styleSheet())
        layout.addWidget(available_label)
        
        self.available_list = QListWidget()
        self.available_list.setStyleSheet(self.current_list.styleSheet())
        layout.addWidget(self.available_list)
        
        # Add button
        add_btn = QPushButton("➕ إضافة المحدد")
        add_btn.setMinimumHeight(36)
        add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        add_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['light']['success']};
                color: white;
                border: none;
                border-radius: {RADIUS['md']};
                padding: 0 16px;
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: #059669;
            }}
        """)
        add_btn.clicked.connect(self._add_subject)
        layout.addWidget(add_btn)
        
        # Add new subject section
        new_subject_frame = QFrame()
        new_subject_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {COLORS['light']['bg_secondary']};
                border-radius: {RADIUS['md']};
                padding: 16px;
            }}
        """)
        new_subject_layout = QHBoxLayout(new_subject_frame)
        new_subject_layout.setSpacing(12)
        
        new_label = QLabel("موضوع جديد:")
        new_label.setStyleSheet("font-size: 14px; font-weight: 500;")
        new_subject_layout.addWidget(new_label)
        
        self.new_subject_input = QLineEdit()
        self.new_subject_input.setPlaceholderText("اكتب موضوعاً جديداً...")
        self.new_subject_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {COLORS['light']['surface_raised']};
                border: 1px solid {COLORS['light']['border_default']};
                border-radius: {RADIUS['sm']};
                padding: 8px;
                font-size: 14px;
            }}
            QLineEdit:focus {{
                border-color: {COLORS['light']['accent_primary']};
            }}
        """)
        new_subject_layout.addWidget(self.new_subject_input, stretch=1)
        
        create_btn = QPushButton("✨ إنشاء وإضافة")
        create_btn.setMinimumHeight(36)
        create_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        create_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['light']['accent_primary']};
                color: white;
                border: none;
                border-radius: {RADIUS['md']};
                padding: 0 16px;
                font-size: 14px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {COLORS['light']['accent_hover']};
            }}
        """)
        create_btn.clicked.connect(self._create_and_add_subject)
        new_subject_layout.addWidget(create_btn)
        
        layout.addWidget(new_subject_frame)
        
        # Dialog buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        close_btn = QPushButton("✅ تم")
        close_btn.setMinimumSize(120, 40)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLORS['light']['accent_primary']};
                color: white;
                border: none;
                border-radius: {RADIUS['md']};
                font-size: 15px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: {COLORS['light']['accent_hover']};
            }}
        """)
        close_btn.clicked.connect(self.accept)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
    
    def _load_subjects(self):
        """Load current and available subjects."""
        # Load current subjects for this PDF
        cursor = self.db.execute(
            "SELECT DISTINCT subject FROM classifications WHERE pdf_id = ?",
            (self.pdf_id,)
        )
        self.current_subjects = [row['subject'] for row in cursor.fetchall()]
        
        self.current_list.clear()
        for subject in self.current_subjects:
            self.current_list.addItem(subject)
        
        # Load all available subjects from database
        cursor = self.db.execute("SELECT DISTINCT subject FROM classifications ORDER BY subject")
        db_subjects = set(row['subject'] for row in cursor.fetchall())
        
        # Combine with default subjects
        all_subjects = set()
        for emoji, subject in self.DEFAULT_SUBJECTS:
            all_subjects.add(f"{emoji} {subject}")
        all_subjects.update(db_subjects)
        
        # Show only subjects not currently assigned
        self.available_list.clear()
        for subject in sorted(all_subjects):
            if subject not in self.current_subjects:
                self.available_list.addItem(subject)
    
    def _add_subject(self):
        """Add selected subject to PDF."""
        current_item = self.available_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "تحذير", "الرجاء اختيار موضوع لإضافته")
            return
        
        subject = current_item.text()
        
        try:
            # Add classification
            self.db.execute(
                """INSERT INTO classifications (pdf_id, subject, confidence, method)
                   VALUES (?, ?, ?, ?)""",
                (self.pdf_id, subject, 1.0, 'manual')
            )
            self.db.commit()
            self._load_subjects()
            logger.info(f"Added subject '{subject}' to PDF {self.pdf_id}")
        except Exception as e:
            logger.error(f"Error adding subject: {e}")
            QMessageBox.critical(self, "خطأ", f"فشل إضافة الموضوع: {str(e)}")
    
    def _remove_subject(self):
        """Remove selected subject from PDF."""
        current_item = self.current_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "تحذير", "الرجاء اختيار موضوع لإزالته")
            return
        
        subject = current_item.text()
        
        try:
            # Remove classification
            self.db.execute(
                "DELETE FROM classifications WHERE pdf_id = ? AND subject = ?",
                (self.pdf_id, subject)
            )
            self.db.commit()
            self._load_subjects()
            logger.info(f"Removed subject '{subject}' from PDF {self.pdf_id}")
        except Exception as e:
            logger.error(f"Error removing subject: {e}")
            QMessageBox.critical(self, "خطأ", f"فشل إزالة الموضوع: {str(e)}")
    
    def _create_and_add_subject(self):
        """Create new subject and add to PDF."""
        subject = self.new_subject_input.text().strip()
        if not subject:
            QMessageBox.warning(self, "تحذير", "الرجاء إدخال اسم الموضوع")
            return
        
        try:
            # Add classification
            self.db.execute(
                """INSERT INTO classifications (pdf_id, subject, confidence, method)
                   VALUES (?, ?, ?, ?)""",
                (self.pdf_id, subject, 1.0, 'manual')
            )
            self.db.commit()
            self.new_subject_input.clear()
            self._load_subjects()
            QMessageBox.information(self, "تم", f"تمت إضافة الموضوع '{subject}'")
            logger.info(f"Created and added subject '{subject}' to PDF {self.pdf_id}")
        except Exception as e:
            logger.error(f"Error creating subject: {e}")
            QMessageBox.critical(self, "خطأ", f"فشل إنشاء الموضوع: {str(e)}")
