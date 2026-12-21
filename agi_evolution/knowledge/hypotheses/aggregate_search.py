"""Iterative enumeration and feasibility scoring of flight aggregates.

[ru] Модуль перебирает комбинации примитивов графа знаний (несущая схема +
силовая установка + движитель), оценивает реализуемость каждого агрегата по
прозрачной взвешенной модели и возвращает кандидатов с вердиктом и разбором
оценки. Модуль не рисует и не обращается к БД; зависит только от domain и
стандартной библиотеки.

[en] Pure knowledge-layer enumeration of primitive combinations from the graph,
with deterministic feasibility/correspondence scoring and human-readable
verdicts. Drawing and persistence stay outside this module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from agi_evolution.domain.entities.knowledge_graph import (
    KnowledgeGraph,
    KnowledgeNode,
    stable_id,
)
from agi_evolution.knowledge.flight_primitives import (
    FLIGHT_PRIMITIVE_SPECS,
    MECHANICAL_MOTOR_KEYS,
    MOTOR_KEYS,
    PLATFORM_KEYS,
    missing_flight_primitives,
    prepare_flight_graph,
    resolve_flight_primitives,
)

TASK_RELEVANCE_THRESHOLD = 0.75

# [ru] Веса компонентов оценки (сумма = 1.0).
# [en] Component weights (sum = 1.0).
FEATURE_WEIGHTS: Dict[str, float] = {
    "lift": 0.16,
    "power": 0.24,
    "drive": 0.26,
    "compatibility": 0.26,
    "control": 0.08,
}

COMPONENT_TITLES: Dict[str, str] = {
    "lift": "несущая схема / подъём",
    "power": "силовая установка",
    "drive": "передача работы движителю",
    "compatibility": "совместимость и практичность",
    "control": "управляемость",
}

# [ru] Базовые характеристики несущих схем.
PLATFORM_FEATURES: Dict[str, Dict[str, float]] = {
    "balloon": {"lift": 0.55, "control": 0.15},
    "kite": {"lift": 0.59, "control": 0.45},
    "large_kite": {"lift": 0.68, "control": 0.42},
}

# [ru] Удельная полезная мощность силовой установки в модели.
MOTOR_POWER: Dict[str, float] = {
    "none": 0.0,
    "horse_team": 0.18,
    "steam_engine": 0.32,
    "rubber_motor": 0.42,
    "ice": 0.95,
}

# [ru] Совместимость пары «несущая схема + силовая установка (+ винт)».
#     Значения — экспертные коэффициенты совместимости/практичности 0..1.
COMPATIBILITY_TABLE: Dict[Tuple[str, str, bool], float] = {
    ("balloon", "none", False): 0.05,
    ("balloon", "horse_team", False): 0.02,
    ("balloon", "steam_engine", False): 0.52,
    ("balloon", "steam_engine", True): 0.32,
    ("balloon", "rubber_motor", False): 0.16,
    ("balloon", "rubber_motor", True): 0.22,
    ("balloon", "ice", False): 0.24,
    ("balloon", "ice", True): 0.40,
    ("kite", "none", False): 0.05,
    ("kite", "horse_team", False): 0.08,
    ("kite", "steam_engine", False): 0.00,
    ("kite", "steam_engine", True): 0.03,
    ("kite", "rubber_motor", False): 0.48,
    ("kite", "rubber_motor", True): 0.64,
    ("kite", "ice", False): 0.35,
    ("kite", "ice", True): 0.98,
    ("large_kite", "none", False): 0.06,
    ("large_kite", "horse_team", False): 0.10,
    ("large_kite", "steam_engine", False): 0.24,
    ("large_kite", "steam_engine", True): 0.44,
    ("large_kite", "rubber_motor", False): 0.78,
    ("large_kite", "rubber_motor", True): 0.62,
    ("large_kite", "ice", False): 0.55,
    ("large_kite", "ice", True): 0.42,
}

PLATFORM_LABELS: Dict[str, str] = {
    "balloon": "воздушный шар",
    "kite": "воздушный змей",
    "large_kite": "большой воздушный змей",
}

MOTOR_LABELS: Dict[str, str] = {
    "none": "",
    "horse_team": "конная упряжка",
    "steam_engine": "паровой двигатель",
    "rubber_motor": "резиномотор",
    "ice": "двигатель внутреннего сгорания",
}


@dataclass
class AggregateCandidate:
    """One enumerated aggregate plus its transparent feasibility score."""

    id: str
    enumeration_index: int
    platform: str
    motor: str
    has_propeller: bool
    primitive_keys: Tuple[str, ...]
    node_ids: Tuple[str, ...]
    node_names: Tuple[str, ...]
    roles: Dict[str, str]
    links: Tuple[Dict[str, str], ...]
    score: float
    threshold: float
    satisfactory: bool
    verdict: str
    reason: str
    breakdown: Dict[str, float]
    weighted: Dict[str, float]
    combination_label: str
    description: str
    missing_components: Tuple[str, ...] = field(default_factory=tuple)

    @property
    def relevance_score(self) -> float:
        return self.score

    @property
    def predicted_score(self) -> float:
        # [ru] Структурная часть без вердикта — для совместимости с UI.
        return float(self.weighted.get("compatibility", 0.0))

    @property
    def is_invention(self) -> bool:
        return False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "enumeration_index": self.enumeration_index,
            "platform": self.platform,
            "motor": self.motor,
            "has_propeller": self.has_propeller,
            "primitive_keys": list(self.primitive_keys),
            "node_ids": list(self.node_ids),
            "node_names": list(self.node_names),
            "roles": dict(self.roles),
            "links": [dict(link) for link in self.links],
            "score": self.score,
            "threshold": self.threshold,
            "satisfactory": self.satisfactory,
            "verdict": self.verdict,
            "reason": self.reason,
            "breakdown": dict(self.breakdown),
            "weighted": dict(self.weighted),
            "combination_label": self.combination_label,
            "description": self.description,
            "missing_components": list(self.missing_components),
        }


def drive_score(motor: str, has_propeller: bool) -> float:
    """How effectively the motor's work reaches a thrust-producing device."""
    if has_propeller and motor in MECHANICAL_MOTOR_KEYS:
        return 0.95
    if has_propeller and motor in ("horse_team", "none"):
        return 0.04
    if not has_propeller and motor in MECHANICAL_MOTOR_KEYS:
        return 0.10
    if not has_propeller and motor == "horse_team":
        return 0.04
    return 0.0


