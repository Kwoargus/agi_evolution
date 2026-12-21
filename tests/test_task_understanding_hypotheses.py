# tests/test_task_understanding_hypotheses.py
"""
[ru] Тесты понимания задачи, concat-релевантности кандидата, GAN-адаптера,
списка гипотез с порогом >0.75 и интеграции в провайдер/скил мышления.
[en] Tests for task understanding, concatenated candidate relevance, the GAN
adapter, the >0.75 hypothesis list and provider/thinking-skill integration.
"""

from __future__ import annotations

import math
import unittest

from agi_evolution.cognition.thinking import ThinkingSkill
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.entities.knowledge_graph import (
    KnowledgeGraph,
    KnowledgeNode,
    cosine_similarity,
    embed_text,
    normalize_text,
)
from agi_evolution.domain.entities.knowledge_hypothesis import Hypothesis
from agi_evolution.domain.entities.knowledge_task import TaskUnderstanding
from agi_evolution.domain.values.action import Perception
from agi_evolution.infrastructure.repositories.knowledge_graph_repository import (
    InMemoryKnowledgeGraphRepository,
)
from agi_evolution.knowledge.graphrag import build_seed_knowledge_graph
from agi_evolution.knowledge.graphs import KnowledgeGraphProvider
from agi_evolution.knowledge.hypotheses import (
    HypothesisEngine,
    TASK_RELEVANCE_THRESHOLD,
    candidate_embedding,
    candidate_relevance,
    candidate_text,
)
from agi_evolution.knowledge.understanding import TaskUnderstandingEngine
from agi_evolution.learning.generative import AnalogGANGenerator

TASK = "Разработать устройство для управляемого перемещения человека по воздуху."


def _skill_spec(genome: BotGenome, kind: str):
    return next(spec for spec in genome.skills if spec["kind"] == kind)


class TaskUnderstandingTests(unittest.TestCase):
    def test_embedding_understanding_extracts_entities_and_relations(self):
        graph = build_seed_knowledge_graph()
        engine = TaskUnderstandingEngine(graph)
        understanding = engine.understand(TASK)

        self.assertEqual(understanding.task, TASK)
        self.assertEqual(understanding.clarified_task, TASK)
        self.assertTrue(understanding.entities)
        self.assertTrue(understanding.relations)
        self.assertFalse(understanding.corrections)
        self.assertFalse(understanding.questions)
        self.assertFalse(understanding.needs_user_input)
        names = understanding.entity_names
        self.assertEqual(
            names[:5],
            ["поток воздуха", "топливо", "аккумулятор", "топливный бак", "вал"],
        )
        for forbidden in ("самолёт", "вертолёт", "летательный аппарат", "аэроплан"):
            self.assertNotIn(forbidden, names)
        self.assertTrue(
            any(
                relation.source == "топливный бак"
                and relation.edge_type == "stores"
                and relation.target == "топливо"
                for relation in understanding.relations
            )
        )
        self.assertEqual(len(understanding.embedding), len(embed_text(TASK)))
        self.assertAlmostEqual(
            cosine_similarity(understanding.embedding, embed_text(TASK)),
            1.0,
            places=6,
        )

    def test_missing_entities_produces_questions_and_keyword_disables(self):
        graph = KnowledgeGraph()
        graph.ensure_node(
            "крыло",
            "part",
            "несущая поверхность крыла летательного аппарата",
            ["подъёмная сила"],
        )
        engine = TaskUnderstandingEngine(graph)
        understanding = engine.understand("квантовая запутанность фотонов")
        self.assertTrue(understanding.corrections)
        self.assertTrue(understanding.questions)
        self.assertTrue(understanding.needs_user_input)
        self.assertNotEqual(understanding.clarified_task, "квантовая запутанность фотонов")
        self.assertTrue(
            understanding.metadata["keyword_search_disabled"]
        )
        self.assertEqual(understanding.metadata["search_method"], "semantic")
        self.assertTrue(engine.last_trace["keyword_search_disabled"])

    def test_user_answers_are_applied_as_clarifications(self):
        graph = build_seed_knowledge_graph()
        understanding = TaskUnderstandingEngine(graph).understand(
            TASK,
            answers={"q1": "использовать несущий винт"},
        )
        self.assertTrue(understanding.clarified_task.startswith(TASK))
        self.assertIn("использовать несущий винт", understanding.clarified_task)
        self.assertIn("использовать несущий винт", " ".join(understanding.corrections))
        restored = TaskUnderstanding.from_dict(understanding.to_dict())
        self.assertEqual(restored.clarified_task, understanding.clarified_task)
        self.assertEqual(restored.entity_names, understanding.entity_names)
        self.assertEqual(len(restored.embedding), len(understanding.embedding))


