"""LLM provider module - BYOLLM pattern implementation.

This module provides a unified interface for multiple LLM providers:
- OpenAI (GPT-4, GPT-4o, etc.)
- Anthropic (Claude 3.5 Sonnet, etc.)
- Ollama (local models like Llama 3.1)

Quick Start:
    from ohmymanim.llm import get_provider
    
    # Auto-detect available provider
    llm = get_provider()
    
    # Or specify provider
    llm = get_provider("openai")
    
    # Generate completion
    response = llm.chat_completion([
        {"role": "user", "content": "Hello!"}
    ])
"""

from .base import LLMProvider, ChatMessage
from .factory import (
    get_provider,
    list_available_providers,
    register_provider,
    PROVIDER_CLASSES,
)

# Public API
__all__ = [
    "LLMProvider",
    "ChatMessage",
    "get_provider",
    "list_available_providers",
    "register_provider",
    "PROVIDER_CLASSES",
]

# Convenience imports for specific providers
from .openai import OpenAIProvider
from .anthropic import AnthropicProvider
from .ollama import OllamaProvider

__all__.extend([
    "OpenAIProvider",
    "AnthropicProvider",
    "OllamaProvider",
])
