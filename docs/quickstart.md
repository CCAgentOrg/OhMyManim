# OhMyManim Quick Start Guide

## Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/ohmymanim.git
cd ohmymanim

# Install in development mode
pip install -e .

# Or install from PyPI (when available)
pip install ohmymanim
```

## Configuration

Create a `.env` file in your project root:

```env
# Required: Anthropic API key (for Claude models)
ANTHROPIC_API_KEY=sk-ant-your-key-here

# Optional: OpenAI API key
OPENAI_API_KEY=sk-your-key-here

# Optional: Ollama base URL for local models
OLLAMA_BASE_URL=http://localhost:11434
```

## Create Your First Video

### Method 1: Simple Topic

```bash
ohmymanim create "What is Machine Learning?" \
  --duration 120 \
  --language en \
  --provider anthropic \
  --watch
```

### Method 2: With Options

```bash
ohmymanim create "Photosynthesis Explained" \
  --duration 180 \
  --language en \
  --provider openai \
  --auto-approve \
  --watch
```

### Method 3: Using Templates

```bash
# List available templates
ohmymanim templates

# Create using a template
ohmymanim create "Climate Change" \
  --template news \
  --duration 90 \
  --language en
```

## Monitor Progress

While a job is running:

```bash
# Watch job progress
ohmymanim status <job-id>

# Or use --watch flag during creation
ohmymanim create "My Topic" --watch
```

## Download Results

After completion:

```bash
# Download all artifacts
ohmymanim download <job-id> --output ./my-video/

# List what was generated
ohmymanim status <job-id> --verbose
```

## Batch Processing

Create multiple videos at once:

```bash
ohmymanim batch topics.json
```

Where `topics.json` contains:

```json
{
  "videos": [
    {
      "topic": "Quantum Computing",
      "duration": 120,
      "template": "explainer"
    },
    {
      "topic": "Blockchain Basics",
      "duration": 90,
      "template": "news"
    }
  ]
}
```

## Next Steps

- Read the [Architecture Guide](architecture.md)
- Explore [Templates](templates.md)
- Set up the [Server Mode](server.md)
- Learn about [Custom Agents](agents.md)
