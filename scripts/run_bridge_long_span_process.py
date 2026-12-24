#!/usr/bin/env python3
"""
[ru] Визуализация процесса конструирования моста сверхбольшого пролёта.

Проходит те же этапы, что и сценарий (понимание → поиск ролей → перебор
агрегатов «роль → узел графа» → выбор лучшей гипотезы) и рисует каждый шаг:
  * step_00_understanding.png   — понимание задачи (сущности и связи);
  * step_00b_role_search.png    — поиск узлов-аналогов под роли;
  * step_NN_<id>.png            — каждый вариант конструкции с его оценкой;
  * final_solution.png          — выбранная (лучшая) конструкция;
  * contact_sheet.png           — сводная таблица всех кадров;
  * bridge_process.gif          — анимация процесса;
  * index.html                  — галерея;
  * summary.json                — машинная сводка.

[en] Visualise the very-large-span bridge design process: understanding ->
role search -> aggregate enumeration -> best-hypothesis selection, rendering
every step (frames, contact sheet, gif, HTML gallery, JSON summary).

Usage:
    python scripts/run_bridge_long_span_process.py --open
"""

from __future__ import annotations

import argparse
import html
import json
import math
import sys
import textwrap
import webbrowser
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from agi_evolution.domain.entities.knowledge_graph import KnowledgeGraph  # noqa: E402
from agi_evolution.knowledge.hypotheses.bridge_long_span import (  # noqa: E402
    BRIDGE_ROLES_TITLES_ORDER,
    COMPONENT_TITLES,
    CORE_ROLES,
    DEFAULT_TASK,
    ROLE_TITLES,
    BridgeCandidate,
    BridgeRoleDiscovery,
    discover_bridge_roles,
    enumerate_bridge_candidates,
    select_best_bridge_candidate,
)
from agi_evolution.knowledge.understanding import TaskUnderstandingEngine  # noqa: E402

DEFAULT_GRAPH = ROOT / "Docs" / "bridges" / "_extracted" / "bridges_graph.json"

PALETTE = {
    "bg": "#07223a",
    "panel": "#0d3352",
    "grid": "#1c4d77",
    "line": "#d6ecff",
    "muted": "#8fb3d9",
    "accent": "#4fc3f7",
    "good": "#72e08a",
    "warn": "#ffb86c",
    "gold": "#ffd166",
    "bad": "#ff7b72",
    "text": "#e9f4ff",
    "bank": "#25415c",
    "bank_edge": "#33597d",
    "pylon": "#e6eefc",
    "cable": "#7fd3ff",
    "cable2": "#3a89c9",
    "deck": "#d79b5a",
    "hanger": "#b9c7d8",
    "anchor": "#ffd166",
    "girder": "#9a8cff",
}

SHORT_ROLE_TITLES: Dict[str, str] = {
    "pylon": "ПИЛОНЫ",
    "main_cable": "НЕСУЩИЕ КАНАТЫ",
    "anchorage": "НАТЯЖИТЕЛИ/АНКЕРЫ",
    "hanger": "ВАНТЫ-ПОДВЕСКИ",
    "deck": "ПОЛОТНО ПРОЛЁТА",
    "stiffening_girder": "БАЛКА ЖЁСТКОСТИ",
    "foundation": "ФУНДАМЕНТ/УСТОЙ",
    "material": "МАТЕРИАЛ",
}


def wrap(text: str, width: int = 24) -> str:
    words = str(text or "").split()
    if not words:
        return ""
    lines: List[str] = []
    current = words[0]
    for word in words[1:]:
        if len(current) + 1 + len(word) <= width:
            current += " " + word
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return "\n".join(lines)


def _panel(ax: plt.Axes) -> None:
    ax.set_facecolor(PALETTE["panel"])
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    for spine in ax.spines.values():
        spine.set_color(PALETTE["grid"])
        spine.set_linewidth(1.1)


