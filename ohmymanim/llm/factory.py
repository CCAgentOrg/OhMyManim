"""LLM provider factory - creates providers based on configuration."""

from typing import Any, Dict, Optional, Type

from .base import LLMProvider
from .openai import OpenAIProvider
from .anthropic import AnthropicProvider
from .ollama import OllamaProvider
from .nvidia import NvidiaProvider
from .openrouter import OpenRouterProvider


# Registry of provider classes
PROVIDER_CLASSES: Dict[str, Type[LLMProvider]] = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "ollama": OllamaProvider,
    "nvidia": NvidiaProvider,
    "openrouter": OpenRouterProvider,
}


def get_provider(
    provider: Optional[str] = None,
    config: Optional[Dict[str, Any]] = None
) -> LLMProvider:
    """Create an LLM provider based on configuration.
    
    Args:
        provider: Provider name (openai, anthropic, ollama)
                  If None, uses LLM_PROVIDER from config or environment
        config: Configuration dictionary with provider-specific settings
                If None, loads from environment
    
    Returns:
        LLMProvider instance
    
    Raises:
        ValueError: If provider is unknown or not available
        RuntimeError: If no provider is configured
    
    Examples:
        # Using environment variables
        provider = get_provider()
        
        # Explicit provider
        provider = get_provider("openai")
        
        # With config
        provider = get_provider("anthropic", {"CLAUDE_API_KEY": "sk-..."})
    """
    import os
    
    # Load config from environment if not provided
    if config is None:
        config = _load_config_from_env()
    
    # Determine provider name
    provider_name = provider or config.get("LLM_PROVIDER")
    
    if not provider_name:
        # Try to auto-detect available provider
        provider_name = _detect_available_provider(config)
        
        if not provider_name:
            raise RuntimeError(
                "No LLM provider configured. "
                "Set LLM_PROVIDER environment variable or pass provider name."
            )
    
    provider_name = provider_name.lower()
    
    # Get provider class
    provider_class = PROVIDER_CLASSES.get(provider_name)
    
    if not provider_class:
        available = ", ".join(PROVIDER_CLASSES.keys())
        raise ValueError(
            f"Unknown provider: {provider_name}. "
            f"Available providers: {available}"
        )
    
    # Extract provider-specific config
    provider_config = _extract_provider_config(provider_name, config)
    
    # Create provider instance
    try:
        provider_instance = provider_class(**provider_config)
        
        # Check if provider is available
        if not provider_instance.is_available():
            raise RuntimeError(
                f"Provider '{provider_name}' is not available. "
                f"Please check your API keys and configuration."
            )
        
        return provider_instance
        
    except (ImportError, Exception) as e:
        raise RuntimeError(
            f"Failed to initialize provider '{provider_name}': {e}"
        )


def _load_config_from_env() -> Dict[str, Any]:
    """Load configuration from environment variables.
    
    Returns:
        Dictionary of configuration values
    """
    import os
    
    config = {}
    
    # General config
    if os.getenv("LLM_PROVIDER"):
        config["LLM_PROVIDER"] = os.getenv("LLM_PROVIDER")
    
    # OpenAI config
    if os.getenv("OPENAI_API_KEY"):
        config["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY")
    if os.getenv("OPENAI_MODEL"):
        config["OPENAI_MODEL"] = os.getenv("OPENAI_MODEL")
    if os.getenv("OPENAI_BASE_URL"):
        config["OPENAI_BASE_URL"] = os.getenv("OPENAI_BASE_URL")
    
    # Anthropic config
    if os.getenv("CLAUDE_API_KEY"):
        config["CLAUDE_API_KEY"] = os.getenv("CLAUDE_API_KEY")
    if os.getenv("CLAUDE_MODEL"):
        config["CLAUDE_MODEL"] = os.getenv("CLAUDE_MODEL")
    
    # Ollama config
    if os.getenv("OLLAMA_BASE_URL"):
        config["OLLAMA_BASE_URL"] = os.getenv("OLLAMA_BASE_URL")
    if os.getenv("OLLAMA_MODEL"):
        config["OLLAMA_MODEL"] = os.getenv("OLLAMA_MODEL")
    
    # Nvidia config
    if os.getenv("KILO_API_KEY"):
        config["KILO_API_KEY"] = os.getenv("KILO_API_KEY")
    if os.getenv("NVIDIA_MODEL"):
        config["NVIDIA_MODEL"] = os.getenv("NVIDIA_MODEL")
    if os.getenv("NVIDIA_BASE_URL"):
        config["NVIDIA_BASE_URL"] = os.getenv("NVIDIA_BASE_URL")
    
    # OpenRouter config
    if os.getenv("OPENROUTER_API_KEY"):
        config["OPENROUTER_API_KEY"] = os.getenv("OPENROUTER_API_KEY")
    if os.getenv("OPENROUTER_MODEL"):
        config["OPENROUTER_MODEL"] = os.getenv("OPENROUTER_MODEL")
    if os.getenv("OPENROUTER_BASE_URL"):
        config["OPENROUTER_BASE_URL"] = os.getenv("OPENROUTER_BASE_URL")
    
    return config


