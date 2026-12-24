# agi_evolution/knowledge/hypotheses/bridge_long_span.py
"""
[ru] Сценарий решения задачи «мост сверхбольшого пролёта на несущих канатах».

Схема (та же, что для изобретения аэроплана и парусника):
  1. понимание задачи (движок ``TaskUnderstandingEngine``);
  2. поиск в графе знаний узлов-аналогов под роли решения (пилоны, несущие
     канаты, натяжители/анкеры, ванты-подвески, полотно пролёта, балка
     жёсткости, фундамент, высокопрочный материал);
  3. перебор агрегатов «роль → узел графа» с оценкой семантической близости
     конкатенации описаний кандидата к формулировке задачи
     (``candidate_relevance``) и прозрачной модели реализуемости висячего моста;
  4. выбор лучшего кандидата.

Проверяемое описание конструкции (что именно описывает пользователь):
береговые пилоны держат два толстых несущих каната; концы канатов закреплены
в натяжителях (анкерах) на берегах; к несущим канатам с регулярным шагом
прикреплены ванты-подвески, поддерживающие полотно пролёта. Это схема
**висячего моста** (suspension bridge): нагрузка полотна через подвески
передаётся в несущий канат, работающий на растяжение, а тот — в пилоны и
береговые анкеры.

Модуль чистый (stdlib + domain + слой knowledge) и не рисует, не обращается к БД.
[en] Scenario for "very large-span bridge on load-bearing cables": task
understanding, graph analogue search for roles, aggregate enumeration with
semantic relevance and a transparent suspension-bridge feasibility model.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from agi_evolution.domain.entities.knowledge_graph import (
    KnowledgeGraph,
    KnowledgeNode,
    cosine_similarity,
    embed_text,
    stable_id,
)
from agi_evolution.domain.entities.knowledge_task import TaskUnderstanding
from agi_evolution.knowledge.hypotheses.candidate import (
    TASK_RELEVANCE_THRESHOLD,
    candidate_relevance,
)
from agi_evolution.knowledge.keyword import keyword_search_nodes
from agi_evolution.knowledge.understanding import TaskUnderstandingEngine

DEFAULT_TASK = (
    "Разработать конструкцию моста сверхбольшого пролёта: два береговых пилона "
    "поддерживают два толстых несущих каната, концы канатов закреплены в "
    "натяжителях на берегах, а к несущим канатам с регулярным шагом прикреплены "
    "ванты-подвески, поддерживающие полотно пролёта"
)

# [ru] (роль, семантический запрос, keyword-стемы, допустимые типы, роль в
#      решении, ядро?)
# [en] (role, semantic query, keyword stems, allowed types, role role, core?)
BRIDGE_ROLES: Tuple[Tuple[str, str, Tuple[str, ...], Tuple[str, ...], str, bool], ...] = (
    (
        "pylon",
        "пилон моста, береговая башня, поддерживающая несущий канат "
        "и передающая его нагрузку в основание",
        ("пилон", "башн", "бык", "опор", "стойк"),
        ("pylon", "support", "structure", "element", "part"),
        "береговые пилоны, поднимающие несущие канаты над полотном",
        True,
    ),
    (
        "main_cable",
        "несущий канат, работающий на растяжение и удерживающий подвески "
        "и полотно пролёта",
        ("канат", "трос", "несущ", "преднапряж", "пучок", "арматурн"),
        ("cable", "part", "element", "mechanism", "material", "concept"),
        "два толстых несущих каната между пилонами и береговыми анкерами",
        True,
    ),
    (
        "anchorage",
        "натяжитель и анкерное устройство, закрепляющее конец несущего каната "
        "на берегу и создающее натяжение",
        ("натяж", "анкер", "упор", "закреп", "лебедк", "полиспаст", "домкрат"),
        ("device", "mechanism", "support", "element", "part", "concept"),
        "береговые натяжители/анкеры, принимающие горизонтальное натяжение каната",
        True,
    ),
    (
        "hanger",
        "ванта-подвеска, соединяющая несущий канат с полотном пролёта "
        "с регулярным шагом",
        ("вант", "ванта", "подвес", "вертикальн", "стойк", "подвест"),
        ("cable", "element", "part", "device", "mechanism"),
        "ванты-подвески, передающие вес полотна в несущие канаты",
        True,
    ),
    (
        "deck",
        "полотно пролёта и проезжая часть, распределяющие нагрузку между "
        "подвесками",
        ("пролетн", "пролётн", "проезж", "полотн", "настил", "строен", "балк", "вантир"),
        ("structure", "assembly", "part", "span", "deck", "element", "concept"),
        "полотно пролёта, подвешенное на вантах к несущим канатам",
        True,
    ),
    (
        "stiffening_girder",
        "балка жёсткости, придающая пролёту жёсткость против изгиба "
        "и кручения при ветре",
        ("балк", "жёсткост", "жесткост", "ферм", "пояс", "затяжк"),
        ("part", "element", "structure", "concept"),
        "балка жёсткости, защищающая висячий пролёт от изгиба и кручения",
        False,
    ),
    (
        "foundation",
        "фундамент или устой, передающий нагрузку от пилона и анкера на грунт",
        ("фундамент", "устой", "сва", "ростверк", "берег", "конус", "грунт"),
        ("foundation", "support", "structure", "element", "part", "material"),
        "фундамент и устой под пилонами и анкерами",
        False,
    ),
    (
        "material",
        "высокопрочный материал несущего каната и полотна для очень больших "
        "растягивающих усилий",
        ("стал", "бетон", "высокопрочн", "материал", "железобетон", "арматур"),
        ("material", "substance"),
        "высокопрочная сталь и бетон для канатов, пилонов и полотна",
        False,
    ),
)
CORE_ROLES: Tuple[str, ...] = tuple(spec[0] for spec in BRIDGE_ROLES if spec[5])
SUPPORT_ROLES: Tuple[str, ...] = tuple(spec[0] for spec in BRIDGE_ROLES if not spec[5])
ROLE_TITLES: Dict[str, str] = {spec[0]: spec[4] for spec in BRIDGE_ROLES}
BRIDGE_ROLES_TITLES_ORDER: Tuple[str, ...] = tuple(spec[0] for spec in BRIDGE_ROLES)

# [ru] Профильный (самый «свой») тип узла для роли: узел такого типа получает
#      небольшой бонус, чтобы пилоном выбирался узел-пилон, а не опорная деталь.
# [en] The role's own/topical node type: a node of that type gets a small bonus so
#      the pylon role picks a pylon node, not a generic support part.
PRIMARY_TYPES: Dict[str, str] = {
    "pylon": "pylon",
    "main_cable": "cable",
    "anchorage": "device",
    "hanger": "element",
    "deck": "span",
    "stiffening_girder": "part",
    "foundation": "foundation",
    "material": "material",
}
PRIMARY_TYPE_BONUS = 0.10

# [ru] Веса компонентов оценки (сумма = 1.0).
# [en] Component weights of the score (sum = 1.0).
FEATURE_WEIGHTS: Dict[str, float] = {
    "semantic": 0.22,
    "span": 0.30,
    "role_fit": 0.30,
    "anchor": 0.06,
    "deck": 0.06,
    "materials": 0.06,
}
COMPONENT_TITLES: Dict[str, str] = {
    "semantic": "семантическая близость задаче",
    "span": "несущая способность пролёта (ядро ролей)",
    "role_fit": "профильность узлов под свои роли (тип)",
    "anchor": "закрепление несущего каната на берегу",
    "deck": "наличие полотна пролёта",
    "materials": "вспомогательные понятия (жёсткость, фундамент, материал)",
}

# [ru] Реализуемость висячего моста по наличию четырёх критических ролей:
#      пилон, несущий канат, натяжитель/анкер, ванта-подвеска.
# [en] Suspension feasibility from the four critical roles.
SPAN_TABLE: Dict[Tuple[bool, bool, bool, bool], float] = {
    (True, True, True, True): 0.97,   # пилон + канат + анкер + подвеска
    (True, True, True, False): 0.42,  # нечем подвесить полотно
    (True, True, False, True): 0.22,  # канат не закреплён и не натянут
    (True, False, True, True): 0.12,  # нет несущего каната
    (False, True, True, True): 0.15,  # канат не поднят над пролётом
    (True, True, False, False): 0.10,
    (True, False, True, False): 0.06,
    (True, False, False, True): 0.05,
    (False, True, True, False): 0.05,
    (False, True, False, True): 0.04,
    (False, False, True, True): 0.03,
    (True, False, False, False): 0.03,
    (False, True, False, False): 0.02,
    (False, False, True, False): 0.02,
    (False, False, False, True): 0.02,
    (False, False, False, False): 0.0,
}


@dataclass(frozen=True)
class RoleCandidate:
    role: str
    name: str
    node_id: str
    node_type: str
    similarity: float
    source: str  # "understanding" | "graph_search"
    description: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "role": self.role,
            "name": self.name,
            "node_id": self.node_id,
            "node_type": self.node_type,
            "similarity": round(float(self.similarity), 6),
            "source": self.source,
            "description": self.description,
        }


@dataclass
class BridgeRoleDiscovery:
    task: str
    understanding: TaskUnderstanding
    candidates: Dict[str, List[RoleCandidate]] = field(default_factory=dict)
    best: Dict[str, RoleCandidate] = field(default_factory=dict)
    trace: Dict[str, Any] = field(default_factory=dict)

    def summary(self) -> Dict[str, Any]:
        return {
            "task": self.task,
            "clarified_task": self.understanding.clarified_task,
            "understanding": self.understanding.summary(),
            "roles": {
                role: [candidate.to_dict() for candidate in items]
                for role, items in self.candidates.items()
            },
            "best": {
                role: candidate.to_dict()
                for role, candidate in self.best.items()
            },
        }


@dataclass
class BridgeCandidate:
    id: str
    index: int
    role_nodes: Dict[str, Optional[RoleCandidate]]
    node_ids: Tuple[str, ...]
    node_names: Tuple[str, ...]
    links: Tuple[Dict[str, Any], ...]
    semantic_cosine: float
    semantic_relevance: float
    components: Dict[str, float]
    weighted: Dict[str, float]
    score: float
    threshold: float
    satisfactory: bool
    verdict: str
    mechanism: str
    missing_roles: Tuple[str, ...]
    suspension: Optional[Dict[str, Any]] = None

    @property
    def label(self) -> str:
        return " + ".join(
            self.role_nodes[role].name
            for role in CORE_ROLES
            if self.role_nodes.get(role) is not None
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "index": self.index,
            "label": self.label,
            "roles": {
                role: (candidate.to_dict() if candidate else None)
                for role, candidate in self.role_nodes.items()
            },
            "node_ids": list(self.node_ids),
            "node_names": list(self.node_names),
            "links": [dict(link) for link in self.links],
            "semantic_cosine": round(float(self.semantic_cosine), 6),
            "semantic_relevance": round(float(self.semantic_relevance), 6),
            "components": {k: round(float(v), 6) for k, v in self.components.items()},
            "weighted": {k: round(float(v), 6) for k, v in self.weighted.items()},
            "score": round(float(self.score), 6),
            "threshold": float(self.threshold),
            "satisfactory": bool(self.satisfactory),
            "verdict": self.verdict,
            "mechanism": self.mechanism,
            "missing_roles": list(self.missing_roles),
            "suspension": dict(self.suspension) if self.suspension else None,
        }


def _hybrid_scores(graph: KnowledgeGraph, query: str, stems: Sequence[str]) -> Dict[str, float]:
    vector = embed_text(query)
    semantic = {
        node.id: cosine_similarity(vector, node.embedding)
        for node in graph.nodes.values()
    }
    keyword_map: Dict[str, float] = {}
    for stem in stems:
        for node, score in keyword_search_nodes(graph, stem):
            keyword_map[node.id] = max(keyword_map.get(node.id, 0.0), float(score))
    result: Dict[str, float] = {}
    for node_id in set(semantic) | set(keyword_map):
        result[node_id] = 0.7 * semantic.get(node_id, 0.0) + 0.3 * keyword_map.get(node_id, 0.0)
    return result


def _role_qualified(node: KnowledgeNode, stems: Sequence[str], allowed_types: Sequence[str]) -> Tuple[bool, bool, bool]:
    """[ru] Узел подходит роли по типу и ключу; флаги совпадения в имени и точного имени."""
    if allowed_types and node.node_type not in allowed_types:
        return False, False, False
    name = node.name.strip().lower()
    description = node.description.lower()
    name_hit = any(stem in name for stem in stems)
    exact_hit = any(name == stem for stem in stems)
    text_hit = any(stem in description for stem in stems)
    return (name_hit or text_hit), name_hit, exact_hit


def discover_bridge_roles(
    graph: KnowledgeGraph,
    task: str = DEFAULT_TASK,
    *,
    understanding: Optional[TaskUnderstanding] = None,
    per_role: int = 4,
    min_similarity: float = 0.18,
) -> BridgeRoleDiscovery:
    """[ru] Найти узлы-аналоги графа под каждую роль решения."""
    text = " ".join(str(task or "").strip().split())
    realized = understanding or TaskUnderstandingEngine(graph).understand(text)
    understood_ids = {e.node_id for e in realized.entities if e.node_id}

    candidates: Dict[str, List[RoleCandidate]] = {}
    best: Dict[str, RoleCandidate] = {}
    for role, query, stems, allowed_types, _title, _core in BRIDGE_ROLES:
        scored = _hybrid_scores(graph, query, stems)
        pool: List[RoleCandidate] = []
        for node_id, similarity in scored.items():
            node = graph.nodes.get(node_id)
            if node is None:
                continue
            qualified, name_hit, exact_hit = _role_qualified(node, stems, allowed_types)
            if not qualified:
                continue
            score = float(similarity) + (0.10 if name_hit else 0.0) + (0.08 if exact_hit else 0.0)
            if node.node_type == PRIMARY_TYPES.get(role):
                score += PRIMARY_TYPE_BONUS
            if score < min_similarity:
                continue
            pool.append(RoleCandidate(
                role=role,
                name=node.name,
                node_id=node.id,
                node_type=node.node_type,
                similarity=score,
                source="understanding" if node.id in understood_ids else "graph_search",
                description=node.description,
            ))
        pool.sort(key=lambda item: (-item.similarity, item.name))
        ranked = pool[: max(1, per_role)]
        candidates[role] = ranked
        if ranked:
            best[role] = ranked[0]

    trace = {
        "task": text,
        "clarified_task": realized.clarified_task,
        "entities": [e.name for e in realized.entities],
        "roles": {role: [c.name for c in items] for role, items in candidates.items()},
    }
    return BridgeRoleDiscovery(
        task=text, understanding=realized, candidates=candidates, best=best, trace=trace
    )


def span_capability(role_nodes: Dict[str, Optional[RoleCandidate]]) -> float:
    key = (
        role_nodes.get("pylon") is not None,
        role_nodes.get("main_cable") is not None,
        role_nodes.get("anchorage") is not None,
        role_nodes.get("hanger") is not None,
    )
    return float(SPAN_TABLE.get(key, 0.0))


def _role_type_match(candidate: Optional[RoleCandidate], role: str) -> bool:
    """[ru] Узел профильного (самого «своего») типа для роли."""
    """[en] The node is of the role's topical type."""
    return candidate is not None and candidate.node_type == PRIMARY_TYPES.get(role)