def _header(fig: plt.Figure, task: str, subtitle: str, step_label: str = "") -> None:
    fig.text(0.035, 0.975, "МОСТ СВЕРХБОЛЬШОГО ПРОЛЁТА НА НЕСУЩИХ КАНАТАХ",
             color=PALETTE["accent"], fontsize=15.5, fontweight="bold", va="top")
    if step_label:
        fig.text(0.965, 0.975, step_label, color=PALETTE["gold"], fontsize=13.5,
                 fontweight="bold", ha="right", va="top")
    # [ru] Переносим длинную формулировку задачи, иначе bbox_inches="tight"
    #      растягивает кадр по горизонтали и пропорции ломаются.
    # [en] Wrap the long task string; otherwise bbox_inches="tight" stretches the
    #      frame horizontally and the proportions break.
    lines = textwrap.wrap(" ".join(str(task).split()), width=94) or [""]
    y = 0.930
    for line in lines[:3]:
        fig.text(0.035, y, line, color=PALETTE["text"], fontsize=12.5, va="top")
        y -= 0.030
    for line in (textwrap.wrap(" ".join(str(subtitle).split()), width=104) or [""])[:2]:
        fig.text(0.035, y - 0.006, line, color=PALETTE["muted"], fontsize=11.0, va="top")
        y -= 0.026


# ---------------------------------------------------------------- scene
# [ru] Схема висячего моста в условных координатах; отсутствующие роли
#      заменяются предупреждением, поэтому разные варианты выглядят по-разному.
# [en] Suspension-bridge scene in arbitrary coordinates; absent roles become a
#      warning, so different variants look different.
HALF = 0.85         # половина пролёта
ANCHOR_X = 0.99     # береговой анкер
TOWER = 0.30        # высота пилона над полотном
SAG = 0.10          # провис (доля пролёта)
DECK_Y = 0.0


def _cable_y(x: float) -> float:
    span = 2.0 * HALF
    if abs(x) <= HALF:
        return TOWER - SAG * span * (1.0 - (x / HALF) ** 2)
    t = (abs(x) - HALF) / (ANCHOR_X - HALF)
    return TOWER * (1.0 - t)


