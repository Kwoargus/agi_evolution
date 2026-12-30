# tests/test_knowledge_answer.py
"""
[ru] Юнит-тесты логического движка ответа по графу знаний.
[en] Unit tests for the knowledge-graph answer engine.

Run with:
    python3 -m unittest tests.test_knowledge_answer -v
"""

from __future__ import annotations

import unittest

from agi_evolution.cognition.dialogue.knowledge_answer import (
    answer_from_graph,
    compose_answer_text,
)
from agi_evolution.domain.entities.knowledge_graph import (
    EdgeType,
    KnowledgeEdge,
    KnowledgeGraph,
    KnowledgeNode,
)


def _graph() -> KnowledgeGraph:
    graph = KnowledgeGraph()
    bridge = graph.add_node(KnowledgeNode(name="мост", node_type="device", description="сооружение через реку"))
    pillar = graph.add_node(KnowledgeNode(name="опора", node_type="part", description="несущий элемент"))
    graph.add_node(KnowledgeNode(name="кресло", node_type="device", description="мебель для сидения"))
    graph.add_edge(KnowledgeEdge(source_id=bridge.id, target_id=pillar.id,
                                 edge_type=EdgeType.HAS_PART.value))
    return graph


class KnowledgeAnswerTests(unittest.TestCase):
    def test_relevant_question_finds_node(self) -> None:
        answer = answer_from_graph(_graph(), "Из чего состоит мост через реку?")
        self.assertTrue(answer.relevant)
        self.assertEqual(answer.best.name, "мост")
        self.assertTrue(any(r.other == "опора" for r in answer.best.relations))

    def test_compose_answer_text_mentions_description_and_relations(self) -> None:
        answer = answer_from_graph(_graph(), "Что такое мост?")
        text = compose_answer_text(answer.best)
        self.assertIn("мост", text.lower())
        self.assertIn("опора", text.lower())

    def test_irrelevant_question_is_below_threshold(self) -> None:
        answer = answer_from_graph(_graph(), "Какая погода на Марсе?")
        self.assertFalse(answer.relevant)

    def test_none_graph_is_empty(self) -> None:
        answer = answer_from_graph(None, "что-нибудь")
        self.assertEqual(answer.candidates, [])
        self.assertFalse(answer.relevant)


if __name__ == "__main__":
    unittest.main()
