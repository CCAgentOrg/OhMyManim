"""Nvidia NIMS LLM Provider - BYOLLM via Nvidia Inference Microservices."""

import json
import os
from typing import Any, Dict, List, Optional

try:
    import httpx
    HAS_HTTPX = True
except ImportError:
    HAS_HTTPX = False

from .base import LLMProvider


class NvidiaProvider(LLMProvider):
    """Nvidia NIMS (Inference Microservices) provider.
    
    Uses Nvidia's managed AI services for LLM inference.
    Supports free models: Llama 3.1 8B/70B via Nvidia NIMS free tier.
    
    Environment Variables:
        KILO_API_KEY: Nvidia/Kilo API token (JWT format)
        NVIDIA_MODEL: Model to use (default: free tier model)
        NVIDIA_BASE_URL: Base URL (default: https://api.kilo.run/v1)
    
    Free Models Available:
        - meta/llama-3.1-8b-instruct (recommended, fast)
        - meta/llama-3.1-70b-instruct (more capable)
        - mistralai/mistral-7b-instruct-v0.3
    
    Example:
        provider = NvidiaProvider(
            api_key="eyJhbGciOiJIUzI1NiIs...",
            model="meta/llama-3.1-8b-instruct"
        )
        
        response = provider.chat_completion([
            {"role": "user", "content": "Explain quantum computing"}
        ])
    """
    
    # Free tier models (no cost)
    DEFAULT_MODEL = "meta/llama-3.1-8b-instruct"
    FREE_MODELS = [
        "meta/llama-3.1-8b-instruct",      # Fast, good for most tasks
        "meta/llama-3.1-70b-instruct",     # More capable, slower
        "mistralai/mistral-7b-instruct-v0.3",  # Alternative option
    ]
    DEFAULT_BASE_URL = "https://api.kilo.run/v1"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 120.0
    ):
        """Initialize Nvidia NIMS provider.
        
        Args:
            api_key: Nvidia/Kilo API token. If None, reads from KILO_API_KEY
            model: Model identifier. If None, uses NVIDIA_MODEL or default
            base_url: API base URL. If None, uses NVIDIA_BASE_URL or default
            timeout: Request timeout in seconds
        """
        if not HAS_HTTPX:
            raise ImportError(
                "httpx is required for NvidiaProvider. "
                "Install with: pip install httpx"
            )
        
        self._api_key = api_key or os.getenv("KILO_API_KEY") or os.getenv("NVIDIA_API_KEY")
        self._model = model or os.getenv("NVIDIA_MODEL") or self.DEFAULT_MODEL
        self._base_url = base_url or os.getenv("NVIDIA_BASE_URL") or self.DEFAULT_BASE_URL
        self._timeout = timeout
        self._client: Optional[httpx.Client] = None
    
    def _get_client(self) -> httpx.Client:
        """Get or create HTTP client."""
        if self._client is None:
            headers = {
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json"
            }
            self._client = httpx.Client(
                base_url=self._base_url,
                headers=headers,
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
            messages: List of message dictionaries with 'role' and 'content'
            model: Model identifier (uses self._model if None)
            temperature: Sampling temperature (0.0 to 2.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters
            
        Returns:
            The generated text response
        """
        if not self.is_available():
            raise RuntimeError("Nvidia provider not available - check KILO_API_KEY")
        
        use_model = model or self._model
        use_max_tokens = max_tokens or 4000
        
        payload = {
            "model": use_model,
            "messages": messages,
            "max_tokens": use_max_tokens,
            "temperature": temperature,
            "stream": False
        }
        
        # Add any additional parameters
        payload.update(kwargs)
        
        try:
            client = self._get_client()
            response = client.post("/chat/completions", json=payload)
            response.raise_for_status()
            
            data = response.json()
            
            if "choices" not in data or not data["choices"]:
                raise RuntimeError(f"No completion in response: {data}")
            
            content = data["choices"][0]["message"]["content"]
            return content
            
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"Nvidia API error: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            raise RuntimeError(f"Error calling Nvidia API: {e}")
    
    def is_available(self) -> bool:
        """Check if provider is available (has API key).
        
        Returns:
            True if KILO_API_KEY is configured
        """
        return bool(self._api_key)
    
    @property
    def provider_name(self) -> str:
        """Return the provider identifier."""
        return "nvidia"
    
    @property
    def supports_streaming(self) -> bool:
        """Check if provider supports streaming responses."""
        return True
    
    def get_default_model(self) -> str:
        """Get the default model for this provider."""
        return self._model
    
    def __repr__(self) -> str:
        """String representation."""
        return f"NvidiaProvider(model={self._model}, base_url={self._base_url})"
