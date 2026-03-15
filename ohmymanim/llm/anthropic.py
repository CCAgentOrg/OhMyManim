"""Anthropic Claude LLM provider."""

from typing import Any, Dict, List, Optional

from .base import LLMProvider


class AnthropicProvider(LLMProvider):
    """Anthropic Claude provider using the Anthropic API.
    
    Supports Claude 3.5 Sonnet, Claude 3 Opus, and other Claude models.
    """
    
    DEFAULT_MODEL = "claude-3-5-sonnet-20241022"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        **kwargs
    ):
        """Initialize Anthropic provider.
        
        Args:
            api_key: Anthropic API key (reads from CLAUDE_API_KEY env if not provided)
            model: Model to use (default: claude-3-5-sonnet-20241022)
            **kwargs: Additional parameters
        """
        import os
        
        self._api_key = api_key or os.environ.get("CLAUDE_API_KEY")
        self._model = model or self.DEFAULT_MODEL
        self._client = None
        
        if self._api_key:
            self._init_client()
    
    def _init_client(self) -> None:
        """Initialize the Anthropic client."""
        try:
            from anthropic import Anthropic
            
            self._client = Anthropic(api_key=self._api_key)
        except ImportError:
            self._client = None
    
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> str:
        """Generate a completion using Anthropic API.
        
        Note: Anthropic uses a different message format than OpenAI.
        The first message must be from the 'user' role.
        
        Args:
            messages: List of message dictionaries
            model: Model identifier (overrides default)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional Anthropic parameters
            
        Returns:
            The generated text response
            
        Raises:
            RuntimeError: If Anthropic client is not available
        """
        if not self._client:
            raise RuntimeError(
                "Anthropic client not available. "
                "Please install anthropic and set CLAUDE_API_KEY."
            )
        
        use_model = model or self._model
        
        # Convert OpenAI-style messages to Anthropic format
        # Anthropic requires the first message to be from user
        anthropic_messages = self._convert_messages(messages)
        
        request_kwargs: Dict[str, Any] = {
            "model": use_model,
            "messages": anthropic_messages,
            "temperature": temperature,
        }
        
        if max_tokens:
            request_kwargs["max_tokens"] = max_tokens
        else:
            # Anthropic requires max_tokens
            request_kwargs["max_tokens"] = 1024
        
        # Add any additional kwargs
        request_kwargs.update(kwargs)
        
        response = self._client.messages.create(**request_kwargs)
        
        return response.content[0].text
    
    def _convert_messages(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """Convert OpenAI-style messages to Anthropic format.
        
        Anthropic requires:
        - First message must be from 'user' role
        - No 'system' role (use system parameter instead)
        
        Args:
            messages: OpenAI-style messages
            
        Returns:
            Anthropic-style messages
        """
        if not messages:
            return []
        
        system_content = None
        anthropic_messages = []
        
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "system":
                # Store system message for later
                system_content = content
            else:
                # Convert 'assistant' to 'assistant' (same in Anthropic)
                anthropic_messages.append({
                    "role": role,
                    "content": content
                })
        
        # If first message is not from user, add an empty user message
        if anthropic_messages and anthropic_messages[0].get("role") != "user":
            anthropic_messages.insert(0, {"role": "user", "content": ""})
        
        # Prepend system message content to first user message if present
        if system_content and anthropic_messages:
            first_content = anthropic_messages[0].get("content", "")
            anthropic_messages[0]["content"] = f"{system_content}\n\n{first_content}"
        
        return anthropic_messages
    
    def is_available(self) -> bool:
        """Check if Anthropic provider is available.
        
        Returns:
            True if API key is set and client initializes successfully
        """
        if not self._api_key:
            return False
        
        if self._client is None:
            self._init_client()
        
        return self._client is not None
    
    @property
    def provider_name(self) -> str:
        """Return provider name."""
        return "anthropic"
    
    def get_default_model(self) -> str:
        """Get the default model."""
        return self.DEFAULT_MODEL
