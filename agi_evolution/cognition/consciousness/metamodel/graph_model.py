# agi_evolution/cognition/consciousness/metamodel/graph_model.py
"""
[ru] Отображение мета-модели сознания на граф знаний и обратно.

Подмодели Мира, Социума и Себя представляются тремя подграфами (узлы с
метаданными ``submodel``/``role`` и данными в ``parameters``), связанными
рёбрами ``part_of`` с корнем своей подмодели. Обратное преобразование
восстанавливает ``MetaModel`` из узлов — поэтому граф является носителем
содержимого сознания (ADR 0003, фаза 1).

Модуль чистый (stdlib + domain) и не обращается к БД.
[en] Map the consciousness meta-model onto a knowledge graph and back. World,
Society and Self become three subgraphs (nodes tagged with ``submodel``/``role``
metadata and data in ``parameters``) linked by ``part_of`` edges to a sub-model
root. The inverse rebuilds the ``MetaModel`` from the nodes, so the graph is the
carrier of consciousness content (ADR 0003, phase 1).
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, Iterable, List, Optional, Tuple

from agi_evolution.domain.entities.knowledge_graph import KnowledgeGraph, KnowledgeNode
from agi_evolution.cognition.consciousness.metamodel.meta_model import (
    ExperienceRecord,
    MetaModel,
    SelfModel,
    SocialModel,
    WorldModel,
)

SUBMODELS: Tuple[str, ...] = ("world", "society", "self")
_SOURCE = "consciousness"


def _prefix(bot_id: str) -> str:
    return f"consciousness:{bot_id}"


def _ensure(
    graph: KnowledgeGraph,
    name: str,
    node_type: str,
    *,
    submodel: str,
    role: str,
    parameters: Optional[Dict[str, Any]] = None,
    description: str = "",
) -> KnowledgeNode:
    node = graph.ensure_node(
        name,
        node_type,
        description=description,
        metadata={"source": _SOURCE, "submodel": submodel, "role": role},
    )
    node.parameters.clear()
    if parameters:
        node.parameters.update(parameters)
    return node


def _root_name(bot_id: str, submodel: str) -> str:
    return f"{_prefix(bot_id)}:{submodel}"


# ------------------------------------------------------------------ to graph
def metamodel_to_graph(
    metamodel: MetaModel,
    graph: Optional[KnowledgeGraph] = None,
    *,
    only: Optional[Iterable[str]] = None,
) -> KnowledgeGraph:
    """[ru] Записать подмодели сознания в граф знаний (три подграфа)."""
    graph = graph if graph is not None else KnowledgeGraph()
    wanted = set(only) if only else set(SUBMODELS)
    bot_id = metamodel.bot_id
    prefix = _prefix(bot_id)

    if "world" in wanted:
        world_root = _ensure(graph, _root_name(bot_id, "world"), "world_model",
                             submodel="world", role="root")
        for obj_id, entry in metamodel.world.objects.items():
            props = entry.get("properties") or []
            if isinstance(props, set):
                props = list(props)
            params = {
                "obj_id": str(obj_id),
                "type": entry.get("type"),
                "danger_level": float(entry.get("danger_level", 0.0)),
                "first_seen": entry.get("first_seen"),
                "last_seen": entry.get("last_seen"),
                "properties": [str(p) for p in props],
            }
            if entry.get("position") is not None:
                params["position"] = list(entry["position"])
            node = _ensure(graph, f"{prefix}:world:object:{obj_id}", "world_object",
                           submodel="world", role="object", parameters=params)
            graph.connect(node, world_root, "part_of", weight=0.5)
        for (obj_type, action), rules in metamodel.world.causal_rules.items():
            for rule in rules:
                name = f"{prefix}:world:rule:{obj_type}|{action}|{rule.get('consequence')}"
                node = _ensure(graph, name, "causal_rule", submodel="world", role="rule",
                               parameters={
                                   "obj_type": obj_type,
                                   "action": action,
                                   "consequence": rule.get("consequence"),
                                   "probability": float(rule.get("probability", 0.5)),
                                   "count": int(rule.get("count", 1)),
                                   "learned_at": rule.get("learned_at"),
                               })
                graph.connect(node, world_root, "part_of", weight=0.5)
        for index, law in enumerate(metamodel.world.laws):
            node = _ensure(graph, f"{prefix}:world:law:{index}", "world_law",
                           submodel="world", role="law",
                           parameters={"law": law, "index": index})
            graph.connect(node, world_root, "part_of", weight=0.5)

    if "society" in wanted:
        social_root = _ensure(graph, _root_name(bot_id, "society"), "social_model",
                              submodel="society", role="root")
        for agent_id, entry in metamodel.social.agents.items():
            params = {"agent_id": str(agent_id)}
            for key, value in entry.items():
                params[key] = value
            node = _ensure(graph, f"{prefix}:society:agent:{agent_id}", "agent",
                           submodel="society", role="agent", parameters=params)
            graph.connect(node, social_root, "part_of", weight=0.5)
        for index, norm in enumerate(metamodel.social.norms):
            node = _ensure(graph, f"{prefix}:society:norm:{index}", "norm",
                           submodel="society", role="norm",
                           parameters={"norm": norm, "index": index})
            graph.connect(node, social_root, "part_of", weight=0.5)
        for index, item in enumerate(metamodel.social.interaction_log):
            node = _ensure(graph, f"{prefix}:society:interaction:{index}", "interaction",
                           submodel="society", role="interaction",
                           parameters={"index": index, **dict(item)})
            graph.connect(node, social_root, "part_of", weight=0.5)

    if "self" in wanted:
        self_root = _ensure(graph, _root_name(bot_id, "self"), "self_model",
                            submodel="self", role="root",
                            parameters={
                                "bot_id": bot_id,
                                "self_esteem": float(metamodel.self_model.self_esteem),
                                "total_successes": int(metamodel.self_model.total_successes),
                                "total_failures": int(metamodel.self_model.total_failures),
                                "identity": dict(metamodel.self_model.identity),
                            })
        for index, goal in enumerate(metamodel.self_model.goals):
            node = _ensure(graph, f"{prefix}:self:goal:{index}", "self_goal",
                           submodel="self", role="goal",
                           parameters={"index": index, **dict(goal)})
            graph.connect(node, self_root, "part_of", weight=0.5)
        for index, record in enumerate(metamodel.self_model.experiences):
            node = _ensure(graph, f"{prefix}:self:experience:{index}", "experience",
                           submodel="self", role="experience",
                           parameters={"index": index, **record.to_dict()})
            graph.connect(node, self_root, "part_of", weight=0.5)
        for emotion, data in metamodel.self_model.emotional_patterns.items():
            node = _ensure(graph, f"{prefix}:self:pattern:{emotion}", "emotional_pattern",
                           submodel="self", role="pattern",
                           parameters={
                               "emotion": emotion,
                               "count": int(data.get("count", 0)),
                               "avg_intensity": float(data.get("avg_intensity", 0.0)),
                               "triggers": dict(data.get("triggers") or {}),
                           })
            graph.connect(node, self_root, "part_of", weight=0.5)

    return graph


# ---------------------------------------------------------------- from graph
def _params(node: KnowledgeNode) -> Dict[str, Any]:
    return dict(node.parameters or {})


def _by_role(graph: KnowledgeGraph, submodel: str, role: str) -> List[KnowledgeNode]:
    nodes = [
        node
        for node in graph.nodes.values()
        if (node.metadata or {}).get("source") == _SOURCE
        and (node.metadata or {}).get("submodel") == submodel
        and (node.metadata or {}).get("role") == role
    ]
    return nodes


def metamodel_from_graph(graph: KnowledgeGraph, *, bot_id: str = "bot") -> MetaModel:
    """[ru] Восстановить мета-модель сознания из графа знаний."""
    metamodel = MetaModel(bot_id=bot_id)

    # ----- World -----
    world = WorldModel()
    for node in _by_role(graph, "world", "object"):
        params = _params(node)
        obj_id = str(params.get("obj_id") or node.name)
        props = [str(p) for p in (params.get("properties") or [])]
        entry: Dict[str, Any] = {
            "type": params.get("type"),
            "properties": set(props),
            "properties_list": props,
            "danger_level": float(params.get("danger_level", 0.0)),
            "first_seen": params.get("first_seen"),
            "last_seen": params.get("last_seen"),
        }
        if params.get("position") is not None:
            entry["position"] = tuple(params["position"])
        world.objects[obj_id] = entry
    rules: Dict[Tuple[str, str], List[Dict[str, Any]]] = defaultdict(list)
    for node in _by_role(graph, "world", "rule"):
        params = _params(node)
        rules[(str(params.get("obj_type")), str(params.get("action")))].append({
            "consequence": params.get("consequence"),
            "probability": float(params.get("probability", 0.5)),
            "count": int(params.get("count", 1)),
            "learned_at": params.get("learned_at"),
        })
    world.causal_rules = rules
    laws = sorted(_by_role(graph, "world", "law"), key=lambda n: int(_params(n).get("index", 0)))
    world.laws = [str(_params(node).get("law")) for node in laws]
    metamodel.world = world

    # ----- Society -----
    social = SocialModel()
    agents: Dict[str, Dict[str, Any]] = {}
    for node in _by_role(graph, "society", "agent"):
        params = _params(node)
        agent_id = str(params.pop("agent_id", node.name))
        agents[agent_id] = params
    social.agents = agents
    norms = sorted(_by_role(graph, "society", "norm"), key=lambda n: int(_params(n).get("index", 0)))
    social.norms = [str(_params(node).get("norm")) for node in norms]
    interactions = sorted(
        _by_role(graph, "society", "interaction"),
        key=lambda n: int(_params(n).get("index", 0)),
    )
    social.interaction_log = type(social.interaction_log)(maxlen=1000)
    for node in interactions:
        params = _params(node)
        params.pop("index", None)
        social.interaction_log.append(params)
    metamodel.social = social

    # ----- Self -----
    root_nodes = _by_role(graph, "self", "root")
    root = _params(root_nodes[0]) if root_nodes else {}
    self_model = SelfModel(bot_id=str(root.get("bot_id") or bot_id))
    self_model.self_esteem = float(root.get("self_esteem", 0.5))
    self_model.total_successes = int(root.get("total_successes", 0))
    self_model.total_failures = int(root.get("total_failures", 0))
    if root.get("identity"):
        self_model.identity = dict(root["identity"])
    goals = sorted(_by_role(graph, "self", "goal"), key=lambda n: int(_params(n).get("index", 0)))
    self_model.goals = [{k: v for k, v in _params(node).items() if k != "index"} for node in goals]
    experiences = sorted(
        _by_role(graph, "self", "experience"),
        key=lambda n: int(_params(n).get("index", 0)),
    )
    self_model.experiences.clear()
    for node in experiences:
        data = {k: v for k, v in _params(node).items() if k != "index"}
        self_model.experiences.append(ExperienceRecord.from_dict(data))
    patterns: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"count": 0, "avg_intensity": 0.0, "triggers": defaultdict(int)}
    )
    for node in _by_role(graph, "self", "pattern"):
        params = _params(node)
        emotion = str(params.get("emotion") or node.name)
        patterns[emotion] = {
            "count": int(params.get("count", 0)),
            "avg_intensity": float(params.get("avg_intensity", 0.0)),
            "triggers": defaultdict(int, params.get("triggers") or {}),
        }
    self_model.emotional_patterns = patterns
    metamodel.self_model = self_model

    metamodel.step = 0
    return metamodel


__all__ = [
    "SUBMODELS",
    "metamodel_from_graph",
    "metamodel_to_graph",
]