# ---------------------------------------------------------------------------
# [ru] Механика висячего моста (приближение параболой) и выбор провиса.
#      Единицы условные: вес полотна на единицу длины w = 1.
# [en] Suspension-bridge mechanics (parabolic approximation) and sag choice.
# ---------------------------------------------------------------------------
DEFAULT_SAG_RATIO = 0.10        # типичное отношение провиса к пролёту f/L
MAX_SAG_RATIO = 0.125           # ограничение по высоте пилона


@dataclass
class SuspensionPerformance:
    span: float
    sag_ratio: float
    sag: float
    horizontal_tension: float          # H = wL^2 / (8 f)
    cable_tension_per_span: float      # T / (w L), безразмерно
    cable_length_ratio: float          # длина каната / пролёт
    tower_height_ratio: float          # высота пилона над полотном / пролёт
    hangers_for_spacing: float
    utilization: Optional[float]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "span": round(float(self.span), 4),
            "sag_ratio": round(float(self.sag_ratio), 4),
            "sag": round(float(self.sag), 4),
            "horizontal_tension": round(float(self.horizontal_tension), 4),
            "cable_tension_per_span": round(float(self.cable_tension_per_span), 4),
            "cable_length_ratio": round(float(self.cable_length_ratio), 4),
            "tower_height_ratio": round(float(self.tower_height_ratio), 4),
            "hangers_for_spacing": round(float(self.hangers_for_spacing), 3),
            "utilization": (
                round(float(self.utilization), 4) if self.utilization is not None else None
            ),
        }


