"""FFmpeg concatenation utilities."""

import subprocess
import tempfile
from pathlib import Path
from typing import List


def concatenate_videos(video_paths: List[str], output_path: str) -> bool:
    """Concatenate multiple video files into one.
    
    Args:
        video_paths: List of video file paths
        output_path: Output file path
        
    Returns:
        True if successful
    """
    if not video_paths:
        return False
    
    if len(video_paths) == 1:
        # Just copy
        import shutil
        shutil.copy2(video_paths[0], output_path)
        return True
    
    # Create list file for ffmpeg
    list_file = tempfile.NamedTemporaryFile(
        mode='w',
        suffix='.txt',
        delete=False
    )
    
    try:
        for video_path in video_paths:
            if Path(video_path).exists():
                list_file.write(f"file '{Path(video_path).resolve()}'\n")
        
        list_file.close()
        
        # Run ffmpeg
        cmd = [
            'ffmpeg',
            '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', list_file.name,
            '-c', 'copy',
            output_path
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120
        )
        
        return result.returncode == 0
        
    except Exception:
        return False
    finally:
        try:
            Path(list_file.name).unlink()
        except Exception:
            pass


def concatenate_audio(audio_paths: List[str], output_path: str) -> bool:
    """Concatenate multiple audio files into one.
    
    Args:
        audio_paths: List of audio file paths
        output_path: Output file path
        
    Returns:
        True if successful
    """
    if not audio_paths:
        return False
    
    if len(audio_paths) == 1:
        # Just copy
        import shutil
        shutil.copy2(audio_paths[0], output_path)
        return True
    
    # Create list file for ffmpeg
    list_file = tempfile.NamedTemporaryFile(
        mode='w',
        suffix='.txt',
        delete=False
    )
    
    try:
        for audio_path in audio_paths:
            if Path(audio_path).exists():
                list_file.write(f"file '{Path(audio_path).resolve()}'\n")
        
        list_file.close()
        
        # Run ffmpeg
        cmd = [
            'ffmpeg',
            '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', list_file.name,
            '-c', 'copy',
            output_path
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        return result.returncode == 0
        
    except Exception:
        return False
    finally:
        try:
            Path(list_file.name).unlink()
        except Exception:
            pass
