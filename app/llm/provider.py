"""Abstract LLM provider interface.

Phase 1 does not make any model calls. This module exists so future phases
(dictionary drafting, mapping suggestions) can swap providers without touching
business logic. Azure OpenAI is the intended production provider.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    usage: dict[str, int] | None = None


class LLMProvider(ABC):
    """Minimal provider interface. Implementations come in Phase 2+."""

    @abstractmethod
    def complete(self, system: str, prompt: str, *, max_tokens: int = 1024) -> LLMResponse:
        ...