def suspension_performance(
    span: float,
    *,
    load: float = 1.0,
    sag_ratio: float = DEFAULT_SAG_RATIO,
    hanger_spacing: float = 0.02,
    cable_area: Optional[float] = None,
    allowable_stress: Optional[float] = None,
) -> SuspensionPerformance:
    """[ru] Показатели висячего моста при заданном провисе.

    Максимальное натяжение каната у пилона ``T = H·sqrt(1 + 16 r^2)``,
    где ``H = w L / (8 r)``, ``r = f / L`` — относительный провис. Коэффициент
    использования — отношение `T` к допускаемому ``allowable_stress · cable_area``.
    """
    span = max(1e-9, float(span))
    r = max(1e-4, float(sag_ratio))
    w = max(1e-9, float(load))
    horizontal = w * span / (8.0 * r)
    tension = horizontal * math.sqrt(1.0 + 16.0 * r * r)
    cable_length_ratio = 1.0 + (8.0 / 3.0) * r * r
    tower_height_ratio = r
    hanger_spacing = max(1e-4, float(hanger_spacing))
    hangers = span / (hanger_spacing * span) if hanger_spacing * span else 1.0
    utilization: Optional[float] = None
    if cable_area and allowable_stress:
        capacity = float(cable_area) * float(allowable_stress)
        utilization = tension / capacity if capacity > 0 else None
    return SuspensionPerformance(
        span=span,
        sag_ratio=r,
        sag=r * span,
        horizontal_tension=horizontal,
        cable_tension_per_span=tension / (w * span),
        cable_length_ratio=cable_length_ratio,
        tower_height_ratio=tower_height_ratio,
        hangers_for_spacing=hangers,
        utilization=utilization,
    )


