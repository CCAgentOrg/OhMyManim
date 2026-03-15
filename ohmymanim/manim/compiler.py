"""Manim compiler wrapper."""

import os
import subprocess
from pathlib import Path
from typing import Optional, Tuple


def compile_manim(
    script_path: str,
    class_name: str,
    quality: str = "qm",
    timeout: int = 300
) -> Tuple[Optional[str], Optional[str]]:
    """Compile a Manim script to video.
    
    Args:
        script_path: Path to Manim Python script
        class_name: Scene class name to render
        quality: Quality flag (ql, qm, qh, qk)
        timeout: Timeout in seconds
        
    Returns:
        Tuple of (video_path, error_message)
    """
    script_file = Path(script_path)
    
    if not script_file.exists():
        return None, f"Script not found: {script_path}"
    
    # Get quality flag
    quality_map = {
        "ql": "-ql",
        "qm": "-qm",
        "qh": "-qh",
        "qk": "-qk"
    }
    quality_flag = quality_map.get(quality, "-qm")
    
    # Build command
    cmd = [
        "manim",
        quality_flag,
        str(script_file),
        class_name
    ]
    
    # Check for display
    if os.environ.get("DISPLAY") is None:
        # Try xvfb
        xvfb_check = subprocess.run(
            ["which", "xvfb-run"],
            capture_output=True
        )
        if xvfb_check.returncode == 0:
            cmd = ["xvfb-run", "-a"] + cmd
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=script_file.parent
        )
        
        if result.returncode != 0:
            return None, result.stderr
        
        # Find generated video
        video_path = _find_generated_video(script_file.stem, class_name, quality)
        
        if video_path and Path(video_path).exists():
            return video_path, None
        else:
            return None, "Video file not found after compilation"
            
    except subprocess.TimeoutExpired:
        return None, f"Compilation timed out after {timeout}s"
    except Exception as e:
        return None, str(e)


def _find_generated_video(
    script_name: str,
    class_name: str,
    quality: str
) -> Optional[str]:
    """Find the generated video file.
    
    Args:
        script_name: Name of the script (without .py)
        class_name: Scene class name
        quality: Quality flag
        
    Returns:
        Path to video file or None
    """
    # Map quality to resolution
    quality_res = {
        "ql": "480p15",
        "qm": "480p15",
        "qh": "720p30",
        "qk": "1080p60"
    }
    resolution = quality_res.get(quality, "480p15")
    
    # Check common locations
    possible_paths = [
        Path("media") / "videos" / script_name / resolution / f"{class_name}.mp4",
        Path("media") / "videos" / script_name / "480p15" / f"{class_name}.mp4",
    ]
    
    for path in possible_paths:
        if path.exists():
            return str(path)
    
    # Try to find any matching file
    media_dir = Path("media")
    if media_dir.exists():
        for mp4 in media_dir.glob(f"videos/**/{class_name}.mp4"):
            return str(mp4)
    
    return None