def compatibility_score(platform: str, motor: str, has_propeller: bool) -> float:
    return float(
        COMPATIBILITY_TABLE.get((platform, motor, bool(has_propeller)), 0.0)
    )


def score_aggregate(
    platform: str,
    motor: str,
    has_propeller: bool,
    *,
    threshold: float = TASK_RELEVANCE_THRESHOLD,
) -> Dict[str, Any]:
    """Compute component scores, weighted contributions and total score."""
    features = PLATFORM_FEATURES.get(platform)
    if features is None:
        raise ValueError(f"unknown platform primitive: {platform!r}")
    if motor not in MOTOR_POWER:
        raise ValueError(f"unknown motor primitive: {motor!r}")
    raw = {
        "lift": float(features["lift"]),
        "power": float(MOTOR_POWER[motor]),
        "drive": float(drive_score(motor, has_propeller)),
        "compatibility": compatibility_score(platform, motor, has_propeller),
        "control": float(features["control"]),
    }
    weighted = {
        key: round(raw[key] * FEATURE_WEIGHTS[key], 8)
        for key in FEATURE_WEIGHTS
    }
    total = round(sum(weighted.values()), 6)
    total = max(0.0, min(1.0, total))
    return {
        "breakdown": {key: round(value, 6) for key, value in raw.items()},
        "weighted": weighted,
        "score": total,
        "threshold": float(threshold),
        "satisfactory": total > float(threshold),
    }


def _combination_label(platform: str, motor: str, has_propeller: bool) -> str:
    parts = [PLATFORM_LABELS.get(platform, platform)]
    if motor != "none":
        parts.append(MOTOR_LABELS.get(motor, motor))
    if has_propeller:
        parts.append("воздушный винт")
    return " + ".join(parts)