class CandidateRelevanceTests(unittest.TestCase):
    def test_candidate_embedding_uses_concatenation_not_average(self):
        graph = KnowledgeGraph()
        wing = KnowledgeNode(
            name="крыло",
            node_type="part",
            description="несущая поверхность",
            properties=["подъёмная сила"],
            parameters={"размах": "двенадцать метров"},
        )
        engine_node = KnowledgeNode(
            name="двигатель",
            node_type="component",
            description="создаёт тягу",
            parameters={"мощность": "двести кВт"},
        )
        graph.add_node(wing)
        graph.add_node(engine_node)
        edge = graph.connect(
            wing,
            engine_node,
            "connected_to",
            description="двигатель соединён с крылом",
            metadata={"confidence": "высокая"},
        )
        text = candidate_text(graph, [wing.id, engine_node.id])
        self.assertIn("двенадцать метров", text)
        self.assertIn("двести кВт", text)
        self.assertIn("высокая", text)
        self.assertIn("двигатель соединён с крылом", text)

        concat_vector = candidate_embedding(graph, [wing.id, engine_node.id])
        self.assertEqual(concat_vector, embed_text(text))
        averaged = [
            (wing.embedding[index] + engine_node.embedding[index]) / 2.0
            for index in range(len(wing.embedding))
        ]
        norm = math.sqrt(sum(value * value for value in averaged))
        averaged = [value / norm for value in averaged]
        self.assertNotAlmostEqual(
            cosine_similarity(concat_vector, averaged), 1.0, places=4
        )

        task_vector = embed_text(TASK)
        result = candidate_relevance(task_vector, graph, [wing.id, engine_node.id])
        expected_cosine = cosine_similarity(task_vector, concat_vector)
        self.assertAlmostEqual(result["cosine"], expected_cosine, places=9)
        self.assertAlmostEqual(
            result["relevance_score"], (expected_cosine + 1.0) / 2.0, places=9
        )
        self.assertEqual(result["candidate_text"], text)

    def test_custom_generator_controls_relevance_and_receives_concat(self):
        graph = build_seed_knowledge_graph()

        class RecordingGenerator:
            def __init__(self):
                self.calls = []

            def evaluate(
                self,
                task_embedding,
                candidate_embedding,
                *,
                task_text="",
                candidate_text="",
                graph=None,
                node_ids=(),
                threshold=0.75,
            ):
                self.calls.append({
                    "candidate_text": candidate_text,
                    "node_ids": tuple(node_ids),
                    "threshold": threshold,
                })
                cosine = cosine_similarity(task_embedding, candidate_embedding)
                relevance = (cosine + 1.0) / 2.0
                return {
                    "generator": "recording_gan",
                    "cosine": cosine,
                    "relevance_score": relevance,
                    "satisfactory": relevance > threshold,
                }

        generator = RecordingGenerator()
        engine = HypothesisEngine(graph, analog_generator=generator)
        hypotheses = engine.generate_hypotheses(TASK)
        self.assertTrue(hypotheses)
        self.assertTrue(generator.calls)
        first = hypotheses[0]
        self.assertIn("candidate_text", first.metadata)
        self.assertTrue(first.metadata["candidate_text"])
        self.assertEqual(first.metadata["generator"], "recording_gan")

    def test_analog_gan_adapter_returns_cosine_relevance(self):
        graph = build_seed_knowledge_graph()
        generator = AnalogGANGenerator()
        engine = HypothesisEngine(graph, analog_generator=generator)
        hypothesis = engine.generate_hypothesis(TASK)
        self.assertIsNotNone(hypothesis)
        self.assertGreater(hypothesis.relevance_score, TASK_RELEVANCE_THRESHOLD)
        self.assertTrue(hypothesis.metadata["satisfactory"])
        cosine = cosine_similarity(
            embed_text(TASK),
            hypothesis.metadata["candidate_embedding"],
        )
        self.assertAlmostEqual(
            hypothesis.relevance_score, (cosine + 1.0) / 2.0, places=6
        )
        self.assertIn("analog_gan", hypothesis.metadata["generator"])


