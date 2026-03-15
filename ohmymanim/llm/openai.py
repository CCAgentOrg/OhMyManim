"""OpenAI LLM provider."""

from typing import Any, Dict, List, Optional

from .base import LLMProvider


class OpenAIProvider(LLMProvider):
    """OpenAI GPT provider using the OpenAI API.
    
    Supports GPT-4, GPT-4o, GPT-4o-mini, and other OpenAI models.
    """
    
    DEFAULT_MODEL = "gpt-4o"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        **kwargs
    ):
        """Initialize OpenAI provider.
        
        Args:
            api_key: OpenAI API key (reads from OPENAI_API_KEY env if not provided)
            model: Model to use (default: gpt-4o)
            base_url: Custom base URL for OpenAI-compatible APIs
            **kwargs: Additional parameters
        """
        import os
        
        self._api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self._model = model or self.DEFAULT_MODEL
        self._base_url = base_url or os.environ.get("OPENAI_BASE_URL")
        self._client = None
        
        if self._api_key:
            self._init_client()
    
    def _init_client(self) -> None:
        """Initialize the OpenAI client."""
        try:
            from openai import OpenAI
            
            client_kwargs: Dict[str, Any] = {"api_key": self._api_key}
            if self._base_url:
                client_kwargs["base_url"] = self._base_url
            
            self._client = OpenAI(**client_kwargs)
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
        """Generate a chat completion using OpenAI API.
        
        Args:
            messages: List of message dictionaries
            model: Model identifier (overrides default)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional OpenAI parameters
            
        Returns:
            The generated text response
            
        Raises:
            RuntimeError: If OpenAI client is not available
        """
        if not self._client:
            raise RuntimeError(
                "OpenAI client not available. "
                "Please install openai and set OPENAI_API_KEY."
            )
        
        use_model = model or self._model
        
        request_kwargs: Dict[str, Any] = {
            "model": use_model,
            "messages": messages,
            "temperature": temperature,
        }
        
        if max_tokens:
            request_kwargs["max_tokens"] = max_tokens
        
        # Add any additional kwargs
        request_kwargs.update(kwargs)
        
        response = self._client.chat.completions.create(**request_kwargs)
        
        return response.choices[0].message.content
    
    def is_available(self) -> bool:
        """Check if OpenAI provider is available.
        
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
        return "openai"
    
    @property
    def supports_streaming(self) -> bool:
        """Check if provider supports streaming."""
        return True
    
    def get_default_model(self) -> str:
        """Get the default model."""
        return self.DEFAULT_MODEL
