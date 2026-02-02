# PDF Reader - Quick Start Guide (Windows)

## 📦 Installation

### Step 1: Extract Files
Extract the zip file to a folder, e.g., `C:\pdf_reader`

### Step 2: Run Setup (FIRST TIME ONLY)
Double-click **`setup.bat`**

This will:
- ✅ Create virtual environment
- ✅ Install all dependencies
- ✅ Install llama-cpp-python for AI features
- ✅ Download AI model (Llama-3.2-1B, ~800MB)

**Note:** First setup takes 10-30 minutes depending on internet speed.

### Step 3: Run Application
Double-click **`run.bat`**

---

## 🚀 Usage

### Running the App
- **Always use:** `run.bat`
- **Do NOT run:** `python main.py` directly (unless venv is activated)

### AI Summarization
1. Open any PDF file
2. Look for **"🤖 AI Summary"** panel on the right
3. Click **"Generate Summary"**
4. Summary will be generated in **Arabic** (regardless of document language)

### Features
✅ PDF viewing with thumbnails  
✅ Arabic text support (full RTL)  
✅ Search and highlighting  
✅ AI summarization (Arabic)  
✅ Reading statistics  
✅ Subject classification  
✅ Favorites management  

---

## ⚙️ Requirements

- **Windows 10/11** (64-bit)
- **Python 3.11+** - [Download here](https://www.python.org/downloads/)
- **4GB+ RAM** (for AI features)
- **1.5GB free disk space** (for model)

---

## 🐛 Troubleshooting

### "Python not found" error
Install Python 3.11 from: https://www.python.org/downloads/  
Make sure to check "Add Python to PATH" during installation

### AI Summary doesn't work
Run `setup.bat` again - it will download the AI model if missing

### "llama-cpp-python" error
```cmd
venv_windows\Scripts\activate.bat
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
```

### Application won't start
```cmd
venv_windows\Scripts\activate.bat
python main.py
```
Check console for error messages

---

## 📂 File Structure

```
pdf_reader/
├── setup.bat              ← Run FIRST (one time setup)
├── run.bat                ← Run THIS to start app
├── main.py                ← Main application
├── requirements.txt       ← Python dependencies
├── setup_ai_models.py     ← Model download script
├── src/                   ← Source code
└── venv_windows/          ← Virtual environment (created by setup)
```

---

## 🔄 Updating

To update to a new version:
1. Extract new zip to same folder (overwrite files)
2. Run `setup.bat` again
3. Your PDFs and settings are preserved in `%USERPROFILE%\.pdf_reader\`

---

## 📍 Data Location

All user data stored in:
```
%USERPROFILE%\.pdf_reader\
├── pdf_reader.db          ← Database (PDFs, stats, etc.)
├── models/                ← AI models (~800MB)
└── cache/                 ← Thumbnails and temp files
```

---

## 💡 Tips

- **First run:** AI model loads in ~5-10 seconds
- **Arabic summaries:** Automatic, regardless of document language
- **Offline:** Works completely offline after setup
- **Model location:** `%USERPROFILE%\.pdf_reader\models\`

---

## 🆘 Need Help?

Check these files for more info:
- `AI_QUICK_START.md` - AI feature guide
- `WINDOWS_BUILD_GUIDE.md` - Build from source
- `ARABIC_SUPPORT_NOTE.md` - Language support details

---

*Last updated: December 17, 2025*
