# OhMyManim - Requirements v0.1

## Overview

OhMyManim is an **Oh-My-Opencode inspired agentic video creation harness** that transforms any topic into professional Manim videos with synced audio narration. Built as a multi-agent system, it combines deep research, LLM-powered script generation, TTS audio synthesis, and Manim animations.

---

## System Goals

1. **Transform any topic → professional educational video**
2. **Multi-agent orchestration** with human-in-the-loop checkpoints
3. **Audio-video synchronization** with precise timing control
4. **Anti-overlapping animations** for clean visual output
5. **Multi-language support** (English default, Tamil via gTTS)
6. **Progressive disclosure** with scene-by-scene narrative flow

---

## Core Workflow (Based on AGENTS.md)

### Phase 1: Deep Research (15-20 min)
- Multi-source web research for authoritative sources
- Extract key data points, statistics, timelines
- Identify visual elements (images, charts, maps)
- Narrative extraction: compelling story/hooks
- **OUTPUT**: `{topic}_research.md`

### Phase 2: Scene Planning (10-15 min)
- Target duration: X minutes (configurable)
- Scene count: duration / 0.5 = ~Y scenes (30-45 sec each)
- Words per scene: 50-75 words
- **OUTPUT**: `{topic}_scenes.md`
- **HUMAN CHECKPOINT**: Present scenes.md, wait for "APPROVED"

### Phase 3: Audio Generation (5-10 min)
- Generate narration using gTTS (en) or gTTS lang='ta' (Tamil)
- Optional: Azure/ElevenLabs for premium quality
- Add ambient background music (20% volume)
- **OUTPUT**: `{topic}_narration.txt`, `{topic}_narration.mp3`

### Phase 4: Manim Video (15-30 min)
- Single Python file with all scenes
- Proper color schemes (MTC blue, Chennai themes)
- Anti-overlapping: no text element overlap
- Progressive disclosure: reveal elements gradually
- **OUTPUT**: `{topic}_video.py`, rendered video
- **HUMAN CHECKPOINT**: Show preview, wait for "APPROVED" or revisions

### Phase 5: Sync & Merge (5 min)
- Verify: video duration == audio duration (±2 sec acceptable)
- Merge with ffmpeg
- **OUTPUT**: `{topic}_final.mp4`

---

## Technical Requirements

### 1. Multi-Agent System

| Agent | Responsibility | Trigger |
|-------|---------------|---------|
| VideoComposer | Main orchestrator | "Create video about [TOPIC]" |
| ResearchAgent | Multi-source web research | Scene planning phase |
| ScriptAgent | LLM script/animation JSON generation | After research |
| TTSAgent | Audio synthesis & mixing | Script approval |
| ManimAgent | Code generation + REPL fixing | Audio duration available |
| VideoAgent | FFmpeg compilation & sync | All scenes rendered |

**Agent Orchestration Pattern**:
- Sequential with human checkpoints
- Session-based context preservation
- Async background tasks where applicable
- Parallel research (multiple queries)

---

### 2. LLM Integration (BYOLLM Pattern)

**Configuration**: Provider-agnostic, same as OpenCode's BYOLLM pattern

**Supported Providers**:
- OpenAI (GPT-4, GPT-4o, GPT-5-nano, etc.)
- Anthropic (Claude 3.5 Sonnet, Claude Sonnet 4.5, etc.)
- Local models (via Ollama, vLLM, LM Studio, etc.)
- Any OpenAI-compatible endpoint (DeepSeek, Groq, Together, etc.)

**Configuration Pattern** (matches OpenCode):
```bash
# Single provider configuration
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o

# Or Claude
LLM_PROVIDER=anthropic
CLAUDE_API_KEY=sk-ant-...
CLAUDE_MODEL=claude-3-5-sonnet-20241022

# Or local model
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1

# Or any OpenAI-compatible endpoint
LLM_PROVIDER=openai_compatible
OPENAI_COMPATIBLE_BASE_URL=https://api.deepseek.com
OPENAI_COMPATIBLE_API_KEY=...
OPENAI_COMPATIBLE_MODEL=deepseek-chat
```

**Capabilities Required**:
- Script/scene generation with JSON output
- Manim code generation with error fixing (REPL pattern)
- Research synthesis and narrative extraction
- Multi-language output (English, Tamil)
- Unified interface for all providers (same method signatures)

---

### 3. TTS Audio System

**MVP Implementation**: gTTS only (free, supports English and Tamil)

**Required Features**:
- gTTS with language selection:
  - `lang='en'` for English
  - `lang='ta'` for Tamil
- Duration tracking per scene (via ffprobe)
- Fragment-based generation (one per scene)
- Concatenation for final audio file
- **Background music**: None in MVP (configurable later)

