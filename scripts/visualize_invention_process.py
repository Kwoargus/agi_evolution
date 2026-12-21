#!/usr/bin/env python3
"""
[ru] Итеративный перебор агрегатов узлов графа знаний для задачи о полёте.

Скрипт загружает граф знаний (PostgreSQL или seed), добавляет в рабочую копию
недостающие примитивы словаря (воздушный шар, конная упряжка, паровой
двигатель, воздушный змей, большой воздушный змей, резиномотор; ДВС и
воздушный винт переиспользуются из графа), систематически перебирает
комбинации «несущая схема × силовая установка × движитель», оценивает
реализуемость каждой комбинации и рисует узнаваемый эскиз агрегата.

Результаты сохраняются в каталог:
  * step_XX_<id>.png      — кадр очередного проверенного кандидата;
  * final_solution.png    — выбранный лучший агрегат;
  * contact_sheet.png     — общий лист всех проверенных кандидатов;
  * invention_process.gif — анимация перебора;
  * process_summary.json  — полная сводка с оценками и разбором;
  * index.html            — HTML-галерея.

[en] Iterative enumeration of knowledge-graph aggregate combinations for a
flight task: each candidate is composed from primitive nodes, scored for
feasibility, drawn recognisably, and the best aggregate is selected.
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
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

from agi_evolution.domain.entities.knowledge_graph import KnowledgeGraph
from agi_evolution.knowledge.flight_primitives import (
    MOTOR_KEYS,
    PLATFORM_KEYS,
    prepare_flight_graph,
)
from agi_evolution.knowledge.graphrag import build_seed_knowledge_graph
from agi_evolution.knowledge.hypotheses.aggregate_search import (
    COMPONENT_TITLES,
    FEATURE_WEIGHTS,
    TASK_RELEVANCE_THRESHOLD,
    AggregateCandidate,
    enumerate_aggregate_candidates,
    select_best_aggregate,
)
from agi_evolution.knowledge.hypotheses.role_discovery import (
    ROLE_ORDER,
    ROLE_TITLES,
    SOURCE_TITLES,
    RoleDiscovery,
    discover_flight_roles,
    role_provenance,
)
from blueprint_art import draw_aggregate_scene

DEFAULT_TASK = (
    "Разработать устройство для перемещения человека по воздуху "
    "в выбранном направлении"
)

PALETTE = {
    "bg": "#081f36",
    "panel": "#0d2f4f",
    "panel2": "#10395e",
    "grid": "#1c4d77",
    "line": "#d6ecff",
    "muted": "#8fb3d9",
    "accent": "#4fc3f7",
    "good": "#72e08a",
    "warn": "#ffb86c",
    "gold": "#ffd166",
    "bad": "#ff7b72",
    "text": "#e9f4ff",
    "purple": "#c5a3ff",
}

MOTOR_DRAW_KIND = {
    "none": "",
    "horse_team": "horse_team",
    "steam_engine": "steam_engine",
    "rubber_motor": "rubber_motor",
    "ice": "engine",
}


# --------------------------------------------------------------------- helpers
def wrap_text(text: str, width: int = 18) -> str:
    """[ru] Аккуратная переноска подписи по словам."""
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


def load_graph(from_db: bool, graph_id: str) -> Tuple[KnowledgeGraph, str]:
    if from_db:
        try:
            from agi_evolution.infrastructure.repositories.knowledge_graph_repository import (  # noqa: E402
                PostgresKnowledgeGraphRepository,
            )

            repo = PostgresKnowledgeGraphRepository()
            try:
                graph = repo.load_graph(graph_id)
            finally:
                close = getattr(repo, "close", None)
                if callable(close):
                    close()
            if graph is not None and graph.nodes:
                return graph, f"PostgreSQL:{graph_id}"
            print("[warn] graph is absent in PostgreSQL; using seed graph", file=sys.stderr)
        except Exception as exc:  # pragma: no cover - depends on live DB
            print(f"[warn] PostgreSQL unavailable ({exc}); using seed graph", file=sys.stderr)
    return build_seed_knowledge_graph(), "seed graph"


def draw_header(
    fig: plt.Figure,
    task: str,
    *,
    subtitle: str,
    source: str,
    step_label: str = "",
) -> None:
    fig.text(
        0.035,
        0.968,
        "ПЕРЕБОР АГРЕГАТОВ УЗЛОВ ГРАФА ЗНАНИЙ",
        color=PALETTE["accent"],
        fontsize=11.2,
        fontweight="bold",
        va="top",
    )
    if step_label:
        fig.text(
            0.965,
            0.968,
            step_label,
            color=PALETTE["gold"],
            fontsize=10.0,
            fontweight="bold",
            ha="right",
            va="top",
        )
    fig.text(
        0.035,
        0.930,
        f"Задача: {task}",
        color=PALETTE["text"],
        fontsize=11.5,
        va="top",
    )
    fig.text(
        0.035,
        0.898,
        f"{subtitle}  ·  граф: {source}",
        color=PALETTE["muted"],
        fontsize=8.8,
        va="top",
    )


def _panel(ax: plt.Axes) -> None:
    ax.set_facecolor(PALETTE["panel"])
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    for spine in ax.spines.values():
        spine.set_color(PALETTE["grid"])
        spine.set_linewidth(1.1)


def render_understanding_frame(
    discovery: RoleDiscovery,
    *,
    task: str,
    source: str,
    output_path: Path,
) -> None:
    """[ru] Кадр этапа понимания задачи: сущности, связи, уточнения."""
    understanding = discovery.understanding
    fig = plt.figure(figsize=(14.0, 8.7), dpi=110)
    fig.patch.set_facecolor(PALETTE["bg"])
    draw_header(
        fig,
        task,
        subtitle=(
            "Этап 1 · анализ формулировки: выделение ключевых сущностей "
            "и связей между ними"
        ),
        source=source,
        step_label="ПОНИМАНИЕ ЗАДАЧИ",
    )
    left = fig.add_axes([0.035, 0.065, 0.455, 0.80])
    right = fig.add_axes([0.525, 0.065, 0.44, 0.80])
    _panel(left)
    _panel(right)

    # ---- left: formulation + entities -----------------------------------
    left.text(
        0.04, 0.965, "ВХОДНАЯ ФОРМУЛИРОВКА",
        color=PALETTE["accent"], fontsize=8.4, fontweight="bold", va="top",
    )
    left.text(
        0.04, 0.922, wrap_text(understanding.task, 48),
        color=PALETTE["text"], fontsize=9.6, va="top", linespacing=1.28,
    )
    y = 0.822
    if understanding.clarified_task != understanding.task:
        left.text(
            0.04, y, "УТОЧНЁННАЯ ФОРМУЛИРОВКА",
            color=PALETTE["warn"], fontsize=8.0, fontweight="bold", va="top",
        )
        left.text(
            0.04, y - 0.040, wrap_text(understanding.clarified_task, 48),
            color=PALETTE["text"], fontsize=8.6, va="top", linespacing=1.25,
        )
        y -= 0.040 * (wrap_text(understanding.clarified_task, 48).count("\n") + 2) + 0.030
    else:
        left.text(
            0.04, y, "Уточнения не требуются: сущности и связи найдены.",
            color=PALETTE["good"], fontsize=8.2, va="top",
        )
        y -= 0.052

    left.text(
        0.04, y, f"КЛЮЧЕВЫЕ СУЩНОСТИ ({len(understanding.entities)})",
        color=PALETTE["accent"], fontsize=8.4, fontweight="bold", va="top",
    )
    y -= 0.050
    if not understanding.entities:
        left.text(
            0.04, y, "— сущности не найдены в графе знаний",
            color=PALETTE["bad"], fontsize=8.4, va="top",
        )
        y -= 0.045
    for entity in understanding.entities[:9]:
        color = PALETTE["good"] if entity.source == "semantic" else PALETTE["warn"]
        left.text(
            0.04, y, "•", color=color, fontsize=9.0, va="top",
        )
        left.text(
            0.075, y, wrap_text(entity.name, 26),
            color=PALETTE["text"], fontsize=9.0, va="top",
        )
        left.text(
            0.62, y, f"{entity.similarity:.3f}  ·  {entity.node_type}",
            color=PALETTE["muted"], fontsize=8.0, va="top", ha="left",
        )
        y -= 0.030 + 0.026 * (wrap_text(entity.name, 26).count("\n"))
        if y < 0.075:
            break

    # ---- right: relations + questions -----------------------------------
    right.text(
        0.04, 0.965, f"СВЯЗИ МЕЖДУ СУЩНОСТЯМИ ({len(understanding.relations)})",
        color=PALETTE["accent"], fontsize=8.4, fontweight="bold", va="top",
    )
    ry = 0.918
    if not understanding.relations:
        right.text(
            0.04, ry, "— связи между найденными сущностями не выявлены",
            color=PALETTE["bad"], fontsize=8.4, va="top",
        )
        ry -= 0.045
    for relation in understanding.relations[:8]:
        right.text(
            0.04, ry, f"{relation.source} → {relation.target}",
            color=PALETTE["text"], fontsize=8.6, va="top",
        )
        right.text(
            0.04, ry - 0.030,
            f"[{relation.edge_type}]  близость {relation.similarity:.3f}  "
            f"·  вес {relation.weight:.2f}",
            color=PALETTE["muted"], fontsize=7.6, va="top",
        )
        ry -= 0.072
        if ry < 0.20:
            break

    if understanding.questions:
        right.text(
            0.04, 0.20, "ВОПРОСЫ ПОЛЬЗОВАТЕЛЮ (нужны уточнения)",
            color=PALETTE["warn"], fontsize=8.2, fontweight="bold", va="top",
        )
        qy = 0.158
        for question in understanding.questions[:3]:
            right.text(
                0.04, qy, "? " + wrap_text(question, 44).replace("\n", "\n  "),
                color=PALETTE["text"], fontsize=8.0, va="top", linespacing=1.2,
            )
            qy -= 0.040
    else:
        right.text(
            0.04, 0.16,
            "Дополнительных вопросов нет: задача понята "
            "из сущностей и связей графа.",
            color=PALETTE["good"], fontsize=8.0, va="top",
        )

    fig.text(
        0.035, 0.030,
        "Понимание выполняется движком TaskUnderstandingEngine: эмбеддинг-поиск "
        "сущностей и связей, keyword-поиск как вспомогательный; уточнения — только "
        "при нехватке данных.",
        color=PALETTE["muted"], fontsize=7.2, va="bottom",
    )
    fig.savefig(output_path, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def render_role_search_frame(
    discovery: RoleDiscovery,
    *,
    provenance: Dict[str, Dict[str, Any]],
    task: str,
    source: str,
    output_path: Path,
) -> None:
    """[ru] Кадр поиска узлов-кандидатов под роли агрегата."""
    fig = plt.figure(figsize=(14.0, 8.7), dpi=110)
    fig.patch.set_facecolor(PALETTE["bg"])
    draw_header(
        fig,
        task,
        subtitle=(
            "Этап 2 · поиск узлов-кандидатов в графе знаний по ролям агрегата "
            "(несущая схема × силовая установка × движитель)"
        ),
        source=source,
        step_label="ПОИСК УЗЛОВ",
    )

    columns = list(ROLE_ORDER)
    left_margin = 0.035
    width = 0.30
    gap = 0.0175
    for index, role in enumerate(columns):
        x = left_margin + index * (width + gap)
        ax = fig.add_axes([x, 0.145, width, 0.72])
        _panel(ax)
        title = ROLE_TITLES.get(role, role).upper()
        ax.text(
            0.05, 0.965, title, color=PALETTE["accent"],
            fontsize=8.8, fontweight="bold", va="top",
        )
        candidates = list(discovery.candidates.get(role) or [])
        y = 0.905
        if not candidates:
            ax.text(
                0.05, y, "— кандидаты не найдены", color=PALETTE["bad"],
                fontsize=8.2, va="top",
            )
            continue
        shown = 0
        for candidate in candidates:
            if shown >= 7 or y < 0.07:
                break
            info = provenance.get(candidate.primitive_key, {})
            adopted = bool(info.get("adopted"))
            color = PALETTE["good"] if adopted else PALETTE["muted"]
            mark = "✓" if adopted else "·"
            ax.text(0.05, y, mark, color=color, fontsize=10.0, va="top")
            ax.text(
                0.115, y, wrap_text(candidate.name, 26),
                color=PALETTE["text"] if adopted else PALETTE["muted"],
                fontsize=8.8, va="top", linespacing=1.15,
            )
            ax.text(
                0.115, y - 0.030 - 0.026 * wrap_text(candidate.name, 26).count("\n"),
                f"{candidate.similarity:.3f} · "
                f"{SOURCE_TITLES.get(candidate.source, candidate.source)}",
                color=color, fontsize=7.2, va="top",
            )
            y -= 0.030 + 0.026 * wrap_text(candidate.name, 26).count("\n") + 0.062
            shown += 1

    fig.text(
        0.035, 0.100,
        "✓ — узел взят в агрегат: найден по имени/псевдониму в графе или выделен "
        "на этапе понимания;  · — рассмотренный, но не подставленный кандидат.",
        color=PALETTE["text"], fontsize=8.2, va="top",
    )
    overlay_note = ", ".join(
        info["name"] for info in provenance.values()
        if info.get("source") == "vocabulary_overlay"
    )
    fig.text(
        0.035, 0.062,
        "Роли без узла в графе заполняются из словаря примитивов"
        + (f": {overlay_note}." if overlay_note else "."),
        color=PALETTE["muted"], fontsize=7.6, va="top",
    )
    fig.text(
        0.035, 0.028,
        "Решения о ролях подтверждаются точным совпадением имени, поэтому "
        "слабые семантические совпадения не искажают агрегат.",
        color=PALETTE["muted"], fontsize=7.2, va="bottom",
    )
    fig.savefig(output_path, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def _draw_gauge(ax: plt.Axes, y: float, value: float, threshold: float) -> None:
    ax.plot([0.06, 0.94], [y, y], color=PALETTE["grid"], lw=8, solid_capstyle="round")
    filled = max(0.0, min(1.0, float(value)))
    color = PALETTE["good"] if filled > threshold else PALETTE["warn"]
    ax.plot(
        [0.06, 0.06 + 0.88 * filled], [y, y],
        color=color, lw=8, solid_capstyle="round",
    )
    threshold_x = 0.06 + 0.88 * max(0.0, min(1.0, threshold))
    ax.plot(
        [threshold_x, threshold_x], [y - 0.026, y + 0.026],
        color=PALETTE["bad"], lw=1.8,
    )
    marker_x = 0.06 + 0.88 * filled
    ax.scatter(
        [marker_x], [y], s=40, color=PALETTE["line"], zorder=5,
        edgecolors=PALETTE["bg"],
    )
    ax.text(0.06, y - 0.040, "0", color=PALETTE["muted"], fontsize=7.2, va="top")
    ax.text(0.94, y - 0.040, "1", color=PALETTE["muted"], fontsize=7.2, ha="right", va="top")
    ax.text(
        threshold_x, y + 0.022, f"порог {threshold:.2f}",
        color=PALETTE["bad"], fontsize=7.1, ha="center", va="bottom",
    )


def _draw_candidate_panel(
    ax: plt.Axes,
    candidate: AggregateCandidate,
    *,
    selected: bool = False,
    threshold: float,
) -> None:
    ax.set_facecolor(PALETTE["panel"])
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    for spine in ax.spines.values():
        spine.set_color(PALETTE["grid"])
        spine.set_linewidth(1.1)

    if selected:
        ax.text(
            0.94, 0.972, "★ ЛУЧШИЙ", color=PALETTE["gold"], fontsize=7.6,
            fontweight="bold", va="top", ha="right",
            bbox=dict(
                boxstyle="round,pad=0.25", facecolor="#173f64",
                edgecolor=PALETTE["gold"], linewidth=1.0,
            ),
            zorder=8,
        )

    y = 0.962
    ax.text(
        0.06, y, f"КАНДИДАТ {candidate.enumeration_index:02d}",
        color=PALETTE["accent"], fontsize=8.4, fontweight="bold", va="top",
    )
    y -= 0.042
    label = wrap_text(candidate.combination_label, 31)
    ax.text(
        0.06, y, label, color=PALETTE["text"], fontsize=10.6,
        fontweight="bold", va="top", linespacing=1.19,
    )
    y -= 0.0325 * (label.count("\n") + 1) + 0.020

    score_color = PALETTE["good"] if candidate.satisfactory else PALETTE["warn"]
    ax.text(0.06, y, "Оценка реализуемости", color=PALETTE["muted"], fontsize=7.2, va="top")
    ax.text(
        0.06, y - 0.034, f"{candidate.score:.4f}",
        color=score_color, fontsize=20.0, fontweight="bold", va="top",
    )
    status = "выше порога" if candidate.satisfactory else "ниже порога"
    ax.text(
        0.56, y - 0.017, status, color=score_color, fontsize=7.8,
        fontweight="bold", va="top",
    )
    ax.text(
        0.56, y - 0.040,
        f"порог {threshold:.2f}" + (" · годен" if candidate.satisfactory else " · слабый"),
        color=PALETTE["muted"], fontsize=6.8, va="top",
    )
    _draw_gauge(ax, y - 0.108, candidate.score, threshold)
    y -= 0.180

    ax.text(
        0.06, y, "Разбор оценки (компонент × вес = вклад)",
        color=PALETTE["accent"], fontsize=7.6, fontweight="bold", va="top",
    )
    y -= 0.034
    for key in ("lift", "power", "drive", "compatibility", "control"):
        raw = float(candidate.breakdown.get(key, 0.0))
        weight = float(FEATURE_WEIGHTS.get(key, 0.0))
        contribution = float(candidate.weighted.get(key, raw * weight))
        title = COMPONENT_TITLES.get(key, key)
        ax.text(0.06, y, title, color=PALETTE["text"], fontsize=6.5, va="top")
        ax.text(
            0.94, y,
            f"{raw:.2f} × {weight:.2f} = {contribution:.3f}",
            color=PALETTE["muted"], fontsize=6.3, ha="right", va="top",
        )
        bar_y = y - 0.018
        ax.plot([0.06, 0.94], [bar_y, bar_y], color=PALETTE["grid"], lw=3.0, solid_capstyle="round")
        bar_color = PALETTE["good"] if raw >= 0.70 else (PALETTE["accent"] if raw >= 0.35 else PALETTE["warn"])
        ax.plot(
            [0.06, 0.06 + 0.88 * max(0.0, min(1.0, raw))],
            [bar_y, bar_y], color=bar_color, lw=3.0, solid_capstyle="round",
        )
        y -= 0.040

    y -= 0.004
    ax.text(0.06, y, "Состав агрегата", color=PALETTE["accent"], fontsize=7.6, fontweight="bold", va="top")
    y -= 0.028
    node_text = wrap_text(" · ".join(candidate.node_names), 43)
    ax.text(
        0.06, y, node_text, color=PALETTE["text"], fontsize=6.5,
        va="top", linespacing=1.22,
    )
    y -= 0.022 * (node_text.count("\n") + 1) + 0.005
    if candidate.links:
        link_parts = [
            f"{link['source']} → {link['target']} ({link['relation']})"
            for link in candidate.links
        ]
        link_text = wrap_text("; ".join(link_parts), 47)
        max_link_lines = 3
        lines = link_text.split("\n")
        if len(lines) > max_link_lines:
            lines = lines[:max_link_lines]
            lines[-1] = lines[-1].rstrip("; ,") + " …"
        link_text = "\n".join(lines)
        ax.text(
            0.06, y, link_text, color=PALETTE["purple"], fontsize=6.1,
            va="top", linespacing=1.18,
        )
        y -= 0.020 * (link_text.count("\n") + 1) + 0.005

    y -= 0.006
    ax.text(0.06, y, "Вердикт", color=score_color, fontsize=7.6, fontweight="bold", va="top")
    y -= 0.027
    verdict = wrap_text(candidate.verdict, 44)
    ax.text(
        0.06, y, verdict, color=PALETTE["text"], fontsize=6.55,
        va="top", linespacing=1.19,
    )
    y -= 0.0215 * (verdict.count("\n") + 1) + 0.010

    if y > 0.10:
        ax.text(0.06, y, "Почему", color=PALETTE["accent"], fontsize=7.4, fontweight="bold", va="top")
        y -= 0.026
        reason = wrap_text(candidate.reason, 47)
        max_lines = max(1, int((y - 0.015) / 0.0205))
        lines = reason.split("\n")
        if len(lines) > max_lines:
            lines = lines[:max_lines]
            lines[-1] = lines[-1].rstrip(" .,;") + " …"
        ax.text(
            0.06, y, "\n".join(lines), color=PALETTE["muted"], fontsize=6.15,
            va="top", linespacing=1.18,
        )


def render_candidate_frame(
    candidate: AggregateCandidate,
    *,
    task: str,
    source: str,
    threshold: float,
    step: int,
    total: int,
    selected: bool,
    output_path: Path,
) -> None:
    fig = plt.figure(figsize=(14.0, 8.7), dpi=110)
    fig.patch.set_facecolor(PALETTE["bg"])
    draw_header(
        fig,
        task,
        subtitle="Итеративный перебор: узел + узел → эскиз агрегата → оценка реализуемости",
        source=source,
        step_label=f"ПРОВЕРКА {step:02d} / {total:02d}",
    )
    draw_ax = fig.add_axes([0.035, 0.065, 0.625, 0.80])
    info_ax = fig.add_axes([0.68, 0.065, 0.285, 0.80])
    draw_aggregate_scene(
        draw_ax,
        candidate.node_names,
        platform=candidate.platform,
        motor=MOTOR_DRAW_KIND.get(candidate.motor, ""),
        has_propeller=candidate.has_propeller,
        caption=f"кандидат {step:02d}/{total:02d}",
    )
    _draw_candidate_panel(
        info_ax,
        candidate,
        selected=selected,
        threshold=threshold,
    )
    fig.text(
        0.035, 0.030,
        "Эскиз строится из примитивов графа знаний; пунктирные заглушки показывают "
        "отсутствующие двигатель или движитель.",
        color=PALETTE["muted"], fontsize=7.2, va="bottom",
    )
    fig.savefig(output_path, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def render_final_frame(
    best: AggregateCandidate,
    alternatives: Sequence[AggregateCandidate],
    *,
    task: str,
    source: str,
    threshold: float,
    total: int,
    satisfactory_count: int,
    output_path: Path,
) -> None:
    fig = plt.figure(figsize=(14.0, 9.0), dpi=135)
    fig.patch.set_facecolor(PALETTE["bg"])
    draw_header(
        fig,
        task,
        subtitle=f"Итог перебора: выбран лучший агрегат — {best.combination_label}",
        source=source,
        step_label="ЛУЧШЕЕ РЕШЕНИЕ",
    )
    draw_ax = fig.add_axes([0.035, 0.105, 0.625, 0.78])
    info_ax = fig.add_axes([0.68, 0.105, 0.285, 0.78])
    draw_aggregate_scene(
        draw_ax,
        best.node_names,
        platform=best.platform,
        motor=MOTOR_DRAW_KIND.get(best.motor, ""),
        has_propeller=best.has_propeller,
        title="ВЫБРАННЫЙ АГРЕГАТ",
        caption="итоговое решение",
    )
    _draw_candidate_panel(info_ax, best, selected=True, threshold=threshold)

    note_ax = fig.add_axes([0.035, 0.022, 0.93, 0.065])
    note_ax.set_axis_off()
    note_ax.set_xlim(0, 1)
    note_ax.set_ylim(0, 1)
    note_ax.text(
        0.0, 0.92,
        f"Победитель: {best.combination_label} · оценка {best.score:.4f} "
        f"({'выше' if best.satisfactory else 'ниже'} порога {threshold:.2f}) · "
        f"проверено кандидатов: {total}, прошли порог: {satisfactory_count}.",
        color=PALETTE["good"] if best.satisfactory else PALETTE["warn"],
        fontsize=8.6, fontweight="bold", va="top",
    )
    alt_text = "Ближайшие альтернативы: " + "; ".join(
        f"{item.combination_label} — {item.score:.4f}" for item in alternatives[:3]
    )
    note_ax.text(
        0.0, 0.50, alt_text, color=PALETTE["muted"], fontsize=7.2, va="top",
    )
    note_ax.text(
        0.0, 0.10,
        "Оценка — детерминированная взвешенная сумма пяти компонентов; "
        "это эвристический отбор компоновок, а не инженерный расчёт.",
        color=PALETTE["muted"], fontsize=6.9, va="top",
    )
    fig.savefig(output_path, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def build_contact_sheet(
    frame_paths: Sequence[Path],
    *,
    task: str,
    output_path: Path,
) -> None:
    if not frame_paths:
        return
    cols = min(4, len(frame_paths))
    rows = math.ceil(len(frame_paths) / cols)
    fig, axes = plt.subplots(
        rows, cols, figsize=(cols * 7.0, rows * 4.55 + 1.15), dpi=100,
    )
    fig.patch.set_facecolor(PALETTE["bg"])
    flat_axes = list(axes.flat) if hasattr(axes, "flat") else [axes]
    for ax in flat_axes:
        ax.set_axis_off()
    for ax, path in zip(flat_axes, frame_paths):
        with Image.open(path) as image:
            ax.imshow(image.convert("RGB"))
        ax.set_axis_off()
    fig.suptitle(
        f"Перебор кандидатов-агрегатов: {task}",
        color=PALETTE["text"], fontsize=14, fontweight="bold", y=0.995,
    )
    fig.text(
        0.5, 0.012,
        "Каждый кадр — отдельная комбинация примитивов графа: эскиз, оценка реализуемости и вердикт.",
        color=PALETTE["muted"], fontsize=9, ha="center",
    )
    fig.tight_layout(rect=[0.0, 0.03, 1.0, 0.975])
    fig.savefig(output_path, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def build_gif(
    frame_paths: Sequence[Path],
    *,
    output_path: Path,
    size: Tuple[int, int] = (1120, 688),
) -> None:
    if not frame_paths:
        return
    images: List[Image.Image] = []
    for path in frame_paths:
        with Image.open(path) as image:
            rgb = image.convert("RGB")
            rgb.thumbnail(size, Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", size, PALETTE["bg"])
            left = (size[0] - rgb.width) // 2
            top = (size[1] - rgb.height) // 2
            canvas.paste(rgb, (left, top))
            images.append(canvas.convert("P", palette=Image.Palette.ADAPTIVE))
    durations = [1050] * len(images)
    durations[-1] = 3600
    images[0].save(
        output_path,
        save_all=True,
        append_images=images[1:],
        duration=durations,
        loop=0,
        optimize=False,
    )


def build_html_gallery(summary: Dict[str, Any], output_dir: Path) -> Path:
    esc = html.escape
    task = esc(str(summary.get("task") or ""))
    best = dict(summary.get("best") or {})
    graph = dict(summary.get("graph") or {})
    enumeration = dict(summary.get("enumeration") or {})
    candidates = list(summary.get("candidates") or [])
    steps = list(summary.get("steps") or candidates)
    understanding = dict(summary.get("understanding") or {})
    role_search = dict(summary.get("role_search") or {})
    provenance = dict(summary.get("provenance") or {})
    process_frames = [Path(str(p)).name for p in (summary.get("process_frames") or [])]
    entity_count = len(understanding.get("entities") or [])
    relation_count = len(understanding.get("relations") or [])
    resolved_count = len(role_search.get("resolved") or {})
    overlay_count = sum(
        1 for info in provenance.values()
        if isinstance(info, dict) and info.get("source") == "vocabulary_overlay"
    )
    process_cards = []
    if len(process_frames) >= 2:
        process_cards.append(
            f"""
            <a class="card" href="{esc(process_frames[0])}" target="_blank">
              <img src="{esc(process_frames[0])}" alt="Понимание задачи" loading="lazy">
              <div class="card-body">
                <div><b>Этап 1</b> · понимание задачи</div>
                <div class="muted" style="margin-top:5px;">{entity_count} сущностей ·
                     {relation_count} связей · вопросы: {'нет' if not understanding.get('questions') else 'есть'}</div>
              </div>
            </a>
            """
        )
        process_cards.append(
            f"""
            <a class="card" href="{esc(process_frames[1])}" target="_blank">
              <img src="{esc(process_frames[1])}" alt="Поиск узлов" loading="lazy">
              <div class="card-body">
                <div><b>Этап 2</b> · поиск узлов-кандидатов</div>
                <div class="muted" style="margin-top:5px;">{resolved_count} ролей сопоставлено ·
                     {overlay_count} из словаря примитивов</div>
              </div>
            </a>
            """
        )
    cards = []
    for item in steps:
        idx = int(item.get("step") or item.get("enumeration_index") or 0)
        frame_name = Path(str(item.get("frame") or "")).name
        score = float(item.get("score") or 0.0)
        satisfactory = bool(item.get("satisfactory"))
        cls = "good" if satisfactory else "warn"
        label = esc(str(item.get("combination_label") or ""))
        verdict = esc(str(item.get("verdict") or ""))
        badge = "прошёл порог" if satisfactory else "ниже порога"
        cards.append(
            f"""
            <a class="card" href="{esc(frame_name)}" target="_blank">
              <img src="{esc(frame_name)}" alt="Кандидат {idx}" loading="lazy">
              <div class="card-body">
                <div><b>#{idx:02d}</b> · <span class="badge {cls}">{score:.4f}</span>
                     <span class="badge muted">{badge}</span></div>
                <div style="margin-top:5px;font-weight:600;">{label}</div>
                <div class="muted" style="margin-top:5px;">{verdict}</div>
              </div>
            </a>
            """
        )
    breakdown_rows = []
    for key, title in COMPONENT_TITLES.items():
        breakdown_rows.append(
            f"<tr><td>{esc(title)}</td>"
            f"<td>{float((best.get('breakdown') or {}).get(key, 0.0)):.3f}</td>"
            f"<td>{float(FEATURE_WEIGHTS.get(key, 0.0)):.2f}</td>"
            f"<td>{float((best.get('weighted') or {}).get(key, 0.0)):.4f}</td></tr>"
        )
    gallery = f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>Перебор агрегатов — {esc(str(best.get('combination_label') or ''))}</title>
<style>
  body {{ margin: 0; padding: 24px; background: #081f36; color: #e9f4ff;
         font-family: system-ui, -apple-system, "DejaVu Sans", sans-serif; }}
  h1, h2 {{ color: #4fc3f7; }}
  a {{ color: #8fd3ff; }}
  .panel {{ background: #0d2f4f; border: 1px solid #1c4d77; border-radius: 12px;
            padding: 16px; margin-bottom: 18px; }}
  .task {{ font-size: 1.1rem; color: #ffd166; }}
  .muted {{ color: #8fb3d9; font-size: 0.88rem; }}
  .hero img {{ max-width: 100%; border-radius: 8px; border: 1px solid #1c4d77; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(285px, 1fr));
           gap: 14px; }}
  .card {{ display: block; text-decoration: none; color: inherit; background: #0b2945;
           border: 1px solid #1c4d77; border-radius: 10px; overflow: hidden; }}
  .card:hover {{ border-color: #4fc3f7; }}
  .card img {{ width: 100%; display: block; }}
  .card-body {{ padding: 10px; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px;
            font-size: 0.78rem; background: #10395e; }}
  .badge.good {{ color: #72e08a; border: 1px solid #72e08a; }}
  .badge.warn {{ color: #ffb86c; border: 1px solid #ffb86c; }}
  .badge.muted {{ color: #8fb3d9; border: 1px solid #1c4d77; }}
  table {{ border-collapse: collapse; margin-top: 8px; }}
  td, th {{ padding: 4px 12px 4px 0; text-align: left; color: #d6ecff; }}
  th {{ color: #8fb3d9; font-weight: 500; }}
</style>
</head>
<body>
<h1>Итеративный перебор агрегатов узлов графа знаний</h1>
<div class="panel">
  <div class="task">Задача: {task}</div>
  <p>Лучший агрегат: <b>{esc(str(best.get('combination_label') or ''))}</b> ·
     оценка реализуемости <b>{float(best.get('score') or 0.0):.4f}</b> ·
     порог {float(summary.get('threshold') or 0.0):.2f} ·
     проверено кандидатов {int(summary.get('candidates_count') or 0)},
     прошли порог {int(summary.get('satisfactory_count') or 0)}.</p>
  <p class="muted">Граф: {int(graph.get('input_nodes') or 0)} → {int(graph.get('nodes') or 0)} узлов
     (рабочая копия с overlay-примитивами: {esc(', '.join(graph.get('overlay_primitives') or []) or '—')}),
     связей {int(graph.get('edges') or 0)} · источник: {esc(str(summary.get('source') or ''))}</p>
  <p class="muted">Пространство перебора: несущие схемы {esc(', '.join(enumeration.get('platform_kinds') or []))};
     силовые установки {esc(', '.join(enumeration.get('motor_kinds') or []))};
     движитель — воздушный винт у механических моторов.</p>
</div>
<div class="panel">
  <h2>Этапы работы конвейера</h2>
  <p class="muted">Сначала бот понимает задачу (сущности и связи), затем ищет
     узлы-кандидаты в графе знаний по ролям агрегата, и лишь затем перебирает
     комбинации.</p>
  <div class="grid">
    {''.join(process_cards)}
  </div>
</div>
<div class="panel hero">
  <h2>Итоговый выбор</h2>
  <a href="final_solution.png" target="_blank"><img src="final_solution.png" alt="Лучший агрегат"></a>
  <p class="muted">{esc(str(best.get('verdict') or ''))}</p>
  <table>
    <tr><th>Компонент</th><th>Оценка</th><th>Вес</th><th>Вклад</th></tr>
    {''.join(breakdown_rows)}
  </table>
</div>
<div class="panel">
  <h2>Анимация перебора</h2>
  <a href="invention_process.gif" target="_blank"><img src="invention_process.gif" alt="Анимация перебора" style="max-width: 100%;"></a>
  <p class="muted">Последовательность проверенных кандидатов, затем итоговый выбор.
     Если анимация не видна — откройте <a href="invention_process.gif">invention_process.gif</a>.</p>
</div>
<div class="panel">
  <h2>Общий лист кандидатов</h2>
  <a href="contact_sheet.png" target="_blank"><img src="contact_sheet.png" alt="Общий лист" style="max-width: 100%; border-radius: 8px;"></a>
</div>
<div class="panel">
  <h2>Проверенные комбинации</h2>
  <div class="grid">
    {''.join(cards)}
  </div>
</div>
</body>
</html>
"""
    path = output_dir / "index.html"
    path.write_text(gallery, encoding="utf-8")
    return path


