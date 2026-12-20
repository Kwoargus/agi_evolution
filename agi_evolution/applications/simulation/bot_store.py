# agi_evolution/applications/simulation/bot_store.py
"""
[ru] Локальное хранилище ботов для демонстрационного интерфейса.
[en] Local bot storage for the demo interface.

The PostgreSQL repository remains the production adapter. This small JSON store
guarantees that the Universe launcher can offer "saved bots" even when the
database is not configured or the bot tables are not applied yet.
"""

from __future__ import annotations

import copy
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.entities.identity import BotIdentity, generate_identity
from agi_evolution.runtime.agent import Bot
from agi_evolution.runtime.embodiment import GridBody

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_BOT_DIR = PROJECT_ROOT / "data" / "universe_bots"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class BotStore:
    """[ru] Файловое хранилище Bot/identity/genome/skills."""
    """[en] File-backed Bot/identity/genome/skills storage."""

    def __init__(self, directory: Optional[Path] = None) -> None:
        self.directory = Path(directory) if directory is not None else DEFAULT_BOT_DIR

    def ensure_directory(self) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)

    def _path(self, bot_id: str) -> Path:
        safe = str(bot_id).strip()
        if not safe or "/" in safe or "\\" in safe:
            safe = uuid.uuid4().hex
        return self.directory / f"{safe}.json"

    def list(self) -> List[Dict[str, Any]]:
        if not self.directory.is_dir():
            return []
        result: List[Dict[str, Any]] = []
        for path in sorted(self.directory.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            identity = data.get("identity") or {}
            result.append(
                {
                    "bot_id": str(identity.get("bot_id") or path.stem),
                    "full_name": identity.get("full_name") or "Без имени",
                    "generation": int(identity.get("generation", 0) or 0),
                    "genome_id": identity.get("genome_id"),
                    "saved_at": data.get("saved_at") or identity.get("created_at"),
                    "path": str(path),
                }
            )
        result.sort(key=lambda item: str(item["full_name"]).lower())
        return result

    def save(self, bot: Bot) -> Dict[str, Any]:
        self.ensure_directory()
        skills: List[Dict[str, Any]] = []
        for skill in getattr(bot.mind, "skills", {}).values():
            if hasattr(skill, "snapshot"):
                snapshot = skill.snapshot()
                skills.append(
                    {
                        "skill_id": snapshot.get("skill_id"),
                        "kind": snapshot.get("kind"),
                        "version": snapshot.get("version"),
                        "stats": copy.deepcopy(snapshot.get("stats", {})),
                    }
                )
        record = {
            "identity": bot.identity.to_dict(),
            "genome": bot.genome.to_dict(),
            "body": bot.body.status() if hasattr(bot.body, "status") else {},
            "skills": skills,
            "step_index": int(getattr(bot, "step_index", 0) or 0),
            "role": str(getattr(bot, "role", "player") or "player"),
            "saved_at": _now(),
        }
        self._path(bot.bot_id).write_text(
            json.dumps(record, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return {
            "bot_id": bot.bot_id,
            "full_name": bot.full_name,
            "path": str(self._path(bot.bot_id)),
        }

    def load(self, bot_id: str) -> Bot:
        path = self._path(bot_id)
        data = json.loads(path.read_text(encoding="utf-8"))
        genome = BotGenome.from_dict(data.get("genome") or {})
        identity = BotIdentity.from_dict(data.get("identity") or {"bot_id": bot_id})
        if identity.genome_id is None:
            identity = BotIdentity(
                bot_id=identity.bot_id,
                full_name=identity.full_name,
                gender=identity.gender,
                generation=identity.generation,
                parent_a=identity.parent_a,
                parent_b=identity.parent_b,
                genome_id=genome.genome_id,
                created_at=identity.created_at,
            )
        body = GridBody(
            x=0.0,
            z=0.0,
            max_hp=int(genome.get("max_hp", 100) or 100),
            step_size=float(genome.get("step_size", 1.0) or 1.0),
            run_step_size=float(genome.get("run_step_size", 2.0) or 2.0),
            move_mode=str(genome.get("move_mode", "walk") or "walk"),
            perception_range=float(genome.get("vision_range", genome.get("perception_range", 5.0)) or 5.0),
            vision_range=float(genome.get("vision_range", 5.0) or 5.0),
            hearing_range=float(genome.get("hearing_range", 3.0) or 3.0),
            touch_range=float(genome.get("touch_range", 1.0) or 1.0),
            smell_range=float(genome.get("smell_range", 1.5) or 1.5),
        )
        body_state = data.get("body") or {}
        body.food_reserve = int(body_state.get("food_reserve", 0) or 0)
        body.food_collected = int(body_state.get("food_collected", 0) or 0)
        body.fruits = int(body_state.get("fruits", 0) or 0)
        body.meat = int(body_state.get("meat", 0) or 0)
        body.food_eaten = int(body_state.get("food_eaten", 0) or 0)
        from agi_evolution.cognition.memory.map_memory import MapMemory

        body.map_memory = MapMemory.from_dict(body_state.get("map_memory") or {})
        from agi_evolution.knowledge.emotions.graphrag import build_seed_emotion_graph

        bot = Bot(
            genome,
            body,
            identity=identity,
            role=str(data.get("role", "player") or "player"),
            emotion_graph=build_seed_emotion_graph(),
        )
        bot.step_index = int(data.get("step_index", 0) or 0)
        for snapshot in data.get("skills") or []:
            skill = bot.mind.skills.get(snapshot.get("skill_id"))
            if skill is not None and isinstance(snapshot.get("stats"), dict):
                skill.stats.update(snapshot["stats"])
        return bot

    def delete(self, bot_id: str) -> bool:
        path = self._path(bot_id)
        if path.is_file():
            path.unlink()
            return True
        return False

    @staticmethod
    def create_new(seed: Optional[Any] = None) -> Bot:
        genome = BotGenome.default()
        identity = generate_identity(seed=seed, genome_id=genome.genome_id)
        body = GridBody(
            x=0.0,
            z=0.0,
            max_hp=int(genome.get("max_hp", 100) or 100),
            step_size=float(genome.get("step_size", 1.0) or 1.0),
            run_step_size=float(genome.get("run_step_size", 2.0) or 2.0),
            move_mode=str(genome.get("move_mode", "walk") or "walk"),
            perception_range=float(genome.get("vision_range", genome.get("perception_range", 5.0)) or 5.0),
            vision_range=float(genome.get("vision_range", 5.0) or 5.0),
            hearing_range=float(genome.get("hearing_range", 3.0) or 3.0),
            touch_range=float(genome.get("touch_range", 1.0) or 1.0),
            smell_range=float(genome.get("smell_range", 1.5) or 1.5),
        )
        return Bot(genome, body, identity=identity)