**Future Enhancement** (out of scope for MVP):
- OpenAI TTS (premium quality)
- Azure Speech Services
- ElevenLabs
- Background music mixing (20% volume, continuous loop)

**Output Format**:
- `{topic}_narration.txt` - Full narration text
- `{topic}_narration.mp3` - Complete audio file
- Per-fragment audio with duration mapping for Manim sync

**Configuration**:
```bash
TTS_PROVIDER=gtts
TTS_LANGUAGE=en  # en, ta (Tamil), etc.
```

---

### 4. Manim Video Generation

**Core Requirements**:

**Anti-Overlapping Rules** (Mandatory):
1. Text placement: `.to_edge()` with 0.5-1.0 buffers
2. Sequential reveal: animate one element at a time
3. Scene transitions: Fade out previous before showing next
4. Value labels: above data points, not overlapping
5. Use transforms: Move/scale existing vs layering new

**Color Safety**:
- Only basic colors: WHITE, BLACK, RED, GREEN, BLUE, YELLOW, PURPLE, ORANGE, PINK, GRAY
- Forbidden: color variants (RED_A, RED_B, ORANGE_D, etc.)
- Custom colors: Use hex codes or `rgb_to_color()`

**Scene Structure**:
```python
from manim import *

class SceneName(Scene):
    def construct(self):
        # Progressive disclosure
        # FadeOut before new elements
        # Match audio duration exactly
        pass
```

**REPL Loop (Critical)**:
- Try compile → if error → send to LLM → fix → retry
- Max 3 iterations per scene
- Error context: original code + error message

---

### 5. Audio-Video Synchronization

**Timing Strategy**:
1. Generate audio FIRST (extract durations via ffprobe)
2. Pass audio_duration to Manim code generation
3. LLM calculates: `animation_time + wait_time = audio_duration`
4. Verification: ±2 seconds tolerance

**FFmpeg Commands**:
```bash
# Concatenate scenes
ffmpeg -f concat -safe 0 -i video_list.txt -c copy output.mp4

# Merge audio
ffmpeg -i video.mp4 -i audio.mp3 -c:v copy -c:a aac -map 0:v:0 -map 1:a:0 -shortest final.mp4
```

---

### 6. Human-in-the-Loop Checkpoints

**Required Checkpoints**:

1. **After Research**:
   - Show: `{topic}_research.md` summary
   - Question: "Here's what I found. Continue?"

2. **After Scene Planning**:
   - Show: `{topic}_scenes.md` with timing
   - Question: "Review scene breakdown. APPROVED or REVISE?"

3. **After Video Render**:
   - Show: Preview video
   - Question: "Preview ready. APPROVED or REVISE?"

**User Commands**:
- "APPROVED" → Continue to next phase
- "REVISE: [specific feedback]" → Retry with feedback
- "CANCEL" → Abort workflow

---

### 7. File Output Structure

```
ManimVideos/
├── {topic}_research.md       # Research notes + sources
├── {topic}_scenes.md         # Scene breakdown with timing
├── {topic}_narration.txt      # Full narration text
├── {topic}_narration.mp3      # Generated audio
├── {topic}_video.py           # Manim script
└── {topic}_final.mp4          # Synced output
```

**MVP Quality Constraints**:
- Video duration: ~60 seconds (1 minute)
- Resolution: 480p15 (480px height, 15fps)
- Audio sampling: 44.1kHz
- Video codec: H.264 (libx264)
- Audio codec: AAC
- No file size limit (removed Telegram constraint)

---

### 8. Job Management

**MVP**: In-memory job storage
**Future**: Upgrade to Redis/Database for persistence

**Required Features**:
- UUID-based job IDs
- Real-time progress tracking (0-100%)
- Current step indicator (research → scenes → audio → video → merge)
- Error handling with recovery
- Job cancellation support

**Storage Pattern** (MVP):
```python
jobs = {
    "<uuid>": {
        "status": "running|completed|failed|cancelled",
        "progress": 0.0,
        "current_step": "research|scenes|audio|video|merge",
        "message": "Generating script...",
        "error": None,
        "created_at": "2026-03-11T10:00:00Z",
        "updated_at": "2026-03-11T10:05:00Z",
        "output_files": {
            "research": "ManimVideos/topic_research.md",
            "scenes": "ManimVideos/topic_scenes.md",
            "narration_txt": "ManimVideos/topic_narration.txt",
            "narration_mp3": "ManimVideos/topic_narration.mp3",
            "video_py": "ManimVideos/topic_video.py",
            "final_mp4": "ManimVideos/topic_final.mp4"
        }
    }
}
```

**Future Enhancement** (v0.2):
- Redis backend for persistence
- Job recovery after restart
- Multi-server support
- Advanced filtering/sorting

