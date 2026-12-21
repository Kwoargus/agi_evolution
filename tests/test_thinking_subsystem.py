# tests/test_thinking_subsystem.py
"""
[ru] Тесты подсистемы мышления нового стека: граф знаний, GraphRAG,
гипотезы, провайдер знаний, скил мышления и in-memory хранилище.

Запуск:
    python3 -m unittest tests.test_thinking_subsystem -v
[en] Tests for the new-stack thinking subsystem: knowledge graph, GraphRAG,
hypotheses, knowledge provider, thinking skill and in-memory repository.
"""

from __future__ import annotations

import math
import tempfile
import unittest
from pathlib import Path

from agi_evolution.cognition.thinking import ThinkingSkill
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.entities.knowledge_graph import (
    EMBEDDING_DIM,
    EdgeType,
    KnowledgeEdge,
    KnowledgeGraph,
    KnowledgeNode,
    cosine_similarity,
    embed_text,
    normalize_text,
)
from agi_evolution.domain.entities.knowledge_hypothesis import (
    Combination,
    Hypothesis,
    HypothesisStatus,
)
from agi_evolution.domain.values.action import Action, Perception, Proposal
from agi_evolution.infrastructure.repositories.knowledge_graph_repository import (
    InMemoryKnowledgeGraphRepository,
)
from agi_evolution.knowledge.graphrag import (
    KnowledgeGraphRAG,
    build_seed_knowledge_graph,
)
from agi_evolution.knowledge.graphs import KnowledgeGraphProvider
from agi_evolution.knowledge.hypotheses import (
    ALLOWED_NODE_TYPES,
    EXCLUDED_NAME_PATTERNS,
    MAX_NODES,
    HypothesisEngine,
    evaluate_combination,
    is_excluded_name,
)

TASK = "Разработать устройство для управляемого перемещения человека по воздуху."


def _skill_spec(genome: BotGenome, kind: str):
    return next(spec for spec in genome.skills if spec["kind"] == kind)


class KnowledgeGraphModelTests(unittest.TestCase):
    def test_embedding_is_deterministic_normalized_and_normalizes_yo(self):
        first = embed_text("Управляемый полёт человека по воздуху")
        second = embed_text("Управляемый полёт человека по воздуху")
        self.assertEqual(first, second)
        self.assertEqual(len(first), EMBEDDING_DIM)
        self.assertAlmostEqual(
            math.sqrt(sum(value * value for value in first)), 1.0, places=6
        )
        self.assertEqual(embed_text("полёт"), embed_text("полет"))
        self.assertEqual(normalize_text("  Ёлка  "), "елка")
        self.assertAlmostEqual(cosine_similarity(first, second), 1.0, places=6)

    def test_node_and_edge_get_set_serialization_and_search(self):
        graph = KnowledgeGraph()
        wing = KnowledgeNode(
            name="Крыло",
            node_type="part",
            description="несущая поверхность самолёта",
            properties=["подъёмная сила"],
            metadata={"source": "test"},
        )
        graph.add_node(wing)
        self.assertEqual(wing.get("name"), "Крыло")
        wing.set("node_type", "component")
        wing.set("custom", 7)
        self.assertEqual(wing.get("custom"), 7)
        wing.add_property("аэродинамика")
        self.assertTrue(wing.has_property("АЭРОДИНАМИКА"))

        plane = graph.ensure_node(
            "Самолёт",
            "device",
            "летательный аппарат для полёта",
            ["крыло", "двигатель"],
        )
        edge = graph.connect(
            wing,
            plane,
            EdgeType.PART_OF,
            description="крыло является частью самолёта",
            weight=0.9,
            metadata={"confidence": 0.8},
        )
        self.assertEqual(edge.edge_type, "part_of")
        self.assertEqual(graph.get_degree(wing), 1)
        self.assertEqual(graph.neighbors(wing), [plane])
        self.assertEqual(graph.get_edges_between(wing, plane), [edge])
        edge.set("weight", 0.75)
        self.assertEqual(edge.get("weight"), 0.75)

        restored = KnowledgeGraph.from_dict(graph.to_dict())
        self.assertEqual(set(restored.nodes), set(graph.nodes))
        self.assertEqual(set(restored.edges), set(graph.edges))
        restored_wing = restored.get_node("крыло")
        self.assertIsNotNone(restored_wing)
        self.assertEqual(restored_wing.node_type, "component")
        self.assertIn("аэродинамика", restored_wing.properties)
        restored_edge = restored.get_edge(edge.id)
        self.assertEqual(restored_edge.edge_type, "part_of")
        self.assertAlmostEqual(restored_edge.weight, 0.75)
        self.assertEqual(restored_edge.metadata["confidence"], 0.8)

        matches = restored.search_nodes("крыло самолёта", limit=2)
        self.assertTrue(matches)
        self.assertIn(normalize_text(matches[0][0].name), {"крыло", "самолёт"})
        edge_matches = restored.search_edges(
            "крыло является частью самолёта", edge_types=["part_of"], limit=1
        )
        self.assertEqual(edge_matches[0][0].id, edge.id)

    def test_merge_unifies_nodes_by_name(self):
        first = KnowledgeGraph()
        first.ensure_node("Крыло", "part", "поверхность", ["подъёмная сила"])
        second = KnowledgeGraph()
        second.ensure_node("крыло", "component", "несущая поверхность крыла", ["закрылок"])
        other = second.ensure_node("Закрылок", "part", "подвижная часть крыла")
        second.connect("Крыло", other, "connected_to", description="закрылок связан с крылом")

        first.merge(second)
        self.assertEqual(len(first.nodes), 2)
        wing = first.get_node("крыло")
        self.assertIsNotNone(wing)
        self.assertIn("закрылок", wing.properties)
        self.assertEqual(len(first.edges), 1)
        self.assertEqual(first.get_degree(wing), 1)


