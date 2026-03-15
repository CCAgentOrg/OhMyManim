# OhMyManim Agents

## Overview

OhMyManim uses a multi-agent system where each agent is responsible for a specific phase of video creation.

## Base Agent

All agents inherit from `BaseAgent`:

```python
from ohmymanim.agents.base import BaseAgent, AgentContext

class MyAgent(BaseAgent):
    async def run(self, context: AgentContext) -> AgentResult:
        # Implementation
        return AgentResult(success=True, output="...")
```

## VideoComposer

The orchestrator that manages the entire pipeline:

```python
from ohmymanim.agents.composer import VideoComposer, VideoRequest

composer = VideoComposer(provider="anthropic", model="claude-3-sonnet-20240229")

result = await composer.run_pipeline(
    VideoRequest(
        topic="Photosynthesis",
        duration_seconds=120,
        language="en",
        checkpoint_callback=my_callback
    )
)
```

## Individual Agents

### 1. ResearchAgent

**Purpose**: Gather information about the topic

**Input**: Topic string
**Output**: Research notes (markdown)

**Features**:
- Multi-source research synthesis
- Key data extraction
- Narrative identification
- Timeline/structure analysis

**Example Output**:
```markdown
# Research: Photosynthesis

## Key Facts
- Process by which plants convert light energy to chemical energy
- Occurs in chloroplasts
- Requires: CO2, water, sunlight

## Key Points for Animation
1. Light absorption by chlorophyll
2. Water splitting (photolysis)
3. Calvin cycle
4. Glucose production
```

### 2. ScriptAgent

**Purpose**: Create scene-by-scene breakdown

**Input**: Research notes
**Output**: `scenes.md` file

**Format**:
```markdown
# Video: Photosynthesis Explained

## Scene 1: Introduction (0:00-0:15)
**Duration**: 15 seconds
**Narration**: Photosynthesis is how plants make food using sunlight...

**Visual Elements**:
- Title card with plant cell
- Sun icon

**Animation Notes**:
- Fade in title
- Subtle glow effect on sun

## Scene 2: Light Absorption (0:15-0:45)
...
```

### 3. TTSAgent

**Purpose**: Generate narration audio

**Input**: `scenes.md` (narration text)
**Output**: `narration.mp3` + `durations.json`

**Features**:
- gTTS integration
- Duration calculation
- Language support (en, ta)
- Pauses for scene transitions

**Configuration**:
```python
from ohmymanim.tts.gtts import GTTSEngine

tts = GTTSEngine(language="en", slow=False)
audio = await tts.generate("Your narration text here")
```

### 4. ManimAgent

**Purpose**: Generate Manim animation code and render video

**Input**: `scenes.md`
**Output**: `video.mp4` (animation only)

**Key Features**:
- Scene-by-scene compilation
- REPL loop for error recovery
- Anti-overlap utilities
- Template-based code generation

**REPL Loop**:
```python
for attempt in range(5):
    try:
        compile_scene(scene_code)
        break
    except ManimError as e:
        fix = await repl_agent.fix(e, context)
        scene_code = apply_fix(scene_code, fix)
```

### 5. VideoAgent

**Purpose**: Merge animation with audio

**Input**: `video.mp4` + `narration.mp3` + `scenes.md`
**Output**: `final.mp4`

**Process**:
1. Calculate target duration from narration
2. Adjust animation speed to match
3. Concatenate scenes
4. Mix audio (narration + optional background)
5. Verify sync

## Custom Agents

To create a custom agent:

```python
from ohmymanim.agents.base import BaseAgent, AgentContext, AgentResult

class CustomAgent(BaseAgent):
    def __init__(self, config: dict):
        self.config = config
    
    async def run(self, context: AgentContext) -> AgentResult:
        # Your logic here
        output = self.process(context.input_data)
        
        return AgentResult(
            success=True,
            output=output,
            artifacts=["path/to/output.txt"]
        )
```

## Context Propagation

Agents share context throughout the pipeline:

```python
context = AgentContext(
    job_id="...",
    topic="...",
    research_notes="...",
    scenes="...",
    narration_duration=120.5,
    errors=[],  # For REPL loop
    previous_attempts=[]
)
```

## Prompt Templates

Each agent uses prompt templates stored in `prompts/`:

```
prompts/
├── research.txt
├── script.txt
├── manim_code.txt
└── manim_fix.txt
```

Templates use placeholders like `{topic}`, `{research_notes}`, etc.

## Error Handling

Agents report errors through the context:

```python
try:
    result = await agent.run(context)
except Exception as e:
    context.errors.append({
        "agent": self.__class__.__name__,
        "error": str(e),
        "traceback": traceback.format_exc()
    })
    raise
```

## Testing Agents

```python
import pytest
from ohmymanim.agents.research import ResearchAgent

@pytest.mark.asyncio
async def test_research_agent():
    agent = ResearchAgent(provider="anthropic")
    context = AgentContext(topic="Photosynthesis")
    
    result = await agent.run(context)
    
    assert result.success
    assert "photosynthesis" in result.output.lower()
```

## Best Practices

1. **Keep agents focused**: Each agent does one thing well
2. **Use checkpoints**: Allow human review between phases
3. **Handle errors gracefully**: REPL loop for Manim, fallback for others
4. **Log everything**: Progress, decisions, errors
5. **Clean up**: Remove temporary files after completion
