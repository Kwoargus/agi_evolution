# agi_evolution/infrastructure/language/llm_client.py
"""
[ru] OpenAI-совместимый клиент LLM (реализует порт ``TextGenerator``).
[en] OpenAI-compatible LLM client (implements the ``TextGenerator`` port).

Extracted from the Principle dataset builder into a reusable adapter. Only the
standard library is used; the network call happens inside ``generate`` so that
importing the module stays light. Config via arguments or
``AGI_LLM_BASE_URL`` / ``AGI_LLM_MODEL`` environment variables.
"""

from __future__ import annotations

import json
import os
import time
import urllib.request
from typing import Any, Dict, List, Optional, Sequence

DEFAULT_BASE_URL = "http://localhost:8080/v1"
DEFAULT_MODEL = "qwen3.8-flash-next-iq3_xxs"


class OpenAICompatibleLLM:
    """[ru] Клиент эндпоинта ``/chat/completions``."""
    """[en] Client for the ``/chat/completions`` endpoint."""

    def __init__(
        self,
        *,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: int = 120,
        max_tokens: int = 512,
        temperature: float = 0.0,
        system_prompt: str = "",
        no_think: bool = True,
        attempts: int = 3,
    ) -> None:
        self.base_url = str(
            base_url or os.environ.get("AGI_LLM_BASE_URL") or DEFAULT_BASE_URL
        )
        self.model = str(model or os.environ.get("AGI_LLM_MODEL") or DEFAULT_MODEL)
        self.timeout = int(timeout)
        self.max_tokens = int(max_tokens)
        self.temperature = float(temperature)
        self.system_prompt = str(system_prompt or "")
        self.no_think = bool(no_think)
        self.attempts = max(1, int(attempts))

    def build_payload(
        self,
        prompt: str,
        *,
        history: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """[ru] Собрать тело запроса ``/chat/completions``."""
        """[en] Build the ``/chat/completions`` request body."""
        messages: List[Dict[str, str]] = []
        if self.system_prompt:
            messages.append({"role": "system", "content": self.system_prompt})
        for item in history or []:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            content = item.get("content")
            if role and content is not None:
                messages.append({"role": str(role), "content": str(content)})
        messages.append({"role": "user", "content": str(prompt or "")})
        payload: Dict[str, Any] = {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "messages": messages,
        }
        if self.no_think:
            payload["chat_template_kwargs"] = {"enable_thinking": False}
            payload["reasoning_effort"] = "none"
        return payload

    def _post(self, payload: Dict[str, Any]) -> str:
        """[ru] Один HTTP-вызов (вынесен для тестов/мока)."""
        """[en] One HTTP call (separated out for tests/mocks)."""
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self.base_url.rstrip("/") + "/chat/completions",
            data=body,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            data = json.load(response)
        return str(data["choices"][0]["message"].get("content") or "")

    def generate(self, prompt: str, context: Optional[Dict[str, Any]] = None) -> str:
        """[ru] Сгенерировать ответ (порт ``TextGenerator``) с повторами."""
        """[en] Generate a reply (the ``TextGenerator`` port) with retries."""
        history = None
        if isinstance(context, dict):
            history = context.get("llm_history")
        payload = self.build_payload(prompt, history=history)
        last: Optional[BaseException] = None
        for attempt in range(self.attempts):
            try:
                return self._post(payload)
            except Exception as exc:  # noqa: BLE001
                last = exc
                if attempt + 1 >= self.attempts:
                    raise
                time.sleep(1.5 * (attempt + 1))
        raise last if last else RuntimeError("unreachable")

    @classmethod
    def from_env(cls, **overrides: Any) -> "OpenAICompatibleLLM":
        """[ru] Собрать клиент из окружения (и переопределений)."""
        """[en] Build a client from the environment (and overrides)."""
        return cls(**overrides)


__all__ = ["OpenAICompatibleLLM", "DEFAULT_BASE_URL", "DEFAULT_MODEL"]
