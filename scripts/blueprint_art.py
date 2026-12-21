#!/usr/bin/env python3
"""
[ru] Эскизная отрисовка агрегатов из примитивных узлов графа знаний.

Модуль рисует не граф-«пружину», а узнаваемый технический эскиз компоновки:
фюзеляж, крыло, винтомоторную группу, шасси, орган управления, силы и потоки.
Недостающие ключевые элементы показываются пунктирными «заглушками», чтобы
сразу было видно, почему кандидат получает низкое соответствие задаче.

[en] Blueprint-style sketches for candidate aggregates built from primitive
knowledge-graph nodes. Missing key components are drawn as dashed ghosts.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import matplotlib.pyplot as plt
from matplotlib.path import Path as MplPath
from matplotlib.patches import (
    Arc,
    Circle,
    Ellipse,
    FancyArrowPatch,
    FancyBboxPatch,
    PathPatch,
    Polygon,
    Rectangle,
)

BG = "#071d33"
PANEL = "#0b2945"
PANEL2 = "#10395e"
GRID = "#16456b"
GRID_SOFT = "#103857"
LINE = "#d4ebff"
MUTED = "#8fb3d9"
ACCENT = "#4fc3f7"
GOLD = "#ffd166"
GOOD = "#72e08a"
WARN = "#ffb86c"
BAD = "#ff7b72"
PURPLE = "#c5a3ff"
ORANGE = "#ff9f6e"
TEAL = "#5fe0d0"
WHITE = "#f1f8ff"
BODY_FILL = "#0d3557"
METAL_FILL = "#123f66"


def _norm(text: Any) -> str:
    return " ".join(str(text or "").lower().replace("ё", "е").split())


def classify_node(name: str) -> str:
    """[ru] Категория изображения для узла графа."""
    text = _norm(name)
    if "воздушный шар" in text or "аэростат" in text or "balloon" in text:
        return "balloon"
    if "конн" in text or "лошад" in text or "horse" in text:
        return "horse_team"
    if ("паров" in text and ("двигател" in text or "машин" in text)) or "steam engine" in text:
        return "steam_engine"
    if "воздушный змей" in text or "воздушный зме" in text or "kite" in text:
        if "больш" in text or "large" in text or "огромн" in text:
            return "large_kite"
        return "kite"
    if "резин" in text or "rubber" in text:
        return "rubber_motor"
    if "двигател" in text and "внутреннего сгорания" in text:
        return "engine"
    if "электродвигател" in text:
        return "electric_motor"
    if ("воздушн" in text and ("винт" in text or "пропеллер" in text)) or "propeller" in text or ("винт" in text and "воздушн" in text):
        return "propeller"
    if "топливный бак" in text:
        return "fuel_tank"
    if text == "топливо" or text.startswith("топливо "):
        return "fuel"
    if "аккумулятор" in text:
        return "battery"
    if "вал" in text:
        return "shaft"
    if "подвижная поверхность" in text:
        return "control_surface"
    if "орган управления" in text:
        return "control"
    if "тяга управления" in text:
        return "linkage"
    if text == "тяга" or text.startswith("тяга "):
        return "thrust"
    if "ось" in text:
        return "axis"
    if "шасси" in text:
        return "chassis"
    if "кресло" in text:
        return "seat"
    if "крыло" in text:
        return "wing"
    if "фюзеляж" in text or "корпус" in text:
        return "fuselage"
    if "материал" in text:
        return "material"
    if "подъемная сила" in text or "подъёмная сила" in text:
        return "lift"
    if "поток воздуха" in text:
        return "airflow"
    if "управление движением" in text:
        return "motion_control"
    if "устойчивость" in text:
        return "stability"
    return "generic"


SHORT_LABELS = {
    "engine": "ДВС",
    "electric_motor": "электромотор",
    "propeller": "воздушный винт",
    "fuel_tank": "топливный бак",
    "fuel": "топливо",
    "battery": "аккумулятор",
    "shaft": "вал",
    "control_surface": "подвижн. поверхность",
    "control": "орган управления",
    "linkage": "тяга управления",
    "thrust": "тяга",
    "axis": "ось",
    "chassis": "шасси",
    "seat": "кресло",
    "wing": "крыло",
    "fuselage": "фюзеляж",
    "material": "материал",
    "lift": "подъёмная сила",
    "airflow": "поток воздуха",
    "motion_control": "управление движением",
    "stability": "устойчивость",
    "generic": "узел",
    "balloon": "воздушный шар",
    "horse_team": "конная упряжка",
    "steam_engine": "паровой двигатель",
    "kite": "воздушный змей",
    "large_kite": "большой змей",
    "rubber_motor": "резиномотор",
}

CHIP_COLORS = {
    "lift": TEAL,
    "thrust": ORANGE,
    "airflow": ACCENT,
    "motion_control": PURPLE,
    "stability": GOOD,
    "material": "#a5d6a7",
    "axis": MUTED,
}


def _setup_canvas(ax: plt.Axes) -> None:
    ax.set_facecolor(BG)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color(GRID)
        spine.set_linewidth(1.2)
    for x in range(10, 100, 10):
        ax.plot([x, x], [0, 100], color=GRID_SOFT, lw=0.45, alpha=0.7, zorder=0)
    for y in range(10, 100, 10):
        ax.plot([0, 100], [y, y], color=GRID_SOFT, lw=0.45, alpha=0.7, zorder=0)
    # [ru] Уголки-засечки чертёжной рамки.
    for x0, x1, y0, y1 in (
        (2, 8, 2, 2), (2, 2, 2, 8),
        (98, 92, 2, 2), (98, 98, 2, 8),
        (2, 8, 98, 98), (2, 2, 98, 92),
        (98, 92, 98, 98), (98, 98, 92, 98),
    ):
        ax.plot([x0, x1], [y0, y1], color=GRID, lw=1.0, alpha=0.9, zorder=1)


def _tag(
    ax: plt.Axes,
    x: float,
    y: float,
    text: str,
    *,
    color: str = LINE,
    edge: str = GRID,
    fontsize: float = 6.7,
    zorder: int = 8,
    alpha: float = 0.95,
    ha: str = "center",
    va: str = "center",
) -> None:
    ax.text(
        x, y, text,
        color=color, fontsize=fontsize, ha=ha, va=va, zorder=zorder,
        bbox=dict(
            boxstyle="round,pad=0.24",
            facecolor=PANEL,
            edgecolor=edge,
            linewidth=0.8,
            alpha=alpha,
        ),
    )


def _ghost_tag(ax: plt.Axes, x: float, y: float, text: str) -> None:
    ax.text(
        x, y, text,
        color=WARN, fontsize=6.6, ha="center", va="center", zorder=7,
        bbox=dict(
            boxstyle="round,pad=0.26",
            facecolor="#1b1e2b",
            edgecolor=WARN,
            linewidth=0.9,
            linestyle="--",
            alpha=0.88,
        ),
    )


# ------------------------------------------------------------------ components
def _draw_fuselage(ax: plt.Axes, *, ghost: bool = False) -> None:
    color = WARN if ghost else LINE
    ls = "--" if ghost else "-"
    alpha = 0.55 if ghost else 0.95
    body = FancyBboxPatch(
        (20, 43), 57, 14,
        boxstyle="round,pad=0.0,rounding_size=7.0",
        linewidth=1.8, edgecolor=color, facecolor="none" if ghost else BODY_FILL,
        linestyle=ls, alpha=alpha, zorder=2,
    )
    ax.add_patch(body)
    # [ru] Носовой обтекатель.
    nose = Polygon(
        [(74, 43.6), (82, 50), (74, 56.4)],
        closed=True, linewidth=1.6, edgecolor=color,
        facecolor="none" if ghost else "#0e3a5f", linestyle=ls,
        alpha=alpha, zorder=2,
    )
    ax.add_patch(nose)
    if not ghost:
        # [ru] Шпангоуты и иллюминатор кабины.
        for x in (31, 38, 45, 52, 59, 67):
            ax.plot([x, x + 1.4], [44.2, 55.8], color=GRID, lw=0.7, alpha=0.9, zorder=3)
        window = Polygon(
            [(65, 50.5), (71.5, 51.0), (74.5, 50.0), (71.5, 49.0), (65, 49.2)],
            closed=True, edgecolor=ACCENT, facecolor="#16476e", lw=1.0, zorder=4,
        )
        ax.add_patch(window)
    else:
        _ghost_tag(ax, 47, 50, "нет фюзеляжа")


def _draw_wing(ax: plt.Axes, *, ghost: bool = False) -> None:
    color = WARN if ghost else ACCENT
    ls = "--" if ghost else "-"
    alpha = 0.55 if ghost else 0.95
    points = [(26, 67.0), (33, 73.0), (64, 73.0), (72, 69.2), (66, 65.5), (32, 64.8)]
    wing = Polygon(
        points, closed=True, linewidth=1.8, edgecolor=color,
        facecolor="none" if ghost else "#103f68", linestyle=ls,
        alpha=alpha, zorder=3,
    )
    ax.add_patch(wing)
    if not ghost:
        for x in (36, 43, 50, 57, 64):
            ax.plot([x, x - 1.5], [65.6, 72.2], color=GRID, lw=0.8, alpha=0.95, zorder=4)
        ax.plot([34, 63], [68.8, 68.8], color=ACCENT, lw=0.8, alpha=0.55, zorder=4)
        # [ru] Стойки/расчалки крыла к фюзеляжу.
        ax.plot([42, 40], [64.8, 57.0], color=MUTED, lw=0.9, alpha=0.75, zorder=2)
        ax.plot([58, 60], [64.8, 57.0], color=MUTED, lw=0.9, alpha=0.75, zorder=2)
    else:
        _ghost_tag(ax, 48, 69, "нет крыла")


def _draw_propeller(ax: plt.Axes, cx: float = 86.0, cy: float = 50.0, *, ghost: bool = False) -> None:
    color = WARN if ghost else GOLD
    if ghost:
        ax.add_patch(Circle((cx, cy), 7.0, fill=False, edgecolor=WARN, lw=1.4, ls="--", alpha=0.65, zorder=4))
        _ghost_tag(ax, cx, cy, "нет\nдвижителя")
        return
    for angle in (20, 140, 260):
        rad = math.radians(angle)
        blade = Ellipse(
            (cx + 5.2 * math.cos(rad), cy + 5.2 * math.sin(rad)),
            width=12.5, height=3.1, angle=angle,
            facecolor="#ffd980", edgecolor=GOLD, lw=1.0, alpha=0.72, zorder=4,
        )
        ax.add_patch(blade)
    ax.add_patch(Circle((cx, cy), 2.4, facecolor=PANEL2, edgecolor=GOLD, lw=1.5, zorder=6))
    ax.add_patch(Arc((cx, cy), 22, 22, theta1=35, theta2=115, color=GOLD, lw=1.2, alpha=0.8, zorder=3))
    ax.add_patch(FancyArrowPatch(
        (cx - 8.6, cy + 6.0), (cx - 7.0, cy + 8.6),
        arrowstyle="-|>", mutation_scale=8, color=GOLD, lw=1.0, zorder=4,
    ))


def _draw_engine(ax: plt.Axes, cx: float = 55.0, cy: float = 44.0, *, ghost: bool = False) -> None:
    x0, y0, w, h = cx - 8, cy - 5.2, 16, 10.4
    if ghost:
        ax.add_patch(FancyBboxPatch(
            (x0, y0), w, h, boxstyle="round,pad=0.0,rounding_size=1.8",
            fill=False, edgecolor=WARN, lw=1.3, ls="--", alpha=0.6, zorder=5,
        ))
        _ghost_tag(ax, cx, cy, "нет двигателя")
        return
    ax.add_patch(FancyBboxPatch(
        (x0, y0), w, h, boxstyle="round,pad=0.0,rounding_size=1.8",
        facecolor=METAL_FILL, edgecolor=LINE, lw=1.3, zorder=5,
    ))
    for i in range(3):
        x = x0 + 2.2 + i * 4.6
        ax.add_patch(FancyBboxPatch(
            (x, cy + 0.8), 3.2, 6.0, boxstyle="round,pad=0.0,rounding_size=0.8",
            facecolor="#1b4d78", edgecolor=ACCENT, lw=0.9, zorder=6,
        ))
        ax.plot([x + 1.6, x + 1.6], [cy - 1.8, cy + 1.0], color=LINE, lw=1.0, zorder=6)
    ax.plot([x0 + 1.5, x0 + w - 1.5], [cy - 2.6, cy - 2.6], color=GOLD, lw=1.4, zorder=6)
    ax.text(cx, cy - 3.9, "ДВС", color=WHITE, fontsize=6.0, ha="center", va="center", zorder=7)


def _draw_electric_motor(ax: plt.Axes, cx: float = 55.0, cy: float = 44.0) -> None:
    ax.add_patch(Circle((cx, cy), 6.3, facecolor=METAL_FILL, edgecolor=ACCENT, lw=1.6, zorder=5))
    ax.add_patch(Circle((cx, cy), 3.4, fill=False, edgecolor=MUTED, lw=0.9, ls="--", zorder=6))
    ax.text(cx, cy, "M", color=WHITE, fontsize=10, fontweight="bold", ha="center", va="center", zorder=7)
    ax.plot([cx - 2.2, cx - 2.2], [cy + 6.2, cy + 8.6], color=GOLD, lw=1.3, zorder=5)
    ax.plot([cx + 2.2, cx + 2.2], [cy + 6.2, cy + 8.6], color=ACCENT, lw=1.3, zorder=5)
    _tag(ax, cx, cy - 8.0, "электромотор", color=ACCENT, fontsize=6.0, zorder=7)


def _draw_tank_or_battery(ax: plt.Axes, kind: str, *, dx: float = 0.0, dy: float = 0.0) -> None:
    if kind == "fuel_tank":
        ax.add_patch(FancyBboxPatch(
            (35 + dx, 31 + dy), 15, 9, boxstyle="round,pad=0.0,rounding_size=2.4",
            facecolor="#173e5f", edgecolor=WARN, lw=1.3, zorder=5,
        ))
        ax.add_patch(Rectangle((40 + dx, 40 + dy), 4, 1.5, facecolor=WARN, edgecolor=WARN, lw=0.8, zorder=6))
        ax.plot([37.2 + dx, 47.8 + dx], [35.4 + dy, 35.4 + dy], color=WARN, lw=1.3, alpha=0.75, zorder=6)
        ax.text(42.5 + dx, 33.3 + dy, "топливный бак", color=WARN, fontsize=5.6, ha="center", va="center", zorder=7)
    else:
        ax.add_patch(FancyBboxPatch(
            (34.5 + dx, 31 + dy), 16, 9, boxstyle="round,pad=0.0,rounding_size=1.8",
            facecolor="#173e5f", edgecolor=GOOD, lw=1.3, zorder=5,
        ))
        ax.add_patch(Rectangle((43 + dx, 40 + dy), 2.2, 1.5, facecolor=GOOD, edgecolor=GOOD, lw=0.7, zorder=6))
        ax.add_patch(Rectangle((47 + dx, 40 + dy), 2.2, 1.5, facecolor=GOOD, edgecolor=GOOD, lw=0.7, zorder=6))
        ax.text(40.5 + dx, 35.5 + dy, "+", color=GOOD, fontsize=8, fontweight="bold", ha="center", va="center", zorder=7)
        ax.text(44.5 + dx, 35.5 + dy, "−", color=GOOD, fontsize=8, fontweight="bold", ha="center", va="center", zorder=7)
        ax.text(42.5 + dx, 32.8 + dy, "аккумулятор", color=GOOD, fontsize=5.8, ha="center", va="center", zorder=7)


def _draw_fuel_drops(ax: plt.Axes, x: float = 52.0, y: float = 33.5) -> None:
    for dx, dy, r in ((0, 0, 1.1), (-2.2, -1.4, 0.8), (2.1, -1.0, 0.85)):
        ax.add_patch(Circle((x + dx, y + dy), r, facecolor=WARN, edgecolor="none", alpha=0.85, zorder=5))
        ax.plot([x + dx, x + dx], [y + dy + r * 0.7, y + dy + r * 1.9], color=WARN, lw=1.0, alpha=0.8, zorder=5)


def _draw_shaft(ax: plt.Axes, x1: float = 63.0, y1: float = 44.0, x2: float = 80.0, y2: float = 49.6, *, ghost: bool = False) -> None:
    if ghost:
        ax.plot([x1, x2], [y1, y2], color=WARN, lw=1.4, ls="--", alpha=0.65, zorder=4)
        _ghost_tag(ax, (x1 + x2) / 2, (y1 + y2) / 2 - 4.5, "нет вала")
        return
    ax.plot([x1, x2], [y1, y2], color=LINE, lw=2.6, solid_capstyle="round", zorder=3)
    ax.plot([x1, x2], [y1, y2], color=ACCENT, lw=1.0, alpha=0.8, zorder=4)
    for t in (0.25, 0.72):
        cx = x1 + (x2 - x1) * t
        cy = y1 + (y2 - y1) * t
        ax.add_patch(Circle((cx, cy), 1.5, facecolor=PANEL2, edgecolor=LINE, lw=0.9, zorder=5))
    ax.add_patch(Arc((x1 + 8, y1 + 2.8), 8, 8, theta1=200, theta2=330, color=ACCENT, lw=1.0, zorder=4))
    ax.text((x1 + x2) / 2 + 1, (y1 + y2) / 2 - 4.4, "вал", color=ACCENT, fontsize=6.2, ha="center", va="center", zorder=7)


def _draw_tail(ax: plt.Axes, *, control_surface: bool = False) -> None:
    fin = Polygon(
        [(21, 56), (14, 62), (11.5, 62), (16, 54.5)],
        closed=True, facecolor="#103f68", edgecolor=ACCENT, lw=1.4, zorder=3,
    )
    ax.add_patch(fin)
    stab = Polygon(
        [(18, 53.0), (8, 54.6), (8, 51.8), (19, 50.6)],
        closed=True, facecolor="#103f68", edgecolor=ACCENT, lw=1.4, zorder=3,
    )
    ax.add_patch(stab)
    if control_surface:
        flap = Polygon(
            [(9.5, 54.2), (4.5, 55.2), (4.5, 52.2), (10.2, 51.4)],
            closed=True, facecolor="#4b3a12", edgecolor=GOLD, lw=1.5, zorder=5,
        )
        ax.add_patch(flap)
        ax.add_patch(Circle((9.2, 52.8), 1.4, facecolor=GOLD, edgecolor=PANEL, lw=0.7, zorder=6))
        ax.add_patch(Arc((9.2, 52.8), 9, 9, theta1=120, theta2=250, color=GOLD, lw=1.0, zorder=4))
        _tag(ax, 14, 43.5, "подвижн. поверхность", color=GOLD, edge=GOLD, fontsize=5.9)


def _draw_chassis(ax: plt.Axes) -> None:
    for cx in (43.0, 62.0):
        ax.plot([cx, cx + 1.5], [43.0, 32.0], color=LINE, lw=1.5, zorder=3)
        ax.plot([cx, cx - 2.2], [43.0, 32.0], color=MUTED, lw=1.0, zorder=3)
        ax.add_patch(Circle((cx, 29.4), 4.1, facecolor="#0a243c", edgecolor=LINE, lw=1.7, zorder=5))
        ax.add_patch(Circle((cx, 29.4), 1.5, facecolor=PANEL2, edgecolor=ACCENT, lw=0.9, zorder=6))
    _tag(ax, 52.5, 22.2, "шасси", color=LINE, fontsize=6.0)


def _draw_seat_and_person(ax: plt.Axes) -> None:
    # [ru] Сиденье и схематичный человек в кабине.
    ax.add_patch(FancyBboxPatch(
        (58.0, 47.0), 5.2, 1.4, boxstyle="round,pad=0.0,rounding_size=0.5",
        facecolor=PANEL2, edgecolor=TEAL, lw=1.0, zorder=6,
    ))
    ax.add_patch(FancyBboxPatch(
        (60.5, 47.8), 1.4, 5.1, boxstyle="round,pad=0.0,rounding_size=0.5",
        facecolor=PANEL2, edgecolor=TEAL, lw=1.0, zorder=6,
    ))
    ax.add_patch(Circle((62.3, 55.7), 1.55, facecolor="#d9f1ff", edgecolor=TEAL, lw=0.9, zorder=7))
    ax.plot([62.0, 64.2], [53.7, 50.0], color=TEAL, lw=1.6, zorder=6)
    ax.plot([64.0, 66.4], [52.2, 50.4], color=TEAL, lw=1.2, zorder=6)
    _tag(ax, 67.5, 62.6, "кресло / человек", color=TEAL, edge=TEAL, fontsize=5.9)


def _draw_control(ax: plt.Axes) -> None:
    ax.plot([67.0, 69.5], [47.2, 55.5], color=GOLD, lw=2.0, solid_capstyle="round", zorder=6)
    ax.add_patch(Circle((69.6, 56.2), 1.25, facecolor=GOLD, edgecolor=PANEL, lw=0.8, zorder=7))
    ax.add_patch(Circle((67.0, 47.2), 1.1, facecolor=PANEL2, edgecolor=GOLD, lw=1.0, zorder=7))
    ax.add_patch(Arc((67.6, 49.0), 10, 10, theta1=20, theta2=90, color=GOLD, lw=1.0, alpha=0.8, zorder=5))
    _tag(ax, 82.0, 56.0, "орган управления", color=GOLD, edge=GOLD, fontsize=5.9)


def _draw_linkage(ax: plt.Axes) -> None:
    xs = [68.3, 50.0, 30.0, 9.2]
    ys = [51.0, 59.0, 58.5, 53.0]
    ax.plot(xs, ys, color=ORANGE, lw=1.1, ls=(0, (4, 2)), alpha=0.9, zorder=4)
    for x, y in ((50.0, 59.0), (30.0, 58.5)):
        ax.add_patch(Circle((x, y), 1.0, facecolor=PANEL2, edgecolor=ORANGE, lw=0.8, zorder=5))
    _tag(ax, 40.5, 61.3, "тяга управления", color=ORANGE, edge=ORANGE, fontsize=5.8)


def _draw_axis(ax: plt.Axes) -> None:
    ax.plot([9.2, 9.2], [49.0, 57.0], color=PURPLE, lw=1.1, ls=":", zorder=4)
    ax.add_patch(Circle((9.2, 52.8), 2.2, fill=False, edgecolor=PURPLE, lw=1.1, zorder=6))
    ax.plot([7.6, 10.8], [52.8, 52.8], color=PURPLE, lw=0.8, zorder=6)
    ax.plot([9.2, 9.2], [51.2, 54.4], color=PURPLE, lw=0.8, zorder=6)
    _tag(ax, 14.5, 48.0, "ось", color=PURPLE, edge=PURPLE, fontsize=5.8)


def _draw_free_seat(ax: plt.Axes) -> None:
    """[ru] Отдельное кресло на стенде (без корпуса и крыла)."""
    ax.add_patch(FancyBboxPatch(
        (44, 33), 11, 3.4, boxstyle="round,pad=0.0,rounding_size=1.2",
        facecolor="#173e5f", edgecolor=TEAL, lw=1.5, zorder=5,
    ))
    ax.add_patch(FancyBboxPatch(
        (44, 36.0), 3.6, 13, boxstyle="round,pad=0.0,rounding_size=1.3",
        facecolor="#173e5f", edgecolor=TEAL, lw=1.5, zorder=5,
    ))
    ax.plot([45.2, 45.2], [33, 25.5], color=TEAL, lw=1.6, zorder=4)
    ax.plot([53.4, 53.4], [33, 25.5], color=TEAL, lw=1.6, zorder=4)
    ax.add_patch(Circle((50.2, 45.5), 2.0, facecolor="#d9f1ff", edgecolor=TEAL, lw=1.0, zorder=6))
    ax.plot([49.8, 49.5], [43.0, 36.0], color=TEAL, lw=2.0, zorder=6)
    ax.plot([44.5, 40.5], [42.5, 38.5], color=TEAL, lw=1.3, zorder=6)
    _tag(ax, 50, 52.0, "кресло / место человека", color=TEAL, edge=TEAL, fontsize=6.2)


def _draw_free_control_assembly(
    ax: plt.Axes,
    *,
    has_control: bool,
    has_linkage: bool,
    has_surface: bool,
    has_axis: bool,
) -> None:
    """[ru] Отдельные органы управления, тяга, поверхность и ось на стенде."""
    hinge = (60.0, 44.0)
    if has_surface:
        # [ru] Подвижная поверхность как шарнирный щиток.
        points = [(60, 49), (76, 51), (76, 39), (60, 38)]
        ax.add_patch(Polygon(
            points, closed=True, facecolor="#103f68", edgecolor=GOLD, lw=1.6, zorder=4,
        ))
        for x in (65, 70):
            ax.plot([x, x], [39.7, 49.7], color=GRID, lw=0.8, zorder=5)
        ax.plot([63, 73], [44.0, 44.0], color=GOLD, lw=0.8, ls="--", alpha=0.7, zorder=5)
        _tag(ax, 68, 36.2, "подвижн. поверхность", color=GOLD, edge=GOLD, fontsize=5.9)
    if has_axis:
        ax.plot([hinge[0], hinge[0]], [35.0, 53.0], color=PURPLE, lw=1.1, ls=":", zorder=5)
        ax.add_patch(Circle(hinge, 2.2, fill=False, edgecolor=PURPLE, lw=1.2, zorder=6))
        ax.plot([58.2, 61.8], [44, 44], color=PURPLE, lw=0.8, zorder=6)
        ax.plot([60, 60], [42.2, 45.8], color=PURPLE, lw=0.8, zorder=6)
        _tag(ax, 56.0, 52.5, "ось", color=PURPLE, edge=PURPLE, fontsize=5.9)
    if has_control:
        ax.plot([30.0, 34.0], [31.0, 43.0], color=GOLD, lw=2.0, solid_capstyle="round", zorder=6)
        ax.add_patch(Circle((34.2, 43.8), 1.25, facecolor=GOLD, edgecolor=PANEL, lw=0.8, zorder=7))
        ax.add_patch(Circle((30.0, 31.0), 1.2, facecolor=PANEL2, edgecolor=GOLD, lw=1.0, zorder=7))
        ax.add_patch(Arc((30.8, 35.0), 10, 10, theta1=20, theta2=80, color=GOLD, lw=1.0, alpha=0.8, zorder=5))
        _tag(ax, 30.0, 49.0, "орган управления", color=GOLD, edge=GOLD, fontsize=5.9)
    if has_linkage:
        xs = [34.0, 47.0, 60.0] if has_control else [36.0, 48.0, 60.0]
        ys = [42.0, 47.0, 44.5]
        ax.plot(xs, ys, color=ORANGE, lw=1.1, ls=(0, (4, 2)), alpha=0.9, zorder=4)
        for x, y in zip(xs[1:-1], ys[1:-1]):
            ax.add_patch(Circle((x, y), 1.0, facecolor=PANEL2, edgecolor=ORANGE, lw=0.8, zorder=5))
        _tag(ax, 47.0, 51.0, "тяга управления", color=ORANGE, edge=ORANGE, fontsize=5.9)
    if not (has_control or has_linkage or has_surface or has_axis):
        _tag(ax, 50, 41, "отдельные примитивы без компоновки", color=MUTED, edge=GRID, fontsize=5.9)


def _draw_material(ax: plt.Axes) -> None:
    patch = Rectangle((5, 23), 10, 7, facecolor="#173f36", edgecolor="#a5d6a7", lw=1.1, hatch="////", zorder=4)
    ax.add_patch(patch)
    _tag(ax, 10, 19.5, "лёгкий прочный материал", color="#a5d6a7", edge="#a5d6a7", fontsize=5.7)


def _draw_force_arrows(ax: plt.Axes, present: Set[str], *, stand: bool = False) -> None:
    if "lift" in present or "wing" in present:
        ax.add_patch(FancyArrowPatch(
            (46, 76), (46, 90), arrowstyle="-|>", mutation_scale=15,
            color=TEAL, lw=2.0, zorder=6,
        ))
        _tag(ax, 46, 93.2, "подъёмная сила", color=TEAL, edge=TEAL, fontsize=6.2)
    if "thrust" in present or "propeller" in present:
        x0, x1 = (58, 88) if stand else (66, 93)
        y = 88 if not stand else 78
        ax.add_patch(FancyArrowPatch(
            (x0, y), (x1, y), arrowstyle="-|>", mutation_scale=15,
            color=ORANGE, lw=2.0, zorder=6,
        ))
        _tag(ax, (x0 + x1) / 2, y + 4.0, "тяга", color=ORANGE, edge=ORANGE, fontsize=6.2)
    if "airflow" in present:
        for y, alpha in ((84, 0.7), (80, 0.5), (31, 0.45)):
            ax.add_patch(FancyArrowPatch(
                (4, y), (58, y), arrowstyle="-|>", mutation_scale=8,
                color=ACCENT, lw=0.9, ls="--", alpha=alpha, zorder=2,
            ))
        _tag(ax, 19, 87.2, "поток воздуха", color=ACCENT, edge=ACCENT, fontsize=5.9)
    if "motion_control" in present:
        ax.add_patch(Arc((78, 74), 14, 14, theta1=40, theta2=310, color=PURPLE, lw=1.4, zorder=5))
        ax.add_patch(FancyArrowPatch(
            (82.8, 78.2), (84.4, 74.2), arrowstyle="-|>", mutation_scale=8,
            color=PURPLE, lw=1.2, zorder=6,
        ))
        _tag(ax, 79, 66.3, "управление движением", color=PURPLE, edge=PURPLE, fontsize=5.7)
    if "stability" in present:
        ax.add_patch(Circle((90, 82), 4.6, fill=False, edgecolor=GOOD, lw=1.2, zorder=5))
        ax.plot([85, 95], [82, 82], color=GOOD, lw=0.9, zorder=5)
        ax.plot([90, 90], [77, 87], color=GOOD, lw=0.9, zorder=5)
        _tag(ax, 90, 74.0, "устойчивость", color=GOOD, edge=GOOD, fontsize=5.8)


def _draw_chips(
    ax: plt.Axes,
    present: Dict[str, str],
    *,
    exclude: Set[str],
) -> None:
    order = [
        "lift", "thrust", "airflow", "motion_control", "stability", "material", "axis",
    ]
    items = [key for key in order if key in present and key not in exclude]
    if not items:
        return
    x = 4.0
    y = 9.0
    for key in items:
        label = SHORT_LABELS.get(key, key)
        width = max(10.0, 2.1 * len(label) + 5.0)
        if x + width > 96:
            break
        color = CHIP_COLORS.get(key, ACCENT)
        ax.add_patch(FancyBboxPatch(
            (x, y - 2.7), width, 5.4,
            boxstyle="round,pad=0.0,rounding_size=1.6",
            facecolor="#0d2f4f", edgecolor=color, lw=0.9, alpha=0.95, zorder=7,
        ))
        ax.text(x + width / 2, y, label, color=color, fontsize=5.9, ha="center", va="center", zorder=8)
        x += width + 2.2


# ------------------------------------------------------------------ public API
def analyze_components(node_names: Sequence[str]) -> Dict[str, Any]:
    present: Dict[str, str] = {}
    for name in node_names or []:
        key = classify_node(name)
        if key != "generic" and key not in present:
            present[key] = str(name)
    has_wing = "wing" in present
    has_fuselage = "fuselage" in present
    has_engine = "engine" in present or "electric_motor" in present
    has_propeller = "propeller" in present
    has_shaft = "shaft" in present
    has_control = "control" in present or "control_surface" in present
    has_airframe = has_wing or has_fuselage

    if has_wing and has_engine and has_propeller and has_shaft and has_control:
        verdict = (
            "Компоновка связная: крыло даёт подъём, винтомоторная группа — тягу, "
            "органы управления — задают направление."
        )
    elif has_wing and has_engine and has_propeller:
        verdict = (
            "Есть крыло и винтомоторная группа, но не хватает управления "
            "или передачи работы."
        )
    elif has_wing and has_engine:
        verdict = (
            "Есть крыло и двигатель, но отсутствует движитель/передача — "
            "тяга не создаётся."
        )
    elif has_wing:
        verdict = (
            "Планёр: крыло создаёт подъёмную силу, но собственного двигателя "
            "и тяги нет."
        )
    elif has_engine and has_propeller:
        verdict = (
            "Винтомоторная группа без крыла и фюзеляжа: тяга есть, "
            "но подъёмной силы нет."
        )
    elif has_propeller:
        verdict = (
            "Отдельный движитель без двигателя, крыла и корпуса — "
            "устройство не полетит."
        )
    elif has_engine:
        verdict = (
            "Силовая установка без движителя и несущей поверхности — "
            "это ещё не летательное устройство."
        )
    elif has_fuselage:
        verdict = (
            "Есть только корпус: нет крыльев, двигателя и движителя."
        )
    else:
        verdict = (
            "Разрозненные примитивы: целостная компоновка устройства "
            "не складывается."
        )

    missing: List[str] = []
    if not has_fuselage:
        missing.append("фюзеляж")
    if not has_wing:
        missing.append("крыло")
    if not has_engine:
        missing.append("двигатель")
    if not has_propeller:
        missing.append("воздушный винт")
    if has_engine and has_propeller and not has_shaft:
        missing.append("вал")
    if not has_control:
        missing.append("органы управления")

    return {
        "present": present,
        "missing": missing,
        "verdict": verdict,
        "has_airframe": has_airframe,
        "has_wing": has_wing,
        "has_fuselage": has_fuselage,
        "has_engine": has_engine,
        "has_propeller": has_propeller,
        "has_shaft": has_shaft,
        "has_control": has_control,
    }


def draw_component_scene(
    ax: plt.Axes,
    node_names: Sequence[str],
    *,
    roles: Optional[Dict[str, Any]] = None,
    device_name: str = "",
    caption: str = "",
) -> Dict[str, Any]:
    """[ru] Нарисовать эскиз агрегата из набора примитивных узлов."""
    _setup_canvas(ax)
    info = analyze_components(node_names)
    present = info["present"]

    # [ru] Служебная строка вверху слева.
    head = "ЭСКИЗ ИЗОБРЕТЕНИЯ" if device_name else "ЭСКИЗ КАНДИДАТА"
    ax.text(4.0, 96.5, head, color=GOLD if device_name else ACCENT, fontsize=8.6, fontweight="bold", va="top", zorder=9)
    sub = f"«{device_name}»" if device_name else "компоновка из узлов графа знаний"
    ax.text(4.0, 93.0, sub, color=WHITE, fontsize=7.5, va="top", zorder=9)
    if caption:
        ax.text(96.0, 96.5, caption, color=MUTED, fontsize=6.9, ha="right", va="top", zorder=9)

    if info["has_airframe"]:
        # [ru] Самолётная компоновка: нос справа, хвост слева.
        if not info["has_fuselage"]:
            _draw_fuselage(ax, ghost=True)
        if not info["has_wing"]:
            _draw_wing(ax, ghost=True)
        if not info["has_engine"]:
            _draw_engine(ax, ghost=True)
        if not info["has_propeller"]:
            _draw_propeller(ax, ghost=True)

        _draw_force_arrows(ax, set(present) | {"wing"} if info["has_wing"] else set(present))
        _draw_tail(ax, control_surface="control_surface" in present)
        if info["has_fuselage"]:
            _draw_fuselage(ax)
        _draw_wing(ax) if info["has_wing"] else None
        if "chassis" in present:
            _draw_chassis(ax)
        if "fuel_tank" in present:
            _draw_tank_or_battery(ax, "fuel_tank")
        elif "battery" in present:
            _draw_tank_or_battery(ax, "battery")
        if "fuel" in present:
            _draw_fuel_drops(ax)
        if "engine" in present:
            _draw_engine(ax)
        elif "electric_motor" in present:
            _draw_electric_motor(ax)
        if info["has_engine"] and info["has_propeller"]:
            _draw_shaft(ax, ghost=not info["has_shaft"])
        elif info["has_shaft"] and not info["has_propeller"]:
            _draw_shaft(ax, x2=76.0, y2=47.0)
        if info["has_propeller"]:
            _draw_propeller(ax)
        if "seat" in present:
            _draw_seat_and_person(ax)
        if "control" in present:
            _draw_control(ax)
        if "linkage" in present:
            _draw_linkage(ax)
        if "axis" in present:
            _draw_axis(ax)
        if "material" in present:
            _draw_material(ax)
        if not info["has_control"]:
            _ghost_tag(ax, 78, 63, "нет управления")
        # [ru] Подписи основных узлов.
        if info["has_fuselage"]:
            _tag(ax, 36.5, 50, "фюзеляж", color=LINE, fontsize=6.2)
        if info["has_wing"]:
            _tag(ax, 48, 69, "крыло", color=ACCENT, edge=ACCENT, fontsize=6.4)
        if info["has_propeller"]:
            _tag(ax, 86, 38.5, "воздушный винт", color=GOLD, edge=GOLD, fontsize=6.0)
        if "fuel" in present and "fuel_tank" not in present:
            _tag(ax, 54, 31.8, "топливо", color=WARN, edge=WARN, fontsize=5.8)
        _draw_chips(ax, present, exclude={"axis", "material"} if info["has_airframe"] and "material" not in present else set())
    else:
        # [ru] Стенд-агрегат без корпуса и крыла.
        ax.plot([12, 88], [25, 25], color=LINE, lw=2.0, zorder=1)
        for x in (20, 50, 80):
            ax.plot([x, x], [25, 18], color=MUTED, lw=1.1, zorder=1)
        _tag(ax, 50, 16.2, "стенд-агрегат: корпуса и крыла нет", color=WARN, edge=WARN, fontsize=6.4)
        _draw_force_arrows(ax, set(present), stand=True)

        has_power_parts = any(
            key in present
            for key in ("engine", "electric_motor", "propeller", "shaft", "fuel", "fuel_tank", "battery")
        )
        has_control_parts = any(
            key in present for key in ("control", "linkage", "control_surface", "axis")
        )
        if "seat" in present:
            _draw_free_seat(ax)
        if has_control_parts:
            _draw_free_control_assembly(
                ax,
                has_control="control" in present,
                has_linkage="linkage" in present,
                has_surface="control_surface" in present,
                has_axis="axis" in present,
            )
        if has_power_parts:
            if not info["has_engine"]:
                _draw_engine(ax, cx=34, cy=43, ghost=True)
            if not info["has_propeller"]:
                _draw_propeller(ax, cx=72, cy=45, ghost=True)
            elif not info["has_engine"]:
                _draw_propeller(ax, cx=72, cy=45)
            if "fuel_tank" in present:
                _draw_tank_or_battery(ax, "fuel_tank", dx=-6, dy=1)
            elif "battery" in present:
                _draw_tank_or_battery(ax, "battery", dx=-6, dy=1)
            if "fuel" in present:
                _draw_fuel_drops(ax, x=52, y=34.5)
            if "engine" in present:
                _draw_engine(ax, cx=34, cy=43)
            elif "electric_motor" in present:
                _draw_electric_motor(ax, cx=34, cy=43)
            if info["has_engine"] and info["has_propeller"]:
                _draw_shaft(ax, x1=44, y1=44.5, x2=68, y2=45.2, ghost=not info["has_shaft"])
            elif info["has_shaft"]:
                ax.plot([34, 66], [40, 43], color=LINE, lw=2.2, zorder=3)
                _tag(ax, 50, 48.5, "вал (без двигателя/винта)", color=ACCENT, edge=ACCENT, fontsize=5.8)
            if info["has_propeller"] and info["has_engine"]:
                _draw_propeller(ax, cx=72, cy=45)
            if info["has_propeller"]:
                _tag(ax, 72, 35.0, "воздушный винт", color=GOLD, edge=GOLD, fontsize=5.9)
            if "chassis" in present:
                _tag(ax, 48, 24.0, "шасси", color=LINE, fontsize=5.8)
        if "material" in present:
            _draw_material(ax)
        if not (has_power_parts or has_control_parts or "seat" in present or "material" in present):
            _tag(ax, 50, 41, "отдельные примитивы без компоновки", color=MUTED, edge=GRID, fontsize=5.9)
        _draw_chips(ax, present, exclude={"axis"})
    return info




# --------------------------------------------------------------------------
# Recognisable flight-primitive aggregate drawings
# --------------------------------------------------------------------------
def analyze_aggregate(node_names: Sequence[str]) -> Dict[str, Any]:
    """[ru] Разобрать набор узлов агрегата на несущую схему, мотор и винт."""
    kinds: List[str] = []
    for name in node_names or []:
        kind = classify_node(name)
        if kind not in kinds:
            kinds.append(kind)
    platform = ""
    for candidate in ("balloon", "kite", "large_kite"):
        if candidate in kinds:
            platform = candidate
            break
    motor = ""
    for candidate in ("steam_engine", "rubber_motor", "horse_team", "engine"):
        if candidate in kinds:
            motor = candidate
            break
    return {
        "kinds": kinds,
        "platform": platform,
        "motor": motor,
        "has_propeller": "propeller" in kinds,
    }


def _draw_balloon_platform(ax: plt.Axes) -> None:
    cx, cy = 48.0, 68.0
    verts = [
        (cx, cy + 18),
        (cx + 23, cy + 18), (cx + 27, cy - 2), (cx + 13, cy - 11),
        (cx + 9, cy - 14), (cx + 6, cy - 17), (cx, cy - 17),
        (cx - 6, cy - 17), (cx - 9, cy - 14), (cx - 13, cy - 11),
        (cx - 27, cy - 2), (cx - 23, cy + 18), (cx, cy + 18),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
    ]
    envelope = PathPatch(
        MplPath(verts, codes), facecolor="#16476e", edgecolor=GOLD,
        lw=1.9, alpha=0.96, zorder=4,
    )
    ax.add_patch(envelope)
    # [ru] Дольки оболочки и декоративные полосы.
    for offset in (-13.0, -5.0, 5.0, 13.0):
        seam = MplPath(
            [
                (cx + offset * 0.25, cy + 16.5),
                (cx + offset * 2.8, cy + 12.0),
                (cx + offset * 2.8, cy - 1.0),
                (cx + offset * 0.2, cy - 15.0),
            ],
            [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4],
        )
        ax.add_patch(PathPatch(seam, fill=False, edgecolor=ACCENT, lw=0.75, alpha=0.65, zorder=5))
    ax.plot([cx - 18, cx + 18], [cy + 7.0, cy + 7.0], color=ACCENT, lw=0.8, alpha=0.7, zorder=5)
    ax.plot([cx - 20, cx + 20], [cy - 3.0, cy - 3.0], color=GOLD, lw=0.9, alpha=0.75, zorder=5)
    # [ru] Корзина на стропах и горелка.
    ax.add_patch(FancyBboxPatch(
        (cx - 6.0, cy - 27.0), 12.0, 7.5,
        boxstyle="round,pad=0.0,rounding_size=1.4",
        facecolor="#3a2c1d", edgecolor=LINE, lw=1.4, zorder=6,
    ))
    for x0 in (cx - 5.5, cx - 2.0, cx + 2.0, cx + 5.5):
        ax.plot([x0, x0 * 0.86 + cx * 0.14], [cy - 19.5, cy - 14.0], color=LINE, lw=0.85, alpha=0.85, zorder=5)
    ax.add_patch(Arc((cx, cy - 15.5), 10, 6, theta1=200, theta2=340, color=GOLD, lw=1.2, zorder=5))
    flame = Polygon(
        [(cx, cy - 13.0), (cx + 2.4, cy - 17.3), (cx, cy - 19.0), (cx - 2.4, cy - 17.3)],
        closed=True, facecolor=ORANGE, edgecolor=GOLD, lw=0.8, zorder=6,
    )
    ax.add_patch(flame)
    _tag(ax, 79.0, 76.0, "воздушный шар", color=GOLD, edge=GOLD, fontsize=6.2)


def _draw_kite_platform(ax: plt.Axes, *, large: bool = False) -> None:
    cx, cy = 50.0, 66.0
    if large:
        top = (cx, cy + 21.0)
        right = (cx + 31.0, cy)
        bottom = (cx, cy - 21.0)
        left = (cx - 31.0, cy)
        fill = "#173f66"
        color = GOLD
    else:
        top = (cx, cy + 18.0)
        right = (cx + 21.0, cy)
        bottom = (cx, cy - 18.0)
        left = (cx - 21.0, cy)
        fill = "#143e65"
        color = ACCENT
    body = Polygon(
        [top, right, bottom, left], closed=True,
        facecolor=fill, edgecolor=color, lw=1.9, alpha=0.96, zorder=4,
    )
    ax.add_patch(body)
    # [ru] Продольные и поперечные рейки.
    ax.plot([left[0], right[0]], [left[1], right[1]], color=LINE, lw=1.3, alpha=0.85, zorder=5)
    ax.plot([top[0], bottom[0]], [top[1], bottom[1]], color=LINE, lw=1.3, alpha=0.85, zorder=5)
    scale = 0.55 if large else 0.58
    inner = [
        (cx, cy + (top[1] - cy) * scale),
        (cx + (right[0] - cx) * scale, cy),
        (cx, cy + (bottom[1] - cy) * scale),
        (cx + (left[0] - cx) * scale, cy),
    ]
    ax.add_patch(Polygon(inner, closed=True, fill=False, edgecolor=color, lw=1.0, alpha=0.8, zorder=5))
    if large:
        for frac in (0.35, 0.65):
            y_top = cy + (top[1] - cy) * frac
            y_bottom = cy + (bottom[1] - cy) * frac
            half_w = (right[0] - cx) * (1.0 - frac) * 0.82
            ax.plot([cx - half_w, cx + half_w], [y_top, y_top], color=MUTED, lw=0.8, alpha=0.75, zorder=5)
            ax.plot([cx - half_w, cx + half_w], [y_bottom, y_bottom], color=MUTED, lw=0.8, alpha=0.75, zorder=5)
        for frac in (0.33, 0.67):
            x = cx + (right[0] - cx) * frac
            half_h = (top[1] - cy) * (1.0 - frac) * 0.82
            ax.plot([cx + (cx - x), x], [cy + half_h, cy + half_h], color=MUTED, lw=0.75, alpha=0.65, zorder=5)
            ax.plot([cx + (cx - x), x], [cy - half_h, cy - half_h], color=MUTED, lw=0.75, alpha=0.65, zorder=5)
    # [ru] Уздечка и хвост с бантиками.
    ax.plot([left[0] + 2, cx, right[0] - 2], [left[1] - 1.5, cy - 12.0, right[1] - 1.5], color=MUTED, lw=0.85, alpha=0.8, zorder=3)
    tail_x = [cx, cx - 4, cx + 2, cx - 3, cx + 1]
    tail_y = [bottom[1], bottom[1] - 6, bottom[1] - 11, bottom[1] - 17, bottom[1] - 22]
    ax.plot(tail_x, tail_y, color=PURPLE, lw=1.1, alpha=0.9, zorder=4)
    for bx, by in ((cx - 3.2, bottom[1] - 8.5), (cx + 0.5, bottom[1] - 15.0)):
        ax.add_patch(Polygon(
            [(bx - 2.2, by + 1.1), (bx, by), (bx - 2.2, by - 1.1)],
            closed=True, facecolor=PURPLE, edgecolor=PURPLE, lw=0.7, alpha=0.85, zorder=5,
        ))
        ax.add_patch(Polygon(
            [(bx + 2.2, by + 1.1), (bx, by), (bx + 2.2, by - 1.1)],
            closed=True, facecolor=PURPLE, edgecolor=PURPLE, lw=0.7, alpha=0.85, zorder=5,
        ))
    label = "большой воздушный змей" if large else "воздушный змей"
    _tag(ax, 76.0 if not large else 78.0, 82.0, label, color=color, edge=color, fontsize=6.0)


def _draw_horse_team(ax: plt.Axes) -> None:
    ground_y = 17.5
    ax.plot([4, 96], [ground_y, ground_y], color=MUTED, lw=1.1, alpha=0.65, zorder=2)
    for hx in (25.0, 49.0):
        hy = 25.5
        # [ru] Корпус, шея, голова, ноги и хвост лошади.
        ax.add_patch(Ellipse((hx, hy), 16.0, 6.2, facecolor="#6b4a2f", edgecolor=GOLD, lw=1.15, zorder=4))
        neck = Polygon(
            [(hx + 4.0, hy + 2.4), (hx + 7.6, hy + 8.0), (hx + 11.6, hy + 8.8),
             (hx + 13.0, hy + 6.5), (hx + 9.2, hy + 4.4), (hx + 6.5, hy + 1.6)],
            closed=True, facecolor="#6b4a2f", edgecolor=GOLD, lw=1.1, zorder=4,
        )
        ax.add_patch(neck)
        ax.add_patch(Ellipse((hx + 12.2, hy + 8.0), 5.2, 3.0, angle=-18, facecolor="#7d5838", edgecolor=GOLD, lw=1.0, zorder=5))
        ax.add_patch(Polygon(
            [(hx + 10.8, hy + 9.3), (hx + 11.6, hy + 11.4), (hx + 12.6, hy + 9.4)],
            closed=True, facecolor="#6b4a2f", edgecolor=GOLD, lw=0.8, zorder=5,
        ))
        ax.plot([hx + 14.0, hx + 14.5], [hy + 8.0, hy + 7.0], color=LINE, lw=1.0, zorder=5)
        # [ru] Ноги.
        for dx in (-5.5, -2.5, 2.5, 5.5):
            ax.plot([hx + dx, hx + dx + (0.9 if dx > 0 else -0.8)], [hy - 2.4, ground_y], color="#8a684a", lw=1.45, zorder=3)
        # [ru] Хвост и сбруя.
        ax.add_patch(Arc((hx - 8.8, hy + 0.5), 5.5, 8.0, theta1=80, theta2=245, color=GOLD, lw=1.2, zorder=3))
        ax.plot([hx + 4.2, hx + 7.2], [hy + 4.4, hy + 1.8], color=GOLD, lw=1.1, alpha=0.85, zorder=6)
        ax.plot([hx + 6.6, hx + 8.8], [hy + 7.0, hy + 6.2], color=LINE, lw=0.9, zorder=6)
    # [ru] Общий дышловой брус и трос к летательному аппарату.
    ax.plot([36.0, 61.0], [28.2, 28.2], color=GOLD, lw=1.7, zorder=5)
    ax.plot([38.0, 56.0], [29.2, 28.2], color=GOLD, lw=1.0, zorder=5)
    ax.plot([61.0, 56.0], [28.2, 44.0], color=LINE, lw=1.15, ls=(0, (4, 2)), alpha=0.9, zorder=3)
    ax.add_patch(Circle((61.0, 28.2), 1.2, facecolor=PANEL2, edgecolor=GOLD, lw=0.9, zorder=6))
    _tag(ax, 44.0, 12.5, "конная упряжка", color=GOLD, edge=GOLD, fontsize=6.2)


def _draw_steam_engine(ax: plt.Axes, cx: float = 48.0, cy: float = 32.0) -> None:
    # [ru] Горизонтальный котёл, топка, труба, пар и маховик.
    ax.add_patch(FancyBboxPatch(
        (cx - 9.0, cy - 4.5), 20.0, 9.0,
        boxstyle="round,pad=0.0,rounding_size=4.0",
        facecolor="#1a4a70", edgecolor=GOLD, lw=1.6, zorder=5,
    ))
    for x in (cx - 5.5, cx - 1.5, cx + 2.5, cx + 6.5):
        ax.plot([x, x], [cy - 4.0, cy + 4.0], color=LINE, lw=0.75, alpha=0.6, zorder=6)
    ax.add_patch(FancyBboxPatch(
        (cx - 12.5, cy - 4.0), 4.2, 7.4,
        boxstyle="round,pad=0.0,rounding_size=0.9",
        facecolor="#6a3616", edgecolor=ORANGE, lw=1.2, zorder=6,
    ))
    ax.add_patch(Polygon(
        [(cx - 11.4, cy - 2.6), (cx - 9.4, cy - 0.2), (cx - 11.4, cy + 2.4)],
        closed=True, facecolor=ORANGE, edgecolor=GOLD, lw=0.7, zorder=7,
    ))
    ax.add_patch(Rectangle((cx + 3.2, cy + 4.0), 3.8, 7.6, facecolor="#163f60", edgecolor=GOLD, lw=1.3, zorder=5))
    ax.add_patch(Rectangle((cx + 2.4, cy + 11.0), 5.4, 1.4, facecolor="#163f60", edgecolor=GOLD, lw=1.1, zorder=6))
    for dx, dy, r, alpha in ((7.2, 5.5, 2.0, 0.55), (9.5, 7.7, 2.7, 0.42), (12.0, 9.4, 3.1, 0.28)):
        ax.add_patch(Circle((cx + dx, cy + dy), r, facecolor="#c8d8e8", edgecolor="none", alpha=alpha, zorder=3))
    # [ru] Маховик и шток.
    ax.plot([cx + 8.5, cx + 17.0], [cy - 0.5, cy - 0.5], color=LINE, lw=1.7, zorder=5)
    ax.add_patch(Circle((cx + 15.0, cy + 1.8), 4.6, facecolor="#163f60", edgecolor=GOLD, lw=1.8, zorder=6))
    ax.add_patch(Circle((cx + 15.0, cy + 1.8), 1.1, facecolor=GOLD, edgecolor=PANEL, lw=0.7, zorder=7))
    for angle in (0, 60, 120):
        rad = math.radians(angle)
        ax.plot(
            [cx + 15.0 - 4.0 * math.cos(rad), cx + 15.0 + 4.0 * math.cos(rad)],
            [cy + 1.8 - 4.0 * math.sin(rad), cy + 1.8 + 4.0 * math.sin(rad)],
            color=LINE, lw=0.75, alpha=0.8, zorder=7,
        )
    ax.add_patch(Circle((cx - 2.0, cy + 0.6), 1.6, facecolor=PANEL, edgecolor=ACCENT, lw=1.0, zorder=7))
    ax.plot([cx - 2.0, cx - 2.0], [cy + 0.6, cy + 2.0], color=ACCENT, lw=0.9, zorder=8)
    _tag(ax, 48.0, 21.0, "паровой двигатель", color=GOLD, edge=GOLD, fontsize=6.0)


def _draw_rubber_motor(ax: plt.Axes, cx: float = 48.0, cy: float = 32.0) -> None:
    # [ru] Рама, скрученная резиновая лента и заводная рукоятка.
    for x in (cx - 12.0, cx + 12.0):
        ax.plot([x, x], [cy - 6.0, cy + 6.5], color=LINE, lw=1.7, zorder=4)
        ax.plot([x - 2.5, x + 2.5], [cy - 6.0, cy - 6.0], color=LINE, lw=1.6, zorder=4)
    ax.plot([cx - 10.0, cx + 10.0], [cy + 2.6, cy + 2.6], color=GOLD, lw=1.0, alpha=0.8, zorder=4)
    xs = [cx - 8.8 + i * 17.6 / 48 for i in range(49)]
    ys = [cy - 0.8 + 2.5 * math.sin(i * 0.55) for i in range(49)]
    ax.plot(xs, ys, color="#ff8fab", lw=1.1, alpha=0.9, zorder=5)
    ys2 = [cy - 0.8 - 2.2 * math.sin(i * 0.55) for i in range(49)]
    ax.plot(xs, ys2, color=PURPLE, lw=1.1, alpha=0.9, zorder=5)
    for x in (cx - 8.8, cx + 8.8):
        ax.add_patch(Circle((x, cy - 0.8), 1.15, facecolor=PANEL2, edgecolor=GOLD, lw=0.9, zorder=6))
    ax.plot([cx - 12.0, cx - 17.0], [cy - 0.8, cy - 0.8], color=LINE, lw=1.3, zorder=4)
    ax.plot([cx - 17.0, cx - 17.0], [cy - 0.8, cy + 3.2], color=GOLD, lw=1.5, zorder=5)
    ax.add_patch(Circle((cx - 17.0, cy + 3.4), 1.0, facecolor=GOLD, edgecolor=PANEL, lw=0.6, zorder=6))
    _tag(ax, 48.0, 21.0, "резиномотор", color="#ff8fab", edge="#ff8fab", fontsize=6.0)


def _draw_ice_engine(ax: plt.Axes, cx: float = 48.0, cy: float = 32.0) -> None:
    _draw_engine(ax, cx=cx, cy=cy)
    _tag(ax, 48.0, 21.0, "двигатель внутреннего сгорания", color=GOLD, edge=GOLD, fontsize=5.7)


def _draw_aggregate_propeller(ax: plt.Axes, cx: float = 84.0, cy: float = 39.0) -> None:
    for angle in (15, 135, 255):
        rad = math.radians(angle)
        blade = Ellipse(
            (cx + 8.0 * math.cos(rad), cy + 8.0 * math.sin(rad)),
            width=17.0, height=4.0, angle=angle,
            facecolor="#ffd980", edgecolor=GOLD, lw=1.0, alpha=0.82, zorder=5,
        )
        ax.add_patch(blade)
    ax.add_patch(Circle((cx, cy), 2.7, facecolor=PANEL2, edgecolor=GOLD, lw=1.5, zorder=7))
    ax.add_patch(Arc((cx, cy), 27, 27, theta1=25, theta2=120, color=GOLD, lw=1.35, alpha=0.9, zorder=4))
    ax.add_patch(FancyArrowPatch(
        (cx - 11.0, cy + 9.7), (cx - 8.4, cy + 13.0),
        arrowstyle="-|>", mutation_scale=9, color=GOLD, lw=1.1, zorder=5,
    ))
    _tag(ax, cx, 27.5, "воздушный винт", color=GOLD, edge=GOLD, fontsize=5.9)


def _ghost_placeholder(ax: plt.Axes, x: float, y: float, w: float, h: float, text: str, *, circle: bool = False) -> None:
    if circle:
        ax.add_patch(Circle((x, y), w / 2.0, fill=False, edgecolor=WARN, lw=1.4, ls="--", alpha=0.65, zorder=4))
        _ghost_tag(ax, x, y, text)
    else:
        ax.add_patch(FancyBboxPatch(
            (x - w / 2.0, y - h / 2.0), w, h,
            boxstyle="round,pad=0.0,rounding_size=1.8",
            fill=False, edgecolor=WARN, lw=1.3, ls="--", alpha=0.62, zorder=4,
        ))
        _ghost_tag(ax, x, y, text)


def _draw_aggregate_forces(ax: plt.Axes, *, platform: bool, has_propeller: bool) -> None:
    if platform:
        ax.add_patch(FancyArrowPatch(
            (9.0, 53.0), (9.0, 83.0), arrowstyle="-|>", mutation_scale=13,
            color=TEAL, lw=1.9, zorder=5,
        ))
        _tag(ax, 10.0, 87.0, "подъёмная сила", color=TEAL, edge=TEAL, fontsize=5.8)
    if has_propeller:
        ax.add_patch(FancyArrowPatch(
            (77.0, 53.0), (96.0, 53.0), arrowstyle="-|>", mutation_scale=13,
            color=ORANGE, lw=1.9, zorder=5,
        ))
        _tag(ax, 87.0, 57.0, "тяга", color=ORANGE, edge=ORANGE, fontsize=6.0)


def draw_aggregate_scene(
    ax: plt.Axes,
    node_names: Sequence[str],
    *,
    platform: Optional[str] = None,
    motor: Optional[str] = None,
    has_propeller: Optional[bool] = None,
    title: str = "ЭСКИЗ КАНДИДАТА-АГРЕГАТА",
    caption: str = "",
) -> Dict[str, Any]:
    """Draw a recognisable aggregate built from flight primitives.

    The drawing shows the lift platform (hot-air balloon / kite / large kite),
    the motor (horse team / steam engine / rubber motor / ICE) and the propeller
    when present. Missing key components are rendered as dashed ghost outlines
    so feasibility differences are visible at a glance.
    """
    _setup_canvas(ax)
    info = analyze_aggregate(node_names)
    platform_kind = platform if platform is not None else info["platform"]
    motor_kind = motor if motor is not None else info["motor"]
    prop_present = info["has_propeller"] if has_propeller is None else bool(has_propeller)
    info = {
        "kinds": info["kinds"],
        "platform": platform_kind,
        "motor": motor_kind,
        "has_propeller": prop_present,
        "node_names": list(node_names or []),
    }

    ax.text(4.0, 96.5, title, color=GOLD, fontsize=8.4, fontweight="bold", va="top", zorder=9)
    if caption:
        ax.text(96.0, 96.5, caption, color=MUTED, fontsize=6.9, ha="right", va="top", zorder=9)

    # [ru] Несущая схема.
    if platform_kind == "balloon":
        _draw_balloon_platform(ax)
    elif platform_kind == "kite":
        _draw_kite_platform(ax, large=False)
    elif platform_kind == "large_kite":
        _draw_kite_platform(ax, large=True)

    # [ru] Силовая установка.
    if motor_kind == "horse_team":
        _draw_horse_team(ax)
    elif motor_kind == "steam_engine":
        _draw_steam_engine(ax)
    elif motor_kind == "rubber_motor":
        _draw_rubber_motor(ax)
    elif motor_kind == "engine":
        _draw_ice_engine(ax)
    elif platform_kind:
        _ghost_placeholder(ax, 48.0, 31.0, 20.0, 11.0, "нет\nдвигателя")

    # [ru] Движитель и передача.
    if prop_present:
        if motor_kind in ("steam_engine", "rubber_motor", "engine"):
            ax.plot([61.0, 80.0], [32.0, 38.0], color=LINE, lw=2.2, solid_capstyle="round", zorder=3)
            ax.plot([61.0, 80.0], [32.0, 38.0], color=ACCENT, lw=0.9, alpha=0.8, zorder=4)
            _tag(ax, 70.0, 37.6, "вал", color=ACCENT, edge=ACCENT, fontsize=5.4)
        _draw_aggregate_propeller(ax, 84.0, 39.0)
    elif platform_kind:
        if motor_kind in ("steam_engine", "rubber_motor", "engine"):
            ax.plot([61.0, 74.0], [32.0, 35.8], color=WARN, lw=1.2, ls="--", alpha=0.65, zorder=3)
        _ghost_placeholder(ax, 84.0, 39.0, 15.0, 15.0, "нет\nдвижителя", circle=True)

    _draw_aggregate_forces(
        ax,
        platform=bool(platform_kind),
        has_propeller=prop_present,
    )

    # [ru] Если это просто агрегат без платформы (на будущее), показываем подпись.
    if not platform_kind and not motor_kind and not prop_present:
        _tag(ax, 50.0, 45.0, "отдельные примитивы без компоновки", color=MUTED, edge=GRID, fontsize=6.0)
    return info


__all__ = [
    "analyze_components",
    "classify_node",
    "draw_component_scene",
    "SHORT_LABELS",
    "analyze_aggregate",
    "draw_aggregate_scene",
]