def _verdict_and_reason(
    platform: str,
    motor: str,
    has_propeller: bool,
    score: float,
    threshold: float,
) -> Tuple[str, str]:
    if platform == "balloon" and motor == "horse_team" and not has_propeller:
        return (
            "Маловероятно: лошади могут тянуть шар только по земле, "
            "а в воздухе он остаётся неуправляемым.",
            "Наземная упряжка не поднимается в воздух и не создаёт тягу для полёта; "
            "у шара нет движителя и управляемости.",
        )
    if platform == "balloon" and motor == "steam_engine" and not has_propeller:
        return (
            "Маловероятно: паровой двигатель тяжёл для аэростата и без винта "
            "не даёт управляемой тяги.",
            "Паровая установка добавляет большую массу, а движитель отсутствует — "
            "шар не получает направленного движения.",
        )
    if platform == "kite" and motor == "steam_engine" and not has_propeller:
        return (
            "Маловероятно: паровой двигатель слишком тяжёл для воздушного змея.",
            "Малая несущая способность змея несовместима с массой котла и машины; "
            "к тому же нет воздушного винта.",
        )
    if platform == "large_kite" and motor == "rubber_motor" and not has_propeller:
        return (
            "Маловероятно: резиномотора хватит лишь на короткий рывок, "
            "и он не передаёт работу движителю.",
            "Запас энергии резиновой ленты мал, а без воздушного винта вращение "
            "мотора не превращается в тягу.",
        )
    if score > threshold:
        return (
            "Перспективный агрегат: лёгкий змей, ДВС и воздушный винт дают "
            "подъёмную силу и управляемую тягу при приемлемой массе.",
            "ДВС обладает высокой удельной мощностью, винт преобразует вращение "
            "вала в тягу, а лёгкая несущая поверхность змея не перегружает аппарат.",
        )
    if motor == "none":
        return (
            "Недостаточно для полёта: есть несущая схема, но нет силовой установки "
            "и движителя.",
            "Агрегат не создаёт собственной тяги и может только парить или "
            "удерживаться потоком воздуха.",
        )
    if not has_propeller:
        return (
            "Слабо: энергия двигателя не преобразуется воздушным винтом в тягу.",
            "Отсутствует движитель, поэтому вращение вала не разгоняет аппарат "
            "в выбранном направлении.",
        )
    if motor in ("horse_team", "steam_engine") or platform == "balloon":
        return (
            "Маловероятно: компоновка слишком тяжела или плохо управляема "
            "для устойчивого полёта.",
            "Несущая схема и силовая установка плохо сочетаются по массе, "
            "тяге и управляемости.",
        )
    return (
        "Недостаточно: сочетание примитивов не проходит порог реализуемости.",
        "Суммарная оценка подъёма, тяги, передачи работы и совместимости "
        "ниже требуемого порога.",
    )


def _build_links(
    platform_name: str,
    motor_name: str,
    propeller_name: str,
    motor_kind: str,
) -> Tuple[Dict[str, str], ...]:
    links: List[Dict[str, str]] = []
    if motor_name and propeller_name:
        links.append({
            "source": motor_name,
            "target": propeller_name,
            "relation": "вращает вал",
        })
    if motor_name and platform_name:
        relation = (
            "тянет по земле"
            if motor_kind == "horse_team"
            else "установлен на"
        )
        links.append({
            "source": motor_name,
            "target": platform_name,
            "relation": relation,
        })
    if propeller_name and platform_name:
        links.append({
            "source": propeller_name,
            "target": platform_name,
            "relation": "создаёт тягу для",
        })
    return tuple(links)


def _candidate_from_roles(
    graph: KnowledgeGraph,
    primitives: Mapping[str, KnowledgeNode],
    *,
    platform: str,
    motor: str,
    has_propeller: bool,
    enumeration_index: int,
    threshold: float,
) -> AggregateCandidate:
    keys: List[str] = [platform]
    if motor != "none":
        keys.append(motor)
    if has_propeller:
        keys.append("propeller")

    nodes: List[KnowledgeNode] = []
    for key in keys:
        node = primitives.get(key)
        if node is None:
            raise ValueError(
                f"flight primitive {key!r} is not prepared in the working graph"
            )
        nodes.append(node)

    scores = score_aggregate(
        platform, motor, has_propeller, threshold=threshold
    )
    verdict, reason = _verdict_and_reason(
        platform, motor, has_propeller, scores["score"], threshold
    )
    platform_name = PLATFORM_LABELS.get(platform, platform)
    motor_name = MOTOR_LABELS.get(motor, "") if motor != "none" else ""
    propeller_name = "воздушный винт" if has_propeller else ""

    roles: Dict[str, str] = {"platform": platform_name}
    if motor_name:
        roles["motor"] = motor_name
    if propeller_name:
        roles["propeller"] = propeller_name

    links = _build_links(platform_name, motor_name, propeller_name, motor)
    missing: List[str] = []
    if motor == "none":
        missing.append("силовая установка")
    if not has_propeller:
        missing.append("воздушный движитель")

    label = _combination_label(platform, motor, has_propeller)
    desc_parts = [label]
    if {"platform", "motor", "propeller"} <= set(roles):
        desc_parts.append(
            f"{roles['motor']} приводит воздушный винт, создающий тягу "
            f"для несущей схемы «{roles['platform']}»"
        )
    elif motor != "none":
        desc_parts.append("силовая установка без воздушного винта")
    else:
        desc_parts.append("только несущая схема без двигателя")
    description = "; ".join(desc_parts)

    candidate_id = stable_id(
        "agg",
        platform,
        motor,
        "prop" if has_propeller else "noprop",
        *keys,
    )
    return AggregateCandidate(
        id=candidate_id,
        enumeration_index=enumeration_index,
        platform=platform,
        motor=motor,
        has_propeller=bool(has_propeller),
        primitive_keys=tuple(keys),
        node_ids=tuple(node.id for node in nodes),
        node_names=tuple(str(node.name) for node in nodes),
        roles=roles,
        links=links,
        score=float(scores["score"]),
        threshold=float(scores["threshold"]),
        satisfactory=bool(scores["satisfactory"]),
        verdict=verdict,
        reason=reason,
        breakdown=dict(scores["breakdown"]),
        weighted=dict(scores["weighted"]),
        combination_label=label,
        description=description,
        missing_components=tuple(missing),
    )


