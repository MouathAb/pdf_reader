# How to Create the ZIP Package

## Quick Method (Recommended)

### On macOS/Linux:
```bash
# Navigate to the project directory
cd /Users/mouath.aouayeb/Desktop/me/pdf_reader

# Create the ZIP (excludes build artifacts and caches)
zip -r PDF_Reader.zip . \
  -x "*.pyc" \
  -x "*__pycache__*" \
  -x "*.venv/*" \
  -x ".venv/*" \
  -x "build/*" \
  -x "dist/*" \
  -x ".git/*" \
  -x ".gitignore" \
  -x "*.spec" \
  -x "*.db" \
  -x "*.log" \
  -x ".DS_Store" \
  -x "CREATE_ZIP.md"
```

### On Windows:
```cmd
REM Using PowerShell (recommended)
powershell -Command "Compress-Archive -Path * -DestinationPath PDF_Reader.zip -Force"

REM Or use 7-Zip (if installed)
7z a -tzip PDF_Reader.zip * -x!*.pyc -x!*__pycache__* -x!.venv -x!build -x!dist -x!.git
```

---

## What Gets Included

### Essential Files (MUST include):
- ✅ `setup.bat` - One-time setup script
- ✅ `run.bat` - Application launcher
- ✅ `main.py` - Main application file
- ✅ `requirements.txt` - Python dependencies
- ✅ `WINDOWS_SETUP_GUIDE.md` - User instructions
- ✅ `README.md` - Project overview
- ✅ `README_AR.md` - Arabic README
- ✅ All `src/` folder contents
- ✅ All `resources/` folder contents (if any)

### Excluded Files (don't include):
- ❌ `.venv/` - Virtual environment (users create their own)
- ❌ `__pycache__/` - Python cache
- ❌ `*.pyc` - Compiled Python files
- ❌ `build/` - Build artifacts
- ❌ `dist/` - Distribution files
- ❌ `.git/` - Git repository
- ❌ `.gitignore` - Git config
- ❌ `*.spec` - PyInstaller specs
- ❌ `*.db` - Database files (users create their own)
- ❌ `*.log` - Log files
- ❌ `.DS_Store` - macOS system files
- ❌ `build_windows.bat` - Build script (not needed for users)
- ❌ `pdf_reader_windows.spec` - PyInstaller spec (not needed)
- ❌ `CREATE_ZIP.md` - This file

---

## Verification Checklist

After creating the ZIP, verify it contains:

```
PDF_Reader.zip
├── setup.bat ✅
├── run.bat ✅
├── main.py ✅
├── requirements.txt ✅
├── WINDOWS_SETUP_GUIDE.md ✅
├── README.md ✅
├── README_AR.md ✅
└── src/
    ├── __init__.py
    ├── ai/
    ├── database/
    ├── models/
    └── ui/
```

---

## Testing the ZIP

1. **Extract to a test location**
   ```
   C:\Test\PDF_Reader\
   ```

2. **Test the setup process**
   - Double-click `setup.bat`
   - Wait for completion
   - Check for errors

3. **Test running the app**
   - Double-click `run.bat`
   - Verify the app launches
   - Test basic functionality

4. **Test on a clean Windows VM** (recommended)
   - Ensures no missing dependencies
   - Confirms Python requirement
   - Validates complete user experience

---

## Distribution

Once verified, you can distribute the ZIP via:

### GitHub Releases
```bash
# Create a release on GitHub
# Upload PDF_Reader.zip as an asset
```

### Direct Download
- Upload to Google Drive, OneDrive, or Dropbox
- Share the link

### Website
- Host on your own server
- Provide download link

---

## Version Management

When creating updates:

1. **Update version number** in `main.py`
2. **Document changes** in release notes
3. **Create new ZIP** with version in filename
   ```
   PDF_Reader_v1.0.zip
   PDF_Reader_v1.1.zip
   ```

---

## File Size

Expected ZIP size: **~5-10 MB** (source code only)

If larger:
- Make sure `.venv` is excluded
- Check for `.db` files
- Verify no model files included
- Remove `__pycache__` folders

---

## Automated ZIP Creation Script

Save as `create_distribution.sh`:

```bash
#!/bin/bash

VERSION="1.0"
ZIP_NAME="PDF_Reader_v${VERSION}.zip"

echo "Creating distribution package: $ZIP_NAME"

# Remove old ZIP if exists
rm -f "$ZIP_NAME"

# Create ZIP with exclusions
zip -r "$ZIP_NAME" . \
  -x "*.pyc" \
  -x "*__pycache__*" \
  -x "*.venv/*" \
  -x ".venv/*" \
  -x "build/*" \
  -x "dist/*" \
  -x ".git/*" \
  -x ".gitignore" \
  -x "*.spec" \
  -x "*.db" \
  -x "*.log" \
  -x ".DS_Store" \
  -x "CREATE_ZIP.md" \
  -x "create_distribution.sh" \
  -x "build_windows.bat"

# Get file size
SIZE=$(du -h "$ZIP_NAME" | cut -f1)

echo "✅ Created: $ZIP_NAME ($SIZE)"
echo "📦 Ready for distribution!"
```

Make executable: `chmod +x create_distribution.sh`
Run: `./create_distribution.sh`

---

**That's it!** Your ZIP package is ready for Windows users. 🚀
