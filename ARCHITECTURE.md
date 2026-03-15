# OhMyManim - Architecture Design v0.1

## Background: Pipeline Analysis

### Existing Implementation (from /home/workspace/)

**openvideo CLI** - Basic command-line tool:
```
research → render → audio → merge
```
- Single Python scripts, no agent system
- OpenAI-only LLM integration
- No server/API
- Manual job management

**ManimVideos/** - 70+ production videos:
- High-quality Manim scripts with proper anti-overlapping
- Color schemes (DPI blue, Chennai themes)
- Scene timing and synchronization
- Manual batch creation (not automated)

### Gap Analysis

| Feature | Current State | OhMyManim Goal |
|---------|---------------|----------------|
| LLM Provider | OpenAI only | BYOLLM (OpenAI, Claude, Ollama, etc.) |
| Agent System | None | Multi-agent orchestration |
| Server Mode | None | FastAPI server + CLI client |
| Job Queue | None | In-memory (Redis later) |
| Human Checkpoints | Manual | API-triggered pauses |
| Batch Processing | None | Queue-based processing |
| REPL Loop | None | 3-attempt error fixing |
| Context Propagation | None | Scene-to-scene continuity |

---

## Overview

OhMyManim is a **multi-agent server** with **CLI client** for automated educational video generation. The architecture follows OpenCode's BYOLLM pattern and server-client separation.

```
┌─────────────────────────────────────────────────────────────────┐
│                     Server (ohmymanim-server)               │
│                                                             │
│  ┌─────────────┐  ┌─────────────┐  ┌──────────────┐    │
│  │ FastAPI     │  │ Job Queue   │  │ Agent Engine │    │
│  │ API Layer   │  │ (In-Memory) │  │              │    │
│  └──────┬──────┘  └──────┬──────┘  └──────┬───────┘    │
│         │                │                │             │
│         │                │                │             │
│  ┌──────▼────────────────▼────────────────▼───────┐    │
│  │              Multi-Agent Orchestration          │    │
│  │  VideoComposer → Research → Script → TTS     │    │
│  │       → Manim → Video → Merge               │    │
│  └────────────────────────────────────────────────┘    │
│                                                             │
│  ┌─────────────┐  ┌─────────────┐  ┌──────────────┐    │
│  │ LLM         │  │ TTS Engine  │  │ FFmpeg      │    │
│  │ Provider     │  │ (gTTS)      │  │ Wrapper     │    │
│  │ (BYOLLM)    │  │             │  │             │    │
│  └─────────────┘  └─────────────┘  └──────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                         ▲
                         │ HTTP/JSON
                         │
┌─────────────────────────┴───────────────────────────────────┐
│              Client (ohmymanim-cli)                       │
│                                                            │
│  ┌─────────────┐  ┌─────────────┐  ┌──────────────┐   │
│  │ Interactive │  │ Progress    │  │ Video       │   │
│  │ Prompts     │  │ Polling     │  │ Download    │   │
│  └─────────────┘  └─────────────┘  └──────────────┘   │
└──────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
ohmymanim/
├── pyproject.toml              # Project metadata & dependencies
├── README.md
├── .env.example               # Environment template
├── .gitignore
│
├── ohmymanim/
│   ├── __init__.py            # Package init
│   ├── config.py              # Configuration loading & validation
│   ├── constants.py           # Constants (colors, anti-overlap rules)
│   │
│   ├── llm/                  # BYOLLM provider abstraction
│   │   ├── __init__.py
│   │   ├── base.py           # Abstract base class
│   │   ├── openai.py        # OpenAI provider
│   │   ├── anthropic.py      # Claude provider
│   │   ├── ollama.py        # Ollama provider
│   │   └── factory.py       # Provider factory
│   │
│   ├── agents/               # Agent implementations
│   │   ├── __init__.py
│   │   ├── base.py          # Abstract agent base
│   │   ├── composer.py      # VideoComposer (orchestrator)
│   │   ├── research.py      # ResearchAgent
│   │   ├── script.py        # ScriptAgent
│   │   ├── tts.py           # TTSAgent
│   │   ├── manim.py         # ManimAgent
│   │   └── video.py         # VideoAgent
│   │
│   ├── server/               # Server implementation
│   │   ├── __init__.py
│   │   ├── app.py           # FastAPI application
│   │   ├── api/             # API routes
│   │   │   ├── __init__.py
│   │   │   ├── v1.py       # v1 endpoints
│   │   │   └── models.py    # Pydantic models
│   │   ├── job_manager.py   # Job queue & state
│   │   └── checkpoint.py    # Human checkpoint handling
│   │
│   ├── tts/                  # TTS engine
│   │   ├── __init__.py
│   │   ├── base.py          # Abstract TTS base
│   │   ├── gtts.py         # gTTS implementation
│   │   └── duration.py     # Duration extraction
│   │
│   ├── manim/                # Manim utilities
│   │   ├── __init__.py
│   │   ├── compiler.py      # Manim compilation wrapper
│   │   ├── repl.py          # REPL loop for fixing errors
│   │   └── helpers.py      # Anti-overlap, color safety
│   │
│   ├── ffmpeg/               # FFmpeg wrappers
│   │   ├── __init__.py
│   │   ├── concat.py        # Video concatenation
│   │   └── merge.py         # Audio-video merge
│   │
│   ├── utils/                # Shared utilities
│   │   ├── __init__.py
│   │   ├── file_ops.py      # File operations
│   │   └── logging.py       # Logging setup
│   │
│   └── prompts/              # LLM prompt templates
│       ├── __init__.py
│       ├── research.txt       # Research phase prompt
│       ├── script.txt        # Script generation prompt
│       ├── manim_code.txt   # Manim code generation prompt
│       └── manim_fix.txt    # Error fixing prompt
│
├── cli/                     # CLI client
│   ├── __init__.py
│   ├── main.py              # Click CLI entry point
│   ├── commands.py          # CLI commands
│   ├── client.py            # API client
│   └── ui.py               # Terminal UI helpers
│
└── ManimVideos/             # Output directory (gitignored)
```

---

## Component Architecture

### 1. LLM Provider Layer (BYOLLM)

**Purpose**: Unified interface for all LLM providers

**Abstract Base** (`llm/base.py`):
```python
from abc import ABC, abstractmethod
from typing import Dict, List, Optional

class LLMProvider(ABC):
    """Abstract base for LLM providers"""

    @abstractmethod
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """Generate chat completion"""
        pass

    @abstractmethod
    def supports_streaming(self) -> bool:
        """Check if provider supports streaming"""
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return provider identifier"""
        pass
```

**Concrete Implementations**:
- `llm/openai.py` - Uses `openai` Python SDK
- `llm/anthropic.py` - Uses `anthropic` Python SDK
- `llm/ollama.py` - Uses `httpx` to call Ollama API
- `llm/openai_compatible.py` - Generic OpenAI-compatible endpoints

**Provider Factory** (`llm/factory.py`):
```python
def get_llm_provider(config: Dict) -> LLMProvider:
    """Factory to create LLM provider based on config"""
    provider = config.get("LLM_PROVIDER", "openai")

    if provider == "openai":
        return OpenAIProvider(
            api_key=config["OPENAI_API_KEY"],
            model=config.get("OPENAI_MODEL", "gpt-4o"),
            base_url=config.get("OPENAI_BASE_URL")
        )
    elif provider == "anthropic":
        return AnthropicProvider(
            api_key=config["CLAUDE_API_KEY"],
            model=config.get("CLAUDE_MODEL", "claude-3-5-sonnet-20241022")
        )
    elif provider == "ollama":
        return OllamaProvider(
            base_url=config.get("OLLAMA_BASE_URL", "http://localhost:11434"),
            model=config.get("OLLAMA_MODEL", "llama3.1")
        )
    # ... additional providers
```

---

### 2. TTS Engine Layer

**Purpose**: Generate audio narration with duration tracking

**Abstract Base** (`tts/base.py`):
```python
from abc import ABC, abstractmethod
from pathlib import Path

class TTSProvider(ABC):
    """Abstract base for TTS providers"""

    @abstractmethod
    def generate(
        self,
        text: str,
        output_path: Path,
        language: str = "en"
    ) -> Path:
        """Generate audio from text"""
        pass

    @abstractmethod
    def get_duration(self, audio_path: Path) -> float:
        """Get audio duration in seconds"""
        pass
```

**gTTS Implementation** (`tts/gtts.py`):
```python
from gtts import gTTS
import subprocess

class GTTSProvider(TTSProvider):
    def generate(self, text: str, output_path: Path, language: str = "en"):
        gTTS(text=text, lang=language).save(str(output_path))
        return output_path

    def get_duration(self, audio_path: Path) -> float:
        cmd = [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio_path)
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        return float(result.stdout.strip())
```

**Duration Tracker** (`tts/duration.py`):
```python
def generate_fragments_with_durations(
    texts: List[str],
    tts_provider: TTSProvider,
    output_dir: Path
) -> Tuple[List[Path], Dict[int, float]]:
    """Generate audio fragments and track durations per scene"""
    audio_paths = []
    durations = {}

    for i, text in enumerate(texts, start=1):
        audio_path = output_dir / f"fragment_{i}.mp3"
        tts_provider.generate(text, audio_path)
        duration = tts_provider.get_duration(audio_path)

        audio_paths.append(audio_path)
        durations[i] = duration

    return audio_paths, durations
```

---

### 3. Agent System

**Abstract Base** (`agents/base.py`):
```python
from abc import ABC, abstractmethod
from typing import Dict, Any

class Agent(ABC):
    """Abstract base for all agents"""

    def __init__(self, llm: LLMProvider, config: Dict):
        self.llm = llm
        self.config = config

    @abstractmethod
    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute agent's task"""
        pass

    def update_progress(self, job_id: str, progress: float, message: str):
        """Update job progress (handled by VideoComposer)"""
        pass
```

**VideoComposer** (`agents/composer.py`):
```python
class VideoComposer(Agent):
    """Main orchestrator for video generation"""

    async def execute(self, context: Dict) -> Dict:
        job_id = context["job_id"]
        topic = context["topic"]
        language = context.get("language", "en")

        # Phase 1: Research
        research_result = await self._run_phase(
            "research",
            ResearchAgent,
            {"topic": topic, "language": language}
        )

        # Checkpoint 1: Human review
        await self._checkpoint(
            job_id,
            "research_review",
            research_result["summary"]
        )

        # Phase 2: Scene Planning
        scenes_result = await self._run_phase(
            "scenes",
            ScriptAgent,
            {"research": research_result, "language": language}
        )

        # Checkpoint 2: Human review
        await self._checkpoint(
            job_id,
            "scenes_review",
            scenes_result["scenes_md"]
        )

        # Phase 3: Audio Generation
        tts_result = await self._run_phase(
            "audio",
            TTSAgent,
            {"scenes": scenes_result, "language": language}
        )

        # Phase 4: Manim Code Generation + Compilation
        manim_result = await self._run_phase(
            "video",
            ManimAgent,
            {
                "scenes": scenes_result,
                "audio_durations": tts_result["durations"]
            }
        )

        # Checkpoint 3: Human review
        await self._checkpoint(
            job_id,
            "video_review",
            manim_result["video_path"]
        )

        # Phase 5: Merge
        final_result = await self._run_phase(
            "merge",
            VideoAgent,
            {
                "video_path": manim_result["video_path"],
                "audio_path": tts_result["audio_path"]
            }
        )

        return final_result

    async def _run_phase(self, phase_name: str, agent_class: Type, context: Dict):
        """Execute a single phase"""
        agent = agent_class(self.llm, self.config)
        return await agent.execute(context)

    async def _checkpoint(self, job_id: str, checkpoint_type: str, data: Any):
        """Handle human-in-the-loop checkpoint"""
        await self.checkpoint_manager.request_approval(
            job_id,
            checkpoint_type,
            data
        )
```

**ResearchAgent** (`agents/research.py`):
```python
class ResearchAgent(Agent):
    """Multi-source web research agent"""

    async def execute(self, context: Dict) -> Dict:
        topic = context["topic"]

        # Use web search for research (via external tool or service)
        # For MVP: Use LLM with web search capability or simple prompt-based research

        research_prompt = self._load_prompt("research.txt")
        response = self.llm.chat_completion([
            {"role": "system", "content": research_prompt},
            {"role": "user", "content": f"Research this topic: {topic}"}
        ])

        # Parse structured research output
        research_data = self._parse_research(response)

        # Save to file
        research_path = self._save_research(research_data, topic)

        return {
            "research": research_data,
            "summary": research_data["summary"],
            "research_path": research_path
        }
```

**ScriptAgent** (`agents/script.py`):
```python
class ScriptAgent(Agent):
    """Generate script and scene breakdown from research"""

    async def execute(self, context: Dict) -> Dict:
        research = context["research"]
        language = context.get("language", "en")

        script_prompt = self._load_prompt("script.txt")
        response = self.llm.chat_completion([
            {"role": "system", "content": script_prompt},
            {"role": "user", "content": f"Create scenes for: {research['summary']}"}
        ])

        scenes = self._parse_scenes(response)
        scenes_path = self._save_scenes(scenes, research["topic"])

        return {
            "scenes": scenes,
            "scenes_md": scenes_path
        }
```

**TTSAgent** (`agents/tts.py`):
```python
class TTSAgent(Agent):
    """Generate audio narration"""

    async def execute(self, context: Dict) -> Dict:
        scenes = context["scenes"]
        language = context.get("language", "en")

        tts_provider = GTTSProvider(language=language)

        # Generate per-fragment audio
        audio_paths, durations = generate_fragments_with_durations(
            texts=[scene["text"] for scene in scenes],
            tts_provider=tts_provider,
            output_dir=Path("ManimVideos/audio_fragments")
        )

        # Concatenate fragments
        final_audio = concatenate_audio(audio_paths, Path("ManimVideos/narration.mp3"))

        return {
            "audio_path": final_audio,
            "durations": durations,
            "narration_txt": self._save_narration(scenes)
        }
```

**ManimAgent** (`agents/manim.py`):
```python
class ManimAgent(Agent):
    """Generate Manim code and compile videos"""

    async def execute(self, context: Dict) -> Dict:
        scenes = context["scenes"]
        audio_durations = context["audio_durations"]

        manim_code_prompt = self._load_prompt("manim_code.txt")
        video_paths = []
        previous_context = None

        for i, scene in enumerate(scenes, 1):
            # Generate code with audio duration context
            code_response = self.llm.chat_completion([
                {"role": "system", "content": manim_code_prompt},
                {"role": "user", "content": self._build_scene_prompt(scene, audio_durations[i], previous_context)}
            ])

            code = self._parse_code_response(code_response)

            # REPL Loop: Fix compilation errors
            video_path = await self._compile_with_repl(
                code=code,
                scene_number=i,
                topic=context.get("topic", "video")
            )

            video_paths.append(video_path)
            previous_context = {"text": scene["text"], "code": code}

        # Save complete Manim script
        script_path = self._save_manim_script(video_paths)

        # Concatenate scenes
        silent_video = concatenate_videos(video_paths, Path("ManimVideos/video_silent.mp4"))

        return {
            "video_path": silent_video,
            "script_path": script_path
        }

    async def _compile_with_repl(self, code: str, scene_number: int, topic: str) -> Path:
        """REPL loop: compile → fix if error → retry"""
        max_iterations = 3
        current_code = code

        for iteration in range(max_iterations):
            # Write code to file
            code_path = Path(f"ManimVideos/{topic}_scene{scene_number}.py")
            code_path.write_text(current_code)

            # Try to compile
            video_path, error = compile_manim(code_path, scene_number)

            if video_path:
                return video_path  # Success!

            # Error occurred, ask LLM to fix
            fix_prompt = self._load_prompt("manim_fix.txt")
            fix_response = self.llm.chat_completion([
                {"role": "system", "content": fix_prompt},
                {"role": "user", "content": f"Fix this error: {error}\n\nCode:\n{current_code}"}
            ])

            current_code = self._parse_code_response(fix_response)

        raise Exception(f"Failed to compile after {max_iterations} iterations")
```

**VideoAgent** (`agents/video.py`):
```python
class VideoAgent(Agent):
    """Merge audio and video with FFmpeg"""

    async def execute(self, context: Dict) -> Dict:
        video_path = context["video_path"]
        audio_path = context["audio_path"]

        # Verify durations match
        video_duration = get_video_duration(video_path)
        audio_duration = get_audio_duration(audio_path)

        if abs(video_duration - audio_duration) > 2.0:
            # Adjust video timing or warn
            pass

        # Merge
        final_path = merge_audio_video(video_path, audio_path, Path("ManimVideos/final.mp4"))

        return {
            "final_video": final_path,
            "video_duration": video_duration
        }
```

---

### 4. Server Layer

**FastAPI Application** (`server/app.py`):
```python
from fastapi import FastAPI, HTTPException
from .api import v1
from .job_manager import JobManager

app = FastAPI(title="OhMyManim", version="0.1.0")
job_manager = JobManager()

# Include API routes
app.include_router(v1.router, prefix="/api/v1")

@app.on_event("startup")
async def startup():
    """Initialize job manager"""
    job_manager.start()

@app.on_event("shutdown")
async def shutdown():
    """Clean up jobs"""
    job_manager.stop()
```

**API Routes** (`server/api/v1.py`):
```python
from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel
from typing import Optional

router = APIRouter()
job_manager = get_job_manager()

class GenerateRequest(BaseModel):
    topic: str
    language: str = "en"
    language_code: str = "en"  # en, ta, etc.

class JobStatus(BaseModel):
    job_id: str
    status: str
    progress: float
    current_step: str
    message: str
    error: Optional[str] = None
    created_at: str
    updated_at: str

@router.post("/generate", response_model=JobStatus)
async def generate_video(request: GenerateRequest, background_tasks: BackgroundTasks):
    """Start video generation"""
    job_id = str(uuid.uuid4())

    # Create job
    job_manager.create_job(
        job_id=job_id,
        topic=request.topic,
        language=request.language,
        language_code=request.language_code
    )

    # Start background task
    background_tasks.add_task(
        run_video_generation,
        job_id=job_id,
        topic=request.topic,
        language=request.language
    )

    return job_manager.get_job(job_id)

@router.get("/jobs/{job_id}", response_model=JobStatus)
async def get_job_status(job_id: str):
    """Get job status and progress"""
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

@router.get("/jobs", response_model=List[JobStatus])
async def list_jobs():
    """List all jobs"""
    return job_manager.list_jobs()

@router.delete("/jobs/{job_id}")
async def cancel_job(job_id: str):
    """Cancel a running job"""
    success = job_manager.cancel_job(job_id)
    if not success:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"status": "cancelled"}

@router.get("/videos/{job_id}")
async def download_video(job_id: str):
    """Download completed video"""
    job = job_manager.get_job(job_id)
    if not job or job["status"] != "completed":
        raise HTTPException(status_code=404, detail="Video not ready")

    video_path = Path(job["output_files"]["final_mp4"])
    if not video_path.exists():
        raise HTTPException(status_code=404, detail="Video file not found")

    return FileResponse(video_path, filename=video_path.name)

async def run_video_generation(job_id: str, topic: str, language: str):
    """Background task for video generation"""
    try:
        composer = VideoComposer(llm=get_llm_provider(), config=get_config())
        await composer.execute({
            "job_id": job_id,
            "topic": topic,
            "language": language
        })
        job_manager.mark_completed(job_id)
    except Exception as e:
        job_manager.mark_failed(job_id, str(e))
```

**Job Manager** (`server/job_manager.py`):
```python
from typing import Dict, List
import uuid
from datetime import datetime
import asyncio

class JobManager:
    """In-memory job queue and state management"""

    def __init__(self):
        self.jobs: Dict[str, Dict] = {}
        self.checkpoint_events: Dict[str, asyncio.Event] = {}

    def create_job(self, job_id: str, topic: str, language: str):
        """Create a new job"""
        self.jobs[job_id] = {
            "job_id": job_id,
            "topic": topic,
            "language": language,
            "status": "queued",
            "progress": 0.0,
            "current_step": "research",
            "message": "Job queued",
            "error": None,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "output_files": {},
            "checkpoint_pending": None
        }
        self.checkpoint_events[job_id] = None

    def update_progress(self, job_id: str, progress: float, step: str, message: str):
        """Update job progress"""
        if job_id in self.jobs:
            self.jobs[job_id].update({
                "progress": progress,
                "current_step": step,
                "message": message,
                "updated_at": datetime.now().isoformat()
            })

    async def request_approval(self, job_id: str, checkpoint_type: str, data: Any):
        """Request human approval at checkpoint"""
        event = asyncio.Event()
        self.checkpoint_events[job_id] = event
        self.jobs[job_id]["checkpoint_pending"] = {
            "type": checkpoint_type,
            "data": data
        }
        self.update_progress(job_id, self.jobs[job_id]["progress"],
                         self.jobs[job_id]["current_step"],
                         f"Awaiting approval: {checkpoint_type}")

        # Wait for approval
        await event.wait()

    def approve_checkpoint(self, job_id: str, approved: bool = True, feedback: str = None):
        """Approve or reject checkpoint"""
        event = self.checkpoint_events.get(job_id)
        if event:
            self.jobs[job_id]["checkpoint_pending"] = None
            self.jobs[job_id]["checkpoint_feedback"] = feedback
            if approved:
                event.set()  # Resume workflow
            # If not approved, workflow will handle feedback and retry

    def get_job(self, job_id: str) -> Optional[Dict]:
        """Get job by ID"""
        return self.jobs.get(job_id)

    def list_jobs(self) -> List[Dict]:
        """List all jobs"""
        return list(self.jobs.values())

    def cancel_job(self, job_id: str) -> bool:
        """Cancel a job"""
        if job_id in self.jobs:
            self.jobs[job_id]["status"] = "cancelled"
            self.jobs[job_id]["message"] = "Job cancelled"
            event = self.checkpoint_events.get(job_id)
            if event:
                event.set()  # Unpause workflow so it can exit
            return True
        return False

    def mark_completed(self, job_id: str):
        """Mark job as completed"""
        if job_id in self.jobs:
            self.jobs[job_id]["status"] = "completed"
            self.jobs[job_id]["progress"] = 100.0
            self.jobs[job_id]["message"] = "Video generation completed"

    def mark_failed(self, job_id: str, error: str):
        """Mark job as failed"""
        if job_id in self.jobs:
            self.jobs[job_id]["status"] = "failed"
            self.jobs[job_id]["error"] = error
            self.jobs[job_id]["message"] = f"Error: {error}"
```

**Checkpoint Handler** (`server/checkpoint.py`):
```python
class CheckpointManager:
    """Handle human-in-the-loop checkpoints"""

    async def request_approval(self, job_id: str, checkpoint_type: str, data: Any):
        """Request approval from CLI client"""
        job_manager = get_job_manager()
        job = job_manager.get_job(job_id)

        # CLI polls job status, sees checkpoint_pending
        # CLI prompts user: "APPROVED", "REVISE: feedback", or "CANCEL"
        # CLI sends approval via POST /api/v1/jobs/{id}/approve

        # Wait for approval event
        await job_manager.request_approval(job_id, checkpoint_type, data)

    def handle_feedback(self, job_id: str, feedback: str):
        """Process revision feedback and retry phase"""
        # This will be implemented to retry specific phase with feedback
        pass
```

---

### 5. CLI Client

**Main Entry Point** (`cli/main.py`):
```python
import click
from .client import APIClient
from .ui import display_progress, prompt_approval

@click.group()
def cli():
    """OhMyManim CLI"""
    pass

@cli.command()
@click.argument("topic")
@click.option("--language", default="en", help="Language (en, ta)")
@click.option("--server", default="http://localhost:8080", help="Server URL")
async def create(topic: str, language: str, server: str):
    """Create a new video"""
    client = APIClient(server)

    # Start job
    job = await client.generate(topic, language)
    click.echo(f"Job started: {job['job_id']}")

    # Poll progress
    while True:
        status = await client.get_status(job['job_id'])

        # Check for checkpoint
        if status.get('checkpoint_pending'):
            checkpoint = status['checkpoint_pending']
            decision = prompt_approval(checkpoint['type'], checkpoint['data'])

            if decision == "CANCEL":
                await client.cancel(job['job_id'])
                click.echo("Job cancelled")
                return
            else:
                await client.approve(job['job_id'], approved=True, feedback=decision)
                click.echo("Continuing...")

        # Display progress
        display_progress(status)

        if status['status'] in ['completed', 'failed', 'cancelled']:
            break

        await asyncio.sleep(2)  # Poll every 2 seconds

    # Download if completed
    if status['status'] == 'completed':
        await client.download(job['job_id'], f"{topic}_final.mp4")
        click.echo(f"✅ Video saved to {topic}_final.mp4")

@cli.command()
@click.argument("job_id")
@click.option("--server", default="http://localhost:8080", help="Server URL")
async def status(job_id: str, server: str):
    """Check job status"""
    client = APIClient(server)
    job = await client.get_status(job_id)
    display_progress(job)

@cli.command()
@click.argument("job_id")
@click.option("--output", help="Output file path")
@click.option("--server", default="http://localhost:8080", help="Server URL")
async def download(job_id: str, output: str, server: str):
    """Download completed video"""
    client = APIClient(server)
    await client.download(job_id, output or f"{job_id}.mp4")
    click.echo(f"✅ Video saved to {output}")

if __name__ == '__main__':
    cli()
```

**API Client** (`cli/client.py`):
```python
import httpx
from typing import List

class APIClient:
    """HTTP client for OhMyManim server"""

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip('/')
        self.client = httpx.AsyncClient(timeout=300.0)  # 5 min timeout

    async def generate(self, topic: str, language: str = "en") -> Dict:
        """Start video generation"""
        response = await self.client.post(
            f"{self.base_url}/api/v1/generate",
            json={"topic": topic, "language": language}
        )
        response.raise_for_status()
        return response.json()

    async def get_status(self, job_id: str) -> Dict:
        """Get job status"""
        response = await self.client.get(f"{self.base_url}/api/v1/jobs/{job_id}")
        response.raise_for_status()
        return response.json()

    async def list_jobs(self) -> List[Dict]:
        """List all jobs"""
        response = await self.client.get(f"{self.base_url}/api/v1/jobs")
        response.raise_for_status()
        return response.json()

    async def approve(self, job_id: str, approved: bool, feedback: str = None):
        """Approve/reject checkpoint"""
        response = await self.client.post(
            f"{self.base_url}/api/v1/jobs/{job_id}/approve",
            json={"approved": approved, "feedback": feedback}
        )
        response.raise_for_status()
        return response.json()

    async def cancel(self, job_id: str):
        """Cancel job"""
        response = await self.client.delete(f"{self.base_url}/api/v1/jobs/{job_id}")
        response.raise_for_status()
        return response.json()

    async def download(self, job_id: str, output_path: str):
        """Download video"""
        response = await self.client.get(
            f"{self.base_url}/api/v1/videos/{job_id}"
        )
        response.raise_for_status()

        with open(output_path, 'wb') as f:
            f.write(response.content)
```

**UI Helpers** (`cli/ui.py`):
```python
from rich.console import Console
from rich.progress import Progress, Bar, SpinnerColumn, TextColumn
import time

console = Console()

def display_progress(job: Dict):
    """Display job progress in terminal"""
    status = job['status']
    progress = job['progress']
    message = job['message']
    step = job['current_step']

    if status == 'completed':
        console.print(f"✅ {message}", style="green")
    elif status == 'failed':
        console.print(f"❌ {job.get('error', 'Unknown error')}", style="red")
    elif status == 'cancelled':
        console.print("⏹ Job cancelled", style="yellow")
    else:
        console.print(f"⏳ [{step.upper()}] {message} ({progress:.1f}%)")

def prompt_approval(checkpoint_type: str, data: str) -> str:
    """Prompt user for checkpoint approval"""
    console.print(f"\n{'='*60}")
    console.print(f"📋 CHECKPOINT: {checkpoint_type}", style="cyan")
    console.print(f"{'='*60}\n")
    console.print(data)
    console.print(f"\n{'='*60}\n")

    choice = console.input(
        "[cyan]Action?[/cyan] [green]APPROVED[/green] / [yellow]REVISE: feedback[/yellow] / [red]CANCEL[/red]: "
    ).strip().upper()

    if choice == "CANCEL":
        return "CANCEL"
    elif choice.startswith("REVISE"):
        return choice  # Keep feedback
    else:
        return "APPROVED"
```

---

## Data Flow

### Complete Workflow

```
1. User Request (CLI)
   ohmymanim-cli create "Explain quantum computing"

2. API Call
   POST /api/v1/generate
   → JobManager.create_job()

3. Background Task Started
   run_video_generation(job_id, topic, language)

4. Phase 1: Research
   VideoComposer → ResearchAgent.execute()
   → Web research via LLM
   → Save {topic}_research.md
   → JobManager.update_progress(0-20%)

5. Checkpoint 1
   JobManager.request_approval("research_review")
   → CLI polls, sees checkpoint_pending
   → CLI prompts user: "APPROVED?"
   → User types "APPROVED"
   → POST /api/v1/jobs/{id}/approve

6. Phase 2: Scene Planning
   VideoComposer → ScriptAgent.execute()
   → LLM generates scenes
   → Save {topic}_scenes.md
   → JobManager.update_progress(20-40%)

7. Checkpoint 2
   → User reviews scenes, approves

8. Phase 3: Audio Generation
   VideoComposer → TTSAgent.execute()
   → gTTS generates fragments
   → Extract durations via ffprobe
   → Concatenate → {topic}_narration.mp3
   → JobManager.update_progress(40-50%)

9. Phase 4: Manim Generation
   VideoComposer → ManimAgent.execute()
   FOR each scene:
     → LLM generates Manim code
     → REPL loop (compile → fix if error)
     → Compile successful → .mp4
   → Concatenate scenes
   → JobManager.update_progress(50-90%)

10. Checkpoint 3
    → User watches preview, approves

11. Phase 5: Merge
    VideoComposer → VideoAgent.execute()
    → Verify durations match (±2s)
    → FFmpeg merge → {topic}_final.mp4
    → JobManager.update_progress(90-100%)

12. Completion
    → JobManager.mark_completed()
    → CLI downloads video
```

---

## Configuration

**Environment Variables** (`.env`):
```bash
# LLM Provider
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o

# Server
SERVER_HOST=0.0.0.0
SERVER_PORT=8080

# TTS
TTS_LANGUAGE=en

# Output
OUTPUT_DIR=ManimVideos

# Video
VIDEO_DURATION_SECONDS=60
VIDEO_RESOLUTION=480p15
```

**Config Loading** (`config.py`):
```python
from dotenv import load_dotenv
import os

load_dotenv()

class Config:
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
    # ... other config

    @classmethod
    def validate(cls):
        """Validate required config"""
        if cls.LLM_PROVIDER == "openai" and not cls.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY required for OpenAI provider")
        # ... other validations

def get_config() -> Config:
    Config.validate()
    return Config()
```

---

## Error Handling

### LLM Errors
- Exponential backoff retry (1s, 2s, 4s)
- Max 3 retries
- Log error, mark job failed if all retries exhausted

### Manim Compilation Errors
- REPL loop: max 3 attempts per scene
- Send error + code to LLM for fix
- If all retries fail: skip scene or abort job (configurable)

### FFmpeg Errors
- Validate inputs before execution
- Check file existence
- Parse stderr for actionable errors

### Job Errors
- Catch exceptions in background task
- Mark job failed with error message
- CLI displays error to user

---

## Logging

**Logging Setup** (`utils/logging.py`):
```python
import logging
import sys

def setup_logging(level: str = "INFO"):
    """Configure application logging"""
    logging.basicConfig(
        level=getattr(logging, level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler("ohmymanim.log"),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger("ohmymanim")
```

---

## Testing Strategy

### Unit Tests
- LLM provider abstraction (mock LLM responses)
- TTS duration extraction
- FFmpeg wrapper functions
- Job manager state transitions

### Integration Tests
- Agent orchestration with mock LLM
- API endpoint responses
- CLI commands with test server

### End-to-End Tests
- Full workflow with test topic
- Checkpoint approval flow
- Video download

---

## Deployment

### Development
```bash
# Install dependencies
pip install -e .

# Start server
ohmymanim-server

# In another terminal
ohmymanim-cli create "test topic"
```

### Production
```bash
# System deps
apt-get install ffmpeg libcairo2-dev libpango1.0-dev texlive*

# Python deps
pip install -r requirements.txt

# Start server with uvicorn
uvicorn ohmymanim.server.app:app --host 0.0.0.0 --port 8080
```

---

## Batch Processing Design (Future Enhancement)

### Use Cases
- Generate multiple videos from a topic list
- Process daily news briefs into videos automatically
- Queue-based video generation with priority

### Batch API Endpoints
```bash
# Create batch job
POST /api/v1/batch
{
  "topics": [
    {"topic": "Topic 1", "language": "en"},
    {"topic": "Topic 2", "language": "ta"},
    {"topic": "Topic 3"}
  ],
  "priority": "normal"  # or "high"
}

# Get batch status
GET /api/v1/batch/{batch_id}

# List all batches
GET /api/v1/batches
```

### Batch Processing Architecture
```
Batch Request
    ↓
Batch Queue (priority-sorted)
    ↓
Worker Pool (N workers)
    ↓
Individual Video Jobs
    ↓
Completion Handler
    ↓
Batch Complete Notification
```

---

## Implementation Roadmap

### Phase 1: Foundation (Week 1-2)
**Goal**: Basic working pipeline

1. **Project Setup**
   - [ ] Create pyproject.toml with dependencies
   - [ ] Set up directory structure
   - [ ] Configure logging

2. **LLM Provider Layer**
   - [ ] Abstract base class
   - [ ] OpenAI provider
   - [ ] Anthropic provider
   - [ ] Ollama provider
   - [ ] Factory pattern

3. **Basic CLI**
   - [ ] Click CLI setup
   - [ ] Config loading
   - [ ] Basic commands

**Deliverable**: `python -m ohmymanim --help` works

### Phase 2: Core Pipeline (Week 2-3)
**Goal**: End-to-end video generation

4. **Research Agent**
   - [ ] Topic analysis
   - [ ] Scene structure generation
   - [ ] Research output format

5. **Script Agent**
   - [ ] Scene-by-scene breakdown
   - [ ] Timing calculation
   - [ ] Narration text generation

6. **TTS Agent**
   - [ ] gTTS integration
   - [ ] Duration extraction
   - [ ] Audio concatenation

7. **Manim Agent**
   - [ ] Code generation prompts
   - [ ] Anti-overlap rules enforcement
   - [ ] Color safety

8. **Video Agent**
   - [ ] FFmpeg concatenation
   - [ ] Audio-video merge
   - [ ] Duration verification

**Deliverable**: `python -m ohmymanim create "topic"` produces final video

### Phase 3: Server & Jobs (Week 3-4)
**Goal**: Server mode with job management

9. **FastAPI Server**
   - [ ] API endpoints
   - [ ] Job manager (in-memory)
   - [ ] Progress tracking

10. **CLI Client**
    - [ ] API client
    - [ ] Progress polling
    - [ ] Video download

11. **Human Checkpoints**
    - [ ] Checkpoint system
    - [ ] Approval flow
    - [ ] Revision handling

**Deliverable**: Server + CLI with job queue

### Phase 4: Reliability (Week 4-5)
**Goal**: Production-ready

12. **REPL Loop**
    - [ ] Error detection
    - [ ] LLM-based fixing
    - [ ] Retry logic (3 attempts)

13. **Context Propagation**
    - [ ] Scene-to-scene continuity
    - [ ] Visual state passing

14. **Error Handling**
    - [ ] Graceful degradation
    - [ ] Retry with backoff
    - [ ] Error reporting

**Deliverable**: Robust pipeline with self-healing

### Phase 5: Enhancements (Week 5+)
**Goal**: Features and polish

15. **Batch Processing**
    - [ ] Batch API
    - [ ] Priority queue
    - [ ] Worker pool

16. **Template Library**
    - [ ] Scene templates
    - [ ] Visual styles

17. **Multi-language**
    - [ ] Tamil support
    - [ ] Other languages

---

## Input/Output Formats

### Input (CLI/API)
```bash
# Simple
ohmymanim create "Photosynthesis"

# With options
ohmymanim create "Photosynthesis" --duration 2min --lang ta --quality qm

# API
POST /api/v1/generate
{
  "topic": "Photosynthesis",
  "duration_seconds": 120,
  "language": "ta",
  "quality": "qm"
}
```

### Output Files
```
ManimVideos/
├── {topic_slug}/
│   ├── research.md           # Research notes
│   ├── scenes.md             # Scene breakdown with timing
│   ├── narration.txt         # Full narration text
│   ├── narration.mp3         # Generated audio
│   ├── video.py              # Manim script
│   ├── scenes/
│   │   ├── scene_001.mp4     # Individual scene videos
│   │   ├── scene_002.mp4
│   │   └── ...
│   ├── video_silent.mp4     # Concatenated silent video
│   └── final.mp4             # Final video with audio
```

### Scene Format (scenes.md)
```markdown
# Topic: Photosynthesis
# Duration: 120s
# Scenes: 3
# Language: en

## Scene 1: Introduction (0-40s)
- Narration: Welcome to our exploration of photosynthesis...
- Visual: Title "Photosynthesis" with sunlight animation
- Duration: 40s
- Audio Start: 0
- Audio End: 40

## Scene 2: The Process (40-80s)
- Narration: Now let's understand how plants convert sunlight...
- Visual: Diagram showing light reaction
- Duration: 40s
- Audio Start: 40
- Audio End: 80

## Scene 3: Summary (80-120s)
- Narration: In conclusion, photosynthesis is essential...
- Visual: Summary with key points
- Duration: 40s
- Audio Start: 80
- Audio End: 120
```

---

## Configuration

### Environment Variables
```bash
# Required
LLM_PROVIDER=openai|anthropic|ollama

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o

# Anthropic
CLAUDE_API_KEY=sk-ant-...
CLAUDE_MODEL=claude-3-5-sonnet-20241022

# Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1

# Server
SERVER_HOST=0.0.0.0
SERVER_PORT=8080

# TTS
TTS_LANGUAGE=en

# Output
OUTPUT_DIR=ManimVideos
```

---

*Document Version: 1.1*
*Last Updated: 2026-03-15*
*Status: Architecture Complete - Implementation Ready*
