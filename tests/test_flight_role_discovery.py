# tests/test_flight_role_discovery.py
"""
[ru] Тесты связи понимания задачи с перебором агрегатов: поиск узлов-кандидатов
по ролям, провенанс узлов и перебор по инъецированным примитивам.

[en] Tests wiring task understanding into the aggregate search: role candidate
discovery, node provenance and enumeration over injected primitives.
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.knowledge.flight_primitives import (
    prepare_flight_graph,
    resolve_flight_primitives,
)
from agi_evolution.knowledge.graphrag import build_seed_knowledge_graph
from agi_evolution.knowledge.hypotheses import (
    ROLE_ORDER,
    enumerate_aggregate_candidates,
    select_best_aggregate,
)
from agi_evolution.knowledge.hypotheses.role_discovery import (
    RoleDiscovery,
    discover_flight_roles,
    role_provenance,
)

TASK = (
    "Разработать устройство для перемещения человека по воздуху "
    "в выбранном направлении"
)


class FlightRoleDiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.graph = build_seed_knowledge_graph()
        cls.discovery = discover_flight_roles(cls.graph, TASK)
        cls.working, cls.working_primitives, cls.overlay = prepare_flight_graph(
            cls.graph
        )

    def test_understanding_runs_and_extracts_entities(self):
        discovery = self.discovery
        self.assertIsInstance(discovery, RoleDiscovery)
        self.assertEqual(discovery.task, TASK)
        self.assertTrue(discovery.understanding.entities)
        # [ru] Для этой задачи связи находятся, значит уточнения не нужны.
        self.assertEqual(discovery.understanding.task, TASK)
        self.assertEqual(discovery.understanding.clarified_task, TASK)
        self.assertEqual(discovery.understanding.questions, [])

    def test_only_roles_of_the_aggregate_are_searched(self):
        self.assertEqual(set(self.discovery.candidates), set(ROLE_ORDER))
        self.assertTrue(self.discovery.candidates["platform"])
        self.assertTrue(self.discovery.candidates["motor"])
        self.assertTrue(self.discovery.candidates["propulsor"])

    def test_nodes_present_in_graph_are_resolved_with_provenance(self):
        resolved = self.discovery.resolutions
        self.assertIn("ice", resolved)
        self.assertIn("propeller", resolved)
        self.assertEqual(resolved["ice"].source, "graph_lookup")
        self.assertEqual(
            resolved["ice"].node_id, self.working_primitives["ice"].id
        )
        self.assertEqual(resolved["propeller"].source, "understanding")
        self.assertEqual(
            resolved["propeller"].node_id,
            self.working_primitives["propeller"].id,
        )

    def test_resolved_nodes_exclude_weak_semantic_matches(self):
        reliable = self.discovery.resolved_nodes(self.working)
        self.assertEqual(set(reliable), {"ice", "propeller"})
        for node in reliable.values():
            self.assertIn(node.id, self.working.nodes)

    def test_provenance_marks_overlay_roles_honestly(self):
        provenance = role_provenance(
            self.discovery, overlay_keys=self.overlay
        )
        self.assertEqual(
            provenance["ice"]["source"], "graph_lookup"
        )
        self.assertEqual(
            provenance["propeller"]["source"], "understanding"
        )
        for key in self.overlay:
            self.assertEqual(
                provenance[key]["source"], "vocabulary_overlay"
            )
            self.assertFalse(provenance[key]["node_id"])
        self.assertTrue(all(info["adopted"] for info in provenance.values()))


class InjectedPrimitivesEnumerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.working, cls.primitives, cls.overlay = prepare_flight_graph(
            build_seed_knowledge_graph()
        )

    def test_enumeration_uses_injected_role_nodes(self):
        injected = dict(self.primitives)
        candidates = enumerate_aggregate_candidates(
            self.working, primitives=injected
        )
        self.assertEqual(len(candidates), 24)
        default = enumerate_aggregate_candidates(self.working)
        self.assertEqual(
            [(c.platform, c.motor, c.has_propeller) for c in candidates],
            [(c.platform, c.motor, c.has_propeller) for c in default],
        )
        for candidate, reference in zip(candidates, default):
            self.assertEqual(candidate.node_ids, reference.node_ids)
            for node_id in candidate.node_ids:
                self.assertIn(node_id, self.working.nodes)

    def test_injected_primitives_must_be_complete(self):
        incomplete = {
            key: node
            for key, node in self.primitives.items()
            if key != "propeller"
        }
        with self.assertRaises(ValueError):
            enumerate_aggregate_candidates(
                self.working, primitives=incomplete
            )

    def test_discovery_driven_enumeration_preserves_best_aggregate(self):
        discovery = discover_flight_roles(self.working, TASK)
        primitives = dict(self.primitives)
        primitives.update(discovery.resolved_nodes(self.working))
        candidates = enumerate_aggregate_candidates(
            self.working, primitives=primitives
        )
        best = select_best_aggregate(candidates)
        assert best is not None
        self.assertEqual(best.platform, "kite")
        self.assertEqual(best.motor, "ice")
        self.assertTrue(best.has_propeller)
        self.assertAlmostEqual(best.score, 0.8602, places=4)


if __name__ == "__main__":
    unittest.main()
