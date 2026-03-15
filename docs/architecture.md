# OhMyManim Architecture

## System Overview

OhMyManim follows a modular, multi-agent architecture designed for scalability and reliability.

```
┌─────────────────────────────────────────────────────────────────┐
│                         OhMyManim System                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────┐    ┌───────────────────────────────────────┐   │
│  │   CLI        │    │           FastAPI Server              │   │
│  │  Client      │◄──►│                                       │   │
│  │              │    │  ┌─────────────┐  ┌────────────────┐ │   │
│  └──────────────┘    │  │ Job Manager │  │   REST API     │ │   │
│                      │  └──────┬──────┘  └────────────────┘ │   │
│                      │         │                          │   │
│                      │  ┌──────▼────────────────────────┐ │   │
│                      │  │        VideoComposer            │ │   │
│                      │  │  (Pipeline Orchestrator)        │ │   │
│                      │  └──────┬─────────────────────────┘ │   │
│                      │         │                            │   │
│                      │  ┌──────┴────────────────────────┐  │   │
│                      │  │         Agent Pipeline          │  │   │
│                      │  │                                 │  │   │
│                      │  │  ┌─────────┐  ┌────────────┐   │  │   │
│                      │  │  │Research │─►│  Script    │   │  │   │
│                      │  │  │ Agent   │  │   Agent    │   │  │   │
│                      │  │  └─────────┘  └──────┬─────┘   │  │   │
│                      │  │                       │         │  │   │
│                      │  │              ┌────────▼─────┐   │  │   │
│                      │  │              │    TTS       │   │  │   │
│                      │  │              │   Agent      │   │  │   │
│                      │  │              └──────┬───────┘   │  │   │
│                      │  │                     │         │  │   │
│                      │  │           ┌─────────▼─────┐    │  │   │
│                      │  │           │  Manim Agent  │    │  │   │
│                      │  │           │  + REPL Loop  │    │  │   │
│                      │  │           └───────┬───────┘    │  │   │
│                      │  │                   │          │  │   │
│                      │  │         ┌─────────▼─────┐    │  │   │
│                      │  │         │  Video Agent  │    │  │   │
│                      │  │         │  (FFmpeg)     │    │  │   │
│                      │  │         └───────────────┘    │  │   │
│                      │  └──────────────────────────────┘  │   │
│                      └────────────────────────────────────┘   │
│                                                                   │
│  External Services:                                               │
│  • LLM Providers (OpenAI, Anthropic, Ollama)                     │
│  • gTTS for TTS                                                   │
│  • FFmpeg for video processing                                    │
│  • Manim for animation rendering                                  │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

## Key Components

### 1. VideoComposer (Pipeline Orchestrator)

Central controller that manages the entire video creation workflow:
- **Responsibility**: Orchestrates all agents in sequence
- **Features**: Context propagation, checkpoint management, error recovery
- **Method**: `run_pipeline()` - runs all 5 phases

### 2. Agent System

Each agent is a specialized component:

| Agent | Input | Output | Key Features |
|-------|-------|--------|--------------|
| **ResearchAgent** | Topic | Research notes | Multi-source research |
| **ScriptAgent** | Research notes | scenes.md | Timing, narration |
| **TTSAgent** | scenes.md | narration.mp3 | gTTS, duration calc |
| **ManimAgent** | scenes.md | video.mp4 | Scene compilation |
| **VideoAgent** | video.mp4 + audio | final.mp4 | Sync & merge |

### 3. REPL Loop (Error Recovery)

ManimAgent includes a REPL (Read-Eval-Print Loop) for error handling:
- **Iterations**: Up to 5 attempts per scene
- **Error Types**: SYNTAX, IMPORT, RUNTIME, ANTI_OVERLAP, TIMING
- **Context**: Previous attempts, error logs, scene requirements
- **Decision**: continue → fix → abort

### 4. Job Management

Asynchronous job processing:
- **Queue**: Priority-based job queue
- **Tracking**: Progress updates per phase
- **State**: pending → running → paused → completed/failed
- **Artifacts**: Automatic cleanup and storage

### 5. Checkpoint System

Human-in-the-loop for quality control:
- **Triggers**: After research, script, Manim compilation
- **Actions**: approve, revise, abort
- **State Persistence**: Job survives restarts

## Data Flow

```
1. INPUT: Topic + Options
   ↓
2. RESEARCH: ResearchAgent (5-10 min)
   ↓ [Checkpoint 1: Approve research?]
3. SCRIPT: ScriptAgent (5-8 min)
   ↓ [Checkpoint 2: Approve scenes?]
4. TTS: TTSAgent (3-5 min)
   ↓
5. MANIM: ManimAgent (15-30 min)
   ├─ Scene 1: Compile → Error? → REPL Loop → Success
   ├─ Scene 2: Compile → Error? → REPL Loop → Success
   └─ ... (scene-by-scene)
   ↓ [Checkpoint 3: Approve video segments?]
6. VIDEO: VideoAgent (2-3 min)
   ↓
7. OUTPUT: final.mp4 + all artifacts
```

## BYOLLM (Bring Your Own LLM)

OhMyManim supports multiple LLM providers:

```python
from ohmymanim.llm.factory import LLMFactory

# OpenAI
llm = LLMFactory.create("openai", api_key="sk-...")

# Anthropic Claude
llm = LLMFactory.create("anthropic", api_key="sk-ant-...")

# Ollama (local)
llm = LLMFactory.create("ollama", base_url="http://localhost:11434")
```

## Scaling Considerations

### Single User (Local Mode)
- Direct CLI usage
- Local job processing
- SQLite for job storage

### Multi-User (Server Mode)
- FastAPI server
- Redis for job queue
- PostgreSQL for persistence
- Horizontal scaling possible

### Batch Processing
```bash
# Process 100 topics
ohmymanim batch topics.json --parallel 5
```

## Error Handling Strategy

| Error Level | Handler | Action |
|-------------|---------|--------|
| **Syntax** | REPL Loop | Fix code, retry |
| **Runtime** | REPL Loop | Adjust imports/params, retry |
| **Timeout** | Job Manager | Abort, mark failed |
| **OOM** | Job Manager | Retry with smaller batch |
| **API Limit** | LLM Provider | Backoff, retry |

## Security

- API keys in environment variables
- No keys in code or logs
- Bearer token auth for server mode
- Input validation on all endpoints

## Future Extensions

- **Template Store**: Community-contributed templates
- **Plugin System**: Custom agent plugins
- **Web UI**: React-based dashboard
- **Cloud Rendering**: GPU-backed Manim rendering