def optimize_suspension(
    span: float = 1.0,
    *,
    load: float = 1.0,
    max_sag_ratio: float = MAX_SAG_RATIO,
) -> SuspensionPerformance:
    """[ru] Выбрать провис: натяжение монотонно падает с ростом ``r``, поэтому
    берём максимально допустимый (наибольший провис, пока пилон приемлем) —
    так несущий канат и анкеры разгружаются при том же пролёте."""
    r = float(max_sag_ratio)
    return suspension_performance(span, load=load, sag_ratio=r)


def _verdict(role_nodes: Dict[str, Optional[RoleCandidate]], score: float, threshold: float) -> Tuple[str, str]:
    pylon = role_nodes.get("pylon") is not None
    cable = role_nodes.get("main_cable") is not None
    anchor = role_nodes.get("anchorage") is not None
    hanger = role_nodes.get("hanger") is not None
    deck = role_nodes.get("deck") is not None
    if pylon and cable and anchor and hanger and deck and score > threshold:
        return (
            "Работоспособное решение: висячий мост сверхбольшого пролёта. "
            "Полотно держат ванты-подвески, подвески — два несущих каната, "
            "канаты через пилоны замкнуты на береговые натяжители.",
            "Нагрузка полотна → ванты-подвески → несущий канат (растяжение) → "
            "пилон (сжатие) → береговой анкер и фундамент. Провис каната задаёт "
            "горизонтальную распорную силу, которую принимает анкер.",
        )
    if pylon and cable and anchor and not hanger:
        return (
            "Частичное решение: несущие канаты натянуты между пилонами и анкерами, "
            "но нет подвесок — полотно не на чем держать.",
            "Несущий канат работает на растяжение, однако без вант-подвесок вес "
            "полотна не передаётся в канат.",
        )
    if pylon and cable and hanger and not anchor:
        return (
            "Неустойчиво: канат поднят на пилоны и держит подвески, но концы не "
            "закреплены в натяжителях — несущий канат не натянут.",
            "Без береговых анкеров горизонтальная распорная сила каната не "
            "уравновешена, система расползётся.",
        )
    if pylon and not cable:
        return (
            "Нет решения: есть пилоны, но нет несущего каната — пролёт не перекрыт.",
            "Пилоны лишь поднимают канат; без каната и подвесок нагрузку держать нечему.",
        )
    return (
        "Слабое решение: не хватает критических ролей — висячий пролёт не собрать.",
        "Для сверхбольшого пролёта нужны одновременно пилоны, несущие канаты, "
        "береговые натяжители и ванты-подвески.",
    )


