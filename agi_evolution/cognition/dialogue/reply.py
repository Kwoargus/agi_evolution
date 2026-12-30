# agi_evolution/cognition/dialogue/reply.py
"""
[ru] Детерминированная сборка ответа (офлайн, без LLM).
[en] Deterministic reply composer (offline, no LLM).

``TemplateComposer`` implements the ``ReplyComposer`` port. It turns the three
traces into a reply draft: the emotion trace sets the tone, the thinking trace
provides the meaningful content, and the consciousness trace / decision frames
the reply (for example, a moral veto). It is the P0 fallback that lets the whole
pipeline run without any heavy dependency.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from agi_evolution.cognition.dialogue.emotion import influence_phrases
from agi_evolution.cognition.dialogue.tone import tone_from_emotion, tone_opener
from agi_evolution.domain.values.message import ReplyContext, ReplyDraft


class TemplateComposer:
    """[ru] Шаблонный ``ReplyComposer`` (заглушка, работает офлайн)."""
    """[en] Template ``ReplyComposer`` (a deterministic, offline fallback)."""

    def compose(self, context: ReplyContext) -> ReplyDraft:
        emotion = context.emotion or {}
        tone = tone_from_emotion(emotion.get("emotion"), emotion.get("intensity", 0.0))
        return ReplyDraft(
            tone=tone,
            body=self._body(context, tone),
            framing=self._framing(context),
            sources=self._sources(context),
        )

    # ------------------------------------------------------------------ parts
    def _body(self, context: ReplyContext, tone: str) -> str:
        parts = [tone_opener(tone), self._content(context), self._influence(context)]
        return " ".join(part for part in parts if part).strip()

    @staticmethod
    def _influence(context: ReplyContext) -> str:
        """[ru] Короткая фраза о «влечении» эмоции (по её целевым действиям)."""
        """[en] A short phrase about the emotion's pull (its target actions)."""
        emotion = context.emotion or {}
        try:
            intensity = float(emotion.get("intensity", 0.0) or 0.0)
        except (TypeError, ValueError):
            intensity = 0.0
        if intensity < 0.5:
            return ""
        phrases = influence_phrases(list(emotion.get("targets") or []))
        if not phrases:
            return ""
        return "Меня тянет " + ", ".join(phrases[:3]) + "."

    @staticmethod
    def _content(context: ReplyContext) -> str:
        text = (context.message.text or "").strip()
        is_question = TemplateComposer._is_question(text)

        # 1) Ответ из графа знаний (логический движок) — только на вопрос/просьбу.
        knowledge = context.knowledge or {}
        best = knowledge.get("best")
        if is_question and knowledge.get("relevant") and isinstance(best, dict):
            return TemplateComposer._knowledge_body(best)

        think: Dict[str, Any] = context.thinking or {}
        questions = think.get("questions")
        if questions:
            return f"Уточню: {questions[0]}"

        # 2) Гипотезу используем только если движок признал её удовлетворительной.
        hypothesis = think.get("hypothesis")
        if isinstance(hypothesis, dict) and hypothesis.get("satisfactory"):
            device = hypothesis.get("invented_device")
            if isinstance(device, dict) and device.get("name"):
                return f"Вижу решение: «{device['name']}»."
            description = str(hypothesis.get("description") or "").strip()
            if description:
                return description

        answer = think.get("answer")
        if isinstance(answer, str) and answer.strip():
            return answer.strip()

        # 2b) Аналогия из провайдера без графа (например, InMemory) — если близка.
        analogies = think.get("analogies")
        if analogies:
            top = analogies[0] if isinstance(analogies[0], dict) else {}
            source = str(top.get("source") or "").strip()
            similarity = top.get("similarity")
            if source and isinstance(similarity, (int, float)) and float(similarity) >= 1.0:
                return f"Это похоже на «{source}» (сходство {float(similarity):.2f})."

        # 3) Приветствие — отвечаем приветствием, а не «не знаю».
        if TemplateComposer._is_greeting(text):
            return "Привет! Чем могу помочь?"
        # 4) Вопрос без знаний — честно об этом сообщаем.
        if is_question:
            return "Честно: в моих знаниях нет ответа на этот вопрос. Уточни тему или формулировку."
        # 5) Не вопрос — подтверждаем и повторяем услышанное.
        if text:
            return f"Я услышал: «{text}»."
        return "Я здесь и слушаю."

    @staticmethod
    def _is_greeting(text: str) -> bool:
        tokens = str(text or "").lower().split()
        if not tokens:
            return False
        first = tokens[0].strip("!,.?;:")
        return first in {
            "привет", "здравствуй", "здравствуйте", "приветствую", "хай",
            "hello", "hi", "добрый", "доброе", "доброго",
        }

    @staticmethod
    def _knowledge_body(best: Dict[str, Any]) -> str:
        name = str(best.get("name") or "").strip()
        description = str(best.get("description") or "").strip()
        if description and description.lower() != name.lower():
            body = f"{name} — {description}."
        else:
            body = f"{name}."
        shown: List[str] = []
        for relation in (best.get("relations") or [])[:4]:
            if not isinstance(relation, dict):
                continue
            other = str(relation.get("other") or "").strip()
            if not other:
                continue
            if relation.get("direction") == "in":
                shown.append(f"{other} → {name}")
            else:
                shown.append(f"{name} → {other} ({relation.get('edge_type')})")
        if shown:
            body += " Связано: " + "; ".join(shown) + "."
        return body

    @staticmethod
    def _is_question(text: str) -> bool:
        value = str(text or "").strip().lower()
        if not value:
            return False
        if value.endswith("?"):
            return True
        return value.split()[0] in {
            "что", "кто", "как", "где", "когда", "почему", "зачем",
            "какой", "какая", "какие", "сколько", "чем", "отчего",
            "расскажи", "объясни", "опиши", "поясни", "назови",
        }

    @staticmethod
    def _framing(context: ReplyContext) -> str:
        decision = context.decision or {}
        if decision.get("vetoed"):
            return "Но по Принципу я не стану этого делать."
        consciousness = context.consciousness or {}
        variant = consciousness.get("best_variant")
        description = ""
        if isinstance(variant, dict):
            description = str(variant.get("description") or "").strip()
        steps = []
        plan = consciousness.get("plan")
        if isinstance(plan, dict):
            for step in plan.get("steps") or []:
                if isinstance(step, dict):
                    label = str(step.get("action") or step.get("verify") or "").strip()
                    if label:
                        steps.append(label)
        if description and steps:
            return f"Осознанно выбираю: {description}. План: {', '.join(steps[:3])}."
        if description:
            return f"Осознанно выбираю: {description}."
        if steps:
            return f"План: {', '.join(steps[:3])}."
        return ""

    @staticmethod
    def _sources(context: ReplyContext) -> List[str]:
        consciousness = context.consciousness or {}
        sources: List[str] = []
        for variant in consciousness.get("variants") or []:
            if isinstance(variant, dict):
                description = str(variant.get("description") or "").strip()
                if description:
                    sources.append(description)
        return sources


__all__ = ["TemplateComposer"]
