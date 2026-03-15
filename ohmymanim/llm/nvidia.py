"""Kilo Gateway LLM Provider - BYOLLM via Kilo AI Gateway.

Uses Kilo Gateway (https://api.kilo.ai/api/gateway) for inference.
Supports free models including MiniMax M2.5, Nemotron, and more.
"""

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
    """Kilo Gateway provider with free models.
    
    Environment Variables:
        KILO_API_KEY: API token for Kilo Gateway
        NVIDIA_MODEL: Model to use (default: minimax/minimax-m2.5:free)
        NVIDIA_BASE_URL: Base URL (default: https://api.kilo.ai/api/gateway)
    
    Free Models Available:
        - minimax/minimax-m2.5:free (default, excellent reasoning)
        - nvidia/nemotron-3-super-120b-a12b:free (powerful)
        - kilo-auto/free (auto-selected)
        - arcee-ai/trinity-large-preview:free
    """
    
    DEFAULT_MODEL = "minimax/minimax-m2.5:free"
    FREE_MODELS = [
        "minimax/minimax-m2.5:free",
        "nvidia/nemotron-3-super-120b-a12b:free",
        "kilo-auto/free",
        "arcee-ai/trinity-large-preview:free",
    ]
    DEFAULT_BASE_URL = "https://api.kilo.ai/api/gateway"
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 120.0
    ):
        """Initialize Kilo Gateway provider.
        
        Args:
            api_key: Kilo API key. If None, reads from KILO_API_KEY
            model: Model identifier. If None, uses NVIDIA_MODEL or default
            base_url: API base URL. If None, uses NVIDIA_BASE_URL or default
            timeout: Request timeout in seconds
        """
        if not HAS_HTTPX:
            raise ImportError(
                "httpx is required for NvidiaProvider. "
                "Install with: pip install httpx"
            )
        
        self._api_key = api_key or os.getenv("KILO_API_KEY")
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
            raise RuntimeError("Kilo Gateway provider not available - check KILO_API_KEY")
        
        use_model = model or self._model
        use_max_tokens = max_tokens or 4000
        
        payload = {
            "model": use_model,
            "messages": messages,
            "max_tokens": use_max_tokens,
            "temperature": temperature,
            "stream": False
        }
        payload.update(kwargs)
        
        try:
            client = self._get_client()
            response = client.post("/chat/completions", json=payload)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"Kilo API error: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            raise RuntimeError(f"Error calling Kilo API: {e}")
    
    def is_available(self) -> bool:
        """Check if provider is available (has API key)."""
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
    
    def __del__(self):
        """Cleanup client on deletion."""
        if self._client:
            self._client.close()
