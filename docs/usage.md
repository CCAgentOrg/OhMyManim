# OhMyManim Usage Guide

## Overview

OhMyManim transforms any topic into a professional educational video with Manim animations and synced audio narration.

## Installation

```bash
pip install -e .
```

## Quick Start

### 1. Configure LLM Provider

Create a `.env` file:

```bash
# Option 1: OpenAI
OPENAI_API_KEY=sk-your-key-here
LLM_PROVIDER=openai

# Option 2: Anthropic
CLAUDE_API_KEY=sk-ant-your-key-here
LLM_PROVIDER=anthropic

# Option 3: Ollama (local)
LLM_PROVIDER=ollama
```

### 2. Create Your First Video

```bash
ohmymanim create "Photosynthesis" --watch
```

This will:
1. Research the topic
2. Generate a scene breakdown
3. Create audio narration
4. Render Manim animations
5. Merge everything into a final video

## CLI Commands

### create - Generate a video

```bash
ohmymanim create "TOPIC" [OPTIONS]
```

Options:
- `--duration, -d` - Video duration in seconds (default: 60)
- `--language, -l` - Language code: en, ta, hi (default: en)
- `--provider, -p` - LLM provider: openai, anthropic, ollama
- `--auto-approve, -a` - Skip human approval checkpoints
- `--watch, -w` - Watch job progress in real-time
- `--server, -s` - Server URL (default: http://localhost:8000)

### status - Check job status

```bash
ohmymanim status <job-id>
```

### list - List all jobs

```bash
ohmymanim list --limit 20
```

### approve - Approve checkpoints

```bash
# Approve
ohmymanim approve <job-id>

# Reject with feedback
ohmymanim approve <job-id> --reject --feedback "Add more details"
```

### cancel - Cancel running job

```bash
ohmymanim cancel <job-id>
```

### download - Download completed video

```bash
ohmymanim download <job-id> --output my-video.mp4
```

### watch - Watch job progress

```bash
ohmymanim watch <job-id>
```

## Server Mode

Start the API server:

```bash
ohmymanim server
```

Options:
- `--host, -h` - Host to bind (default: 0.0.0.0)
- `--port, -p` - Port to bind (default: 8000)
- `--reload, -r` - Enable auto-reload

Then use the CLI to interact with the server:

```bash
ohmymanim create "Topic" --server http://localhost:8000 --watch
```

## Batch Processing

Create multiple videos from a list:

### JSON format (topics.json)
```json
[
  {"topic": "Photosynthesis", "duration": 60},
  {"topic": "Quantum Mechanics", "duration": 120},
  {"topic": "Machine Learning", "duration": 90}
]
```

### CSV format (topics.csv)
```csv
topic,duration,language
Photosynthesis,60,en
கதிர் ஒளிச்சேர்க்கை,60,ta
量子力学,90,ja
```

### Text format (topics.txt)
```
Photosynthesis
Quantum Mechanics
Machine Learning
```

Run batch:
```bash
ohmymanim batch topics.json --concurrent 3 --wait
```

## Topic Templates

Pre-defined video formats:

### educational
For learning content - concepts, explanations, examples
```json
{
  "name": "educational",
  "structure": ["hook", "concept", "example", "summary"]
}
```

### news
For current events - context, impact, next steps
```json
{
  "name": "news", 
  "structure": ["headline", "context", "impact", "next_steps"]
}
```

### explainer
For complex topics - problem, how it works, analogy
```json
{
  "name": "explainer",
  "structure": ["problem", "how_it_works", "analogy", "summary"]
}
```

### marketing
For promotion - hook, problem, solution, CTA
```json
{
  "name": "marketing",
  "structure": ["hook", "problem", "solution", "cta"]
}
```

## Multi-Language Support

OhMyManim supports 20+ languages:

- English (en)
- Tamil (ta)
- Hindi (hi)
- Telugu (te)
- Kannada (kn)
- Malayalam (ml)
- Japanese (ja)
- Chinese (zh)
- And more...

```bash
# Tamil video
ohmymanim create "தமிழ் வீடியோ" --language ta

# Hindi video
ohmymanim create "हिंदी वीडियो" --language hi
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| LLM_PROVIDER | LLM provider | openai |
| OPENAI_API_KEY | OpenAI API key | - |
| CLAUDE_API_KEY | Anthropic API key | - |
| TTS_LANGUAGE | Default TTS language | en |
| VIDEO_DURATION_SECONDS | Default video duration | 60 |
| REPL_MAX_ATTEMPTS | Max Manim fix attempts | 5 |
| SERVER_PORT | Server port | 8000 |
| OUTPUT_DIR | Output directory | ManimVideos |

## Troubleshooting

### Video fails to compile

The system uses REPL (Read-Eval-Print Loop) to automatically fix Manim errors:
- Up to 5 fix attempts
- Error classification (syntax, import, runtime, anti-overlap)
- Context propagation for smarter fixes

### API connection errors

Ensure server is running:
```bash
ohmymanim server
```

Check server URL:
```bash
ohmymanim status <job-id> --server http://localhost:8000
```

### LLM errors

Verify API key:
```bash
ohmymanim providers
```

Try different provider:
```bash
ohmymanim create "Topic" --provider ollama
```
