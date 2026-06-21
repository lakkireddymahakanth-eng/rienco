from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class SunPathAIClient:
    api_key: str
    model: str = 'claude-sonnet-4-6'

    def generate_strategy(self, minimized_customer_payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError('Anthropic integration is not wired yet.')

    def classify_and_draft_reply(self, inbound_message: str, minimized_context: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError('Anthropic integration is not wired yet.')
