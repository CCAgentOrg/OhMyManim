"""OpenRouter LLM Provider - BYOLLM via OpenRouter API.

OpenRouter provides unified access to many LLM providers with
free tier models available. This provider is configured to
use ONLY free models by default.

Free models available:
- meta-llama/llama-3.1-8b-instruct:free
- google/gemini-flash-1.5:free  
- mistralai/mistral-7b-instruct:free
- microsoft/phi-3-medium-128k-instruct:free
- nousresearch/hermes-3-llama-3.1-405b:free

Environment Variables:
    OPENROUTER_API_KEY: OpenRouter API key
    OPENROUTER_MODEL: Model to use (default: meta-llama/llama-3.1-8b-instruct:free)
    OPENROUTER_BASE_URL: Base URL (default: https://openrouter.ai/api/v1)
"""

import os
from typing import Any, Dict, List, Optional

try:
    import openai
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

from .base import LLMProvider


class OpenRouterProvider(LLMProvider):
    """OpenRouter provider using OpenAI-compatible API.
    
    Uses OpenRouter's unified API to access free LLM models.
    All default models are FREE tier models.
    
    Examples:
        provider = OpenRouterProvider(api_key="sk-or-...")
        
        response = provider.chat_completion([
            {"role": "user", "content": "Explain quantum computing"}
        ])
    """
    
    # FREE models only - sorted by recommendation
    FREE_MODELS = [
        "meta-llama/llama-3.1-8b-instruct:free",  # Fast, good quality
        "google/gemini-flash-1.5:free",  # Google's fast model
        "mistralai/mistral-7b-instruct:free",  # Mistral option
        "microsoft/phi-3-medium-128k-instruct:free",  # Microsoft
        "nousresearch/hermes-3-llama-3.1-405b:free",  # Large model
    ]
    
    DEFAULT_MODEL = "meta-llama/llama-3.1-8b-instruct:free"
    DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 120.0
    ):
        """Initialize OpenRouter provider.
        
        Args:
            api_key: OpenRouter API key. If None, reads from OPENROUTER_API_KEY
            model: Model identifier (FREE models only). Uses OPENROUTER_MODEL or default
            base_url: API base URL. Uses OPENROUTER_BASE_URL or default
            timeout: Request timeout in seconds
        """
        if not HAS_OPENAI:
            raise ImportError(
                "openai is required for OpenRouterProvider. "
                "Install with: pip install openai"
            )
        
        self._api_key = api_key or os.getenv("OPENROUTER_API_KEY")
        self._model = model or os.getenv("OPENROUTER_MODEL") or self.DEFAULT_MODEL
        self._base_url = base_url or os.getenv("OPENROUTER_BASE_URL") or self.DEFAULT_BASE_URL
        self._timeout = timeout
        
        # Validate it's a free model
        if not self._is_free_model(self._model):
            print(f"Warning: {self._model} may not be free. Using default free model.")
            self._model = self.DEFAULT_MODEL
        
        self._client: Optional[Any] = None
    
    def _is_free_model(self, model: str) -> bool:
        """Check if a model is in the free models list."""
        return any(free in model for free in self.FREE_MODELS)
    
    def _get_client(self) -> Any:
        """Get or create OpenAI client configured for OpenRouter."""
        if self._client is None:
            self._client = openai.OpenAI(
                base_url=self._base_url,
                api_key=self._api_key,
                timeout=self._timeout
            )
        return self._client
    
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
            messages: List of message dicts with 'role' and 'content'
            model: Model identifier (must be :free model)
            temperature: Sampling temperature (0.0 to 2.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional parameters
            
        Returns:
            The generated text response
        """
        if not self.is_available():
            raise RuntimeError("OpenRouter provider not available - check OPENROUTER_API_KEY")
        
        use_model = model or self._model
        
        # Ensure free model
        if not self._is_free_model(use_model):
            print(f"Switching to free model: {self.DEFAULT_MODEL}")
            use_model = self.DEFAULT_MODEL
        
        try:
            client = self._get_client()
            response = client.chat.completions.create(
                model=use_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            return response.choices[0].message.content
            
        except Exception as e:
            raise RuntimeError(f"OpenRouter API error: {e}")
    
    def is_available(self) -> bool:
        """Check if provider is available (has API key).
        
        Returns:
            True if OPENROUTER_API_KEY is configured
        """
        return bool(self._api_key)
    
    @property
    def provider_name(self) -> str:
        """Return the provider identifier."""
        return "openrouter"
    
    @property
    def supports_streaming(self) -> bool:
        """Check if provider supports streaming responses."""
        return True
    
    def get_default_model(self) -> str:
        """Get the default model for this provider."""
        return self._model
    
    def list_free_models(self) -> List[str]:
        """List all available free models."""
        return self.FREE_MODELS.copy()
    
    def __repr__(self) -> str:
        """String representation."""
        return f"OpenRouterProvider(model={self._model})"
