"""Ollama local LLM provider."""

from typing import Any, Dict, List, Optional

from .base import LLMProvider


class OllamaProvider(LLMProvider):
    """Ollama LLM provider.
    
    Supports:
    - Local Ollama server (no auth required)
    - Ollama Cloud (API key auth)
    
    Environment Variables:
        OLLAMA_BASE_URL: Server URL (default: http://localhost:11434)
        OLLAMA_MODEL: Model to use (default: llama3.1)
        OLLAMA_CLOUD_API_KEY: API key for Ollama Cloud
    """
    
    DEFAULT_MODEL = "tinyllama"
    DEFAULT_BASE_URL = "http://localhost:11434"
    CLOUD_BASE_URL = "https://api.ollama.com/v1"  # Hypothetical cloud URL
    
    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        **kwargs
    ):
        """Initialize Ollama provider.
        
        Args:
            base_url: Ollama server URL
            model: Model to use
            api_key: API key for Ollama Cloud (optional)
            **kwargs: Additional parameters
        """
        import os
        
        # Check for Ollama Cloud API key - only use cloud mode if explicitly configured
        cloud_api_key = api_key or os.environ.get("OLLAMA_CLOUD_API_KEY")
        
        # Default to local unless cloud is explicitly set
        self._base_url = base_url or os.environ.get("OLLAMA_BASE_URL", self.DEFAULT_BASE_URL)
        
        # Only use cloud mode if API key is set AND base URL is cloud
        if cloud_api_key and "ollama.com" in self._base_url:
            self._api_key = cloud_api_key
            self._is_cloud = True
        else:
            # Local mode - no API key needed
            self._api_key = None
            self._is_cloud = False
        
        self._model = model or os.environ.get("OLLAMA_MODEL", self.DEFAULT_MODEL)
        self._client = None
        
        self._init_client()
    
    def _init_client(self) -> None:
        """Initialize the Ollama client using httpx."""
        try:
            import httpx
            
            # Build headers
            headers = {}
            if self._api_key:
                headers["Authorization"] = f"Bearer {self._api_key}"
            
            self._client = httpx.Client(
                base_url=self._base_url,
                headers=headers,
                timeout=120.0
            )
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
        """Generate a completion using Ollama API.
        
        Args:
            messages: List of message dictionaries
            model: Model identifier (overrides default)
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional Ollama parameters
            
        Returns:
            The generated text response
            
        Raises:
            RuntimeError: If Ollama client is not available
        """
        if not self._client:
            raise RuntimeError(
                "Ollama client not available. "
                "Please ensure Ollama is running and httpx is installed."
            )
        
        use_model = model or self._model
        
        # Convert messages to Ollama format
        ollama_messages = self._convert_messages(messages)
        
        payload: Dict[str, Any] = {
            "model": use_model,
            "messages": ollama_messages,
            "temperature": temperature,
            "stream": False,
        }
        
        if max_tokens:
            payload["num_predict"] = max_tokens
        
        # Add any additional kwargs
        payload.update(kwargs)
        
        response = self._client.post("/api/chat", json=payload)
        response.raise_for_status()
        
        result = response.json()
        return result["message"]["content"]
    
    def _convert_messages(self, messages: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """Convert messages to Ollama format.
        
        Ollama uses the same format as OpenAI for messages.
        
        Args:
            messages: OpenAI-style messages
            
        Returns:
            Ollama-style messages
        """
        return [
            {"role": msg.get("role", "user"), "content": msg.get("content", "")}
            for msg in messages
        ]
    
    def is_available(self) -> bool:
        """Check if Ollama provider is available.
        
        Returns:
            True if client can connect to Ollama server
        """
        if not self._client:
            return False
        
        try:
            # Try to list models to check connectivity
            response = self._client.get("/api/tags")
            return response.status_code == 200
        except Exception:
            return False
    
    @property
    def provider_name(self) -> str:
        """Return provider name."""
        return "ollama"
    
    def get_default_model(self) -> str:
        """Get the default model."""
        return self.DEFAULT_MODEL
    
    def list_models(self) -> List[str]:
        """List available models on the Ollama server.
        
        Returns:
            List of model names
            
        Raises:
            RuntimeError: If client is not available
        """
        if not self._client:
            raise RuntimeError("Ollama client not available")
        
        response = self._client.get("/api/tags")
        response.raise_for_status()
        
        result = response.json()
        return [model["name"] for model in result.get("models", [])]
    
    def __del__(self):
        """Cleanup client on deletion."""
        if self._client:
            self._client.close()
