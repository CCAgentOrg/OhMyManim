# OhMyManim

AI-powered video generation from topics using Manim.

## Installation

```bash
pip install -e .
```

## Quick Start

```bash
# Check providers
ohmymanim providers

# Show configuration
ohmymanim config

# Create a video
ohmymanim create "Your Topic Here"
```

## Configuration

Copy `.env.example` to `.env` and configure your LLM provider:

```bash
# OpenAI
OPENAI_API_KEY=sk-...

# Or Anthropic
CLAUDE_API_KEY=sk-ant-...

# Or Ollama (local)
# (No API key needed)
```

## CLI Commands

### Video Creation

```bash
# Basic video creation
ohmymanim create "Photosynthesis" --watch

# With custom duration
ohmymanim create "Quantum Mechanics" --duration 120

# Tamil language
ohmymanim create "தமிழ் வீடியோ" --language ta

# Auto-approve checkpoints
ohmymanim create "Machine Learning" --auto-approve

# Use specific LLM provider
ohmymanim create "AI" --provider anthropic

# Watch job progress
ohmymanim watch <job-id>
```

### Job Management

```bash
# List all jobs
ohmymanim list

# Get job status
ohmymanim status <job-id>

# Approve checkpoint
ohmymanim approve <job-id>

# Reject checkpoint with feedback
ohmymanim approve <job-id> --reject --feedback "Needs more detail"

# Cancel running job
ohmymanim cancel <job-id>

# Delete job
ohmymanim delete <job-id>

# Download completed video
ohmymanim download <job-id> --output video.mp4
```

### Batch Processing

```bash
# Create batch from JSON
ohmymanim batch topics.json

# Create batch from CSV
ohmymanim batch topics.csv --wait

# Create batch from text file (one topic per line)
ohmymanim batch topics.txt --concurrent 5
```

### Server Mode

```bash
# Start server
ohmymanim server

# Server on custom port
ohmymanim server --port 8080

# With auto-reload
ohmymanim server --reload
```

## Environment Variables

```bash
# LLM Provider
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o

# Or Anthropic
CLAUDE_API_KEY=sk-ant-...
CLAUDE_MODEL=claude-3-5-sonnet-20241022

# Or Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1

# TTS
TTS_PROVIDER=gtts
TTS_LANGUAGE=en

# Video
VIDEO_DURATION_SECONDS=60
VIDEO_RESOLUTION=480p15

# REPL
REPL_MAX_ATTEMPTS=5
REPL_AUTO_FIX=true

# Server
SERVER_HOST=0.0.0.0
SERVER_PORT=8080

# Output
OUTPUT_DIR=ManimVideos
```

## Supported Languages

- English (en) - Default
- Tamil (ta)
- Hindi (hi)
- Telugu (te)
- Kannada (kn)
- Malayalam (ml)
- And more...

## Topic Templates

Use templates for consistent video formats:

```bash
# List available templates
ohmymanim templates

# Use a template
ohmymanim create "Machine Learning" --template educational
```

Available templates:
- `educational` - Learning content with concepts and examples
- `news` - Current events with context and impact
- `explainer` - Complex topics with analogies
- `marketing` - Product/service promotion

## Architecture

```
OhMyManim Pipeline:
1. Research Agent - Gather information about topic
2. Script Agent - Create scene breakdown
3. TTS Agent - Generate audio narration
4. Manim Agent - Create and compile animations
5. Video Agent - Merge audio and video
```

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) - System architecture
- [REQUIREMENTS.md](REQUIREMENTS.md) - Detailed requirements
- [docs/usage.md](docs/usage.md) - Comprehensive usage guide
- [docs/api.md](docs/api.md) - API reference

## Examples

See `examples/` directory for sample topics and configurations.
