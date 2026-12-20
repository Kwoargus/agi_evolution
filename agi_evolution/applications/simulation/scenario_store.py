# agi_evolution/applications/simulation/scenario_store.py
"""
[ru] Сохранение и загрузка сценариев Universe.
[en] Persistence of Universe scenarios.

Scenarios are plain JSON documents. They contain the editable landscape, world
objects, bot start, task and success criteria, but no runtime state.
"""

from __future__ import annotations

import copy
import json
import random
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from agi_evolution.environment import Landscape

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SCENARIO_DIR = PROJECT_ROOT / "data" / "universe_scenarios"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


def _default_start(landscape: Landscape) -> Dict[str, Any]:
    """[ru] Стартовая клетка бота: центр или ближайшая проходимая."""
    """[en] Bot start: the center or the nearest passable cell."""
    if landscape.is_passable(0, 0):
        return {"x": 0.0, "z": 0.0, "heading": 0}
    min_x, min_z, max_x, max_z = landscape.bounds
    limit = max(landscape.width, landscape.height)
    for radius in range(1, limit + 1):
        for dz in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                if max(abs(dx), abs(dz)) != radius:
                    continue
                if landscape.is_passable(dx, dz):
                    return {"x": float(dx), "z": float(dz), "heading": 0}
    return {"x": float(min_x), "z": float(min_z), "heading": 0}


def default_definition(
    name: str = "Новый сценарий",
    *,
    mode: str = "training",
    width: int = 20,
    height: int = 20,
    relief: bool = True,
) -> Dict[str, Any]:
    """[ru] Новое описание сценария; по умолчанию со сложным рельефом."""
    """[en] New scenario definition; complex relief by default."""
    seed = random.randrange(1, 10**6)
    landscape = (
        Landscape.relief(width, height, seed=seed)
        if relief
        else Landscape.default(width, height)
    )
    return {
        "scenario_id": _new_id(),
        "name": str(name),
        "mode": str(mode),
        "task": "найти еду и выжить",
        "max_steps": 200,
        "success_criteria": {
            "min_food_collected": 3,
            "min_alive": 1,
        },
        "landscape": landscape.to_dict(),
        "objects": [],
        "bot_start": _default_start(landscape),
        "goal": None,
        "seed": seed,
        "created_at": _now(),
        "updated_at": _now(),
    }


def normalize_definition(data: Dict[str, Any]) -> Dict[str, Any]:
    """[ru] Привести загруженный сценарий к актуальной схеме."""
    """[en] Normalize a loaded scenario to the current schema."""
    data = copy.deepcopy(dict(data or {}))
    result = default_definition(relief=False)
    result.update(data)
    result["scenario_id"] = str(result.get("scenario_id") or _new_id())
    result["name"] = str(result.get("name") or "Сценарий")
    result["mode"] = str(result.get("mode") or "training")
    if result["mode"] not in ("training", "test", "demo"):
        result["mode"] = "training"
    result["task"] = str(result.get("task") or "")
    result["max_steps"] = max(1, int(result.get("max_steps", 200) or 200))
    result["success_criteria"] = dict(result.get("success_criteria") or {})
    result["objects"] = [dict(item) for item in (result.get("objects") or []) if item]
    result["bot_start"] = dict(
        result.get("bot_start") or {"x": 0.0, "z": 0.0, "heading": 0}
    )
    goal = result.get("goal")
    if isinstance(goal, dict):
        goal = [float(goal.get("x", 0.0)), float(goal.get("z", 0.0))]
    elif isinstance(goal, (list, tuple)) and len(goal) == 2:
        goal = [float(goal[0]), float(goal[1])]
    else:
        goal = None
    result["goal"] = goal
    result["seed"] = int(result.get("seed", 0) or 0)
    if not isinstance(result.get("landscape"), dict):
        result["landscape"] = default_definition(relief=False)["landscape"]
    if not isinstance(result.get("created_at"), str) or not result["created_at"]:
        result["created_at"] = _now()
    result["updated_at"] = _now()
    # [ru] Сохраняем только сериализуемые поля объектов.
    result["objects"] = [
        {
            key: item[key]
            for key in (
                "object_id",
                "kind",
                "x",
                "z",
                "radius",
                "name",
                "smell",
                "sound",
                "image",
                "loudness",
                "temperature",
                "danger_level",
                "nutrition",
                "hp",
                "max_hp",
                "speed",
                "behavior",
                "metadata",
            )
            if key in item
        }
        for item in result["objects"]
    ]
    return result


