#!/usr/bin/env python3
"""
[ru] Сценарий решения задачи ботом: мост сверхбольшого пролёта на несущих канатах.

Прогоняет ту же схему, что и изобретение аэроплана и парусника:
  1. анализ текста задачи (понимание: сущности и связи);
  2. поиск в графе знаний узлов-аналогов под роли решения (пилоны, несущие
     канаты, натяжители, ванты-подвески, полотно, балка жёсткости, фундамент,
     материал);
  3. генерация агрегатов «роль → узел» с оценкой семантической близости и
     реализуемости висячего моста;
  4. выбор лучшей гипотезы и отрисовка схемы.

Граф по умолчанию берётся из ``Docs/bridges/_extracted/bridges_graph.json``
(извлечение GraphRAG по патентам на мосты, см. scripts/graphrag_extract_bridges.py).

[en] Scenario runner/visualiser for the "very large-span cable-suspended bridge"
task over the bridge knowledge graph, using the same pipeline as the aeroplane
and sailboat inventions; persists the best hypothesis JSON and a schematic.

Usage:
    python scripts/run_bridge_long_span.py --open
    python scripts/run_bridge_long_span.py --graph Docs/bridges/_extracted/bridges_graph.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.domain.entities.knowledge_graph import KnowledgeGraph  # noqa: E402
from agi_evolution.knowledge.hypotheses.bridge_long_span import (  # noqa: E402
    COMPONENT_TITLES,
    CORE_ROLES,
    DEFAULT_TASK,
    ROLE_TITLES,
    discover_bridge_roles,
    enumerate_bridge_candidates,
    optimize_suspension,
    select_best_bridge_candidate,
)

DEFAULT_GRAPH = ROOT / "Docs" / "bridges" / "_extracted" / "bridges_graph.json"
DEFAULT_OUT = ROOT / "Docs" / "bridges" / "_extracted" / "bridge_long_span_hypothesis.json"
DEFAULT_PNG = ROOT / "png" / "bridge_long_span" / "design.png"


def load_graph(path: Path) -> KnowledgeGraph:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "nodes" not in data:
        raise SystemExit(f"Файл графа не похож на дамп KnowledgeGraph: {path}")
    return KnowledgeGraph.from_dict(data)


def draw_schematic(candidate: Any, path: Path) -> Optional[Path]:
    """[ru] Простая боковая схема висячего моста с подписями узлов графа."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:  # noqa: BLE001
        return None

    roles = candidate.role_nodes if candidate is not None else {}
    span = 1.0
    half = span / 2.0
    sag_ratio = 0.10
    tower = 0.16
    deck_y = 0.0
    anchor_x = half + 0.06

    def label(role: str) -> str:
        node = roles.get(role)
        return node.name if node else "—"

    fig, ax = plt.subplots(figsize=(11, 4.2))
    ax.set_facecolor("#f7f9fc")

    # Берега с разрывом по пролёту.
    ax.fill_between([-anchor_x - 0.12, -half], -0.5, deck_y, color="#cfd8e3")
    ax.fill_between([half, anchor_x + 0.12], -0.5, deck_y, color="#cfd8e3")

    # Пилоны.
    for x in (-half, half):
        ax.plot([x, x], [deck_y, tower], color="#243b53", lw=4, zorder=3)
    # Несущий канат: парабола от вершины пилона через провис к анкеру.
    import numpy as np

    xs = np.linspace(-anchor_x, anchor_x, 400)
    ys = []
    for x in xs:
        if abs(x) <= half:
            y = tower - sag_ratio * span * (1.0 - (x / half) ** 2)
        else:
            # спуск каната от пилона к анкерному блоку на берегу
            t = (abs(x) - half) / (anchor_x - half)
            y = tower - (tower) * t
        ys.append(y)
    ax.plot(xs, ys, color="#1b6ca8", lw=2.4, zorder=4, label=label("main_cable"))
    # Второй (парный) канат — пунктиром, символ двух несущих канатов.
    ax.plot(xs, [y + 0.012 for y in ys], color="#1b6ca8", lw=1.2, ls="--", zorder=4)

    # Полотно пролёта.
    ax.plot([-half, half], [deck_y, deck_y], color="#8a5a2b", lw=6, zorder=5,
            label=label("deck"))

    # Ванты-подвески с регулярным шагом.
    n = 12
    for i in range(1, n):
        x = -half + span * i / n
        y_cable = tower - sag_ratio * span * (1.0 - (x / half) ** 2)
        ax.plot([x, x], [y_cable, deck_y], color="#a0aec0", lw=1.2, zorder=2)

    # Анкерные/натяжные блоки.
    for x in (-anchor_x, anchor_x):
        ax.add_patch(plt.Rectangle((x - 0.03, deck_y - 0.03), 0.06, 0.06,
                                   color="#b7791f", zorder=6))

    ax.set_title(
        "Висячий мост сверхбольшого пролёта: " + (candidate.label if candidate else ""),
        fontsize=11,
    )
    ax.set_xlim(-anchor_x - 0.14, anchor_x + 0.14)
    ax.set_ylim(-0.12, tower + 0.08)
    ax.axis("off")

    annotations = [
        ("Несущий канат", label("main_cable")),
        ("Ванты-подвески", label("hanger")),
        ("Полотно пролёта", label("deck")),
        ("Пилон", label("pylon")),
        ("Натяжитель/анкер", label("anchorage")),
    ]
    text = "\n".join(f"{t}: {v}" for t, v in annotations)
    fig.text(0.012, 0.02, text, fontsize=8, va="bottom", family="monospace")

    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=(0, 0.16, 1, 1))
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def print_design(graph: KnowledgeGraph, candidate: Any) -> None:
    print("\n=== Предполагаемая конструкция висячего моста сверхбольшого пролёта ===")
    print(f"Задача: {DEFAULT_TASK}\n")
    print(f"Оценка: {candidate.score:.3f} (порог {candidate.threshold:.2f}), "
          f"релевантность={candidate.semantic_relevance:.3f}, "
          f"удовлетворительно={candidate.satisfactory}")
    print("\nРоли конструкции (узел графа ← патент):")
    for role in CORE_ROLES:
        node = candidate.role_nodes.get(role)
        if node is None:
            print(f"  [ ] {ROLE_TITLES.get(role, role)}: НЕ НАЙДЕНО")
            continue
        sources = graph.nodes[node.node_id].metadata.get("topics", []) if node.node_id in graph.nodes else []
        src = ", ".join(str(s).split("/")[-1] for s in sources) or "—"
        print(f"  [+] {ROLE_TITLES.get(role, role)}: {node.name}  ({node.node_type})")
        print(f"        {node.description}")
        print(f"        источники: {src}")
    for role, items in candidate.role_nodes.items():
        if role in CORE_ROLES:
            continue
        node = candidate.role_nodes.get(role)
        if node is not None:
            print(f"  (~) {ROLE_TITLES.get(role, role)}: {node.name} ({node.node_type})")

    print("\nКомпоненты оценки:")
    for key, value in candidate.components.items():
        print(f"  {COMPONENT_TITLES.get(key, key):42} {value:.3f} × {candidate.weighted.get(key, 0):.3f}")

    susp = candidate.suspension or {}
    print("\nМодель висячего моста (провис/натяжение, единицы условные):")
    print(f"  относительный провис f/L = {susp.get('sag_ratio')}")
    print(f"  натяжение у пилона T/(w·L) = {susp.get('cable_tension_per_span')}")
    print(f"  длина каната / пролёт      = {susp.get('cable_length_ratio')}")
    print(f"  высота пилона / пролёт     = {susp.get('tower_height_ratio')}")

    print("\nСвязи конструкции:")
    for link in candidate.links:
        kind = link.get("kind")
        rel = link.get("relation") or link.get("description") or ""
        print(f"  {link['source']} --[{rel}]--> {link['target']}  ({kind})")

    print("\nВердикт:", candidate.verdict)
    print("Механизм:", candidate.mechanism)
    if candidate.missing_roles:
        print("Не хватает ролей:", ", ".join(candidate.missing_roles))
    else:
        print("Все критические роли на месте.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--graph", default=str(DEFAULT_GRAPH))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--png", default=str(DEFAULT_PNG))
    parser.add_argument("--task", default=DEFAULT_TASK)
    parser.add_argument("--top", type=int, default=5, help="Показать топ-N гипотез")
    parser.add_argument("--no-draw", action="store_true")
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()

    graph_path = Path(args.graph)
    if not graph_path.is_file():
        print(f"Граф не найден: {graph_path}\n"
              f"Соберите его: python scripts/graphrag_extract_bridges.py", file=sys.stderr)
        return 1

    graph = load_graph(graph_path)
    print(f"Граф: {graph_path} ({len(graph.nodes)} узлов, {len(graph.edges)} связей)")

    discovery = discover_bridge_roles(graph, args.task)
    print("\nПонимание задачи:")
    print("  уточнённая задача:", discovery.understanding.clarified_task)
    print("  найденные сущности:", ", ".join(discovery.trace.get("entities", [])[:12]))
    print("\nРоли → найденные узлы графа:")
    for role, items in discovery.candidates.items():
        names = ", ".join(f"{c.name}" for c in items)
        print(f"  {role:18} {ROLE_TITLES.get(role, role)}: {names or '—'}")

    candidates = enumerate_bridge_candidates(graph, discovery)
    best = select_best_bridge_candidate(candidates)
    if best is None:
        print("Не удалось собрать ни одного кандидата.", file=sys.stderr)
        return 1

    print(f"\nГипотез собрано: {len(candidates)}. Топ-{args.top}:")
    for candidate in candidates[: args.top]:
        mark = "✔" if candidate.satisfactory else " "
        print(f"  {mark} #{candidate.index} score={candidate.score:.3f} "
              f"missing={list(candidate.missing_roles)} | {candidate.label[:80]}")

    print_design(graph, best)

    png_path = None
    if not args.no_draw:
        png_path = draw_schematic(best, Path(args.png))
        if png_path:
            print(f"\nСхема: {png_path}")

    payload = {
        "graph": str(graph_path),
        "task": args.task,
        "understanding": discovery.understanding.summary(),
        "roles_best": {role: c.to_dict() for role, c in discovery.best.items()},
        "candidate_count": len(candidates),
        "best": best.to_dict(),
        "top": [c.to_dict() for c in candidates[: args.top]],
        "schematic": str(png_path) if png_path else None,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nГипотеза сохранена: {out_path}")

    if args.open and png_path:
        import webbrowser

        webbrowser.open(png_path.as_uri())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
