"""Abstract base class for all agents."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime
import logging


logger = logging.getLogger(__name__)


@dataclass
class AgentContext:
    """Context passed between agents during execution."""
    
    # Input parameters
    topic: str = ""
    language: str = "en"
    duration_seconds: int = 60
    
    # Output from each phase
    research: Dict[str, Any] = field(default_factory=dict)
    scenes: Dict[str, Any] = field(default_factory=dict)
    audio: Dict[str, Any] = field(default_factory=dict)
    video: Dict[str, Any] = field(default_factory=dict)
    
    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    # Files generated
    research_path: Optional[str] = None
    scenes_path: Optional[str] = None
    narration_txt_path: Optional[str] = None
    narration_mp3_path: Optional[str] = None
    manim_script_path: Optional[str] = None
    final_video_path: Optional[str] = None
    
    def update(self, **kwargs) -> None:
        """Update context with new values."""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        self.updated_at = datetime.now()


@dataclass
class AgentResult:
    """Result from agent execution."""
    
    success: bool
    data: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    message: str = ""
    
    @classmethod
    def ok(cls, data: Dict[str, Any] = None, message: str = "") -> "AgentResult":
        """Create a success result."""
        return cls(success=True, data=data or {}, message=message)
    
    @classmethod
    def error(cls, error: str, message: str = "") -> "AgentResult":
        """Create an error result."""
        return cls(success=False, error=error, message=message)


class Agent(ABC):
    """Abstract base class for all agents.
    
    Each agent has a specific responsibility in the video generation pipeline.
    Agents communicate through the AgentContext and return AgentResult.
    """
    
    def __init__(
        self,
        llm: Any = None,
        config: Optional[Dict[str, Any]] = None,
        callbacks: Optional[Dict[str, Any]] = None
    ):
        """Initialize the agent.
        
        Args:
            llm: LLM provider instance
            config: Agent configuration
            callbacks: Callback functions for progress updates
        """
        self.llm = llm
        self.config = config or {}
        self.callbacks = callbacks or {}
        self._logger = logging.getLogger(self.__class__.__name__)
    
    @abstractmethod
    async def execute(self, context: AgentContext) -> AgentResult:
        """Execute the agent's task.
        
        Args:
            context: Shared context between agents
            
        Returns:
            AgentResult with success status and data
        """
        pass
    
    def log(self, level: int, message: str) -> None:
        """Log a message."""
        self._logger.log(level, message)
    
    def info(self, message: str) -> None:
        """Log info message."""
        self.log(logging.INFO, message)
    
    def error(self, message: str) -> None:
        """Log error message."""
        self.log(logging.ERROR, message)
    
    def warning(self, message: str) -> None:
        """Log warning message."""
        self.log(logging.WARNING, message)
    
    def debug(self, message: str) -> None:
        """Log debug message."""
        self.log(logging.DEBUG, message)
    
    def update_progress(
        self,
        progress: float,
        message: str,
        step: Optional[str] = None
    ) -> None:
        """Update progress through callback.
        
        Args:
            progress: Progress percentage (0-100)
            message: Status message
            step: Current step name
        """
        if "on_progress" in self.callbacks:
            self.callbacks["on_progress"](
                progress=progress,
                message=message,
                step=step or self.__class__.__name__
            )
    
    async def handle_error(self, error: Exception, context: AgentContext) -> AgentResult:
        """Handle errors during execution.
        
        Args:
            error: The exception that occurred
            context: Current context
            
        Returns:
            Error result
        """
        self.error(f"Error: {error}")
        return AgentResult.error(
            error=str(error),
            message=f"{self.__class__.__name__} failed: {error}"
        )
    
    def get_prompt(self, template_name: str) -> str:
        """Load a prompt template.
        
        Args:
            template_name: Name of the prompt template
            
        Returns:
            Prompt template string
        """
        # Try to load from prompts module
        try:
            from ohmymanim.constants import SYSTEM_PROMPTS
            return SYSTEM_PROMPTS.get(template_name, "")
        except ImportError:
            return ""
    
    @property
    def name(self) -> str:
        """Get agent name."""
        return self.__class__.__name__