class GraphRAGTests(unittest.TestCase):
    def test_seed_graph_structure_and_relations(self):
        graph = build_seed_knowledge_graph()
        self.assertEqual(len(graph.nodes), 21)
        self.assertEqual(len(graph.edges), 24)
        for name in (
            "фюзеляж",
            "крыло",
            "двигатель внутреннего сгорания",
            "воздушный винт",
            "вал",
            "подвижная поверхность",
            "орган управления",
            "подъёмная сила",
            "тяга",
            "поток воздуха",
            "лёгкий прочный материал",
        ):
            self.assertIsNotNone(graph.get_node(name), name)
        for forbidden in (
            "летательный аппарат",
            "самолёт",
            "вертолёт",
            "аэроплан",
            "элерон",
            "закрылок",
            "хвостовое оперение",
            "руль высоты",
            "руль направления",
            "несущий винт",
            "турбореактивный двигатель",
            "турбовинтовой двигатель",
            "автопилот",
            "система управления полётом",
        ):
            self.assertIsNone(graph.get_node(forbidden), forbidden)
        self.assertEqual(
            graph.get_node("фюзеляж").node_type, "part"
        )
        self.assertEqual(graph.get_node("крыло").node_type, "part")
        self.assertEqual(
            graph.get_node("двигатель внутреннего сгорания").node_type, "device"
        )
        self.assertEqual(graph.get_node("вал").node_type, "part")
        self.assertEqual(
            graph.get_edge_between("крыло", "фюзеляж").edge_type, "connected_to"
        )
        self.assertEqual(
            graph.get_edge_between("крыло", "подъёмная сила").edge_type, "causes"
        )
        self.assertEqual(
            graph.get_edge_between("поток воздуха", "подъёмная сила").edge_type,
            "causes",
        )
        self.assertEqual(
            graph.get_edge_between(
                "двигатель внутреннего сгорания", "вал"
            ).edge_type,
            "connected_to",
        )
        self.assertEqual(
            graph.get_edge_between("вал", "воздушный винт").edge_type,
            "connected_to",
        )
        self.assertEqual(
            graph.get_edge_between("воздушный винт", "тяга").edge_type, "causes"
        )
        self.assertEqual(
            graph.get_edge_between("топливный бак", "топливо").edge_type, "stores"
        )
        self.assertEqual(
            graph.get_edge_between("подвижная поверхность", "крыло").edge_type,
            "part_of",
        )
        self.assertEqual(
            graph.get_edge_between("шасси", "фюзеляж").edge_type, "supports"
        )
        self.assertEqual(
            graph.get_edge_between(
                "управление движением", "устойчивость"
            ).edge_type,
            "depends_on",
        )
        self.assertIn("part_of", graph.statistics()["edge_types"])
        self.assertIsNone(graph.get_node("prototype"))

    def test_parse_structured_text_and_raw_sentences(self):
        rag = KnowledgeGraphRAG()
        records = rag.parse_text(
            """
            Узел: двигатель
            Тип: component
            Описание: устройство, создающее тягу для полёта
            Свойства: тяга; энергия

            Связь: двигатель -> самолёт
            Тип связи: part_of
            Вес: 0.9
            Описание связи: двигатель является частью самолёта
            """
        )
        self.assertEqual([record["kind"] for record in records], ["node", "edge"])
        self.assertEqual(records[0]["node"], "двигатель")
        self.assertEqual(records[0]["node_type"], "component")
        self.assertEqual(records[0]["properties"], ["тяга", "энергия"])
        self.assertEqual(records[1]["source"], "двигатель")
        self.assertEqual(records[1]["target"], "самолёт")
        self.assertEqual(records[1]["edge_type"], "part_of")
        self.assertAlmostEqual(records[1]["weight"], 0.9)
        graph = rag.ingest_records(records)
        self.assertEqual(len(graph.nodes), 2)
        self.assertEqual(len(graph.edges), 1)

        raw = KnowledgeGraphRAG()
        raw.ingest_text(
            "Крыло создаёт подъёмную силу. Двигатель является частью самолёта. "
            "Давление зависит от температуры."
        )
        self.assertEqual(len(raw.graph.nodes), 6)
        self.assertEqual(len(raw.graph.edges), 3)
        edge_types = {edge.edge_type for edge in raw.graph.edges.values()}
        self.assertEqual(edge_types, {"causes", "part_of", "depends_on"})

    def test_ingest_graphrag_entities_relationships_by_id(self):
        rag = KnowledgeGraphRAG()
        rag.ingest_graphrag(
            [
                {
                    "id": "e1",
                    "name": "Крыло",
                    "type": "part",
                    "description": "несущая поверхность самолёта",
                    "properties": "подъёмная сила, аэродинамика",
                },
                {
                    "id": "e2",
                    "name": "Подъёмная сила",
                    "type": "mechanism",
                    "description": "сила, удерживающая аппарат в воздухе",
                },
            ],
            [
                {
                    "source": "e1",
                    "target": "e2",
                    "relation": "causes",
                    "weight": 0.9,
                    "description": "крыло создаёт подъёмную силу",
                }
            ],
        )
        self.assertEqual(len(rag.graph.nodes), 2)
        self.assertEqual(len(rag.graph.edges), 1)
        edge = next(iter(rag.graph.edges.values()))
        self.assertEqual(edge.edge_type, "causes")
        self.assertAlmostEqual(edge.weight, 0.9)
        self.assertEqual(rag.graph.nodes[edge.source_id].name, "Крыло")
        self.assertEqual(rag.graph.nodes[edge.target_id].name, "Подъёмная сила")

        # [ru] Повторный импорт идемпотентен.
        # [en] Re-import is idempotent.
        rag.ingest_graphrag(
            [{"id": "e2", "name": "Подъёмная сила", "type": "mechanism"}],
            [{"source": "e1", "target": "e2", "relation": "causes", "weight": 0.95}],
        )
        self.assertEqual(len(rag.graph.nodes), 2)
        self.assertEqual(len(rag.graph.edges), 1)
        self.assertAlmostEqual(
            rag.graph.get_edge_between("Крыло", "Подъёмная сила").weight, 0.95
        )

    def test_ingest_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "knowledge.txt"
            path.write_text(
                "Узел: винт\nТип: component\nОписание: создаёт тягу\nСвойства: тяга\n",
                encoding="utf-8",
            )
            rag = KnowledgeGraphRAG()
            records = rag.ingest_file(path)
        self.assertEqual(len(records), 1)
        node = rag.graph.get_node("винт")
        self.assertIsNotNone(node)
        self.assertEqual(node.node_type, "component")
        self.assertEqual(node.properties, ["тяга"])


