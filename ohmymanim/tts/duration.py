"""Duration extraction utilities."""

import subprocess
from pathlib import Path
from typing import Optional


def get_duration(file_path: str) -> float:
    """Get media duration using ffprobe.
    
    Args:
        file_path: Path to audio or video file
        
    Returns:
        Duration in seconds
    """
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        file_path
    ]
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0 and result.stdout.strip():
            return float(result.stdout.strip())
            
    except Exception:
        pass
    
    return 0.0


def get_video_duration(video_path: str) -> float:
    """Get video duration.
    
    Args:
        video_path: Path to video file
        
    Returns:
        Duration in seconds
    """
    return get_duration(video_path)


def get_audio_duration(audio_path: str) -> float:
    """Get audio duration.
    
    Args:
        audio_path: Path to audio file
        
    Returns:
        Duration in seconds
    """
    return get_duration(audio_path)
