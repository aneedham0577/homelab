"""LiteLLM proxy service."""
from __future__ import annotations

from setup.service import Service


class LiteLLMService(Service):
    name = "litellm"


service = LiteLLMService()
