#!/usr/bin/env python3
"""
Setup script for AI PDF Summarization feature.
Downloads and configures LLM models for offline summarization.
"""

import os
import sys
from pathlib import Path
import urllib.request
import hashlib

MODELS = {
    '1': {
        'name': 'TinyLlama 1.1B (Recommended)',
        'size': '637MB',
        'url': 'https://huggingface.co/TheBloke/TinyLlama-1.1B-Chat-v1.0-GGUF/resolve/main/tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf',
        'filename': 'tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf',
        'speed': '⚡⚡⚡ Very Fast',
        'quality': '⭐⭐⭐ Good',
    },
    '2': {
        'name': 'Llama-3.2-1B-Instruct',
        'size': '801MB',
        'url': 'https://huggingface.co/bartowski/Llama-3.2-1B-Instruct-GGUF/resolve/main/Llama-3.2-1B-Instruct-Q4_K_M.gguf',
        'filename': 'Llama-3.2-1B-Instruct-Q4_K_M.gguf',
        'speed': '⚡⚡ Fast',
        'quality': '⭐⭐⭐⭐ Excellent',
    },
    '3': {
        'name': 'Llama-3.2-3B-Instruct (Best Quality)',
        'size': '1.9GB',
        'url': 'https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF/resolve/main/Llama-3.2-3B-Instruct-Q4_K_M.gguf',
        'filename': 'Llama-3.2-3B-Instruct-Q4_K_M.gguf',
        'speed': '⚡ Moderate',
        'quality': '⭐⭐⭐⭐⭐ Outstanding',
    }
}


def download_with_progress(url, filepath):
    """Download file with progress bar."""
    def report_hook(count, block_size, total_size):
        percent = int(count * block_size * 100 / total_size)
        sys.stdout.write(f'\r  Progress: {percent}% [{count * block_size / (1024*1024):.1f}MB / {total_size / (1024*1024):.1f}MB]')
        sys.stdout.flush()
    
    print(f"\n📥 Downloading to: {filepath}")
    urllib.request.urlretrieve(url, filepath, reporthook=report_hook)
    print("\n✅ Download complete!")


def main():
    print("=" * 70)
    print("🤖 AI PDF Summarization - Model Setup")
    print("=" * 70)
    print()
    print("This script will help you download an LLM model for local AI summaries.")
    print("All models run offline - no internet needed after download.")
    print()
    
    # Check if llama-cpp-python is installed
    try:
        import llama_cpp
        print("✅ llama-cpp-python is installed")
    except ImportError:
        print("❌ llama-cpp-python is NOT installed")
        print()
        print("Please install it first:")
        print("  pip install llama-cpp-python")
        print()
        return 1
    
    # Create models directory
    models_dir = Path.home() / '.pdf_reader' / 'models'
    models_dir.mkdir(parents=True, exist_ok=True)
    print(f"✅ Models directory: {models_dir}")
    print()
    
    # Check existing models
    existing_models = list(models_dir.glob('*.gguf'))
    if existing_models:
        print("📦 Existing models found:")
        for model_path in existing_models:
            size_mb = model_path.stat().st_size / (1024 * 1024)
            print(f"  - {model_path.name} ({size_mb:.1f}MB)")
        print()
        
        # Auto-mode: if called with --auto and model exists, skip
        if '--auto' in sys.argv:
            print("✅ Model already installed. Skipping download.")
            return 0
        
        response = input("Do you want to download another model? (y/n): ")
        if response.lower() != 'y':
            print("\n✅ Using existing model. You're all set!")
            return 0
        print()
    
    # Show available models
    print("Available Models:")
    print("-" * 70)
    for key, model in MODELS.items():
        print(f"\n{key}. {model['name']}")
        print(f"   Size: {model['size']}")
        print(f"   Speed: {model['speed']}")
        print(f"   Quality: {model['quality']}")
    print()
    
    # Auto-mode: download Llama-3.2-1B by default
    if '--auto' in sys.argv:
        choice = '2'
        print("Auto mode: Downloading Llama-3.2-1B-Instruct (recommended for Arabic)")
        print()
    else:
        # Get user choice
        choice = input("Select model to download (1-3) or 'q' to quit: ").strip()
    
    if choice.lower() == 'q':
        print("\n👋 Setup cancelled.")
        return 0
    
    if choice not in MODELS:
        print(f"\n❌ Invalid choice: {choice}")
        return 1
    
    model = MODELS[choice]
    filepath = models_dir / model['filename']
    
    # Check if already exists
    if filepath.exists():
        print(f"\n⚠️  Model already exists: {filepath}")
        response = input("Re-download? (y/n): ")
        if response.lower() != 'y':
            print("\n✅ Using existing model.")
            return 0
        filepath.unlink()
    
    # Download
    print(f"\n📦 Downloading {model['name']} ({model['size']})...")
    print("This may take 5-30 minutes depending on your internet speed.")
    
    try:
        download_with_progress(model['url'], filepath)
    except Exception as e:
        print(f"\n❌ Download failed: {e}")
        print("\nYou can manually download from:")
        print(f"  {model['url']}")
        print(f"\nAnd place it in:")
        print(f"  {models_dir}")
        return 1
    
    # Verify file
    if not filepath.exists():
        print("\n❌ Downloaded file not found!")
        return 1
    
    size_mb = filepath.stat().st_size / (1024 * 1024)
    print(f"\n✅ Model downloaded successfully!")
    print(f"   Location: {filepath}")
    print(f"   Size: {size_mb:.1f}MB")
    print()
    
    # Test loading (optional)
    print("🔧 Testing model (this may take a minute)...")
    try:
        from llama_cpp import Llama
        model_obj = Llama(model_path=str(filepath), n_ctx=256, verbose=False)
        print("✅ Model loads successfully!")
        del model_obj
    except Exception as e:
        print(f"⚠️  Model test failed: {e}")
        print("The model may still work, but there might be issues.")
    
    print()
    print("=" * 70)
    print("🎉 Setup Complete!")
    print("=" * 70)
    print()
    print("You can now use AI summarization in PDF Reader:")
    print("  1. Open any PDF file")
    print("  2. Look for the '🤖 AI Summary' panel on the right")
    print("  3. Click 'Generate Summary'")
    print()
    print("Model location:")
    print(f"  {filepath}")
    print()
    print("To use a different model, run this script again.")
    print()
    
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n👋 Setup interrupted.")
        sys.exit(1)