class HypothesisListTests(unittest.TestCase):
    def test_hypotheses_list_marks_satisfactory_and_filters_above_075(self):
        graph = build_seed_knowledge_graph()
        engine = HypothesisEngine(graph)
        hypotheses = engine.generate_hypotheses(TASK)
        self.assertGreater(len(hypotheses), 1)
        for hypothesis in hypotheses:
            self.assertIsInstance(hypothesis.relevance_score, float)
            self.assertIn("satisfactory", hypothesis.metadata)
            self.assertEqual(
                hypothesis.metadata["satisfactory"],
                hypothesis.relevance_score > 0.75,
            )
            self.assertAlmostEqual(
                hypothesis.relevance_score,
                (hypothesis.metadata["cosine"] + 1.0) / 2.0,
                places=5,
            )
        satisfactory = engine.generate_satisfactory_hypotheses(TASK)
        self.assertTrue(satisfactory)
        self.assertTrue(all(item.relevance_score > 0.75 for item in satisfactory))
        self.assertTrue(satisfactory[0].metadata["is_invention"])
        self.assertEqual(
            satisfactory[0].metadata["invented_device"]["name"], "аэроплан"
        )
        self.assertIn("фюзеляж", satisfactory[0].node_names())
        self.assertIn("крыло", satisfactory[0].node_names())
        # [ru] Строгое правило >0.75: порог выше максимума даёт пустой список.
        # [en] Strict >0.75: threshold above max yields an empty list.
        self.assertEqual(
            engine.generate_satisfactory_hypotheses(TASK, threshold=0.999999), []
        )
        # [ru] Список гипотез включает удовлетворительные решения.
        # [en] The hypotheses list includes satisfactory solutions.
        satisfactory_ids = {item.id for item in satisfactory}
        self.assertTrue(
            satisfactory_ids <= {item.id for item in hypotheses}
        )

    def test_relevance_score_roundtrips_in_repository_and_model(self):
        hypothesis = Hypothesis(
            id="hyp-rel",
            task_description=TASK,
            source_combination=HypothesisEngine(build_seed_knowledge_graph())
            .generate_hypothesis(TASK)
            .source_combination,
            predicted_score=0.5,
            relevance_score=0.8,
            metadata={"satisfactory": True},
        )
        repo = InMemoryKnowledgeGraphRepository()
        repo.save_hypothesis(hypothesis, graph_id="g")
        loaded = repo.load_hypothesis("hyp-rel", graph_id="g")
        self.assertIsNotNone(loaded)
        self.assertAlmostEqual(loaded.relevance_score, 0.8)
        self.assertEqual(Hypothesis.from_dict(hypothesis.to_dict()).relevance_score, 0.8)


class PrimitiveSeedAndInventionTests(unittest.TestCase):
    FORBIDDEN_READY_SOLUTIONS = (
        "самолёт",
        "самолет",
        "вертолёт",
        "вертолет",
        "аэроплан",
        "летательный аппарат",
        "элерон",
        "закрылок",
        "хвостовое оперение",
        "руль высоты",
        "руль направления",
        "несущий винт",
        "турбореактивный",
        "турбовинтовой",
        "автопилот",
        "система управления полётом",
    )

    def test_seed_contains_only_primitive_knowledge(self):
        graph = build_seed_knowledge_graph()
        self.assertEqual(len(graph.nodes), 21)
        self.assertEqual(len(graph.edges), 24)
        texts = []
        for node in graph.nodes.values():
            texts.append(node.name)
            texts.append(node.description)
            texts.extend(str(item) for item in node.properties)
        for edge in graph.edges.values():
            texts.append(edge.edge_type)
            texts.append(edge.description)
        haystack = normalize_text("\n".join(texts))
        for forbidden in self.FORBIDDEN_READY_SOLUTIONS:
            self.assertNotIn(normalize_text(forbidden), haystack, forbidden)

    def test_device_is_invented_from_primitives_and_novelty_is_verified(self):
        graph = build_seed_knowledge_graph()
        engine = HypothesisEngine(graph)
        hypotheses = engine.generate_hypotheses(TASK)
        self.assertTrue(hypotheses)
        best = engine.generate_hypothesis(TASK)
        self.assertIsNotNone(best)
        self.assertEqual(best.id, hypotheses[0].id)
        # [ru] Другая комбинация может быть релевантнее, но приоритет у
        #     удовлетворительного изобретения.
        self.assertTrue(
            any(
                not item.metadata["is_invention"]
                and item.relevance_score > best.relevance_score
                for item in hypotheses
            )
        )
        self.assertTrue(best.metadata["is_invention"])
        self.assertTrue(best.metadata["satisfactory"])
        invention = best.metadata["invented_device"]
        self.assertEqual(invention["name"], "аэроплан")
        self.assertTrue(invention["absent_from_graph"])
        self.assertFalse(invention["novelty"]["present_in_graph"])
        self.assertIsNone(graph.get_node("аэроплан"))
        primitive_names = set(invention["primitive_names"])
        self.assertEqual(primitive_names, set(best.node_names()))
        self.assertTrue(primitive_names <= {
            node.name for node in graph.nodes.values()
        })
        self.assertEqual(len(invention["constructed_from"]), 8)
        for item in invention["constructed_from"]:
            self.assertEqual(item["node_id"], graph.get_node(item["name"]).id)
            self.assertTrue(item["query"])
            self.assertTrue(item["rationale"])
            self.assertGreater(item["similarity"], 0.25)
        self.assertEqual(
            [item["role"] for item in invention["constructed_from"]],
            list(invention["role_order"]),
        )
        self.assertTrue(invention["internal_edges"])
        self.assertEqual(
            best.metadata["edge_ids"], invention["internal_edge_ids"]
        )
        self.assertEqual(
            {edge["id"] for edge in best.metadata["edges"]},
            set(invention["internal_edge_ids"]),
        )
        for edge in invention["internal_edges"]:
            self.assertIn(edge["source"], primitive_names)
            self.assertIn(edge["target"], primitive_names)
        self.assertIn("synthesize_аэроплан", best.modifications)
        self.assertIn("аэроплан", best.description)
        self.assertIn("отсутствует в графе", best.description)
        self.assertIsNotNone(best.source_combination.metadata["invention"])
        self.assertTrue(engine.last_trace["is_invention"])
        self.assertEqual(
            engine.last_trace["invented_device"]["name"], "аэроплан"
        )

    def test_novelty_check_rejects_invention_when_name_already_in_graph(self):
        graph = build_seed_knowledge_graph()
        graph.ensure_node(
            "аэроплан",
            "device",
            "устройство для управляемого перемещения человека по воздуху",
            ["готовое решение"],
        )
        engine = HypothesisEngine(graph)
        self.assertIsNone(
            engine._synthesize_invention(TASK, embed_text(TASK))
        )
        hypotheses = engine.generate_hypotheses(TASK)
        self.assertTrue(hypotheses)
        self.assertFalse(
            any(item.metadata.get("is_invention") for item in hypotheses)
        )
        self.assertFalse(
            any(item.metadata.get("invented_device") for item in hypotheses)
        )


