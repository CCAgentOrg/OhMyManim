"""Video Composer - Main orchestrator for video generation."""

import asyncio
import logging
from typing import Any, Dict, List, Optional, Callable

from .base import Agent, AgentContext, AgentResult
from .research import ResearchAgent
from .script import ScriptAgent
from .tts import TTSAgent
from .manim import ManimAgent
from .video import VideoAgent


logger = logging.getLogger(__name__)


class VideoComposer:
    """Main orchestrator for video generation.
    
    Coordinates all agents in sequence:
    Research → Script → TTS → Manim → Video
    
    Supports callbacks for progress updates and human checkpoints.
    """
    
    def __init__(
        self,
        llm: Any = None,
        config: Optional[Dict] = None,
        callbacks: Optional[Dict[str, Callable]] = None
    ):
        """Initialize VideoComposer.
        
        Args:
            llm: LLM provider instance
            config: Configuration dictionary
            callbacks: Callback functions
                - on_progress(progress, message, step)
                - on_checkpoint(checkpoint_type, data) -> approval
        """
        self.llm = llm
        self.config = config or {}
        self.callbacks = callbacks or {}
        
        # Initialize agents
        self.agents = {
            "research": ResearchAgent(llm, config, callbacks),
            "script": ScriptAgent(llm, config, callbacks),
            "tts": TTSAgent(llm, config, callbacks),
            "manim": ManimAgent(llm, config, callbacks),
            "video": VideoAgent(llm, config, callbacks),
        }
    
    async def create_video(
        self,
        topic: str,
        duration_seconds: int = 60,
        language: str = "en",
        quality: str = "qm",
        checkpoint_enabled: bool = True
    ) -> AgentResult:
        """Create a video from topic to final output.
        
        Args:
            topic: Video topic
            duration_seconds: Target duration
            language: Language code
            quality: Video quality
            checkpoint_enabled: Enable human checkpoints
            
        Returns:
            AgentResult with final video path
        """
        logger.info(f"Starting video creation: {topic}")
        
        # Create context
        context = AgentContext(
            topic=topic,
            duration_seconds=duration_seconds,
            language=language
        )
        
        # Add quality to config for manim agent
        self.agents["manim"].quality = quality
        
        try:
            # Phase 1: Research
            self._emit_progress(0, "Starting research...", "research")
            result = await self._run_agent("research", context)
            if not result.success:
                return result
            
            # Checkpoint: After research
            if checkpoint_enabled:
                approval = await self._checkpoint("research", context)
                if not approval:
                    return AgentResult.error(
                        error="Research rejected",
                        message="User rejected research phase"
                    )
            
            # Phase 2: Script
            self._emit_progress(20, "Generating script...", "script")
            result = await self._run_agent("script", context)
            if not result.success:
                return result
            
            # Checkpoint: After scenes
            if checkpoint_enabled:
                approval = await self._checkpoint("scenes", context)
                if not approval:
                    return AgentResult.error(
                        error="Scenes rejected",
                        message="User rejected scene breakdown"
                    )
            
            # Phase 3: TTS
            self._emit_progress(40, "Generating audio...", "tts")
            result = await self._run_agent("tts", context)
            if not result.success:
                return result
            
            # Phase 4: Manim
            self._emit_progress(60, "Rendering video...", "manim")
            result = await self._run_agent("manim", context)
            if not result.success:
                return result
            
            # Checkpoint: After video
            if checkpoint_enabled:
                approval = await self._checkpoint("video", context)
                if not approval:
                    return AgentResult.error(
                        error="Video rejected",
                        message="User rejected video"
                    )
            
            # Phase 5: Merge
            self._emit_progress(90, "Merging final video...", "merge")
            result = await self._run_agent("video", context)
            if not result.success:
                return result
            
            # Complete
            self._emit_progress(100, "Video creation complete!", "complete")
            logger.info(f"Video created: {context.final_video_path}")
            
            return AgentResult.ok(
                data={
                    "final_video_path": context.final_video_path,
                    "research_path": context.research_path,
                    "scenes_path": context.scenes_path,
                    "narration_path": context.narration_txt_path,
                    "audio_path": context.narration_mp3_path,
                    "manim_script_path": context.manim_script_path,
                    "topic": topic,
                    "duration": duration_seconds,
                    "language": language
                },
                message=f"Video created successfully: {context.final_video_path}"
            )
            
        except Exception as e:
            logger.error(f"Video creation failed: {e}")
            return AgentResult.error(
                error=str(e),
                message=f"Video creation failed: {e}"
            )
    
    async def _run_agent(self, agent_name: str, context: AgentContext) -> AgentResult:
        """Run a single agent.
        
        Args:
            agent_name: Name of agent to run
            context: Shared context
            
        Returns:
            AgentResult
        """
        agent = self.agents.get(agent_name)
        if not agent:
            return AgentResult.error(
                error=f"Unknown agent: {agent_name}",
                message=f"Agent {agent_name} not found"
            )
        
        logger.info(f"Running agent: {agent_name}")
        
        try:
            result = await agent.execute(context)
            
            if not result.success:
                logger.error(f"Agent {agent_name} failed: {result.error}")
            
            return result
            
        except Exception as e:
            logger.error(f"Agent {agent_name} exception: {e}")
            return AgentResult.error(
                error=str(e),
                message=f"{agent_name} failed: {e}"
            )
    
    def _emit_progress(
        self,
        progress: float,
        message: str,
        step: str
    ) -> None:
        """Emit progress update through callback.
        
        Args:
            progress: Progress percentage
            message: Status message
            step: Current step
        """
        if "on_progress" in self.callbacks:
            try:
                self.callbacks["on_progress"](progress, message, step)
            except Exception as e:
                logger.warning(f"Progress callback error: {e}")
    
    async def _checkpoint(self, checkpoint_type: str, context: AgentContext) -> bool:
        """Handle human checkpoint.
        
        Args:
            checkpoint_type: Type of checkpoint
            context: Current context
            
        Returns:
            True if approved, False if rejected
        """
        if "on_checkpoint" not in self.callbacks:
            # No callback, auto-approve
            return True
        
        # Get checkpoint data
        checkpoint_data = self._get_checkpoint_data(checkpoint_type, context)
        
        try:
            # Call checkpoint callback
            approval = self.callbacks["on_checkpoint"](checkpoint_type, checkpoint_data)
            
            # Handle different approval formats
            if isinstance(approval, bool):
                return approval
            
            if isinstance(approval, str):
                return approval.upper() == "APPROVED"
            
            # Default: approve
            return True
            
        except Exception as e:
            logger.warning(f"Checkpoint callback error: {e}")
            # Default: approve on error
            return True
    
    def _get_checkpoint_data(self, checkpoint_type: str, context: AgentContext) -> Any:
        """Get data for checkpoint.
        
        Args:
            checkpoint_type: Type of checkpoint
            context: Current context
            
        Returns:
            Checkpoint data
        """
        if checkpoint_type == "research":
            return {
                "topic": context.topic,
                "summary": context.research.get("summary", "")[:500],
                "key_points": context.research.get("key_points", [])[:5]
            }
        
        elif checkpoint_type == "scenes":
            # Return scenes markdown path or content
            return {
                "scenes_path": context.scenes_path,
                "num_scenes": len(context.scenes.get("scenes", [])),
                "duration": context.duration_seconds
            }
        
        elif checkpoint_type == "video":
            return {
                "video_path": context.video.get("final_path"),
                "manim_script_path": context.manim_script_path
            }
        
        return {}
    
    def get_agent(self, name: str) -> Optional[Agent]:
        """Get a specific agent by name.
        
        Args:
            name: Agent name
            
        Returns:
            Agent instance or None
        """
        return self.agents.get(name)
    
    @property
    def agents_list(self) -> List[str]:
        """Get list of available agent names."""
        return list(self.agents.keys())
    
    async def run_research(self, topic: str) -> AgentResult:
        """Run research phase only.
        
        Args:
            topic: Video topic
            
        Returns:
            AgentResult with research data
        """
        context = AgentContext(topic=topic)
        return await self._run_agent("research", context)
    
    async def run_script(self, research_data: Dict[str, Any]) -> AgentResult:
        """Run script phase with research data.
        
        Args:
            research_data: Data from research phase
            
        Returns:
            AgentResult with script/scenes data
        """
        context = AgentContext(topic="", research=research_data)
        return await self._run_agent("script", context)
    
    async def run_tts(self, script_data: Dict[str, Any]) -> AgentResult:
        """Run TTS phase with script data.
        
        Args:
            script_data: Data from script phase
            
        Returns:
            AgentResult with audio data
        """
        context = AgentContext(topic="", scenes=script_data)
        return await self._run_agent("tts", context)
    
    async def run_manim(self, script_data: Dict[str, Any]) -> AgentResult:
        """Run Manim phase with script and audio data.
        
        Args:
            script_data: Data from script phase
            
        Returns:
            AgentResult with video data
        """
        context = AgentContext(topic="", scenes=script_data)
        return await self._run_agent("manim", context)
    
    async def run_video(self, video_data: Dict[str, Any]) -> AgentResult:
        """Run final video merge phase.
        
        Args:
            video_data: Data from Manim phase
            
        Returns:
            AgentResult with final video path
        """
        context = AgentContext(topic="", video=video_data)
        return await self._run_agent("video", context)
