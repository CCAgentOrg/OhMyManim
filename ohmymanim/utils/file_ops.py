"""File operations utilities."""

import json
import shutil
from pathlib import Path
from typing import Any, Dict, Optional


def ensure_dir(path: str) -> Path:
    """Ensure directory exists, create if needed.
    
    Args:
        path: Directory path
        
    Returns:
        Path object
    """
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def read_json(path: str) -> Optional[Dict[str, Any]]:
    """Read JSON file.
    
    Args:
        path: JSON file path
        
    Returns:
        Parsed JSON or None if failed
    """
    try:
        with open(path, 'r') as f:
            return json.load(f)
    except Exception:
        return None


def write_json(path: str, data: Dict[str, Any], indent: int = 2) -> bool:
    """Write JSON file.
    
    Args:
        path: Output path
        data: Data to serialize
        indent: JSON indentation
        
    Returns:
        True if successful
    """
    try:
        ensure_dir(str(Path(path).parent))
        with open(path, 'w') as f:
            json.dump(data, f, indent=indent)
        return True
    except Exception:
        return False


def read_text(path: str) -> Optional[str]:
    """Read text file.
    
    Args:
        path: File path
        
    Returns:
        File contents or None if failed
    """
    try:
        with open(path, 'r') as f:
            return f.read()
    except Exception:
        return None


def write_text(path: str, content: str) -> bool:
    """Write text file.
    
    Args:
        path: Output path
        content: Text content
        
    Returns:
        True if successful
    """
    try:
        ensure_dir(str(Path(path).parent))
        with open(path, 'w') as f:
            f.write(content)
        return True
    except Exception:
        return False


def read_template(path: str, **kwargs: Any) -> Optional[str]:
    """Read and format a template file.
    
    Args:
        path: Template file path
        **kwargs: Format variables
        
    Returns:
        Formatted content or None if failed
    """
    content = read_text(path)
    if content is None:
        return None
    try:
        return content.format(**kwargs)
    except KeyError as e:
        print(f"Template variable missing: {e}")
        return None


def copy_file(src: str, dst: str) -> bool:
    """Copy file.
    
    Args:
        src: Source path
        dst: Destination path
        
    Returns:
        True if successful
    """
    try:
        ensure_dir(str(Path(dst).parent))
        shutil.copy2(src, dst)
        return True
    except Exception:
        return False


def move_file(src: str, dst: str) -> bool:
    """Move file.
    
    Args:
        src: Source path
        dst: Destination path
        
    Returns:
        True if successful
    """
    try:
        ensure_dir(str(Path(dst).parent))
        shutil.move(src, dst)
        return True
    except Exception:
        return False


def delete_file(path: str) -> bool:
    """Delete file.
    
    Args:
        path: File path
        
    Returns:
        True if successful
    """
    try:
        Path(path).unlink()
        return True
    except Exception:
        return False


def file_exists(path: str) -> bool:
    """Check if file exists.
    
    Args:
        path: File path
        
    Returns:
        True if exists
    """
    return Path(path).exists()


def get_file_size(path: str) -> int:
    """Get file size in bytes.
    
    Args:
        path: File path
        
    Returns:
        File size or 0 if failed
    """
    try:
        return Path(path).stat().st_size
    except Exception:
        return 0
