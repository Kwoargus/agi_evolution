#!/usr/bin/env python3
"""
[ru] Сценарий решения задачи ботом: движение парусного судна против ветра.

Прогоняет ту же схему, что и изобретение аэроплана:
  1. анализ текста задачи (понимание: сущности и связи);
  2. поиск в графе знаний узлов-аналогов под роли решения;
  3. генерация гипотез (агрегатов «роль → узел» ) с оценкой семантической
     близости формулировке задачи и реализуемости;
  4. выбор лучшей гипотезы.

Результат: кадры, анимация, HTML-галерея, сводка JSON и запись лучшей
гипотезы в PostgreSQL.

[en] Scenario runner/visualiser for the "sailboat upwind" task using the same
pipeline as the aeroplane invention, and persisting the best hypothesis.

Usage:
    python scripts/run_sailing_upwind.py --graph-id sailing --open
"""

from __future__ import annotations

import argparse
import html
import json
import math
import sys
import webbrowser
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from PIL import Image  # noqa: E402
from matplotlib.patches import Arc  # noqa: E402

from agi_evolution.domain.entities.knowledge_graph import KnowledgeGraph  # noqa: E402
from agi_evolution.domain.entities.knowledge_hypothesis import (  # noqa: E402
    Combination,
    Hypothesis,
    HypothesisStatus,
)
from agi_evolution.knowledge.graphrag import build_seed_knowledge_graph  # noqa: E402
from agi_evolution.knowledge.hypotheses.sailing_upwind import (  # noqa: E402
    COMPONENT_TITLES,
    CORE_ROLES,
    DEFAULT_TASK,
    FEATURE_WEIGHTS,
    ROLE_TITLES,
    SAILING_ROLES_TITLES_ORDER,
    SailingCandidate,
    SailingRoleDiscovery,
    TASK_RELEVANCE_THRESHOLD,
    UpwindPerformance,
    discover_sailing_roles,
    enumerate_sailing_candidates,
    force_diagram,
    select_best_sailing_candidate,
)
from agi_evolution.knowledge.understanding import TaskUnderstandingEngine  # noqa: E402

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
    "water": "#0a2b46",
    "wind": "#9fd0ff",
    "wind2": "#7fe3ff",
    "drive": "#72e08a",
    "drag": "#ffb86c",
    "sail": "#ffe2a8",
}


def wrap(text: str, width: int = 26) -> str:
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


SHORT_ROLE_TITLES: Dict[str, str] = {
    "hull": "КОРПУС",
    "sail": "ПАРУС",
    "keel": "КИЛЬ",
    "maneuver": "ЛАВИРОВКА",
    "lift": "ПОДЪЁМНАЯ СИЛА",
    "apparent_wind": "ВЫМПЕЛЬНЫЙ ВЕТЕР",
    "resultant": "РАВНОДЕЙСТВУЮЩАЯ",
}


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
    fig.text(0.035, 0.965, "ДВИЖЕНИЕ ПАРУСНОГО СУДНА ПРОТИВ ВЕТРА",
             color=PALETTE["accent"], fontsize=11.2, fontweight="bold", va="top")
    if step_label:
        fig.text(0.965, 0.965, step_label, color=PALETTE["gold"], fontsize=10.0,
                 fontweight="bold", ha="right", va="top")
    fig.text(0.035, 0.928, f"Задача: {task}", color=PALETTE["text"], fontsize=11.0, va="top")
    fig.text(0.035, 0.897, subtitle, color=PALETTE["muted"], fontsize=8.8, va="top")


