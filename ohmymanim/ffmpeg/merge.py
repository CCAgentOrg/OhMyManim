"""FFmpeg merge utilities - combine video and audio."""

import subprocess
from pathlib import Path
from typing import Optional


def merge_video_audio(
    video_path: str,
    audio_path: str,
    output_path: str,
    audio_volume: float = 1.0,
    video_codec: str = "copy",
    audio_codec: str = "aac"
) -> bool:
    """Merge video and audio into a single file.
    
    Args:
        video_path: Path to video file
        audio_path: Path to audio file
        output_path: Path to output file
        audio_volume: Audio volume multiplier (default 1.0)
        video_codec: Video codec (default 'copy' for no re-encoding)
        audio_codec: Audio codec (default 'aac')
        
    Returns:
        True if successful
    """
    if not Path(video_path).exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")
    
    if not Path(audio_path).exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    
    # Build ffmpeg command
    cmd = [
        'ffmpeg',
        '-y',  # Overwrite output
        '-i', str(video_path),
        '-i', str(audio_path),
    ]
    
    # Add volume filter if not 1.0
    if audio_volume != 1.0:
        cmd.extend(['-filter:a', f'volume={audio_volume}'])
    
    # Video codec
    cmd.extend(['-c:v', video_codec])
    
    # Audio codec
    cmd.extend(['-c:a', audio_codec])
    
    # Use shortest duration (stop when either ends)
    cmd.extend(['-shortest'])
    
    # Output path
    cmd.append(output_path)
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300  # 5 minutes for large files
        )
        
        if result.returncode != 0:
            print(f"FFmpeg error: {result.stderr}")
            return False
        
        return Path(output_path).exists()
        
    except subprocess.TimeoutExpired:
        print("FFmpeg command timed out")
        return False
    except Exception as e:
        print(f"Error merging video and audio: {e}")
        return False


def get_duration(file_path: str) -> Optional[float]:
    """Get duration of a media file in seconds.
    
    Args:
        file_path: Path to video or audio file
        
    Returns:
        Duration in seconds, or None if failed
    """
    if not Path(file_path).exists():
        return None
    
    cmd = [
        'ffprobe',
        '-v', 'error',
        '-show_entries', 'format=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1',
        str(file_path)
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
        return None
        
    except Exception:
        return None


def verify_duration_match(
    video_path: str,
    audio_path: str,
    tolerance: float = 2.0
) -> bool:
    """Verify video and audio durations are within tolerance.
    
    Args:
        video_path: Path to video file
        audio_path: Path to audio file
        tolerance: Maximum allowed difference in seconds
        
    Returns:
        True if durations match within tolerance
    """
    video_duration = get_duration(video_path)
    audio_duration = get_duration(audio_path)
    
    if video_duration is None or audio_duration is None:
        return False
    
    diff = abs(video_duration - audio_duration)
    return diff <= tolerance
