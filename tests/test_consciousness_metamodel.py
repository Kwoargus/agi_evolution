# tests/test_consciousness_metamodel.py
"""
[ru] Тесты мета-модели сознания (ADR 0003, фаза 1): отображение подмоделей
Мира/Социума/Себя на граф знаний и обратно, а также совместимость шимов на
старых путях.

Модуль чистый: без БД и тяжёлых зависимостей.
[en] Consciousness meta-model tests (ADR 0003, phase 1): mapping the World/
Society/Self sub-models onto the knowledge graph and back, plus old-path shim
compatibility.
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.cognition.consciousness.metamodel import (
    SUBMODELS,
    MetaModel,
    metamodel_from_graph,
    metamodel_to_graph,
)
from agi_evolution.domain.entities.knowledge_graph import KnowledgeGraph


def build_metamodel() -> MetaModel:
    mm = MetaModel(bot_id="bot-test")
    mm.world.add_law("Огонь обжигает — приближение опасно.")
    mm.world.add_law("Еда восстанавливает силы.")
    mm.world.learn_causal_rule("fire", "подойти", "обжёгся", 0.9)
    mm.world.learn_causal_rule("food", "подойти", "собрал еду", 0.8)
    mm.world.observe_object("campfire-1", "fire", ["hot", "bright"],
                            danger_level=0.9, position=(1.0, 2.0))
    mm.social.observe_agent("peer-1", health=80, role="peer")
    mm.social.observe_agent("peer-2", health=40, role="kin")
    mm.social.record_interaction("peer-1", "share_food", success=True)
    mm.social.record_interaction("peer-2", "help", success=False)

    mm.set_goal_from_principle({"health": 20, "food_reserve": 0})
    mm.reflect(event="подошёл к костру", action="подойти",
               consequences="обжёгся", success=False)
    mm.reflect(event="собрал еду", action="собрать",
               consequences="еда в запасе", success=True)
    return mm


class GraphMappingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mm = build_metamodel()
        cls.graph = metamodel_to_graph(cls.mm)
        cls.restored = metamodel_from_graph(cls.graph, bot_id="bot-test")

    def test_graph_has_all_three_submodels(self) -> None:
        submodels = {
            (node.metadata or {}).get("submodel")
            for node in self.graph.nodes.values()
            if (node.metadata or {}).get("source") == "consciousness"
        }
        self.assertEqual(submodels, set(SUBMODELS))

    def test_world_round_trip(self) -> None:
        self.assertEqual(self.restored.world.laws, self.mm.world.laws)
        self.assertIn(("fire", "подойти"), self.restored.world.causal_rules)
        fire_rule = self.restored.world.causal_rules[("fire", "подойти")][0]
        self.assertEqual(fire_rule["consequence"], "обжёгся")
        self.assertAlmostEqual(fire_rule["probability"], 0.9, places=6)
        entry = self.restored.world.objects["campfire-1"]
        self.assertEqual(entry["type"], "fire")
        self.assertIn("hot", entry["properties"])
        self.assertAlmostEqual(entry["danger_level"], 0.9, places=6)
        self.assertEqual(entry["position"], (1.0, 2.0))

    def test_society_round_trip(self) -> None:
        self.assertEqual(set(self.restored.social.agents), {"peer-1", "peer-2"})
        self.assertAlmostEqual(
            self.restored.social.get_trust("peer-1"),
            self.mm.social.get_trust("peer-1"),
            places=6,
        )
        self.assertGreater(
            self.restored.social.get_trust("peer-1"),
            self.restored.social.get_trust("peer-2"),
        )
        self.assertEqual(len(self.restored.social.interaction_log), 2)
        self.assertEqual(self.restored.social.norms, self.mm.social.norms)

    def test_self_round_trip(self) -> None:
        self.assertAlmostEqual(
            self.restored.self_model.self_esteem,
            self.mm.self_model.self_esteem,
            places=6,
        )
        goals_before = {(g["goal"], g["status"]) for g in self.mm.self_model.goals}
        goals_after = {(g["goal"], g["status"]) for g in self.restored.self_model.goals}
        self.assertEqual(goals_after, goals_before)
        self.assertEqual(
            len(self.restored.self_model.experiences),
            len(self.mm.self_model.experiences),
        )
        first = self.restored.self_model.experiences[0]
        self.assertEqual(first.event, "подошёл к костру")
        self.assertFalse(first.success)
        self.assertEqual(
            self.restored.self_model.total_successes,
            self.mm.self_model.total_successes,
        )
        self.assertEqual(
            set(self.restored.self_model.emotional_patterns),
            set(self.mm.self_model.emotional_patterns),
        )

    def test_split_by_submodel_matches_whole(self) -> None:
        combined = KnowledgeGraph()
        for submodel in SUBMODELS:
            metamodel_to_graph(self.mm, combined, only=(submodel,))
        restored = metamodel_from_graph(combined, bot_id="bot-test")
        self.assertEqual(restored.world.laws, self.mm.world.laws)
        self.assertEqual(set(restored.social.agents), set(self.mm.social.agents))
        self.assertEqual(
            len(restored.self_model.experiences),
            len(self.mm.self_model.experiences),
        )


class ShimCompatibilityTests(unittest.TestCase):
    def test_legacy_paths_reexport_same_classes(self) -> None:
        from core.consciousness import MetaModel as LegacyMetaModel
        from core.consciousness.meta_model import WorldModel as LegacyWorldModel

        self.assertIs(LegacyMetaModel, MetaModel)
        self.assertIs(LegacyWorldModel, self.mm_world())

    @staticmethod
    def mm_world():
        from agi_evolution.cognition.consciousness.metamodel.meta_model import WorldModel

        return WorldModel

    def test_consciousness_db_shim_imports(self) -> None:
        from db.consciousness_db import ConsciousnessDB

        self.assertTrue(callable(ConsciousnessDB))


if __name__ == "__main__":
    unittest.main()
