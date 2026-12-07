"""
[ru] Pygame-дашборд для визуализации состояния Сознания (MetaModel).
[en] Pygame dashboard for visualizing the state of Consciousness (MetaModel).
"""

from __future__ import annotations

import pygame
from typing import Optional, Dict, Any, List, Tuple


# ============================================================
# [ru] ЦВЕТА
# [en] COLORS
# ============================================================

COLOR_BG          = (28, 28, 36)
COLOR_PANEL       = (38, 38, 48)
COLOR_PANEL_DARK  = (28, 28, 36)
COLOR_BORDER      = (60, 60, 75)
COLOR_TEXT        = (230, 230, 230)
COLOR_TEXT_DIM    = (150, 150, 160)
COLOR_TITLE       = (255, 255, 255)
COLOR_ACCENT      = (100, 180, 255)
COLOR_GOOD        = (100, 200, 100)
COLOR_WARN        = (255, 200, 0)
COLOR_BAD         = (220, 80, 80)
COLOR_EMOTION     = (255, 120, 180)

# [ru] Цвета эмоций (совместимы с emotion_colors в других модулях)
# [en] Emotion colors (compatible with emotion_colors in other modules)
EMOTION_COLORS: Dict[str, Tuple[int, int, int]] = {
    "joy":          (255, 215, 0),
    "sadness":      (65, 105, 225),
    "anger":        (255, 0, 0),
    "fear":         (139, 0, 139),
    "surprise":     (255, 165, 0),
    "trust":        (0, 206, 209),
    "anticipation": (255, 105, 180),
    "empathy":      (152, 251, 152),
    "interest":     (100, 200, 255),
    "boredom":      (128, 128, 128),
    "love":         (255, 20, 147),
    "resentment":   (139, 0, 0),
    "hatred":       (0, 0, 0),
    "disgust":      (34, 139, 34),
    "neutral":      (150, 150, 150),
}


# ============================================================
# [ru] ДАШБОРД
# [en] DASHBOARD
# ============================================================

