"""TTS module - Text-to-Speech providers."""

from .base import TTSProvider
from .gtts import GTTSProvider

__all__ = ["TTSProvider", "GTTSProvider"]