def _diagram(candidate: SailingCandidate) -> Dict[str, Any]:
    """[ru] Векторы (в мировых координатах) для оптимальных углов гипотезы.

    Использует физическую модель ``force_diagram``: курс судна и угол атаки
    паруса берутся из оптимизации (максимум VMG). Если паруса нет — векторы
    нулевые, курс показывается схематично.
    """
    sail_present = candidate.role_nodes.get("sail") is not None
    lift_present = candidate.role_nodes.get("lift") is not None
    keel_present = candidate.role_nodes.get("keel") is not None
    angles = candidate.angles
    if not sail_present or not angles:
        heading = (math.sin(math.radians(45.0)), math.cos(math.radians(45.0)))
        leeward = (heading[1], -heading[0])
        return {
            "heading": heading, "leeward": leeward, "true_wind": (0.0, -1.0),
            "apparent": (0.0, -1.0), "aero": (0.0, 0.0), "keel": (0.0, 0.0),
            "drag": (0.0, 0.0), "thrust": (0.0, 0.0), "scalars": {},
            "sail": sail_present, "lift": lift_present, "keel_present": keel_present,
            "angles": angles,
        }
    performance = UpwindPerformance(
        course_angle_deg=angles["course_angle_deg"],
        attack_deg=angles["attack_deg"],
        apparent_wind_angle_deg=angles["apparent_wind_angle_deg"],
        sail_to_course_deg=angles["sail_to_course_deg"],
        sail_to_true_wind_deg=angles["sail_to_true_wind_deg"],
        boat_speed=angles["boat_speed"],
        drive=angles["drive"],
        leeway_deg=angles["leeway_deg"],
        vmg=angles["vmg"],
    )
    keel_strength = min(1.0, float(candidate.components.get("anti_leeway", 0.0)) / 0.9) if keel_present else 0.0
    diagram = force_diagram(
        performance,
        sail_strength=1.0,
        keel_strength=keel_strength,
        lift_present=lift_present,
    )
    diagram.update({"sail": sail_present, "lift": lift_present,
                    "keel_present": keel_present, "angles": angles})
    return diagram


def _arrow(ax: plt.Axes, start, vec, *, color, scale, lw, zorder=6, ls="-"):
    end = (start[0] + vec[0] * scale, start[1] + vec[1] * scale)
    ax.annotate("", xy=end, xytext=start,
                arrowprops=dict(arrowstyle="-|>", color=color, lw=lw,
                                linestyle=ls, shrinkA=0, shrinkB=0),
                zorder=zorder)
    return end


