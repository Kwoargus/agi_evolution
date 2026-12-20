# agi_evolution/applications/simulation/universe_app.py
"""
[ru] Pygame-интерфейс Universe: меню, конструктор сценария и симуляция.
[en] Pygame Universe interface: menu, scenario constructor and simulation.

The application is an adapter. It reads and commands the pure Universe engine,
but it never implements perception, decision policy or world physics itself.
"""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pygame

from agi_evolution.applications.simulation.bot_store import BotStore
from agi_evolution.applications.simulation.scenario_runtime import build_universe
from agi_evolution.applications.simulation.scenario_store import (
    ScenarioStore,
    default_definition,
    definition_from_landscape,
    normalize_definition,
)
from agi_evolution.applications.simulation.universe_renderer import (
    BACKGROUND,
    BOT_COLOR,
    GOAL_COLOR,
    MUTED,
    OBJECT_COLORS,
    TEXT,
    UniverseRenderer,
)
from agi_evolution.environment import Landscape, Universe, make_object
from agi_evolution.runtime.agent import Bot

WINDOW_SIZE = (1360, 860)
FPS = 60

PANEL = (27, 33, 40)
PANEL_2 = (35, 42, 50)
PANEL_3 = (43, 51, 61)
BORDER = (62, 74, 88)
TEXT_DARK = (18, 22, 27)
ACCENT = (61, 151, 170)
ACCENT_DARK = (33, 91, 105)
SUCCESS = (60, 146, 91)
DANGER = (164, 67, 72)
WARNING = (190, 142, 60)
WHITE = (242, 246, 250)

MODE_LABELS = {
    "training": "Тренировка",
    "test": "Тестирование",
    "demo": "Демонстрация",
}

TERRAIN_TOOLS = [
    ("plain", "Равнина"),
    ("grass", "Трава"),
    ("forest", "Лес"),
    ("water", "Вода"),
    ("swamp", "Болото"),
    ("rock", "Скалы"),
    ("sand", "Песок"),
    ("road", "Дорога"),
]
OBJECT_TOOLS = [
    ("food", "Еда"),
    ("fire", "Костёр"),
    ("prey", "Добыча"),
    ("predator", "Хищник"),
    ("shelter", "Укрытие"),
]

# [ru] Готовые задачи сценария: ключ, название, критерии победы и подсказка.
#      Ключи критериев понимает Universe._criteria_met (agi_evolution.environment.universe).
# [en] Ready-made scenario tasks: key, label, success criteria and hint.
#      The criteria keys are understood by Universe._criteria_met.
TASK_PRESETS: List[Tuple[str, str, Dict[str, Any], str]] = [
    (
        "collect_all_food",
        "Собрать всю еду",
        {"collect_all_food": True},
        "съесть каждый объект «Еда» на карте",
    ),
    (
        "catch_prey",
        "Догнать добычу",
        {"min_prey_caught": 1},
        "подойти к добыче вплотную хотя бы раз",
    ),
    (
        "keep_health",
        "Сохранить здоровье",
        {"min_health": 70.0, "survive_steps": 100},
        "продержать здоровье ≥ 70 до 100-го шага",
    ),
    (
        "escape_predator",
        "Убежать от хищника",
        {"escape_predator": True, "survive_steps": 120},
        "не получить удар хищника и держаться от него в стороне",
    ),
    (
        "explore_map",
        "Обойти карту",
        {"min_explored_percent": 80.0},
        "минимум % посещённых проходимых клеток карты",
    ),
    (
        "reach_goal",
        "Достичь цели",
        {"reach_goal": True},
        "зайти в клетку, помеченную как «цель»",
    ),
]


def _task_active_from_criteria(key: str, criteria: Dict[str, Any]) -> bool:
    """[ru] Отмечена ли задача в сохранённых критериях сценария.
    [en] Whether a task preset is reflected in the stored success criteria."""
    if not criteria:
        return False
    if key == "collect_all_food":
        return bool(criteria.get("collect_all_food"))
    if key == "catch_prey":
        try:
            return int(criteria.get("min_prey_caught", 0)) >= 1
        except (TypeError, ValueError):
            return False
    if key == "keep_health":
        return "min_health" in criteria
    if key == "escape_predator":
        return bool(criteria.get("escape_predator"))
    if key == "explore_map":
        return "min_explored_percent" in criteria
    if key == "reach_goal":
        return bool(criteria.get("reach_goal"))
    return False


def _fmt(value: Any, limit: int = 90) -> str:
    text = str(value)
    return text if len(text) <= limit else text[: max(0, limit - 3)] + "..."


def _fmt_timestamp(value: Any) -> str:
    """[ru] Время сохранения в коротком виде для подписи сценария.
    [en] Saved timestamp in a short form for the scenario list subtitle."""
    try:
        return datetime.fromisoformat(str(value)).strftime("%d.%m.%Y %H:%M")
    except (TypeError, ValueError):
        return str(value or "")


def _split_long_word(word: str, font: pygame.font.Font, width: int) -> List[str]:
    pieces: List[str] = []
    current = ""
    for char in word:
        candidate = current + char
        if font.size(candidate)[0] <= width or not current:
            current = candidate
        else:
            pieces.append(current)
            current = char
    if current:
        pieces.append(current)
    return pieces


def wrap_text(text: str, font: pygame.font.Font, width: int) -> List[str]:
    if not text:
        return [""]
    lines: List[str] = []
    for paragraph in str(text).split("\n"):
        words = paragraph.split(" ")
        line = ""
        for word in words:
            candidate = word if not line else f"{line} {word}"
            if font.size(candidate)[0] <= width:
                line = candidate
                continue
            if line:
                lines.append(line)
                line = ""
            if font.size(word)[0] <= width:
                line = word
            else:
                pieces = _split_long_word(word, font, width)
                lines.extend(pieces[:-1])
                line = pieces[-1] if pieces else ""
        lines.append(line)
    return lines


class FontBook:
    def __init__(self) -> None:
        regular = pygame.font.match_font("dejavusans") or pygame.font.match_font("arial")
        bold = pygame.font.match_font("dejavusans", bold=True) or regular
        mono = pygame.font.match_font("dejavusansmono") or regular

        def make(path: Optional[str], size: int) -> pygame.font.Font:
            return pygame.font.Font(path, size) if path else pygame.font.Font(None, size)

        self.title = make(bold, 32)
        self.h2 = make(bold, 22)
        self.h3 = make(bold, 18)
        self.body = make(regular, 17)
        self.small = make(regular, 15)
        self.tiny = make(regular, 13)
        self.mono = make(mono, 13)
        self.button = make(bold, 16)


@dataclass
class Button:
    rect: pygame.Rect
    label: str
    action: str
    enabled: bool = True
    selected: bool = False
    kind: str = "normal"

    def hit(self, pos: Tuple[int, int]) -> bool:
        return self.enabled and self.rect.collidepoint(pos)

    def draw(
        self,
        surface: pygame.Surface,
        fonts: FontBook,
        mouse: Tuple[int, int],
    ) -> None:
        hovered = self.enabled and self.rect.collidepoint(mouse)
        if not self.enabled:
            color = (40, 45, 51)
            text_color = (92, 101, 110)
        elif self.selected:
            color = ACCENT
            text_color = WHITE
        elif self.kind == "primary":
            color = ACCENT_DARK if not hovered else ACCENT
            text_color = WHITE
        elif self.kind == "danger":
            color = DANGER if hovered else (122, 50, 55)
            text_color = WHITE
        elif self.kind == "success":
            color = SUCCESS if hovered else (43, 108, 68)
            text_color = WHITE
        else:
            color = PANEL_3 if hovered else PANEL_2
            text_color = TEXT
        pygame.draw.rect(surface, color, self.rect, border_radius=6)
        pygame.draw.rect(
            surface,
            ACCENT if hovered and self.enabled else BORDER,
            self.rect,
            1,
            border_radius=6,
        )
        label = fonts.button.render(self.label, True, text_color)
        surface.blit(label, label.get_rect(center=self.rect.center))


