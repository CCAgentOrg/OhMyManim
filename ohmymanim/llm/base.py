"""LLM provider base class."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class LLMProvider(ABC):
    """Abstract base class for LLM providers.
    
    This defines the interface that all LLM providers must implement.
    Supports chat completion with a unified API across different providers.
    """

    @abstractmethod
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """Generate a chat completion.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            model: Model identifier (provider-specific)
            temperature: Sampling temperature (0.0 to 2.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters
            
        Returns:
            The generated text response
        """
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check if the provider is available with valid credentials.
        
        Returns:
            True if the provider can be used, False otherwise
        """
        pass

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the provider identifier.
        
        Returns:
            Provider name (e.g., 'openai', 'anthropic', 'ollama')
        """
        pass

    @property
    def supports_streaming(self) -> bool:
        """Check if provider supports streaming responses.
        
        Returns:
            True if streaming is supported, False otherwise
        """
        return False

    def get_default_model(self) -> str:
        """Get the default model for this provider.
        
        Returns:
            Default model identifier
        """
        return ""


class ChatMessage:
    """Helper class for constructing chat messages."""
    
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    
    @staticmethod
    def system(content: str) -> Dict[str, str]:
        """Create a system message."""
        return {"role": ChatMessage.SYSTEM, "content": content}
    
    @staticmethod
    def user(content: str) -> Dict[str, str]:
        """Create a user message."""
        return {"role": ChatMessage.USER, "content": content}
    
    @staticmethod
    def assistant(content: str) -> Dict[str, str]:
        """Create an assistant message."""
        return {"role": ChatMessage.ASSISTANT, "content": content}