def _draw_scene(ax: plt.Axes, candidate: SailingCandidate, *, caption: str = "") -> None:
    ax.set_facecolor(PALETTE["panel"])
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlim(-1.75, 1.75)
    ax.set_ylim(-1.05, 1.95)
    ax.set_aspect("equal", adjustable="box")
    for spine in ax.spines.values():
        spine.set_color(PALETTE["grid"])
        spine.set_linewidth(1.1)

    f = _diagram(candidate)
    heading, leeward = f["heading"], f["leeward"]
    boat = (0.0, 0.05)
    scale = 0.55
    angles = candidate.angles or {}

    # --- наветренная цель и требуемый курс (против ветра) ---------------
    target = (0.0, 1.78)
    ax.plot([boat[0], target[0]], [boat[1], target[1]], color=PALETTE["muted"],
            ls=":", lw=1.2, zorder=1)
    ax.annotate("", xy=(0.0, 1.62), xytext=(0.0, 1.42),
                arrowprops=dict(arrowstyle="-|>", color=PALETTE["muted"], lw=1.4), zorder=2)
    ax.text(0.08, 1.80, "наветренная цель\n(нужно идти против ветра)",
            color=PALETTE["muted"], fontsize=6.8, va="top")

    # --- путь лавировки (галсы) ----------------------------------------
    if candidate.role_nodes.get("maneuver") is not None:
        zx = [0.0, 0.40, 0.0, -0.40, 0.0]
        zy = [0.15, 0.55, 0.95, 1.35, 1.70]
        ax.plot(zx, zy, color=PALETTE["accent"], lw=1.5, ls="--", zorder=2)
        ax.text(0.50, 0.95, "лавировка\n(галсы)", color=PALETTE["accent"], fontsize=6.8, va="center")

    # --- истинный ветер (поток сверху вниз) ----------------------------
    tw = f["true_wind"]
    ax.annotate("", xy=(-1.45, 1.45 + tw[1] * 0.55), xytext=(-1.45, 1.45),
                arrowprops=dict(arrowstyle="-|>", color=PALETTE["wind"], lw=2.6), zorder=3)
    ax.text(-1.45, 1.78, "ИСТИННЫЙ\nВЕТЕР", color=PALETTE["wind"], fontsize=7.0,
            ha="center", va="top", fontweight="bold")

    # --- вымпельный ветер (истинный + встречный от хода) ---------------
    aw = f["apparent"]
    ax.annotate("", xy=(1.45 + aw[0] * 0.45, 1.45 + aw[1] * 0.45), xytext=(1.45, 1.45),
                arrowprops=dict(arrowstyle="-|>", color=PALETTE["wind2"], lw=2.0), zorder=3)
    ax.text(1.45, 1.80, "ВЫМПЕЛЬНЫЙ\nВЕТЕР", color=PALETTE["wind2"], fontsize=7.0,
            ha="center", va="top", fontweight="bold")

    # --- корпус судна (вид сверху) -------------------------------------
    hull_local = [(0.34, 0.0), (0.10, 0.15), (-0.32, 0.12), (-0.32, -0.12), (0.10, -0.15)]
    hull = [
        (boat[0] + l * heading[0] + w * leeward[0], boat[1] + l * heading[1] + w * leeward[1])
        for l, w in hull_local
    ]
    ax.fill(*zip(*hull), color=PALETTE["line"], zorder=4)
    ax.plot([boat[0]], [boat[1]], marker="o", color=PALETTE["bg"], ms=3, zorder=5)

    if candidate.role_nodes.get("sail") is not None:
        s_deg = float(angles.get("sail_to_course_deg", 0.0))
        offset = 0.32 * math.tan(math.radians(max(0.0, s_deg))) + 0.02
        p0 = (boat[0] - 0.32 * heading[0] + offset * leeward[0],
              boat[1] - 0.32 * heading[1] + offset * leeward[1])
        p1 = (boat[0] + 0.06 * heading[0], boat[1] + 0.06 * heading[1])
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=PALETTE["sail"], lw=3.2, zorder=5)
        ax.text(p0[0] + 0.02, p0[1] - 0.04, "парус", color=PALETTE["sail"], fontsize=6.8)
    else:
        ax.text(boat[0] + 0.08, boat[1] + 0.20, "нет паруса", color=PALETTE["bad"], fontsize=7.0)
    if candidate.role_nodes.get("keel") is not None:
        k0 = (boat[0] - 0.24 * heading[0], boat[1] - 0.24 * heading[1])
        k1 = (boat[0] + 0.30 * heading[0], boat[1] + 0.30 * heading[1])
        ax.plot([k0[0], k1[0]], [k0[1], k1[1]], color=PALETTE["accent"], lw=1.6, ls="--", zorder=5)
        ax.text(k0[0] - 0.30, k0[1] - 0.05, "киль", color=PALETTE["accent"], fontsize=6.8, ha="right")
    else:
        ax.text(boat[0] - 0.30, boat[1] - 0.05, "нет киля", color=PALETTE["bad"], fontsize=7.0, ha="right")

    # --- силы, действующие на судно ------------------------------------
    origin = (boat[0], boat[1] - 0.02)
    if any(f["aero"]):
        end = _arrow(ax, origin, f["aero"], color=PALETTE["drive"], scale=scale, lw=2.2)
        ax.text(end[0] + 0.03, end[1], "сила на парусе", color=PALETTE["drive"], fontsize=6.6, va="center")
    if any(f["keel"]):
        end = _arrow(ax, origin, f["keel"], color=PALETTE["accent"], scale=scale, lw=1.8)
        ax.text(end[0] - 0.03, end[1], "реакция киля", color=PALETTE["accent"], fontsize=6.6,
                va="center", ha="right")
    end = _arrow(ax, origin, f["drag"], color=PALETTE["drag"], scale=scale, lw=1.6)
    ax.text(end[0] - 0.03, end[1] - 0.05, "сопротивление воды", color=PALETTE["drag"],
            fontsize=6.4, ha="right", va="top")
    end = _arrow(ax, origin, f["thrust"], color=PALETTE["gold"], scale=scale, lw=3.4, zorder=8)
    ax.text(end[0] + 0.05, end[1] + 0.03, "РЕЗУЛЬТИРУЮЩАЯ\nТЯГА", color=PALETTE["gold"],
            fontsize=7.0, fontweight="bold", va="bottom")

    # --- угол курса к истинному ветру (β) ------------------------------
    if angles:
        beta = float(angles["course_angle_deg"])
        ax.add_patch(Arc(boat, 1.0, 1.0, theta1=90.0 - beta, theta2=90.0,
                         color=PALETTE["gold"], lw=1.5, zorder=7))
        mid = math.radians(90.0 - beta / 2.0)
        ax.text(boat[0] + 0.60 * math.cos(mid), boat[1] + 0.60 * math.sin(mid),
                f"β={beta:.0f}°", color=PALETTE["gold"], fontsize=7.4, fontweight="bold",
                ha="center", va="center")
        ax.plot([boat[0], boat[0]], [boat[1], boat[1] + 0.85], color=PALETTE["muted"],
                ls=":", lw=1.0, zorder=1)

    # --- подсказка по ситуации -----------------------------------------
    hint = ""
    if not f["sail"]:
        hint = "Паруса нет — тяга не создаётся."
    elif not f["lift"]:
        hint = "Парус без подъёмной силы работает только на попутном ветре."
    elif not f["keel_present"]:
        hint = "Без киля боковая сила паруса не уравновешена — судно сносит под ветер."
    elif not candidate.role_nodes.get("maneuver"):
        hint = "Без лавировки к наветренной цели систематически не продвинуться."
    if hint:
        ax.text(0.0, -0.98, hint, color=PALETTE["warn"], fontsize=7.0, ha="center", va="bottom")

    if caption:
        ax.text(-1.70, -1.00, caption, color=PALETTE["muted"], fontsize=7.0, va="bottom")