def _clean_generated_outputs(output_dir: Path) -> None:
    patterns = (
        "step_*.png",
        "assembly_*.png",
        "assembly_*.gif",
        "final_solution.png",
        "contact_sheet.png",
        "invention_process.gif",
        "index.html",
        "process_summary.json",
    )
    for pattern in patterns:
        for path in output_dir.glob(pattern):
            if path.is_file():
                path.unlink()


def _candidate_summary(
    candidate: AggregateCandidate,
    *,
    step: int,
    frame: Optional[Path] = None,
    provenance: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    data = candidate.to_dict()
    data["step"] = int(step)
    if frame is not None:
        data["frame"] = str(frame)
    if provenance:
        data["provenance"] = {
            key: dict(provenance[key])
            for key in candidate.primitive_keys
            if key in provenance
        }
    return data


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Итеративный перебор и отрисовка агрегатов узлов графа знаний."
    )
    parser.add_argument("--task", default=DEFAULT_TASK, help="Текст задачи")
    parser.add_argument(
        "--output-dir",
        default=str(ROOT / "png" / "invention_process"),
        help="Каталог для кадров и анимации",
    )
    parser.add_argument(
        "--seed-graph",
        action="store_true",
        help="Использовать seed-граф вместо загрузки из PostgreSQL",
    )
    parser.add_argument("--graph-id", default="default", help="graph_id в PostgreSQL")
    parser.add_argument(
        "--threshold",
        type=float,
        default=TASK_RELEVANCE_THRESHOLD,
        help="Порог удовлетворительной оценки реализуемости",
    )
    parser.add_argument(
        "--max-frames",
        type=int,
        default=0,
        help="Ограничить число кадров (0 — все кандидаты; лучший всегда включается)",
    )
    parser.add_argument(
        "--open", "--show",
        dest="open_viewer",
        action="store_true",
        help="Открыть HTML-галерею с визуализацией в браузере",
    )
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    _clean_generated_outputs(output_dir)

    input_graph, source = load_graph(not args.seed_graph, args.graph_id)

    # [ru] Этап понимания задачи и поиск узлов-кандидатов по ролям в исходном
    #     графе. Перебор агрегатов использует надёжно найденные узлы, а
    #     отсутствующие роли заполняются словарём примитивов (overlay).
    discovery = discover_flight_roles(input_graph, args.task)
    working_graph, working_primitives, overlay_keys = prepare_flight_graph(input_graph)
    primitives = dict(working_primitives)
    primitives.update(discovery.resolved_nodes(working_graph))
    provenance = role_provenance(discovery, overlay_keys=overlay_keys)
    candidates = enumerate_aggregate_candidates(
        working_graph, threshold=args.threshold, primitives=primitives
    )
    if not candidates:
        print("Кандидаты не найдены — визуализировать нечего.")
        return 1

    total = len(candidates)
    best = select_best_aggregate(candidates)
    if best is None:
        print("Не удалось выбрать лучший агрегат.")
        return 1
    satisfactory_count = sum(1 for item in candidates if item.satisfactory)

    # [ru] Кадры идут в порядке систематического перебора; итоговый выбор
    #     показывается отдельно и отмечается на кадре лучшего кандидата.
    ordered = list(candidates)
    if args.max_frames and args.max_frames > 0:
        limited = ordered[: args.max_frames]
        if all(item.id != best.id for item in limited):
            if len(limited) == args.max_frames and limited:
                limited[-1] = best
            else:
                limited.append(best)
        ordered = limited

    # [ru] Сначала показываем этапы понимания задачи и поиска узлов, затем —
    #     кадры систематического перебора и итоговый выбор.
    understanding_path = output_dir / "step_00_understanding.png"
    render_understanding_frame(
        discovery,
        task=args.task,
        source=source,
        output_path=understanding_path,
    )
    search_path = output_dir / "step_00b_role_search.png"
    render_role_search_frame(
        discovery,
        provenance=provenance,
        task=args.task,
        source=source,
        output_path=search_path,
    )
    process_paths: List[Path] = [understanding_path, search_path]

    frame_paths: List[Path] = []
    steps_summary: List[Dict[str, Any]] = []
    for index, candidate in enumerate(ordered, start=1):
        path = output_dir / f"step_{index:02d}_{candidate.id}.png"
        render_candidate_frame(
            candidate,
            task=args.task,
            source=source,
            threshold=args.threshold,
            step=index,
            total=len(ordered),
            selected=(candidate.id == best.id),
            output_path=path,
        )
        frame_paths.append(path)
        steps_summary.append(
            _candidate_summary(
                candidate,
                step=index,
                frame=path,
                provenance=provenance,
            )
        )

    alternatives = sorted(
        (item for item in candidates if item.id != best.id),
        key=lambda item: (-item.score, item.enumeration_index, item.id),
    )
    final_path = output_dir / "final_solution.png"
    render_final_frame(
        best,
        alternatives,
        task=args.task,
        source=source,
        threshold=args.threshold,
        total=total,
        satisfactory_count=satisfactory_count,
        output_path=final_path,
    )
    contact_path = output_dir / "contact_sheet.png"
    build_contact_sheet(
        process_paths + frame_paths,
        task=args.task,
        output_path=contact_path,
    )
    gif_path = output_dir / "invention_process.gif"
    build_gif(
        process_paths + frame_paths + [final_path],
        output_path=gif_path,
    )

    summary = {
        "task": args.task,
        "source": source,
        "graph": {
            "input_nodes": len(input_graph.nodes),
            "input_edges": len(input_graph.edges),
            "nodes": len(working_graph.nodes),
            "edges": len(working_graph.edges),
            "overlay_primitives": list(overlay_keys),
        },
        "threshold": float(args.threshold),
        "enumeration": {
            "platform_kinds": list(PLATFORM_KEYS),
            "motor_kinds": list(MOTOR_KEYS),
            "propulsor_kinds": ["none", "propeller"],
            "candidates": int(total),
            "satisfactory": int(satisfactory_count),
        },
        "candidates_count": int(total),
        "satisfactory_count": int(satisfactory_count),
        "understanding": discovery.understanding.summary(),
        "role_search": discovery.summary(),
        "provenance": provenance,
        "best": {
            **_candidate_summary(
                best, step=int(best.enumeration_index), provenance=provenance
            ),
        },
        "process_frames": [str(path) for path in process_paths],
        "frames": [str(path) for path in frame_paths],
        "final_frame": str(final_path),
        "contact_sheet": str(contact_path),
        "gif": str(gif_path),
        "candidates": [
            _candidate_summary(
                candidate,
                step=int(candidate.enumeration_index),
                provenance=provenance,
            )
            for candidate in candidates
        ],
        "steps": steps_summary,
    }
    summary_path = output_dir / "process_summary.json"
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    gallery_path = build_html_gallery(summary, output_dir)
    if args.open_viewer:
        webbrowser.open(gallery_path.resolve().as_uri())

    print(json.dumps({
        "output_dir": str(output_dir.resolve()),
        "candidates": total,
        "frames": len(frame_paths),
        "satisfactory": satisfactory_count,
        "best": {
            "id": best.id,
            "combination": best.combination_label,
            "score": round(float(best.score), 6),
            "satisfactory": best.satisfactory,
            "node_names": list(best.node_names),
        },
        "files": [
            "index.html",
            "final_solution.png",
            "contact_sheet.png",
            "invention_process.gif",
            "process_summary.json",
        ],
    }, ensure_ascii=False, indent=2))
    print(f"Визуализация сохранена: {output_dir.resolve()}")
    print(f"Открыть галерею: {gallery_path.resolve().as_uri()}")
    if not args.open_viewer:
        print(
            "Совет: запустите с флагом --open, чтобы браузер открылся "
            "автоматически: python3 scripts/visualize_invention_process.py --open"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
