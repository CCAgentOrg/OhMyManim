"""Constants for OhMyManim."""

from typing import Dict, Tuple


# =============================================================================
# COLOR SCHEMES
# =============================================================================

class Colors:
    """Color definitions for Manim videos."""
    
    # Basic colors (always available)
    WHITE = "#FFFFFF"
    BLACK = "#000000"
    RED = "#FF0000"
    GREEN = "#00FF00"
    BLUE = "#0000FF"
    YELLOW = "#FFFF00"
    PURPLE = "#800080"
    ORANGE = "#FFA500"
    PINK = "#FFC0CB"
    GRAY = "#808080"
    
    # DPI Watch branding colors
    DPI_BLUE = "#1E3A8A"
    DPI_TEAL = "#0D9488"
    DPI_ORANGE = "#F97316"
    DPI_GOLD = "#F59E0B"
    DPI_BG = "#0F172A"
    
    # Chennai/MTC theme colors
    MTC_BLUE = "#0066CC"
    MTC_GREEN = "#00AA55"
    MTC_ORANGE = "#FF6600"
    
    # Default color palette for videos
    DEFAULT_BG = "#1a1a2e"
    DEFAULT_TEXT = "#FFFFFF"
    DEFAULT_ACCENT = "#4a90d9"


# Color scheme presets
COLOR_SCHEMES: Dict[str, Dict[str, str]] = {
    "default": {
        "background": Colors.DEFAULT_BG,
        "text": Colors.DEFAULT_TEXT,
        "accent": Colors.DEFAULT_ACCENT,
    },
    "dpi": {
        "background": Colors.DPI_BG,
        "text": Colors.WHITE,
        "accent": Colors.DPI_TEAL,
        "gold": Colors.DPI_GOLD,
    },
    "chennai": {
        "background": Colors.MTC_BLUE,
        "text": Colors.WHITE,
        "accent": Colors.MTC_ORANGE,
        "secondary": Colors.MTC_GREEN,
    },
    "minimal": {
        "background": Colors.BLACK,
        "text": Colors.WHITE,
        "accent": Colors.GRAY,
    },
}


# =============================================================================
# ANTI-OVERLAPPING RULES
# =============================================================================

class AntiOverlapRules:
    """Rules to prevent overlapping elements in Manim scenes."""
    
    # Buffer distances
    EDGE_BUFFER_SMALL = 0.5
    EDGE_BUFFER_MEDIUM = 0.75
    EDGE_BUFFER_LARGE = 1.0
    
    # Text width limits
    MAX_TEXT_WIDTH = 11  # For Paragraph
    MAX_SHORT_TEXT_WIDTH = 20  # For Text
    
    # Font sizes
    FONT_SIZE_TITLE = 48
    FONT_SIZE_SUBTITLE = 36
    FONT_SIZE_BODY = 24
    FONT_SIZE_SMALL = 18
    
    # Animation timing
    DEFAULT_RUN_TIME = 1.0
    DEFAULT_WAIT_TIME = 1.0
    MIN_WAIT_TIME = 0.5
    
    @staticmethod
    def get_text_placement_rules() -> Dict[str, str]:
        """Get text placement rules for prompts."""
        return {
            "use_edge": "Use .to_edge(UP/DOWN/LEFT/RIGHT) with buffer",
            "fade_out_first": "Always FadeOut previous elements before showing new ones",
            "max_elements": "Keep maximum 2-3 text elements on screen",
            "position_different": "Position different elements in different places",
            "clear_scene": "Use self.clear() when needed to clear all elements",
        }
    
    @staticmethod
    def get_width_rules() -> Dict[str, str]:
        """Get text width rules for prompts."""
        return {
            "long_text": "Use Paragraph() with width=11 for text > 80 chars",
            "short_text": "Use Text() with font_size=24-48 for short text",
            "font_size": "font_size=24-36 for long text, 40-48 for titles",
        }


# =============================================================================
# VIDEO SPECIFICATIONS
# =============================================================================

class VideoSpecs:
    """Video specifications and defaults."""
    
    # Duration
    DEFAULT_DURATION = 60  # seconds
    MIN_DURATION = 30
    MAX_DURATION = 300  # 5 minutes
    
    # Scene timing
    DEFAULT_SCENE_DURATION = 30  # seconds
    MIN_SCENE_DURATION = 15
    MAX_SCENE_DURATION = 60
    
    # Word count
    WORDS_PER_MINUTE = 150
    WORDS_PER_SCENE_MIN = 50
    WORDS_PER_SCENE_MAX = 75
    
    # Resolution presets
    RESOLUTIONS: Dict[str, Tuple[int, int, int]] = {
        "480p15": (854, 480, 15),   # width, height, fps
        "480p30": (854, 480, 30),
        "720p30": (1280, 720, 30),
        "720p60": (1280, 720, 60),
        "1080p30": (1920, 1080, 30),
        "1080p60": (1920, 1080, 60),
    }
    
    DEFAULT_RESOLUTION = "480p15"
    
    # Quality flags for Manim
    QUALITY_FLAGS: Dict[str, str] = {
        "ql": "-ql",  # Low quality (fast)
        "qm": "-qm",  # Medium quality
        "qh": "-qh",  # High quality
        "qk": "-qk",  # 4K quality
    }
    
    DEFAULT_QUALITY = "qm"


