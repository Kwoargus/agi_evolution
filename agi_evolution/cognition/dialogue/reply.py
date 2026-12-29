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
        think: Dict[str, Any] = context.thinking or {}
        questions = think.get("questions")
        if questions:
            return f"Уточню: {questions[0]}"
        answer = think.get("answer")
        if isinstance(answer, str) and answer.strip():
            return answer.strip()
        hypothesis = think.get("hypothesis")
        if isinstance(hypothesis, dict):
            device = hypothesis.get("invented_device")
            if isinstance(device, dict) and device.get("name"):
                return f"Вижу решение: «{device['name']}»."
            description = str(hypothesis.get("description") or "").strip()
            if description:
                return description
        analogies = think.get("analogies")
        if analogies:
            best = analogies[0] if isinstance(analogies[0], dict) else {}
            source = str(best.get("source") or "").strip()
            similarity = best.get("similarity")
            if source and isinstance(similarity, (int, float)):
                return f"Это похоже на «{source}» (сходство {float(similarity):.2f})."
            if source:
                return f"Это похоже на «{source}»."
        clarified = str(think.get("clarified_task") or "").strip()
        raw = (context.message.text or "").strip()
        if clarified and clarified != raw:
            return f"Понимаю задачу как «{clarified}»."
        if raw:
            return f"Я услышал: «{raw}»."
        return "Я здесь и слушаю."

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