def _draw_scene(ax: plt.Axes, candidate: BridgeCandidate, *, caption: str = "") -> None:
    ax.set_facecolor(PALETTE["panel"])
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlim(-1.14, 1.14)
    ax.set_ylim(-0.31, 0.53)
    ax.set_aspect("equal", adjustable="box")
    for spine in ax.spines.values():
        spine.set_color(PALETTE["grid"])
        spine.set_linewidth(1.1)

    roles = candidate.role_nodes

    def present(role: str) -> bool:
        return roles.get(role) is not None

    # Берега (с разрывом по пролёту).
    ax.add_patch(Rectangle((-1.14, -0.31), 1.14 - HALF, 0.31, color=PALETTE["bank"], zorder=1))
    ax.add_patch(Rectangle((HALF, -0.31), 1.14 - HALF, 0.31, color=PALETTE["bank"], zorder=1))
    ax.plot([-1.14, -HALF], [0, 0], color=PALETTE["bank_edge"], lw=1.2, zorder=2)
    ax.plot([HALF, 1.14], [0, 0], color=PALETTE["bank_edge"], lw=1.2, zorder=2)
    ax.text(-1.12, -0.24, "берег", color=PALETTE["muted"], fontsize=9.5, va="bottom")
    ax.text(1.12, -0.24, "берег", color=PALETTE["muted"], fontsize=9.5, ha="right", va="bottom")

    # Пилоны.
    for x in (-HALF, HALF):
        if present("pylon"):
            ax.plot([x, x], [DECK_Y, TOWER], color=PALETTE["pylon"], lw=4.6, zorder=4)
        else:
            ax.plot([x, x], [DECK_Y, TOWER], color=PALETTE["bad"], lw=1.4, ls=":", zorder=3)
    if present("pylon"):
        ax.text(-HALF - 0.02, TOWER + 0.015, "пилон", color=PALETTE["pylon"], fontsize=10.0, ha="right")
        ax.text(HALF + 0.02, TOWER + 0.015, "пилон", color=PALETTE["pylon"], fontsize=10.0)
    else:
        ax.text(0.0, TOWER + 0.02, "нет пилонов", color=PALETTE["bad"], fontsize=11.0, ha="center")

    # Несущий канат (две нити).
    if present("main_cable"):
        xs = np.linspace(-ANCHOR_X, ANCHOR_X, 400)
        ys = [_cable_y(x) for x in xs]
        ax.plot(xs, ys, color=PALETTE["cable"], lw=3.0, zorder=5)
        ax.plot(xs, [y + 0.014 for y in ys], color=PALETTE["cable2"], lw=1.4, ls="--", zorder=5)
        ax.text(0.0, _cable_y(0.0) - 0.03, "два несущих каната", color=PALETTE["cable"],
                fontsize=10.0, ha="center", va="top")
    else:
        ax.text(0.0, 0.16, "нет несущего каната", color=PALETTE["bad"], fontsize=11.5,
                ha="center", fontweight="bold")

    # Ванты-подвески с регулярным шагом.
    if present("hanger") and present("main_cable"):
        n = 12
        step = 2.0 * HALF / n
        p0 = -HALF + 0.5 * step
        xs = [p0 + i * step for i in range(n)]
        for x in xs:
            ax.plot([x, x], [_cable_y(x), DECK_Y], color=PALETTE["hanger"], lw=1.4, zorder=3)
        ax.text(HALF + 0.03, 0.10, "ванты-подвески\n(шаг)", color=PALETTE["hanger"], fontsize=9.5, va="center")

    # Полотно пролёта.
    if present("deck"):
        ax.plot([-HALF, HALF], [DECK_Y, DECK_Y], color=PALETTE["deck"], lw=7, zorder=6)
        ax.text(0.0, DECK_Y - 0.035, "полотно пролёта", color=PALETTE["deck"], fontsize=10.0, ha="center", va="top")
    else:
        ax.plot([-HALF, HALF], [DECK_Y, DECK_Y], color=PALETTE["bad"], lw=1.6, ls=":", zorder=4)
        ax.text(0.0, DECK_Y - 0.05, "нет полотна", color=PALETTE["bad"], fontsize=10.5, ha="center", va="top")

    # Балка жёсткости.
    if present("stiffening_girder"):
        ax.plot([-HALF, HALF], [-0.02, -0.02], color=PALETTE["girder"], lw=2.4, zorder=5)
        ax.text(-HALF - 0.02, -0.045, "балка жёсткости", color=PALETTE["girder"], fontsize=9.2, ha="right", va="top")

    # Береговые натяжители/анкеры.
    if present("anchorage"):
        for x in (-ANCHOR_X, ANCHOR_X):
            ax.add_patch(Rectangle((x - 0.035, -0.01), 0.07, 0.07, color=PALETTE["anchor"], zorder=7))
        ax.text(0.0, -0.15, "натяжители (анкеры) на берегах", color=PALETTE["anchor"],
                fontsize=9.8, ha="center")
    else:
        ax.text(0.0, -0.14, "нет береговых натяжителей — канат не закреплён",
                color=PALETTE["bad"], fontsize=9.8, ha="center")

    # Фундамент.
    if present("foundation"):
        for x in (-HALF, -ANCHOR_X, HALF, ANCHOR_X):
            ax.add_patch(Rectangle((x - 0.05, -0.06), 0.10, 0.06, color=PALETTE["bank_edge"], zorder=2))

    # Подсказка о недостающих критических ролях.
    missing = [role for role in CORE_ROLES if not present(role)]
    if missing:
        titles = ", ".join(SHORT_ROLE_TITLES.get(r, r) for r in missing)
        ax.text(0.0, 0.425, "не хватает: " + titles.lower(), color=PALETTE["warn"],
                fontsize=10.0, ha="center", va="top")

    if caption:
        ax.text(-1.12, 0.44, caption, color=PALETTE["muted"], fontsize=9.8, va="top")


