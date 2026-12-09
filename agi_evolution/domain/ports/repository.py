# agi_evolution/domain/ports/repository.py
"""
[ru] Порт хранения ботов, геномов и исходов.
[en] Persistence port for bots, genomes and outcomes.

The runtime accepts any object that follows this protocol. Concrete adapters
live in ``infrastructure.repositories`` and may use psycopg2 lazily.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Protocol

from agi_evolution.domain.values.action import ActionResult


class BotRepository(Protocol):
    """[ru] Минимальный контракт хранилища ботов."""

    def save_genome(self, genome: Any) -> str:
        ...

    def save_bot(self, bot: Any) -> str:
        ...

    def load_bot(self, bot_id: str) -> Dict[str, Any]:
        ...

    def load_genome(self, genome_id: str) -> Dict[str, Any]:
        ...

    def log_outcome(
        self,
        bot_id: str,
        result: ActionResult,
        *,
        scenario: Optional[str] = None,
        step: Optional[int] = None,
    ) -> None:
        ...

    def outcomes(self, bot_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        ...

    def genealogy(self, bot_id: str) -> Dict[str, Any]:
        ...
