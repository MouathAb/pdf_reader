# Windows Distribution Guide - PDF Reader

## Building for Windows Distribution

### Prerequisites
- Windows 10/11 (64-bit)
- Python 3.11 or higher
- Git (for cloning the repository)
- 10GB free disk space (for build environment)

### Quick Build

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd pdf_reader
   ```

2. **Run the build script**
   ```bash
   build_windows.bat
   ```

3. **Find your package**
   - Location: `dist\PDF_Reader_Windows\`
   - Executable: `dist\PDF_Reader_Windows\PDF_Reader\PDF_Reader.exe`

### Distribution Package Contents

The build script creates a complete distribution package:

```
PDF_Reader_Windows/
├── PDF_Reader/
│   ├── PDF_Reader.exe          # Main executable
│   ├── _internal/              # Dependencies and libraries
│   └── src/                    # Application resources
├── README_AR.md                # Arabic README
├── QUICK_START.txt             # Quick start guide
└── requirements.txt            # For reference
```

### Package Distribution

#### Option 1: ZIP Distribution (Recommended)
```bash
# After build completes:
cd dist
powershell Compress-Archive -Path PDF_Reader_Windows -DestinationPath PDF_Reader_v1.0_Windows.zip

# Upload PDF_Reader_v1.0_Windows.zip to:
# - GitHub Releases
# - Google Drive
# - OneDrive
```

#### Option 2: Installer (Advanced)
Use Inno Setup to create an installer:

1. Download Inno Setup: https://jrsoftware.org/isdl.php
2. Create installer script (see `installer_script.iss` below)
3. Compile to create `PDF_Reader_Setup.exe`

### Clean Build (Recommended Before Distribution)

```bash
# Clean previous builds
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist .venv rmdir /s /q .venv
if exist __pycache__ rmdir /s /q __pycache__

# Run build
build_windows.bat
```

### Testing Before Distribution

1. **Clean System Test**
   - Test on a clean Windows VM or computer
   - Ensure no Python or dependencies are pre-installed
   - Verify the .exe runs standalone

2. **Basic Functionality**
   - Launch application
   - Add a PDF file
   - View PDF pages
   - Search within PDF
   - Test AI summarization (after downloading model)

3. **File Locations**
   - Application data: `%USERPROFILE%\.pdf_reader\`
   - Database: `%USERPROFILE%\.pdf_reader\pdf_reader.db`
   - AI models: `%USERPROFILE%\.pdf_reader\models\`

### Size Optimization

Current package size: ~200-300MB (without AI models)

To reduce size:
```bash
# In pdf_reader_windows.spec, add to excludes:
excludes=[
    'matplotlib',
    'scipy',
    'IPython',
    'jupyter',
    'notebook',
    'tkinter',
],
```

### Version Information

Update version in:
1. `main.py` - Version string
2. `pdf_reader_windows.spec` - FileVersion
3. Distribution package name

### Common Build Issues

**Issue: PyInstaller fails**
```bash
# Solution: Reinstall PyInstaller
pip uninstall pyinstaller
pip install pyinstaller --no-cache-dir
```

**Issue: llama-cpp-python missing**
```bash
# Solution: Install with CPU-only wheels
pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
```

**Issue: Large executable size**
```bash
# Solution: Enable UPX compression
# Install UPX: https://upx.github.io/
# Place upx.exe in PATH
# Build with: pyinstaller --upx-dir=<upx-path> pdf_reader_windows.spec
```

### Distribution Checklist

- [ ] Clean build completed
- [ ] Tested on clean Windows system
- [ ] README and documentation included
- [ ] Version number updated
- [ ] File size acceptable (<500MB without models)
- [ ] All features working
- [ ] Antivirus scan passed
- [ ] ZIP package created
- [ ] Release notes prepared
- [ ] GitHub release created

### Support and Updates

After distribution:
1. Monitor GitHub Issues for bug reports
2. Collect user feedback
3. Plan updates for major issues
4. Provide download links for AI models separately

### Advanced: Create Installer Script

Create `installer_script.iss` for Inno Setup:

```iss
[Setup]
AppName=PDF Reader
AppVersion=1.0
DefaultDirName={autopf}\PDF Reader
DefaultGroupName=PDF Reader
OutputDir=dist
OutputBaseFilename=PDF_Reader_Setup
Compression=lzma2
SolidCompression=yes

[Files]
Source: "dist\PDF_Reader_Windows\PDF_Reader\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\PDF Reader"; Filename: "{app}\PDF_Reader.exe"
Name: "{autodesktop}\PDF Reader"; Filename: "{app}\PDF_Reader.exe"

[Run]
Filename: "{app}\PDF_Reader.exe"; Description: "Launch PDF Reader"; Flags: nowait postinstall skipifsilent
```

## End-User Instructions

### For Users (included in QUICK_START.txt)

1. Extract ZIP to any folder
2. Run `PDF_Reader\PDF_Reader.exe`
3. No installation required!
4. AI models download automatically when needed

### Uninstall

Simply delete the extracted folder and:
- User data: `C:\Users\<username>\.pdf_reader\`

---

**Note**: This guide is for building Windows executables on Windows. Cross-compilation from Mac/Linux is not supported due to PyQt6 and llama-cpp-python dependencies.
