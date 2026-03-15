"""Manim Agent - Code generation and compilation with REPL integration."""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from .base import Agent, AgentContext, AgentResult
from ohmymanim.manim.repl import ManimREPL, REPLContext


@dataclass
class SceneCompilationResult:
    """Result of scene compilation."""
    scene_number: int
    success: bool
    video_path: Optional[str] = None
    error: Optional[str] = None
    repl_context: Optional[REPLContext] = None
    attempts: int = 0


@dataclass 
class CompilationReport:
    """Full compilation report for all scenes."""
    total_scenes: int
    successful_scenes: int = 0
    failed_scenes: int = 0
    scene_results: List[SceneCompilationResult] = field(default_factory=list)
    
    @property
    def all_successful(self) -> bool:
        return self.failed_scenes == 0


class ManimAgent(Agent):
    """Manim agent for generating and compiling video animations.
    
    Generates Manim Python code from scene descriptions,
    compiles with REPL loop for error fixing.
    """
    
    def __init__(self, llm=None, config: Optional[Dict] = None, callbacks: Optional[Dict] = None):
        super().__init__(llm, config, callbacks)
        self.max_repl_attempts = config.get("max_repl_attempts", 5) if config else 5
        self.quality = config.get("quality", "qm") if config else "qm"
        self.repl = ManimREPL(llm=llm, max_attempts=self.max_repl_attempts)
        self._compilation_report: Optional[CompilationReport] = None
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """Execute Manim code generation and compilation.
        
        Args:
            context: Context with scenes and audio durations
            
        Returns:
            AgentResult with video data
        """
        self.info("Starting Manim generation...")
        self.update_progress(0, "Generating Manim code...", "manim")
        
        try:
            scenes = context.scenes.get("scenes", [])
            audio_durations = context.audio.get("durations", {})
            topic = context.topic
            
            # Generate Manim script
            manim_script = await self._generate_manim_script(
                scenes=scenes,
                audio_durations=audio_durations,
                topic=topic
            )
            
            # Save script
            script_path = await self._save_manim_script(manim_script, topic)
            
            # Compile video scenes
            video_paths = await self._compile_scenes(
                manim_script=manim_script,
                topic=topic,
                num_scenes=len(scenes)
            )
            
            # Concatenate video scenes
            final_video_path = await self._concatenate_videos(video_paths, topic)
            
            # Update context
            context.update(
                video={
                    "script": manim_script,
                    "scenes": video_paths,
                    "final_path": final_video_path
                },
                manim_script_path=script_path
            )
            
            self.update_progress(100, "Manim generation complete", "manim")
            self.info(f"Generated video: {final_video_path}")
            
            return AgentResult.ok(
                data={
                    "video_path": final_video_path,
                    "script_path": script_path,
                    "num_scenes": len(video_paths)
                },
                message="Video generated successfully"
            )
            
        except Exception as e:
            return await self.handle_error(e, context)
    
    async def _generate_manim_script(
        self,
        scenes: List[Dict],
        audio_durations: Dict[int, float],
        topic: str
    ) -> str:
        """Generate complete Manim Python script.
        
        Args:
            scenes: List of scene dictionaries
            audio_durations: Duration per scene
            topic: Video topic
            
        Returns:
            Manim Python script
        """
        if not self.llm:
            return self._template_manim_script(scenes, topic)
        
        # Generate each scene's code
        scene_codes = []
        previous_context = None
        
        for i, scene in enumerate(scenes):
            self.update_progress(
                (i / len(scenes)) * 50,
                f"Generating code for scene {i+1}/{len(scenes)}",
                "manim"
            )
            
            scene_code = await self._generate_scene_code(
                scene=scene,
                scene_number=i + 1,
                audio_duration=audio_durations.get(i + 1),
                previous_context=previous_context,
                topic=topic
            )
            
            scene_codes.append(scene_code)
            previous_context = {
                "text": scene.get("narration", ""),
                "visual": scene.get("visual", ""),
                "code": scene_code
            }
        
        # Combine into single script
        return self._combine_scene_codes(scene_codes, topic)
    
    async def _generate_scene_code(
        self,
        scene: Dict,
        scene_number: int,
        audio_duration: Optional[float],
        previous_context: Optional[Dict],
        topic: str
    ) -> str:
        """Generate code for a single scene.
        
        Args:
            scene: Scene dictionary
            scene_number: Scene number
            audio_duration: Audio duration for timing
            previous_context: Previous scene's context
            topic: Video topic
            
        Returns:
            Manim scene code
        """
        system_prompt = self.get_prompt("manim_code")
        
        # Build context section
        context_section = ""
        if previous_context:
            context_section = f"""
PREVIOUS SCENE:
- Text: {previous_context.get('text', '')[:100]}
- Visual: {previous_context.get('visual', '')[:100]}

Maintain visual continuity with the previous scene."""
        
        # Audio timing section
        timing_section = ""
        if audio_duration:
            timing_section = f"""
CRITICAL: This scene has audio that lasts {audio_duration:.2f} seconds.
Your animation MUST fit within {audio_duration:.2f}s.
Use run_time and self.wait() to match the duration."""
        
        user_prompt = f"""Generate Manim code for this scene:

Scene: {scene.get('name', f'Scene {scene_number}')}
Narration: {scene.get('narration', '')}
Visual: {scene.get('visual', '')}

{context_section}
{timing_section}

CRITICAL RULES:
1. Use Scene class (not MovingCameraScene or ThreeDScene)
2. Use basic colors: WHITE, BLACK, RED, GREEN, BLUE, YELLOW, PURPLE, ORANGE, PINK, GRAY
3. NEVER use color variants like RED_A, ORANGE_D
4. ALWAYS FadeOut previous elements before showing new ones
5. For long text, use Paragraph() with width=11
6. For short text, use Text() with font_size=24-48

Output as JSON:
{{
    "content": "Python code",
    "class_name": "SceneName"
}}"""
        
        try:
            response = self.llm.chat_completion(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.5,
                max_tokens=2000
            )
            
            # Parse response
            code_data = self._parse_code_response(response)
            return code_data.get("content", "")
            
        except Exception as e:
            self.error(f"Failed to generate scene code: {e}")
            return self._template_scene_code(scene, scene_number)
    
    def _parse_code_response(self, response: str) -> Dict[str, Any]:
        """Parse LLM code response.
        
        Args:
            response: LLM response
            
        Returns:
            Code data dictionary
        """
        # Try to extract JSON
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        
        # Try to extract code block
        code_match = re.search(r'```python\n?(.*?)```', response, re.DOTALL)
        if code_match:
            return {
                "content": code_match.group(1),
                "class_name": "Scene"
            }
        
        # Return response as-is
        return {
            "content": response,
            "class_name": "Scene"
        }
    
    def _template_manim_script(self, scenes: List[Dict], topic: str) -> str:
        """Generate template-based Manim script.
        
        Args:
            scenes: List of scene dictionaries
            topic: Video topic
            
        Returns:
            Manim script
        """
        scene_codes = []
        
        for i, scene in enumerate(scenes):
            scene_code = self._template_scene_code(scene, i + 1)
            scene_codes.append(scene_code)
        
        return self._combine_scene_codes(scene_codes, topic)
    
    def _template_scene_code(self, scene: Dict, scene_number: int) -> str:
        """Generate template scene code.
        
        Args:
            scene: Scene dictionary
            scene_number: Scene number
            
        Returns:
            Scene code
        """
        name = scene.get("name", f"Scene{scene_number}")
        narration = scene.get("narration", "")[:50]
        
        return f'''class {name.replace(" ", "")}(Scene):
    def construct(self):
        title = Text("{name}", font_size=48).to_edge(UP)
        self.play(Write(title), run_time=1)
        self.wait(1)
        
        text = Text("{narration}...", font_size=24)
        self.play(FadeIn(text), run_time=0.5)
        self.wait(2)
        
        self.play(FadeOut(title), FadeOut(text), run_time=0.5)
'''
    
    def _combine_scene_codes(self, scene_codes: List[str], topic: str) -> str:
        """Combine scene codes into single script.
        
        Args:
            scene_codes: List of scene code strings
            topic: Video topic
            
        Returns:
            Complete Manim script
        """
        header = f"""from manim import *

# Topic: {topic}

"""
        return header + "\n\n".join(scene_codes)
    
    async def _save_manim_script(self, script: str, topic: str) -> str:
        """Save Manim script to file.
        
        Args:
            script: Manim Python code
            topic: Video topic
            
        Returns:
            Path to saved script
        """
        output_dir = Path("ManimVideos") / self._slugify(topic)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = output_dir / "video.py"
        file_path.write_text(script)
        
        self.info(f"Saved Manim script to: {file_path}")
        return str(file_path)
    
    async def _compile_scenes(
        self,
        manim_script: str,
        topic: str,
        num_scenes: int
    ) -> List[str]:
        """Compile Manim scenes to video.
        
        Args:
            manim_script: Manim Python code
            topic: Video topic
            num_scenes: Number of scenes
            
        Returns:
            List of video file paths
        """
        video_paths = []
        
        for i in range(num_scenes):
            self.update_progress(
                50 + (i / num_scenes) * 40,
                f"Compiling scene {i+1}/{num_scenes}",
                "manim"
            )
            
            # Compile this scene
            video_path = await self._compile_scene(
                manim_script=manim_script,
                scene_number=i + 1,
                topic=topic
            )
            
            if video_path:
                video_paths.append(video_path)
        
        return video_paths
    
    async def _compile_scene(
        self,
        manim_script: str,
        scene_number: int,
        topic: str
    ) -> Optional[str]:
        """Compile a single scene with REPL loop.
        
        Args:
            manim_script: Manim Python code
            scene_number: Scene number
            topic: Video topic
            
        Returns:
            Video file path or None
        """
        from ohmymanim.manim.compiler import compile_manim
        
        output_dir = Path("ManimVideos") / self._slugify(topic)
        output_dir.mkdir(parents=True, exist_ok=True)
        script_path = output_dir / f"scene_{scene_number:03d}.py"
        
        script_path.write_text(manim_script)
        
        def compile_wrapper(code: str, *args, **kwargs):
            return compile_manim(str(script_path), f"Scene{scene_number}", self.quality)
        
        video_path, error, repl_context = await self.repl.fix_and_compile(
            manim_script,
            compile_wrapper
        )
        
        if video_path and Path(video_path).exists():
            self.info(f"Scene {scene_number} compiled successfully")
            return video_path
        
        self.error(f"Scene {scene_number} failed after {len(repl_context.attempts)} attempts: {error}")
        return None
    
    async def _fix_manim_error(self, code: str, error: str) -> str:
        """Fix Manim code error using LLM.
        
        Args:
            code: Current Manim code
            error: Error message
            
        Returns:
            Fixed code
        """
        if not self.llm:
            return code
        
        system_prompt = self.get_prompt("manim_fix")
        user_prompt = f"""Fix this error:

ERROR: {error}

CODE:
{code}

Apply the same rules:
- Use Scene class
- Use basic colors only
- FadeOut before showing new elements"""

        try:
            response = self.llm.chat_completion(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.5,
                max_tokens=2000
            )
            
            code_data = self._parse_code_response(response)
            return code_data.get("content", code)
            
        except Exception:
            return code
    
    async def _concatenate_videos(self, video_paths: List[str], topic: str) -> str:
        """Concatenate scene videos into single video.
        
        Args:
            video_paths: List of video file paths
            topic: Video topic
            
        Returns:
            Path to concatenated video
        """
        if not video_paths:
            raise ValueError("No video paths to concatenate")
        
        if len(video_paths) == 1:
            return video_paths[0]
        
        try:
            from ohmymanim.ffmpeg.concat import concatenate_videos
            
            output_dir = Path("ManimVideos") / self._slugify(topic)
            output_path = output_dir / "video_silent.mp4"
            
            success = concatenate_videos(video_paths, str(output_path))
            
            if success:
                return str(output_path)
            else:
                return video_paths[0]
                
        except Exception as e:
            self.error(f"Video concatenation failed: {e}")
            return video_paths[0]
    
    def _slugify(self, text: str) -> str:
        """Convert text to URL-safe slug."""
        slug = re.sub(r'[^\w\s-]', '', text.lower())
        slug = re.sub(r'[-\s]+', '-', slug)
        return slug.strip('-')