# =============================================================================
# AUDIO SPECIFICATIONS
# =============================================================================

class AudioSpecs:
    """Audio specifications."""
    
    DEFAULT_SAMPLE_RATE = 44100
    ALTERNATIVE_SAMPLE_RATE = 48000
    
    DEFAULT_BITRATE = "128k"
    HIGH_QUALITY_BITRATE = "192k"
    
    # gTTS language codes
    SUPPORTED_LANGUAGES: Dict[str, str] = {
        "en": "English",
        "ta": "Tamil",
        "hi": "Hindi",
        "te": "Telugu",
        "ml": "Malayalam",
        "kn": "Kannada",
        "gu": "Gujarati",
        "mr": "Marathi",
        "bn": "Bengali",
    }
    
    DEFAULT_LANGUAGE = "en"


# =============================================================================
# PROMPT TEMPLATES
# =============================================================================

SYSTEM_PROMPTS: Dict[str, str] = {
    "research": """You are an expert researcher. Your task is to gather key information about a topic for creating an educational video.
    
    Provide:
    - Key concepts and definitions
    - Important facts and statistics
    - Timeline or chronological information
    - Visual elements that could be animated
    - A compelling narrative hook
    
    Write in a clear, engaging style suitable for an educational video.""",
    
    "script": """You are a video script writer. Create an engaging educational script broken into scenes.
    
    Requirements:
    - Each scene should be 30-45 seconds
    - Narration should be conversational and informative
    - Include visual descriptions for each scene
    - Match the language of the topic
    
    Output as JSON with this structure:
    {
        "topic": "...",
        "scenes": [
            {
                "name": "Scene title",
                "start": 0,
                "end": 30,
                "narration": "...",
                "visual": "..."
            }
        ]
    }""",
    
    "manim_code": """You are an expert in Manim Community Edition. Generate Python code for animations.
    
    CRITICAL RULES:
    1. Use Scene (not MovingCameraScene or ThreeDScene)
    2. NEVER use self.camera.frame
    3. Use basic colors: WHITE, BLACK, RED, GREEN, BLUE, YELLOW, PURPLE, ORANGE, PINK, GRAY
    4. NEVER use color variants like RED_A, ORANGE_D
    5. ALWAYS FadeOut previous elements before showing new ones
    6. Position elements in different places to avoid overlap
    7. For long text (>80 chars), use Paragraph() with width=11
    8. For short text, use Text() with font_size=24-48
    
    Output as JSON:
    {
        "content": "Python code here",
        "class_name": "SceneName"
    }""",
    
    "manim_fix": """You are a Manim debugging expert. Fix the error in the code.
    
    ERROR: {error}
    
    CODE:
    {code}
    
    Apply the same rules as before:
    - Use Scene class
    - Use basic colors only
    - FadeOut before showing new elements
    - Avoid overlapping
    
    Output as JSON:
    {
        "content": "fixed code",
        "class_name": "SceneName",
        "fix_explanation": "what was fixed"
    }""",
}


# =============================================================================
# FILE NAMING
# =============================================================================

class FileNaming:
    """File naming conventions."""
    
    OUTPUT_DIR = "ManimVideos"
    
    RESEARCH_FILE = "research.md"
    SCENES_FILE = "scenes.md"
    NARRATION_TXT = "narration.txt"
    NARRATION_MP3 = "narration.mp3"
    VIDEO_PY = "video.py"
    FINAL_MP4 = "final.mp4"
    
    # Intermediate files
    AUDIO_DIR = "audio_fragments"
    SCENES_DIR = "scenes"
    VIDEO_SILENT = "video_silent.mp4"


# =============================================================================
# ERROR MESSAGES
# =============================================================================

ERROR_MESSAGES = {
    "no_api_key": "API key not found. Please set {provider}_API_KEY environment variable.",
    "provider_unavailable": "Provider {provider} is not available. Please check your configuration.",
    "llm_failure": "LLM request failed after {attempts} attempts: {error}",
    "manim_compile_error": "Manim compilation failed: {error}",
    "ffmpeg_error": "FFmpeg error: {error}",
    "file_not_found": "File not found: {path}",
    "invalid_duration": "Invalid duration: {duration}. Must be between {min} and {max} seconds.",
}


# =============================================================================
# VERSION INFO
# =============================================================================

VERSION = "0.1.0"
APP_NAME = "OhMyManim"
DESCRIPTION = "AI-powered video generation from topics using Manim"
