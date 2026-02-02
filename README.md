# منظم ملفات PDF - PDF Organizer

تطبيق سطح مكتب لتنظيم وفهرسة ملفات PDF العربية بالكامل دون اتصال بالإنترنت.

Desktop application for organizing and indexing Arabic PDF files completely offline.

## ✨ Features / المميزات

- 🔍 **Full-text search** - بحث نصي كامل في آلاف الملفات
- 🏷️ **Automatic classification** - تصنيف تلقائي حسب الموضوع
- 📊 **Usage statistics** - إحصائيات الاستخدام والقراءة
- 📖 **Built-in PDF reader** - عارض PDF مدمج
- ⭐ **Favorites/Starred** - ملفات مفضلة
- 🌙 **Arabic RTL support** - دعم كامل للغة العربية (RTL)
- 💾 **Fully offline** - يعمل بالكامل دون إنترنت

## 🚀 Quick Start / البدء السريع

### Prerequisites / المتطلبات

- Windows 11 (or Windows 10)
- Python 3.10 or higher

### Installation / التثبيت

#### Windows (Recommended Method)

1. **Download and extract** the project folder

2. **Run setup.bat** (double-click):
   - Creates `.venv` virtual environment
   - Installs all dependencies
   - Downloads AI model for summaries

3. **Run the application**:
   - Double-click `run.bat`

#### Manual Installation (All Platforms)

1. **Clone the repository**:
```bash
git clone https://github.com/yourusername/pdf-organizer.git
cd pdf-organizer
```

2. **Create virtual environment**:
```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS/Linux
python3 -m venv .venv
source .venv/bin/activate
```

3. **Install dependencies**:
```bash
pip install -r requirements.txt
pip install llama-cpp-python
```

4. **Download AI model**:
```bash
python setup_ai_models.py
```

5. **Run the application**:
```bash
python main.py
```

### First Use / الاستخدام الأول

1. Click "فهرسة مجلد" (Index Folder) button
2. Select a folder containing PDF files
3. Wait for indexing to complete
4. Start searching and organizing!

## 📁 Project Structure / هيكل المشروع

```
pdf_organizer/
├── main.py                  # Application entry point
├── config.yaml              # Configuration file
├── requirements.txt         # Python dependencies
├── setup.py                # Setup script
│
├── src/                    # Source code
│   ├── database/           # Database layer
│   │   ├── schema.sql      # Database schema
│   │   ├── db_manager.py   # Database operations
│   │   └── models.py       # Data models
│   │
│   ├── core/               # Core business logic
│   │   ├── pdf_processor.py    # PDF extraction
│   │   ├── search_engine.py    # Search & ranking
│   │   └── stats_tracker.py    # Statistics
│   │
│   ├── ml/                 # Machine learning
│   │   ├── arabic_processor.py # Arabic NLP
│   │   ├── tfidf_classifier.py # Classification
│   │   └── embeddings.py       # Optional embeddings
│   │
│   ├── ui/                 # User interface
│   │   ├── main_window.py      # Main window
│   │   ├── search_view.py      # Search interface
│   │   ├── stats_dashboard.py  # Statistics view
│   │   ├── pdf_viewer.py       # PDF viewer
│   │   └── resources/
│   │       └── styles.qss      # Stylesheet (RTL)
│   │
│   └── utils/              # Utilities
│       ├── config.py       # Config management
│       └── arabic_utils.py # Arabic helpers
│
├── data/                   # Application data (created on first run)
│   ├── database.db         # SQLite database
│   ├── cache/              # Cached data
│   │   └── thumbnails/
│   └── logs/               # Application logs
│
└── docs/                   # Documentation
    └── ARCHITECTURE.md     # Architecture details
```

## ⚙️ Configuration / الإعدادات

Edit `config.yaml` to customize:

- **Classification subjects** - المواضيع للتصنيف
- **Search ranking weights** - أوزان ترتيب البحث
- **UI preferences** - تفضيلات الواجهة
- **Performance settings** - إعدادات الأداء

