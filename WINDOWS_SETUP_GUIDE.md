# PDF Reader - Windows Setup Guide

## Quick Start (3 Steps)

### Step 1: Download and Extract
1. Download `PDF_Reader.zip`
2. Extract to any folder (e.g., `C:\PDF_Reader\`)
3. Open the extracted folder

### Step 2: Run Setup (One-time only)
1. Double-click `setup.bat`
2. Wait for installation to complete (5-10 minutes)
3. Close the window when you see "Setup completed successfully!"

### Step 3: Run the Application
1. Double-click `run.bat`
2. The PDF Reader will start automatically

**That's it!** 🎉

---

## Prerequisites

### Required: Python 3.11 or Higher
- Download from: https://www.python.org/downloads/
- **Important**: During installation, check ✅ "Add Python to PATH"
- Verify installation: Open Command Prompt and type `python --version`

### Recommended
- Windows 10/11 (64-bit)
- 4GB RAM minimum
- 10GB free disk space (for AI models)
- Internet connection (for first-time setup and AI model downloads)

---

## What Each File Does

| File | Purpose |
|------|---------|
| `setup.bat` | One-time setup: Creates virtual environment and installs dependencies |
| `run.bat` | Launches the PDF Reader application |
| `main.py` | Main application file (Python source) |
| `requirements.txt` | List of required Python packages |

---

## First Run

When you run the application for the first time:

1. **Add a PDF**
   - Click "إضافة PDF" (Add PDF)
   - Select a PDF file from your computer
   - The PDF will appear in your library

2. **AI Features (Optional)**
   - To use AI summarization, you need to download a model first
   - Go to Settings → Model Manager (مدير النماذج)
   - Choose a model and click "تنزيل" (Download)
   - Recommended for beginners: **TinyLlama** (637 MB)
   - For better quality: **JAIS-7B** (2.8 GB, Arabic support)

---

## Troubleshooting

### "Python is not installed or not in PATH"
**Solution:**
1. Install Python from https://www.python.org/
2. During installation, check ✅ "Add Python to PATH"
3. Restart your computer
4. Run `setup.bat` again

### "Failed to install dependencies"
**Solution:**
1. Check your internet connection
2. Open Command Prompt as Administrator
3. Run: `setup.bat`

### "Virtual environment not found"
**Solution:**
- You must run `setup.bat` before running `run.bat`
- If you already ran setup, make sure the `.venv` folder exists in the PDF_Reader directory

### Application crashes or doesn't start
**Solution:**
1. Delete the `.venv` folder
2. Run `setup.bat` again
3. Run `run.bat`

### AI model download fails
**Solution:**
- Check your internet connection
- Try a smaller model first (TinyLlama)
- The download supports resume - just click Download again if it stops

---

## Updating the Application

When a new version is released:

1. Download the new `PDF_Reader.zip`
2. Extract to a **different folder** (don't overwrite the old one)
3. Run `setup.bat` in the new folder
4. Your data is stored separately in `C:\Users\<YourName>\.pdf_reader\` and will work with the new version

---

## Uninstalling

To completely remove PDF Reader:

1. Delete the PDF_Reader folder
2. Delete user data: `C:\Users\<YourName>\.pdf_reader\`
   - This contains your database and downloaded AI models
   - Only delete if you want to remove ALL data

To keep your data but remove the application:
- Just delete the PDF_Reader folder

---

## File Locations

| Data | Location |
|------|----------|
| Application | Where you extracted the ZIP |
| User Database | `C:\Users\<YourName>\.pdf_reader\pdf_reader.db` |
| AI Models | `C:\Users\<YourName>\.pdf_reader\models\` |
| PDFs | Original locations (app doesn't copy PDFs) |

---

## Advanced: Running from Command Line

```cmd
# Navigate to PDF Reader folder
cd C:\PDF_Reader

# Activate virtual environment
.venv\Scripts\activate.bat

# Run application
python main.py
```

---

## Getting Help

- Check error messages in the console window
- Make sure Python 3.11+ is installed
- Verify internet connection for downloads
- Try reinstalling (delete `.venv` and run `setup.bat` again)

---

## System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| OS | Windows 10 64-bit | Windows 11 64-bit |
| RAM | 4 GB | 8 GB or more |
| Storage | 2 GB | 10 GB (for AI models) |
| Python | 3.11 | 3.11 or 3.12 |
| Internet | Required for setup | Required for AI models |

---

**Enjoy using PDF Reader!** 📚
