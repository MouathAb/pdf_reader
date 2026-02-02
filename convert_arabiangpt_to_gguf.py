#!/usr/bin/env python3
"""
Script to convert ArabianGPT-08B-V2 from HuggingFace to GGUF format.

Requirements:
    pip install huggingface_hub torch transformers
    
You also need llama.cpp cloned and built:
    git clone https://github.com/ggerganov/llama.cpp
    cd llama.cpp
    make
"""

import os
import sys
import subprocess
from pathlib import Path
from huggingface_hub import snapshot_download

def main():
    print("=" * 60)
    print("ArabianGPT-08B-V2 to GGUF Converter")
    print("=" * 60)
    
    # Configuration
    model_name = "riotu-lab/ArabianGPT-08B-V2"
    output_dir = Path.home() / ".pdf_reader" / "models"
    temp_dir = output_dir / "temp_arabiangpt"
    llama_cpp_dir = Path.home() / "llama.cpp"  # Adjust this path
    
    # Create directories
    output_dir.mkdir(parents=True, exist_ok=True)
    temp_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"\n1. Downloading model from HuggingFace: {model_name}")
    print(f"   This may take a while (~1.6GB)...")
    
    try:
        # Download the model
        model_path = snapshot_download(
            repo_id=model_name,
            local_dir=str(temp_dir),
            local_dir_use_symlinks=False
        )
        print(f"   ✓ Model downloaded to: {temp_dir}")
    except Exception as e:
        print(f"   ✗ Error downloading model: {e}")
        return 1
    
    # Check if llama.cpp exists
    if not llama_cpp_dir.exists():
        print(f"\n2. llama.cpp not found at {llama_cpp_dir}")
        print("   Please clone and build llama.cpp:")
        print("   git clone https://github.com/ggerganov/llama.cpp")
        print("   cd llama.cpp")
        print("   mkdir build && cd build")
        print("   cmake .. && cmake --build . --config Release")
        return 1
    
    convert_script = llama_cpp_dir / "convert_hf_to_gguf.py"
    quantize_binary = llama_cpp_dir / "build" / "bin" / "llama-quantize"
    
    if not convert_script.exists():
        print(f"   ✗ convert_hf_to_gguf.py not found in {llama_cpp_dir}")
        return 1
    
    # Convert to GGUF (FP16)
    print(f"\n2. Converting to GGUF format (FP16)...")
    output_fp16 = output_dir / "arabiangpt-08b-v2-fp16.gguf"
    
    try:
        subprocess.run([
            sys.executable,
            str(convert_script),
            str(temp_dir),
            "--outfile", str(output_fp16),
            "--outtype", "f16"
        ], check=True)
        print(f"   ✓ FP16 model created: {output_fp16}")
    except subprocess.CalledProcessError as e:
        print(f"   ✗ Conversion failed: {e}")
        return 1
    
    # Quantize to Q4_K_M (recommended)
    if quantize_binary.exists():
        print(f"\n3. Quantizing to Q4_K_M (recommended size)...")
        output_q4 = output_dir / "arabiangpt-08b-v2.Q4_K_M.gguf"
        
        try:
            subprocess.run([
                str(quantize_binary),
                str(output_fp16),
                str(output_q4),
                "Q4_K_M"
            ], check=True)
            print(f"   ✓ Quantized model created: {output_q4}")
            
            # Clean up FP16 version
            print(f"\n4. Cleaning up temporary files...")
            output_fp16.unlink()
            print(f"   ✓ Removed FP16 version")
            
        except subprocess.CalledProcessError as e:
            print(f"   ✗ Quantization failed: {e}")
            print(f"   You can still use the FP16 version: {output_fp16}")
    else:
        print(f"\n3. Quantize binary not found, keeping FP16 version")
        print(f"   To quantize later, run:")
        print(f"   ./llama.cpp/quantize {output_fp16} {output_dir}/arabiangpt-08b-v2.Q4_K_M.gguf Q4_K_M")
    
    # Clean up temp directory
    print(f"\n5. Cleaning up temporary download directory...")
    import shutil
    shutil.rmtree(temp_dir)
    print(f"   ✓ Removed temporary files")
    
    print("\n" + "=" * 60)
    print("✓ Conversion complete!")
    print(f"Final model location: {output_dir}")
    print("\nYou can now add this to your model_manager.py:")
    print("""
    'arabiangpt': {
        'name': 'ArabianGPT-0.8B-V2 (نموذج أكاديمي)',
        'size': '510MB',
        'url': 'file://local',  # Already converted locally
        'filename': 'arabiangpt-08b-v2.Q4_K_M.gguf',
        'speed': '⚡⚡⚡ سريع جداً',
        'quality': '⭐⭐⭐⭐ جيد جداً للعربية',
        'description': 'نموذج أكاديمي صغير متخصص في العربية'
    }
    """)
    print("=" * 60)
    
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nConversion cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