def _draw_panel(ax: plt.Axes, candidate: BridgeCandidate, *, selected: bool) -> None:
    _panel(ax)
    if selected:
        ax.text(0.95, 0.988, "★ ЛУЧШАЯ", color=PALETTE["gold"], fontsize=10.0, fontweight="bold",
                ha="right", va="top",
                bbox=dict(boxstyle="round,pad=0.24", facecolor="#173f64",
                          edgecolor=PALETTE["gold"], linewidth=1.0))
    ax.text(0.05, 0.986, f"ГИПОТЕЗА {candidate.index:02d}", color=PALETTE["accent"],
            fontsize=11.5, fontweight="bold", va="top")
    color = PALETTE["good"] if candidate.satisfactory else PALETTE["warn"]
    ax.text(0.05, 0.946, f"оценка {candidate.score:.4f}", color=color, fontsize=15.5,
            fontweight="bold", va="top")
    ax.text(0.05, 0.892, f"семантика {candidate.semantic_relevance:.3f}", color=PALETTE["muted"],
            fontsize=9.6, va="top")

    y = 0.846
    for role in BRIDGE_ROLES_TITLES_ORDER:
        node = candidate.role_nodes.get(role)
        mark = "•" if node else "×"
        col = PALETTE["text"] if node else PALETTE["bad"]
        title = role if role in CORE_ROLES else f"{role}*"
        ax.text(0.05, y, f"{mark} {title}", color=PALETTE["muted"], fontsize=9.0, va="top")
        ax.text(0.42, y, wrap(node.name, 22) if node else "— нет —", color=col,
                fontsize=9.8, va="top", linespacing=1.12)
        y -= 0.033 + 0.026 * (wrap(node.name, 22).count("\n") if node else 0)

    y -= 0.014
    ax.text(0.05, y, "МОДЕЛЬ ВИСЯЧЕГО МОСТА", color=PALETTE["gold"], fontsize=10.0,
            fontweight="bold", va="top")
    y -= 0.036
    susp = candidate.suspension or {}
    rows = [
        ("относительный провис f/L", f"{susp.get('sag_ratio', 0):.3f}"),
        ("натяжение у пилона T/(w·L)", f"{susp.get('cable_tension_per_span', 0):.3f}"),
        ("длина каната / пролёт", f"{susp.get('cable_length_ratio', 0):.3f}"),
        ("высота пилона / пролёт", f"{susp.get('tower_height_ratio', 0):.3f}"),
    ]
    for title, value in rows:
        ax.text(0.05, y, title, color=PALETTE["muted"], fontsize=8.9, va="top")
        ax.text(0.95, y, value, color=PALETTE["text"], fontsize=9.1, ha="right", va="top")
        y -= 0.030

    y -= 0.012
    ax.text(0.05, y, "Компоненты оценки", color=PALETTE["accent"], fontsize=9.6,
            fontweight="bold", va="top")
    y -= 0.040
    for key, title in COMPONENT_TITLES.items():
        value = float(candidate.components.get(key, 0.0))
        ax.text(0.05, y, title, color=PALETTE["muted"], fontsize=8.6, va="top")
        ax.plot([0.05, 0.95], [y - 0.017, y - 0.017], color=PALETTE["grid"], lw=4.4, solid_capstyle="round")
        ax.plot([0.05, 0.05 + 0.90 * max(0.0, min(1.0, value))], [y - 0.017, y - 0.017],
                color=PALETTE["good"] if value > 0.6 else PALETTE["warn"], lw=4.4, solid_capstyle="round")
        ax.text(0.95, y, f"{value:.2f}", color=PALETTE["text"], fontsize=8.8, ha="right", va="top")
        y -= 0.046


