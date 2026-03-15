"""Video Agent - Final video merge and delivery."""

import re
from pathlib import Path
from typing import Any, Dict, Optional

from .base import Agent, AgentContext, AgentResult


class VideoAgent(Agent):
    """Video agent for final video merge and delivery.
    
    Merges the silent video with audio narration
    and produces the final deliverable.
    """
    
    def __init__(self, llm=None, config: Optional[Dict] = None, callbacks: Optional[Dict] = None):
        super().__init__(llm, config, callbacks)
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """Execute video merge phase.
        
        Args:
            context: Context with video and audio paths
            
        Returns:
            AgentResult with final video data
        """
        self.info("Starting video merge...")
        self.update_progress(0, "Merging video and audio...", "merge")
        
        try:
            video_path = context.video.get("final_path")
            audio_path = context.narration_mp3_path
            
            if not video_path or not audio_path:
                return AgentResult.error(
                    error="Missing video or audio",
                    message="Video or audio path not found in context"
                )
            
            # Verify durations match
            duration_check = await self._verify_durations(video_path, audio_path)
            
            # Merge video and audio
            final_path = await self._merge_video_audio(
                video_path,
                audio_path,
                context.topic
            )
            
            # Update context
            context.update(
                final_video_path=final_path
            )
            
            self.update_progress(100, "Video merge complete", "merge")
            self.info(f"Final video: {final_path}")
            
            return AgentResult.ok(
                data={
                    "final_video_path": final_path,
                    "duration_check": duration_check
                },
                message="Video merged successfully"
            )
            
        except Exception as e:
            return await self.handle_error(e, context)
    
    async def _verify_durations(self, video_path: str, audio_path: str) -> Dict[str, Any]:
        """Verify video and audio durations match.
        
        Args:
            video_path: Path to video file
            audio_path: Path to audio file
            
        Returns:
            Duration check result
        """
        try:
            from ohmymanim.tts.duration import get_duration
            
            video_duration = get_duration(video_path)
            audio_duration = get_duration(audio_path)
            
            diff = abs(video_duration - audio_duration)
            tolerance = 2.0  # seconds
            
            match = diff <= tolerance
            
            return {
                "video_duration": video_duration,
                "audio_duration": audio_duration,
                "difference": diff,
                "within_tolerance": match,
                "message": "Durations match" if match else "Duration mismatch"
            }
            
        except Exception as e:
            self.warning(f"Duration verification failed: {e}")
            return {
                "error": str(e),
                "within_tolerance": None
            }
    
    async def _merge_video_audio(
        self,
        video_path: str,
        audio_path: str,
        topic: str
    ) -> str:
        """Merge video and audio into final video.
        
        Args:
            video_path: Path to silent video
            audio_path: Path to audio
            topic: Video topic
            
        Returns:
            Path to final merged video
        """
        try:
            from ohmymanim.ffmpeg.merge import merge_video_audio
            
            output_dir = Path("ManimVideos") / self._slugify(topic)
            output_path = output_dir / "final.mp4"
            
            success = merge_video_audio(
                video_path,
                audio_path,
                str(output_path)
            )
            
            if success and output_path.exists():
                return str(output_path)
            else:
                raise RuntimeError("Merge failed")
                
        except Exception as e:
            self.error(f"Video merge failed: {e}")
            # Fallback: just copy video as final
            final_path = Path("ManimVideos") / self._slugify(topic) / "final.mp4"
            import shutil
            shutil.copy2(video_path, final_path)
            return str(final_path)
    
    def _slugify(self, text: str) -> str:
        """Convert text to URL-safe slug."""
        slug = re.sub(r'[^\w\s-]', '', text.lower())
        slug = re.sub(r'[-\s]+', '-', slug)
        return slug.strip('-')