class ConsciousnessDashboard:
    """
    [ru] Дашборд Сознания.

    Рисует панель шириной 420 px поверх Pygame-окна.
    Вызывается из основного цикла рисования (например, из World.draw()).

    Пример использования:
        dashboard = ConsciousnessDashboard(x_offset=1200, width=420)
        # в цикле:
        dashboard.draw(screen, bot.meta_model)

    [en] Consciousness Dashboard.

    Draws a panel 420 px wide on top of the Pygame window.
    Called from the main draw loop (e.g., from World.draw()).

    Usage example:
        dashboard = ConsciousnessDashboard(x_offset=1200, width=420)
        # in the loop:
        dashboard.draw(screen, bot.meta_model)
    """

    def __init__(self, x_offset: int = 1200, width: int = 420,
                 height: int = 900, font_size: int = 16):
        self.x_offset = x_offset
        self.width = width
        self.height = height
        self.font_size = font_size

        # [ru] Шрифты (инициализируются в _ensure_fonts)
        # [en] Fonts (initialized in _ensure_fonts)
        self.font: Optional[pygame.font.Font] = None
        self.small_font: Optional[pygame.font.Font] = None
        self.tiny_font: Optional[pygame.font.Font] = None
        self.title_font: Optional[pygame.font.Font] = None

        # [ru] Кэш состояний для истории (спарклайны)
        # [en] State history cache (sparklines)
        self.history: List[Dict[str, Any]] = []
        self.max_history = 120

    # ------------------------------------------------------------
    # [ru] ИНИЦИАЛИЗАЦИЯ ШРИФТОВ
    # [en] FONT INITIALIZATION
    # ------------------------------------------------------------
    def _ensure_fonts(self) -> None:
        if self.font is None:
            self.font = pygame.font.Font(None, self.font_size)
            self.small_font = pygame.font.Font(None, max(12, self.font_size - 3))
            self.tiny_font = pygame.font.Font(None, max(10, self.font_size - 5))
            self.title_font = pygame.font.Font(None, self.font_size + 6)

    # ------------------------------------------------------------
    # [ru] ОСНОВНОЙ МЕТОД РИСОВАНИЯ
    # [en] MAIN DRAW METHOD
    # ------------------------------------------------------------
    def draw(self, screen: pygame.Surface, meta_model) -> None:
        """
        [ru] Рисует дашборд сознания.
        Args:
            screen: Pygame Surface
            meta_model: объект MetaModel (или None)
        [en] Draws the consciousness dashboard.
        """
        self._ensure_fonts()

        # [ru] Фон панели
        # [en] Panel background
        panel_rect = pygame.Rect(self.x_offset, 0, self.width, self.height)
        pygame.draw.rect(screen, COLOR_PANEL, panel_rect)
        pygame.draw.line(screen, COLOR_BORDER,
                         (self.x_offset, 0), (self.x_offset, self.height), 2)

        # [ru] Заголовок
        # [en] Title
        title = self.title_font.render("СОЗНАНИЕ", True, COLOR_TITLE)
        screen.blit(title, (self.x_offset + 12, 10))
        subtitle = self.tiny_font.render("Meta-Model of Consciousness", True, COLOR_TEXT_DIM)
        screen.blit(subtitle, (self.x_offset + 12, 32))

        if meta_model is None:
            self._draw_placeholder(screen)
            return

        # [ru] Получаем состояние
        # [en] Get state
        state = meta_model.get_state()

        # [ru] Сохраняем в историю
        # [en] Save to history
        self.history.append({
            "self_esteem": state.get("self_esteem", 0.5),
            "intensity": state.get("emotion", {}).get("intensity", 0.0),
            "valence": state.get("emotion", {}).get("valence", 0.0),
        })
        if len(self.history) > self.max_history:
            self.history.pop(0)

        # [ru] Блоки
        # [en] Blocks
        y = 60
        y = self._draw_emotion_block(screen, state, y)
        y = self._draw_self_esteem_block(screen, state, y)
        y = self._draw_goals_block(screen, state, y)
        y = self._draw_world_block(screen, state, y)
        y = self._draw_social_block(screen, state, y)
        y = self._draw_experience_block(screen, state, y)
        self._draw_sparkline(screen, y)

    def _draw_placeholder(self, screen: pygame.Surface) -> None:
        text = self.small_font.render("MetaModel не инициализирован", True, COLOR_TEXT_DIM)
        screen.blit(text, (self.x_offset + 12, 80))

    # ------------------------------------------------------------
    # [ru] БЛОК: ЭМОЦИЯ
    # [en] BLOCK: EMOTION
    # ------------------------------------------------------------
    def _draw_emotion_block(self, screen, state, y: int) -> int:
        emotion = state.get("emotion", {})
        etype = emotion.get("type", "neutral")
        intensity = float(emotion.get("intensity", 0.0))
        valence = float(emotion.get("valence", 0.0))

        color = EMOTION_COLORS.get(etype, EMOTION_COLORS["neutral"])

        # [ru] Заголовок блока
        # [en] Block header
        self._draw_section_header(screen, "ЭМОЦИЯ", y)
        y += 22

        # [ru] Название эмоции
        # [en] Emotion name
        name = self.font.render(etype.upper(), True, color)
        screen.blit(name, (self.x_offset + 14, y))

        # [ru] Интенсивность (полоска)
        # [en] Intensity (bar)
        y += 24
        self._draw_bar(screen, self.x_offset + 14, y, 260, 12, intensity, color,
                       label=f"инт. {intensity:.2f}")

        # [ru] Валентность (полоска от -1 до 1)
        # [en] Valence (bar from -1 to 1)
        y += 22
        val_color = COLOR_GOOD if valence >= 0 else COLOR_BAD
        self._draw_bipolar_bar(screen, self.x_offset + 14, y, 260, 10, valence,
                               color=val_color, label=f"вал. {valence:+.2f}")

        # [ru] Фокус внимания
        # [en] Attention focus
        y += 22
        focus = state.get("attention_focus", "—")
        self._draw_text(screen, f"фокус: {focus}", self.x_offset + 14, y,
                        color=COLOR_ACCENT, small=True)

        return y + 26

    # ------------------------------------------------------------
    # [ru] БЛОК: САМООЦЕНКА
    # [en] BLOCK: SELF-ESTEEM
    # ------------------------------------------------------------
    def _draw_self_esteem_block(self, screen, state, y: int) -> int:
        self._draw_section_header(screen, "САМООЦЕНКА", y)
        y += 22

        esteem = float(state.get("self_esteem", 0.5))
        color = COLOR_GOOD if esteem > 0.6 else (COLOR_WARN if esteem > 0.35 else COLOR_BAD)

        self._draw_bar(screen, self.x_offset + 14, y, 260, 12, esteem, color,
                       label=f"{esteem:.2f}")
        return y + 28

    # ------------------------------------------------------------
    # [ru] БЛОК: ЦЕЛИ
    # [en] BLOCK: GOALS
    # ------------------------------------------------------------
    def _draw_goals_block(self, screen, state, y: int) -> int:
        goals = state.get("goals", [])
        self._draw_section_header(screen, f"ЦЕЛИ ({len(goals)})", y)
        y += 22

        if not goals:
            self._draw_text(screen, "нет активных целей", self.x_offset + 14, y,
                            color=COLOR_TEXT_DIM, tiny=True)
            return y + 22

        # [ru] Показываем топ-4 целей
        # [en] Show top-4 goals
        for goal in goals[:4]:
            name = goal.get("goal", "?")[:32]
            priority = float(goal.get("priority", 0.0))
            source = goal.get("source", "")

            # [ru] Цвет по источнику
            # [en] Color by source
            src_color = COLOR_ACCENT if source == "principle" else COLOR_TEXT_DIM

            # [ru] Маркер приоритета
            # [en] Priority marker
            marker = "★" if priority >= 0.8 else ("•" if priority >= 0.5 else "·")
            self._draw_text(screen, f"{marker} {name}", self.x_offset + 14, y,
                            color=COLOR_TEXT, small=True)
            self._draw_text(screen, f"{priority:.1f}", self.x_offset + 300, y,
                            color=src_color, tiny=True)
            y += 18

        return y + 12

    # ------------------------------------------------------------
    # [ru] БЛОК: МИР
    # [en] BLOCK: WORLD
    # ------------------------------------------------------------
    def _draw_world_block(self, screen, state, y: int) -> int:
        world = state.get("world", {})
        self._draw_section_header(screen, "МИР", y)
        y += 22

        objects = world.get("objects", 0)
        dangerous = world.get("dangerous", 0)
        laws = world.get("laws", 0)
        rules = world.get("causal_rules", 0)

        self._draw_text(screen, f"объектов: {objects}", self.x_offset + 14, y,
                        color=COLOR_TEXT, small=True)
        self._draw_text(screen, f"опасных: {dangerous}", self.x_offset + 160, y,
                        color=COLOR_BAD if dangerous > 0 else COLOR_TEXT_DIM, small=True)
        y += 18
        self._draw_text(screen, f"законов: {laws}", self.x_offset + 14, y,
                        color=COLOR_TEXT_DIM, small=True)
        self._draw_text(screen, f"правил: {rules}", self.x_offset + 160, y,
                        color=COLOR_TEXT_DIM, small=True)
        return y + 24

    # ------------------------------------------------------------
    # [ru] БЛОК: СОЦИУМ
    # [en] BLOCK: SOCIETY
    # ------------------------------------------------------------
    def _draw_social_block(self, screen, state, y: int) -> int:
        social = state.get("social", {})
        self._draw_section_header(screen, "СОЦИУМ", y)
        y += 22

        agents = social.get("agents", 0)
        allies = social.get("allies", 0)
        threats = social.get("threats", 0)
        norms = social.get("norms", 0)

        self._draw_text(screen, f"агентов: {agents}", self.x_offset + 14, y,
                        color=COLOR_TEXT, small=True)
        self._draw_text(screen, f"своих: {allies}", self.x_offset + 160, y,
                        color=COLOR_GOOD, small=True)
        y += 18
        self._draw_text(screen, f"чужих: {threats}", self.x_offset + 14, y,
                        color=COLOR_BAD if threats > 0 else COLOR_TEXT_DIM, small=True)
        self._draw_text(screen, f"норм: {norms}", self.x_offset + 160, y,
                        color=COLOR_TEXT_DIM, small=True)
        return y + 24

    # ------------------------------------------------------------
    # [ru] БЛОК: ОПЫТ
    # [en] BLOCK: EXPERIENCE
    # ------------------------------------------------------------
    def _draw_experience_block(self, screen, state, y: int) -> int:
        experiences = state.get("experiences", 0)
        pattern = state.get("dominant_pattern")
        self._draw_section_header(screen, "ОПЫТ", y)
        y += 22

        self._draw_text(screen, f"записей: {experiences}", self.x_offset + 14, y,
                        color=COLOR_TEXT, small=True)
        y += 18

        if pattern:
            e = pattern.get("emotion", "?")
            cnt = pattern.get("count", 0)
            avg = pattern.get("avg_intensity", 0.0)
            color = EMOTION_COLORS.get(e, EMOTION_COLORS["neutral"])
            self._draw_text(screen, f"доминирующий паттерн: {e}", self.x_offset + 14, y,
                            color=color, tiny=True)
            y += 16
            self._draw_text(screen, f"  частота={cnt}  ср.инт.={avg:.2f}",
                            self.x_offset + 14, y, color=COLOR_TEXT_DIM, tiny=True)
            y += 16
        return y + 10

    # ------------------------------------------------------------
    # [ru] СПАРКЛАЙН
    # [en] SPARKLINE
    # ------------------------------------------------------------
    def _draw_sparkline(self, screen, y: int) -> None:
        if len(self.history) < 2:
            return

        self._draw_section_header(screen, "ДИНАМИКА", y)
        y += 22

        w = 260
        h = 40
        x0 = self.x_offset + 14

        # [ru] Фон
        # [en] Background
        pygame.draw.rect(screen, COLOR_PANEL_DARK, (x0, y, w, h))
        pygame.draw.rect(screen, COLOR_BORDER, (x0, y, w, h), 1)

        n = len(self.history)
        step = max(1, n // w)

        # [ru] Самооценка (зелёная)
        # [en] Self-esteem (green)
        pts_esteem = []
        # [ru] Интенсивность эмоции (розовая)
        # [en] Emotion intensity (pink)
        pts_intensity = []

        for i, hrec in enumerate(self.history):
            px = x0 + int(i / max(1, n - 1) * (w - 1))
            py_est = y + h - int(hrec["self_esteem"] * h)
            py_int = y + h - int(hrec["intensity"] * h)
            pts_esteem.append((px, py_est))
            pts_intensity.append((px, py_int))

        if len(pts_esteem) >= 2:
            pygame.draw.lines(screen, COLOR_GOOD, False, pts_esteem, 2)
        if len(pts_intensity) >= 2:
            pygame.draw.lines(screen, COLOR_EMOTION, False, pts_intensity, 2)

        # [ru] Легенда
        # [en] Legend
        y += h + 6
        self._draw_text(screen, "— самооценка", x0, y, color=COLOR_GOOD, tiny=True)
        self._draw_text(screen, "— интенсивность эмоции", x0 + 110, y,
                        color=COLOR_EMOTION, tiny=True)

    # ------------------------------------------------------------
    # [ru] УТИЛИТЫ РИСОВАНИЯ
    # [en] DRAW UTILITIES
    # ------------------------------------------------------------
    def _draw_section_header(self, screen, text: str, y: int) -> None:
        label = self.small_font.render(text, True, COLOR_ACCENT)
        screen.blit(label, (self.x_offset + 12, y))
        pygame.draw.line(screen, COLOR_BORDER,
                         (self.x_offset + 12, y + 18),
                         (self.x_offset + self.width - 12, y + 18), 1)

    def _draw_text(self, screen, text: str, x: int, y: int,
                   color=COLOR_TEXT, small=False, tiny=False) -> None:
        font = self.tiny_font if tiny else (self.small_font if small else self.font)
        surf = font.render(str(text), True, color)
        screen.blit(surf, (x, y))

    def _draw_bar(self, screen, x: int, y: int, w: int, h: int,
                  value: float, color, label: str = "") -> None:
        value = max(0.0, min(1.0, value))
        pygame.draw.rect(screen, COLOR_PANEL_DARK, (x, y, w, h))
        fill_w = int(w * value)
        if fill_w > 0:
            pygame.draw.rect(screen, color, (x, y, fill_w, h))
        pygame.draw.rect(screen, COLOR_BORDER, (x, y, w, h), 1)
        if label:
            self._draw_text(screen, label, x + w + 8, y - 2,
                            color=COLOR_TEXT_DIM, tiny=True)

    def _draw_bipolar_bar(self, screen, x: int, y: int, w: int, h: int,
                          value: float, color, label: str = "") -> None:
        """[ru] Полоска от -1 до 1. [en] Bar from -1 to 1."""
        value = max(-1.0, min(1.0, value))
        pygame.draw.rect(screen, COLOR_PANEL_DARK, (x, y, w, h))
        mid = x + w // 2
        # [ru] Заливка от центра
        # [en] Fill from center
        fill_w = int(abs(value) * (w // 2))
        if value >= 0:
            pygame.draw.rect(screen, color, (mid, y, fill_w, h))
        else:
            pygame.draw.rect(screen, color, (mid - fill_w, y, fill_w, h))
        # [ru] Центральная линия
        # [en] Center line
        pygame.draw.line(screen, COLOR_BORDER, (mid, y), (mid, y + h), 1)
        pygame.draw.rect(screen, COLOR_BORDER, (x, y, w, h), 1)
        if label:
            self._draw_text(screen, label, x + w + 8, y - 2,
                            color=COLOR_TEXT_DIM, tiny=True)