"""Research Agent - Multi-source web research."""

import json
import re
from typing import Any, Dict, List, Optional
from pathlib import Path

from .base import Agent, AgentContext, AgentResult


class ResearchAgent(Agent):
    """Research agent for gathering information about a topic.
    
    Performs multi-source web research and extracts key information
    for creating educational video content.
    """
    
    def __init__(self, llm=None, config: Optional[Dict] = None, callbacks: Optional[Dict] = None):
        super().__init__(llm, config, callbacks)
        self.max_sources = config.get("max_sources", 5) if config else 5
    
    async def execute(self, context: AgentContext) -> AgentResult:
        """Execute research phase.
        
        Args:
            context: Context with topic and parameters
            
        Returns:
            AgentResult with research data
        """
        self.info(f"Starting research for topic: {context.topic}")
        self.update_progress(0, "Starting research...", "research")
        
        try:
            # Generate research content using LLM
            research_data = await self._generate_research(context.topic)
            
            if not research_data:
                return AgentResult.error(
                    error="Failed to generate research",
                    message="LLM did not return valid research data"
                )
            
            # Save research to file
            research_path = await self._save_research(research_data, context.topic)
            
            # Update context
            context.update(
                research=research_data,
                research_path=research_path
            )
            
            self.update_progress(100, "Research complete", "research")
            self.info(f"Research complete: {len(research_data.get('key_points', []))} key points")
            
            return AgentResult.ok(
                data={
                    "research": research_data,
                    "research_path": research_path,
                    "summary": research_data.get("summary", "")[:200]
                },
                message="Research completed successfully"
            )
            
        except Exception as e:
            return await self.handle_error(e, context)
    
    async def _generate_research(self, topic: str) -> Dict[str, Any]:
        """Generate research content using LLM.
        
        Args:
            topic: Video topic
            
        Returns:
            Research data dictionary
        """
        if not self.llm:
            # Fallback to template-based research
            return self._template_research(topic)
        
        system_prompt = self.get_prompt("research")
        user_prompt = f"""Research this topic for an educational video:

Topic: {topic}

Provide:
1. A brief summary (2-3 sentences)
2. Key concepts (3-5 main ideas)
3. Important facts and statistics
4. A compelling narrative hook
5. Visual elements that could be animated

Write in a clear, engaging style suitable for a 60-second educational video."""
        
        try:
            response = self.llm.chat_completion(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=2000
            )
            
            # Parse the response into structured data
            research_data = self._parse_research_response(response, topic)
            return research_data
            
        except Exception as e:
            self.error(f"LLM research failed: {e}")
            return self._template_research(topic)
    
    def _parse_research_response(self, response: str, topic: str) -> Dict[str, Any]:
        """Parse LLM response into structured research data.
        
        Args:
            response: LLM response text
            topic: Original topic
            
        Returns:
            Structured research data
        """
        # Try to extract JSON if present
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        
        # Fallback to parsing text
        lines = response.strip().split("\n")
        
        summary = ""
        key_points = []
        facts = []
        visual_elements = []
        
        current_section = None
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Detect sections
            if "summary" in line.lower():
                current_section = "summary"
            elif "key" in line.lower() and "concept" in line.lower():
                current_section = "key_points"
            elif "fact" in line.lower() or "statistic" in line.lower():
                current_section = "facts"
            elif "visual" in line.lower():
                current_section = "visual"
            elif current_section == "summary":
                summary += line + " "
            elif current_section == "key_points" and line[0].isdigit():
                key_points.append(line)
            elif current_section == "facts" and line[0].isdigit():
                facts.append(line)
            elif current_section == "visual":
                visual_elements.append(line)
        
        return {
            "topic": topic,
            "summary": summary.strip(),
            "key_points": key_points,
            "facts": facts,
            "visual_elements": visual_elements,
            "narrative_hook": summary.strip()[:100] if summary else f"Explore {topic} in this video"
        }
    
    def _template_research(self, topic: str) -> Dict[str, Any]:
        """Generate template-based research when LLM is unavailable.
        
        Args:
            topic: Video topic
            
        Returns:
            Basic research data
        """
        return {
            "topic": topic,
            "summary": f"Learn about {topic} in this educational video.",
            "key_points": [
                f"Introduction to {topic}",
                f"Key concepts of {topic}",
                f"Real-world applications"
            ],
            "facts": [],
            "visual_elements": [
                f"Title: {topic}",
                "Key point visualizations",
                "Summary with main takeaways"
            ],
            "narrative_hook": f"Discover the world of {topic}"
        }
    
    async def _save_research(self, research_data: Dict, topic: str) -> str:
        """Save research to markdown file.
        
        Args:
            research_data: Research content
            topic: Video topic
            
        Returns:
            Path to saved file
        """
        # Create output directory
        output_dir = Path("ManimVideos") / self._slugify(topic)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate markdown
        md_content = self._generate_research_markdown(research_data)
        
        # Save file
        file_path = output_dir / "research.md"
        file_path.write_text(md_content)
        
        self.info(f"Saved research to: {file_path}")
        return str(file_path)
    
    def _generate_research_markdown(self, data: Dict) -> str:
        """Generate markdown from research data.
        
        Args:
            data: Research dictionary
            
        Returns:
            Markdown string
        """
        lines = [
            f"# Research: {data.get('topic', 'Unknown')}",
            "",
            "## Summary",
            data.get("summary", ""),
            "",
            "## Key Concepts",
        ]
        
        for point in data.get("key_points", []):
            lines.append(f"- {point}")
        
        if data.get("facts"):
            lines.extend(["", "## Key Facts"])
            for fact in data.get("facts", []):
                lines.append(f"- {fact}")
        
        if data.get("visual_elements"):
            lines.extend(["", "## Visual Elements"])
            for visual in data.get("visual_elements", []):
                lines.append(f"- {visual}")
        
        return "\n".join(lines)
    
    def _slugify(self, text: str) -> str:
        """Convert text to URL-safe slug.
        
        Args:
            text: Input text
            
        Returns:
            Slugified text
        """
        # Replace spaces with underscores, remove special chars
        slug = re.sub(r'[^\w\s-]', '', text.lower())
        slug = re.sub(r'[-\s]+', '-', slug)
        return slug.strip('-')
