#!/bin/bash

VERSION="1.0"
ZIP_NAME="PDF_Reader_v${VERSION}.zip"

echo "================================================"
echo "Creating Windows Distribution Package"
echo "================================================"
echo ""

# Remove old ZIP if exists
if [ -f "$ZIP_NAME" ]; then
    echo "Removing old package: $ZIP_NAME"
    rm -f "$ZIP_NAME"
fi

echo "Creating ZIP package..."
echo ""

# Create ZIP with exclusions
zip -r "$ZIP_NAME" \
  setup.bat \
  run.bat \
  main.py \
  requirements.txt \
  WINDOWS_SETUP_GUIDE.md \
  README.md \
  README_AR.md \
  src \
  -x "*.pyc" \
  -x "*__pycache__*" \
  -x "*.venv/*" \
  -x ".venv/*" \
  -x "build/*" \
  -x "dist/*" \
  -x ".git/*" \
  -x "*.db" \
  -x "*.log" \
  -x ".DS_Store"

if [ $? -eq 0 ]; then
    SIZE=$(du -h "$ZIP_NAME" | cut -f1)
    echo ""
    echo "================================================"
    echo "✅ Package created successfully!"
    echo "================================================"
    echo "📦 File: $ZIP_NAME"
    echo "📏 Size: $SIZE"
    echo ""
    echo "Next steps:"
    echo "1. Copy $ZIP_NAME to a Windows computer"
    echo "2. Extract the ZIP file"
    echo "3. Run setup.bat (one-time)"
    echo "4. Run run.bat to start the application"
    echo ""
else
    echo "❌ Error creating package"
    exit 1
fi