class HypothesisModelTests(unittest.TestCase):
    def test_combination_and_hypothesis_roundtrip(self):
        nodes = [
            KnowledgeNode(
                name="Крыло",
                node_type="part",
                description="несущая поверхность",
                properties=["подъёмная сила"],
            ),
            KnowledgeNode(
                name="Двигатель",
                node_type="component",
                description="создаёт тягу",
                properties=["тяга"],
            ),
        ]
        combination = Combination(id="", nodes=nodes, metadata={"task": TASK})
        self.assertTrue(combination.id.startswith("combo-"))
        self.assertAlmostEqual(
            sum(value * value for value in combination.embedding), 1.0, places=5
        )
        copied = combination.copy()
        copied.nodes[0].name = "Другое крыло"
        self.assertEqual(combination.nodes[0].name, "Крыло")

        hypothesis = Hypothesis(
            id="",
            task_description=TASK,
            source_combination=combination,
            modifications=["add_двигатель"],
            description="комбинация крыла и двигателя",
            predicted_score=0.62,
        )
        self.assertEqual(hypothesis.status, HypothesisStatus.PROPOSED)
        self.assertTrue(hypothesis.validate(0.8))
        self.assertEqual(hypothesis.status, HypothesisStatus.VALIDATED)
        self.assertTrue(hypothesis.validate(0.4, threshold=0.5) is False)
        self.assertEqual(hypothesis.status, HypothesisStatus.REJECTED)
        hypothesis.add_test_result({"score": 0.77, "note": "simulation"})
        self.assertAlmostEqual(hypothesis.actual_score, 0.77)
        self.assertEqual(len(hypothesis.test_results), 1)

        restored = Hypothesis.from_dict(hypothesis.to_dict())
        self.assertEqual(restored.id, hypothesis.id)
        self.assertEqual(restored.status, HypothesisStatus.REJECTED)
        self.assertAlmostEqual(restored.predicted_score, 0.62)
        self.assertAlmostEqual(restored.actual_score, 0.77)
        self.assertEqual(restored.node_names(), ["Крыло", "Двигатель"])
        self.assertEqual(restored.modifications, ["add_двигатель"])
        restored_combination = Combination.from_dict(combination.to_dict())
        self.assertEqual(restored_combination.id, combination.id)
        self.assertEqual(restored_combination.node_names(), ["Крыло", "Двигатель"])


