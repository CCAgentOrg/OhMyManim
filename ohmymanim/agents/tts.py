"""TTS Agent - Audio generation."""

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import Agent, AgentContext, AgentResult


class TTSAgent(Agent):
    """TTS agent for generating audio narration.
    
    Uses gTTS to generate audio from narration text,
    with duration tracking per scene for sync.
    """
    
    def __init__(self, llm=None, config: Optional[Dict] = None, callbacks: Optional[Dict] = None):
        super().__init__(llm, config, callbacks)
        self.language = config.get("language", "en") if config else "en"
        self.tts_provider = None
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """Execute TTS generation phase.
        
        Args:
            context: Context with scenes data
            
        Returns:
            AgentResult with audio data
        """
        self.info("Starting TTS generation...")
        self.update_progress(0, "Generating audio...", "tts")
        
        # Check if we have valid scenes data from script agent
        if not context.scenes or not isinstance(context.scenes, dict):
            return AgentResult.error(
                error="No valid script data available",
                message="Script generation failed or returned invalid data. "
                        "Cannot generate audio without scene information."
            )
        
        try:
            # Initialize TTS provider
            await self._init_tts_provider()
            
            if not self.tts_provider:
                return AgentResult.error(
                    error="TTS provider not available",
                    message="Failed to initialize TTS"
                )
            
            # Generate audio for each scene
            scenes = context.scenes.get("scenes", [])
            if not scenes:
                return AgentResult.error(
                    error="No scenes to generate audio for",
                    message="Script agent returned empty scenes list"
                )
            audio_data = await self._generate_audio_fragments(
                scenes=scenes,
                topic=context.topic,
                language=context.language
            )
            
            # Concatenate all fragments
            final_audio_path = await self._concatenate_audio(
                audio_data["fragments"],
                context.topic
            )
            
            # Save narration text
            narration_path = await self._save_narration(scenes, context.topic)
            
            # Update context
            context.update(
                audio=audio_data,
                narration_txt_path=narration_path,
                narration_mp3_path=final_audio_path
            )
            
            self.update_progress(100, "Audio generation complete", "tts")
            self.info(f"Generated {len(scenes)} audio fragments")
            
            return AgentResult.ok(
                data={
                    "audio_path": final_audio_path,
                    "durations": audio_data["durations"],
                    "narration_path": narration_path,
                    "total_duration": audio_data["total_duration"]
                },
                message="Audio generated successfully"
            )
            
        except Exception as e:
            return await self.handle_error(e, context)
    
    async def _init_tts_provider(self) -> None:
        """Initialize TTS provider."""
        try:
            from ohmymanim.tts.gtts import GTTSProvider
            self.tts_provider = GTTSProvider(language=self.language)
        except ImportError as e:
            self.error(f"Failed to import TTS provider: {e}")
            self.tts_provider = None
    
    async def _generate_audio_fragments(
        self,
        scenes: List[Dict],
        topic: str,
        language: str
    ) -> Dict[str, Any]:
        """Generate audio for each scene.
        
        Args:
            scenes: List of scene dictionaries
            topic: Video topic
            language: Language code
            
        Returns:
            Audio data with fragments and durations
        """
        fragments = []
        durations = {}
        output_dir = Path("ManimVideos") / self._slugify(topic) / "audio_fragments"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        for i, scene in enumerate(scenes):
            # Skip invalid scene entries
            if not isinstance(scene, dict):
                self.warning(f"Scene {i+1} is not a dictionary, skipping")
                continue
            
            narration = scene.get("narration", "")
            if not narration:
                continue
            
            self.update_progress(
                (i / len(scenes)) * 80,
                f"Generating audio for scene {i+1}/{len(scenes)}",
                "tts"
            )
            
            # Generate audio
            fragment_path = output_dir / f"fragment_{i+1:03d}.mp3"
            try:
                self.tts_provider.generate(narration, str(fragment_path), language)
                
                # Get duration
                duration = self.tts_provider.get_duration(str(fragment_path))
                durations[i + 1] = duration
                fragments.append(str(fragment_path))
                
                self.info(f"Scene {i+1}: {duration:.2f}s")
                
            except Exception as e:
                self.error(f"Failed to generate audio for scene {i+1}: {e}")
        
        total_duration = sum(durations.values())
        
        return {
            "fragments": fragments,
            "durations": durations,
            "total_duration": total_duration
        }
    
    async def _concatenate_audio(self, fragments: List[str], topic: str) -> str:
        """Concatenate audio fragments into single file.
        
        Args:
            fragments: List of audio file paths
            topic: Video topic
            
        Returns:
            Path to concatenated audio file
        """
        if not fragments:
            raise ValueError("No audio fragments to concatenate")
        
        if len(fragments) == 1:
            return fragments[0]
        
        # Use ffmpeg to concatenate
        try:
            from ohmymanim.ffmpeg.concat import concatenate_audio
            
            output_dir = Path("ManimVideos") / self._slugify(topic)
            output_path = output_dir / "narration.mp3"
            
            success = concatenate_audio(fragments, str(output_path))
            
            if success:
                return str(output_path)
            else:
                # Fallback: just return first fragment
                return fragments[0]
                
        except Exception as e:
            self.error(f"Audio concatenation failed: {e}")
            return fragments[0]
    
    async def _save_narration(self, scenes: List[Dict], topic: str) -> str:
        """Save narration text to file.
        
        Args:
            scenes: List of scene dictionaries
            topic: Video topic
            
        Returns:
            Path to narration file
        """
        output_dir = Path("ManimVideos") / self._slugify(topic)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Combine all narration
        narration_lines = []
        for scene in scenes:
            if not isinstance(scene, dict):
                continue
            narration = scene.get("narration", "")
            if narration:
                narration_lines.append(narration)
        
        narration_text = "\n\n".join(narration_lines)
        
        # Save file
        file_path = output_dir / "narration.txt"
        file_path.write_text(narration_text)
        
        self.info(f"Saved narration to: {file_path}")
        return str(file_path)
    
    def _slugify(self, text: str) -> str:
        """Convert text to URL-safe slug."""
        slug = re.sub(r'[^\w\s-]', '', text.lower())
        slug = re.sub(r'[-\s]+', '-', slug)
        return slug.strip('-')
