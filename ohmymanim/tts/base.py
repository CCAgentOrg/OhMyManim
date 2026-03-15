"""TTS base provider."""

from abc import ABC, abstractmethod
from pathlib import Path


class TTSProvider(ABC):
    """Abstract base class for TTS providers."""
    
    def __init__(self, language: str = "en"):
        self.language = language
    
    @abstractmethod
    def generate(self, text: str, output_path: str, language: str = None) -> Path:
        """Generate audio from text.
        
        Args:
            text: Text to convert to speech
            output_path: Output file path
            language: Language code (overrides default)
            
        Returns:
            Path to generated audio file
        """
        pass
    
    @abstractmethod
    def get_duration(self, audio_path: str) -> float:
        """Get audio duration in seconds.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Duration in seconds
        """
        pass