class ProviderAndSkillThinkingTests(unittest.TestCase):
    def test_provider_understanding_and_hypothesis_list(self):
        provider = KnowledgeGraphProvider()
        perception = Perception({"context": {"task": TASK}})
        understanding = provider.understand(TASK, perception)
        self.assertTrue(understanding.entities)
        self.assertTrue(understanding.relations)
        self.assertFalse(understanding.questions)
        hypotheses = provider.hypotheses(TASK, perception)
        self.assertGreater(len(hypotheses), 1)
        self.assertTrue(hypotheses[0].metadata["is_invention"])
        self.assertEqual(
            hypotheses[0].metadata["invented_device"]["name"], "аэроплан"
        )
        retrieved = provider.retrieve(TASK, perception, limit=5)
        self.assertTrue(retrieved)
        self.assertEqual(retrieved[0]["task"], "поток воздуха")
        self.assertTrue(provider.last_retrieval_trace["keyword_active"])
        self.assertTrue(provider.last_hypotheses)
        satisfactory = provider.satisfactory_hypotheses(TASK, perception)
        self.assertTrue(satisfactory)
        self.assertTrue(all(item.relevance_score > 0.75 for item in satisfactory))
        best = provider.hypothesize(TASK, perception)
        self.assertIsNotNone(best)
        self.assertGreater(best.relevance_score, 0.75)
        self.assertTrue(best.metadata["is_invention"])
        self.assertTrue("understanding" in provider.last_trace)
        self.assertTrue(provider.last_trace["satisfactory_hypotheses"])
        self.assertTrue(provider.last_trace["is_invention"])
        self.assertEqual(
            provider.last_trace["invented_device"]["name"], "аэроплан"
        )

    def test_thinking_skill_trace_contains_understanding_and_relevance(self):
        genome = BotGenome.default()
        provider = KnowledgeGraphProvider()
        skill = ThinkingSkill(
            _skill_spec(genome, "thinking"), genome, knowledge=provider
        )
        proposal = skill.propose(
            Perception({"context": {"task": TASK}}), None, existing=[]
        )
        self.assertIsNotNone(proposal)
        self.assertIn("understanding", skill.last_trace)
        self.assertEqual(
            skill.last_hypothesis.id,
            skill.last_trace["hypothesis"]["id"],
        )
        self.assertGreater(
            skill.last_trace["hypothesis"]["relevance_score"], 0.75
        )
        self.assertTrue(skill.last_trace["hypothesis"]["satisfactory"])
        self.assertTrue(skill.last_trace["hypothesis"]["is_invention"])
        self.assertEqual(
            skill.last_trace["hypothesis"]["invented_device"]["name"],
            "аэроплан",
        )
        self.assertTrue(skill.last_trace["hypotheses"])
        self.assertTrue(skill.last_trace["hypotheses"][0]["is_invention"])
        self.assertGreater(proposal.confidence, 0.45)


if __name__ == "__main__":
    unittest.main()
