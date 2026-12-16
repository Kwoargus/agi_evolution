# agi_evolution/cognition/memory/map_memory.py
"""
[ru] Память карты: какие клетки бот видел/посещал, что там за ландшафт и
объекты, где и когда последний раз встречался хищник.
[en] Map memory: which cells the bot saw/visited, their terrain and objects,
and where/when a predator was last seen.

Pure cognition layer: standard library only. The Body updates this memory from
the world it senses; the Mind and skills read aggregates from it.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple


@dataclass
class CellRecord:
    """[ru] Что бот знает о клетке."""
    """[en] What the bot knows about a cell."""

    terrain: Optional[str] = None
    visited: bool = False
    last_seen_step: int = 0
    objects: Dict[str, int] = field(default_factory=dict)
    food_count: int = 0
    predator_last_seen_step: int = -1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "terrain": self.terrain,
            "visited": bool(self.visited),
            "last_seen_step": int(self.last_seen_step),
            "objects": {str(k): int(v) for k, v in self.objects.items()},
            "food_count": int(self.food_count),
            "predator_last_seen_step": int(self.predator_last_seen_step),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CellRecord":
        data = dict(data or {})
        return cls(
            terrain=data.get("terrain"),
            visited=bool(data.get("visited", False)),
            last_seen_step=int(data.get("last_seen_step", 0) or 0),
            objects={str(k): int(v) for k, v in (data.get("objects") or {}).items()},
            food_count=int(data.get("food_count", 0) or 0),
            predator_last_seen_step=int(data.get("predator_last_seen_step", -1) or -1),
        )


class MapMemory:
    """[ru] Карта известных боту клеток и объектов."""
    """[en] Map of cells and objects known to the bot."""

    # [ru] Виды, которые уходят с карты: еду и добычу бот хватает, добыча
    #      убегает. Их память надо стирать, когда бот смотрит на клетку и
    #      уже ничего там не видит, иначе он весь сценарий идёт к съеденному
    #      яблоку и не доходит ни до цели, ни до живой добычи.
    # [en] Kinds that leave the map: the bot grabs food and prey, and prey runs
    #      away. Their memory must be erased when the bot looks at the cell and
    #      finds nothing there, otherwise it spends the whole scenario walking to
    #      an eaten apple and never reaches the goal or a living prey.
    _CONSUMABLE_KINDS = ("food", "prey")

    def __init__(self) -> None:
        self.cells: Dict[Tuple[int, int], CellRecord] = {}
        self.step: int = 0

    # ------------------------------------------------------------------ write
    def _record(self, x: int, z: int) -> CellRecord:
        key = (int(x), int(z))
        record = self.cells.get(key)
        if record is None:
            record = CellRecord()
            self.cells[key] = record
        return record

    def mark_visited(self, x: float, z: float, step: int = 0) -> None:
        record = self._record(round(x), round(z))
        record.visited = True
        record.last_seen_step = int(step)

    def set_terrain(self, x: int, z: int, terrain: Optional[str], step: int = 0) -> None:
        record = self._record(x, z)
        if terrain is not None:
            record.terrain = str(terrain)
        record.last_seen_step = int(step)

    def record_object(
        self,
        x: int,
        z: int,
        kind: str,
        step: int = 0,
    ) -> None:
        record = self._record(x, z)
        kind = str(kind)
        record.objects[kind] = int(record.objects.get(kind, 0)) + 1
        if kind in ("food", "prey"):
            record.food_count += 1
        if kind == "predator":
            record.predator_last_seen_step = int(step)
        record.last_seen_step = int(step)

    def update_from_world(
        self,
        world: Any,
        x: float,
        z: float,
        vision_range: float,
        step: int = 0,
    ) -> None:
        """[ru] Записать текущую клетку (посещена) и объекты в поле зрения.
        [en] Record the current cell (visited) and objects within vision."""
        step = int(step)
        self.step = step
        self.mark_visited(x, z, step)
        terrain_at = getattr(world, "terrain_at", None)
        current = self._record(round(x), round(z))
        if callable(terrain_at):
            try:
                current.terrain = terrain_at(round(x), round(z)) or current.terrain
            except Exception:  # pragma: no cover - defensive
                pass
        vision = max(0.0, float(vision_range))
        observed: Dict[Tuple[int, int], Dict[str, int]] = {}
        for obj in list(getattr(world, "objects", []) or []):
            if not getattr(obj, "active", True):
                continue
            ox = float(getattr(obj, "x", 0.0) or 0.0)
            oz = float(getattr(obj, "z", 0.0) or 0.0)
            dx = ox - float(x)
            dz = oz - float(z)
            if (dx * dx + dz * dz) > vision * vision:
                continue
            cx = round(ox)
            cz = round(oz)
            record = self._record(cx, cz)
            if callable(terrain_at):
                try:
                    record.terrain = terrain_at(cx, cz) or record.terrain
                except Exception:  # pragma: no cover - defensive
                    pass
            kind = str(getattr(obj, "kind", "object"))
            record.objects[kind] = int(record.objects.get(kind, 0)) + 1
            if kind in self._CONSUMABLE_KINDS:
                record.food_count += 1
            if kind == "predator":
                record.predator_last_seen_step = step
            record.last_seen_step = step
            observed.setdefault((cx, cz), {})
            observed[(cx, cz)][kind] = observed[(cx, cz)].get(kind, 0) + 1
        self._forget_taken(x, z, vision, observed)

    def _forget_taken(
        self,
        x: float,
        z: float,
        vision: float,
        observed: Dict[Tuple[int, int], Dict[str, int]],
    ) -> None:
        """
        [ru] Что видно сейчас, то и помним. Клетки целиком внутри поля зрения
             обзорщик осмотрел все: если еды там больше нет, память о ней надо
             снять, иначе «иду к ближайшей известной еде» навсегда остаётся
             ходьбой к пустой клетке. Клетки вне полного обзора не трогали: там
             память — единственное, что бот знает.
        [en] Memory matches what is seen. Cells wholly inside the field of view
             have been looked through: if their food is gone the memory of it
             must be lifted, otherwise "walk to the nearest known food" stays a
             walk to an empty cell forever. Cells outside the full view are left
             alone: there memory is all the bot knows.
        """
        # [ru] Клетка осмотрена целиком, когда её центр на одну клетку ближе
        #      границы обзора: объект в ней не мог остаться незамеченным.
        # [en] A cell is fully inspected when its centre sits one cell inside
        #      the edge of the view: nothing in it could have escaped notice.
        live = max(0.0, vision - 1.0)
        for key, record in list(self.cells.items()):
            if math.hypot(key[0] - float(x), key[1] - float(z)) > live:
                continue
            here = observed.get(key) or {}
            for kind in self._CONSUMABLE_KINDS:
                seen = int(here.get(kind, 0))
                if int(record.objects.get(kind, 0)) <= 0:
                    continue
                if seen > 0:
                    record.objects[kind] = seen
                else:
                    record.objects.pop(kind, None)
            record.food_count = sum(
                int(record.objects.get(kind, 0)) for kind in self._CONSUMABLE_KINDS
            )

    def consume(
        self,
        x: float,
        z: float,
        kind: str = "food",
        count: int = 1,
    ) -> int:
        """
        [ru] Объект забран из клетки: память обязана узнать об этом сразу,
             не дожидаясь, пока бот снова посмотрит на это место.
             Возвращает, сколько таких объектов там ещё осталось.
        [en] An object was taken from the cell: memory must learn it at once,
             without waiting for the bot to look at that place again.
             Returns how many such objects are left there.
        """
        record = self.cells.get((int(round(x)), int(round(z))))
        if record is None:
            return 0
        kind = str(kind)
        remaining = int(record.objects.get(kind, 0)) - max(1, int(count))
        if remaining > 0:
            record.objects[kind] = remaining
        else:
            record.objects.pop(kind, None)
        record.food_count = sum(
            int(record.objects.get(other, 0)) for other in self._CONSUMABLE_KINDS
        )
        return max(0, remaining)

    # ------------------------------------------------------------------ merge
    def merge(self, other: "MapMemory") -> int:
        """[ru] Влить чужие знания (объединение). Возвращает число новых клеток."""
        """[en] Merge another memory (union). Returns the number of new cells."""
        if not isinstance(other, MapMemory):
            other = MapMemory.from_dict(other)
        added = 0
        for key, remote in other.cells.items():
            local = self.cells.get(key)
            if local is None:
                self.cells[key] = CellRecord.from_dict(remote.to_dict())
                added += 1
                continue
            if remote.terrain is not None and local.terrain is None:
                local.terrain = remote.terrain
            local.visited = local.visited or remote.visited
            if remote.last_seen_step > local.last_seen_step:
                local.last_seen_step = remote.last_seen_step
            for kind, count in remote.objects.items():
                local.objects[kind] = max(int(local.objects.get(kind, 0)), int(count))
            local.food_count = max(int(local.food_count), int(remote.food_count))
            local.predator_last_seen_step = max(
                int(local.predator_last_seen_step), int(remote.predator_last_seen_step)
            )
        return added

    def diff(self, other: "MapMemory") -> "MapMemory":
        """[ru] Клетки, которые знает этот бот, но, возможно, не знает другой."""
        """[en] Cells this bot knows that the other memory may not know."""
        if not isinstance(other, MapMemory):
            other = MapMemory.from_dict(other)
        result = MapMemory()
        for key, record in self.cells.items():
            if key not in other.cells:
                result.cells[key] = CellRecord.from_dict(record.to_dict())
        return result

    # ------------------------------------------------------------------ query
    def known_cells(self) -> int:
        return len(self.cells)

    def visited_cells(self) -> int:
        return sum(1 for record in self.cells.values() if record.visited)

    def frontier(self) -> List[Tuple[int, int]]:
        """[ru] Известные клетки, соседние с ещё неизвестными (для исследования)."""
        """[en] Known cells adjacent to unknown ones (exploration frontier)."""
        result: List[Tuple[int, int]] = []
        for (x, z) in self.cells:
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (x + dx, z + dz) not in self.cells:
                    result.append((x, z))
                    break
        return result

    def nearest(
        self,
        kind: str,
        x: float,
        z: float,
        *,
        visited_only: bool = False,
    ) -> Optional[Tuple[int, int, float]]:
        """[ru] Ближайшая известная клетка с объектом данного типа: (x, z, dist)."""
        """[en] Nearest known cell holding an object of the kind: (x, z, dist)."""
        kind = str(kind)
        best: Optional[Tuple[int, int, float]] = None
        for (cx, cz), record in self.cells.items():
            if record.objects.get(kind, 0) <= 0:
                continue
            if visited_only and not record.visited:
                continue
            dist = ((cx - x) ** 2 + (cz - z) ** 2) ** 0.5
            if best is None or dist < best[2]:
                best = (cx, cz, dist)
        return best

    def known_predators(self, since_step: int = -1) -> List[Tuple[int, int, int]]:
        """[ru] Известные клетки с хищником и шагом последней встречи.
        Опционально — только встречи не раньше since_step."""
        """[en] Known predator cells with the step of the last sighting.
        Optionally only sightings at or after since_step."""
        result: List[Tuple[int, int, int]] = []
        for (cx, cz), record in self.cells.items():
            step = int(record.predator_last_seen_step)
            if step < 0:
                continue
            if since_step >= 0 and step < since_step:
                continue
            result.append((cx, cz, step))
        return result

    # ------------------------------------------------------------- (de)serialize
    def to_dict(self) -> Dict[str, Any]:
        return {
            "step": int(self.step),
            "cells": [
                {"x": int(x), "z": int(z), **record.to_dict()}
                for (x, z), record in self.cells.items()
            ],
        }

    @classmethod
    def from_dict(cls, data: Any) -> "MapMemory":
        if isinstance(data, MapMemory):
            return data
        memory = cls()
        data = dict(data or {})
        memory.step = int(data.get("step", 0) or 0)
        for item in data.get("cells") or []:
            try:
                x = int(item.get("x"))
                z = int(item.get("z"))
            except (TypeError, ValueError):
                continue
            memory.cells[(x, z)] = CellRecord.from_dict(item)
        return memory

    def summary(self) -> Dict[str, Any]:
        predators = sum(
            1 for record in self.cells.values() if record.predator_last_seen_step >= 0
        )
        return {
            "known_cells": self.known_cells(),
            "visited_cells": self.visited_cells(),
            "known_predator_cells": predators,
            "frontier": len(self.frontier()),
        }