Example:
```yaml
classification:
  method: "hybrid"  # tfidf, embeddings, or hybrid
  min_confidence: 0.5
  
subjects:
  - name: "دين"
    keywords: ["قرآن", "حديث", "فقه"]
  - name: "علوم"
    keywords: ["علم", "تجربة", "بحث"]
```

## 🧠 Classification Methods / طرق التصنيف

### 1. TF-IDF (Default - Fast)
- **Speed**: 10-50 PDFs/second
- **Accuracy**: Good for keyword-rich documents
- **Memory**: Low (~100MB)
- **Use case**: Large libraries, quick indexing

### 2. Embeddings (Optional - Better Accuracy)
- **Speed**: 1-5 PDFs/second
- **Accuracy**: Better semantic understanding
- **Memory**: Medium (~500MB)
- **Use case**: Smaller libraries, better quality

To enable embeddings:
```yaml
classification:
  use_embeddings: true
```

### 3. Hybrid (Recommended)
- Combines both methods
- Fast TF-IDF first, then embeddings for low-confidence cases
- Best balance of speed and accuracy

## 🔍 Search Features / مميزات البحث

### Basic Search
```
كتاب فقه
```

### Field Search
```
subject:دين
author:ابن كثير
```

### Filters
- Subject filter / تصنيف حسب الموضوع
- Date range / نطاق التاريخ
- Page count / عدد الصفحات
- Starred only / المفضلة فقط

## 📊 Statistics Dashboard / لوحة الإحصائيات

View comprehensive statistics:
- Most opened PDFs / الأكثر فتحاً
- Most read PDFs (by time) / الأكثر قراءة
- Most referenced (in searches) / الأكثر إحالة
- Starred PDFs / المفضلة
- Reading trends / اتجاهات القراءة

## 🛠️ Building for Distribution / التوزيع

Create standalone executable with PyInstaller:

```bash
pip install pyinstaller
pyinstaller --name "PDF-Organizer" ^
            --windowed ^
            --icon=icon.ico ^
            --add-data "config.yaml;." ^
            --add-data "src/ui/resources;src/ui/resources" ^
            main.py
```

The executable will be in `dist/PDF-Organizer/`.

## 🐛 Troubleshooting / حل المشاكل

### Database locked error
- Close other instances of the application
- Check `data/database.db-journal` and delete if exists

### PDF text extraction fails
- Ensure PDFs are not encrypted
- Check if PDFs are scanned images (no text layer)
- Consider using OCR for scanned PDFs

### Slow indexing
- Reduce `parallel_workers` in config
- Disable embeddings classification
- Check disk I/O performance

### Arabic text not displaying correctly
- Ensure Arabic font is installed (Arial, Traditional Arabic)
- Check Windows language settings
- Verify RTL is enabled in config

## 📝 Development / التطوير

### Running tests
```bash
pip install pytest pytest-qt
pytest tests/
```

### Code formatting
```bash
pip install black
black src/
```

### Adding new subjects
Edit `config.yaml`:
```yaml
subjects:
  - name: "موضوع جديد"
    keywords: ["كلمة1", "كلمة2", "كلمة3"]
```

## 🤝 Contributing / المساهمة

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

MIT License - See LICENSE file for details

## 🙏 Acknowledgments / الشكر والتقدير

- **PyMuPDF** for PDF processing
- **PyQt6** for the UI framework
- **scikit-learn** for machine learning
- **sentence-transformers** for embeddings

## 📧 Support / الدعم

For issues, questions, or suggestions:
- GitHub Issues: [github.com/yourusername/pdf-organizer/issues]
- Email: support@example.com

## 🗺️ Roadmap / الخطة المستقبلية

- [ ] OCR support for scanned PDFs
- [ ] Export organized folder structure
- [ ] Batch operations (merge, split)
- [ ] Advanced analytics
- [ ] Plugin system
- [ ] Optional cloud sync

---

Made with ❤️ for Arabic PDF management
