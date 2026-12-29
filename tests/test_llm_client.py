# tests/test_llm_client.py
"""
[ru] Юнит-тесты OpenAI-совместимого клиента (без реальной сети).
[en] Unit tests for the OpenAI-compatible client (no real network).

Run with:
    python3 -m unittest tests.test_llm_client -v
"""

from __future__ import annotations

import os
import unittest
from unittest import mock

from agi_evolution.infrastructure.language.llm_client import OpenAICompatibleLLM


class PayloadTests(unittest.TestCase):
    def test_payload_has_system_and_user(self) -> None:
        client = OpenAICompatibleLLM(
            base_url="http://x/v1", model="m", system_prompt="sys", no_think=False
        )
        payload = client.build_payload("привет")
        self.assertEqual([m["role"] for m in payload["messages"]], ["system", "user"])
        self.assertEqual(payload["messages"][1]["content"], "привет")
        self.assertEqual(payload["model"], "m")
        self.assertNotIn("chat_template_kwargs", payload)

    def test_no_think_flags(self) -> None:
        payload = OpenAICompatibleLLM(no_think=True).build_payload("p")
        self.assertEqual(payload["chat_template_kwargs"], {"enable_thinking": False})
        self.assertEqual(payload["reasoning_effort"], "none")

    def test_history_is_included(self) -> None:
        client = OpenAICompatibleLLM(no_think=False)
        payload = client.build_payload(
            "сейчас", history=[{"role": "user", "content": "раньше"}]
        )
        self.assertEqual([m["role"] for m in payload["messages"]], ["user", "user"])


class GenerateTests(unittest.TestCase):
    def test_generate_returns_content(self) -> None:
        client = OpenAICompatibleLLM(attempts=1)
        with mock.patch.object(client, "_post", return_value="ответ") as post:
            out = client.generate("привет")
        self.assertEqual(out, "ответ")
        post.assert_called_once()

    def test_generate_retries_then_raises(self) -> None:
        client = OpenAICompatibleLLM(attempts=2)
        with mock.patch.object(client, "_post", side_effect=RuntimeError("boom")):
            with mock.patch(
                "agi_evolution.infrastructure.language.llm_client.time.sleep"
            ) as sleep:
                with self.assertRaises(RuntimeError):
                    client.generate("привет")
        self.assertEqual(sleep.call_count, 1)

    def test_from_env(self) -> None:
        with mock.patch.dict(
            os.environ, {"AGI_LLM_BASE_URL": "http://env/v1", "AGI_LLM_MODEL": "envm"}
        ):
            client = OpenAICompatibleLLM()
        self.assertEqual(client.base_url, "http://env/v1")
        self.assertEqual(client.model, "envm")


if __name__ == "__main__":
    unittest.main()