def _draw_panel(ax: plt.Axes, candidate: SailingCandidate, *, selected: bool) -> None:
    _panel(ax)
    if selected:
        ax.text(0.95, 0.985, "★ ЛУЧШАЯ", color=PALETTE["gold"], fontsize=7.4, fontweight="bold",
                ha="right", va="top",
                bbox=dict(boxstyle="round,pad=0.22", facecolor="#173f64",
                          edgecolor=PALETTE["gold"], linewidth=1.0))
    ax.text(0.05, 0.985, f"ГИПОТЕЗА {candidate.index:02d}", color=PALETTE["accent"],
            fontsize=8.2, fontweight="bold", va="top")
    color = PALETTE["good"] if candidate.satisfactory else PALETTE["warn"]
    ax.text(0.05, 0.948, f"оценка {candidate.score:.4f}", color=color, fontsize=11.5,
            fontweight="bold", va="top")
    ax.text(0.05, 0.912, f"семантика {candidate.semantic_relevance:.3f}", color=PALETTE["muted"],
            fontsize=7.0, va="top")

    y = 0.868
    for role in SAILING_ROLES_TITLES_ORDER:
        node = candidate.role_nodes.get(role)
        mark = "•" if node else "×"
        col = PALETTE["text"] if node else PALETTE["bad"]
        title = role if role in CORE_ROLES else f"{role}*"
        ax.text(0.05, y, f"{mark} {title}", color=col, fontsize=7.0, va="top")
        ax.text(0.40, y, wrap(node.name, 24) if node else "— нет —", color=col,
                fontsize=7.3, va="top", linespacing=1.1)
        y -= 0.026 + 0.022 * (wrap(node.name, 24).count("\n") if node else 0)

    y -= 0.010
    ax.text(0.05, y, "НАИВЫГОДНЕЙШИЕ УГЛЫ", color=PALETTE["gold"], fontsize=7.4,
            fontweight="bold", va="top")
    y -= 0.030
    angles = candidate.angles
    if not angles:
        ax.text(0.05, y, "не определены (нет тяги паруса)", color=PALETTE["bad"], fontsize=7.0, va="top")
        y -= 0.026
    else:
        rows = [
            ("курс к истинному ветру β", f"{angles['course_angle_deg']:.1f}°"),
            ("курсовой угол вымп. ветра", f"{angles['apparent_wind_angle_deg']:.1f}°"),
            ("угол атаки паруса α", f"{angles['attack_deg']:.1f}°"),
            ("парус к диаметрали", f"{angles['sail_to_course_deg']:.1f}°"),
            ("парус к истинному ветру", f"{angles['sail_to_true_wind_deg']:.1f}°"),
            ("скорость хода V", f"{angles['boat_speed']:.2f}"),
            ("продвижение к ветру VMG", f"{angles['vmg']:.3f}"),
            ("дрейф (угол сноса)", f"{angles['leeway_deg']:.1f}°"),
        ]
        for title, value in rows:
            ax.text(0.05, y, title, color=PALETTE["muted"], fontsize=6.8, va="top")
            ax.text(0.95, y, value, color=PALETTE["text"], fontsize=6.9, ha="right", va="top")
            y -= 0.0245

    y -= 0.006
    ax.text(0.05, y, "Компоненты оценки", color=PALETTE["accent"], fontsize=7.0,
            fontweight="bold", va="top")
    y -= 0.030
    for key, title in COMPONENT_TITLES.items():
        value = float(candidate.components.get(key, 0.0))
        ax.text(0.05, y, title, color=PALETTE["muted"], fontsize=6.6, va="top")
        ax.plot([0.05, 0.95], [y - 0.014, y - 0.014], color=PALETTE["grid"], lw=3.6, solid_capstyle="round")
        ax.plot([0.05, 0.05 + 0.90 * max(0.0, min(1.0, value))], [y - 0.014, y - 0.014],
                color=PALETTE["good"] if value > 0.6 else PALETTE["warn"], lw=3.6, solid_capstyle="round")
        ax.text(0.95, y, f"{value:.2f}", color=PALETTE["text"], fontsize=6.6, ha="right", va="top")
        y -= 0.036


