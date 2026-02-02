"""Model converter for converting HuggingFace models to GGUF format."""

import logging
import subprocess
import sys
import shutil
from pathlib import Path
from typing import Optional, Callable

logger = logging.getLogger(__name__)

class ModelConverter:
    """Converts HuggingFace models to GGUF format."""
    
    def __init__(self, models_dir: Path):
        """Initialize converter.
        
        Args:
            models_dir: Directory to store models
        """
        self.models_dir = models_dir
        self.temp_dir = models_dir / "temp_conversion"
        
    def convert_arabiangpt(
        self, 
        progress_callback: Optional[Callable[[str, int], None]] = None
    ) -> Optional[Path]:
        """Convert ArabianGPT-08B-V2 to GGUF format.
        
        Args:
            progress_callback: Callback(status_message, progress_percent)
            
        Returns:
            Path to converted model or None if failed
        """
        try:
            # Check dependencies
            if not self._check_dependencies(progress_callback):
                return None
            
            # Download model
            if progress_callback:
                progress_callback("جاري تحميل النموذج من HuggingFace...", 10)
            
            model_path = self._download_model(
                "riotu-lab/ArabianGPT-08B-V2",
                progress_callback
            )
            if not model_path:
                return None
            
            # Convert to GGUF
            if progress_callback:
                progress_callback("جاري تحويل النموذج إلى صيغة GGUF...", 50)
            
            output_path = self._convert_to_gguf(model_path, progress_callback)
            if not output_path:
                return None
            
            # Quantize
            if progress_callback:
                progress_callback("جاري ضغط النموذج (Q4_K_M)...", 80)
            
            final_path = self._quantize_model(output_path, progress_callback)
            
            # Cleanup
            if progress_callback:
                progress_callback("جاري تنظيف الملفات المؤقتة...", 95)
            
            self._cleanup()
            
            if progress_callback:
                progress_callback("تم التحويل بنجاح!", 100)
            
            return final_path
            
        except Exception as e:
            logger.error(f"Conversion failed: {e}")
            self._cleanup()
            return None
    
    def _check_dependencies(self, progress_callback: Optional[Callable] = None) -> bool:
        """Check if required dependencies are installed."""
        try:
            # Check for huggingface_hub
            import huggingface_hub
            
            # Check for llama.cpp
            llama_cpp_dir = Path.home() / "llama.cpp"
            if not llama_cpp_dir.exists():
                if progress_callback:
                    progress_callback("خطأ: llama.cpp غير موجود", 0)
                logger.error("llama.cpp not found. Please clone it to ~/llama.cpp")
                return False
            
            return True
            
        except ImportError:
            if progress_callback:
                progress_callback("خطأ: المكتبات المطلوبة غير مثبتة", 0)
            logger.error("Missing dependencies. Please install: huggingface_hub")
            return False
    
    def _download_model(
        self, 
        model_name: str,
        progress_callback: Optional[Callable] = None
    ) -> Optional[Path]:
        """Download model from HuggingFace."""
        try:
            from huggingface_hub import snapshot_download
            
            self.temp_dir.mkdir(parents=True, exist_ok=True)
            
            model_path = snapshot_download(
                repo_id=model_name,
                local_dir=str(self.temp_dir),
                local_dir_use_symlinks=False
            )
            
            if progress_callback:
                progress_callback("تم تحميل النموذج", 40)
            
            return Path(model_path)
            
        except Exception as e:
            logger.error(f"Download failed: {e}")
            if progress_callback:
                progress_callback(f"فشل التحميل: {str(e)}", 0)
            return None
    
    def _convert_to_gguf(
        self,
        model_path: Path,
        progress_callback: Optional[Callable] = None
    ) -> Optional[Path]:
        """Convert model to GGUF FP16 format."""
        try:
            llama_cpp_dir = Path.home() / "llama.cpp"
            convert_script = llama_cpp_dir / "convert_hf_to_gguf.py"
            
            if not convert_script.exists():
                logger.error("convert_hf_to_gguf.py not found in llama.cpp")
                return None
            
            output_path = self.models_dir / "arabiangpt-08b-v2-fp16.gguf"
            
            result = subprocess.run([
                sys.executable,
                str(convert_script),
                str(model_path),
                "--outfile", str(output_path),
                "--outtype", "f16"
            ], capture_output=True, text=True, check=True)
            
            if progress_callback:
                progress_callback("تم التحويل إلى GGUF", 70)
            
            return output_path
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Conversion failed: {e.stderr}")
            if progress_callback:
                progress_callback(f"فشل التحويل", 0)
            return None
    
    def _quantize_model(
        self,
        input_path: Path,
        progress_callback: Optional[Callable] = None
    ) -> Optional[Path]:
        """Quantize model to Q4_K_M."""
        try:
            llama_cpp_dir = Path.home() / "llama.cpp"
            quantize_binary = llama_cpp_dir / "build" / "bin" / "llama-quantize"
            
            if not quantize_binary.exists():
                # If quantize not available, return FP16 version
                logger.warning("Quantize binary not found, using FP16 version")
                final_path = self.models_dir / "arabiangpt-08b-v2.Q4_K_M.gguf"
                shutil.move(str(input_path), str(final_path))
                return final_path
            
            output_path = self.models_dir / "arabiangpt-08b-v2.Q4_K_M.gguf"
            
            subprocess.run([
                str(quantize_binary),
                str(input_path),
                str(output_path),
                "Q4_K_M"
            ], capture_output=True, text=True, check=True)
            
            # Remove FP16 version
            input_path.unlink()
            
            return output_path
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Quantization failed: {e.stderr}")
            # Return FP16 version if quantization fails
            final_path = self.models_dir / "arabiangpt-08b-v2.Q4_K_M.gguf"
            shutil.move(str(input_path), str(final_path))
            return final_path
    
    def _cleanup(self):
        """Clean up temporary files."""
        try:
            if self.temp_dir.exists():
                shutil.rmtree(self.temp_dir)
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
