# agi_evolution/applications/chat/composer.py
"""
[ru] LLM-композитор ответа: связный ответ, заземлённый на трассы и знания.
[en] LLM reply composer: a coherent reply grounded on the traces and knowledge.

``LLMReplyComposer`` implements the ``ReplyComposer`` port. It builds a prompt
from the three traces (emotion tone, thinking knowledge — analogies/hypothesis/
questions, consciousness — plan/choice/Principle) and asks a ``TextGenerator``
for the wording. If the generator is unavailable or returns nothing, it falls
back to the deterministic ``TemplateComposer`` so the pipeline never breaks.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from agi_evolution.cognition.dialogue.reply import TemplateComposer
from agi_evolution.cognition.dialogue.tone import tone_from_emotion
from agi_evolution.domain.values.message import ReplyContext, ReplyDraft

SYSTEM_PROMPT = (
    "Ты — бот с конструктивной психикой (рефлексы, инстинкты, эмоции, мышление, сознание). "
    "Отвечай кратко, по-русски, одним абзацем. Опирайся ТОЛЬКО на факты из блока «ЗНАНИЯ»; "
    "если знаний нет — честно скажи об этом и задай уточняющий вопрос. "
    "Соблюдай указанный тон и не противоречь «ОСОЗНАННОМУ ВЫБОРУ» и «ПЛАНУ»."
)


def build_prompt(context: ReplyContext) -> str:
    """[ru] Собрать заземляющий промпт из трасс эмоций/мышления/сознания."""
    """[en] Build the grounding prompt from the emotion/thinking/consciousness traces."""
    lines: List[str] = [f"СООБЩЕНИЕ ПОЛЬЗОВАТЕЛЯ: {context.message.text}"]

    emotion: Dict[str, Any] = context.emotion or {}
    if emotion.get("emotion"):
        lines.append(
            "ЭМОЦИЯ: {name} (интенсивность {intensity}, валентность {valence})".format(
                name=emotion.get("emotion"),
                intensity=emotion.get("intensity"),
                valence=emotion.get("valence"),
            )
        )

    thinking: Dict[str, Any] = context.thinking or {}
    facts: List[str] = []
    for analogy in thinking.get("analogies") or []:
        if isinstance(analogy, dict) and analogy.get("source"):
            facts.append(f"аналог: {analogy['source']} (сходство {analogy.get('similarity')})")
    hypothesis = thinking.get("hypothesis")
    if isinstance(hypothesis, dict) and hypothesis.get("description"):
        facts.append(f"гипотеза: {hypothesis['description']}")
    questions = thinking.get("questions") or []
    if questions:
        facts.append(f"уточняющий вопрос: {questions[0]}")
    lines.append("ЗНАНИЯ: " + ("; ".join(facts) if facts else "нет"))

    consciousness: Dict[str, Any] = context.consciousness or {}
    variant = consciousness.get("best_variant")
    if isinstance(variant, dict) and variant.get("description"):
        lines.append(f"ОСОЗНАННЫЙ ВЫБОР: {variant['description']}")
    plan = consciousness.get("plan")
    if isinstance(plan, dict) and plan.get("steps"):
        steps = [
            str(step.get("action"))
            for step in plan["steps"]
            if isinstance(step, dict) and step.get("action")
        ]
        if steps:
            lines.append("ПЛАН: " + ", ".join(steps))
    if (context.decision or {}).get("vetoed"):
        lines.append("ПРИНЦИП: действие отклонено — вежливо откажись.")

    lines.append("Сформулируй ответ.")
    return "\n".join(lines)


class LLMReplyComposer:
    """[ru] ``ReplyComposer`` на основе порта ``TextGenerator``."""
    """[en] A ``ReplyComposer`` backed by the ``TextGenerator`` port."""

    def __init__(self, generator: Any, *, system_prompt: Optional[str] = None) -> None:
        self.generator = generator
        self.system_prompt = system_prompt or SYSTEM_PROMPT

    def compose(self, context: ReplyContext) -> ReplyDraft:
        emotion: Dict[str, Any] = context.emotion or {}
        tone = tone_from_emotion(emotion.get("emotion"), emotion.get("intensity", 0.0))
        prompt = build_prompt(context)
        body = ""
        try:
            body = str(self.generator.generate(prompt, context.to_dict()) or "")
        except Exception:  # noqa: BLE001 - never break the dialogue on the LLM
            body = ""
        if not body.strip():
            # [ru] Заземлённая заглушка: шаблонный композитор.
            # [en] Grounded fallback: the deterministic template composer.
            return TemplateComposer().compose(context)
        return ReplyDraft(
            tone=tone,
            body=body.strip(),
            framing=TemplateComposer._framing(context),
            sources=self._sources(context),
        )

    @staticmethod
    def _sources(context: ReplyContext) -> List[str]:
        sources: List[str] = []
        for analogy in (context.thinking or {}).get("analogies") or []:
            if isinstance(analogy, dict) and analogy.get("source"):
                sources.append(str(analogy["source"]))
        return sources


__all__ = ["LLMReplyComposer", "build_prompt", "SYSTEM_PROMPT"]
