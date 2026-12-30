# agi_evolution/applications/chat/wiring.py
"""
[ru] Сборка чат-сессии: бот, знания, композитор и мета-модель.
[en] Wiring the chat session: bot, knowledge, composer and meta-model.

A single entry point that assembles the pipeline used by ``chat_app`` and tests:
a ``Bot`` (with the five psyche skills from the genome), an optional knowledge
provider, a reply composer (template by default, LLM on request) and the
``MetaModel`` for conscious framing and experience.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from agi_evolution.applications.chat.composer import LLMReplyComposer, SYSTEM_PROMPT
from agi_evolution.cognition.consciousness.metamodel import MetaModel
from agi_evolution.cognition.dialogue.reply import TemplateComposer
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.entities.knowledge_graph import KnowledgeGraph
from agi_evolution.infrastructure.language.llm_client import OpenAICompatibleLLM
from agi_evolution.knowledge.graphs import KnowledgeGraphProvider
from agi_evolution.runtime.agent import Bot
from agi_evolution.runtime.conversation import ConversationSession
from agi_evolution.runtime.embodiment import GridBody

ROOT = Path(__file__).resolve().parents[3]
ARTICLES_GRAPH = ROOT / "data" / "knowledge" / "agi_articles_graph.json"


def _load_articles_graph() -> Optional[KnowledgeGraph]:
    """[ru] Загрузить граф, собранный из статей об AGI (если он есть)."""
    """[en] Load the knowledge graph built from the AGI articles (if present)."""
    try:
        import json

        data = json.loads(ARTICLES_GRAPH.read_text(encoding="utf-8"))
        return KnowledgeGraph.from_dict(data)
    except Exception:  # noqa: BLE001 - missing file / bad json -> fall back to seed
        return None


def _load_articles_graph_from_db(graph_id: str = "agi_articles") -> Optional[KnowledgeGraph]:
    """[ru] Загрузить граф статей из PostgreSQL (schema agi_evolution)."""
    """[en] Load the articles graph from PostgreSQL (schema agi_evolution)."""
    try:
        from agi_evolution.infrastructure.repositories.knowledge_graph_repository import (
            PostgresKnowledgeGraphRepository,
        )

        return PostgresKnowledgeGraphRepository().load_graph(graph_id)
    except Exception:  # noqa: BLE001 - DB unavailable -> fall back
        return None


def build_knowledge_provider(kind: Any = "seed") -> Optional[Any]:
    """[ru] Источник знаний: ``seed`` | ``articles`` | ``db`` | ``none`` или готовый провайдер."""
    """[en] Knowledge source: ``seed`` | ``articles`` | ``db`` | ``none`` or a provider."""
    if kind is not None and not isinstance(kind, str):
        return kind
    normalized = str(kind or "none").strip().lower()
    if normalized in ("none", "off", "no", ""):
        return None
    if normalized in ("articles", "agi_articles", "docs", "doc"):
        graph = _load_articles_graph()
        if graph is not None:
            return KnowledgeGraphProvider(graph=graph)
    if normalized in ("db", "postgres", "database"):
        graph = _load_articles_graph_from_db()
        if graph is not None:
            return KnowledgeGraphProvider(graph=graph)
    return KnowledgeGraphProvider()


def build_composer(
    *,
    use_llm: bool = False,
    generator: Optional[Any] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
) -> Any:
    """[ru] Композитор ответа: LLM при наличии генератора, иначе шаблонный."""
    """[en] Reply composer: LLM when a generator is available, else template."""
    if generator is None and use_llm:
        generator = OpenAICompatibleLLM(
            base_url=base_url, model=model, system_prompt=SYSTEM_PROMPT
        )
    if generator is not None:
        return LLMReplyComposer(generator)
    return TemplateComposer()


def build_chat_session(
    *,
    bot_id: str = "chat-bot",
    seed: int = 7,
    knowledge: str = "seed",
    genome: Optional[BotGenome] = None,
    use_llm: bool = False,
    generator: Optional[Any] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
    composer: Optional[Any] = None,
    metamodel: Optional[Any] = None,
    history_limit: int = 40,
) -> ConversationSession:
    """[ru] Собрать готовую к диалогу сессию (офлайн по умолчанию)."""
    """[en] Assemble a dialogue-ready session (offline by default)."""
    genome = genome or BotGenome.default()
    bot = Bot(genome, GridBody(0, 0, heading=0, seed=seed))
    provider = build_knowledge_provider(knowledge)
    if composer is None:
        composer = build_composer(
            use_llm=use_llm, generator=generator, base_url=base_url, model=model
        )
    meta = metamodel if metamodel is not None else MetaModel(bot_id=bot_id)
    return ConversationSession(
        bot,
        composer=composer,
        knowledge=provider,
        metamodel=meta,
        bot_id=bot_id,
        history_limit=history_limit,
    )


__all__ = ["build_knowledge_provider", "build_composer", "build_chat_session"]