def enumerate_aggregate_candidates(
    graph: KnowledgeGraph,
    *,
    threshold: float = TASK_RELEVANCE_THRESHOLD,
    primitives: Optional[Mapping[str, KnowledgeNode]] = None,
) -> List[AggregateCandidate]:
    """Systematically enumerate platform x motor x propulsor candidates.

    The search grid is:
      * platforms: balloon, kite, large_kite;
      * motors: none, horse_team, steam_engine, rubber_motor, ice;
      * propeller: absent, or present for mechanical motors (steam/rubber/ice).

    Candidates are returned in deterministic enumeration order. Scores are
    feasibility/correspondence values in 0..1; ``satisfactory`` is score > threshold.

    ``primitives`` may inject role nodes resolved by an upstream stage (for
    example understanding-driven :func:`discover_flight_roles`); when omitted,
    the vocabulary is resolved from the graph itself.
    """
    # [ru] «none» — это не узел графа, а отсутствие силовой установки.
    needed = (set(PLATFORM_KEYS) | set(MOTOR_KEYS) | {"propeller"}) - {"none"}
    if primitives is None:
        primitives = resolve_flight_primitives(graph)
        if needed - set(primitives):
            if missing_flight_primitives(graph):
                prepared, primitives, _ = prepare_flight_graph(graph)
                # [ru] Граф-копия нужен только для разрешения отсутствующих
                #     примитивов; идентификаторы детерминированы.
                _ = prepared
    else:
        primitives = dict(primitives)
        missing_keys = sorted(needed - set(primitives))
        if missing_keys:
            raise ValueError(
                "injected primitives are incomplete: " + ", ".join(missing_keys)
            )
    candidates: List[AggregateCandidate] = []
    index = 0
    for platform in PLATFORM_KEYS:
        for motor in MOTOR_KEYS:
            if motor == "none":
                prop_options: Tuple[bool, ...] = (False,)
            elif motor == "horse_team":
                prop_options = (False,)
            else:
                prop_options = (False, True)
            for has_propeller in prop_options:
                index += 1
                candidates.append(
                    _candidate_from_roles(
                        graph,
                        primitives,
                        platform=platform,
                        motor=motor,
                        has_propeller=has_propeller,
                        enumeration_index=index,
                        threshold=threshold,
                    )
                )
    return candidates


def select_best_aggregate(
    candidates: Sequence[AggregateCandidate],
) -> Optional[AggregateCandidate]:
    """Deterministically choose the best candidate.

    Satisfactory candidates outrank all others; within a group the higher score
    wins, then the earlier enumeration index (stable id as final tie-breaker).
    """
    items = list(candidates or [])
    if not items:
        return None
    return min(
        items,
        key=lambda item: (
            0 if item.satisfactory else 1,
            -float(item.score),
            int(item.enumeration_index),
            str(item.id),
        ),
    )


def candidate_by_combination(
    candidates: Iterable[AggregateCandidate],
    platform: str,
    motor: str,
    has_propeller: bool,
) -> Optional[AggregateCandidate]:
    for item in candidates:
        if (
            item.platform == platform
            and item.motor == motor
            and bool(item.has_propeller) == bool(has_propeller)
        ):
            return item
    return None


__all__ = [
    "AggregateCandidate",
    "COMPATIBILITY_TABLE",
    "COMPONENT_TITLES",
    "FEATURE_WEIGHTS",
    "MOTOR_LABELS",
    "MOTOR_POWER",
    "PLATFORM_FEATURES",
    "PLATFORM_LABELS",
    "TASK_RELEVANCE_THRESHOLD",
    "candidate_by_combination",
    "compatibility_score",
    "drive_score",
    "enumerate_aggregate_candidates",
    "score_aggregate",
    "select_best_aggregate",
]
