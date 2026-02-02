# PDF Reader - Windows Installation & Build Guide

## 📋 Prerequisites

### On Windows PC:
- **Windows 10/11** (64-bit)
- **Python 3.11** (Download from: https://www.python.org/downloads/)
- **Git** (optional, for cloning)
- **Visual Studio Build Tools** (for compiling llama-cpp-python)
  - Download: https://visualstudio.microsoft.com/visual-cpp-build-tools/
  - Install "Desktop development with C++" workload

---

## 🚀 Quick Build (Automated)

### Option 1: Using Build Script

1. **Copy project to Windows PC**
   ```
   - Copy the entire pdf_reader folder to Windows
   ```

2. **Run build script**
   ```cmd
   cd pdf_reader
   build_windows.bat
   ```

3. **Find executable**
   ```
   Location: dist\PDF_Reader\PDF_Reader.exe
   ```

---

## 🔧 Manual Build (Step by Step)

### Step 1: Setup Environment

```cmd
# Navigate to project
cd C:\path\to\pdf_reader

# Create virtual environment
python -m venv venv_windows

# Activate it
venv_windows\Scripts\activate.bat
```

### Step 2: Install Dependencies

```cmd
# Upgrade pip
python -m pip install --upgrade pip

# Install requirements
pip install -r requirements.txt

# Install llama-cpp-python with prebuilt wheels
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
```

### Step 3: Download AI Model

```cmd
python setup_ai_models.py
# Choose option 2 (Llama-3.2-1B for Arabic support)
```

### Step 4: Test Application

```cmd
python main.py
```

### Step 5: Build Executable

```cmd
# Install PyInstaller
pip install pyinstaller

# Build
pyinstaller pdf_reader_windows.spec --clean
```

---

## 📦 Distribution

### Executable Location
```
dist\PDF_Reader\PDF_Reader.exe
```

### What to Distribute

**Include the entire `dist\PDF_Reader` folder:**
- `PDF_Reader.exe` - Main executable
- All DLL files
- `_internal\` folder with dependencies
- `assets\` folder (if any)

### Installer Creation (Optional)

Use **Inno Setup** to create an installer:

1. Download: https://jrsoftware.org/isdl.php
2. Create installer script:

```iss
[Setup]
AppName=PDF Reader with AI
AppVersion=1.0
DefaultDirName={pf}\PDF Reader
DefaultGroupName=PDF Reader
OutputDir=installer
OutputBaseFilename=PDFReader_Setup

[Files]
Source: "dist\PDF_Reader\*"; DestDir: "{app}"; Flags: recursesubdirs

[Icons]
Name: "{group}\PDF Reader"; Filename: "{app}\PDF_Reader.exe"
Name: "{userdesktop}\PDF Reader"; Filename: "{app}\PDF_Reader.exe"
```

---

## 🐛 Troubleshooting

### Issue: llama-cpp-python Build Fails

**Solution 1: Use Prebuilt Wheels**
```cmd
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
```

**Solution 2: Install Visual Studio Build Tools**
- Download: https://visualstudio.microsoft.com/visual-cpp-build-tools/
- Install "Desktop development with C++" workload
- Restart terminal and try again

### Issue: Missing DLL Errors

**Solution:**
```cmd
# Reinstall PyQt6
pip uninstall PyQt6 PyQt6-Qt6
pip install PyQt6
```

### Issue: Executable Won't Start

**Solution:**
```cmd
# Run with console for debugging
pyinstaller pdf_reader_windows.spec --clean --console
# Check error messages
```

### Issue: AI Model Not Found

**Solution:**
```cmd
# Manually download model
python setup_ai_models.py

# Or copy from macOS
# Copy ~/.pdf_reader/models/*.gguf to %USERPROFILE%\.pdf_reader\models\
```

---

## 📊 Build Output

### Expected Size
- **Without AI Model**: ~150 MB
- **With AI Model**: ~1 GB (includes Llama-3.2-1B)

### Startup Time
- **First Run**: 5-10 seconds (model loading)
- **Subsequent Runs**: 2-3 seconds

---

## 🎯 Features in Windows Build

✅ **All macOS features work on Windows:**
- PDF viewing and navigation
- Arabic text support (full RTL)
- AI summarization (Arabic output)
- Search and highlighting
- Subject classification
- Reading statistics
- Favorites management
- Time-based tracking

---

## 📝 Notes

### GPU Acceleration
- Windows build uses CPU by default
- For GPU acceleration (NVIDIA):
  ```cmd
  pip uninstall llama-cpp-python
  pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu121
  ```

### Antivirus
- Windows Defender may flag the executable
- Add exception or sign the executable

### Code Signing (Optional)
- Purchase code signing certificate
- Use `signtool.exe` to sign PDF_Reader.exe
- This prevents Windows security warnings

---

## 🔄 Updates

### To Build Updated Version:

1. Make changes to code
2. Run build script again:
   ```cmd
   build_windows.bat
   ```
3. Version number in `pdf_reader_windows.spec`
4. Distribute new `dist\PDF_Reader` folder

---

## 📧 Support Files

### Include in Distribution:
- `README.md` - User guide
- `ARABIC_SUPPORT_NOTE.md` - Language info
- `AI_QUICK_START.md` - AI setup guide

### User Data Location:
```
%USERPROFILE%\.pdf_reader\
├── pdf_reader.db       # Database
├── models\             # AI models
└── cache\              # Temporary files
```

---

## ✅ Final Checklist

Before distributing:

- [ ] Test executable on clean Windows machine
- [ ] Verify all PDFs open correctly
- [ ] Test AI summarization
- [ ] Check Arabic text rendering
- [ ] Verify search functionality
- [ ] Test favorites and subjects
- [ ] Check statistics display
- [ ] Confirm model downloads work
- [ ] Test on Windows 10 and 11
- [ ] Include README and guides

---

*Last updated: December 17, 2025*
*Build for: Windows 10/11 (64-bit)*
