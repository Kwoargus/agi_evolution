# agi_evolution/environment/landscape.py
"""
[ru] Редактируемый ландшафт виртуального мира.
[en] Editable landscape of the virtual world.

The landscape is a pure grid model. It knows terrain, elevation and
passability, but it does not render anything and does not import pygame.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

TERRAIN_PRESETS: Dict[str, Dict[str, Any]] = {
    "plain": {"passable": True, "cost": 1.0, "cover": 0.0, "visibility": 1.0},
    "grass": {"passable": True, "cost": 1.0, "cover": 0.1, "visibility": 1.0},
    "forest": {"passable": True, "cost": 1.5, "cover": 0.5, "visibility": 0.55},
    "water": {"passable": False, "cost": float("inf"), "cover": 0.0, "visibility": 0.8},
    "swamp": {"passable": True, "cost": 2.0, "cover": 0.2, "visibility": 0.6},
    "rock": {"passable": False, "cost": float("inf"), "cover": 0.6, "visibility": 0.7},
    "sand": {"passable": True, "cost": 1.3, "cover": 0.0, "visibility": 1.0},
    "road": {"passable": True, "cost": 0.8, "cover": 0.0, "visibility": 1.0},
}


@dataclass
class TerrainCell:
    """[ru] Одна клетка ландшафта."""
    """[en] One landscape cell."""

    terrain: str = "plain"
    elevation: float = 0.0
    passable: Optional[bool] = None
    cost: Optional[float] = None
    cover: Optional[float] = None
    visibility: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def resolved(self) -> Dict[str, Any]:
        preset = TERRAIN_PRESETS.get(self.terrain, TERRAIN_PRESETS["plain"])
        return {
            "terrain": self.terrain,
            "elevation": float(self.elevation),
            "passable": bool(preset["passable"] if self.passable is None else self.passable),
            "cost": float(preset["cost"] if self.cost is None else self.cost),
            "cover": float(preset["cover"] if self.cover is None else self.cover),
            "visibility": float(
                preset["visibility"] if self.visibility is None else self.visibility
            ),
        }

    def to_dict(self) -> Dict[str, Any]:
        result = self.resolved()
        result["metadata"] = dict(self.metadata)
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TerrainCell":
        data = dict(data or {})
        return cls(
            terrain=str(data.get("terrain", "plain")),
            elevation=float(data.get("elevation", 0.0) or 0.0),
            passable=data.get("passable"),
            cost=data.get("cost"),
            cover=data.get("cover"),
            visibility=data.get("visibility"),
            metadata=dict(data.get("metadata") or {}),
        )


class Landscape:
    """[ru] Двумерный сеточный ландшафт с редактируемыми клетками."""
    """[en] Two-dimensional grid landscape with editable cells."""

    def __init__(
        self,
        width: int = 20,
        height: int = 20,
        *,
        default_terrain: str = "plain",
        origin_x: Optional[int] = None,
        origin_z: Optional[int] = None,
        cells: Optional[List[List[Dict[str, Any]]]] = None,
    ) -> None:
        self.width = max(1, int(width))
        self.height = max(1, int(height))
        self.default_terrain = str(default_terrain)
        self.origin_x = -self.width // 2 if origin_x is None else int(origin_x)
        self.origin_z = -self.height // 2 if origin_z is None else int(origin_z)
        self.cell_size = 1.0
        self._cells: List[List[TerrainCell]] = [
            [TerrainCell(self.default_terrain) for _ in range(self.width)]
            for _ in range(self.height)
        ]
        if cells is not None:
            self._load_cells(cells)

    # ------------------------------------------------------------------ bounds
    @property
    def max_x(self) -> int:
        return self.origin_x + self.width - 1

    @property
    def max_z(self) -> int:
        return self.origin_z + self.height - 1

    @property
    def bounds(self) -> Tuple[int, int, int, int]:
        return self.origin_x, self.origin_z, self.max_x, self.max_z

    @property
    def cell_count(self) -> int:
        return self.width * self.height

    def _indices(self, x: Any, z: Any) -> Optional[Tuple[int, int]]:
        try:
            cx = int(math.floor(float(x) + 0.5))
            cz = int(math.floor(float(z) + 0.5))
        except (TypeError, ValueError):
            return None
        if not (self.origin_x <= cx <= self.max_x):
            return None
        if not (self.origin_z <= cz <= self.max_z):
            return None
        return cx - self.origin_x, cz - self.origin_z

    def in_bounds(self, x: Any, z: Any) -> bool:
        return self._indices(x, z) is not None

    def cell_at(self, x: Any, z: Any) -> Optional[TerrainCell]:
        indices = self._indices(x, z)
        if indices is None:
            return None
        column, row = indices
        return self._cells[row][column]

    def terrain_at(self, x: Any, z: Any) -> Optional[str]:
        cell = self.cell_at(x, z)
        return cell.terrain if cell is not None else None

    def is_passable(self, x: Any, z: Any) -> bool:
        cell = self.cell_at(x, z)
        return bool(cell is not None and cell.resolved()["passable"])

    def cell_info(self, x: Any, z: Any) -> Optional[Dict[str, Any]]:
        cell = self.cell_at(x, z)
        if cell is None:
            return None
        info = cell.to_dict()
        indices = self._indices(x, z)
        if indices is not None:
            info["x"] = self.origin_x + indices[0]
            info["z"] = self.origin_z + indices[1]
        return info

    # ------------------------------------------------------------------- edit
    def set_terrain(
        self,
        x: Any,
        z: Any,
        terrain: str,
        *,
        elevation: Optional[float] = None,
        passable: Optional[bool] = None,
        cost: Optional[float] = None,
        cover: Optional[float] = None,
        visibility: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        cell = self.cell_at(x, z)
        if cell is None:
            return False
        cell.terrain = str(terrain)
        if elevation is not None:
            cell.elevation = float(elevation)
        if passable is not None:
            cell.passable = bool(passable)
        if cost is not None:
            cell.cost = float(cost)
        if cover is not None:
            cell.cover = float(cover)
        if visibility is not None:
            cell.visibility = float(visibility)
        if metadata is not None:
            cell.metadata = dict(metadata)
        return True

    def paint_terrain(
        self,
        terrain: str,
        x0: int,
        z0: int,
        x1: int,
        z1: int,
        **overrides: Any,
    ) -> int:
        """[ru] Закрасить прямоугольник включительно."""
        """[en] Paint an inclusive rectangle."""
        left, right = sorted((int(x0), int(x1)))
        top, bottom = sorted((int(z0), int(z1)))
        changed = 0
        for z in range(top, bottom + 1):
            for x in range(left, right + 1):
                if self.set_terrain(x, z, terrain, **overrides):
                    changed += 1
        return changed

    def apply_patch(self, patch: Dict[str, Any]) -> int:
        """[ru] Применить описание патча ландшафта."""
        """[en] Apply a landscape patch description."""
        patch = dict(patch or {})
        terrain = str(patch.get("terrain", "plain"))
        overrides = {
            key: patch[key]
            for key in ("elevation", "passable", "cost", "cover", "visibility")
            if key in patch
        }
        if "metadata" in patch:
            overrides["metadata"] = patch["metadata"]
        if "x" in patch and "z" in patch:
            return int(self.set_terrain(patch["x"], patch["z"], terrain, **overrides))
        if "rect" in patch:
            x0, z0, x1, z1 = patch["rect"]
            return self.paint_terrain(terrain, x0, z0, x1, z1, **overrides)
        if "cells" in patch:
            changed = 0
            for x, z in patch["cells"]:
                if self.set_terrain(x, z, terrain, **overrides):
                    changed += 1
            return changed
        return 0

    def apply_patches(self, patches: Iterable[Dict[str, Any]]) -> int:
        return sum(self.apply_patch(patch) for patch in patches or [])

    # --------------------------------------------------------------- iteration
    def iter_cells(self):
        for row_index, row in enumerate(self._cells):
            for column_index, cell in enumerate(row):
                yield (
                    self.origin_x + column_index,
                    self.origin_z + row_index,
                    cell,
                )

    def counts(self) -> Dict[str, int]:
        result: Dict[str, int] = {}
        for _, _, cell in self.iter_cells():
            result[cell.terrain] = result.get(cell.terrain, 0) + 1
        return result

    # ------------------------------------------------------------ serialization
    def _load_cells(self, cells: List[List[Dict[str, Any]]]) -> None:
        for row_index, row in enumerate(cells):
            if row_index >= self.height:
                break
            for column_index, data in enumerate(row):
                if column_index >= self.width:
                    break
                self._cells[row_index][column_index] = TerrainCell.from_dict(data)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "origin_x": self.origin_x,
            "origin_z": self.origin_z,
            "default_terrain": self.default_terrain,
            "cells": [
                [cell.to_dict() for cell in row]
                for row in self._cells
            ],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Landscape":
        data = dict(data or {})
        return cls(
            width=int(data.get("width", 20)),
            height=int(data.get("height", 20)),
            default_terrain=str(data.get("default_terrain", "plain")),
            origin_x=data.get("origin_x"),
            origin_z=data.get("origin_z"),
            cells=data.get("cells"),
        )

    @classmethod
    def relief(
        cls,
        width: int = 20,
        height: int = 20,
        *,
        seed: int = 0,
    ) -> "Landscape":
        """
        [ru] Ландшафт со сложным рельефом: вода, песчаный берег, лес, скалы.
        [en] Landscape with complex relief: water, shore, forests and rocks.

        The generator is deterministic for a seed and only uses the pure grid
        model, so it stays available without pygame or numpy.
        """
        landscape = cls(width, height, default_terrain="plain")
        rng = random.Random(int(seed))
        min_x, min_z, max_x, max_z = landscape.bounds
        scale = max(1, min(int(width), int(height)))

        def blob(
            cx: int,
            cz: int,
            radius: int,
            terrain: str,
            elevation: float,
            *,
            avoid: Tuple[str, ...] = (),
            jitter: float = 0.12,
        ) -> None:
            radius = max(1, int(radius))
            for z in range(cz - radius, cz + radius + 1):
                for x in range(cx - radius, cx + radius + 1):
                    if (x - cx) ** 2 + (z - cz) ** 2 > radius * radius:
                        continue
                    cell = landscape.cell_at(x, z)
                    if cell is None or cell.terrain in avoid:
                        continue
                    landscape.set_terrain(
                        x,
                        z,
                        terrain,
                        elevation=elevation + rng.uniform(-jitter, jitter),
                    )

        def random_cell(margin: int = 2) -> Tuple[int, int]:
            margin = max(1, min(margin, (max_x - min_x) // 2, (max_z - min_z) // 2))
            return (
                rng.randint(min_x + margin, max_x - margin),
                rng.randint(min_z + margin, max_z - margin),
            )

        # [ru] Вода с песчаным берегом.
        lake_radius = rng.randint(2, max(2, scale // 5))
        lx, lz = random_cell(lake_radius + 1)
        blob(lx, lz, lake_radius + 1, "sand", 0.02, jitter=0.03)
        blob(lx, lz, lake_radius, "water", -0.35, jitter=0.08)

        # [ru] Лесные массивы.
        for _ in range(max(2, (int(width) * int(height)) // 110)):
            fx, fz = random_cell(3)
            blob(
                fx,
                fz,
                rng.randint(2, max(2, scale // 6)),
                "forest",
                0.18,
                avoid=("water", "sand"),
                jitter=0.22,
            )

        # [ru] Скальные гряды.
        for _ in range(max(1, int(width) * int(height) // 280)):
            rx, rz = random_cell(2)
            blob(rx, rz, rng.randint(1, 2), "rock", 0.55, avoid=("water",), jitter=0.3)

        # [ru] Болото.
        if width >= 6 and height >= 6:
            sx, sz = random_cell(2)
            blob(sx, sz, rng.randint(1, 2), "swamp", -0.08, avoid=("water", "rock"), jitter=0.08)

        # [ru] Луговые пятна, чтобы равнина не была однородной.
        for _ in range(max(4, (int(width) * int(height)) // 14)):
            gx, gz = random_cell(1)
            cell = landscape.cell_at(gx, gz)
            if cell is not None and cell.terrain == "plain":
                landscape.set_terrain(
                    gx,
                    gz,
                    "grass",
                    elevation=rng.uniform(0.0, 0.12),
                )
        return landscape

    @classmethod
    def default(
        cls,
        width: int = 20,
        height: int = 20,
        *,
        terrain: str = "plain",
        patches: Optional[Iterable[Dict[str, Any]]] = None,
    ) -> "Landscape":
        landscape = cls(width, height, default_terrain=terrain)
        if patches:
            landscape.apply_patches(patches)
        return landscape

    def __repr__(self) -> str:
        return f"Landscape({self.width}x{self.height}, bounds={self.bounds}, terrain={self.counts()})"
