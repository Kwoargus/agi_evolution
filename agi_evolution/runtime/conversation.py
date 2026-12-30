# agi_evolution/runtime/conversation.py
"""
[ru] Оркестратор текстового диалога.
[en] Text dialogue orchestrator.

``ConversationSession`` runs one turn of the pipeline:

    message -> Perception -> Mind.decide (emotions, thinking, consciousness)
            -> traces -> ReplyComposer -> reply text

The orchestrator is pure (stdlib + cognition + domain): it never calls an LLM
itself — a concrete ``ReplyComposer`` (templates now, LLM later) does that.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from agi_evolution.cognition.dialogue.perception import build_message_perception
from agi_evolution.cognition.dialogue.emotion import emotion_targets, modulation_table
from agi_evolution.cognition.dialogue.knowledge_answer import answer_from_graph
from agi_evolution.cognition.dialogue.reply import TemplateComposer
from agi_evolution.runtime.consciousness_runtime import MetamodelBridge
from agi_evolution.domain.values.message import (
    ChatMessage,
    DialogueContext,
    ReplyDraft,
    ReplyContext,
)


@dataclass
class ConversationStep:
    """[ru] Один ход диалога: вход, ответ и трассы трёх уровней."""
    """[en] One dialogue turn: input, reply and the three level traces."""

    index: int
    text: str
    reply: str
    tone: str = "нейтрально"
    emotion: Dict[str, Any] = field(default_factory=dict)
    thinking: Dict[str, Any] = field(default_factory=dict)
    consciousness: Dict[str, Any] = field(default_factory=dict)
    decision: Dict[str, Any] = field(default_factory=dict)
    knowledge: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index,
            "text": self.text,
            "reply": self.reply,
            "tone": self.tone,
            "emotion": dict(self.emotion),
            "thinking": dict(self.thinking),
            "consciousness": dict(self.consciousness),
            "decision": dict(self.decision),
            "knowledge": dict(self.knowledge),
        }


class ConversationSession:
    """[ru] Сессия диалога поверх психики бота (или чистого ``Mind``)."""
    """[en] A dialogue session on top of a bot's psyche (or a bare ``Mind``)."""

    def __init__(
        self,
        agent: Any,
        *,
        composer: Optional[Any] = None,
        knowledge: Optional[Any] = None,
        metamodel: Optional[Any] = None,
        deliberate: bool = True,
        knowledge_threshold: float = 0.28,
        history_limit: int = 40,
        bot_id: Optional[str] = None,
        position: Optional[Tuple[float, float]] = None,
        health_ratio: float = 1.0,
        session_id: str = "",
    ) -> None:
        self.agent = agent
        # Accept either a Bot (use its mind) or a bare Mind.
        self.mind = getattr(agent, "mind", agent)
        # [ru] Источник знаний для мышления (граф знаний). Если задан, он
        #      подставляется в thinking-скилы (иначе мышление работает без знаний).
        # [en] Knowledge source for thinking (knowledge graph). When given, it is
        #      injected into the thinking skills (otherwise thinking runs blind).
        self.knowledge = knowledge
        if knowledge is not None:
            for skill in (getattr(self.mind, "skills", {}) or {}).values():
                if getattr(skill, "kind", "") == "thinking":
                    skill.provider = knowledge
        # [ru] Мета-модель (Мир/Социум/Себя) и 6-блочный диспетчер сознания.
        #      Если задана мета-модель — сознание обрамляет ответ и записывает
        #      опыт реплики (подмодель Себя).
        # [en] Meta-model (World/Society/Self) and the six-block dispatcher.
        #      When a meta-model is given, consciousness frames the reply and
        #      records the turn as experience (Self submodel).
        self.metamodel = metamodel
        self.deliberate = bool(deliberate)
        self.knowledge_threshold = float(knowledge_threshold)
        if metamodel is not None:
            self.mind.metamodel = metamodel
            self.mind._experience = MetamodelBridge(metamodel)
        self.composer = composer if composer is not None else TemplateComposer()
        resolved_id = bot_id or getattr(agent, "bot_id", None) or "bot"
        self.context = DialogueContext(
            bot_id=str(resolved_id), session_id=session_id, limit=history_limit
        )
        self.steps: List[ConversationStep] = []
        self.position = position
        self.health_ratio = health_ratio
        self.last_error: Optional[str] = None

    # -------------------------------------------------------------------- turn
    def reply(self, text: str) -> ChatMessage:
        """[ru] Обработать сообщение пользователя и вернуть ответ бота."""
        """[en] Process a user message and return the bot's reply."""
        user = ChatMessage.user(text)
        perception = build_message_perception(
            user,
            self.context.turns,
            position=self.position,
            health_ratio=self.health_ratio,
        )
        self.last_error = None
        try:
            self.mind.decide(perception, bot=self.agent)
        except Exception as exc:  # pragma: no cover - defensive
            self.last_error = f"{type(exc).__name__}: {exc}"

        if self.deliberate:
            try:
                self.mind.deliberate(
                    perception,
                    existing=list(getattr(self.mind, "last_proposals", []) or []),
                )
            except Exception as exc:  # pragma: no cover - defensive
                self.last_error = f"{type(exc).__name__}: {exc}"

        traces = self._traces()

        # [ru] Логический ответ по графу знаний: кандидаты, оценка релевантности,
        #      лучший. Если графа нет — раздел пустой.
        # [en] Logical knowledge-graph answer: candidates, relevance scoring, best.
        knowledge: Dict[str, Any] = {}
        graph = getattr(self.knowledge, "graph", None)
        if graph is not None:
            try:
                knowledge = answer_from_graph(
                    graph, user.text, threshold=self.knowledge_threshold
                ).to_dict()
            except Exception:  # noqa: BLE001 - answer engine must not break the turn
                knowledge = {}
        traces["knowledge"] = knowledge

        draft = self.composer.compose(
            ReplyContext(
                message=user,
                history=list(self.context.turns),
                emotion=traces["emotion"],
                thinking=traces["thinking"],
                consciousness=traces["consciousness"],
                decision=traces["decision"],
                knowledge=knowledge,
            )
        )
        reply_text = draft.text().strip() or "…"
        reply = ChatMessage.bot(
            reply_text,
            tone=draft.tone,
            sources=list(draft.sources),
        )
        self.context.add(user)
        self.context.add(reply)
        self.steps.append(
            ConversationStep(
                index=len(self.steps),
                text=user.text,
                reply=reply.text,
                tone=draft.tone,
                emotion=traces["emotion"],
                thinking=traces["thinking"],
                consciousness=traces["consciousness"],
                decision=traces["decision"],
                knowledge=traces["knowledge"],
            )
        )
        self._reflect(user, traces)
        return reply

    # ---------------------------------------------------------------- helpers
    def _traces(self) -> Dict[str, Dict[str, Any]]:
        emotion: Dict[str, Any] = {}
        thinking: Dict[str, Any] = {}
        for skill in (getattr(self.mind, "skills", {}) or {}).values():
            kind = getattr(skill, "kind", "")
            if kind == "emotion" and getattr(skill, "current", None) is not None:
                emotion = skill.current.to_dict()
            elif kind == "thinking":
                thinking = dict(getattr(skill, "last_trace", {}) or {})

        # [ru] Эмоция в трассе: её предрасположенность (цели) и реальное
        #      влияние modulate на текущие предложения бота.
        # [en] Emotion in the trace: its disposition (targets) and the real
        #      modulate effect on the bot's current proposals.
        if emotion:
            emotion["targets"] = emotion_targets(emotion.get("emotion"))
            emotion["modulation"] = modulation_table(
                getattr(self.mind, "last_proposals", [])
            )

        decision: Dict[str, Any] = {}
        last = getattr(self.mind, "last_decision", None)
        if last is not None:
            decision = {
                "action": getattr(getattr(last, "action", None), "kind", None),
                "level": getattr(last, "source_level", None),
                "rule": getattr(last, "rule_id", None),
                "reason": getattr(last, "reason", None),
                "vetoed": bool(getattr(last, "vetoed", False)),
            }

        consciousness: Dict[str, Any] = {}
        deliberation = getattr(self.mind, "last_deliberation", None)
        if deliberation is not None:
            if hasattr(deliberation, "to_dict"):
                consciousness = deliberation.to_dict()
            elif isinstance(deliberation, dict):
                consciousness = dict(deliberation)

        # [ru] Краткая сводка подмодели Себя (цели, число опытов, самооценка).
        # [en] A short Self submodel summary (goals, experience count, esteem).
        if self.metamodel is not None:
            self_model = getattr(self.metamodel, "self_model", None)
            if self_model is not None:
                try:
                    goals = [
                        g.get("goal")
                        for g in self_model.get_active_goals()
                        if isinstance(g, dict)
                    ]
                except Exception:  # pragma: no cover - defensive
                    goals = []
                consciousness["self"] = {
                    "goals": goals,
                    "experiences": len(getattr(self_model, "experiences", []) or []),
                    "self_esteem": round(
                        float(getattr(self_model, "self_esteem", 0.0) or 0.0), 3
                    ),
                }

        return {
            "emotion": emotion,
            "thinking": thinking,
            "consciousness": consciousness,
            "decision": decision,
        }

    # ------------------------------------------------------------------ reflect
    def _reflect(self, user: ChatMessage, traces: Dict[str, Dict[str, Any]]) -> None:
        """[ru] Записать реплику как опыт в подмодель Себя (мета-модель)."""
        """[en] Record the turn as experience in the Self submodel (meta-model)."""
        metamodel = self.metamodel
        if metamodel is None:
            return
        emotion = traces.get("emotion") or {}
        try:
            metamodel.current_emotion = emotion.get("emotion")
            metamodel.current_intensity = float(emotion.get("intensity", 0.0) or 0.0)
        except Exception:  # pragma: no cover - defensive
            pass
        decision = traces.get("decision") or {}
        action = str(decision.get("action") or "wait")
        consciousness = traces.get("consciousness") or {}
        variant = consciousness.get("best_variant")
        consequences = (
            str(variant.get("description") or "").strip()
            if isinstance(variant, dict)
            else ""
        ) or "ответ сформирован"
        success = (
            not decision.get("vetoed") and action not in ("wait", "") and self.last_error is None
        )
        try:
            metamodel.reflect(
                event=user.text,
                action=action,
                consequences=consequences,
                success=bool(success),
                reward=0.0,
            )
        except Exception as exc:  # pragma: no cover - defensive
            self.last_error = f"{type(exc).__name__}: {exc}"

    def history(self) -> List[ChatMessage]:
        return list(self.context.turns)

    def last_reply(self) -> Optional[ChatMessage]:
        for message in reversed(self.context.turns):
            if message.role.value == "bot":
                return message
        return None


__all__ = ["ConversationSession", "ConversationStep"]
