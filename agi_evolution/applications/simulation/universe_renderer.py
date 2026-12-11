# agi_evolution/applications/simulation/universe_renderer.py
"""
[ru] Pygame-рендер ландшафта, объектов и ботов Universe.
[en] Pygame renderer for Universe landscape, objects and bots.

The renderer only reads the world. It never changes the Universe and never
chooses actions for a bot. Its projection is a light pseudo-3D top-down view:
yaw rotates the grid, pitch compresses depth and elevation raises cells.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

import pygame

from agi_evolution.environment import Landscape, Universe

TERRAIN_COLORS: Dict[str, Tuple[int, int, int]] = {
    "plain": (119, 148, 92),
    "grass": (91, 146, 73),
    "forest": (45, 105, 63),
    "water": (53, 116, 169),
    "swamp": (81, 103, 79),
    "rock": (118, 118, 124),
    "sand": (193, 174, 117),
    "road": (151, 139, 120),
}

OBJECT_COLORS: Dict[str, Tuple[int, int, int]] = {
    "food": (220, 210, 72),
    "fire": (239, 105, 42),
    "prey": (120, 198, 214),
    "predator": (206, 63, 70),
    "shelter": (176, 108, 74),
}

OBJECT_GLYPHS: Dict[str, str] = {
    "food": "Е",
    "fire": "О",
    "prey": "Д",
    "predator": "Х",
    "shelter": "У",
}

BACKGROUND = (18, 22, 27)
GRID_LINE = (24, 29, 35)
TEXT = (226, 232, 238)
MUTED = (142, 154, 166)
BOT_COLOR = (104, 220, 224)
BOT_DARK = (21, 82, 91)
GOAL_COLOR = (245, 204, 84)
SELECTION = (255, 255, 255)


def _shade(color: Tuple[int, int, int], factor: float) -> Tuple[int, int, int]:
    return tuple(max(0, min(255, int(channel * factor))) for channel in color)


def draw_bricks(
    surface: pygame.Surface,
    cx: int,
    cy: int,
    size: int,
    color: Tuple[int, int, int] = (176, 108, 74),
    mortar: Tuple[int, int, int] = (58, 44, 38),
) -> None:
    """[ru] Пиктограмма кирпичной кладки для укрытия (квадрат со швами).
    [en] Brickwork pictogram for the shelter (a square with mortar joints)."""
    size = max(6, int(size))
    half = size // 2
    rect = pygame.Rect(int(cx) - half, int(cy) - half, size, size)
    pygame.draw.rect(surface, color, rect)
    rows = 3
    row_h = max(2, size // rows)
    for row in range(1, rows):
        y = rect.y + row * row_h
        pygame.draw.line(surface, mortar, (rect.x, y), (rect.right - 1, y), 1)
    for row in range(rows):
        y0 = rect.y + row * row_h
        y1 = min(rect.bottom - 1, y0 + row_h)
        offset = 0 if row % 2 == 0 else row_h // 2
        x = rect.x + row_h + offset
        while x < rect.right - 1:
            pygame.draw.line(surface, mortar, (x, y0), (x, y1), 1)
            x += row_h
    pygame.draw.rect(surface, _shade(color, 0.55), rect, 1)


def terrain_color(terrain: str, elevation: float = 0.0) -> Tuple[int, int, int]:
    base = TERRAIN_COLORS.get(terrain, TERRAIN_COLORS["plain"])
    return _shade(base, max(0.55, min(1.55, 1.0 + float(elevation) * 0.06)))


class UniverseRenderer:
    """[ru] Рисует сцену Universe на поверхности pygame."""
    """[en] Draws a Universe scene onto a pygame surface."""

    def __init__(self, font_tiny: pygame.font.Font) -> None:
        self.font_tiny = font_tiny

    # -------------------------------------------------------------- projection
    def layout(
        self,
        canvas: pygame.Rect,
        landscape: Landscape,
        view: Any,
    ) -> Dict[str, float]:
        base = min(
            (canvas.width - 24.0) / max(4.0, landscape.width + 2.0),
            (canvas.height - 24.0) / max(4.0, landscape.height + 2.0),
        )
        base = max(4.0, min(48.0, base))
        return {
            "cx": float(canvas.centerx),
            "cy": float(canvas.centery),
            "scale": base * float(view.zoom),
            "cos_yaw": math.cos(math.radians(float(view.yaw))),
            "sin_yaw": math.sin(math.radians(float(view.yaw))),
            "cos_pitch": math.cos(math.radians(float(view.pitch))),
            "sin_pitch": math.sin(math.radians(float(view.pitch))),
            "pan_x": float(view.pan_x),
            "pan_z": float(view.pan_z),
        }

    def world_to_screen(
        self,
        x: float,
        z: float,
        elevation: float,
        layout: Dict[str, float],
    ) -> Tuple[float, float, float]:
        dx = float(x) - layout["pan_x"]
        dz = float(z) - layout["pan_z"]
        rx = dx * layout["cos_yaw"] - dz * layout["sin_yaw"]
        rz = dx * layout["sin_yaw"] + dz * layout["cos_yaw"]
        scale = layout["scale"]
        sx = layout["cx"] + rx * scale
        sy = (
            layout["cy"]
            + rz * scale * layout["cos_pitch"]
            - float(elevation) * scale * layout["sin_pitch"] * 0.35
        )
        return sx, sy, rz

    def _cell_polygon(
        self,
        x: float,
        z: float,
        elevation: float,
        layout: Dict[str, float],
    ) -> List[Tuple[float, float]]:
        corners = (
            (x - 0.5, z - 0.5),
            (x + 0.5, z - 0.5),
            (x + 0.5, z + 0.5),
            (x - 0.5, z + 0.5),
        )
        polygon = []
        for cx, cz in corners:
            sx, sy, _ = self.world_to_screen(cx, cz, elevation, layout)
            polygon.append((sx, sy))
        return polygon

    # ------------------------------------------------------------------- scene
    def draw_scene(
        self,
        surface: pygame.Surface,
        universe: Universe,
        canvas: pygame.Rect,
        *,
        selected_id: Optional[str] = None,
    ) -> None:
        surface.fill(BACKGROUND, canvas)
        landscape = universe.landscape
        view = universe.view
        layout = self.layout(canvas, landscape, view)
        self._draw_compass(surface, canvas, view)

        cells = []
        for x, z, cell in landscape.iter_cells():
            info = cell.resolved()
            _, _, depth = self.world_to_screen(x, z, info["elevation"], layout)
            cells.append((depth, x, z, info))
        cells.sort(key=lambda item: item[0])

        for _, x, z, info in cells:
            polygon = self._cell_polygon(x, z, info["elevation"], layout)
            color = terrain_color(info["terrain"], info["elevation"])
            pygame.draw.polygon(surface, color, polygon)
            pygame.draw.polygon(surface, GRID_LINE, polygon, 1)
            if info["terrain"] == "forest":
                sx, sy, _ = self.world_to_screen(x, z, info["elevation"] + 0.1, layout)
                radius = max(1.5, layout["scale"] * 0.16)
                pygame.draw.polygon(
                    surface,
                    _shade(color, 0.72),
                    [
                        (sx, sy - radius * 1.4),
                        (sx - radius, sy + radius),
                        (sx + radius, sy + radius),
                    ],
                )

        self._draw_goal(surface, universe, layout)
        drawables = []
        for obj in universe.objects:
            if not obj.active:
                continue
            sx, sy, depth = self.world_to_screen(
                obj.x, obj.z, float(obj.metadata.get("elevation", 0.0) or 0.0) + 0.15, layout
            )
            drawables.append((depth, "object", obj, sx, sy))
        for bot in universe.bots:
            sx, sy, depth = self.world_to_screen(
                float(getattr(bot, "x", 0.0)),
                float(getattr(bot, "z", 0.0)),
                0.15,
                layout,
            )
            drawables.append((depth, "bot", bot, sx, sy))
        drawables.sort(key=lambda item: item[0])
        for _, kind, entity, sx, sy in drawables:
            if kind == "object":
                self._draw_object(surface, entity, sx, sy, layout, selected_id)
            else:
                self._draw_bot(surface, entity, sx, sy, layout, selected_id)

    def _draw_compass(
        self,
        surface: pygame.Surface,
        canvas: pygame.Rect,
        view: Any,
    ) -> None:
        cx = canvas.left + 42
        cy = canvas.top + 42
        radius = 21
        pygame.draw.circle(surface, (32, 39, 47), (cx, cy), radius)
        pygame.draw.circle(surface, (74, 86, 100), (cx, cy), radius, 1)
        angle = math.radians(float(view.yaw) - 90.0)
        tip = (cx + math.cos(angle) * 14, cy + math.sin(angle) * 14)
        left = (
            cx + math.cos(angle + 2.5) * 6,
            cy + math.sin(angle + 2.5) * 6,
        )
        right = (
            cx + math.cos(angle - 2.5) * 6,
            cy + math.sin(angle - 2.5) * 6,
        )
        pygame.draw.polygon(surface, GOAL_COLOR, [tip, left, right])
        label = self.font_tiny.render("N", True, TEXT)
        surface.blit(label, (cx - label.get_width() // 2, cy + radius + 2))

    def _draw_goal(
        self,
        surface: pygame.Surface,
        universe: Universe,
        layout: Dict[str, float],
    ) -> None:
        if universe.goal is None:
            return
        sx, sy, _ = self.world_to_screen(
            float(universe.goal[0]), float(universe.goal[1]), 0.25, layout
        )
        radius = max(5.0, layout["scale"] * 0.32)
        pygame.draw.circle(surface, GOAL_COLOR, (int(sx), int(sy)), int(radius), 2)
        pygame.draw.line(
            surface,
            GOAL_COLOR,
            (sx - radius, sy),
            (sx + radius, sy),
            2,
        )
        pygame.draw.line(
            surface,
            GOAL_COLOR,
            (sx, sy - radius),
            (sx, sy + radius),
            2,
        )

    def _draw_object(
        self,
        surface: pygame.Surface,
        obj: Any,
        sx: float,
        sy: float,
        layout: Dict[str, float],
        selected_id: Optional[str],
    ) -> None:
        kind = str(getattr(obj, "kind", "food"))
        color = OBJECT_COLORS.get(kind, (200, 200, 200))
        radius = max(4, int(layout["scale"] * max(0.28, float(obj.radius) * 0.52)))
        if kind == "fire":
            glow = max(radius + 4, int(radius * (1.5 + 0.08 * math.sin(pygame.time.get_ticks() / 220.0))))
            pygame.draw.circle(
                surface,
                (92, 33, 22),
                (int(sx), int(sy)),
                glow,
            )
            pygame.draw.circle(surface, (255, 170, 62), (int(sx), int(sy)), radius)
            pygame.draw.circle(
                surface,
                (255, 225, 120),
                (int(sx), int(sy)),
                max(1, radius // 2),
            )
        elif kind == "predator":
            pygame.draw.polygon(
                surface,
                color,
                [
                    (sx, sy - radius),
                    (sx - radius, sy + radius),
                    (sx + radius, sy + radius),
                ],
            )
        elif kind == "prey":
            pygame.draw.ellipse(
                surface,
                color,
                pygame.Rect(int(sx - radius), int(sy - radius * 0.7), radius * 2, radius * 1.4),
            )
            pygame.draw.circle(
                surface,
                _shade(color, 0.7),
                (int(sx - radius), int(sy - radius * 0.8)),
                max(2, radius // 3),
            )
        elif kind == "shelter":
            # [ru] Укрытие/жилище: пиктограмма кирпичной кладки.
            # [en] Shelter/home: a brickwork pictogram.
            draw_bricks(surface, int(sx), int(sy), max(8, radius * 2))
        else:
            pygame.draw.circle(surface, color, (int(sx), int(sy)), radius)
            pygame.draw.circle(
                surface,
                _shade(color, 0.65),
                (int(sx), int(sy)),
                radius,
                1,
            )
        if selected_id is not None and str(getattr(obj, "object_id", "")) == str(selected_id):
            pygame.draw.circle(
                surface,
                SELECTION,
                (int(sx), int(sy)),
                radius + 5,
                2,
            )
            label = self.font_tiny.render(str(getattr(obj, "name", kind)), True, TEXT)
            surface.blit(label, (sx + radius + 5, sy - radius - 4))

    def _draw_bot(
        self,
        surface: pygame.Surface,
        bot: Any,
        sx: float,
        sy: float,
        layout: Dict[str, float],
        selected_id: Optional[str],
    ) -> None:
        radius = max(6, int(layout["scale"] * 0.42))
        health = float(getattr(bot, "health", 100.0) or 0.0)
        max_hp = float(getattr(getattr(bot, "body", bot), "max_hp", 100.0) or 100.0)
        ratio = max(0.0, min(1.0, health / max(1.0, max_hp)))
        if health <= 0.0:
            # [ru] Погибший бот остаётся на сцене как тёмный маркер.
            pygame.draw.circle(surface, (48, 54, 60), (int(sx), int(sy)), radius)
            pygame.draw.circle(surface, (108, 116, 124), (int(sx), int(sy)), radius, 2)
            pygame.draw.line(
                surface,
                (150, 158, 166),
                (sx - radius * 0.55, sy - radius * 0.55),
                (sx + radius * 0.55, sy + radius * 0.55),
                2,
            )
            pygame.draw.line(
                surface,
                (150, 158, 166),
                (sx - radius * 0.55, sy + radius * 0.55),
                (sx + radius * 0.55, sy - radius * 0.55),
                2,
            )
            if selected_id is not None and str(getattr(bot, "bot_id", "")) == str(selected_id):
                pygame.draw.circle(
                    surface,
                    SELECTION,
                    (int(sx), int(sy)),
                    radius + 6,
                    2,
                )
                label = self.font_tiny.render(
                    f"{getattr(bot, 'full_name', 'Бот')} (погиб)",
                    True,
                    TEXT,
                )
                surface.blit(label, (sx + radius + 6, sy - radius - 8))
            return
        body = getattr(bot, "body", bot)
        heading = getattr(body, "heading", (0, 1))
        hx, hz = heading
        # The heading must rotate together with the grid.
        yaw = math.atan2(layout["sin_yaw"], layout["cos_yaw"])
        angle = math.atan2(hz, hx) + yaw
        tip = (
            sx + math.cos(angle) * (radius + 7),
            sy + math.sin(angle) * (radius + 7) * layout["cos_pitch"],
        )
        pygame.draw.line(
            surface,
            BOT_DARK,
            (sx, sy),
            tip,
            max(2, radius // 2),
        )
        pygame.draw.circle(surface, BOT_COLOR, (int(sx), int(sy)), radius)
        pygame.draw.circle(surface, BOT_DARK, (int(sx), int(sy)), radius, 2)
        pygame.draw.circle(surface, (255, 255, 255), (int(sx), int(sy)), max(2, radius // 3))
        bar_width = max(20, radius * 4)
        bar = pygame.Rect(int(sx - bar_width / 2), int(sy - radius - 10), bar_width, 4)
        pygame.draw.rect(surface, (47, 55, 64), bar)
        pygame.draw.rect(
            surface,
            (94, 208, 120) if ratio > 0.45 else (224, 96, 72),
            pygame.Rect(bar.x, bar.y, int(bar.width * ratio), bar.height),
        )
        if selected_id is not None and str(getattr(bot, "bot_id", "")) == str(selected_id):
            pygame.draw.circle(
                surface,
                SELECTION,
                (int(sx), int(sy)),
                radius + 6,
                2,
            )
            label = self.font_tiny.render(
                str(getattr(bot, "full_name", "Бот")),
                True,
                TEXT,
            )
            surface.blit(label, (sx + radius + 6, sy - radius - 8))

    # ------------------------------------------------------------- hit testing
    def object_hit(
        self,
        universe: Universe,
        canvas: pygame.Rect,
        mouse_pos: Tuple[int, int],
        radius: int = 18,
    ) -> Optional[Tuple[str, str]]:
        layout = self.layout(canvas, universe.landscape, universe.view)
        best: Optional[Tuple[float, str, str]] = None
        for obj in universe.objects:
            if not obj.active:
                continue
            sx, sy, _ = self.world_to_screen(obj.x, obj.z, 0.2, layout)
            distance = math.hypot(mouse_pos[0] - sx, mouse_pos[1] - sy)
            if distance <= radius and (best is None or distance < best[0]):
                best = (distance, "object", obj.object_id)
        for bot in universe.bots:
            sx, sy, _ = self.world_to_screen(
                float(getattr(bot, "x", 0.0)),
                float(getattr(bot, "z", 0.0)),
                0.2,
                layout,
            )
            distance = math.hypot(mouse_pos[0] - sx, mouse_pos[1] - sy)
            if distance <= radius and (best is None or distance < best[0]):
                best = (distance, "bot", str(getattr(bot, "bot_id", "")))
        if best is None:
            return None
        return best[1], best[2]

    # ------------------------------------------------------------------ editor
    def editor_layout(
        self,
        canvas: pygame.Rect,
        landscape: Landscape,
    ) -> Dict[str, float]:
        cell = min(
            (canvas.width - 28.0) / max(1, landscape.width),
            (canvas.height - 28.0) / max(1, landscape.height),
        )
        cell = max(6.0, min(42.0, cell))
        return {
            "cell": cell,
            "left": canvas.centerx - landscape.width * cell / 2.0,
            "top": canvas.centery - landscape.height * cell / 2.0,
        }

    def editor_cell_rect(
        self,
        canvas: pygame.Rect,
        landscape: Landscape,
        x: int,
        z: int,
    ) -> pygame.Rect:
        layout = self.editor_layout(canvas, landscape)
        cell = layout["cell"]
        return pygame.Rect(
            int(layout["left"] + (int(x) - landscape.origin_x) * cell),
            int(layout["top"] + (int(z) - landscape.origin_z) * cell),
            max(1, int(math.ceil(cell))),
            max(1, int(math.ceil(cell))),
        )

    def editor_cell_at(
        self,
        mouse_pos: Tuple[int, int],
        canvas: pygame.Rect,
        landscape: Landscape,
    ) -> Optional[Tuple[int, int]]:
        layout = self.editor_layout(canvas, landscape)
        cell = layout["cell"]
        column = int((mouse_pos[0] - layout["left"]) // cell)
        row = int((mouse_pos[1] - layout["top"]) // cell)
        if column < 0 or row < 0 or column >= landscape.width or row >= landscape.height:
            return None
        return landscape.origin_x + column, landscape.origin_z + row

    def draw_editor(
        self,
        surface: pygame.Surface,
        canvas: pygame.Rect,
        landscape: Landscape,
        objects: List[Dict[str, Any]],
        bot_start: Dict[str, Any],
        goal: Optional[List[float]],
        *,
        hover_cell: Optional[Tuple[int, int]] = None,
        selected_object_id: Optional[str] = None,
    ) -> None:
        surface.fill(BACKGROUND, canvas)
        layout = self.editor_layout(canvas, landscape)
        cell = layout["cell"]
        for x, z, terrain_cell in landscape.iter_cells():
            info = terrain_cell.resolved()
            rect = pygame.Rect(
                int(layout["left"] + (x - landscape.origin_x) * cell),
                int(layout["top"] + (z - landscape.origin_z) * cell),
                max(1, int(math.ceil(cell))),
                max(1, int(math.ceil(cell))),
            )
            color = terrain_color(info["terrain"], info["elevation"])
            pygame.draw.rect(surface, color, rect)
            pygame.draw.rect(surface, GRID_LINE, rect, 1)
            if cell >= 14 and info["terrain"] == "forest":
                pygame.draw.polygon(
                    surface,
                    _shade(color, 0.7),
                    [
                        (rect.centerx, rect.top + 2),
                        (rect.left + 2, rect.bottom - 2),
                        (rect.right - 2, rect.bottom - 2),
                    ],
                )

        if hover_cell is not None:
            rect = self.editor_cell_rect(canvas, landscape, *hover_cell)
            pygame.draw.rect(surface, SELECTION, rect, 2)

        for obj in objects:
            try:
                x = int(round(float(obj["x"])))
                z = int(round(float(obj["z"])))
            except (KeyError, TypeError, ValueError):
                continue
            rect = self.editor_cell_rect(canvas, landscape, x, z)
            kind = str(obj.get("kind", "food"))
            color = OBJECT_COLORS.get(kind, (200, 200, 200))
            radius = max(3, int(cell * 0.32))
            if kind == "shelter":
                # [ru] Укрытие рисуем кирпичной кладкой (как на сцене).
                # [en] The shelter is drawn as brickwork (as on the scene).
                draw_bricks(surface, rect.centerx, rect.centery, max(6, int(cell * 0.66)))
            else:
                pygame.draw.circle(surface, color, rect.center, radius)
            if cell >= 18:
                glyph = self.font_tiny.render(OBJECT_GLYPHS.get(kind, "?"), True, (20, 24, 28))
                surface.blit(
                    glyph,
                    (
                        rect.centerx - glyph.get_width() // 2,
                        rect.centery - glyph.get_height() // 2,
                    ),
                )
            if selected_object_id and str(obj.get("object_id")) == str(selected_object_id):
                pygame.draw.rect(surface, SELECTION, rect, 2)

        if goal is not None:
            rect = self.editor_cell_rect(canvas, landscape, int(round(goal[0])), int(round(goal[1])))
            radius = max(5, int(cell * 0.36))
            pygame.draw.circle(surface, GOAL_COLOR, rect.center, radius, 2)
            pygame.draw.line(
                surface,
                GOAL_COLOR,
                (rect.centerx - radius, rect.centery),
                (rect.centerx + radius, rect.centery),
                2,
            )
            pygame.draw.line(
                surface,
                GOAL_COLOR,
                (rect.centerx, rect.centery - radius),
                (rect.centerx, rect.centery + radius),
                2,
            )

        start = self.editor_cell_rect(
            canvas,
            landscape,
            int(round(float(bot_start.get("x", 0.0)))),
            int(round(float(bot_start.get("z", 0.0)))),
        )
        radius = max(6, int(cell * 0.38))
        pygame.draw.circle(surface, BOT_COLOR, start.center, radius)
        pygame.draw.circle(surface, BOT_DARK, start.center, radius, 2)
        heading = int(bot_start.get("heading", 0) or 0) % 4
        directions = ((0, 1), (1, 0), (0, -1), (-1, 0))
        dx, dz = directions[heading]
        pygame.draw.line(
            surface,
            BOT_DARK,
            start.center,
            (
                start.centerx + dx * (radius + 6),
                start.centery + dz * (radius + 6),
            ),
            3,
        )
