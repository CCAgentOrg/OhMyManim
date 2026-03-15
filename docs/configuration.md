# OhMyManim Configuration

## Environment Variables

### LLM Providers

#### Nvidia (Primary - KILO_API_KEY detected)
```bash
export KILO_API_KEY="eyJhbGciOiJIUzI1NiIs..."  # Required
export NVIDIA_MODEL="meta/llama-3.1-405b-instruct"  # Optional
export NVIDIA_BASE_URL="https://api.kilo.run/v1"  # Optional
```

#### OpenAI
```bash
export OPENAI_API_KEY="sk-..."  # Required
export OPENAI_MODEL="gpt-4"  # Optional
export OPENAI_BASE_URL="https://api.openai.com/v1"  # Optional
```

#### Anthropic Claude
```bash
export CLAUDE_API_KEY="sk-ant-..."  # Required
export CLAUDE_MODEL="claude-3-sonnet-20240229"  # Optional
```

#### Ollama (Local)
```bash
export OLLAMA_BASE_URL="http://localhost:11434"  # Required
export OLLAMA_MODEL="llama3.1:8b"  # Optional
```

### TTS Configuration
```bash
export TTS_PROVIDER="gtts"  # Only option currently
export TTS_LANGUAGE="en"  # en or ta
```

### Video Settings
```bash
export VIDEO_DURATION="120"  # Default duration in seconds
export VIDEO_QUALITY="480p15"  # Manim quality
export VIDEO_RESOLUTION="libx264"  # FFmpeg codec
export VIDEO_OUTPUT_DIR="ManimVideos"  # Output directory
```

### Server Configuration
```bash
export OHMYMANIM_SERVER_URL="http://localhost:8000"  # Server URL
export OHMYMANIM_API_TOKEN="your-secret"  # For authenticated mode
export OHMYMANIM_WORKERS="4"  # Number of parallel workers
```

## Configuration File

Create `.env` file in project root:

```bash
# Nvidia Provider (Recommended - BYOLLM)
KILO_API_KEY=eyJhbGciOiJIUzI1NiIs...
NVIDIA_MODEL=meta/llama-3.1-405b-instruct

# OR OpenAI
# OPENAI_API_KEY=sk-...
# OPENAI_MODEL=gpt-4

# OR Anthropic
# CLAUDE_API_KEY=sk-ant-...
# CLAUDE_MODEL=claude-3-sonnet-20240229

# TTS Settings
TTS_LANGUAGE=en

# Video Settings
VIDEO_DURATION=120
VIDEO_QUALITY=480p15
VIDEO_OUTPUT_DIR=ManimVideos

# Server
OHMYMANIM_SERVER_URL=http://localhost:8000
```

## Provider Priority

OhMyManim auto-detects providers in this priority order:

1. **Nvidia** - If `KILO_API_KEY` is set
2. **OpenAI** - If `OPENAI_API_KEY` is set
3. **Anthropic** - If `CLAUDE_API_KEY` is set
4. **Ollama** - If `OLLAMA_BASE_URL` is set

Override with explicit provider:
```bash
ohmymanim create "Topic" --provider nvidia
ohmymanim create "Topic" --provider openai
```

## BYOLLM (Bring Your Own LLM)

OhMyManim supports BYOLLM pattern for maximum flexibility:

```python
from ohmymanim.llm.factory import get_provider

# Use configured provider
provider = get_provider()  # Auto-detects

# Use specific provider
provider = get_provider("nvidia")

# Use with custom config
provider = get_provider("nvidia", {
    "KILO_API_KEY": "your-token",
    "NVIDIA_MODEL": "custom-model"
})
```

## Verifying Configuration

```bash
# Check all providers
ohmymanim providers

# Check current config
ohmymanim config

# Test provider
python -c "
from ohmymanim.llm.factory import get_provider
provider = get_provider()
print(f'Using: {provider.provider_name}')
print(f'Model: {provider.get_default_model()}')
"
```