def _mechanism_links(role_nodes: Dict[str, Optional[RoleCandidate]]) -> List[Dict[str, Any]]:
    links: List[Dict[str, Any]] = []

    def name(role: str) -> str:
        candidate = role_nodes.get(role)
        return candidate.name if candidate else ""

    if name("hanger") and name("main_cable"):
        links.append({"source": name("hanger"), "target": name("main_cable"), "relation": "подвешена к"})
    if name("hanger") and name("deck"):
        links.append({"source": name("hanger"), "target": name("deck"), "relation": "поддерживает"})
    if name("main_cable") and name("pylon"):
        links.append({"source": name("main_cable"), "target": name("pylon"), "relation": "опирается на"})
    if name("main_cable") and name("anchorage"):
        links.append({"source": name("main_cable"), "target": name("anchorage"), "relation": "закреплён в"})
    if name("anchorage") and name("foundation"):
        links.append({"source": name("anchorage"), "target": name("foundation"), "relation": "передаёт усилие в"})
    if name("pylon") and name("foundation"):
        links.append({"source": name("pylon"), "target": name("foundation"), "relation": "опирается на"})
    if name("deck") and name("stiffening_girder"):
        links.append({"source": name("deck"), "target": name("stiffening_girder"), "relation": "усилено"})
    if name("material") and name("main_cable"):
        links.append({"source": name("material"), "target": name("main_cable"), "relation": "материал"})
    return [link for link in links if link["source"] and link["target"]]


