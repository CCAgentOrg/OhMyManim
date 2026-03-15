# OhMyManim Examples

This directory contains example usage of OhMyManim.

## Quick Examples

### 1. Basic Topic

```bash
ohmymanim create "What is Machine Learning?"
```

### 2. Educational Video

```bash
ohmymanim create "The Water Cycle" \
  --duration 180 \
  --template educational \
  --language en
```

### 3. News Brief

```bash
ohmymanim create "Climate Change Report 2024" \
  --duration 60 \
  --template news \
  --provider openai
```

### 4. Tamil Video

```bash
ohmymanim create "உயிரணுக்களின் அமைப்பு" \
  --duration 120 \
  --language ta
```

## Batch Examples

See `batch_example.json` for batch processing format.

## Python SDK Examples

See `python_sdk_example.py` for programmatic usage.

## Custom Agent Example

See `custom_agent_example.py` for creating custom agents.
