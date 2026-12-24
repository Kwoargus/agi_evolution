# tests/test_bridge_long_span.py
"""
[ru] Тесты сценария «мост сверхбольшого пролёта на несущих канатах»: поиск
ролей-аналогов в графе, перебор агрегатов, семантическая оценка, модель висячего
моста и выбор лучшей гипотезы.

[en] Tests for the "very large-span cable-suspended bridge" scenario: role
analogue search, aggregate enumeration, semantic scoring, a suspension model and
best-hypothesis selection.
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.domain.entities.knowledge_graph import KnowledgeGraph
from agi_evolution.knowledge.hypotheses.bridge_long_span import (
    CORE_ROLES,
    DEFAULT_TASK,
    FEATURE_WEIGHTS,
    MAX_SAG_RATIO,
    SPAN_TABLE,
    discover_bridge_roles,
    enumerate_bridge_candidates,
    optimize_suspension,
    select_best_bridge_candidate,
    span_capability,
    suspension_performance,
)


def build_graph() -> KnowledgeGraph:
    graph = KnowledgeGraph()
    nodes = [
        ("Пилоны", "pylon", "Береговые башни, поднимающие несущий канат над полотном", ["башня", "берег"]),
        ("Несущий канат", "cable", "Толстый канат, работающий на растяжение и удерживающий подвески", ["растяжение", "канат"]),
        ("Натяжное устройство", "device", "Анкер-натяжитель, закрепляющий конец каната на берегу", ["натяжение", "анкер"]),
        ("Ванта", "element", "Вертикальная подвеска, соединяющая канат с полотном пролёта", ["подвеска", "шаг"]),
        ("Полотно пролёта", "span", "Проезжая часть, подвешенная на вантах к несущим канатам", ["проезжая часть", "пролёт"]),
        ("Балка жёсткости", "part", "Балка, придающая пролёту жёсткость против изгиба и кручения", ["изгиб", "кручение"]),
        ("Фундамент", "foundation", "Основание пилона и анкера, передающее нагрузку в грунт", ["грунт", "основание"]),
        ("Сверхпрочная сталь", "material", "Высокопрочный материал несущего каната", ["прочность", "сталь"]),
        ("Число Рейнольдса", "quantity", "Безразмерный критерий режима течения жидкости", ["вязкость"]),
    ]
    for name, node_type, description, props in nodes:
        graph.ensure_node(name, node_type, description, props)
    graph.connect("Ванта", "Несущий канат", "connected_to", description="Ванта подвешена к несущему канату", weight=0.9)
    graph.connect("Несущий канат", "Пилоны", "supports", description="Несущий канат опирается на пилоны", weight=0.9)
    graph.connect("Несущий канат", "Натяжное устройство", "connected_to", description="Конец каната закреплён в натяжителе", weight=0.9)
    graph.connect("Балка жёсткости", "Полотно пролёта", "supports", description="Балка жёсткости поддерживает полотно", weight=0.8)
    return graph


class SpanCapabilityTests(unittest.TestCase):
    def test_table_is_monotonic_for_missing_roles(self):
        full = SPAN_TABLE[(True, True, True, True)]
        self.assertEqual(full, max(SPAN_TABLE.values()))
        self.assertGreater(full, SPAN_TABLE[(True, True, True, False)])
        self.assertGreater(SPAN_TABLE[(True, True, True, False)], SPAN_TABLE[(False, True, True, True)])
        self.assertEqual(SPAN_TABLE[(False, False, False, False)], 0.0)

    def test_feature_weights_sum_to_one(self):
        self.assertAlmostEqual(sum(FEATURE_WEIGHTS.values()), 1.0, places=9)


class RoleDiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.graph = build_graph()
        cls.discovery = discover_bridge_roles(cls.graph, DEFAULT_TASK)

    def test_all_roles_have_candidates(self):
        for role in CORE_ROLES:
            self.assertTrue(self.discovery.candidates.get(role), msg=role)

    def test_role_nodes_are_semantically_correct(self):
        best = self.discovery.best
        self.assertEqual(best["pylon"].name, "Пилоны")
        self.assertEqual(best["main_cable"].name, "Несущий канат")
        self.assertEqual(best["anchorage"].name, "Натяжное устройство")
        self.assertEqual(best["hanger"].name, "Ванта")
        self.assertEqual(best["deck"].name, "Полотно пролёта")

    def test_irrelevant_nodes_are_filtered_out(self):
        pylon_names = {item.name for item in self.discovery.candidates["pylon"]}
        self.assertNotIn("Число Рейнольдса", pylon_names)


class EnumerationAndSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.graph = build_graph()
        cls.discovery = discover_bridge_roles(cls.graph, DEFAULT_TASK)
        cls.candidates = enumerate_bridge_candidates(cls.graph, cls.discovery)

    def test_candidates_have_bounded_scores(self):
        self.assertTrue(self.candidates)
        for candidate in self.candidates:
            self.assertGreaterEqual(candidate.score, 0.0)
            self.assertLessEqual(candidate.score, 1.0)
            self.assertEqual(set(candidate.components), set(FEATURE_WEIGHTS))

    def test_best_candidate_has_all_core_roles(self):
        best = select_best_bridge_candidate(self.candidates)
        assert best is not None
        self.assertEqual(best.missing_roles, ())
        for role in CORE_ROLES:
            self.assertIsNotNone(best.role_nodes.get(role), msg=role)
        self.assertTrue(best.satisfactory)

    def test_missing_role_degrades_span(self):
        best = select_best_bridge_candidate(self.candidates)
        assert best is not None
        reduced = [c for c in self.candidates if "main_cable" in c.missing_roles]
        self.assertTrue(reduced)
        for candidate in reduced:
            self.assertLess(candidate.components["span"], best.components["span"])

    def test_selection_prefers_satisfactory_highest_score(self):
        best = select_best_bridge_candidate(self.candidates)
        assert best is not None
        for candidate in self.candidates:
            if candidate.satisfactory and candidate.score > best.score:
                self.fail(f"found better satisfactory candidate: {candidate.label}")
        self.assertIsNone(select_best_bridge_candidate([]))

    def test_candidates_carry_mechanism_links_and_suspension(self):
        best = select_best_bridge_candidate(self.candidates)
        assert best is not None
        self.assertTrue(best.links)
        self.assertTrue(best.verdict)
        self.assertIsNotNone(best.suspension)
        for key in ("sag_ratio", "cable_tension_per_span", "cable_length_ratio", "tower_height_ratio"):
            self.assertIn(key, best.suspension)


class SuspensionModelTests(unittest.TestCase):
    def test_larger_sag_lowers_cable_tension(self):
        tight = suspension_performance(1.0, sag_ratio=0.05)
        loose = suspension_performance(1.0, sag_ratio=0.25)
        self.assertLess(loose.cable_tension_per_span, tight.cable_tension_per_span)
        self.assertGreater(loose.sag, tight.sag)

    def test_optimizer_uses_max_allowed_sag(self):
        perf = optimize_suspension(span=2.0)
        self.assertAlmostEqual(perf.sag_ratio, MAX_SAG_RATIO, places=9)
        self.assertAlmostEqual(perf.tower_height_ratio, MAX_SAG_RATIO, places=9)

    def test_synthetic_capability_uses_role_presence(self):
        from agi_evolution.knowledge.hypotheses.bridge_long_span import RoleCandidate

        def rc(role: str, node_type: str = "element") -> RoleCandidate:
            return RoleCandidate(role, f"{role}-node", f"id-{role}", node_type, 1.0, "graph_search", "")

        roles = {role: rc(role) for role in ("pylon", "main_cable", "anchorage", "hanger")}
        self.assertEqual(span_capability(roles), SPAN_TABLE[(True, True, True, True)])
        roles["hanger"] = None
        self.assertEqual(span_capability(roles), SPAN_TABLE[(True, True, True, False)])


if __name__ == "__main__":
    unittest.main()
