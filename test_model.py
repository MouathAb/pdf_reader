#!/usr/bin/env python3
"""Test which model is being loaded and its output quality."""

import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from ai.llm_service import LLMService

def test_model():
    """Test model loading and summarization."""
    print("=" * 60)
    print("Testing LLM Model Configuration")
    print("=" * 60)
    
    # Initialize service
    service = LLMService()
    
    # Check which models are available
    models_dir = Path.home() / ".pdf_reader" / "models"
    print(f"\nAvailable models in {models_dir}:")
    if models_dir.exists():
        for model_file in models_dir.glob("*.gguf"):
            size_mb = model_file.stat().st_size / (1024 * 1024)
            print(f"  - {model_file.name} ({size_mb:.0f} MB)")
    
    # Load model
    print("\nLoading model...")
    def progress_cb(msg):
        print(f"  Progress: {msg}")
    
    success = service.load_model(progress_callback=progress_cb)
    
    if success:
        print(f"\n✓ Model loaded successfully")
        print(f"✓ Model path: {service.model_path}")
        print(f"✓ Context window: 2048 tokens")
        
        # Test Arabic summarization
        test_text = """
        الذكاء الاصطناعي هو فرع من علوم الحاسوب يهدف إلى إنشاء آلات وأنظمة قادرة على أداء مهام
        تتطلب عادة ذكاءً بشريًا. يشمل ذلك التعلم الآلي، ومعالجة اللغات الطبيعية، والرؤية الحاسوبية.
        يستخدم الذكاء الاصطناعي في العديد من المجالات مثل الطب، والتعليم، والنقل، والترفيه.
        """
        
        print("\n" + "=" * 60)
        print("Testing summarization with Arabic text")
        print("=" * 60)
        print(f"\nInput text:\n{test_text.strip()}\n")
        
        print("Generating summary...")
        result = service.generate_summary(test_text)
        
        print("\nSummary Result:")
        print("-" * 60)
        print(f"Overview: {result.get('overview', 'N/A')}")
        print(f"\nKey Points:")
        for i, point in enumerate(result.get('key_points', []), 1):
            print(f"  {i}. {point}")
        print(f"\nLanguage: {result.get('language', 'N/A')}")
        print(f"Generated at: {result.get('generated_at', 'N/A')}")
        print("-" * 60)
        
    else:
        print("\n✗ Failed to load model")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(test_model())