---

### 9. User Interface (OpenCode-Style Server Architecture)

**MVP**: CLI client + Server mode (like OpenCode)
**Future**: TUI and Web UI clients

**Architecture Pattern**:
```
Server (ohmymanim-server)     Client (ohmymanim-cli)
    |                                |
    |-- Video Composer Agent         |
    |-- Research Agent                |
    |-- Script Agent                 |
    |-- TTS Agent                    |
    |-- Manim Agent                  |
    |-- Video Agent                  |
    |                                |
Server Mode:                        |
- Runs all agents                    |
- Manages job queue                  |
- Exposes API endpoints              |
- Real-time progress events          |
- WebSocket support (future)        |
                                      |
CLI Client:                         |
- Connects to server                |
- Interactive prompts                |
- Displays progress                 |
- Downloads final video             |
```

**Server Mode** (MVP):
```bash
# Start server
ohmymanim-server --host 0.0.0.0 --port 8080

# Or via Python
python -m ohmymanim.server serve
```

**CLI Client** (MVP):
```bash
# Interactive mode
ohmymanim-cli create "topic: Explain quantum computing"

# Or specify server
ohmymanim-cli --server http://localhost:8080 create "topic: Explain neural networks"

# Check job status
ohmymanim-cli status <job-id>

# Download video
ohmymanim-cli download <job-id> --output ./my_video.mp4
```

**API Endpoints** (MVP):
```bash
POST   /api/v1/generate     # Start video generation
GET    /api/v1/jobs/{id}    # Get job status/progress
GET    /api/v1/jobs         # List all jobs
DELETE /api/v1/jobs/{id}    # Cancel job
GET    /api/v1/videos/{id}   # Download video
```

**Future Clients** (out of scope for MVP):
- TUI client (curses/textual)
- Web UI (React/Vue frontend)
- Python SDK for integration

---

### 10. Telegram Integration

**Status**: Not required for MVP
**Future**: Optional enhancement

No Telegram integration needed. Videos are downloaded via CLI client or API.

---

## Dependencies

### Python Packages
```toml
manim >= 0.18.0              # Animation engine
openai >= 1.0.0              # LLM (if using OpenAI)
anthropic >= 0.18.0          # LLM (if using Claude)
gtts >= 2.5.0               # Free TTS (English + Tamil)
ffmpeg-python >= 0.2.0       # FFmpeg wrappers
python-dotenv >= 1.0.0       # Environment
fastapi >= 0.100.0           # Server API (MVP)
uvicorn >= 0.27.0             # ASGI server
httpx >= 0.25.0              # Async HTTP client
pydantic >= 2.0.0            # Data validation
click >= 8.1.0               # CLI framework
```

### System Dependencies
```
ffmpeg                       # Video/audio processing
libcairo2-dev               # Manim graphics
libpango1.0-dev
texlive*                    # LaTeX rendering
```

---

## Configuration

### Environment Variables (.env)
```bash
# LLM Configuration (BYOLLM pattern)
# ========================================
# Provider: openai, anthropic, ollama, openai_compatible, etc.
LLM_PROVIDER=openai

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o
OPENAI_BASE_URL=https://api.openai.com/v1

# Anthropic (Claude)
CLAUDE_API_KEY=sk-ant-...
CLAUDE_MODEL=claude-3-5-sonnet-20241022

# Ollama (local models)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1

# OpenAI-compatible (DeepSeek, Groq, Together, etc.)
OPENAI_COMPATIBLE_BASE_URL=https://api.deepseek.com
OPENAI_COMPATIBLE_API_KEY=...
OPENAI_COMPATIBLE_MODEL=deepseek-chat

# TTS Configuration (gTTS only for MVP)
# ========================================
TTS_PROVIDER=gtts
TTS_LANGUAGE=en  # en (English), ta (Tamil), etc.

# Server Configuration
# ========================================
SERVER_HOST=0.0.0.0
SERVER_PORT=8080
API_VERSION=v1

# Output Configuration
# ========================================
OUTPUT_DIR=ManimVideos

# Video Configuration (MVP)
# ========================================
VIDEO_DURATION_SECONDS=60
SCENE_DURATION_MIN_SECONDS=30
SCENE_DURATION_MAX_SECONDS=45
VIDEO_RESOLUTION=480p15
VIDEO_CODEC=libx264
AUDIO_CODEC=aac
AUDIO_SAMPLE_RATE=44100

# Future (not used in MVP)
# ========================================
# TTS_PROVIDER=azure|elevenlabs|openai
# AZURE_SPEECH_KEY=
# AZURE_SPEECH_REGION=
# ELEVENLABS_API_KEY=
```

---

## Non-Functional Requirements