def _internal_links(graph: KnowledgeGraph, node_ids: Sequence[str]) -> List[Dict[str, Any]]:
    wanted = set(node_ids)
    links: List[Dict[str, Any]] = []
    for edge in sorted(graph.edges.values(), key=lambda item: item.id):
        if edge.source_id in wanted and edge.target_id in wanted and edge.source_id != edge.target_id:
            source = graph.nodes.get(edge.source_id)
            target = graph.nodes.get(edge.target_id)
            if source is None or target is None:
                continue
            links.append({
                "source": source.name,
                "target": target.name,
                "relation": edge.edge_type,
                "weight": round(float(edge.weight), 4),
                "description": edge.description,
                "kind": "graph",
            })
    return links


def _score_candidate(
    role_nodes: Dict[str, Optional[RoleCandidate]],
    *,
    semantic_relevance: float,
    threshold: float,
) -> Tuple[Dict[str, float], Dict[str, float], float, bool]:
    support_points = (
        (0.5 if role_nodes.get("stiffening_girder") is not None else 0.0)
        + (0.3 if role_nodes.get("foundation") is not None else 0.0)
        + (0.2 if role_nodes.get("material") is not None else 0.0)
    )
    fit_values = [
        (
            min(1.0, float(role_nodes[role].similarity))
            if (
                role_nodes.get(role) is not None
                and _role_type_match(role_nodes[role], role)
            )
            else 0.0
        )
        for role in CORE_ROLES
    ]
    role_fit = sum(fit_values) / len(fit_values) if fit_values else 0.0
    components = {
        "semantic": float(semantic_relevance),
        "span": span_capability(role_nodes),
        "role_fit": role_fit,
        "anchor": 1.0 if role_nodes.get("anchorage") is not None else 0.0,
        "deck": 1.0 if role_nodes.get("deck") is not None else 0.0,
        "materials": min(1.0, support_points),
    }
    weighted = {key: components[key] * FEATURE_WEIGHTS[key] for key in FEATURE_WEIGHTS}
    total = max(0.0, min(1.0, round(sum(weighted.values()), 6)))
    return components, weighted, total, total > float(threshold)