class HypothesisEngineTests(unittest.TestCase):
    def test_target_hypothesis_is_relevant_deterministic_and_scored(self):
        graph = build_seed_knowledge_graph()
        engine = HypothesisEngine(graph)
        first = engine.generate_hypothesis(TASK)
        first_trace = dict(engine.last_trace)
        second = engine.generate_hypothesis(TASK)

        self.assertIsNotNone(first)
        self.assertIsNotNone(second)
        self.assertEqual(first.id, second.id)
        self.assertAlmostEqual(first.predicted_score, second.predicted_score)
        self.assertTrue(first_trace["found"])
        self.assertEqual(first_trace["task"], TASK)
        self.assertGreater(first_trace["candidates_evaluated"], 0)

        names = first.node_names()
        self.assertGreaterEqual(len(names), 2)
        self.assertLessEqual(len(names), MAX_NODES)
        self.assertIn("фюзеляж", names)
        self.assertIn("крыло", names)
        self.assertIn("двигатель внутреннего сгорания", names)
        self.assertIn("воздушный винт", names)
        for name in names:
            self.assertFalse(is_excluded_name(name), name)
        for pattern in EXCLUDED_NAME_PATTERNS:
            self.assertNotIn(normalize_text(pattern), normalize_text(" ".join(names)))
        self.assertTrue(first.metadata["is_invention"])
        self.assertTrue(first.metadata["satisfactory"])
        self.assertGreater(first.relevance_score, 0.75)
        invention = first.metadata["invented_device"]
        self.assertEqual(invention["name"], "аэроплан")
        self.assertTrue(invention["absent_from_graph"])
        self.assertTrue(invention["novelty"]["verified"])
        self.assertIsNone(graph.get_node("аэроплан"))
        self.assertEqual(len(invention["constructed_from"]), 8)
        self.assertEqual(set(invention["primitive_names"]), set(names))
        self.assertEqual(
            set(invention["roles"]),
            {
                "structure",
                "lift",
                "propulsion",
                "propeller",
                "transmission",
                "control",
                "control_surface",
                "thrust_force",
            },
        )

        components = first.metadata["components"]
        expected = (
            0.3 * components["node_sim"]
            + 0.4 * components["edge_sim"]
            + 0.2 * components["edge_density"]
            + 0.1 * components["type_diversity"]
        )
        self.assertAlmostEqual(first.predicted_score, expected, places=5)
        self.assertGreater(first.predicted_score, 0.3)
        self.assertGreater(components["edge_density"], 0.0)
        self.assertGreater(components["type_diversity"], 0.0)
        self.assertEqual(first.status, HypothesisStatus.PROPOSED)
        self.assertIn(TASK, first.description)
        self.assertIn("Оценка:", first.description)
        self.assertIn("аэроплан", first.description)
        self.assertTrue(first.metadata["edge_ids"])
        self.assertTrue(first.modifications)

    def test_excluded_names_and_allowed_types_filter_candidates(self):
        graph = KnowledgeGraph()
        graph.ensure_node(
            "prototype wing",
            "part",
            "устройство для управляемого перемещения человека по воздуху",
            ["полёт", "тяга", "подъёмная сила", "управляемое перемещение"],
        )
        graph.ensure_node(
            "история полётов",
            "concept",
            "устройство для управляемого перемещения человека по воздуху",
        )
        graph.ensure_node(
            "крыло",
            "part",
            "несущая поверхность для управляемого перемещения человека по воздуху",
            ["полёт", "тяга"],
        )
        graph.ensure_node(
            "двигатель",
            "component",
            "силовая установка для полёта человека по воздуху",
            ["тяга", "энергия"],
        )
        graph.connect("крыло", "двигатель", "connected_to", description="крыло соединено с двигателем", weight=0.9)

        engine = HypothesisEngine(graph)
        candidate_names = [node.name for node in engine.candidate_nodes()]
        self.assertEqual(candidate_names, ["двигатель", "крыло"])

        hypothesis = engine.generate_hypothesis(TASK)
        self.assertIsNotNone(hypothesis)
        self.assertEqual(set(hypothesis.node_names()), {"крыло", "двигатель"})
        self.assertNotIn("prototype wing", hypothesis.node_names())
        self.assertNotIn("история полётов", hypothesis.node_names())
        self.assertTrue(all(isinstance(name, str) for name in hypothesis.node_names()))

    def test_evaluate_combination_components_and_edge_cases(self):
        graph = KnowledgeGraph()
        graph.ensure_node("крыло", "part", "создаёт подъёмную силу для полёта")
        graph.ensure_node("двигатель", "component", "создаёт тягу для полёта")
        graph.ensure_node("система управления", "system", "управляет полётом аппарата")
        graph.ensure_node("подъёмная сила", "mechanism", "сила, удерживающая аппарат в воздухе")
        graph.connect("крыло", "подъёмная сила", "causes")
        graph.connect("двигатель", "система управления", "connected_to", description="двигатель связан с системой управления")
        graph.connect("крыло", "двигатель", "connected_to", description="крыло соединено с двигателем")
        graph.connect("крыло", "система управления", "depends_on", description="крыло зависит от системы управления")

        node_ids = [
            graph.get_node("крыло").id,
            graph.get_node("двигатель").id,
            graph.get_node("система управления").id,
        ]
        result = evaluate_combination(graph, node_ids, TASK)
        self.assertEqual(result["node_count"], 3)
        self.assertEqual(result["edge_count"], 3)
        self.assertAlmostEqual(result["edge_density"], 1.0)
        self.assertAlmostEqual(result["type_diversity"], 2 / 3, places=6)
        expected = (
            0.3 * result["node_sim"]
            + 0.4 * result["edge_sim"]
            + 0.2 * result["edge_density"]
            + 0.1 * result["type_diversity"]
        )
        self.assertAlmostEqual(result["score"], expected, places=6)

        single = evaluate_combination(graph, [node_ids[0]], TASK)
        self.assertEqual(single["score"], 0.0)
        empty = evaluate_combination(graph, [], TASK)
        self.assertEqual(empty["score"], 0.0)
        self.assertEqual(empty["edge_density"], 0.0)

    def test_empty_task_and_empty_graph_return_none_with_trace(self):
        engine = HypothesisEngine(KnowledgeGraph())
        self.assertIsNone(engine.generate_hypothesis(TASK))
        self.assertFalse(engine.last_trace["found"])
        self.assertEqual(engine.last_trace["reason"], "empty_graph")

        engine = HypothesisEngine(build_seed_knowledge_graph())
        self.assertIsNone(engine.generate_hypothesis("   "))
        self.assertFalse(engine.last_trace["found"])
        self.assertEqual(engine.last_trace["reason"], "empty_task")

    def test_candidate_fallback_and_allowed_node_types(self):
        graph = KnowledgeGraph()
        graph.ensure_node("крыло", "part", "несущая поверхность для полёта")
        graph.ensure_node("полёт", "concept", "перемещение по воздуху")
        engine = HypothesisEngine(graph)
        candidates = [node.name for node in engine.candidate_nodes()]
        # [ru] Узел неподходящего типа отфильтрован, разрешённый остаётся.
        # [en] A node of a disallowed type is filtered out; the allowed one remains.
        self.assertEqual(candidates, ["крыло"])

        # [ru] Если разрешённых типов нет, берутся все неисключённые узлы.
        # [en] When no allowed type remains, all non-excluded nodes are used.
        fallback_graph = KnowledgeGraph()
        fallback_graph.ensure_node("полёт", "concept", "перемещение по воздуху")
        fallback_engine = HypothesisEngine(fallback_graph)
        self.assertEqual(
            [node.name for node in fallback_engine.candidate_nodes()],
            ["полёт"],
        )
        self.assertTrue(ALLOWED_NODE_TYPES >= {"device", "part", "component", "mechanism", "system", "material"})