### Performance
- End-to-end video generation: 10-60 minutes (depends on complexity)
- Research phase: 15-20 min
- Scene planning: 10-15 min
- Audio generation: 5-10 min
- Manim rendering: 15-30 min
- Sync/merge: 5 min

### Reliability
- REPL loop for Manim code fixing (max 3 retries per scene)
- LLM retry with exponential backoff
- Graceful error handling with user feedback
- Job recovery on restart (if persisted)

### Scalability
- Support concurrent video generation (TBD)
- Configurable job queue backend
- Resource-aware concurrency limits

### Usability
- Clear human checkpoint prompts
- Progress indicators at each phase
- Descriptive error messages
- Template-based prompts for consistency

---

## Anti-Patterns & Constraints

### Forbidden Patterns
1. ❌ Empty Text/Paragraph objects (`Text('')`, `Paragraph('')`)
2. ❌ Color variants (`RED_A`, `ORANGE_D`, etc.)
3. ❌ `self.camera.frame` in Scene class
4. ❌ Positioning on empty objects
5. ❌ Overlapping text without FadeOut first
6. ❌ Type suppression (`@ts-ignore` equivalent in Python)
7. ❌ Skipping human checkpoints (without explicit override)

### Code Quality
- Follow topic2manim's proven patterns
- Use descriptive class/variable names
- Include docstrings for public methods
- Handle exceptions gracefully
- Log key actions for debugging

---

## Future Enhancements (Out of Scope for v0.1)

- Template library for common visualization patterns
- Visual style presets (Chennai/MTC themes)
- Real-time video preview during rendering
- Multi-lingual dubbing (same video, different languages)
- Interactive video elements
- Custom background music generation
- Advanced 3D animations
- Live streaming of generation progress

---

## Resolved Decisions for v0.1

### LLM Configuration ✅
1. **Provider**: Configurable BYOLLM pattern (OpenCode-style)
   - Supports: OpenAI, Anthropic, Ollama, OpenAI-compatible (DeepSeek, Groq, etc.)
   - Single provider configuration (no fallback in MVP)
2. **Models**: User-configurable via environment
3. **Token budget**: No explicit limit, managed by provider

### TTS Configuration ✅
1. **Provider**: gTTS only (free)
2. **Languages**: English (en) + Tamil (ta) for MVP
3. **Background music**: None in MVP
4. **Audio mixing**: Not needed in MVP

### Job Management ✅
1. **Interface**: CLI client + Server mode (OpenCode-style)
2. **Persistence**: In-memory for MVP (upgrade to Redis later)
3. **Concurrency**: Single job for MVP
4. **Progress**: API polling (WebSocket in future)

### Telegram Integration ✅
1. **Required**: No
2. **Delivery**: Manual download via CLI/API

### Output Constraints ✅
1. **Duration**: 60 seconds (1 minute) - configurable later
2. **Scene duration**: 30-45 seconds per scene
3. **Resolution**: 480p15 (480px, 15fps) - configurable later
4. **File size**: No limit (Telegram constraint removed)

---

## Version Strategy

**v0.1 (MVP)**:
- Multi-agent orchestration (VideoComposer, Research, Script, TTS, Manim, Video)
- Configurable BYOLLM provider (OpenAI, Anthropic, Ollama, etc.)
- gTTS only (English + Tamil)
- CLI client + Server mode (OpenCode-style)
- In-memory job storage
- 60-second videos at 480p15
- Manual video delivery (file download)
- Human-in-the-loop checkpoints
- Audio-video synchronization (±2 seconds)
- REPL loop for Manim code fixing
- Anti-overlapping text enforcement

**v0.2**:
- Web UI with real-time progress (React/Vue)
- TUI client (curses/textual)
- Premium TTS options (Azure, ElevenLabs, OpenAI)
- Redis job persistence
- Configurable video duration and resolution
- Background music mixing
- Multi-concurrent job support

**v0.3**:
- Template library for common patterns
- Visual style presets (Chennai/MTC themes)
- WebSocket support for real-time updates
- Video preview during rendering
- Advanced 3D scenes
- Multi-lingual dubbing

---

## Success Criteria for v0.1

- [ ] End-to-end video generation from topic to final MP4
- [ ] Human-in-the-loop checkpoints work correctly
- [ ] Audio-video synchronization within ±2 seconds
- [ ] No overlapping text in any scene
- [ ] REPL loop fixes Manim compilation errors
- [ ] Research phase produces structured notes
- [ ] Scene planning creates timed breakdown
- [ ] TTS generates clear narration
- [ ] FFmpeg merges audio/video correctly
- [ ] All output files follow naming convention

---

*Document Version: 1.0*
*Last Updated: 2026-03-11*
*Status: Finalized - Ready for Implementation*
