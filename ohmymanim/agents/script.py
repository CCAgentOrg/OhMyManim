"""Script Agent - Scene planning and script generation."""

import json
import re
from typing import Any, Dict, List, Optional
from pathlib import Path

from .base import Agent, AgentContext, AgentResult


class ScriptAgent(Agent):
    """Script agent for creating scene breakdowns and narration.
    
    Takes research data and generates a scene-by-scene breakdown
    with timing, narration, and visual descriptions.
    """
    
    def __init__(self, llm=None, config: Optional[Dict] = None, callbacks: Optional[Dict] = None):
        super().__init__(llm, config, callbacks)
        self.words_per_minute = config.get("words_per_minute", 150) if config else 150
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """Execute script generation phase.
        
        Args:
            context: Context with research data
            
        Returns:
            AgentResult with scenes data
        """
        self.info("Starting script generation...")
        self.update_progress(0, "Generating scenes...", "script")
        
        try:
            # Calculate number of scenes based on duration
            num_scenes = self._calculate_num_scenes(context.duration_seconds)
            
            # Generate scenes
            scenes_data = await self._generate_scenes(
                topic=context.topic,
                research=context.research,
                num_scenes=num_scenes,
                duration=context.duration_seconds,
                language=context.language
            )
            
            if not scenes_data:
                return AgentResult.error(
                    error="Failed to generate scenes",
                    message="LLM did not return valid scene data"
                )
            
            # Save scenes to file
            scenes_path = await self._save_scenes(scenes_data, context.topic)
            
            # Update context
            context.update(
                scenes=scenes_data,
                scenes_path=scenes_path
            )
            
            self.update_progress(100, "Script generation complete", "script")
            self.info(f"Generated {len(scenes_data.get('scenes', []))} scenes")
            
            return AgentResult.ok(
                data={
                    "scenes": scenes_data,
                    "scenes_path": scenes_path,
                    "num_scenes": len(scenes_data.get("scenes", []))
                },
                message="Script generated successfully"
            )
            
        except Exception as e:
            return await self.handle_error(e, context)
    
    def _calculate_num_scenes(self, duration_seconds: int) -> int:
        """Calculate optimal number of scenes.
        
        Args:
            duration_seconds: Total video duration
            
        Returns:
            Number of scenes
        """
        # Target 30-45 seconds per scene
        min_scene_duration = 30
        max_scene_duration = 45
        
        # Calculate
        num_scenes = duration_seconds // min_scene_duration
        
        # Clamp to reasonable range
        return max(2, min(num_scenes, 6))
    
    async def _generate_scenes(
        self,
        topic: str,
        research: Dict,
        num_scenes: int,
        duration: int,
        language: str = "en"
    ) -> Dict[str, Any]:
        """Generate scene breakdown using LLM.
        
        Args:
            topic: Video topic
            research: Research data
            num_scenes: Number of scenes to generate
            duration: Total duration in seconds
            language: Language code
            
        Returns:
            Scenes data dictionary
        """
        if not self.llm:
            return self._template_scenes(topic, num_scenes, duration)
        
        scene_duration = duration // num_scenes
        words_per_scene = (scene_duration / 60) * self.words_per_minute
        
        system_prompt = self.get_prompt("script")
        
        # Build research context
        research_summary = research.get("summary", "")
        key_points = research.get("key_points", [])
        narrative_hook = research.get("narrative_hook", "")
        
        user_prompt = f"""Create a video scene breakdown for this topic:

Topic: {topic}
Language: {language}
Duration: {duration} seconds ({num_scenes} scenes, ~{scene_duration}s each)
Words per scene: ~{words_per_scene}

Research Summary:
{research_summary}

Key Points:
{chr(10).join(f"- {p}" for p in key_points[:5])}

Narrative Hook:
{narrative_hook}

Requirements:
- Each scene should be {scene_duration-5} to {scene_duration} seconds
- Narration should be conversational and informative
- Include visual descriptions for each scene
- Match the language: {language}

Output as JSON with this exact structure:
{{
    "topic": "{topic}",
    "duration": {duration},
    "language": "{language}",
    "scenes": [
        {{
            "name": "Scene title",
            "start": 0,
            "end": {scene_duration},
            "narration": "Narration text...",
            "visual": "Visual description..."
        }}
    ]
}}

Return ONLY valid JSON, no additional text."""
        
        try:
            response = self.llm.chat_completion(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=3000
            )
            
            # Parse JSON response
            scenes_data = self._parse_scenes_response(response, topic, duration, num_scenes)
            return scenes_data
            
        except Exception as e:
            self.error(f"LLM script generation failed: {e}")
            return self._template_scenes(topic, num_scenes, duration)
    
    def _parse_scenes_response(
        self,
        response: str,
        topic: str,
        duration: int,
        num_scenes: int
    ) -> Dict[str, Any]:
        """Parse LLM response into scenes data.
        
        Args:
            response: LLM response text
            topic: Video topic
            duration: Total duration
            num_scenes: Expected number of scenes
            
        Returns:
            Scenes data dictionary
        """
        original_response = response
        
        # Try to extract JSON from markdown code block first
        code_block_match = re.search(r'```(?:json)?\s*\n(.*?)```', response, re.DOTALL)
        if code_block_match:
            response = code_block_match.group(1).strip()
        
        # Try to extract JSON
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group())
                self.info(f"Successfully parsed {len(data.get('scenes', []))} scenes")
                # Validate and fix scenes
                return self._validate_scenes(data, duration)
            except json.JSONDecodeError as e:
                self.warning(f"JSON parse failed: {e}")
                self.debug(f"Response content: {response[:500]}")
        
        # Log the original response for debugging
        self.warning(f"Failed to parse scenes, using template. Original response: {original_response[:200]}")
        
        # Fallback to template
        return self._template_scenes(topic, num_scenes, duration)
    
    def _validate_scenes(self, data: Dict, duration: int) -> Dict[str, Any]:
        """Validate and fix scenes data.
        
        Args:
            data: Parsed scenes data
            duration: Total duration
            
        Returns:
            Validated scenes data
        """
        scenes = data.get("scenes", [])
        topic = data.get("topic", "Unknown")
        
        # Convert string scenes to dictionaries
        converted_scenes = []
        for i, scene in enumerate(scenes):
            if isinstance(scene, str):
                # Convert string to scene dict
                converted_scenes.append({
                    "name": f"Scene {i+1}",
                    "narration": scene,
                    "visual": f"Display text about: {scene[:50]}...",
                    "start": i * (duration // max(len(scenes), 1)),
                    "end": (i + 1) * (duration // max(len(scenes), 1))
                })
            elif isinstance(scene, dict):
                converted_scenes.append(scene)
        
        scenes = converted_scenes
        
        # Ensure all scenes have required fields
        for i, scene in enumerate(scenes):
            if "narration" not in scene:
                scene["narration"] = f"Information about {topic}"
            if "visual" not in scene:
                scene["visual"] = "Display key information"
            if "name" not in scene:
                scene["name"] = f"Scene {i+1}"
        
        data["scenes"] = scenes
        
        # Ensure we have scenes
        if not scenes:
            return self._template_scenes(topic, 4, duration)
        
        # Fix timing if needed
        scene_duration = duration // len(scenes)
        for i, scene in enumerate(scenes):
            if "start" not in scene:
                scene["start"] = i * scene_duration
            if "end" not in scene:
                scene["end"] = (i + 1) * scene_duration
        
        return data
    
    def _template_scenes(self, topic: str, num_scenes: int, duration: int) -> Dict[str, Any]:
        """Generate template-based scenes when LLM unavailable.
        
        Args:
            topic: Video topic
            num_scenes: Number of scenes
            duration: Total duration
            
        Returns:
            Template scenes data
        """
        scene_duration = duration // num_scenes
        
        scenes = []
        for i in range(num_scenes):
            scenes.append({
                "name": f"Scene {i+1}",
                "start": i * scene_duration,
                "end": (i + 1) * scene_duration,
                "narration": f"This video explores {topic}.",
                "visual": f"Title text '{topic}' with relevant visuals."
            })
        
        return {
            "topic": topic,
            "duration": duration,
            "scenes": scenes
        }
    
    async def _save_scenes(self, scenes_data: Dict, topic: str) -> str:
        """Save scenes to markdown file.
        
        Args:
            scenes_data: Scenes content
            topic: Video topic
            
        Returns:
            Path to saved file
        """
        output_dir = Path("ManimVideos") / self._slugify(topic)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate markdown
        md_content = self._generate_scenes_markdown(scenes_data)
        
        # Save file
        file_path = output_dir / "scenes.md"
        file_path.write_text(md_content)
        
        self.info(f"Saved scenes to: {file_path}")
        return str(file_path)
    
    def _generate_scenes_markdown(self, data: Dict) -> str:
        """Generate markdown from scenes data.
        
        Args:
            data: Scenes dictionary
            
        Returns:
            Markdown string
        """
        lines = [
            f"# Topic: {data.get('topic', 'Unknown')}",
            f"# Duration: {data.get('duration', 60)}s",
            f"# Scenes: {len(data.get('scenes', []))}",
            f"# Language: {data.get('language', 'en')}",
            ""
        ]
        
        for scene in data.get("scenes", []):
            lines.extend([
                f"## Scene: {scene.get('name', 'Untitled')} ({scene.get('start', 0)}-{scene.get('end', 30)}s)",
                f"- Narration: {scene.get('narration', '')}",
                f"- Visual: {scene.get('visual', '')}",
                ""
            ])
        
        return "\n".join(lines)
    
    def _slugify(self, text: str) -> str:
        """Convert text to URL-safe slug."""
        slug = re.sub(r'[^\w\s-]', '', text.lower())
        slug = re.sub(r'[-\s]+', '-', slug)
        return slug.strip('-')
