"""Curated vocabulary of flight primitives used by the aggregate search.

[ru] Словарь примитивов для перебора агрегатов: воздушный шар, конная упряжка,
паровой двигатель, воздушный змей, большой воздушный змей, резиномотор, а также
повторно используемые узлы ДВС и воздушного винта. Слой knowledge; зависит
только от domain и стандартной библиотеки.

[en] Vocabulary overlay for flight aggregate enumeration. It resolves existing
graph nodes first and only materialises missing canonical primitives in a copy
of the graph, so the original graph is never mutated.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from agi_evolution.domain.entities.knowledge_graph import (
    KnowledgeGraph,
    KnowledgeNode,
    normalize_text,
)

# ---------------------------------------------------------------------------
# Canonical specs. ``role`` is the role in an aggregate, ``kind`` is the
# drawing/scoring category, and ``reuse_aliases`` allows existing legacy nodes
# (for example «Винт воздушный» / ICE) to be reused instead of duplicated.
# ---------------------------------------------------------------------------
FLIGHT_PRIMITIVE_SPECS: Tuple[Dict[str, Any], ...] = (
    {
        "key": "balloon",
        "role": "platform",
        "kind": "balloon",
        "name": "воздушный шар",
        "node_type": "device",
        "aliases": (
            "воздушный шар",
            "тепловой аэростат",
            "аэростат",
            "hot air balloon",
            "hot-air balloon",
            "balloon",
        ),
        "description": (
            "Воздушный шар: оболочка с горячим воздухом удерживает корзину "
            "с человеком; сам по себе шар плохо управляем и не имеет тяги."
        ),
        "properties": ["оболочка", "подъёмная сила", "корзина", "человек на борту"],
        "reuse_aliases": False,
    },
    {
        "key": "horse_team",
        "role": "motor",
        "kind": "horse_team",
        "name": "конная упряжка",
        "node_type": "mechanism",
        "aliases": (
            "конная упряжка",
            "упряжка лошадей",
            "лошади",
            "horse team",
            "horse-drawn traction",
            "horse-drawn",
        ),
        "description": (
            "Конная упряжка: наземная тягловая сила; может тянуть трос по "
            "земле, но не поднимается в воздух и не вращает воздушный винт."
        ),
        "properties": ["наземная тяга", "лошади", "трос", "без подъёма в воздух"],
        "reuse_aliases": False,
    },
    {
        "key": "steam_engine",
        "role": "motor",
        "kind": "steam_engine",
        "name": "паровой двигатель",
        "node_type": "mechanism",
        "aliases": (
            "паровой двигатель",
            "паровая машина",
            "steam engine",
            "steam-powered engine",
        ),
        "description": (
            "Паровой двигатель: преобразует энергию пара во вращение вала, "
            "но котёл и запас топлива слишком тяжелы для лёгкого летательного "
            "аппарата."
        ),
        "properties": ["котёл", "пар", "вращение вала", "большая масса"],
        "reuse_aliases": False,
    },
    {
        "key": "kite",
        "role": "platform",
        "kind": "kite",
        "name": "воздушный змей",
        "node_type": "device",
        "aliases": (
            "воздушный змей",
            "бумажный змей",
            "paper kite",
            "kite",
        ),
        "description": (
            "Воздушный змей: лёгкая несущая поверхность, удерживаемая потоком "
            "воздуха; может стать основой лёгкого моторного аппарата."
        ),
        "properties": ["лёгкая несущая поверхность", "обтекание воздухом", "подъёмная сила"],
        "reuse_aliases": False,
    },
    {
        "key": "large_kite",
        "role": "platform",
        "kind": "large_kite",
        "name": "большой воздушный змей",
        "node_type": "device",
        "aliases": (
            "большой воздушный змей",
            "большой змей",
            "large kite",
        ),
        "description": (
            "Большой воздушный змей: увеличенная площадь несущих поверхностей "
            "даёт больше подъёмной силы, но добавляет массу и сопротивление."
        ),
        "properties": ["большая площадь", "несущая поверхность", "дополнительная масса"],
        "reuse_aliases": False,
    },
    {
        "key": "rubber_motor",
        "role": "motor",
        "kind": "rubber_motor",
        "name": "резиномотор",
        "node_type": "mechanism",
        "aliases": (
            "резиномотор",
            "резиновый двигатель",
            "резиномоторный привод",
            "rubber-band motor",
            "rubber band motor",
            "rubber motor",
        ),
        "description": (
            "Резиномотор: скрученная резиновая лента вращает вал недолго; "
            "запаса энергии хватает лишь на короткий рывок, но масса мала."
        ),
        "properties": ["резиновая лента", "малая масса", "короткий запас энергии"],
        "reuse_aliases": False,
    },
    {
        "key": "ice",
        "role": "motor",
        "kind": "ice",
        "name": "двигатель внутреннего сгорания",
        "node_type": "device",
        "aliases": (
            "двигатель внутреннего сгорания",
            "двс",
            "internal combustion engine",
        ),
        "description": (
            "Двигатель внутреннего сгорания: компактная силовая установка, "
            "преобразующая энергию топлива во вращение вала с высокой "
            "удельной мощностью."
        ),
        "properties": ["топливо", "высокая удельная мощность", "вращение вала"],
        "reuse_aliases": True,
    },
    {
        "key": "propeller",
        "role": "propulsor",
        "kind": "propeller",
        "name": "воздушный винт",
        "node_type": "part",
        "aliases": (
            "воздушный винт",
            "винт воздушный",
            "воздушный пропеллер",
            "propeller",
        ),
        "description": (
            "Воздушный винт: лопасти на вращающемся валу отбрасывают воздух "
            "и создают тягу в выбранном направлении."
        ),
        "properties": ["лопасти", "вращение", "тяга", "движитель"],
        "reuse_aliases": True,
    },
)

SPECS_BY_KEY: Dict[str, Dict[str, Any]] = {
    str(spec["key"]): dict(spec) for spec in FLIGHT_PRIMITIVE_SPECS
}

PLATFORM_KEYS: Tuple[str, ...] = ("balloon", "kite", "large_kite")
MOTOR_KEYS: Tuple[str, ...] = (
    "none",
    "horse_team",
    "steam_engine",
    "rubber_motor",
    "ice",
)
MECHANICAL_MOTOR_KEYS: Tuple[str, ...] = ("steam_engine", "rubber_motor", "ice")


def get_spec(key: str) -> Optional[Dict[str, Any]]:
    spec = SPECS_BY_KEY.get(str(key or ""))
    return dict(spec) if spec is not None else None


def canonical_primitive_name(key: str) -> str:
    spec = SPECS_BY_KEY.get(str(key or ""))
    return str(spec.get("name")) if spec else ""


def _alias_lookup(
    graph: KnowledgeGraph,
    spec: Mapping[str, Any],
) -> Optional[KnowledgeNode]:
    canonical = normalize_text(str(spec.get("name") or ""))
    direct = graph.get_node(str(spec.get("name") or ""))
    if direct is not None:
        return direct

    # [ru] Сначала точное каноническое имя, затем псевдонимы.
    # [en] Exact canonical name first, then aliases in declared order.
    aliases = [str(value) for value in spec.get("aliases") or ()]
    if not spec.get("reuse_aliases"):
        # [ru] Для новых примитивов не подменяем русский канонический узел
        #     английским легаси-понятием, если самого канонического имени нет.
        # [en] Do not substitute an English legacy concept for a canonical
        #     vocabulary primitive when the canonical node is absent.
        aliases = [value for value in aliases if normalize_text(value) == canonical]
    for alias in aliases:
        if normalize_text(alias) == canonical and direct is not None:
            return direct
        node = graph.get_node(alias)
        if node is not None:
            return node
    return None


def resolve_flight_primitives(graph: KnowledgeGraph) -> Dict[str, KnowledgeNode]:
    """Resolve vocabulary primitives against the graph, without adding nodes.

    Returns a mapping ``primitive_key -> KnowledgeNode`` for primitives that are
    already present (canonically or through declared aliases).
    """
    result: Dict[str, KnowledgeNode] = {}
    for spec in FLIGHT_PRIMITIVE_SPECS:
        node = _alias_lookup(graph, spec)
        if node is not None:
            result[str(spec["key"])] = node
    return result


def missing_flight_primitives(graph: KnowledgeGraph) -> List[Dict[str, Any]]:
    """Return specs whose canonical primitive cannot be resolved in the graph."""
    resolved = resolve_flight_primitives(graph)
    return [
        dict(spec)
        for spec in FLIGHT_PRIMITIVE_SPECS
        if str(spec["key"]) not in resolved
    ]


def prepare_flight_graph(
    graph: KnowledgeGraph,
) -> Tuple[KnowledgeGraph, Dict[str, KnowledgeNode], List[str]]:
    """Build a working copy with all flight primitives resolved.

    Existing nodes are reused; missing primitives are added as overlay nodes to
    the copied graph only. Returns ``(working_graph, primitives, overlay_keys)``.
    """
    if not isinstance(graph, KnowledgeGraph):
        raise TypeError("graph must be a KnowledgeGraph")
    working = KnowledgeGraph.from_dict(graph.to_dict())
    overlay_keys: List[str] = []
    for spec in FLIGHT_PRIMITIVE_SPECS:
        key = str(spec["key"])
        node = _alias_lookup(working, spec)
        if node is not None:
            continue
        metadata = {
            "flight_primitive": True,
            "primitive_key": key,
            "primitive_role": str(spec["role"]),
            "primitive_kind": str(spec["kind"]),
            "source": "flight_vocabulary_overlay",
        }
        node = working.ensure_node(
            str(spec["name"]),
            str(spec["node_type"]),
            str(spec["description"]),
            properties=list(spec["properties"]),
            metadata=metadata,
        )
        overlay_keys.append(key)

    primitives: Dict[str, KnowledgeNode] = {}
    for spec in FLIGHT_PRIMITIVE_SPECS:
        key = str(spec["key"])
        node = _alias_lookup(working, spec)
        if node is not None:
            primitives[key] = node
    return working, primitives, overlay_keys


__all__ = [
    "FLIGHT_PRIMITIVE_SPECS",
    "MECHANICAL_MOTOR_KEYS",
    "MOTOR_KEYS",
    "PLATFORM_KEYS",
    "SPECS_BY_KEY",
    "canonical_primitive_name",
    "get_spec",
    "missing_flight_primitives",
    "prepare_flight_graph",
    "resolve_flight_primitives",
]