def render_candidate(candidate: BridgeCandidate, *, task: str, total: int,
                     selected: bool, output: Path) -> None:
    fig = plt.figure(figsize=(11.5, 9.6), dpi=150)
    fig.patch.set_facecolor(PALETTE["bg"])
    _header(fig, task, "Этап 3 · перебор вариантов «роль → узел графа» и их оценка",
            f"ВАРИАНТ {candidate.index:02d} / {total:02d}")
    draw_ax = fig.add_axes([0.045, 0.090, 0.50, 0.720])
    info_ax = fig.add_axes([0.575, 0.090, 0.40, 0.720])
    _draw_scene(draw_ax, candidate, caption=f"вариант {candidate.index:02d}/{total:02d}")
    _draw_panel(info_ax, candidate, selected=selected)
    fig.text(0.045, 0.030,
             "Оценка = семантическая близость конкатенации описаний узлов/связей к задаче "
             "+ профильность узлов под роли + реализуемость висячего моста.",
             color=PALETTE["muted"], fontsize=9.0, va="bottom")
    fig.savefig(output, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def render_understanding(understanding, *, task: str, output: Path) -> None:
    fig = plt.figure(figsize=(11.5, 9.6), dpi=150)
    fig.patch.set_facecolor(PALETTE["bg"])
    _header(fig, task, "Этап 1 · анализ формулировки: выделение ключевых сущностей и связей",
            "ПОНИМАНИЕ ЗАДАЧИ")
    left = fig.add_axes([0.045, 0.090, 0.44, 0.720])
    right = fig.add_axes([0.53, 0.090, 0.435, 0.720])
    _panel(left); _panel(right)
    left.text(0.045, 0.965, "КЛЮЧЕВЫЕ СУЩНОСТИ", color=PALETTE["accent"], fontsize=11.5,
              fontweight="bold", va="top")
    y = 0.905
    for entity in understanding.entities[:10]:
        left.text(0.045, y, "•", color=PALETTE["good"], fontsize=12.0, va="top")
        left.text(0.085, y, wrap(entity.name, 26), color=PALETTE["text"], fontsize=11.5, va="top")
        left.text(0.66, y, f"{entity.similarity:.3f} · {entity.node_type}", color=PALETTE["muted"],
                  fontsize=9.8, va="top")
        y -= 0.042 + 0.032 * wrap(entity.name, 26).count("\n")
        if y < 0.08:
            break
    right.text(0.045, 0.965, f"СВЯЗИ ({len(understanding.relations)})", color=PALETTE["accent"],
               fontsize=11.5, fontweight="bold", va="top")
    ry = 0.905
    if not understanding.relations:
        right.text(0.045, ry, "— связи не выявлены", color=PALETTE["bad"], fontsize=11.5, va="top")
    for relation in understanding.relations[:9]:
        right.text(0.045, ry, f"{relation.source} → {relation.target}", color=PALETTE["text"],
                   fontsize=11.0, va="top")
        right.text(0.045, ry - 0.036, f"[{relation.edge_type}] близость {relation.similarity:.3f}",
                   color=PALETTE["muted"], fontsize=9.6, va="top")
        ry -= 0.086
        if ry < 0.14:
            break
    fig.text(0.045, 0.030, "Понимание: эмбеддинг-поиск сущностей и связей (TaskUnderstandingEngine).",
             color=PALETTE["muted"], fontsize=9.0, va="bottom")
    fig.savefig(output, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def render_roles(discovery: BridgeRoleDiscovery, *, task: str, output: Path) -> None:
    fig = plt.figure(figsize=(11.5, 9.6), dpi=150)
    fig.patch.set_facecolor(PALETTE["bg"])
    _header(fig, task, "Этап 2 · поиск в графе знаний узлов-аналогов под роли решения",
            "ПОИСК АНАЛОГОВ")
    roles = list(BRIDGE_ROLES_TITLES_ORDER)
    cols = 4
    for index, role in enumerate(roles):
        r, c = divmod(index, cols)
        x = 0.045 + c * 0.238
        y = 0.470 - r * 0.340
        ax = fig.add_axes([x, y, 0.215, 0.310])
        _panel(ax)
        ax.text(0.06, 0.94, SHORT_ROLE_TITLES.get(role, ROLE_TITLES.get(role, role)),
                color=PALETTE["accent"], fontsize=9.6, fontweight="bold", va="top")
        yy = 0.80
        for candidate in (discovery.candidates.get(role) or [])[:4]:
            adopt = candidate.node_id == (discovery.best.get(role).node_id if discovery.best.get(role) else None)
            col = PALETTE["good"] if adopt else PALETTE["muted"]
            ax.text(0.06, yy, "✓" if adopt else "·", color=col, fontsize=11.5, va="top")
            ax.text(0.16, yy, wrap(candidate.name, 20), color=PALETTE["text"], fontsize=9.4, va="top",
                    linespacing=1.12)
            ax.text(0.16, yy - 0.13, f"{candidate.similarity:.2f}", color=col, fontsize=8.6, va="top")
            yy -= 0.225
        if not discovery.candidates.get(role):
            ax.text(0.06, 0.7, "— не найдено", color=PALETTE["bad"], fontsize=9.6, va="top")
    fig.text(0.045, 0.030, "✓ — узел-аналог, взятый в основу; поиск = эмбеддинг + ключевые слова + профильный тип.",
             color=PALETTE["muted"], fontsize=9.0, va="bottom")
    fig.savefig(output, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def render_final(best: BridgeCandidate, alternatives: Sequence[BridgeCandidate], *,
                 task: str, threshold: float, total: int, satisfactory: int, output: Path) -> None:
    fig = plt.figure(figsize=(11.5, 10.4), dpi=150)
    fig.patch.set_facecolor(PALETTE["bg"])
    _header(fig, task, f"Этап 4 · выбранная гипотеза: {best.label}", "ЛУЧШАЯ ГИПОТЕЗА")
    draw_ax = fig.add_axes([0.045, 0.185, 0.50, 0.625])
    info_ax = fig.add_axes([0.575, 0.185, 0.40, 0.625])
    _draw_scene(draw_ax, best, caption="решение")
    _draw_panel(info_ax, best, selected=True)
    note = fig.add_axes([0.045, 0.012, 0.93, 0.150])
    note.set_axis_off(); note.set_xlim(0, 1); note.set_ylim(0, 1)
    susp = best.suspension or {}
    alts = "; ".join(f"{item.label} — {item.score:.3f}" for item in alternatives[:2])
    blocks = [
        (f"Лучшая гипотеза: {best.label} · оценка {best.score:.4f} "
         f"({'выше' if best.satisfactory else 'ниже'} порога {threshold:.2f}) · "
         f"проверено {total}, прошли порог {satisfactory}.",
         PALETTE["good"] if best.satisfactory else PALETTE["warn"], 11.0, "bold"),
        ("Механизм: " + best.mechanism, PALETTE["text"], 9.6, "normal"),
        (f"Модель: f/L={susp.get('sag_ratio', 0):.3f} · T/(w·L)={susp.get('cable_tension_per_span', 0):.3f} · "
         f"длина каната/пролёт={susp.get('cable_length_ratio', 0):.3f} · "
         f"высота пилона/пролёт={susp.get('tower_height_ratio', 0):.3f}.",
         PALETTE["gold"], 9.4, "normal"),
        ("Ближайшие альтернативы: " + (alts or "—"), PALETTE["muted"], 9.0, "normal"),
    ]
    y = 0.97
    for text, color, size, weight in blocks:
        for line in (textwrap.wrap(" ".join(str(text).split()), width=128) or [""]):
            note.text(0.0, y, line, color=color, fontsize=size, fontweight=weight, va="top")
            y -= 0.145
    fig.savefig(output, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def build_contact_sheet(paths: Sequence[Path], *, task: str, output: Path) -> None:
    if not paths:
        return
    cols = min(3, len(paths))
    rows = math.ceil(len(paths) / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 6.6, rows * 5.6 + 1.0), dpi=95)
    fig.patch.set_facecolor(PALETTE["bg"])
    flat = list(axes.flat) if hasattr(axes, "flat") else [axes]
    for ax in flat:
        ax.set_axis_off()
    for ax, path in zip(flat, paths):
        with Image.open(path) as image:
            ax.imshow(image.convert("RGB"))
        ax.set_axis_off()
    fig.suptitle(f"Процесс конструирования моста: {task}", color=PALETTE["text"], fontsize=15,
                 fontweight="bold", y=0.997)
    fig.tight_layout(rect=[0, 0.02, 1, 0.978])
    fig.savefig(output, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def build_gif(paths: Sequence[Path], *, output: Path, size: Tuple[int, int] = (1600, 1300)) -> None:
    if not paths:
        return
    images = []
    for path in paths:
        with Image.open(path) as image:
            rgb = image.convert("RGB")
            rgb.thumbnail(size, Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", size, PALETTE["bg"])
            canvas.paste(rgb, ((size[0] - rgb.width) // 2, (size[1] - rgb.height) // 2))
            images.append(canvas.convert("P", palette=Image.Palette.ADAPTIVE))
    durations = [1400] * len(images)
    durations[-1] = 4000
    images[0].save(output, save_all=True, append_images=images[1:], duration=durations,
                   loop=0, optimize=False)


def _clean(output_dir: Path) -> None:
    for pattern in ("step_*.png", "final_solution.png", "contact_sheet.png",
                    "bridge_process.gif", "index.html", "summary.json"):
        for path in output_dir.glob(pattern):
            if path.is_file():
                path.unlink()


def build_html(summary: Dict[str, Any], output: Path) -> Path:
    esc = html.escape
    best = dict(summary.get("best") or {})
    cards = []
    for item in summary.get("steps") or []:
        name = Path(str(item.get("frame") or "")).name
        cls = "good" if item.get("satisfactory") else "warn"
        cards.append(f"""
            <a class="card" href="{esc(name)}" target="_blank">
              <img src="{esc(name)}" alt="Вариант {item.get('index')}" loading="lazy">
              <div class="card-body">
                <div><b>#{int(item.get('index') or 0):02d}</b>
                  <span class="badge {cls}">{float(item.get('score') or 0):.4f}</span>
                  <span class="badge muted">сем. {float(item.get('semantic_relevance') or 0):.3f}</span></div>
                <div style="margin-top:5px;font-weight:600;">{esc(str(item.get('label') or ''))}</div>
                <div class="muted" style="margin-top:5px;">{esc(str(item.get('verdict') or ''))}</div>
              </div>
            </a>""")
    gallery = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<title>Мост сверхбольшого пролёта — {esc(str(best.get('label') or ''))}</title><style>
body{{margin:0;padding:24px;background:#07223a;color:#e9f4ff;font-family:system-ui,"DejaVu Sans",sans-serif}}
h1,h2{{color:#4fc3f7}} a{{color:#8fd3ff}}
.panel{{background:#0d3352;border:1px solid #1c4d77;border-radius:12px;padding:16px;margin-bottom:18px}}
.task{{font-size:1.1rem;color:#ffd166}} .muted{{color:#8fb3d9;font-size:.88rem}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(285px,1fr));gap:14px}}
.card{{display:block;text-decoration:none;color:inherit;background:#0b2945;border:1px solid #1c4d77;border-radius:10px;overflow:hidden}}
.card:hover{{border-color:#4fc3f7}} .card img{{width:100%;display:block}} .card-body{{padding:10px}}
.badge{{display:inline-block;padding:2px 8px;border-radius:999px;font-size:.78rem;background:#10395e}}
.badge.good{{color:#72e08a;border:1px solid #72e08a}} .badge.warn{{color:#ffb86c;border:1px solid #ffb86c}}
.badge.muted{{color:#8fb3d9;border:1px solid #1c4d77}}
</style></head><body>
<h1>Мост сверхбольшого пролёта на несущих канатах</h1>
<div class="panel">
  <div class="task">Задача: {esc(str(summary.get('task') or ''))}</div>
  <p>Лучшая гипотеза: <b>{esc(str(best.get('label') or ''))}</b> ·
     оценка <b>{float(best.get('score') or 0):.4f}</b> ·
     семантика {float(best.get('semantic_relevance') or 0):.3f} ·
     порог {float(summary.get('threshold') or 0):.2f} ·
     проверено {int(summary.get('candidates_count') or 0)}, прошли порог {int(summary.get('satisfactory_count') or 0)}.</p>
  <p class="muted">Механизм: {esc(str(best.get('mechanism') or ''))}</p>
  <p class="muted">Граф: {esc(str(summary.get('source') or ''))} · узлов {int((summary.get('graph') or {}).get('nodes') or 0)} ·
     рёбер {int((summary.get('graph') or {}).get('edges') or 0)}</p>
</div>
<div class="panel"><h2>Этапы</h2><div class="grid">
  <a class="card" href="step_00_understanding.png" target="_blank"><img src="step_00_understanding.png" alt="Понимание"><div class="card-body"><b>Этап 1</b> · понимание задачи</div></a>
  <a class="card" href="step_00b_role_search.png" target="_blank"><img src="step_00b_role_search.png" alt="Поиск аналогов"><div class="card-body"><b>Этап 2</b> · поиск узлов-аналогов</div></a>
</div></div>
<div class="panel"><h2>Лучшая гипотеза</h2>
  <a href="final_solution.png" target="_blank"><img src="final_solution.png" style="max-width:100%;border-radius:8px;border:1px solid #1c4d77"></a>
  <p class="muted">{esc(str(best.get('verdict') or ''))}</p></div>
<div class="panel"><h2>Анимация</h2>
  <a href="bridge_process.gif" target="_blank"><img src="bridge_process.gif" style="max-width:100%"></a></div>
<div class="panel"><h2>Все варианты</h2><div class="grid">{''.join(cards)}</div></div>
</body></html>"""
    path = output / "index.html"
    path.write_text(gallery, encoding="utf-8")
    return path


def load_graph(path: Path) -> KnowledgeGraph:
    data = json.loads(path.read_text(encoding="utf-8"))
    return KnowledgeGraph.from_dict(data)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", default=str(DEFAULT_GRAPH))
    parser.add_argument("--task", default=DEFAULT_TASK)
    parser.add_argument("--threshold", type=float, default=0.75)
    parser.add_argument("--max-frames", type=int, default=12)
    parser.add_argument("--output-dir", default=str(ROOT / "png" / "bridge_long_span"))
    parser.add_argument("--open", "--show", dest="open_viewer", action="store_true")
    args = parser.parse_args()

    graph_path = Path(args.graph)
    if not graph_path.is_file():
        print(f"Граф не найден: {graph_path}", file=sys.stderr)
        return 1
    graph = load_graph(graph_path)
    source = str(graph_path)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    _clean(output_dir)

    understanding = TaskUnderstandingEngine(graph).understand(args.task)
    discovery = discover_bridge_roles(graph, args.task, understanding=understanding)
    candidates = enumerate_bridge_candidates(graph, discovery, threshold=args.threshold)
    if not candidates:
        print("Гипотезы не построены — нет подходящих узлов.", file=sys.stderr)
        return 1
    best = select_best_bridge_candidate(candidates)
    assert best is not None
    satisfactory_count = sum(1 for item in candidates if item.satisfactory)

    ordered = list(candidates)
    if args.max_frames and args.max_frames > 0 and len(ordered) > args.max_frames:
        ordered = ordered[: args.max_frames]
        if all(item.id != best.id for item in ordered):
            ordered[-1] = best
    for index, candidate in enumerate(ordered, start=1):
        candidate.index = index

    process_paths: List[Path] = []
    und_path = output_dir / "step_00_understanding.png"
    render_understanding(understanding, task=args.task, output=und_path)
    process_paths.append(und_path)
    roles_path = output_dir / "step_00b_role_search.png"
    render_roles(discovery, task=args.task, output=roles_path)
    process_paths.append(roles_path)

    frame_paths: List[Path] = []
    steps: List[Dict[str, Any]] = []
    for candidate in ordered:
        path = output_dir / f"step_{candidate.index:02d}_{candidate.id}.png"
        render_candidate(candidate, task=args.task, total=len(ordered),
                         selected=(candidate.id == best.id), output=path)
        frame_paths.append(path)
        data = candidate.to_dict()
        data["frame"] = str(path)
        steps.append(data)

    alternatives = [item for item in candidates if item.id != best.id]
    final_path = output_dir / "final_solution.png"
    render_final(best, alternatives, task=args.task, threshold=args.threshold,
                 total=len(candidates), satisfactory=satisfactory_count, output=final_path)

    contact_path = output_dir / "contact_sheet.png"
    build_contact_sheet(process_paths + frame_paths, task=args.task, output=contact_path)
    gif_path = output_dir / "bridge_process.gif"
    build_gif(process_paths + frame_paths + [final_path], output=gif_path)

    summary = {
        "task": args.task,
        "source": source,
        "graph": {"nodes": len(graph.nodes), "edges": len(graph.edges)},
        "threshold": args.threshold,
        "candidates_count": len(candidates),
        "satisfactory_count": satisfactory_count,
        "understanding": understanding.summary(),
        "role_search": discovery.summary(),
        "best": best.to_dict(),
        "process_frames": [str(p) for p in process_paths],
        "frames": [str(p) for p in frame_paths],
        "final_frame": str(final_path),
        "contact_sheet": str(contact_path),
        "gif": str(gif_path),
        "candidates": [c.to_dict() for c in candidates],
        "steps": steps,
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    gallery = build_html(summary, output_dir)
    if args.open_viewer:
        webbrowser.open(gallery.resolve().as_uri())

    print(json.dumps({
        "output_dir": str(output_dir.resolve()),
        "candidates": len(candidates),
        "satisfactory": satisfactory_count,
        "best": {"label": best.label, "score": round(best.score, 4),
                 "semantic": round(best.semantic_relevance, 4),
                 "satisfactory": best.satisfactory},
        "files": ["index.html", "final_solution.png", "contact_sheet.png",
                  "bridge_process.gif", "summary.json"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
