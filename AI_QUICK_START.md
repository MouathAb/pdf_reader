# AI Summarization - Quick Start

## ⚠️ Important Note

**The AI feature is currently optional** due to installation complexity on some systems. The PDF reader works perfectly without it - you get:
- ✅ PDF viewing and organization
- ✅ Advanced search with FTS5
- ✅ Subject classification
- ✅ Time-based reading stats
- ✅ Favorites and recent files

## 🔧 Installation Status

### Current Issue (Python 3.13 on macOS)
`llama-cpp-python` has build issues with:
- Python 3.13 (very new)
- Homebrew clang 14.0.6
- Missing System library link

### Quick Workarounds

**Option 1: Use Python 3.11 (Recommended)**
```bash
# Create new venv with Python 3.11
python3.11 -m venv .venv_py311
source .venv_py311/bin/activate
pip install -r requirements.txt
pip install llama-cpp-python
```

**Option 2: Skip AI Feature (Use App Now)**
```bash
# Just run the app - AI panel will show "not available"
source .venv/bin/activate
python main.py
```

**Option 3: Fix Build Tools (Advanced)**
```bash
# Remove Homebrew clang conflict
brew uninstall llvm@14

# Use system clang
sudo xcode-select --reset

# Retry
pip install llama-cpp-python
```

## 🚀 If Installation Works

### 1. Install Dependencies

```bash
source .venv/bin/activate
pip install llama-cpp-python
```

### 2. Download a Model

**Option A: Automatic (Recommended)**
```bash
python setup_ai_models.py
```

**Option B: Manual**
1. Download [TinyLlama-1.1B](https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF/blob/main/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf)
2. Place in `~/.pdf_reader/models/`

### 3. Use It!

1. Open any PDF
2. Look for **🤖 ملخص بالذكاء الاصطناعي** panel on right
3. Click **✨ إنشاء ملخص**
4. Wait 5-10 seconds
5. Done!

## 📊 Model Recommendations

| Use Case | Model | Size | Speed |
|----------|-------|------|-------|
| **Fast previews** | TinyLlama 1.1B | 637MB | ⚡⚡⚡ |
| **Balanced** | Llama-3.2-1B | 801MB | ⚡⚡ |
| **Best quality** | Llama-3.2-3B | 1.9GB | ⚡ |

## 🔧 Troubleshooting

### "ميزة الذكاء الاصطناعي غير متوفرة"
```bash
pip install llama-cpp-python
```

### "لم يتم العثور على نموذج"
```bash
python setup_ai_models.py
```

### Slow Generation
- Use TinyLlama model
- Close other apps
- Wait for first load (30-60s)

## 🌟 Features

✅ **100% Offline** - No internet needed  
✅ **Privacy First** - Data never leaves device  
✅ **Auto-Caching** - Instant subsequent loads  
✅ **Smart Detection** - Auto-detects document type  
✅ **Bilingual** - Works with Arabic & English  

## 📚 Full Documentation

See [AI_SUMMARIZATION_GUIDE.md](AI_SUMMARIZATION_GUIDE.md) for complete guide.

---

**Need Help?** Check the full guide or examine console logs for errors.