class KnowledgeGraphProviderTests(unittest.TestCase):
    def test_retrieve_analogize_predict_and_hypothesize(self):
        provider = KnowledgeGraphProvider()
        perception = Perception({"context": {"task": TASK}})

        candidates = provider.retrieve(TASK, perception, limit=5)
        self.assertEqual(len(candidates), 5)
        self.assertEqual(candidates[0]["task"], "поток воздуха")
        self.assertEqual(candidates[0]["action"], "investigate")
        similarities = [item["retrieval_score"] for item in candidates]
        self.assertEqual(similarities, sorted(similarities, reverse=True))
        self.assertIn("крыло", {
            node for item in provider.retrieve("крыло самолёта", perception, limit=10)
            for node in [item["task"]]
        })

        analogies = provider.analogize(TASK, candidates, limit=3)
        self.assertEqual(len(analogies), 3)
        self.assertEqual(analogies[0]["task"], "поток воздуха")
        self.assertIn("relations", analogies[0]["mapping"])
        self.assertTrue(analogies[0]["mapping"]["neighbors"])
        self.assertGreater(analogies[0]["similarity"], 0.0)

        action = provider.predict(TASK, analogies, perception)
        self.assertIsInstance(action, Action)
        self.assertEqual(action.kind, "investigate")
        self.assertEqual(action.params["task"], TASK)
        self.assertIn("hypothesis_id", action.params)
        self.assertGreater(action.params["hypothesis_score"], 0.3)
        self.assertIn("фюзеляж", action.params["hypothesis_nodes"])
        self.assertTrue(action.params["hypothesis_is_invention"])
        self.assertEqual(action.params["invented_device"]["name"], "аэроплан")
        self.assertFalse(
            action.params["invented_device"]["novelty"]["present_in_graph"]
        )

        hypothesis = provider.hypothesize(TASK, perception)
        self.assertIsNotNone(hypothesis)
        self.assertEqual(hypothesis.id, action.params["hypothesis_id"])
        self.assertTrue(provider.last_trace["found"])
        self.assertIn("components", provider.last_trace)
        self.assertIs(provider.last_hypothesis.id, hypothesis.id)
        self.assertEqual(provider.last_trace["anchor_name"], "фюзеляж")
        self.assertTrue(provider.last_trace["is_invention"])
        self.assertEqual(provider.last_trace["invented_device"]["name"], "аэроплан")

        again = provider.hypothesize(TASK, perception)
        self.assertEqual(again.id, hypothesis.id)
        self.assertAlmostEqual(again.predicted_score, hypothesis.predicted_score)

        other = KnowledgeGraphProvider()
        self.assertEqual(other.hypothesize(TASK).id, hypothesis.id)

    def test_entries_compatibility_and_empty_task(self):
        provider = KnowledgeGraphProvider(entries=[
            {
                "task": "найти еду",
                "tags": ["еда", "поиск"],
                "action": "investigate",
                "params": {"reason": "entry"},
                "score": 2.0,
            }
        ])
        perception = Perception({"context": {"task": "найти еду"}})
        candidates = provider.retrieve("найти еду", perception, limit=1)
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["task"], "найти еду")
        self.assertEqual(candidates[0]["action"], "investigate")
        analogies = provider.analogize("найти еду", candidates, limit=1)
        action = provider.predict("найти еду", analogies, perception)
        self.assertEqual(action.kind, "investigate")
        self.assertEqual(action.params["reason"], "entry")
        self.assertEqual(provider.retrieve("", Perception({})), [])
        self.assertIsNone(provider.hypothesize(""))

    def test_thinking_skill_uses_provider_hypothesis(self):
        genome = BotGenome.default()
        provider = KnowledgeGraphProvider()
        skill = ThinkingSkill(_skill_spec(genome, "thinking"), genome, knowledge=provider)
        perception = Perception({"context": {"task": TASK}})

        proposal = skill.propose(perception, None, existing=[])
        self.assertIsNotNone(proposal)
        self.assertIsInstance(proposal, Proposal)
        self.assertEqual(proposal.action.kind, "investigate")
        self.assertEqual(proposal.action.params["hypothesis_id"], provider.last_hypothesis.id)
        self.assertIsNotNone(skill.last_hypothesis)
        self.assertTrue(skill.last_trace["activated"])
        summary = skill.last_trace["hypothesis"]
        self.assertEqual(summary["id"], skill.last_hypothesis.id)
        self.assertIn("фюзеляж", summary["node_names"])
        self.assertIn("крыло", summary["node_names"])
        self.assertTrue(summary["is_invention"])
        self.assertEqual(summary["invented_device"]["name"], "аэроплан")
        self.assertTrue(skill.last_trace["hypotheses"][0]["is_invention"])
        self.assertEqual(
            skill.last_trace["hypotheses"][0]["invented_device"], "аэроплан"
        )
        self.assertGreater(proposal.confidence, 0.45)
        self.assertIn("hypothesis", proposal.explanation)
        self.assertEqual(proposal.explanation["hypothesis"]["id"], summary["id"])

        skill.reset()
        self.assertEqual(skill.last_trace, {})
        self.assertIsNone(skill.last_hypothesis)

    def test_thinking_skill_still_works_with_provider_without_hypothesize(self):
        class SimpleProvider:
            def retrieve(self, task, perception, limit=5):
                return [{"task": task, "action": "investigate", "params": {}}]

            def analogize(self, task, candidates, limit=3):
                return [{"source": candidates[0], "similarity": 0.9, "mapping": {}}]

            def predict(self, task, analogies, perception):
                return Action(kind="investigate")

        genome = BotGenome.default()
        skill = ThinkingSkill(
            _skill_spec(genome, "thinking"), genome, knowledge=SimpleProvider()
        )
        proposal = skill.propose(
            Perception({"context": {"task": TASK}}), None, existing=[]
        )
        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.kind, "investigate")
        self.assertNotIn("hypothesis", skill.last_trace)
        self.assertIsNone(skill.last_hypothesis)

    def test_thinking_skill_supports_one_argument_hypothesize(self):
        class MinimalProvider:
            def retrieve(self, task, perception, limit=5):
                return [{"task": task, "action": "investigate"}]

            def analogize(self, task, candidates, limit=3):
                return [{"source": candidates[0], "similarity": 0.5, "mapping": {}}]

            def predict(self, task, analogies, perception):
                return None

            def hypothesize(self, task):
                return Hypothesis(
                    id="hyp-1",
                    task_description=task,
                    source_combination=Combination(
                        id="combo-1",
                        nodes=[
                            KnowledgeNode(
                                name="крыло",
                                node_type="part",
                                description="несущая поверхность",
                            )
                        ],
                    ),
                    description="тестовая гипотеза",
                    predicted_score=0.5,
                    metadata={"node_names": ["крыло"], "edge_types": ["part_of"]},
                )

        genome = BotGenome.default()
        skill = ThinkingSkill(
            _skill_spec(genome, "thinking"), genome, knowledge=MinimalProvider()
        )
        proposal = skill.propose(
            Perception({"context": {"task": TASK}}), None, existing=[]
        )
        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.params["hypothesis_id"], "hyp-1")
        self.assertEqual(skill.last_trace["hypothesis"]["id"], "hyp-1")


class InMemoryKnowledgeGraphRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryKnowledgeGraphRepository()
        self.graph = build_seed_knowledge_graph()
        self.engine = HypothesisEngine(self.graph)
        self.hypothesis = self.engine.generate_hypothesis(TASK)

    def test_graph_roundtrip_and_delete(self):
        self.repo.save_graph(self.graph, graph_id="seed")
        loaded = self.repo.load_graph("seed")
        self.assertIsNotNone(loaded)
        self.assertEqual(len(loaded.nodes), len(self.graph.nodes))
        self.assertEqual(len(loaded.edges), len(self.graph.edges))
        self.assertEqual(loaded.get_node("крыло").node_type, "part")
        self.assertEqual(
            loaded.get_edge_between("крыло", "фюзеляж").edge_type, "connected_to"
        )
        self.assertTrue(self.repo.delete_graph("seed"))
        self.assertIsNone(self.repo.load_graph("seed"))
        self.assertFalse(self.repo.delete_graph("seed"))

    def test_hypotheses_and_traces_roundtrip(self):
        self.repo.save_graph(self.graph, graph_id="seed")
        self.repo.save_hypothesis(
            self.hypothesis,
            graph_id="seed",
            trace=self.engine.last_trace,
        )
        loaded = self.repo.load_hypothesis(self.hypothesis.id, graph_id="seed")
        self.assertIsNotNone(loaded)
        self.assertEqual(loaded.id, self.hypothesis.id)
        self.assertAlmostEqual(loaded.predicted_score, self.hypothesis.predicted_score)
        self.assertEqual(loaded.node_names(), self.hypothesis.node_names())
        self.assertEqual(loaded.status, HypothesisStatus.PROPOSED)
        self.assertEqual(loaded.metadata["edge_types"], self.hypothesis.metadata["edge_types"])
        self.assertEqual(
            loaded.metadata["invented_device"]["name"], "аэроплан"
        )
        self.assertTrue(loaded.metadata["is_invention"])

        rejected = self.hypothesis.to_dict()
        rejected["id"] = "hyp-rejected"
        rejected["status"] = HypothesisStatus.REJECTED.value
        rejected["predicted_score"] = 0.1
        self.repo.save_hypothesis(rejected, graph_id="seed")
        listed = self.repo.list_hypotheses("seed")
        self.assertEqual([item.id for item in listed], [self.hypothesis.id, "hyp-rejected"])
        rejected_only = self.repo.list_hypotheses(
            "seed", status=HypothesisStatus.REJECTED
        )
        self.assertEqual([item.id for item in rejected_only], ["hyp-rejected"])
        self.assertEqual(len(self.repo.list_hypotheses("seed", limit=1)), 1)

        traces = self.repo.load_traces("seed")
        self.assertEqual(len(traces), 1)
        self.assertEqual(traces[0]["hypothesis_id"], self.hypothesis.id)
        self.assertTrue(traces[0]["found"])
        self.assertEqual(traces[0]["trace"]["anchor_name"], "фюзеляж")
        self.assertTrue(traces[0]["trace"]["is_invention"])
        self.assertEqual(
            traces[0]["trace"]["invented_device"]["name"], "аэроплан"
        )

        self.assertTrue(self.repo.delete_graph("seed"))
        self.assertEqual(self.repo.load_traces("seed"), [])
        self.assertEqual(self.repo.list_hypotheses("seed"), [])


if __name__ == "__main__":
    unittest.main()