def enumerate_bridge_candidates(
    graph: KnowledgeGraph,
    discovery: BridgeRoleDiscovery,
    *,
    threshold: float = TASK_RELEVANCE_THRESHOLD,
    variants: int = 3,
    include_missing: bool = True,
    support_top: int = 1,
    max_candidates: int = 24,
    span: float = 1.0,
) -> List[BridgeCandidate]:
    """[ru] Перебрать агрегаты «роль → узел графа» и оценить их."""
    task_vector = list(discovery.understanding.embedding or embed_text(discovery.task))

    def options(role: str) -> List[Optional[RoleCandidate]]:
        items: List[Optional[RoleCandidate]] = []
        if role in CORE_ROLES:
            items = list(discovery.candidates.get(role, [])[: max(1, variants)])
            if include_missing and role in ("pylon", "main_cable", "anchorage", "hanger", "deck"):
                items = items + [None]
        else:
            items = list(discovery.candidates.get(role, [])[: max(1, support_top)])
        return items or [None]

    role_options = {role: options(role) for role, *_ in BRIDGE_ROLES}

    aggregates: List[Dict[str, Optional[RoleCandidate]]] = [dict()]
    for role, *_rest in BRIDGE_ROLES:
        aggregates = [
            {**current, role: option}
            for current in aggregates
            for option in role_options[role]
        ]

    candidates: List[BridgeCandidate] = []
    for role_nodes in aggregates:
        node_ids = tuple(
            candidate.node_id
            for role in BRIDGE_ROLES_TITLES_ORDER
            if (candidate := role_nodes.get(role)) is not None
        )
        if not node_ids:
            continue
        relevance = candidate_relevance(task_vector, graph, node_ids, threshold=threshold)
        components, weighted, total, satisfactory = _score_candidate(
            role_nodes,
            semantic_relevance=float(relevance["relevance_score"]),
            threshold=threshold,
        )
        verdict, mechanism = _verdict(role_nodes, total, threshold)
        graph_links = _internal_links(graph, node_ids)
        synthetic = _mechanism_links(role_nodes)
        links = tuple(
            [{**link, "kind": "graph"} for link in graph_links]
            + [{**link, "kind": "mechanism"} for link in synthetic]
        )
        missing = tuple(
            role for role in CORE_ROLES if role_nodes.get(role) is None
        )
        performance = optimize_suspension(span=span)
        candidate_id = stable_id("bridge", *sorted(node_ids))
        candidates.append(BridgeCandidate(
            id=candidate_id,
            index=0,
            role_nodes=role_nodes,
            node_ids=node_ids,
            node_names=tuple(graph.nodes[node_id].name for node_id in node_ids),
            links=links,
            semantic_cosine=float(relevance["cosine"]),
            semantic_relevance=float(relevance["relevance_score"]),
            components=components,
            weighted=weighted,
            score=total,
            threshold=float(threshold),
            satisfactory=satisfactory,
            verdict=verdict,
            mechanism=mechanism,
            missing_roles=missing,
            suspension=performance.to_dict(),
        ))

    candidates.sort(key=lambda item: (-item.score, item.id))
    if max_candidates and len(candidates) > max_candidates:
        keep: List[BridgeCandidate] = []
        chosen: set = set()
        by_signature: Dict[Tuple[str, ...], BridgeCandidate] = {}
        for candidate in candidates:
            by_signature.setdefault(candidate.missing_roles, candidate)
        for _signature, candidate in sorted(by_signature.items(), key=lambda kv: -kv[1].score):
            keep.append(candidate)
            chosen.add(candidate.id)
        for candidate in candidates:
            if len(keep) >= max_candidates:
                break
            if candidate.id not in chosen:
                keep.append(candidate)
                chosen.add(candidate.id)
        candidates = keep[:max_candidates]
    for index, candidate in enumerate(candidates, start=1):
        candidate.index = index
    return candidates


def select_best_bridge_candidate(
    candidates: Sequence[BridgeCandidate],
) -> Optional[BridgeCandidate]:
    items = list(candidates or [])
    if not items:
        return None
    return min(
        items,
        key=lambda item: (
            0 if item.satisfactory else 1,
            -float(item.score),
            int(item.index),
            str(item.id),
        ),
    )


__all__ = [
    "BRIDGE_ROLES",
    "BRIDGE_ROLES_TITLES_ORDER",
    "COMPONENT_TITLES",
    "CORE_ROLES",
    "DEFAULT_SAG_RATIO",
    "DEFAULT_TASK",
    "FEATURE_WEIGHTS",
    "MAX_SAG_RATIO",
    "PRIMARY_TYPES",
    "ROLE_TITLES",
    "SPAN_TABLE",
    "SUPPORT_ROLES",
    "BridgeCandidate",
    "BridgeRoleDiscovery",
    "RoleCandidate",
    "SuspensionPerformance",
    "discover_bridge_roles",
    "enumerate_bridge_candidates",
    "optimize_suspension",
    "select_best_bridge_candidate",
    "span_capability",
    "suspension_performance",
]