def definition_from_landscape(
    landscape: Landscape,
    objects: List[Dict[str, Any]],
    *,
    name: str,
    mode: str,
    task: str,
    max_steps: int,
    success_criteria: Dict[str, Any],
    bot_start: Dict[str, Any],
    goal: Optional[List[float]],
    seed: int = 0,
    scenario_id: Optional[str] = None,
    kinsmen: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """[ru] Собрать описание сценария из состояния конструктора."""
    """[en] Build a scenario definition from constructor state."""
    data = default_definition(name=name, mode=mode, relief=False)
    if scenario_id:
        data["scenario_id"] = str(scenario_id)
    if kinsmen is not None:
        data["kinsmen"] = copy.deepcopy(list(kinsmen))
    data.update(
        {
            "task": str(task),
            "max_steps": max(1, int(max_steps)),
            "success_criteria": dict(success_criteria),
            "landscape": landscape.to_dict(),
            "objects": [dict(item) for item in objects],
            "bot_start": dict(bot_start),
            "goal": list(goal) if goal is not None else None,
            "seed": int(seed),
            "updated_at": _now(),
        }
    )
    return normalize_definition(data)


class ScenarioStore:
    """[ru] Файловое хранилище сценариев."""
    """[en] File-backed scenario storage."""

    def __init__(self, directory: Optional[Path] = None) -> None:
        self.directory = Path(directory) if directory is not None else DEFAULT_SCENARIO_DIR

    def ensure_directory(self) -> None:
        self.directory.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _safe_id(value: str) -> str:
        value = str(value or "").strip()
        if re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", value):
            return value
        return _new_id()

    def _path(self, scenario_id: str) -> Path:
        return self.directory / f"{self._safe_id(scenario_id)}.json"

    def list(self) -> List[Dict[str, Any]]:
        if not self.directory.is_dir():
            return []
        summaries: List[Dict[str, Any]] = []
        for path in sorted(self.directory.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            definition = normalize_definition(data)
            definition["scenario_id"] = path.stem
            summaries.append(
                {
                    "scenario_id": path.stem,
                    "name": definition["name"],
                    "mode": definition["mode"],
                    "task": definition["task"],
                    "max_steps": definition["max_steps"],
                    "objects": len(definition["objects"]),
                    "landscape": (
                        definition["landscape"].get("width", 0),
                        definition["landscape"].get("height", 0),
                    ),
                    "updated_at": definition["updated_at"],
                    "path": str(path),
                }
            )
        summaries.sort(key=lambda item: item["name"].lower())
        return summaries

    def load(self, scenario_id: str) -> Dict[str, Any]:
        path = self._path(scenario_id)
        data = json.loads(path.read_text(encoding="utf-8"))
        definition = normalize_definition(data)
        definition["scenario_id"] = path.stem
        return definition

    def save(self, definition: Dict[str, Any]) -> Dict[str, Any]:
        self.ensure_directory()
        result = normalize_definition(definition)
        scenario_id = self._safe_id(result.get("scenario_id") or _new_id())
        result["scenario_id"] = scenario_id
        result["updated_at"] = _now()
        path = self._path(scenario_id)
        path.write_text(
            json.dumps(result, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return result

    def delete(self, scenario_id: str) -> bool:
        path = self._path(scenario_id)
        if path.is_file():
            path.unlink()
            return True
        return False


def landscape_from_definition(definition: Dict[str, Any]) -> Landscape:
    return Landscape.from_dict(definition["landscape"])