@dataclass
class TextInput:
    rect: pygame.Rect
    text: str = ""
    numeric: bool = False
    max_len: int = 160
    placeholder: str = ""
    selection_start: Optional[int] = None
    selection_end: Optional[int] = None

    def hit(self, pos: Tuple[int, int]) -> bool:
        return self.rect.collidepoint(pos)

    def select_all(self) -> None:
        self.selection_start = 0
        self.selection_end = len(self.text)

    def handle_key(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
            self.selection_start = self.selection_end = None
            return
        if self.selection_start is not None and self.selection_end is not None:
            self.text = ""
            self.selection_start = self.selection_end = None
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
            return
        char = event.unicode or ""
        if not char or not char.isprintable():
            return
        if self.numeric and not char.isdigit():
            return
        if len(self.text) < self.max_len:
            self.text += char

    def int_value(self, default: int = 0) -> int:
        try:
            return int(self.text)
        except (TypeError, ValueError):
            return default

    def draw(
        self,
        surface: pygame.Surface,
        fonts: FontBook,
        active: bool,
        mouse: Tuple[int, int],
    ) -> None:
        hovered = self.rect.collidepoint(mouse)
        pygame.draw.rect(surface, (19, 24, 29), self.rect, border_radius=5)
        pygame.draw.rect(
            surface,
            ACCENT if active else (ACCENT_DARK if hovered else BORDER),
            self.rect,
            2 if active else 1,
            border_radius=5,
        )
        display = self.text
        if not display and self.placeholder:
            display = self.placeholder
            color = (102, 114, 126)
        else:
            color = TEXT
        clip = surface.get_clip()
        surface.set_clip(self.rect.inflate(-12, -6))
        rendered = fonts.body.render(display, True, color)
        surface.blit(rendered, (self.rect.x + 8, self.rect.centery - rendered.get_height() // 2))
        if active and (pygame.time.get_ticks() // 450) % 2 == 0:
            cursor_x = self.rect.x + 8 + rendered.get_width() + 1
            pygame.draw.line(
                surface,
                ACCENT,
                (cursor_x, self.rect.y + 7),
                (cursor_x, self.rect.bottom - 7),
                2,
            )
        surface.set_clip(clip)


@dataclass
class ModalState:
    title: str = ""
    items: List[Dict[str, Any]] = field(default_factory=list)
    kind: str = ""
    message: str = ""
    scroll: int = 0
    visible: bool = False
    input: Optional[TextInput] = None
    # [ru] Встроенное поле ввода в строке списка (например, процент для
    #      задачи «Обойти карту»). Отдельно от верхнего поля ``input``.
    # [en] Inline input embedded in a list row (for example, the percent for
    #      the "Обойти карту" task). Separate from the top ``input`` field.
    inline_input: Optional[TextInput] = None
    inline_index: int = -1
    inline_focused: bool = False
    rect: pygame.Rect = field(default_factory=lambda: pygame.Rect(330, 130, 700, 590))

    def open(
        self,
        kind: str,
        title: str,
        items: Optional[List[Dict[str, Any]]] = None,
        message: str = "",
        text_input: Optional[TextInput] = None,
        inline_input: Optional[TextInput] = None,
        inline_index: int = -1,
    ) -> None:
        self.kind = kind
        self.title = title
        self.items = list(items or [])
        self.message = message
        self.scroll = 0
        self.input = text_input
        self.inline_input = inline_input
        self.inline_index = inline_index
        self.inline_focused = False
        self.visible = True

    def close(self) -> None:
        self.visible = False
        self.items = []
        self.message = ""
        self.scroll = 0
        self.input = None
        self.inline_input = None
        self.inline_index = -1
        self.inline_focused = False

    def inline_rect(self) -> Optional[pygame.Rect]:
        """[ru] Прямоугольник встроенного поля внутри своей строки списка.
        [en] Rect of the inline field inside its list row, if visible."""
        if self.inline_input is None or self.inline_index < 0:
            return None
        visible_index = self.inline_index - self.scroll
        if visible_index < 0 or visible_index >= self.visible_rows():
            return None
        row = self.row_rect(visible_index)
        width = 96
        return pygame.Rect(row.right - 12 - 22 - width, row.y + 11, width, 28)

    @property
    def close_rect(self) -> pygame.Rect:
        return pygame.Rect(self.rect.right - 44, self.rect.y + 10, 32, 30)

    def input_rect(self) -> pygame.Rect:
        return pygame.Rect(self.rect.x + 40, self.rect.y + 84, self.rect.width - 190, 34)

    def confirm_rect(self) -> pygame.Rect:
        return pygame.Rect(self.rect.right - 140, self.rect.y + 84, 110, 34)

    def row_rect(self, index: int) -> pygame.Rect:
        return pygame.Rect(
            self.rect.x + 18,
            self.rect.y + 70 + index * 58,
            self.rect.width - 36,
            50,
        )

    def visible_rows(self) -> int:
        return max(1, (self.rect.height - 90) // 58)

    def handle_event(
        self,
        event: pygame.event.Event,
    ) -> Tuple[bool, Optional[Dict[str, Any]]]:
        if not self.visible:
            return False, None
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.inline_focused:
                    self.inline_focused = False
                    return True, None
                self.close()
                return True, None
            if self.inline_focused and self.inline_input is not None:
                # [ru] Пока встроенное поле в фокусе, весь ввод идёт в него,
                #      стрелки не прокручивают список, Enter лишь снимает фокус.
                # [en] While the inline field is focused every key goes to it;
                #      arrows do not scroll and Enter only drops focus.
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self.inline_focused = False
                    return True, None
                self.inline_input.handle_key(event)
                return True, None
            if event.key in (pygame.K_DOWN, pygame.K_PAGEDOWN):
                self.scroll = min(max(0, len(self.items) - 1), self.scroll + 1)
                return True, None
            if event.key in (pygame.K_UP, pygame.K_PAGEUP):
                self.scroll = max(0, self.scroll - 1)
                return True, None
            if self.input is not None and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.close()
                return True, {"modal_confirm": True}
            if self.input is not None:
                self.input.handle_key(event)
                return True, None
            return True, None
        if event.type == pygame.MOUSEWHEEL:
            self.scroll = max(
                0,
                min(max(0, len(self.items) - 1), self.scroll - int(event.y)),
            )
            return True, None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.close_rect.collidepoint(event.pos):
                self.inline_focused = False
                self.close()
                return True, None
            if self.input is not None and self.confirm_rect().collidepoint(event.pos):
                self.inline_focused = False
                self.close()
                return True, {"modal_confirm": True}
            inline = self.inline_rect()
            if inline is not None and inline.collidepoint(event.pos):
                self.inline_focused = True
                return True, None
            self.inline_focused = False
            for visible_index in range(self.visible_rows()):
                index = self.scroll + visible_index
                if index >= len(self.items):
                    break
                if self.row_rect(visible_index).collidepoint(event.pos):
                    return True, self.items[index]
            if self.rect.collidepoint(event.pos):
                return True, None
        return False, None

    def draw(
        self,
        surface: pygame.Surface,
        fonts: FontBook,
        mouse: Tuple[int, int],
    ) -> None:
        if not self.visible:
            return
        overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        surface.blit(overlay, (0, 0))
        pygame.draw.rect(surface, PANEL, self.rect, border_radius=10)
        pygame.draw.rect(surface, BORDER, self.rect, 2, border_radius=10)
        title = fonts.h2.render(self.title, True, TEXT)
        surface.blit(title, (self.rect.x + 18, self.rect.y + 16))
        close = fonts.h3.render("×", True, TEXT)
        pygame.draw.rect(surface, PANEL_3, self.close_rect, border_radius=5)
        surface.blit(close, close.get_rect(center=self.close_rect.center))

        if self.input is not None:
            self.input.rect = self.input_rect()
            self.input.draw(surface, fonts, self.input.hit(mouse), mouse)
            button = self.confirm_rect()
            hovered = button.collidepoint(mouse)
            pygame.draw.rect(surface, SUCCESS if hovered else (43, 108, 68), button, border_radius=6)
            pygame.draw.rect(surface, ACCENT if hovered else BORDER, button, 1, border_radius=6)
            rendered = fonts.button.render("Сохранить", True, WHITE)
            surface.blit(rendered, rendered.get_rect(center=button.center))

        if not self.items:
            if self.message:
                offset = 130 if self.input is not None else 90
                for index, line in enumerate(
                    wrap_text(self.message, fonts.small, self.rect.width - 50)
                ):
                    rendered = fonts.small.render(line, True, MUTED)
                    surface.blit(
                        rendered,
                        (self.rect.x + 24, self.rect.y + offset + index * 22),
                    )
            return

        clip = surface.get_clip()
        surface.set_clip(
            pygame.Rect(
                self.rect.x + 10,
                self.rect.y + 64,
                self.rect.width - 20,
                self.rect.height - 80,
            )
        )
        if self.message:
            rendered = fonts.small.render(_fmt(self.message, 95), True, MUTED)
            surface.blit(rendered, (self.rect.x + 14, self.rect.y + 44))
        for visible_index in range(self.visible_rows()):
            index = self.scroll + visible_index
            if index >= len(self.items):
                break
            item = self.items[index]
            rect = self.row_rect(visible_index)
            hovered = rect.collidepoint(mouse)
            pygame.draw.rect(surface, PANEL_3 if hovered else PANEL_2, rect, border_radius=6)
            pygame.draw.rect(surface, BORDER, rect, 1, border_radius=6)
            title_text = str(item.get("name") or item.get("full_name") or item.get("bot_id") or "Без названия")
            subtitle = str(item.get("subtitle") or "")
            if not subtitle:
                parts = []
                if item.get("mode"):
                    parts.append(MODE_LABELS.get(item["mode"], item["mode"]))
                if item.get("task"):
                    parts.append(str(item["task"]))
                if item.get("generation") is not None:
                    parts.append(f"поколение {item['generation']}")
                subtitle = " · ".join(parts)
            text_x = rect.x + 12
            checkbox = item.get("checkbox")
            if checkbox is not None:
                box = pygame.Rect(rect.x + 12, rect.y + 17, 20, 20)
                pygame.draw.rect(
                    surface, (43, 108, 68) if checkbox else PANEL_3, box, border_radius=4
                )
                pygame.draw.rect(surface, ACCENT if checkbox else BORDER, box, 1, border_radius=4)
                if checkbox:
                    pygame.draw.lines(
                        surface,
                        WHITE,
                        False,
                        [
                            (box.x + 4, box.y + 11),
                            (box.x + 8, box.y + 15),
                            (box.x + 16, box.y + 4),
                        ],
                        2,
                    )
                text_x = rect.x + 42
            inline = self.inline_rect() if index == self.inline_index else None
            title_limit = 32 if inline is not None else 55
            subtitle_limit = 48 if inline is not None else 82
            rendered = fonts.h3.render(_fmt(title_text, title_limit), True, TEXT)
            surface.blit(rendered, (text_x, rect.y + 6))
            rendered = fonts.small.render(_fmt(subtitle, subtitle_limit), True, MUTED)
            surface.blit(rendered, (text_x, rect.y + 28))
            if inline is not None and self.inline_input is not None:
                # [ru] Рисуем встроенное поле, временно подменив его rect,
                #      чтобы не сбить позицию того же поля на панели.
                # [en] Draw the inline field with a temporary rect swap so the
                #      same field's position on the panel is not disturbed.
                saved_rect = self.inline_input.rect
                self.inline_input.rect = inline
                self.inline_input.draw(surface, fonts, self.inline_focused, mouse)
                self.inline_input.rect = saved_rect
                pct = fonts.small.render("%", True, MUTED)
                surface.blit(pct, (inline.right + 6, inline.y + 7))
        surface.set_clip(clip)

        if len(self.items) > self.visible_rows():
            hint = fonts.tiny.render(
                f"прокрутка: {self.scroll + 1}/{len(self.items)}",
                True,
                MUTED,
            )
            surface.blit(hint, (self.rect.right - 150, self.rect.bottom - 24))


@dataclass
class LogWindow:
    key: str
    title: str
    rect: pygame.Rect
    scroll: int = 0
    visible: bool = False

    @property
    def close_rect(self) -> pygame.Rect:
        return pygame.Rect(self.rect.right - 34, self.rect.y + 7, 26, 24)

    def _lines(
        self,
        entries: List[Dict[str, Any]],
        fonts: FontBook,
    ) -> List[Tuple[str, Tuple[int, int, int]]]:
        lines: List[Tuple[str, Tuple[int, int, int]]] = []
        for entry in entries:
            step = entry.get("step", 0)
            event = entry.get("event", "")
            data = entry.get("data") or {}
            suffix = ""
            if data:
                suffix = "  " + " ".join(f"{key}={_fmt(value, 34)}" for key, value in data.items())
            label = entry.get("source_label")
            prefix = f"{label}: " if label else ""
            text = f"[{step}] {prefix}{event}{suffix}"
            color = TEXT if entry.get("scope") != "object" else (200, 218, 231)
            wrapped = wrap_text(text, fonts.mono, self.rect.width - 28)
            for line in wrapped:
                lines.append((line, color))
        if not lines:
            lines.append(("Пока нет записей.", MUTED))
        return lines

    def handle_event(
        self,
        event: pygame.event.Event,
        mouse: Optional[Tuple[int, int]] = None,
    ) -> bool:
        if not self.visible:
            return False
        inside = False
        if hasattr(event, "pos"):
            inside = self.rect.collidepoint(event.pos)
        if event.type == pygame.MOUSEWHEEL:
            pointer = mouse if mouse is not None else pygame.mouse.get_pos()
            if self.rect.collidepoint(pointer):
                self.scroll = max(0, self.scroll - int(event.y) * 3)
                return True
            return False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_PAGEDOWN:
                self.scroll += 8
                return True
            if event.key == pygame.K_PAGEUP:
                self.scroll = max(0, self.scroll - 8)
                return True
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.close_rect.collidepoint(event.pos):
                self.visible = False
                return True
            return inside
        return inside and event.type in (
            pygame.MOUSEBUTTONDOWN,
            pygame.MOUSEBUTTONUP,
            pygame.MOUSEMOTION,
        )

    def draw(
        self,
        surface: pygame.Surface,
        fonts: FontBook,
        entries: List[Dict[str, Any]],
    ) -> None:
        if not self.visible:
            return
        pygame.draw.rect(surface, (20, 25, 30), self.rect, border_radius=8)
        pygame.draw.rect(surface, BORDER, self.rect, 2, border_radius=8)
        pygame.draw.rect(
            surface,
            (31, 38, 45),
            pygame.Rect(self.rect.x, self.rect.y, self.rect.width, 36),
            border_top_left_radius=8,
            border_top_right_radius=8,
        )
        title = fonts.h3.render(self.title, True, TEXT)
        surface.blit(title, (self.rect.x + 10, self.rect.y + 8))
        pygame.draw.rect(surface, PANEL_3, self.close_rect, border_radius=4)
        close = fonts.small.render("×", True, TEXT)
        surface.blit(close, close.get_rect(center=self.close_rect.center))

        lines = self._lines(entries, fonts)
        line_height = 18
        visible = max(1, (self.rect.height - 52) // line_height)
        self.scroll = max(0, min(max(0, len(lines) - visible), self.scroll))
        clip = surface.get_clip()
        surface.set_clip(
            pygame.Rect(
                self.rect.x + 8,
                self.rect.y + 42,
                self.rect.width - 16,
                self.rect.height - 48,
            )
        )
        y = self.rect.y + 44 - self.scroll * line_height
        for line, color in lines:
            rendered = fonts.mono.render(line, True, color)
            surface.blit(rendered, (self.rect.x + 12, y))
            y += line_height
        surface.set_clip(clip)

        if len(lines) > visible:
            hint = fonts.tiny.render(
                f"{self.scroll + 1}-{min(len(lines), self.scroll + visible)} / {len(lines)}",
                True,
                MUTED,
            )
            surface.blit(hint, (self.rect.right - 100, self.rect.bottom - 18))


class UniverseApp:
    """[ru] Главное приложение Universe."""
    """[en] Main Universe application."""

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("AGI Universe — тренировка, тестирование, демонстрация")
        info = pygame.display.Info()
        available_w = int(info.current_w or WINDOW_SIZE[0])
        available_h = int(info.current_h or WINDOW_SIZE[1])
        fit = min(
            1.0,
            max(0.5, (available_w - 40) / float(WINDOW_SIZE[0])),
            max(0.5, (available_h - 80) / float(WINDOW_SIZE[1])),
        )
        self.window_size = (
            max(640, int(WINDOW_SIZE[0] * fit)),
            max(400, int(WINDOW_SIZE[1] * fit)),
        )
        self.window = pygame.display.set_mode(self.window_size)
        # [ru] Вся вёрстка живёт в логическом разрешении и масштабируется в окно.
        # [en] All layout uses a logical resolution scaled into the window.
        self.surface = pygame.Surface(WINDOW_SIZE).convert()
        self._scale = 1.0
        self._offset = (0.0, 0.0)
        self.mouse_logical: Tuple[int, int] = (0, 0)
        self._compute_transform()
        self.clock = pygame.time.Clock()
        self.fonts = FontBook()
        self.renderer = UniverseRenderer(self.fonts.tiny)
        self.scenario_store = ScenarioStore()
        self.bot_store = BotStore()

        self.running = True
        self.screen = "menu"
        self.message = ""
        self.message_until = 0.0
        self.modal = ModalState()
        self.focus_input: Optional[TextInput] = None

        self.mode = "training"
        self.definition = default_definition(mode=self.mode)
        self.current_bot: Bot = self.bot_store.create_new(seed=1)
        self.selected_bot_id: Optional[str] = None
        self.reach_goal = False

        self.editor_landscape = Landscape.default()
        self.editor_objects: List[Dict[str, Any]] = []
        self.editor_bot_start: Dict[str, Any] = {"x": 0.0, "z": 0.0, "heading": 0}
        self.editor_goal: Optional[List[float]] = None
        self.editor_tool = "terrain:forest"
        self.editor_hover: Optional[Tuple[int, int]] = None
        self.editor_dragging = False
        self.constructor_backup: Optional[Dict[str, Any]] = None
        self.constructor_selected_object: Optional[str] = None
        self.constructor_reconcile_warnings: List[str] = []
        self.task_states: Dict[str, bool] = {}

        self.universe: Optional[Universe] = None
        self.sim_bot: Optional[Bot] = None
        self.sim_accumulator = 0.0
        self.sim_speed = 6.0
        self.selected_sim_id: Optional[str] = None
        self.selected_sim_type: Optional[str] = None
        self.last_frame_time = time.monotonic()

        self.menu_inputs = self._make_menu_inputs()
        self.constructor_inputs = self._make_constructor_inputs()
        self.log_windows = {
            "world": LogWindow("world", "Лог мира", pygame.Rect(20, 110, 430, 330)),
            "bot": LogWindow("bot", "Лог бота", pygame.Rect(468, 110, 430, 330)),
            "object": LogWindow("object", "Лог объекта", pygame.Rect(916, 110, 420, 330)),
            # [ru] Нижнее окно решений: кто (рефлекс/инстинкт/…) выбрал действие.
            # [en] Bottom decision window: which level (reflex/instinct/…) chose.
            "decision": LogWindow(
                "decision",
                "Решения: рефлексы / инстинкты",
                pygame.Rect(20, 690, 1320, 158),
            ),
        }
        self._fill_menu_inputs()
        self._fill_constructor_inputs()

    # ------------------------------------------------------------------ inputs
    def _make_menu_inputs(self) -> Dict[str, TextInput]:
        return {
            "task": TextInput(pygame.Rect(60, 338, 560, 34), max_len=120),
            "max_steps": TextInput(pygame.Rect(60, 434, 120, 32), numeric=True, max_len=6),
            "min_food": TextInput(pygame.Rect(250, 434, 120, 32), numeric=True, max_len=4),
            "min_alive": TextInput(pygame.Rect(440, 434, 120, 32), numeric=True, max_len=4),
            "survive": TextInput(pygame.Rect(60, 504, 110, 32), numeric=True, max_len=6),
            "explore": TextInput(
                pygame.Rect(190, 504, 100, 32),
                numeric=True,
                max_len=3,
                placeholder="80",
            ),
        }

    def _make_constructor_inputs(self) -> Dict[str, TextInput]:
        return {
            "name": TextInput(
                pygame.Rect(962, 146, 340, 30),
                max_len=80,
                placeholder="например: Лесная охота",
            ),
            "width": TextInput(pygame.Rect(962, 204, 72, 30), numeric=True, max_len=3),
            "height": TextInput(pygame.Rect(1050, 204, 72, 30), numeric=True, max_len=3),
            "task": TextInput(pygame.Rect(962, 260, 340, 30), max_len=120),
            "max_steps": TextInput(pygame.Rect(962, 320, 100, 30), numeric=True, max_len=6),
            "min_food": TextInput(pygame.Rect(1082, 320, 100, 30), numeric=True, max_len=4),
            "min_alive": TextInput(pygame.Rect(1202, 320, 100, 30), numeric=True, max_len=4),
            "survive": TextInput(pygame.Rect(962, 376, 100, 30), numeric=True, max_len=6),
            "explore": TextInput(
                pygame.Rect(1072, 376, 90, 30),
                numeric=True,
                max_len=3,
                placeholder="80",
            ),
            "count_food": TextInput(pygame.Rect(1030, 450, 70, 28), numeric=True, max_len=3),
            "count_fire": TextInput(pygame.Rect(1186, 450, 70, 28), numeric=True, max_len=3),
            "count_prey": TextInput(pygame.Rect(1030, 486, 70, 28), numeric=True, max_len=3),
            "count_predator": TextInput(pygame.Rect(1186, 486, 70, 28), numeric=True, max_len=3),
        }

    def _fill_menu_inputs(self) -> None:
        definition = self.definition
        criteria = definition.get("success_criteria") or {}
        self.menu_inputs["task"].text = str(definition.get("task") or "")
        self.menu_inputs["max_steps"].text = str(definition.get("max_steps", 200))
        self.menu_inputs["min_food"].text = str(criteria.get("min_food_collected", 0) or "")
        self.menu_inputs["min_alive"].text = str(criteria.get("min_alive", 0) or "")
        self.menu_inputs["survive"].text = str(criteria.get("survive_steps", 0) or "")
        self.menu_inputs["explore"].text = (
            str(int(criteria["min_explored_percent"]))
            if criteria.get("min_explored_percent")
            else ""
        )
        self.reach_goal = bool(criteria.get("reach_goal")) and definition.get("goal") is not None
        self._sync_task_states(criteria)

    def _sync_task_states(self, criteria: Dict[str, Any]) -> None:
        """[ru] Отметки списка задач = какие пресеты уже в критериях сценария."""
        """[en] Task checklist marks = which presets the stored criteria already carry."""
        self.task_states = {
            key: _task_active_from_criteria(key, criteria)
            for key, _label, _preset, _hint in TASK_PRESETS
        }

    def _fill_constructor_inputs(self) -> None:
        definition = self.definition
        criteria = definition.get("success_criteria") or {}
        self.constructor_inputs["name"].text = str(definition.get("name") or "Сценарий")
        self.constructor_inputs["task"].text = str(definition.get("task") or "")
        self.constructor_inputs["max_steps"].text = str(definition.get("max_steps", 200))
        self.constructor_inputs["min_food"].text = str(criteria.get("min_food_collected", 0) or "")
        self.constructor_inputs["min_alive"].text = str(criteria.get("min_alive", 0) or "")
        self.constructor_inputs["survive"].text = str(criteria.get("survive_steps", 0) or "")
        self.constructor_inputs["explore"].text = (
            str(int(criteria["min_explored_percent"]))
            if criteria.get("min_explored_percent")
            else ""
        )
        self.constructor_inputs["width"].text = str(self.editor_landscape.width)
        self.constructor_inputs["height"].text = str(self.editor_landscape.height)
        counts = self._object_counts()
        self.constructor_inputs["count_food"].text = str(counts.get("food", 0))
        self.constructor_inputs["count_fire"].text = str(counts.get("fire", 0))
        self.constructor_inputs["count_prey"].text = str(counts.get("prey", 0))
        self.constructor_inputs["count_predator"].text = str(counts.get("predator", 0))
        self.reach_goal = bool(criteria.get("reach_goal")) and self.editor_goal is not None
        self._sync_task_states(criteria)

    def _read_menu_inputs(self) -> None:
        self.definition["mode"] = self.mode
        self.definition["task"] = self.menu_inputs["task"].text.strip()
        self.definition["max_steps"] = max(1, int(self.menu_inputs["max_steps"].int_value(200)))
        old_criteria = self.definition.get("success_criteria") or {}
        criteria: Dict[str, Any] = {}
        # [ru] Отмеченные задачи не должны теряться при запуске из меню.
        # [en] Checked tasks must survive a launch from the menu screen.
        for key, _label, preset, _hint in TASK_PRESETS:
            if _task_active_from_criteria(key, old_criteria):
                criteria.update(preset)
        food = self.menu_inputs["min_food"].int_value(0)
        alive = self.menu_inputs["min_alive"].int_value(0)
        survive = self.menu_inputs["survive"].int_value(0)
        if food > 0:
            criteria["min_food_collected"] = food
        if alive > 0:
            criteria["min_alive"] = alive
        if survive > 0:
            criteria["survive_steps"] = survive
        # [ru] «Обойти карту»: процент берётся из поля, а не из старого пресета.
        # [en] Explore map: the percent comes from the field, not the old preset.
        explore = self.menu_inputs["explore"].int_value(0)
        criteria.pop("min_explored_percent", None)
        if explore > 0:
            criteria["min_explored_percent"] = float(max(1, min(100, explore)))
        if self.reach_goal and self.definition.get("goal") is not None:
            criteria["reach_goal"] = True
        self.definition["success_criteria"] = criteria

    def _read_constructor_inputs(self) -> Dict[str, Any]:
        criteria: Dict[str, Any] = {}
        # [ru] Отмеченные задачи задают критерии, числовые поля их уточняют.
        # [en] Checked tasks set the criteria; numeric fields refine them.
        self.reach_goal = bool(self.task_states.get("reach_goal"))
        for key, _label, preset, _hint in TASK_PRESETS:
            if self.task_states.get(key):
                criteria.update(preset)
        food = self.constructor_inputs["min_food"].int_value(0)
        alive = self.constructor_inputs["min_alive"].int_value(0)
        survive = self.constructor_inputs["survive"].int_value(0)
        if food > 0:
            criteria["min_food_collected"] = food
        if alive > 0:
            criteria["min_alive"] = alive
        if survive > 0:
            criteria["survive_steps"] = survive
        # [ru] «Обойти карту»: процент из поля; без отметки задача снимается.
        # [en] Explore map: percent from the field; without the mark it is off.
        criteria.pop("min_explored_percent", None)
        if self.task_states.get("explore_map"):
            percent = self.constructor_inputs["explore"].int_value(80)
            criteria["min_explored_percent"] = float(max(1, min(100, percent)))
        # [ru] «Достичь цели»: если отметка стоит, а цели на карте нет —
        #      ставим её в стартовую клетку бота.
        # [en] Reach goal: if marked but no goal exists on the map, place it
        #      at the bot start cell.
        if self.task_states.get("reach_goal") and self.editor_goal is None:
            self.editor_goal = [
                float(self.editor_bot_start.get("x", 0.0)),
                float(self.editor_bot_start.get("z", 0.0)),
            ]
        if self.reach_goal and self.editor_goal is not None:
            criteria["reach_goal"] = True
        self._reconcile_object_counts()
        self._warn_impossible_tasks(criteria)
        definition = definition_from_landscape(
            self.editor_landscape,
            self.editor_objects,
            name=self.constructor_inputs["name"].text.strip() or "Сценарий",
            mode=self.mode,
            task=self.constructor_inputs["task"].text.strip(),
            max_steps=max(1, int(self.constructor_inputs["max_steps"].int_value(200))),
            success_criteria=criteria,
            bot_start=self.editor_bot_start,
            goal=self.editor_goal,
            seed=int(self.definition.get("seed", 0) or 0),
            scenario_id=self.definition.get("scenario_id"),
            kinsmen=self.definition.get("kinsmen"),
        )
        self.definition = definition
        return definition

    # --------------------------------------------------------------- utilities
    def _notify(self, text: str, seconds: float = 4.0) -> None:
        self.message = str(text)
        self.message_until = time.monotonic() + seconds

    def _scenario_summary(self, item: Dict[str, Any]) -> str:
        """[ru] Подпись сценария в списке: режим, размер, объекты, когда сохранён.
        [en] Scenario list subtitle: mode, size, objects, when it was saved."""
        width, height = item.get("landscape", ("?", "?"))
        saved_at = _fmt_timestamp(item.get("updated_at"))
        parts = [
            f"{MODE_LABELS.get(item.get('mode'), item.get('mode'))} · "
            f"{width}×{height} · объектов {item.get('objects', 0)}",
        ]
        if saved_at:
            parts.append(f"сохранён {saved_at}")
        parts.append(f"id {str(item.get('scenario_id') or '')[:8]}")
        return " · ".join(parts)

    def _draw_message(self, surface: pygame.Surface) -> None:
        if not self.message or time.monotonic() > self.message_until:
            return
        rendered = self.fonts.small.render(self.message, True, WARNING)
        surface.blit(rendered, (30, surface.get_height() - 66))

    def _draw_text(
        self,
        surface: pygame.Surface,
        text: str,
        pos: Tuple[int, int],
        font: Optional[pygame.font.Font] = None,
        color: Any = TEXT,
    ) -> None:
        rendered = (font or self.fonts.body).render(str(text), True, color)
        surface.blit(rendered, pos)

    def _draw_lines(
        self,
        surface: pygame.Surface,
        lines: List[Tuple[str, Any]],
        pos: Tuple[int, int],
        font: Optional[pygame.font.Font] = None,
        max_width: int = 560,
        line_height: int = 23,
    ) -> int:
        x, y = pos
        use_font = font or self.fonts.body
        for text, color in lines:
            for line in wrap_text(text, use_font, max_width):
                rendered = use_font.render(line, True, color)
                surface.blit(rendered, (x, y))
                y += line_height
        return y

    def _object_counts(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for obj in self.editor_objects:
            kind = str(obj.get("kind", "food"))
            counts[kind] = counts.get(kind, 0) + 1
        return counts

    def _definition_counts(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for obj in self.definition.get("objects") or []:
            kind = str(obj.get("kind", "food"))
            counts[kind] = counts.get(kind, 0) + 1
        return counts

    def _criteria_summary(self, criteria: Dict[str, Any]) -> str:
        parts = []
        if criteria.get("min_food_collected"):
            parts.append(f"еда ≥ {criteria['min_food_collected']}")
        if criteria.get("collect_all_food"):
            parts.append("вся еда")
        if criteria.get("min_prey_caught"):
            parts.append(f"добыча ≥ {criteria['min_prey_caught']}")
        if criteria.get("min_health"):
            parts.append(f"здоровье ≥ {float(criteria['min_health']):g}")
        if criteria.get("escape_predator"):
            parts.append("убежать от хищника")
        if criteria.get("min_explored_percent"):
            parts.append(f"карта ≥ {float(criteria['min_explored_percent']):g}%")
        if criteria.get("min_alive"):
            parts.append(f"живых ≥ {criteria['min_alive']}")
        if criteria.get("survive_steps"):
            parts.append(f"выжить {criteria['survive_steps']} шагов")
        if criteria.get("reach_goal"):
            parts.append("достичь цели")
        if criteria.get("all_dead"):
            parts.append("все мертвы")
        return ", ".join(parts) or "без дополнительных условий"

    def _warn_impossible_tasks(self, criteria: Dict[str, Any]) -> None:
        """[ru] Предупредить, если отмеченная задача невыполнима на этой карте.
        [en] Warn when a checked task cannot be completed on this map."""
        counts = self._object_counts()
        if criteria.get("collect_all_food") and counts.get("food", 0) == 0:
            self.constructor_reconcile_warnings.append(
                "задача «Собрать всю еду» невыполнима: на карте нет еды"
            )
        need_prey = int(criteria.get("min_prey_caught", 0) or 0)
        if need_prey > 0 and counts.get("prey", 0) < need_prey:
            self.constructor_reconcile_warnings.append(
                "задача «Догнать добычу» невыполнима: добычи меньше нужного числа"
            )
        if criteria.get("escape_predator") and counts.get("predator", 0) == 0:
            self.constructor_reconcile_warnings.append(
                "задача «Убежать от хищника» невыполнима: на карте нет хищника"
            )
        if criteria.get("min_explored_percent") and not self._passable_cells():
            self.constructor_reconcile_warnings.append(
                "задача «Обойти карту» невыполнима: нет проходимых клеток"
            )
        if criteria.get("reach_goal") and self.editor_goal is not None:
            goal_x = int(round(float(self.editor_goal[0])))
            goal_z = int(round(float(self.editor_goal[1])))
            if not self.editor_landscape.is_passable(goal_x, goal_z):
                self.constructor_reconcile_warnings.append(
                    "задача «Достичь цели» невыполнима: цель стоит на непроходимой клетке"
                )

    # ------------------------------------------------------------------- menus
    def _menu_buttons(self) -> List[Button]:
        return [
            Button(pygame.Rect(60, 146, 170, 34), MODE_LABELS["training"], "mode:training", selected=self.mode == "training"),
            Button(pygame.Rect(240, 146, 170, 34), MODE_LABELS["test"], "mode:test", selected=self.mode == "test"),
            Button(pygame.Rect(420, 146, 170, 34), MODE_LABELS["demo"], "mode:demo", selected=self.mode == "demo"),
            Button(pygame.Rect(60, 226, 150, 30), "Новый бот", "bot:new"),
            Button(pygame.Rect(220, 226, 170, 30), "Сохранить бота", "bot:save"),
            Button(pygame.Rect(400, 226, 220, 30), "Выбрать сохранённого", "bot:choose"),
            Button(pygame.Rect(310, 504, 170, 32), "Достичь цели", "goal:toggle", selected=self.reach_goal),
            Button(pygame.Rect(60, 640, 180, 32), "Новый сценарий", "scenario:new"),
            Button(pygame.Rect(250, 640, 170, 32), "Редактировать", "scenario:edit"),
            Button(pygame.Rect(430, 640, 190, 32), "Загрузить сценарий", "scenario:load"),
            Button(pygame.Rect(540, 792, 280, 46), "Запустить", "start", kind="primary"),
            Button(pygame.Rect(1180, 792, 150, 46), "Выход", "quit", kind="danger"),
        ]

    def _constructor_buttons(self) -> List[Button]:
        buttons = [
            Button(pygame.Rect(1140, 204, 162, 30), "Размер", "constructor:resize"),
            Button(pygame.Rect(1172, 376, 140, 30), "Достичь цели", "goal:toggle", selected=self.reach_goal),
            Button(pygame.Rect(962, 530, 170, 30), "Разместить случайно", "constructor:random"),
            Button(pygame.Rect(1148, 530, 154, 30), "Бот случайно", "constructor:random_bot"),
            Button(pygame.Rect(962, 568, 170, 30), "Очистить объекты", "constructor:clear"),
            Button(
                pygame.Rect(1148, 568, 154, 30),
                f"Задачи ({self._active_task_count()})",
                "constructor:tasks",
            ),
            Button(pygame.Rect(30, 812, 150, 36), "Сохранить", "constructor:save", kind="success"),
            Button(pygame.Rect(190, 812, 140, 36), "Загрузить", "constructor:load"),
            Button(pygame.Rect(340, 812, 160, 36), "Применить", "constructor:apply", kind="primary"),
            Button(pygame.Rect(510, 812, 140, 36), "Отмена", "constructor:cancel", kind="danger"),
        ]
        start_x = 962
        y = 642
        width = 80
        gap = 6
        for index, (terrain, label) in enumerate(TERRAIN_TOOLS):
            row = index // 4
            column = index % 4
            buttons.append(
                Button(
                    pygame.Rect(start_x + column * (width + gap), y + row * 36, width, 30),
                    label,
                    f"tool:terrain:{terrain}",
                    selected=self.editor_tool == f"terrain:{terrain}",
                )
            )
        y = 714
        # [ru] Ряд объектов: ширину подбираем так, чтобы поместились все
        #      (включая укрытие) и не вылезли за окно.
        # [en] Object row: pick widths so all tools (incl. shelter) fit the window.
        obj_gap = 6
        obj_area = 380
        obj_width = max(60, (obj_area - obj_gap * (len(OBJECT_TOOLS) - 1)) // len(OBJECT_TOOLS))
        for index, (kind, label) in enumerate(OBJECT_TOOLS):
            buttons.append(
                Button(
                    pygame.Rect(start_x + index * (obj_width + obj_gap), y, obj_width, 30),
                    label,
                    f"tool:object:{kind}",
                    selected=self.editor_tool == f"object:{kind}",
                )
            )
        y = 750
        buttons.append(
            Button(
                pygame.Rect(start_x, y, 106, 30),
                "Старт бота",
                "tool:bot",
                selected=self.editor_tool == "bot",
            )
        )
        buttons.append(
            Button(
                pygame.Rect(start_x + 112, y, 106, 30),
                "Цель",
                "tool:goal",
                selected=self.editor_tool == "goal",
            )
        )
        buttons.append(
            Button(
                pygame.Rect(start_x + 224, y, 106, 30),
                "Удалить",
                "tool:erase",
                selected=self.editor_tool == "erase",
            )
        )
        return buttons

    def _simulation_buttons(self) -> List[Button]:
        if self.universe is None:
            return []
        state = self.universe.state
        if state == "running":
            start_label = "Пауза"
            start_action = "sim:pause"
        elif state == "paused":
            start_label = "Продолжить"
            start_action = "sim:resume"
        elif state in ("stopped", "finished"):
            start_label = "Заново"
            start_action = "sim:restart"
        else:
            start_label = "Старт"
            start_action = "sim:start"
        return [
            Button(pygame.Rect(12, 12, 78, 34), "Меню", "sim:menu"),
            Button(pygame.Rect(98, 12, 110, 34), start_label, start_action, kind="primary"),
            Button(pygame.Rect(216, 12, 70, 34), "Шаг", "sim:step"),
            Button(pygame.Rect(294, 12, 76, 34), "Стоп", "sim:stop", kind="danger"),
            Button(pygame.Rect(378, 12, 92, 34), "Рестарт", "sim:restart"),
            Button(pygame.Rect(480, 12, 36, 34), "Y-", "sim:yaw_left"),
            Button(pygame.Rect(520, 12, 36, 34), "Y+", "sim:yaw_right"),
            Button(pygame.Rect(566, 12, 36, 34), "Z-", "sim:zoom_out"),
            Button(pygame.Rect(606, 12, 36, 34), "Z+", "sim:zoom_in"),
            Button(pygame.Rect(654, 12, 72, 34), "Мир", "sim:log_world", selected=self.log_windows["world"].visible),
            Button(pygame.Rect(732, 12, 72, 34), "Бот", "sim:log_bot", selected=self.log_windows["bot"].visible),
            Button(pygame.Rect(810, 12, 82, 34), "Объект", "sim:log_object", selected=self.log_windows["object"].visible),
            Button(pygame.Rect(904, 12, 100, 34), "Решения", "sim:log_decision", selected=self.log_windows["decision"].visible),
            Button(pygame.Rect(1012, 12, 36, 34), "−", "sim:speed_down"),
            Button(pygame.Rect(1052, 12, 36, 34), "+", "sim:speed_up"),
            Button(pygame.Rect(1098, 12, 156, 34), "Сохранить бота", "sim:save_bot"),
        ]

    def _current_buttons(self) -> List[Button]:
        if self.screen == "menu":
            return self._menu_buttons()
        if self.screen == "constructor":
            return self._constructor_buttons()
        return self._simulation_buttons()

    def _current_inputs(self) -> Dict[str, TextInput]:
        if self.screen == "menu":
            return self.menu_inputs
        if self.screen == "constructor":
            return self.constructor_inputs
        return {}

    def _compute_transform(self) -> None:
        logical_w, logical_h = WINDOW_SIZE
        window_w, window_h = self.window_size
        self._scale = max(
            0.1,
            min(window_w / float(logical_w), window_h / float(logical_h)),
        )
        self._offset = (
            (window_w - logical_w * self._scale) / 2.0,
            (window_h - logical_h * self._scale) / 2.0,
        )

    def _map_pos(self, pos: Tuple[int, int]) -> Tuple[int, int]:
        x = (float(pos[0]) - self._offset[0]) / self._scale
        y = (float(pos[1]) - self._offset[1]) / self._scale
        return (
            max(0, min(WINDOW_SIZE[0] - 1, int(round(x)))),
            max(0, min(WINDOW_SIZE[1] - 1, int(round(y)))),
        )

    def _map_event(self, event: pygame.event.Event) -> pygame.event.Event:
        if event.type in (
            pygame.MOUSEMOTION,
            pygame.MOUSEBUTTONDOWN,
            pygame.MOUSEBUTTONUP,
        ) and hasattr(event, "pos"):
            event.pos = self._map_pos(event.pos)
        return event

    def _present(self) -> None:
        if self._scale == 1.0 and self.window_size == WINDOW_SIZE:
            self.window.blit(self.surface, (0, 0))
        else:
            self.window.fill((0, 0, 0))
            size = (
                max(1, int(WINDOW_SIZE[0] * self._scale)),
                max(1, int(WINDOW_SIZE[1] * self._scale)),
            )
            scaled = pygame.transform.smoothscale(self.surface, size)
            self.window.blit(scaled, (int(self._offset[0]), int(self._offset[1])))
        pygame.display.flip()

    # --------------------------------------------------------------- main loop
    def run(self) -> None:
        while self.running:
            dt = min(0.1, self.clock.tick(FPS) / 1000.0)
            self._handle_events()
            self._update(dt)
            self._draw()
            self._present()
        pygame.quit()

    def _update(self, dt: float) -> None:
        if self.screen != "simulation" or self.universe is None:
            return
        if self.universe.state != "running":
            return
        self.sim_accumulator += dt * self.sim_speed
        steps = 0
        while self.sim_accumulator >= 1.0 and steps < 30:
            self.sim_accumulator -= 1.0
            self.universe.execute("step")
            steps += 1
            if self.universe.state != "running":
                break

    # ----------------------------------------------------------------- events
    def _handle_events(self) -> None:
        self.mouse_logical = self._map_pos(pygame.mouse.get_pos())
        for raw_event in pygame.event.get():
            event = self._map_event(raw_event)
            if event.type == pygame.QUIT:
                self.running = False
                return
            if self.modal.visible:
                if self.modal.input is not None and event.type == pygame.MOUSEBUTTONDOWN:
                    self.focus_input = (
                        self.modal.input if self.modal.input.hit(event.pos) else None
                    )
                modal_input = self.modal.input
                consumed, item = self.modal.handle_event(event)
                if consumed and item is not None and modal_input is not None:
                    item["modal_text"] = modal_input.text
                if item is not None:
                    self._modal_selected(item)
                if not self.modal.visible and self.focus_input is modal_input:
                    self.focus_input = None
                if consumed:
                    continue
                return
            if self.screen == "menu":
                self._handle_menu_event(event)
            elif self.screen == "constructor":
                self._handle_constructor_event(event)
            elif self.screen == "simulation":
                self._handle_simulation_event(event)

    def _handle_keyboard_focus(self, event: pygame.event.Event) -> bool:
        if self.focus_input is None:
            return False
        if event.type != pygame.KEYDOWN:
            return False
        if event.key == pygame.K_ESCAPE:
            self.focus_input = None
            return True
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.focus_input = None
            return True
        self.focus_input.handle_key(event)
        return True

    def _handle_common_mouse(self, event: pygame.event.Event, inputs: Dict[str, TextInput]) -> bool:
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return False
        for widget in inputs.values():
            if widget.hit(event.pos):
                self.focus_input = widget
                return True
        self.focus_input = None
        return False

    def _handle_menu_event(self, event: pygame.event.Event) -> None:
        if self._handle_keyboard_focus(event):
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.running = False
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._start_simulation()
            return
        if self._handle_common_mouse(event, self.menu_inputs):
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button in self._menu_buttons():
                if button.hit(event.pos):
                    self._menu_action(button.action)
                    return
        if event.type == pygame.MOUSEWHEEL:
            return

    def _menu_action(self, action: str) -> None:
        if action.startswith("mode:"):
            self.mode = action.split(":", 1)[1]
            self.definition["mode"] = self.mode
            return
        if action == "bot:new":
            self.current_bot = self.bot_store.create_new(seed=random.randint(1, 10**9))
            self.selected_bot_id = None
            self._notify(f"Создан новый бот: {self.current_bot.full_name}")
            return
        if action == "bot:save":
            result = self.bot_store.save(self.current_bot)
            self.selected_bot_id = result["bot_id"]
            self._notify(f"Бот сохранён: {self.current_bot.full_name}")
            return
        if action == "bot:choose":
            items = self.bot_store.list()
            for item in items:
                item["subtitle"] = f"поколение {item.get('generation', 0)} · {item['bot_id'][:8]}"
            self.modal.open(
                "bot",
                "Сохранённые боты",
                items,
                "Сохранённых ботов пока нет.\n\nСоздайте нового бота и нажмите «Сохранить бота».",
            )
            return
        if action == "goal:toggle":
            if self.definition.get("goal") is None:
                start = self.definition.get("bot_start") or {}
                self.definition["goal"] = [
                    float(start.get("x", 0.0) or 0.0),
                    float(start.get("z", 0.0) or 0.0),
                ]
                self.reach_goal = True
            else:
                self.reach_goal = not self.reach_goal
            self.task_states["reach_goal"] = self.reach_goal
            return
        if action == "scenario:new":
            self.open_constructor(default_definition(mode=self.mode))
            return
        if action == "scenario:edit":
            self.open_constructor(self.definition)
            return
        if action == "scenario:load":
            items = self.scenario_store.list()
            for item in items:
                item["subtitle"] = self._scenario_summary(item)
            self.modal.open(
                "scenario_load",
                "Сохранённые сценарии",
                items,
                "Сохранённых сценариев пока нет.\n\nОткройте конструктор и сохраните сценарий.",
            )
            return
        if action == "start":
            self._start_simulation()
            return
        if action == "quit":
            self.running = False
            return

    # ------------------------------------------------------------- constructor
    def open_constructor(self, definition: Dict[str, Any]) -> None:
        self.constructor_backup = normalize_definition(self.definition)
        self.definition = normalize_definition(definition)
        self.mode = self.definition["mode"]
        self.editor_landscape = Landscape.from_dict(self.definition["landscape"])
        self.editor_objects = [dict(item) for item in self.definition.get("objects") or []]
        start = self.definition.get("bot_start") or {}
        self.editor_bot_start = {
            "x": float(start.get("x", 0.0) or 0.0),
            "z": float(start.get("z", 0.0) or 0.0),
            "heading": int(start.get("heading", 0) or 0),
        }
        goal = self.definition.get("goal")
        self.editor_goal = [float(goal[0]), float(goal[1])] if goal else None
        self.constructor_selected_object = None
        self.editor_tool = "terrain:forest"
        self.focus_input = None
        self._fill_constructor_inputs()
        self.screen = "constructor"

    def _handle_constructor_event(self, event: pygame.event.Event) -> None:
        if self._handle_keyboard_focus(event):
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._cancel_constructor()
            return
        if event.type == pygame.MOUSEMOTION:
            self.editor_hover = self.renderer.editor_cell_at(
                event.pos,
                pygame.Rect(30, 86, 900, 710),
                self.editor_landscape,
            )
            if self.editor_dragging and self.editor_tool.startswith("terrain:"):
                self._constructor_paint(event.pos)
            return
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.editor_dragging = False
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            cell = self.renderer.editor_cell_at(
                event.pos,
                pygame.Rect(30, 86, 900, 710),
                self.editor_landscape,
            )
            if cell is not None:
                self._remove_editor_object(*cell)
            return
        if self._handle_common_mouse(event, self.constructor_inputs):
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button in self._constructor_buttons():
                if button.hit(event.pos):
                    self._constructor_action(button.action)
                    return
            if pygame.Rect(30, 86, 900, 710).collidepoint(event.pos):
                cell = self.renderer.editor_cell_at(
                    event.pos,
                    pygame.Rect(30, 86, 900, 710),
                    self.editor_landscape,
                )
                if cell is not None:
                    if self.editor_tool.startswith("terrain:"):
                        self.editor_dragging = True
                        self._constructor_paint(event.pos)
                    else:
                        self._constructor_place(*cell)
            return

    def _open_save_name_modal(self) -> None:
        """[ru] Окно ввода названия перед сохранением сценария.
        [en] Scenario name input dialog shown before saving."""
        current = str(self.constructor_inputs["name"].text or "").strip()
        text_input = TextInput(
            self.modal.input_rect(),
            text=current or "Новый сценарий",
            max_len=80,
            placeholder="например: Лесная охота",
        )
        text_input.select_all()
        self.modal.open(
            "scenario_save_name",
            "Название сценария",
            message=(
                "Введите название и нажмите «Сохранить» или Enter. "
                "По этому названию сценарий найдётся в списке сохранённых.\n\n"
                "Enter — сохранить, Esc — отмена."
            ),
            text_input=text_input,
        )
        self.focus_input = text_input

    def _constructor_action(self, action: str) -> None:
        if action.startswith("tool:"):
            self.editor_tool = action[5:]
            return
        if action == "constructor:resize":
            self._resize_constructor_landscape()
            return
        if action == "constructor:random":
            self._random_place_objects()
            return
        if action == "constructor:random_bot":
            self._random_bot_start()
            return
        if action == "constructor:clear":
            self.editor_objects = []
            self.constructor_selected_object = None
            self._sync_count_inputs()
            self._notify("Объекты удалены")
            return
        if action == "constructor:tasks":
            self._open_tasks_modal()
            return
        if action == "goal:toggle":
            if self.editor_goal is None:
                self.editor_goal = [
                    float(self.editor_bot_start.get("x", 0.0)),
                    float(self.editor_bot_start.get("z", 0.0)),
                ]
                self.reach_goal = True
            else:
                self.reach_goal = not self.reach_goal
            self.task_states["reach_goal"] = self.reach_goal
            return
        if action == "constructor:save":
            self._open_save_name_modal()
            return
        if action == "constructor:load":
            items = self.scenario_store.list()
            for item in items:
                item["subtitle"] = self._scenario_summary(item)
            self.modal.open(
                "constructor_load",
                "Загрузить сценарий в конструктор",
                items,
                "Сохранённых сценариев пока нет.\n\nСначала сохраните текущий сценарий.",
            )
            return
        if action == "constructor:apply":
            self._read_constructor_inputs()
            self._fill_menu_inputs()
            self.screen = "menu"
            self.focus_input = None
            message = f"Сценарий применён: {self.definition['name']}"
            for warning in self.constructor_reconcile_warnings:
                message += f" · {warning}"
            self._notify(message, 7.0 if self.constructor_reconcile_warnings else 4.0)
            return
        if action == "constructor:cancel":
            self._cancel_constructor()
            return

    def _cancel_constructor(self) -> None:
        if self.constructor_backup is not None:
            self.definition = self.constructor_backup
        self.mode = str(self.definition.get("mode") or self.mode)
        self._fill_menu_inputs()
        self.screen = "menu"
        self.focus_input = None
        self.editor_dragging = False

    def _constructor_paint(self, mouse_pos: Tuple[int, int]) -> None:
        if not self.editor_tool.startswith("terrain:"):
            return
        terrain = self.editor_tool.split(":", 1)[1]
        cell = self.renderer.editor_cell_at(
            mouse_pos,
            pygame.Rect(30, 86, 900, 710),
            self.editor_landscape,
        )
        if cell is not None:
            self.editor_landscape.set_terrain(cell[0], cell[1], terrain)

    def _constructor_place(self, x: int, z: int) -> None:
        if self.editor_tool == "bot":
            if not self.editor_landscape.is_passable(x, z):
                self._notify("Старт бота нельзя ставить на воду или скалы")
                return
            self.editor_bot_start = {
                "x": float(x),
                "z": float(z),
                "heading": int(self.editor_bot_start.get("heading", 0) or 0),
            }
            return
        if self.editor_tool == "goal":
            self.editor_goal = [float(x), float(z)]
            self.reach_goal = True
            # [ru] Цель, поставленная инструментом на карте, сразу включает
            #      задачу «достичь цели» в списке задач. Иначе при «Применить»
            #      задача снималась бы (task_states оставался пустым) и
            #      критерий победы терялся.
            # [en] A goal placed with the map tool immediately turns on the
            #      reach-goal task in the checklist. Otherwise "Apply" would
            #      clear it (task_states stayed empty) and the win criterion
            #      would be lost.
            self.task_states["reach_goal"] = True
            return
        if self.editor_tool == "erase":
            self._remove_editor_object(x, z)
            return
        if self.editor_tool.startswith("object:"):
            kind = self.editor_tool.split(":", 1)[1]
            self._remove_editor_object(x, z)
            obj = make_object(kind, x=float(x), z=float(z)).to_dict()
            self.editor_objects.append(obj)
            self.constructor_selected_object = obj.get("object_id")
            self._sync_count_inputs()

    def _remove_editor_object(self, x: int, z: int) -> None:
        kept = []
        for obj in self.editor_objects:
            if int(round(float(obj.get("x", 0)))) == int(x) and int(round(float(obj.get("z", 0)))) == int(z):
                continue
            kept.append(obj)
        self.editor_objects = kept
        self._sync_count_inputs()

    def _sync_count_inputs(self) -> None:
        counts = self._object_counts()
        self.constructor_inputs["count_food"].text = str(counts.get("food", 0))
        self.constructor_inputs["count_fire"].text = str(counts.get("fire", 0))
        self.constructor_inputs["count_prey"].text = str(counts.get("prey", 0))
        self.constructor_inputs["count_predator"].text = str(counts.get("predator", 0))

    def _active_task_count(self) -> int:
        return sum(1 for key, _label, _preset, _hint in TASK_PRESETS if self.task_states.get(key))

    def _task_items(self) -> List[Dict[str, Any]]:
        items: List[Dict[str, Any]] = []
        for key, label, _preset, hint in TASK_PRESETS:
            active = bool(self.task_states.get(key))
            items.append(
                {
                    "name": label,
                    "task_key": key,
                    "checkbox": active,
                    "subtitle": f"{hint} · {'отмечено' if active else 'не отмечено'}",
                }
            )
        return items

    def _open_tasks_modal(self) -> None:
        # [ru] Для задачи «Обойти карту» прямо в её строке показываем поле
        #      ввода минимального процента посещённых клеток.
        # [en] For the "Обойти карту" task we show an input for the minimum
        #      visited-cell percent right in its row.
        explore_index = next(
            (i for i, (key, *_rest) in enumerate(TASK_PRESETS) if key == "explore_map"),
            -1,
        )
        source_inputs = (
            self.constructor_inputs if self.screen == "constructor" else self.menu_inputs
        )
        self.modal.open(
            "constructor_tasks",
            "Задачи сценария",
            self._task_items(),
            "Клик по строке отмечает задачу: она станет условием победы. "
            "Поля «еды / живых / выжить» дополняют список. "
            "Процент для «Обойти карту» вводится в её строке.",
            inline_input=source_inputs.get("explore"),
            inline_index=explore_index,
        )

    def _reconcile_object_counts(self) -> None:
        """[ru] Привести объекты на карте к количеству из полей «Еда», «Костёр»,
        «Добыча», «Хищник»: нехватка добавляется на случайные свободные клетки,
        излишек удаляется. «Сохранить» и «Применить» учитывают эти поля.
        [en] Reconcile map objects with the quantity fields: missing objects are
        placed on random free cells, surplus is removed. Save and apply honor them.
        """
        wanted = {
            "food": max(0, min(300, self.constructor_inputs["count_food"].int_value(0))),
            "fire": max(0, min(300, self.constructor_inputs["count_fire"].int_value(0))),
            "prey": max(0, min(300, self.constructor_inputs["count_prey"].int_value(0))),
            "predator": max(0, min(300, self.constructor_inputs["count_predator"].int_value(0))),
        }
        self.constructor_reconcile_warnings = []
        actual = self._object_counts()

        # [ru] Убираем излишек, начиная с последних добавленных объектов.
        # [en] Drop the surplus, starting from the most recently added objects.
        for kind, target in wanted.items():
            surplus = actual.get(kind, 0) - target
            if surplus <= 0:
                continue
            kept: List[Dict[str, Any]] = []
            dropped = 0
            for obj in reversed(self.editor_objects):
                if dropped < surplus and str(obj.get("kind")) == kind:
                    dropped += 1
                    if self.constructor_selected_object == obj.get("object_id"):
                        self.constructor_selected_object = None
                    continue
                kept.append(obj)
            kept.reverse()
            self.editor_objects = kept
            actual[kind] = target

        # [ru] Добавляем недостающие на свободные проходимые клетки.
        # [en] Place the missing objects on random free passable cells.
        bot_cell = (
            int(round(float(self.editor_bot_start.get("x", 0)))),
            int(round(float(self.editor_bot_start.get("z", 0)))),
        )
        occupied = {
            (int(round(float(obj.get("x", 0)))), int(round(float(obj.get("z", 0)))))
            for obj in self.editor_objects
        }
        occupied.add(bot_cell)
        available = [cell for cell in self._passable_cells() if cell not in occupied]
        labels = dict(OBJECT_TOOLS)
        for kind, target in wanted.items():
            missing = target - actual.get(kind, 0)
            if missing <= 0:
                continue
            if kind in {"fire", "predator"}:
                # [ru] Огонь и хищник — не ближе трёх клеток к старту бота.
                # [en] Fire and predator stay at least three cells from the bot start.
                pool = [
                    cell
                    for cell in available
                    if max(abs(cell[0] - bot_cell[0]), abs(cell[1] - bot_cell[1])) > 2
                ]
            else:
                pool = list(available)
            added = 0
            for cell in pool[:missing]:
                available.remove(cell)
                self.editor_objects.append(
                    make_object(kind, x=float(cell[0]), z=float(cell[1])).to_dict()
                )
                added += 1
            if added < missing:
                self.constructor_reconcile_warnings.append(
                    f"{labels.get(kind, kind)}: добавлено {added} из {missing} — "
                    "не хватило свободных клеток"
                )
        self._sync_count_inputs()

    def _resize_constructor_landscape(self) -> None:
        width = max(5, min(80, self.constructor_inputs["width"].int_value(self.editor_landscape.width)))
        height = max(5, min(80, self.constructor_inputs["height"].int_value(self.editor_landscape.height)))
        old = self.editor_landscape
        new = Landscape(width, height, default_terrain=old.default_terrain)
        for x, z, cell in old.iter_cells():
            if not new.in_bounds(x, z):
                continue
            info = cell.to_dict()
            new.set_terrain(
                x,
                z,
                info["terrain"],
                elevation=info["elevation"],
                passable=info["passable"],
                cost=info["cost"],
                cover=info["cover"],
                visibility=info["visibility"],
                metadata=info["metadata"],
            )
        self.editor_landscape = new
        min_x, min_z, max_x, max_z = new.bounds
        self.editor_objects = [
            obj
            for obj in self.editor_objects
            if new.in_bounds(float(obj.get("x", 0.0)), float(obj.get("z", 0.0)))
        ]
        self.editor_bot_start["x"] = min(max(float(self.editor_bot_start.get("x", 0.0)), min_x), max_x)
        self.editor_bot_start["z"] = min(max(float(self.editor_bot_start.get("z", 0.0)), min_z), max_z)
        if self.editor_goal is not None:
            if not new.in_bounds(self.editor_goal[0], self.editor_goal[1]):
                self.editor_goal = None
                self.reach_goal = False
        self.constructor_inputs["width"].text = str(width)
        self.constructor_inputs["height"].text = str(height)
        self._sync_count_inputs()
        self._notify(f"Ландшафт: {width}×{height}")

    def _passable_cells(self) -> List[Tuple[int, int]]:
        cells = [
            (x, z)
            for x, z, cell in self.editor_landscape.iter_cells()
            if cell.resolved()["passable"]
        ]
        random.shuffle(cells)
        return cells

    def _random_place_objects(self) -> None:
        counts = {
            "food": self.constructor_inputs["count_food"].int_value(0),
            "fire": self.constructor_inputs["count_fire"].int_value(0),
            "prey": self.constructor_inputs["count_prey"].int_value(0),
            "predator": self.constructor_inputs["count_predator"].int_value(0),
        }
        available = list(self._passable_cells())
        bot_cell = (
            int(round(float(self.editor_bot_start.get("x", 0)))),
            int(round(float(self.editor_bot_start.get("z", 0)))),
        )
        available = [cell for cell in available if cell != bot_cell]
        dangerous = {"fire", "predator"}
        self.editor_objects = []
        placed = 0
        for kind, count in counts.items():
            for _ in range(max(0, count)):
                if kind in dangerous:
                    # [ru] Не ставим огонь и хищника вплотную к старту бота.
                    pool = [
                        cell
                        for cell in available
                        if max(abs(cell[0] - bot_cell[0]), abs(cell[1] - bot_cell[1])) > 2
                    ]
                else:
                    pool = available
                if not pool:
                    break
                x, z = random.choice(pool)
                available.remove((x, z))
                self.editor_objects.append(
                    make_object(kind, x=float(x), z=float(z)).to_dict()
                )
                placed += 1
        self._sync_count_inputs()
        self._notify(f"Случайно размещено объектов: {placed}")

    def _random_bot_start(self) -> None:
        cells = self._passable_cells()
        if not cells:
            return
        x, z = cells[0]
        self.editor_bot_start = {
            "x": float(x),
            "z": float(z),
            "heading": int(self.editor_bot_start.get("heading", 0) or 0),
        }
        self._notify(f"Старт бота: ({x}, {z})")

    # -------------------------------------------------------------- simulation
    def load_saved_state(
        self,
        scenario: Optional[str] = None,
        bot: Optional[str] = None,
        start: bool = False,
    ) -> None:
        """[ru] Загрузить сохранённые сценарий и/или бота по id или названию.
        [en] Load a saved scenario and/or bot by id or display name."""
        if scenario:
            query = str(scenario).strip()
            scenario_id = next(
                (
                    item["scenario_id"]
                    for item in self.scenario_store.list()
                    if item["scenario_id"] == query
                    or str(item.get("name") or "") == query
                ),
                None,
            )
            if scenario_id is None:
                raise ValueError(f"Сценарий не найден: {query}")
            self.definition = self.scenario_store.load(scenario_id)
            self.mode = self.definition["mode"]
            self._fill_menu_inputs()
        if bot:
            query = str(bot).strip()
            bot_id = next(
                (
                    item["bot_id"]
                    for item in self.bot_store.list()
                    if item["bot_id"] == query
                    or str(item.get("full_name") or "") == query
                ),
                None,
            )
            if bot_id is None:
                raise ValueError(f"Сохранённый бот не найден: {query}")
            self.current_bot = self.bot_store.load(bot_id)
            self.selected_bot_id = bot_id
            self._notify(f"Выбран бот: {self.current_bot.full_name}")
        if start:
            self._start_simulation()

    def _start_simulation(self) -> None:
        self._read_menu_inputs()
        self.definition = normalize_definition(self.definition)
        if self.selected_bot_id:
            try:
                bot = self.bot_store.load(self.selected_bot_id)
            except (OSError, ValueError, KeyError):
                bot = self.current_bot
                self._notify("Сохранённый бот не найден, используется текущий")
        else:
            bot = self.current_bot
        self.sim_bot = bot
        try:
            self.universe = build_universe(self.definition, bot)
        except Exception as exc:  # pragma: no cover - UI guard
            self._notify(f"Не удалось собрать сценарий: {exc}", 7.0)
            return
        self.universe.execute("start")
        self.sim_accumulator = 0.0
        self.selected_sim_id = bot.bot_id
        self.selected_sim_type = "bot"
        self.screen = "simulation"
        self.focus_input = None
        self.modal.close()
        for key, window in self.log_windows.items():
            # [ru] Окно решений показываем сразу внизу; прочие — скрыты.
            # [en] The decision window is shown at the bottom by default.
            window.visible = key == "decision"
            window.scroll = 0
        self._notify("Симуляция запущена")

    def _handle_simulation_event(self, event: pygame.event.Event) -> None:
        for window in self.log_windows.values():
            if window.visible and window.handle_event(event, self.mouse_logical):
                return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._leave_simulation()
            elif event.key == pygame.K_SPACE:
                self._sim_action("sim:toggle")
            elif event.key == pygame.K_s:
                self._sim_action("sim:step")
            elif event.key == pygame.K_r:
                self._sim_action("sim:restart")
            elif event.key == pygame.K_q:
                self._sim_action("sim:yaw_left")
            elif event.key == pygame.K_e:
                self._sim_action("sim:yaw_right")
            elif event.key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                self._sim_action("sim:zoom_in")
            elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                self._sim_action("sim:zoom_out")
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
                self._pan_key(event.key)
            elif event.key == pygame.K_1:
                self._sim_action("sim:log_world")
            elif event.key == pygame.K_2:
                self._sim_action("sim:log_bot")
            elif event.key == pygame.K_3:
                self._sim_action("sim:log_object")
            elif event.key == pygame.K_4:
                self._sim_action("sim:log_decision")
            return
        if event.type == pygame.MOUSEWHEEL:
            if self._canvas_rect().collidepoint(self.mouse_logical):
                self._sim_action("sim:zoom_in" if event.y > 0 else "sim:zoom_out")
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button in self._simulation_buttons():
                if button.hit(event.pos):
                    self._sim_action(button.action)
                    return
            if self._canvas_rect().collidepoint(event.pos) and self.universe is not None:
                hit = self.renderer.object_hit(
                    self.universe,
                    self._canvas_rect(),
                    event.pos,
                )
                if hit is not None:
                    self.selected_sim_type, self.selected_sim_id = hit
                else:
                    self.selected_sim_type = None
                    self.selected_sim_id = None

    def _pan_key(self, key: int) -> None:
        if self.universe is None:
            return
        amount = 1.0
        if key == pygame.K_LEFT:
            self.universe.view.pan_x -= amount
        elif key == pygame.K_RIGHT:
            self.universe.view.pan_x += amount
        elif key == pygame.K_UP:
            self.universe.view.pan_z -= amount
        elif key == pygame.K_DOWN:
            self.universe.view.pan_z += amount

    def _sim_action(self, action: str) -> None:
        if self.universe is None:
            return
        if action == "sim:menu":
            self._leave_simulation()
            return
        if action == "sim:toggle":
            state = self.universe.state
            if state == "running":
                self.universe.execute("pause")
            elif state == "paused":
                self.universe.execute("resume")
            elif state in ("stopped", "finished"):
                self.universe.execute("restart")
            else:
                self.universe.execute("start")
            return
        if action == "sim:start":
            self.universe.execute("start")
            return
        if action == "sim:pause":
            self.universe.execute("pause")
            return
        if action == "sim:resume":
            self.universe.execute("resume")
            return
        if action == "sim:step":
            if self.universe.state in ("stopped", "finished"):
                self.universe.execute("restart", autostart=False)
            self.universe.execute("step")
            return
        if action == "sim:stop":
            self.universe.execute("stop")
            return
        if action == "sim:restart":
            self.universe.execute("restart")
            self.sim_accumulator = 0.0
            return
        if action == "sim:yaw_left":
            self.universe.execute("rotate", delta=-15)
            return
        if action == "sim:yaw_right":
            self.universe.execute("rotate", delta=15)
            return
        if action == "sim:zoom_in":
            self.universe.execute("zoom", factor=1.18)
            return
        if action == "sim:zoom_out":
            self.universe.execute("zoom", factor=0.85)
            return
        if action == "sim:speed_up":
            self.sim_speed = min(60.0, self.sim_speed + 1.0)
            return
        if action == "sim:speed_down":
            self.sim_speed = max(0.5, self.sim_speed - 1.0)
            return
        if action == "sim:save_bot":
            if self.sim_bot is None:
                return
            try:
                self.bot_store.save(self.sim_bot)
                self._notify(f"Бот сохранён: {self.sim_bot.full_name}")
            except OSError as exc:  # pragma: no cover - UI guard
                self._notify(f"Не удалось сохранить бота: {exc}", 7.0)
            return
        if action == "sim:log_world":
            self.log_windows["world"].visible = not self.log_windows["world"].visible
            return
        if action == "sim:log_bot":
            self.log_windows["bot"].visible = not self.log_windows["bot"].visible
            return
        if action == "sim:log_object":
            self.log_windows["object"].visible = not self.log_windows["object"].visible
            return
        if action == "sim:log_decision":
            self.log_windows["decision"].visible = not self.log_windows["decision"].visible
            return

    def _leave_simulation(self) -> None:
        if self.universe is not None:
            try:
                self.universe.execute("stop")
            except Exception:
                pass
        self.screen = "menu"
        self._fill_menu_inputs()
        self.modal.close()
        self.focus_input = None

    # -------------------------------------------------------------------- draw
    def _draw(self) -> None:
        mouse = self.mouse_logical
        self.surface.fill(BACKGROUND)
        if self.screen == "menu":
            self._draw_menu(mouse)
        elif self.screen == "constructor":
            self._draw_constructor(mouse)
        else:
            self._draw_simulation(mouse)
        self.modal.draw(self.surface, self.fonts, mouse)
        self._draw_message(self.surface)

    def _draw_panel(
        self,
        rect: pygame.Rect,
        title: Optional[str] = None,
    ) -> None:
        pygame.draw.rect(self.surface, PANEL, rect, border_radius=8)
        pygame.draw.rect(self.surface, BORDER, rect, 1, border_radius=8)
        if title:
            rendered = self.fonts.h2.render(title, True, TEXT)
            self.surface.blit(rendered, (rect.x + 20, rect.y + 16))

    def _draw_menu(self, mouse: Tuple[int, int]) -> None:
        self._draw_text(
            self.surface,
            "AGI Universe",
            (60, 20),
            self.fonts.title,
            WHITE,
        )
        self._draw_text(
            self.surface,
            "виртуальная среда тренировки, тестирования и демонстрации",
            (60, 58),
            self.fonts.small,
            MUTED,
        )
        left = pygame.Rect(30, 96, 640, 682)
        right = pygame.Rect(690, 96, 640, 682)
        self._draw_panel(left)
        self._draw_panel(right)

        self._draw_text(self.surface, "Режим", (60, 118), self.fonts.h3, TEXT)
        self._draw_text(self.surface, "Бот", (60, 196), self.fonts.h3, TEXT)
        self._draw_text(self.surface, "Задача", (60, 314), self.fonts.h3, TEXT)
        self._draw_text(self.surface, "Условия прохождения", (60, 388), self.fonts.h3, TEXT)
        self._draw_text(self.surface, "Шагов", (60, 412), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Еды", (250, 412), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Живых", (440, 412), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Выжить шагов", (60, 482), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Обойти %", (190, 482), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Сценарий", (60, 560), self.fonts.h3, TEXT)
        self._draw_text(self.surface, "Логика", (60, 688), self.fonts.h3, TEXT)

        for widget in self.menu_inputs.values():
            widget.draw(self.surface, self.fonts, widget is self.focus_input, mouse)

        self._draw_text(
            self.surface,
            f"{MODE_LABELS.get(self.mode, self.mode)} · {self.current_bot.full_name}",
            (60, 264),
            self.fonts.body,
            BOT_COLOR if self.selected_bot_id else TEXT,
        )
        self._draw_text(
            self.surface,
            f"поколение {self.current_bot.identity.generation} · {self.current_bot.bot_id[:8]}",
            (60, 286),
            self.fonts.tiny,
            MUTED,
        )
        self._draw_text(
            self.surface,
            _fmt(self.definition.get("name") or "Без названия", 60),
            (60, 586),
            self.fonts.body,
            TEXT,
        )
        counts = self._definition_counts()
        kind_labels = dict(OBJECT_TOOLS)
        objects_line = ", ".join(
            f"{kind_labels.get(kind, kind)}: {counts.get(kind, 0)}"
            for kind in ("food", "fire", "prey", "predator")
        )
        self._draw_text(
            self.surface,
            f"{self.definition['landscape']['width']}×{self.definition['landscape']['height']} · {objects_line}",
            (60, 612),
            self.fonts.small,
            MUTED,
        )
        criteria = self.definition.get("success_criteria") or {}
        self._draw_lines(
            self.surface,
            [
                (f"Условия: {self._criteria_summary(criteria)}", MUTED),
                (f"Старт бота: ({self.definition['bot_start'].get('x', 0)}, {self.definition['bot_start'].get('z', 0)})", MUTED),
                (f"Цель: {'нет' if not self.definition.get('goal') else self.definition['goal']}", MUTED),
            ],
            (60, 714),
            self.fonts.small,
            max_width=560,
            line_height=22,
        )

        # [ru] Карточка сценария справа.
        self._draw_text(self.surface, "Сценарий", (720, 118), self.fonts.h2, TEXT)
        self._draw_text(
            self.surface,
            _fmt(self.definition.get("name") or "Без названия", 60),
            (720, 152),
            self.fonts.h3,
            WHITE,
        )
        lines = [
            (f"Режим: {MODE_LABELS.get(self.definition['mode'], self.definition['mode'])}", TEXT),
            (f"Задача: {self.definition.get('task') or 'не задана'}", TEXT),
            (
                f"Ландшафт: {self.definition['landscape'].get('width')}×"
                f"{self.definition['landscape'].get('height')}",
                TEXT,
            ),
            (f"Объекты: {objects_line}", TEXT),
            (f"Шагов: {self.definition.get('max_steps')}", TEXT),
            (f"Условия: {self._criteria_summary(criteria)}", MUTED),
            (
                f"Бот: {self.selected_bot_id and 'сохранённый' or 'новый'} · "
                f"{self.current_bot.full_name}",
                TEXT,
            ),
        ]
        self._draw_lines(self.surface, lines, (720, 190), self.fonts.body, max_width=580, line_height=25)

        self._draw_text(self.surface, "Легенда", (720, 424), self.fonts.h3, TEXT)
        legend = [
            ("Еда", OBJECT_COLORS["food"]),
            ("Костёр", OBJECT_COLORS["fire"]),
            ("Добыча", OBJECT_COLORS["prey"]),
            ("Хищник", OBJECT_COLORS["predator"]),
            ("Бот", BOT_COLOR),
            ("Цель", GOAL_COLOR),
        ]
        for index, (label, color) in enumerate(legend):
            x = 720 + (index % 3) * 185
            y = 458 + (index // 3) * 32
            pygame.draw.circle(self.surface, color, (x + 8, y + 9), 7)
            pygame.draw.circle(self.surface, (0, 0, 0), (x + 8, y + 9), 7, 1)
            self._draw_text(self.surface, label, (x + 22, y), self.fonts.small, TEXT)

        self._draw_text(
            self.surface,
            "Сценарий можно создать случайно или расставить объекты вручную в конструкторе.",
            (720, 570),
            self.fonts.small,
            MUTED,
        )
        self._draw_text(
            self.surface,
            "Для запуска нужен бот: новый или сохранённый.",
            (720, 596),
            self.fonts.small,
            MUTED,
        )

        for button in self._menu_buttons():
            button.draw(self.surface, self.fonts, mouse)

    def _draw_constructor(self, mouse: Tuple[int, int]) -> None:
        self._draw_text(self.surface, "Конструктор сценария", (30, 18), self.fonts.title, WHITE)
        self._draw_text(
            self.surface,
            "Кисть рельефа, объекты, старт бота и цель. Правый клик удаляет объект.",
            (30, 56),
            self.fonts.small,
            MUTED,
        )
        canvas = pygame.Rect(30, 86, 900, 710)
        pygame.draw.rect(self.surface, PANEL, canvas, border_radius=8)
        self.renderer.draw_editor(
            self.surface,
            canvas,
            self.editor_landscape,
            self.editor_objects,
            self.editor_bot_start,
            self.editor_goal,
            hover_cell=self.editor_hover,
            selected_object_id=self.constructor_selected_object,
        )
        pygame.draw.rect(self.surface, BORDER, canvas, 1, border_radius=8)

        panel = pygame.Rect(950, 86, 380, 766)
        self._draw_panel(panel)
        self._draw_text(self.surface, "Параметры", (962, 98), self.fonts.h3, TEXT)
        self._draw_text(self.surface, "Название сценария", (962, 124), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Ширина / высота", (962, 188), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Задача", (962, 244), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Условия: шагов / еды / живых", (962, 304), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Выжить шагов", (962, 360), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Обойти %", (1072, 360), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Объекты на сцене", (962, 420), self.fonts.h3, TEXT)
        self._draw_text(self.surface, "Еда", (962, 452), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Костёр", (1118, 452), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Добыча", (962, 488), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Хищник", (1118, 488), self.fonts.small, MUTED)
        self._draw_text(self.surface, "Инструменты", (962, 610), self.fonts.h3, TEXT)
        self._draw_text(
            self.surface,
            "Выбран: " + self._tool_label(),
            (962, 786),
            self.fonts.tiny,
            MUTED,
        )
        self._draw_text(
            self.surface,
            "При сохранении откроется окно названия сценария",
            (664, 822),
            self.fonts.tiny,
            MUTED,
        )

        for widget in self.constructor_inputs.values():
            widget.draw(self.surface, self.fonts, widget is self.focus_input, mouse)
        for button in self._constructor_buttons():
            button.draw(self.surface, self.fonts, mouse)

    def _tool_label(self) -> str:
        if self.editor_tool.startswith("terrain:"):
            terrain = self.editor_tool.split(":", 1)[1]
            return dict(TERRAIN_TOOLS).get(terrain, terrain)
        if self.editor_tool.startswith("object:"):
            kind = self.editor_tool.split(":", 1)[1]
            return dict(OBJECT_TOOLS).get(kind, kind)
        return {"bot": "старт бота", "goal": "цель", "erase": "удаление"}.get(self.editor_tool, self.editor_tool)

    # --------------------------------------------------------------- simulation
    def _canvas_rect(self) -> pygame.Rect:
        return pygame.Rect(8, 64, WINDOW_SIZE[0] - 286, WINDOW_SIZE[1] - 64 - 42)

    def _right_panel_rect(self) -> pygame.Rect:
        return pygame.Rect(WINDOW_SIZE[0] - 270, 64, 262, WINDOW_SIZE[1] - 64 - 42)

    def _draw_simulation(self, mouse: Tuple[int, int]) -> None:
        if self.universe is None:
            return
        top = pygame.Rect(0, 0, WINDOW_SIZE[0], 58)
        bottom = pygame.Rect(0, WINDOW_SIZE[1] - 42, WINDOW_SIZE[0], 42)
        pygame.draw.rect(self.surface, PANEL, top)
        pygame.draw.rect(self.surface, PANEL, bottom)
        pygame.draw.line(self.surface, BORDER, (0, 58), (WINDOW_SIZE[0], 58), 1)
        pygame.draw.line(
            self.surface,
            BORDER,
            (0, WINDOW_SIZE[1] - 42),
            (WINDOW_SIZE[0], WINDOW_SIZE[1] - 42),
            1,
        )
        for button in self._simulation_buttons():
            button.draw(self.surface, self.fonts, mouse)
        self._draw_text(
            self.surface,
            f"скорость ×{self.sim_speed:.1f}",
            (1160, 22),
            self.fonts.small,
            MUTED,
        )

        canvas = self._canvas_rect()
        clip = self.surface.get_clip()
        self.surface.set_clip(canvas)
        self.renderer.draw_scene(
            self.surface,
            self.universe,
            canvas,
            selected_id=self.selected_sim_id,
        )
        self.surface.set_clip(clip)
        pygame.draw.rect(self.surface, BORDER, canvas, 1, border_radius=8)

        self._draw_right_panel(mouse)
        self._draw_simulation_status()

        for key, window in self.log_windows.items():
            entries = self._log_entries(key)
            window.draw(self.surface, self.fonts, entries)

    def _bot_source_labels(self) -> Dict[str, str]:
        labels: Dict[str, str] = {}
        if self.universe is None:
            return labels
        for bot in getattr(self.universe, "bots", []):
            bot_id = str(getattr(bot, "bot_id", "") or "")
            if not bot_id:
                continue
            role = "соплеменник" if str(getattr(bot, "role", "")) == "kin" else "бот"
            name = str(getattr(bot, "full_name", "") or "").strip()
            labels[bot_id] = f"{role} {name}" if name else f"{role} {bot_id[:8]}"
        return labels

    def _log_entries(self, key: str) -> List[Dict[str, Any]]:
        if self.universe is None:
            return []
        if key == "world":
            return self.universe.logs_view(scope="world", limit=200)
        if key == "decision":
            labels = self._bot_source_labels()
            entries: List[Dict[str, Any]] = []
            for entry in self.universe.logs_view(scope="decision", limit=200):
                item = dict(entry)
                label = labels.get(str(entry.get("source", "")))
                if label:
                    item["source_label"] = label
                entries.append(item)
            return entries
        if key == "bot":
            # [ru] Показываем логи всех ботов (игрока и соплеменников), чтобы
            #      было видно реакцию второго бота на помощь.
            # [en] Show logs of all bots (player and kinsmen) so the second
            #      bot's reaction to help is visible.
            labels = self._bot_source_labels()
            entries = []
            for entry in self.universe.logs_view(scope="bot", limit=200):
                item = dict(entry)
                label = labels.get(str(entry.get("source", "")))
                if label:
                    item["source_label"] = label
                entries.append(item)
            return entries
        obj = self.universe.object_by_id(self.selected_sim_id or "")
        if obj is not None:
            return self.universe.object_logs(obj.object_id, limit=200)
        return [
            {
                "step": self.universe.step_index,
                "scope": "object",
                "event": "Выберите объект на сцене, чтобы увидеть его лог.",
                "data": {},
            }
        ]

    def _selected_entity_lines(self) -> List[Tuple[str, Any]]:
        if self.universe is None:
            return []
        if self.selected_sim_type == "object":
            obj = self.universe.object_by_id(self.selected_sim_id or "")
            if obj is not None:
                lines = [
                    (f"{obj.name or obj.kind}", TEXT),
                    (f"Тип: {obj.kind}", MUTED),
                    (f"Позиция: ({obj.x:.1f}, {obj.z:.1f})", MUTED),
                    (f"Радиус: {obj.radius:.2f} · активен: {obj.active}", MUTED),
                ]
                if obj.hp is not None:
                    lines.append((f"HP: {obj.hp}", MUTED))
                if obj.metadata:
                    lines.append(
                        (
                            "Метаданные: "
                            + ", ".join(f"{key}={value}" for key, value in obj.metadata.items()),
                            MUTED,
                        )
                    )
                lines.append((f"ID: {obj.object_id}", MUTED))
                return lines
        if self.selected_sim_type == "bot" and self.sim_bot is not None:
            bot = self.sim_bot
            return [
                (bot.full_name, TEXT),
                (f"Поколение: {bot.identity.generation}", MUTED),
                (f"Здоровье: {bot.health:.0f}/{bot.max_hp}", MUTED),
                (f"Еда: запас {bot.food_reserve}", MUTED),
                (f"Фрукты: {bot.fruits} · Мясо: {bot.meat} · Съедено: {bot.food_eaten}", MUTED),
                (f"Шагов бота: {bot.step_index}", MUTED),
                (f"Genome: {bot.genome.genome_id[:12]}", MUTED),
                (f"ID: {bot.bot_id}", MUTED),
            ]
        return [("Кликните объект или бота на сцене.", MUTED)]

    def _sim_task_lines(self) -> List[Tuple[str, bool]]:
        """[ru] Строки прогресса отмеченных задач для панели симуляции.
        [en] Progress lines for the checked tasks shown in the simulation panel."""
        if self.universe is None:
            return []
        criteria = self.universe.config.success_criteria or {}
        metrics = self.universe.metrics()
        lines: List[Tuple[str, bool]] = []
        if criteria.get("min_food_collected"):
            need = int(criteria["min_food_collected"])
            got = int(metrics.get("food_collected", 0))
            lines.append((f"еда ≥ {need}: {got}", got >= need))
        if criteria.get("collect_all_food"):
            total = int(metrics.get("initial_food", 0)) + int(metrics.get("initial_prey", 0))
            remain = int(metrics.get("food", 0)) + int(metrics.get("prey", 0))
            label = "вся пища" if int(metrics.get("initial_prey", 0)) > 0 else "вся еда"
            lines.append(
                (f"{label}: {max(0, total - remain)}/{total}", total > 0 and remain == 0)
            )
        if criteria.get("min_prey_caught"):
            need = int(criteria["min_prey_caught"])
            got = int(metrics.get("prey_caught", 0))
            lines.append((f"добыча ≥ {need}: {got}", got >= need))
        if criteria.get("min_health"):
            threshold = float(criteria["min_health"])
            healths = [
                float(getattr(bot, "health", 0.0))
                for bot in self.universe.bots
                if getattr(bot, "alive", False)
            ]
            lowest = min(healths) if healths else 0.0
            lines.append(
                (f"здоровье ≥ {threshold:g}: {lowest:.0f}", bool(healths) and lowest >= threshold)
            )
        if criteria.get("escape_predator"):
            adjacent = bool(metrics.get("predator_adjacent"))
            alive = int(metrics.get("alive", 0))
            gap = metrics.get("predator_distance")
            if adjacent:
                text = "от хищника: подпустил в соседнюю клетку"
            elif gap is None:
                text = "от хищника: нет"
            else:
                text = f"от хищника: {gap:.0f} кл."
            lines.append((text, not adjacent and alive > 0))
        if criteria.get("min_explored_percent"):
            need = float(criteria["min_explored_percent"])
            got = float(metrics.get("explored_percent", 0.0))
            lines.append((f"карта ≥ {need:g}%: {got:.0f}%", got >= need))
        if criteria.get("min_alive"):
            need = int(criteria["min_alive"])
            alive = int(metrics.get("alive", 0))
            lines.append((f"живых ≥ {need}: {alive}", alive >= need))
        if criteria.get("survive_steps"):
            need = int(criteria["survive_steps"])
            step = int(metrics.get("step", 0))
            alive = int(metrics.get("alive", 0))
            lines.append((f"выжить {need}: {step}", step >= need and alive > 0))
        if criteria.get("reach_goal") and self.universe.goal is not None:
            if metrics.get("goal_reached"):
                lines.append(("цель: достигнута", True))
            else:
                distance = metrics.get("goal_distance")
                if distance is None:
                    lines.append(("цель: недостижима", False))
                else:
                    lines.append((f"цель: {distance:.0f} кл.", False))
        return lines

    def _draw_right_panel(self, mouse: Tuple[int, int]) -> None:
        if self.universe is None:
            return
        panel = self._right_panel_rect()
        self._draw_panel(panel)
        x = panel.x + 14
        y = panel.y + 14
        self._draw_text(self.surface, "Сценарий", (x, y), self.fonts.h2, TEXT)
        y += 30
        self._draw_text(self.surface, _fmt(self.universe.config.scenario, 28), (x, y), self.fonts.h3, WHITE)
        y += 26
        state = self.universe.state
        state_color = SUCCESS if state == "running" else (WARNING if state == "paused" else MUTED)
        self._draw_text(self.surface, f"Состояние: {state}", (x, y), self.fonts.small, state_color)
        y += 22
        self._draw_text(
            self.surface,
            f"Режим: {MODE_LABELS.get(self.universe.config.mode, self.universe.config.mode)}",
            (x, y),
            self.fonts.small,
            MUTED,
        )
        y += 22
        self._draw_text(
            self.surface,
            f"Шаг: {self.universe.step_index} / {self.universe.config.max_steps}",
            (x, y),
            self.fonts.small,
            MUTED,
        )
        y += 22
        self._draw_text(
            self.surface,
            f"Живых: {sum(1 for bot in self.universe.bots if getattr(bot, 'alive', False))} · "
            f"фрукты: {self.universe.metrics().get('fruits', 0)} · "
            f"мясо: {self.universe.metrics().get('meat', 0)}",
            (x, y),
            self.fonts.small,
            MUTED,
        )
        y += 26
        task_lines = self._sim_task_lines()
        if task_lines:
            self._draw_text(self.surface, "Задачи", (x, y), self.fonts.h3, TEXT)
            y += 21
            for text, done in task_lines:
                self._draw_text(
                    self.surface,
                    text,
                    (x, y),
                    self.fonts.tiny,
                    SUCCESS if done else MUTED,
                )
                y += 17
            y += 8
        if self.universe.config.task:
            self._draw_text(self.surface, "Задача", (x, y), self.fonts.h3, TEXT)
            y += 24
            for line in wrap_text(self.universe.config.task, self.fonts.small, panel.width - 28):
                self._draw_text(self.surface, line, (x, y), self.fonts.small, MUTED)
                y += 19
            y += 6
        self._draw_text(self.surface, "Выбрано", (x, y), self.fonts.h3, TEXT)
        y += 26
        for text, color in self._selected_entity_lines():
            for line in wrap_text(str(text), self.fonts.small, panel.width - 28):
                self._draw_text(self.surface, line, (x, y), self.fonts.small, color)
                y += 19
            if y > panel.bottom - 190:
                break
        y = max(y, panel.bottom - 178)
        self._draw_text(self.surface, "Управление", (x, y), self.fonts.h3, TEXT)
        y += 25
        controls = [
            "Q / E — поворот сцены",
            "колесо — приближение",
            "стрелки — панорама",
            "Пробел — старт/пауза",
            "1 / 2 / 3 — логи",
            "клик — выбрать объект",
        ]
        for text in controls:
            self._draw_text(self.surface, text, (x, y), self.fonts.tiny, MUTED)
            y += 17
        if self.universe.state == "finished":
            result = "Успешно" if self.universe.success else "Неуспешно"
            color = SUCCESS if self.universe.success else DANGER
            self._draw_text(
                self.surface,
                f"Финиш: {result} ({self.universe.finish_reason})",
                (x, panel.bottom - 46),
                self.fonts.small,
                color,
            )

    def _draw_simulation_status(self) -> None:
        if self.universe is None:
            return
        view = self.universe.view
        text = (
            f"yaw {view.yaw:.0f}° · pitch {view.pitch:.0f}° · zoom {view.zoom:.2f} · "
            f"pan ({view.pan_x:.1f}, {view.pan_z:.1f}) · объектов "
            f"{sum(1 for obj in self.universe.objects if obj.active)} · "
            f"логов {len(self.universe.logs)}"
        )
        self._draw_text(
            self.surface,
            text,
            (16, WINDOW_SIZE[1] - 30),
            self.fonts.small,
            MUTED,
        )

    # ------------------------------------------------------------------ modal
    def _modal_selected(self, item: Dict[str, Any]) -> None:
        kind = self.modal.kind
        if kind == "scenario_save_name" and item.get("modal_confirm"):
            name = str(item.get("modal_text") or "").strip()
            if not name:
                self.modal.open(
                    "scenario_save_name",
                    "Название сценария",
                    message=(
                        "Название не может быть пустым — по нему вы найдёте "
                        "сценарий в списке.\n\nEnter — сохранить, Esc — отмена."
                    ),
                    text_input=TextInput(
                        self.modal.input_rect(), max_len=80, placeholder="например: Лесная охота"
                    ),
                )
                self.focus_input = self.modal.input
                return
            self.constructor_inputs["name"].text = name
            definition = self._read_constructor_inputs()
            saved = self.scenario_store.save(definition)
            self.definition = saved
            self._fill_constructor_inputs()
            message = f"Сценарий сохранён: {saved['name']}"
            for warning in self.constructor_reconcile_warnings:
                message += f" · {warning}"
            self._notify(message, 7.0 if self.constructor_reconcile_warnings else 4.0)
            self.modal.close()
            self.focus_input = None
            return
        if kind == "constructor_tasks":
            key = str(item.get("task_key") or "")
            if key:
                self.task_states[key] = not self.task_states.get(key, False)
            self.reach_goal = bool(self.task_states.get("reach_goal"))
            if self.reach_goal and self.editor_goal is None:
                self.editor_goal = [
                    float(self.editor_bot_start.get("x", 0.0)),
                    float(self.editor_bot_start.get("z", 0.0)),
                ]
            self._open_tasks_modal()
            return
        if kind == "bot":
            bot_id = str(item.get("bot_id") or "")
            try:
                self.current_bot = self.bot_store.load(bot_id)
                self.selected_bot_id = bot_id
                self._notify(f"Выбран бот: {self.current_bot.full_name}")
            except (OSError, ValueError, KeyError) as exc:
                self._notify(f"Не удалось загрузить бота: {exc}", 7.0)
            self.modal.close()
            return
        if kind == "scenario_load":
            scenario_id = str(item.get("scenario_id") or "")
            try:
                self.definition = self.scenario_store.load(scenario_id)
                self.mode = self.definition["mode"]
                self._fill_menu_inputs()
                self._notify(f"Загружен сценарий: {self.definition['name']}")
            except (OSError, ValueError, KeyError) as exc:
                self._notify(f"Не удалось загрузить сценарий: {exc}", 7.0)
            self.modal.close()
            return
        if kind == "constructor_load":
            scenario_id = str(item.get("scenario_id") or "")
            try:
                loaded = self.scenario_store.load(scenario_id)
                self.open_constructor(loaded)
                self._notify(f"Сценарий загружен в конструктор: {loaded['name']}")
            except (OSError, ValueError, KeyError) as exc:
                self._notify(f"Не удалось загрузить сценарий: {exc}", 7.0)
            self.modal.close()
            return
        self.modal.close()


def main() -> None:
    UniverseApp().run()
