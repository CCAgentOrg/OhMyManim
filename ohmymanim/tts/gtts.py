"""gTTS provider implementation."""

import subprocess
from pathlib import Path
from typing import Dict, List, Optional

from .base import TTSProvider


LANGUAGE_CODES: Dict[str, str] = {
    "en": "English",
    "ta": "Tamil",
    "hi": "Hindi",
    "te": "Telugu",
    "kn": "Kannada",
    "ml": "Malayalam",
    "mr": "Marathi",
    "bn": "Bengali",
    "gu": "Gujarati",
    "pa": "Punjabi",
    "fr": "French",
    "de": "German",
    "es": "Spanish",
    "it": "Italian",
    "pt": "Portuguese",
    "ja": "Japanese",
    "ko": "Korean",
    "zh": "Chinese",
    "ru": "Russian",
    "ar": "Arabic",
}


SUPPORTED_LANGUAGES: List[str] = list(LANGUAGE_CODES.keys())


def is_language_supported(lang: str) -> bool:
    """Check if language is supported.
    
    Args:
        lang: Language code
        
    Returns:
        True if supported
    """
    return lang.lower() in SUPPORTED_LANGUAGES


def get_language_name(lang: str) -> str:
    """Get full language name from code.
    
    Args:
        lang: Language code
        
    Returns:
        Language name
    """
    return LANGUAGE_CODES.get(lang.lower(), f"Unknown ({lang})")


class GTTSProvider(TTSProvider):
    """Google Text-to-Speech provider.
    
    Uses gTTS library to generate audio from text.
    Supports multiple languages including English and Tamil.
    """
    
    MAX_CHARS = 5000  # gTTS limit
    
    def __init__(self, language: str = "en"):
        super().__init__(language)
        self._gtts = None
        self._init_gtts()
    
    def _init_gtts(self) -> None:
        """Initialize gTTS."""
        try:
            from gtts import gTTS
            self._gtts = gTTS
        except ImportError:
            self._gtts = None
    
    def generate(self, text: str, output_path: str, language: Optional[str] = None) -> Path:
        """Generate audio from text using gTTS.
        
        Args:
            text: Text to convert
            output_path: Output file path
            language: Language code (overrides default)
            
        Returns:
            Path to generated audio
        """
        if not self._gtts:
            raise RuntimeError("gTTS not available. Install with: pip install gtts")
        
        lang = language or self.language
        
        # Ensure output directory exists
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Handle long text
        if len(text) > self.MAX_CHARS:
            text = text[:self.MAX_CHARS]
        
        # Generate audio
        tts = self._gtts(text=text, lang=lang)
        tts.save(output_path)
        
        return Path(output_path)
    
    def get_duration(self, audio_path: str) -> float:
        """Get audio duration using ffprobe.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Duration in seconds
        """
        return get_audio_duration(audio_path)


def get_audio_duration(audio_path: str) -> float:
    """Get audio duration using ffprobe.
    
    Args:
        audio_path: Path to audio file
        
    Returns:
        Duration in seconds
    """
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        audio_path
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0 and result.stdout.strip():
            return float(result.stdout.strip())
        
    except Exception:
        pass
    
    # Default fallback
    return 30.0