def render_candidate(candidate: SailingCandidate, *, task: str, threshold: float,
                     total: int, selected: bool, output: Path) -> None:
    fig = plt.figure(figsize=(14.0, 8.7), dpi=110)
    fig.patch.set_facecolor(PALETTE["bg"])
    _header(fig, task, "Генерация гипотез: агрегат «роль → узел графа» и его оценка",
            f"ГИПОТЕЗА {candidate.index:02d} / {total:02d}")
    draw_ax = fig.add_axes([0.035, 0.065, 0.60, 0.80])
    info_ax = fig.add_axes([0.655, 0.065, 0.31, 0.80])
    _draw_scene(draw_ax, candidate, caption=f"гипотеза {candidate.index:02d}/{total:02d}")
    _draw_panel(info_ax, candidate, selected=selected)
    fig.text(0.035, 0.028,
             "Оценка = семантическая близость конкатенации описаний узлов/связей к задаче "
             "+ прозрачная модель реализуемости движения против ветра.",
             color=PALETTE["muted"], fontsize=7.0, va="bottom")
    fig.savefig(output, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def render_understanding(understanding, *, task: str, output: Path) -> None:
    fig = plt.figure(figsize=(14.0, 8.7), dpi=110)
    fig.patch.set_facecolor(PALETTE["bg"])
    _header(fig, task, "Этап 1 · анализ формулировки: выделение ключевых сущностей и связей",
            "ПОНИМАНИЕ ЗАДАЧИ")
    left = fig.add_axes([0.035, 0.065, 0.45, 0.80])
    right = fig.add_axes([0.52, 0.065, 0.445, 0.80])
    _panel(left); _panel(right)
    left.text(0.04, 0.965, "КЛЮЧЕВЫЕ СУЩНОСТИ", color=PALETTE["accent"], fontsize=8.4,
              fontweight="bold", va="top")
    y = 0.915
    for entity in understanding.entities[:10]:
        left.text(0.04, y, "•", color=PALETTE["good"], fontsize=9.0, va="top")
        left.text(0.075, y, wrap(entity.name, 30), color=PALETTE["text"], fontsize=8.8, va="top")
        left.text(0.66, y, f"{entity.similarity:.3f} · {entity.node_type}", color=PALETTE["muted"],
                  fontsize=7.6, va="top")
        y -= 0.030 + 0.026 * wrap(entity.name, 30).count("\n")
        if y < 0.08:
            break
    right.text(0.04, 0.965, f"СВЯЗИ ({len(understanding.relations)})", color=PALETTE["accent"],
               fontsize=8.4, fontweight="bold", va="top")
    ry = 0.915
    if not understanding.relations:
        right.text(0.04, ry, "— связи не выявлены", color=PALETTE["bad"], fontsize=8.4, va="top")
    for relation in understanding.relations[:9]:
        right.text(0.04, ry, f"{relation.source} → {relation.target}", color=PALETTE["text"],
                   fontsize=8.4, va="top")
        right.text(0.04, ry - 0.028, f"[{relation.edge_type}] близость {relation.similarity:.3f}",
                   color=PALETTE["muted"], fontsize=7.2, va="top")
        ry -= 0.066
        if ry < 0.14:
            break
    fig.text(0.035, 0.028, "Понимание: эмбеддинг-поиск сущностей и связей (TaskUnderstandingEngine).",
             color=PALETTE["muted"], fontsize=7.0, va="bottom")
    fig.savefig(output, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def render_roles(discovery: SailingRoleDiscovery, *, task: str, output: Path) -> None:
    fig = plt.figure(figsize=(14.0, 8.7), dpi=110)
    fig.patch.set_facecolor(PALETTE["bg"])
    _header(fig, task, "Этап 2 · поиск в графе знаний узлов-аналогов под роли решения",
            "ПОИСК АНАЛОГОВ")
    roles = list(SAILING_ROLES_TITLES_ORDER)
    cols = 4
    rows = math.ceil(len(roles) / cols)
    for index, role in enumerate(roles):
        r, c = divmod(index, cols)
        x = 0.035 + c * 0.242
        y = 0.735 - r * 0.36
        ax = fig.add_axes([x, y, 0.222, 0.325])
        _panel(ax)
        ax.text(0.05, 0.94, SHORT_ROLE_TITLES.get(role, ROLE_TITLES.get(role, role)), color=PALETTE["accent"],
                fontsize=7.4, fontweight="bold", va="top")
        yy = 0.82
        for candidate in (discovery.candidates.get(role) or [])[:4]:
            adopt = candidate.node_id == (discovery.best.get(role).node_id if discovery.best.get(role) else None)
            col = PALETTE["good"] if adopt else PALETTE["muted"]
            ax.text(0.05, yy, "✓" if adopt else "·", color=col, fontsize=9.0, va="top")
            ax.text(0.14, yy, wrap(candidate.name, 22), color=PALETTE["text"], fontsize=7.4, va="top",
                    linespacing=1.1)
            ax.text(0.14, yy - 0.10, f"{candidate.similarity:.2f}", color=col, fontsize=6.6, va="top")
            yy -= 0.20
        if not discovery.candidates.get(role):
            ax.text(0.05, 0.7, "— не найдено", color=PALETTE["bad"], fontsize=7.4, va="top")
    fig.text(0.035, 0.028, "✓ — узел-аналог, взятый в основу решения; поиск = эмбеддинг + ключевые слова.",
             color=PALETTE["muted"], fontsize=7.0, va="bottom")
    fig.savefig(output, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def render_final(best: SailingCandidate, alternatives: Sequence[SailingCandidate], *,
                 task: str, threshold: float, total: int, satisfactory: int, output: Path) -> None:
    fig = plt.figure(figsize=(14.0, 9.0), dpi=130)
    fig.patch.set_facecolor(PALETTE["bg"])
    _header(fig, task, f"Этап 4 · выбранная гипотеза: {best.label}", "ЛУЧШАЯ ГИПОТЕЗА")
    draw_ax = fig.add_axes([0.035, 0.11, 0.60, 0.77])
    info_ax = fig.add_axes([0.655, 0.11, 0.31, 0.77])
    _draw_scene(draw_ax, best, caption="решение")
    _draw_panel(info_ax, best, selected=True)
    note = fig.add_axes([0.035, 0.012, 0.93, 0.10])
    note.set_axis_off(); note.set_xlim(0, 1); note.set_ylim(0, 1)
    note.text(0.0, 0.96, f"Лучшая гипотеза: {best.label} · оценка {best.score:.4f} "
                         f"({'выше' if best.satisfactory else 'ниже'} порога {threshold:.2f}) · "
                         f"проверено {total}, прошли порог {satisfactory}.",
              color=PALETTE["good"] if best.satisfactory else PALETTE["warn"], fontsize=8.6,
              fontweight="bold", va="top")
    note.text(0.0, 0.66, "Механизм: " + best.mechanism, color=PALETTE["text"], fontsize=7.6, va="top")
    if best.angles:
        ang = best.angles
        note.text(
            0.0, 0.40,
            f"Наивыгоднейшие углы: курс к истинному ветру β={ang['course_angle_deg']:.1f}° · "
            f"угол атаки паруса α={ang['attack_deg']:.1f}° (по вымпельному ветру "
            f"{ang['apparent_wind_angle_deg']:.1f}°) · парус к диаметрали "
            f"{ang['sail_to_course_deg']:.1f}° · парус к истинному ветру "
            f"{ang['sail_to_true_wind_deg']:.1f}° · V={ang['boat_speed']:.2f} · VMG={ang['vmg']:.3f}.",
            color=PALETTE["gold"], fontsize=7.4, va="top")
    alts = "; ".join(f"{item.label} — {item.score:.3f}" for item in alternatives[:2])
    note.text(0.0, 0.12, "Ближайшие альтернативы: " + (alts or "—"), color=PALETTE["muted"],
              fontsize=7.0, va="top")
    fig.savefig(output, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def build_contact_sheet(paths: Sequence[Path], *, task: str, output: Path) -> None:
    if not paths:
        return
    cols = min(4, len(paths))
    rows = math.ceil(len(paths) / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 6.4, rows * 4.2 + 1.0), dpi=90)
    fig.patch.set_facecolor(PALETTE["bg"])
    flat = list(axes.flat) if hasattr(axes, "flat") else [axes]
    for ax in flat:
        ax.set_axis_off()
    for ax, path in zip(flat, paths):
        with Image.open(path) as image:
            ax.imshow(image.convert("RGB"))
        ax.set_axis_off()
    fig.suptitle(f"Гипотезы решения: {task}", color=PALETTE["text"], fontsize=13,
                 fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0.02, 1, 0.975])
    fig.savefig(output, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def build_gif(paths: Sequence[Path], *, output: Path, size: Tuple[int, int] = (1120, 688)) -> None:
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
    durations = [1100] * len(images)
    durations[-1] = 3600
    images[0].save(output, save_all=True, append_images=images[1:], duration=durations,
                   loop=0, optimize=False)


def _clean(output_dir: Path) -> None:
    for pattern in ("step_*.png", "final_solution.png", "contact_sheet.png",
                    "sailing_process.gif", "index.html", "summary.json"):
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
              <img src="{esc(name)}" alt="Гипотеза {item.get('index')}" loading="lazy">
              <div class="card-body">
                <div><b>#{int(item.get('index') or 0):02d}</b>
                  <span class="badge {cls}">{float(item.get('score') or 0):.4f}</span>
                  <span class="badge muted">сем. {float(item.get('semantic_relevance') or 0):.3f}</span></div>
                <div style="margin-top:5px;font-weight:600;">{esc(str(item.get('label') or ''))}</div>
                <div class="muted" style="margin-top:5px;">{esc(str(item.get('verdict') or ''))}</div>
              </div>
            </a>""")
    gallery = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<title>Лодка против ветра — {esc(str(best.get('label') or ''))}</title><style>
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
<h1>Движение парусного судна против ветра</h1>
<div class="panel">
  <div class="task">Задача: {esc(str(summary.get('task') or ''))}</div>
  <p>Лучшая гипотеза: <b>{esc(str(best.get('label') or ''))}</b> ·
     оценка <b>{float(best.get('score') or 0):.4f}</b> ·
     семантика {float(best.get('semantic_relevance') or 0):.3f} ·
     порог {float(summary.get('threshold') or 0):.2f} ·
     проверено {int(summary.get('candidates_count') or 0)}, прошли порог {int(summary.get('satisfactory_count') or 0)}.</p>
  <p class="muted">Механизм: {esc(str(best.get('mechanism') or ''))}</p>
  <p class="muted">Граф: {esc(str(summary.get('source') or ''))} · узлов {int((summary.get('graph') or {}).get('nodes') or 0)} ·
     гипотеза сохранена в БД: {esc(str(summary.get('saved') or '—'))}</p>
</div>
<div class="panel"><h2>Этапы</h2><div class="grid">
  <a class="card" href="step_00_understanding.png" target="_blank"><img src="step_00_understanding.png" alt="Понимание"><div class="card-body"><b>Этап 1</b> · понимание задачи</div></a>
  <a class="card" href="step_00b_role_search.png" target="_blank"><img src="step_00b_role_search.png" alt="Поиск аналогов"><div class="card-body"><b>Этап 2</b> · поиск узлов-аналогов</div></a>
</div></div>
<div class="panel"><h2>Лучшая гипотеза</h2>
  <a href="final_solution.png" target="_blank"><img src="final_solution.png" style="max-width:100%;border-radius:8px;border:1px solid #1c4d77"></a>
  <p class="muted">{esc(str(best.get('verdict') or ''))}</p></div>
<div class="panel"><h2>Анимация</h2>
  <a href="sailing_process.gif" target="_blank"><img src="sailing_process.gif" style="max-width:100%"></a></div>
<div class="panel"><h2>Все гипотезы</h2><div class="grid">{''.join(cards)}</div></div>
</body></html>"""
    path = output / "index.html"
    path.write_text(gallery, encoding="utf-8")
    return path


def load_graph(from_db: bool, graph_id: str) -> Tuple[KnowledgeGraph, str]:
    if from_db:
        try:
            from agi_evolution.infrastructure.repositories.knowledge_graph_repository import (
                PostgresKnowledgeGraphRepository,
            )
            repo = PostgresKnowledgeGraphRepository()
            try:
                graph = repo.load_graph(graph_id)
            finally:
                repo.close()
            if graph is not None and graph.nodes:
                return graph, f"PostgreSQL:{graph_id}"
            print("[warn] граф отсутствует в PostgreSQL; использую seed", file=sys.stderr)
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] PostgreSQL недоступен ({exc}); использую seed", file=sys.stderr)
    return build_seed_knowledge_graph(), "seed graph"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", default=DEFAULT_TASK)
    parser.add_argument("--graph-id", default="sailing")
    parser.add_argument("--seed-graph", action="store_true")
    parser.add_argument("--threshold", type=float, default=TASK_RELEVANCE_THRESHOLD)
    parser.add_argument("--max-frames", type=int, default=0)
    parser.add_argument("--output-dir", default=str(ROOT / "png" / "sailing_upwind"))
    parser.add_argument("--no-save", action="store_true", help="Не сохранять гипотезу в БД")
    parser.add_argument("--open", "--show", dest="open_viewer", action="store_true")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    _clean(output_dir)

    graph, source = load_graph(not args.seed_graph, args.graph_id)

    # Этап 1 — понимание задачи.
    understanding = TaskUnderstandingEngine(graph).understand(args.task)
    # Этап 2 — поиск узлов-аналогов под роли.
    discovery = discover_sailing_roles(graph, args.task, understanding=understanding)
    # Этап 3 — генерация гипотез со оценкой.
    candidates = enumerate_sailing_candidates(graph, discovery, threshold=args.threshold)
    if not candidates:
        print("Гипотезы не построены — нет подходящих узлов.", file=sys.stderr)
        return 1
    # Этап 4 — выбор лучшей.
    best = select_best_sailing_candidate(candidates)
    assert best is not None
    satisfactory_count = sum(1 for item in candidates if item.satisfactory)

    ordered = list(candidates)
    if args.max_frames and args.max_frames > 0:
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
    for index, candidate in enumerate(ordered, start=1):
        path = output_dir / f"step_{index:02d}_{candidate.id}.png"
        render_candidate(candidate, task=args.task, threshold=args.threshold, total=len(ordered),
                         selected=(candidate.id == best.id), output=path)
        frame_paths.append(path)
        data = candidate.to_dict()
        data["frame"] = str(path)
        data["index"] = index
        steps.append(data)

    alternatives = [item for item in candidates if item.id != best.id]
    final_path = output_dir / "final_solution.png"
    render_final(best, alternatives, task=args.task, threshold=args.threshold,
                 total=len(candidates), satisfactory=satisfactory_count, output=final_path)

    contact_path = output_dir / "contact_sheet.png"
    build_contact_sheet(process_paths + frame_paths, task=args.task, output=contact_path)
    gif_path = output_dir / "sailing_process.gif"
    build_gif(process_paths + frame_paths + [final_path], output=gif_path)

    saved = "не сохранялась"
    if not args.no_save:
        try:
            from agi_evolution.infrastructure.repositories.knowledge_graph_repository import (
                PostgresKnowledgeGraphRepository,
            )
            nodes = [graph.nodes[node_id] for node_id in best.node_ids if node_id in graph.nodes]
            combination = Combination(
                id=f"combo-{best.id}",
                nodes=nodes,
                metadata={"roles": {r: (c.name if c else None) for r, c in best.role_nodes.items()}},
            )
            hypothesis = Hypothesis(
                id=f"hyp-{best.id}",
                task_description=args.task,
                source_combination=combination,
                description=best.mechanism,
                predicted_score=best.score,
                relevance_score=best.semantic_relevance,
                status=HypothesisStatus.PROPOSED,
                metadata={
                    "roles": {r: (c.to_dict() if c else None) for r, c in best.role_nodes.items()},
                    "components": best.components,
                    "angles": best.angles,
                    "links": list(best.links),
                    "label": best.label,
                    "verdict": best.verdict,
                },
            )
            repo = PostgresKnowledgeGraphRepository()
            try:
                repo.save_hypothesis(hypothesis, graph_id=args.graph_id, trace={
                    "found": True,
                    "task": args.task,
                    "score": best.score,
                    "relevance_score": best.semantic_relevance,
                    "label": best.label,
                    "roles": {r: (c.name if c else None) for r, c in best.role_nodes.items()},
                    "angles": best.angles,
                })
            finally:
                repo.close()
            saved = f"graph_id={args.graph_id}, hypothesis_id={hypothesis.id}"
        except Exception as exc:  # noqa: BLE001
            saved = f"ошибка сохранения: {type(exc).__name__}: {exc}"
            print(f"[warn] {saved}", file=sys.stderr)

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
        "saved": saved,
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
        "source": source,
        "candidates": len(candidates),
        "satisfactory": satisfactory_count,
        "best": {"label": best.label, "score": round(best.score, 4),
                 "semantic": round(best.semantic_relevance, 4),
                 "satisfactory": best.satisfactory},
        "saved": saved,
        "files": ["index.html", "final_solution.png", "contact_sheet.png",
                  "sailing_process.gif", "summary.json"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
