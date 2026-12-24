# agi_evolution/knowledge/hypotheses/sailing_upwind.py
"""
[ru] Сценарий решения задачи «движение парусного судна против ветра».

Схема (та же, что для изобретения аэроплана):
  1. понимание задачи (движок ``TaskUnderstandingEngine``);
  2. поиск в графе знаний узлов-аналогов под роли решения (корпус, парус,
     киль, манёвр лавировки, вымпельный ветер, подъёмная сила, равнодействующая);
  3. перебор агрегатов «роль → узел графа» с оценкой семантической близости
     конкатенации описаний кандидата к формулировке задачи
     (``candidate_relevance``) и прозрачной модели реализуемости движения
     против ветра;
  4. выбор лучшего кандидата.

Модуль чистый (stdlib + domain + слой knowledge) и не рисует, не обращается к БД.
[en] Scenario for "sailing upwind": task understanding, graph analogue search
for solution roles, aggregate enumeration with semantic relevance and a
transparent upwind feasibility model, and best-candidate selection.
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
    "Обеспечить движение парусного судна против ветра — курсом под углом "
    "к направлению ветра (в бейдевинд), с продвижением к наветренной цели"
)

# [ru] (роль, семантический запрос, keyword-стемы, допустимые типы, роль в решении, ядро?)
SAILING_ROLES: Tuple[Tuple[str, str, Tuple[str, ...], Tuple[str, ...], str, bool], ...] = (
    (
        "hull",
        "корпус судна как носитель человека и паруса, удерживаемый на воде",
        ("судн", "корпус", "яхт", "лодк", "бот"),
        ("vessel", "device", "part"),
        "несущий корпус, связывающий человека, парус и киль",
        True,
    ),
    (
        "sail",
        "парус создаёт движущую силу за счёт перепада давления на его сторонах",
        ("парус", "спиннакер", "стаксель", "грот", "шверт"),
        ("part", "device", "mechanism"),
        "аэродинамическая поверхность, создающая тягу из энергии ветра",
        True,
    ),
    (
        "keel",
        "киль противодействует боковому дрейфу судна, гидродинамический профиль",
        ("киль", "шверт", "плавник"),
        ("part", "device", "concept"),
        "боковое сопротивление, превращающее крен силы паруса в ход вперёд",
        True,
    ),
    (
        "maneuver",
        "движение против ветра переменными галсами, поворот оверштаг",
        ("лавиров", "лавирован", "галс", "оверштаг"),
        ("process", "concept", "maneuver", "method"),
        "манёвр, позволяющий галсами продвигаться к наветренной цели",
        True,
    ),
    (
        "lift",
        "подъёмная сила крыла при обтекании воздуха под углом атаки",
        ("подъёмная сила", "подъемная сила", "тяга"),
        ("force", "quantity"),
        "продольная составляющая аэродинамической силы на парусе",
        False,
    ),
    (
        "apparent_wind",
        "вымпельный ветер, ощущаемый на движущемся судне",
        ("вымпельный ветер", "видимый ветер", "ветер от движения", "ветер"),
        ("phenomenon", "substance", "concept"),
        "сумма истинного ветра и встречного потока от хода судна",
        False,
    ),
    (
        "resultant",
        "равнодействующая всех сил, действующих на тело, сложение векторов",
        ("равнодействующ", "полигон сил", "параллелограмм сил", "сложение сил"),
        ("quantity", "concept", "mechanism", "force"),
        "векторная сумма сил паруса, киля и сопротивления",
        False,
    ),
)
CORE_ROLES: Tuple[str, ...] = tuple(spec[0] for spec in SAILING_ROLES if spec[5])
SUPPORT_ROLES: Tuple[str, ...] = tuple(spec[0] for spec in SAILING_ROLES if not spec[5])
ROLE_TITLES: Dict[str, str] = {spec[0]: spec[4] for spec in SAILING_ROLES}
SAILING_ROLES_TITLES_ORDER: Tuple[str, ...] = tuple(spec[0] for spec in SAILING_ROLES)

# [ru] Веса компонентов оценки (сумма = 1.0).
FEATURE_WEIGHTS: Dict[str, float] = {
    "semantic": 0.42,
    "upwind": 0.28,
    "drive": 0.12,
    "anti_leeway": 0.10,
    "support": 0.08,
}
COMPONENT_TITLES: Dict[str, str] = {
    "semantic": "семантическая близость задаче",
    "upwind": "способность идти против ветра",
    "drive": "движущая сила паруса",
    "anti_leeway": "сопротивление боковому дрейфу",
    "support": "вспомогательные понятия",
}

# [ru] Реализуемость движения против ветра по наличию критических ролей.
UPWIND_TABLE: Dict[Tuple[bool, bool, bool], float] = {
    (True, True, True): 0.97,   # парус + киль + лавировка
    (True, True, False): 0.55,  # есть тяга и киль, но нет хода к ветру
    (True, False, True): 0.35,  # есть тяга и манёвр, но сносит
    (False, True, True): 0.08,  # нечем создавать тягу
    (True, False, False): 0.20,
    (False, True, False): 0.05,
    (False, False, True): 0.06,
    (False, False, False): 0.0,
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
class SailingRoleDiscovery:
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
class SailingCandidate:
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
    angles: Optional[Dict[str, Any]] = None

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
            "angles": dict(self.angles) if self.angles else None,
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


def discover_sailing_roles(
    graph: KnowledgeGraph,
    task: str = DEFAULT_TASK,
    *,
    understanding: Optional[TaskUnderstanding] = None,
    per_role: int = 4,
    min_similarity: float = 0.20,
) -> SailingRoleDiscovery:
    """[ru] Найти узлы-аналоги графа под каждую роль решения."""
    text = " ".join(str(task or "").strip().split())
    realized = understanding or TaskUnderstandingEngine(graph).understand(text)
    understood_ids = {e.node_id for e in realized.entities if e.node_id}

    candidates: Dict[str, List[RoleCandidate]] = {}
    best: Dict[str, RoleCandidate] = {}
    for role, query, stems, allowed_types, _title, _core in SAILING_ROLES:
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
    return SailingRoleDiscovery(
        task=text, understanding=realized, candidates=candidates, best=best, trace=trace
    )


def upwind_capability(role_nodes: Dict[str, Optional[RoleCandidate]]) -> float:
    key = (
        role_nodes.get("sail") is not None,
        role_nodes.get("keel") is not None,
        role_nodes.get("maneuver") is not None,
    )
    return float(UPWIND_TABLE.get(key, 0.0))


# ---------------------------------------------------------------------------
# [ru] Физика хода под парусом в горизонтальной плоскости (вид сверху) и
#      оптимизация углов. Единицы условные: скорость истинного ветра = 1.
# [en] Planar sailing physics (top view) and angle optimisation.
# ---------------------------------------------------------------------------
WIND_SPEED = 1.0
AIRFOIL_DRAG0 = 0.03
INDUCED_K = 0.05
HULL_RESISTANCE = 1.1
MAX_LEEWAY_DEG = 35.0
CL_PEAK = 1.4
STALL_DEG = 18.0


def _airfoil_polar(alpha_deg: float) -> Tuple[float, float]:
    """[ru] Поляра паруса-крыла со срывом потока (пик подъёмной силы ~18°)."""
    alpha = max(0.0, min(90.0, float(alpha_deg)))
    if alpha <= STALL_DEG:
        cl = CL_PEAK * math.sin(math.radians(90.0 * alpha / STALL_DEG))
    else:
        cl = CL_PEAK * math.exp(-(alpha - STALL_DEG) / 12.0)
    cd = AIRFOIL_DRAG0 + INDUCED_K * cl * cl
    if alpha > STALL_DEG:
        cd += 0.06 * (alpha - STALL_DEG)
    return cl, cd


def _boat_forces(
    beta_deg: float,
    speed: float,
    alpha_deg: float,
    *,
    wind_speed: float = WIND_SPEED,
    sail_strength: float = 1.0,
    keel_strength: float = 1.0,
    lift_present: bool = True,
) -> Dict[str, float]:
    """[ru] Силы в системе судна (x — курс, y — наветренная сторона)."""
    beta = math.radians(beta_deg)
    apparent_x = -wind_speed * math.cos(beta) - speed
    apparent_y = -wind_speed * math.sin(beta)
    magnitude = math.hypot(apparent_x, apparent_y) or 1e-9
    ux, uy = apparent_x / magnitude, apparent_y / magnitude
    q = 0.5 * magnitude * magnitude
    if lift_present:
        cl, cd = _airfoil_polar(alpha_deg)
    else:
        cl, cd = 0.0, 1.0  # плоский парус: только сопротивление
    lift_mag = sail_strength * q * cl
    drag_mag = sail_strength * q * cd
    cand1 = (-uy, ux)
    cand2 = (uy, -ux)
    ldir = cand1 if cand1[0] >= cand2[0] else cand2
    aero_x = lift_mag * ldir[0] + drag_mag * ux
    aero_y = lift_mag * ldir[1] + drag_mag * uy
    keel_y = -keel_strength * aero_y
    remaining_y = aero_y + keel_y
    hull_drag = HULL_RESISTANCE * speed * speed
    thrust_x = aero_x - hull_drag
    leeway = math.degrees(math.atan2(abs(remaining_y), max(aero_x, 1e-6)))
    leeway = min(leeway, MAX_LEEWAY_DEG)
    return {
        "apparent_x": apparent_x,
        "apparent_y": apparent_y,
        "apparent_mag": magnitude,
        "aero_x": aero_x,
        "aero_y": aero_y,
        "keel_y": keel_y,
        "hull_drag": hull_drag,
        "thrust_x": thrust_x,
        "thrust_y": remaining_y,
        "drive": aero_x,
        "leeway_deg": leeway,
    }


def _solve_speed(
    beta_deg: float,
    alpha_deg: float,
    *,
    wind_speed: float = WIND_SPEED,
    sail_strength: float = 1.0,
    keel_strength: float = 1.0,
    lift_present: bool = True,
) -> float:
    """[ru] Равновесная скорость: тяга паруса = сопротивление воды."""
    lo, hi = 0.0, 2.5 * wind_speed
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        f = _boat_forces(beta_deg, mid, alpha_deg, wind_speed=wind_speed,
                         sail_strength=sail_strength, keel_strength=keel_strength,
                         lift_present=lift_present)
        if f["thrust_x"] > 0.0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _frange(start: float, stop: float, step: float) -> List[float]:
    values: List[float] = []
    current = start
    while current <= stop + 1e-9:
        values.append(round(current, 3))
        current += step
    return values


@dataclass
class UpwindPerformance:
    course_angle_deg: float
    attack_deg: float
    apparent_wind_angle_deg: float
    sail_to_course_deg: float
    sail_to_true_wind_deg: float
    boat_speed: float
    drive: float
    leeway_deg: float
    vmg: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "course_angle_deg": round(float(self.course_angle_deg), 2),
            "attack_deg": round(float(self.attack_deg), 2),
            "apparent_wind_angle_deg": round(float(self.apparent_wind_angle_deg), 2),
            "sail_to_course_deg": round(float(self.sail_to_course_deg), 2),
            "sail_to_true_wind_deg": round(float(self.sail_to_true_wind_deg), 2),
            "boat_speed": round(float(self.boat_speed), 4),
            "drive": round(float(self.drive), 4),
            "leeway_deg": round(float(self.leeway_deg), 2),
            "vmg": round(float(self.vmg), 4),
        }


def apparent_wind_angle_deg(beta_deg: float, speed: float, wind_speed: float = WIND_SPEED) -> float:
    """[ru] Курсовой угол вымпельного ветра (от носа)."""
    beta = math.radians(beta_deg)
    ax = -wind_speed * math.cos(beta) - speed
    ay = -wind_speed * math.sin(beta)
    return math.degrees(math.atan2(abs(ay), abs(ax)))


def optimize_upwind(
    *,
    wind_speed: float = WIND_SPEED,
    sail_strength: float = 1.0,
    keel_strength: float = 1.0,
    lift_present: bool = True,
    beta_start: float = 12.0,
    beta_stop: float = 90.0,
    beta_step: float = 1.5,
    alpha_start: float = 0.0,
    alpha_stop: float = 45.0,
    alpha_step: float = 1.5,
) -> Optional[UpwindPerformance]:
    """[ru] Наиболее выгодные углы: курс к ветру (β) и угол атаки паруса (α).

    Максимизируется продвижение против ветра ``VMG = V · cos(β + λ)``, где λ —
    угол дрейфа. Возвращает оптимальные углы и достигнутые показатели.
    """
    if sail_strength <= 0.0:
        return None
    best: Optional[UpwindPerformance] = None
    for beta in _frange(beta_start, beta_stop, beta_step):
        for alpha in _frange(alpha_start, alpha_stop, alpha_step):
            speed = _solve_speed(beta, alpha, wind_speed=wind_speed,
                                 sail_strength=sail_strength,
                                 keel_strength=keel_strength, lift_present=lift_present)
            forces = _boat_forces(beta, speed, alpha, wind_speed=wind_speed,
                                  sail_strength=sail_strength,
                                  keel_strength=keel_strength, lift_present=lift_present)
            leeway = forces["leeway_deg"]
            vmg = speed * math.cos(math.radians(beta + leeway))
            if best is not None and vmg <= best.vmg:
                continue
            awa = apparent_wind_angle_deg(beta, speed, wind_speed)
            sail_to_course = max(0.0, awa - alpha)
            best = UpwindPerformance(
                course_angle_deg=beta,
                attack_deg=alpha,
                apparent_wind_angle_deg=awa,
                sail_to_course_deg=sail_to_course,
                sail_to_true_wind_deg=abs(beta - sail_to_course),
                boat_speed=speed,
                drive=forces["drive"],
                leeway_deg=leeway,
                vmg=vmg,
            )
    return best


def to_world(vec: Tuple[float, float], beta_deg: float) -> Tuple[float, float]:
    """[ru] Поворот вектора из системы судна в мировые координаты (ветер сверху)."""
    theta = math.radians(90.0 - float(beta_deg))
    c, s = math.cos(theta), math.sin(theta)
    return (vec[0] * c - vec[1] * s, vec[0] * s + vec[1] * c)


def force_diagram(
    performance: UpwindPerformance,
    *,
    sail_strength: float = 1.0,
    keel_strength: float = 1.0,
    lift_present: bool = True,
    wind_speed: float = WIND_SPEED,
) -> Dict[str, Any]:
    """[ru] Векторы сил в мировых координатах для оптимальных углов.

    Ось +Y — наветренная цель; истинный ветер (поток) = (0, -1).
    """
    beta = performance.course_angle_deg
    forces = _boat_forces(
        beta,
        performance.boat_speed,
        performance.attack_deg,
        wind_speed=wind_speed,
        sail_strength=sail_strength,
        keel_strength=keel_strength,
        lift_present=lift_present,
    )
    world = {
        "heading": to_world((1.0, 0.0), beta),
        "leeward": to_world((0.0, -1.0), beta),
        "true_wind": (0.0, -1.0),
        "apparent": to_world((forces["apparent_x"], forces["apparent_y"]), beta),
        "aero": to_world((forces["aero_x"], forces["aero_y"]), beta),
        "keel": to_world((0.0, forces["keel_y"]), beta),
        "drag": to_world((-forces["hull_drag"], 0.0), beta),
        "thrust": to_world((forces["thrust_x"], forces["thrust_y"]), beta),
    }
    world["scalars"] = {
        "boat_speed": forces["apparent_mag"],
        "aero_x": forces["aero_x"],
        "aero_y": forces["aero_y"],
        "thrust_x": forces["thrust_x"],
        "thrust_y": forces["thrust_y"],
        "hull_drag": forces["hull_drag"],
        "leeway_deg": forces["leeway_deg"],
    }
    return world


def _verdict(role_nodes: Dict[str, Optional[RoleCandidate]], score: float, threshold: float) -> Tuple[str, str]:
    sail = role_nodes.get("sail") is not None
    keel = role_nodes.get("keel") is not None
    maneuver = role_nodes.get("maneuver") is not None
    if sail and keel and maneuver and score > threshold:
        return (
            "Работоспособное решение: парус как аэродинамическое крыло, киль как "
            "гидродинамический профиль, лавировка для продвижения к ветру.",
            "Подъёмная сила паруса даёт продольную составляющую, киль гасит боковой "
            "дрейф, а движение галсами позволяет идти к наветренной цели под углом к ветру.",
        )
    if sail and keel and not maneuver:
        return (
            "Частичное решение: судно идёт под углом к ветру, но не может "
            "систематически продвигаться против ветра без лавировки.",
            "Есть тяга и боковое сопротивление, однако без смены галсов к "
            "наветренной цели не продвинуться — только удержать курс в бакштаг/галфвинд.",
        )
    if sail and maneuver and not keel:
        return (
            "Неустойчиво: без киля судно дрейфует под ветер, манёвр не удерживает курс.",
            "Лавировка требует бокового сопротивления; при сносе продольная "
            "составляющая теряется на дрейф.",
        )
    if not sail:
        return (
            "Нет решения: отсутствует источник движущей силы (парус).",
            "Без паруса тяга не создаётся, движение против ветра невозможно.",
        )
    return (
        "Слабое решение: не хватает критических ролей, продвижение к ветру невозможно.",
        "Для движения против ветра нужны одновременно парус, киль и лавировка.",
    )


def _mechanism_links(
    role_nodes: Dict[str, Optional[RoleCandidate]],
) -> List[Dict[str, Any]]:
    links: List[Dict[str, Any]] = []

    def name(role: str) -> str:
        candidate = role_nodes.get(role)
        return candidate.name if candidate else ""

    if name("sail") and name("lift"):
        links.append({"source": name("sail"), "target": name("lift"), "relation": "создаёт"}
                     )
    if name("keel") and name("hull"):
        links.append({"source": name("keel"), "target": name("hull"), "relation": "гасит боковой дрейф"})
    if name("maneuver") and name("hull"):
        links.append({"source": name("maneuver"), "target": name("hull"), "relation": "ведёт галсами против ветра"})
    if name("sail") and name("hull"):
        links.append({"source": name("sail"), "target": name("hull"), "relation": "движет"})
    if name("resultant") and name("sail") and name("keel"):
        links.append({"source": name("resultant"), "target": name("sail"), "relation": "складывает силы с"})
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
    support_count = sum(1 for role in ("lift", "apparent_wind", "resultant") if role_nodes.get(role) is not None)
    components = {
        "semantic": float(semantic_relevance),
        "upwind": upwind_capability(role_nodes),
        "drive": 0.9 if role_nodes.get("sail") is not None else 0.0,
        "anti_leeway": 0.9 if role_nodes.get("keel") is not None else 0.0,
        "support": support_count / 3.0,
    }
    weighted = {key: components[key] * FEATURE_WEIGHTS[key] for key in FEATURE_WEIGHTS}
    total = max(0.0, min(1.0, round(sum(weighted.values()), 6)))
    return components, weighted, total, total > float(threshold)


def enumerate_sailing_candidates(
    graph: KnowledgeGraph,
    discovery: SailingRoleDiscovery,
    *,
    threshold: float = TASK_RELEVANCE_THRESHOLD,
    variants: int = 2,
    include_missing: bool = True,
    support_top: int = 1,
    max_candidates: int = 24,
) -> List[SailingCandidate]:
    """[ru] Перебрать агрегаты «роль → узел графа» и оценить их."""
    task_vector = list(discovery.understanding.embedding or embed_text(discovery.task))

    def options(role: str) -> List[Optional[RoleCandidate]]:
        items: List[Optional[RoleCandidate]] = []
        if role in CORE_ROLES:
            items = list(discovery.candidates.get(role, [])[: max(1, variants)])
            if include_missing and role in ("sail", "keel", "maneuver"):
                items = items + [None]
        else:
            items = list(discovery.candidates.get(role, [])[: max(1, support_top)])
        return items or [None]

    role_options = {role: options(role) for role, *_ in SAILING_ROLES}

    aggregates: List[Dict[str, Optional[RoleCandidate]]] = [dict()]
    for role, *_rest in SAILING_ROLES:
        aggregates = [
            {**current, role: option}
            for current in aggregates
            for option in role_options[role]
        ]

    candidates: List[SailingCandidate] = []
    for role_nodes in aggregates:
        node_ids = tuple(
            candidate.node_id
            for role in SAILING_ROLES_TITLES_ORDER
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
        # [ru] Наиболее выгодные углы: курс к истинному ветру и угол атаки
        #     паруса (по вымпельному ветру), с максимизацией VMG.
        sail_strength = 1.0 if role_nodes.get("sail") is not None else 0.0
        keel_strength = (
            min(1.0, components["anti_leeway"] / 0.9)
            if role_nodes.get("keel") is not None
            else 0.0
        )
        performance = optimize_upwind(
            sail_strength=sail_strength,
            keel_strength=keel_strength,
            lift_present=role_nodes.get("lift") is not None,
        )
        angles = performance.to_dict() if performance is not None else None
        candidate_id = stable_id("sail", *sorted(node_ids))
        candidates.append(SailingCandidate(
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
            angles=angles,
        ))

    candidates.sort(key=lambda item: (-item.score, item.id))
    if max_candidates and len(candidates) > max_candidates:
        # [ru] Сохраняем разнообразие: по одному лучшему на каждый набор
        #     отсутствующих ролей, затем добираем по оценке.
        keep: List[SailingCandidate] = []
        chosen: set = set()
        by_signature: Dict[Tuple[str, ...], SailingCandidate] = {}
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


def select_best_sailing_candidate(
    candidates: Sequence[SailingCandidate],
) -> Optional[SailingCandidate]:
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
    "COMPONENT_TITLES",
    "CORE_ROLES",
    "DEFAULT_TASK",
    "FEATURE_WEIGHTS",
    "ROLE_TITLES",
    "SAILING_ROLES",
    "SUPPORT_ROLES",
    "RoleCandidate",
    "SailingCandidate",
    "SailingRoleDiscovery",
    "UpwindPerformance",
    "discover_sailing_roles",
    "enumerate_sailing_candidates",
    "force_diagram",
    "optimize_upwind",
    "select_best_sailing_candidate",
    "to_world",
    "upwind_capability",
]