def _extract_provider_config(provider: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """Extract provider-specific configuration.
    
    Args:
        provider: Provider name
        config: Full configuration dictionary
    
    Returns:
        Provider-specific configuration
    """
    provider_config = {}
    
    if provider == "openai":
        if config.get("OPENAI_API_KEY"):
            provider_config["api_key"] = config["OPENAI_API_KEY"]
        if config.get("OPENAI_MODEL"):
            provider_config["model"] = config["OPENAI_MODEL"]
        if config.get("OPENAI_BASE_URL"):
            provider_config["base_url"] = config["OPENAI_BASE_URL"]
    
    elif provider == "anthropic":
        if config.get("CLAUDE_API_KEY"):
            provider_config["api_key"] = config["CLAUDE_API_KEY"]
        if config.get("CLAUDE_MODEL"):
            provider_config["model"] = config["CLAUDE_MODEL"]
    
    elif provider == "ollama":
        if config.get("OLLAMA_BASE_URL"):
            provider_config["base_url"] = config["OLLAMA_BASE_URL"]
        if config.get("OLLAMA_MODEL"):
            provider_config["model"] = config["OLLAMA_MODEL"]
    
    elif provider == "nvidia":
        if config.get("KILO_API_KEY"):
            provider_config["api_key"] = config["KILO_API_KEY"]
        if config.get("NVIDIA_MODEL"):
            provider_config["model"] = config["NVIDIA_MODEL"]
        if config.get("NVIDIA_BASE_URL"):
            provider_config["base_url"] = config["NVIDIA_BASE_URL"]
    
    return provider_config


def _detect_available_provider(config: Dict[str, Any]) -> Optional[str]:
    """Auto-detect an available LLM provider.
    
    Checks providers in order of preference.
    
    Args:
        config: Configuration dictionary
    
    Returns:
        Provider name if found, None otherwise
    """
    # Priority order: OpenRouter -> Nvidia -> OpenAI -> Anthropic -> Ollama
    for provider_name in ["openrouter", "nvidia", "openai", "anthropic", "ollama"]:
        try:
            provider = get_provider(provider_name, config)
            if provider.is_available():
                return provider_name
        except Exception:
            continue
    
    return None


def list_available_providers(config: Optional[Dict[str, Any]] = None) -> Dict[str, bool]:
    """List all providers and their availability status.
    
    Args:
        config: Configuration dictionary (loads from env if None)
    
    Returns:
        Dictionary mapping provider names to availability
    """
    if config is None:
        config = _load_config_from_env()
    
    availability = {}
    
    for provider_name in PROVIDER_CLASSES.keys():
        try:
            provider = get_provider(provider_name, config)
            availability[provider_name] = provider.is_available()
        except Exception:
            availability[provider_name] = False
    
    return availability


def register_provider(name: str, provider_class: Type[LLMProvider]) -> None:
    """Register a custom LLM provider.
    
    Args:
        name: Provider identifier
        provider_class: Provider class (must inherit from LLMProvider)
    
    Example:
        class MyProvider(LLMProvider):
            ...
        
        register_provider("myprovider", MyProvider)
    """
    if not issubclass(provider_class, LLMProvider):
        raise TypeError("Provider class must inherit from LLMProvider")
    
    PROVIDER_CLASSES[name.lower()] = provider_class
