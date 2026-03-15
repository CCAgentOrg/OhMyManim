"""Configuration management for OhMyManim."""

import os
from pathlib import Path
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class LLMConfig(BaseModel):
    """LLM provider configuration."""
    
    provider: str = Field(default="openai", description="LLM provider (openai, anthropic, ollama)")
    model: Optional[str] = Field(default=None, description="Model to use")
    temperature: float = Field(default=0.7, description="Sampling temperature")
    max_tokens: Optional[int] = Field(default=None, description="Max tokens to generate")
    
    # OpenAI-specific
    openai_api_key: Optional[str] = Field(default=None, description="OpenAI API key")
    openai_model: str = Field(default="gpt-4o", description="OpenAI model")
    openai_base_url: Optional[str] = Field(default=None, description="Custom OpenAI endpoint")
    
    # Anthropic-specific
    claude_api_key: Optional[str] = Field(default=None, description="Anthropic API key")
    claude_model: str = Field(default="claude-3-5-sonnet-20241022", description="Claude model")
    
    # Ollama-specific
    ollama_base_url: str = Field(default="http://localhost:11434", description="Ollama server URL")
    ollama_model: str = Field(default="llama3.1", description="Ollama model")


class TTSConfig(BaseModel):
    """TTS configuration."""
    
    provider: str = Field(default="gtts", description="TTS provider (gtts)")
    language: str = Field(default="en", description="Language code (en, ta)")


class ServerConfig(BaseModel):
    """Server configuration."""
    
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8080, description="Server port")
    api_version: str = Field(default="v1", description="API version")


class VideoConfig(BaseModel):
    """Video generation configuration."""
    
    duration_seconds: int = Field(default=60, description="Video duration in seconds")
    scene_duration_min: int = Field(default=30, description="Minimum scene duration")
    scene_duration_max: int = Field(default=45, description="Maximum scene duration")
    resolution: str = Field(default="480p15", description="Video resolution")
    codec: str = Field(default="libx264", description="Video codec")
    audio_codec: str = Field(default="aac", description="Audio codec")
    audio_sample_rate: int = Field(default=44100, description="Audio sample rate")


class REPLConfig(BaseModel):
    """REPL configuration for Manim error fixing."""
    
    max_attempts: int = Field(default=5, description="Maximum REPL fix attempts")
    auto_fix: bool = Field(default=True, description="Automatically attempt fixes")
    checkpoint_interval: int = Field(default=2, description="Checkpoint every N attempts")


class OutputConfig(BaseModel):
    """Output configuration."""
    
    directory: Path = Field(default=Path("ManimVideos"), description="Output directory")
    keep_intermediate: bool = Field(default=False, description="Keep intermediate files")


class Config(BaseModel):
    """Main configuration for OhMyManim."""
    
    llm: LLMConfig = Field(default_factory=LLMConfig)
    tts: TTSConfig = Field(default_factory=TTSConfig)
    server: ServerConfig = Field(default_factory=ServerConfig)
    video: VideoConfig = Field(default_factory=VideoConfig)
    repl: REPLConfig = Field(default_factory=REPLConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)


def load_config(env_file: Optional[str] = None) -> Config:
    """Load configuration from environment variables.
    
    Args:
        env_file: Optional path to .env file
    
    Returns:
        Config instance
    """
    # Load .env file if provided
    if env_file:
        from dotenv import load_dotenv
        load_dotenv(env_file)
    else:
        from dotenv import load_dotenv
        # Try to load from current directory or parent
        for path in [".env", "../.env", "../../.env"]:
            if Path(path).exists():
                load_dotenv(path)
                break
    
    # Build config from environment
    llm_config = LLMConfig(
        provider=os.getenv("LLM_PROVIDER", "openai"),
        model=os.getenv("LLM_MODEL"),
        temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
        max_tokens=int(os.getenv("LLM_MAX_TOKENS", "0")) or None,
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        openai_base_url=os.getenv("OPENAI_BASE_URL"),
        claude_api_key=os.getenv("CLAUDE_API_KEY"),
        claude_model=os.getenv("CLAUDE_MODEL", "claude-3-5-sonnet-20241022"),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3.1"),
    )
    
    tts_config = TTSConfig(
        provider=os.getenv("TTS_PROVIDER", "gtts"),
        language=os.getenv("TTS_LANGUAGE", "en"),
    )
    
    server_config = ServerConfig(
        host=os.getenv("SERVER_HOST", "0.0.0.0"),
        port=int(os.getenv("SERVER_PORT", "8080")),
        api_version=os.getenv("API_VERSION", "v1"),
    )
    
    video_config = VideoConfig(
        duration_seconds=int(os.getenv("VIDEO_DURATION_SECONDS", "60")),
        scene_duration_min=int(os.getenv("SCENE_DURATION_MIN_SECONDS", "30")),
        scene_duration_max=int(os.getenv("SCENE_DURATION_MAX_SECONDS", "45")),
        resolution=os.getenv("VIDEO_RESOLUTION", "480p15"),
        codec=os.getenv("VIDEO_CODEC", "libx264"),
        audio_codec=os.getenv("AUDIO_CODEC", "aac"),
        audio_sample_rate=int(os.getenv("AUDIO_SAMPLE_RATE", "44100")),
    )
    
    output_config = OutputConfig(
        directory=Path(os.getenv("OUTPUT_DIR", "ManimVideos")),
        keep_intermediate=os.getenv("KEEP_INTERMEDIATE", "false").lower() == "true",
    )
    
    repl_config = REPLConfig(
        max_attempts=int(os.getenv("REPL_MAX_ATTEMPTS", "5")),
        auto_fix=os.getenv("REPL_AUTO_FIX", "true").lower() == "true",
        checkpoint_interval=int(os.getenv("REPL_CHECKPOINT_INTERVAL", "2")),
    )
    
    return Config(
        llm=llm_config,
        tts=tts_config,
        server=server_config,
        video=video_config,
        repl=repl_config,
        output=output_config,
    )


# Global config instance
_config: Optional[Config] = None


def get_config() -> Config:
    """Get the global configuration instance.
    
    Returns:
        Config instance (creates if not exists)
    """
    global _config
    if _config is None:
        _config = load_config()
    return _config


def set_config(config: Config) -> None:
    """Set the global configuration instance.
    
    Args:
        config: Config instance to set
    """
    global _config
    _config = config


def reset_config() -> None:
    """Reset the global configuration."""
    global _config
    _config = None
