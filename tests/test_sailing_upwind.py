# tests/test_sailing_upwind.py
"""
[ru] Тесты сценария «движение парусного судна против ветра»: поиск ролей-аналогов
в графе, перебор агрегатов, семантическая оценка и выбор лучшей гипотезы.

[en] Tests for the "sailboat upwind" scenario: role analogue search, aggregate
enumeration, semantic scoring and best-hypothesis selection.
"""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.domain.entities.knowledge_graph import KnowledgeGraph
from agi_evolution.knowledge.hypotheses.sailing_upwind import (
    CORE_ROLES,
    FEATURE_WEIGHTS,
    UPWIND_TABLE,
    DEFAULT_TASK,
    discover_sailing_roles,
    enumerate_sailing_candidates,
    select_best_sailing_candidate,
    upwind_capability,
)


def build_graph() -> KnowledgeGraph:
    graph = KnowledgeGraph()
    nodes = [
        ("Парусное судно", "vessel", "Судно, использующее парус и силу ветра для движения", ["корпус", "человек"]),
        ("Киль", "part", "Подводное крыло для противодействия боковому дрейфу судна", ["гидродинамический профиль", "дрейф"]),
        ("Парус", "part", "Парус создаёт движущую силу за счёт перепада давления", ["тяга", "аэродинамика"]),
        ("Лавировка", "process", "Движение к наветренной цели переменными галсами против ветра", ["галс", "поворот"]),
        ("Подъёмная сила", "force", "Сила, перпендикулярная потоку, при обтекании крыла", ["крыло", "угол атаки"]),
        ("Вымпельный ветер", "phenomenon", "Ветер, ощущаемый на движущемся судне", ["ветер", "скорость"]),
        ("Полигон сил", "concept", "Сложение векторов сил, действующих на тело", ["вектор", "равнодействующая"]),
        ("Число Рейнольдса", "quantity", "Безразмерный критерий режима течения", ["вязкость"]),
    ]
    for name, node_type, description, props in nodes:
        graph.ensure_node(name, node_type, description, props)
    graph.connect("Парус", "Подъёмная сила", "causes", description="Парус создаёт подъёмную силу", weight=0.9)
    graph.connect("Киль", "Парусное судно", "connected_to", description="Киль гасит боковой дрейф", weight=0.8)
    return graph


class UpwindCapabilityTests(unittest.TestCase):
    def test_table_is_monotonic_for_missing_roles(self):
        full = UPWIND_TABLE[(True, True, True)]
        self.assertEqual(full, max(UPWIND_TABLE.values()))
        self.assertGreater(full, UPWIND_TABLE[(True, True, False)])
        self.assertGreater(UPWIND_TABLE[(True, True, False)], UPWIND_TABLE[(True, False, False)])
        self.assertEqual(UPWIND_TABLE[(False, False, False)], 0.0)

    def test_feature_weights_sum_to_one(self):
        self.assertAlmostEqual(sum(FEATURE_WEIGHTS.values()), 1.0, places=9)


class RoleDiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.graph = build_graph()
        cls.discovery = discover_sailing_roles(cls.graph, DEFAULT_TASK)

    def test_all_roles_have_candidates(self):
        for role in ("hull", "sail", "keel", "maneuver", "lift", "apparent_wind", "resultant"):
            self.assertTrue(self.discovery.candidates.get(role), msg=role)

    def test_role_nodes_are_semantically_correct(self):
        best = self.discovery.best
        self.assertEqual(best["hull"].name, "Парусное судно")
        self.assertEqual(best["sail"].name, "Парус")
        self.assertEqual(best["keel"].name, "Киль")
        self.assertEqual(best["maneuver"].name, "Лавировка")
        self.assertEqual(best["apparent_wind"].name, "Вымпельный ветер")

    def test_irrelevant_nodes_are_filtered_out(self):
        sail_names = {item.name for item in self.discovery.candidates["sail"]}
        self.assertNotIn("Число Рейнольдса", sail_names)


class EnumerationAndSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.graph = build_graph()
        cls.discovery = discover_sailing_roles(cls.graph, DEFAULT_TASK)
        cls.candidates = enumerate_sailing_candidates(cls.graph, cls.discovery)

    def test_candidates_have_bounded_scores(self):
        self.assertTrue(self.candidates)
        for candidate in self.candidates:
            self.assertGreaterEqual(candidate.score, 0.0)
            self.assertLessEqual(candidate.score, 1.0)
            self.assertGreaterEqual(candidate.semantic_relevance, 0.0)
            self.assertLessEqual(candidate.semantic_relevance, 1.0)
            self.assertEqual(set(candidate.components), set(FEATURE_WEIGHTS))

    def test_best_candidate_has_all_core_roles(self):
        best = select_best_sailing_candidate(self.candidates)
        assert best is not None
        self.assertEqual(best.missing_roles, ())
        for role in CORE_ROLES:
            self.assertIsNotNone(best.role_nodes.get(role), msg=role)
        self.assertTrue(best.satisfactory)

    def test_missing_role_degrades_capability(self):
        best = select_best_sailing_candidate(self.candidates)
        assert best is not None
        reduced = [c for c in self.candidates if "maneuver" in c.missing_roles]
        self.assertTrue(reduced)
        for candidate in reduced:
            self.assertLess(candidate.components["upwind"], best.components["upwind"])

    def test_selection_prefers_satisfactory_highest_score(self):
        best = select_best_sailing_candidate(self.candidates)
        assert best is not None
        for candidate in self.candidates:
            if candidate.satisfactory and candidate.score > best.score:
                self.fail(f"found better satisfactory candidate: {candidate.label}")
        self.assertIsNone(select_best_sailing_candidate([]))

    def test_candidates_carry_mechanism_links(self):
        best = select_best_sailing_candidate(self.candidates)
        assert best is not None
        self.assertTrue(best.links)
        self.assertTrue(best.verdict)
        self.assertTrue(best.mechanism)


class SyntheticCapabilityTests(unittest.TestCase):
    def test_upwind_capability_uses_role_presence(self):
        from agi_evolution.knowledge.hypotheses.sailing_upwind import RoleCandidate

        def rc(role: str) -> RoleCandidate:
            return RoleCandidate(role, f"{role}-node", f"id-{role}", "concept", 1.0, "graph_search", "")

        roles = {role: rc(role) for role in ("hull", "sail", "keel", "maneuver")}
        self.assertEqual(upwind_capability(roles), UPWIND_TABLE[(True, True, True)])
        roles["maneuver"] = None
        self.assertEqual(upwind_capability(roles), UPWIND_TABLE[(True, True, False)])
        roles["keel"] = None
        self.assertEqual(upwind_capability(roles), UPWIND_TABLE[(True, False, False)])


class AngleOptimizationTests(unittest.TestCase):
    def test_optimal_angles_are_reasonable(self):
        from agi_evolution.knowledge.hypotheses.sailing_upwind import optimize_upwind

        perf = optimize_upwind(keel_strength=1.0, sail_strength=1.0, lift_present=True)
        assert perf is not None
        self.assertTrue(20.0 <= perf.course_angle_deg <= 60.0)
        self.assertTrue(0.0 <= perf.attack_deg <= 30.0)
        self.assertGreater(perf.vmg, 0.0)
        self.assertLess(perf.boat_speed, 1.5)
        self.assertAlmostEqual(perf.leeway_deg, 0.0, places=3)
        self.assertGreater(perf.apparent_wind_angle_deg, perf.attack_deg)

    def test_no_lift_means_no_upwind_progress(self):
        from agi_evolution.knowledge.hypotheses.sailing_upwind import optimize_upwind

        perf = optimize_upwind(keel_strength=1.0, sail_strength=1.0, lift_present=False)
        assert perf is not None
        self.assertLess(perf.vmg, 0.05)

    def test_missing_keel_shifts_optimum_and_adds_leeway(self):
        from agi_evolution.knowledge.hypotheses.sailing_upwind import optimize_upwind

        with_keel = optimize_upwind(keel_strength=1.0)
        without_keel = optimize_upwind(keel_strength=0.0)
        assert with_keel is not None and without_keel is not None
        self.assertGreater(without_keel.leeway_deg, with_keel.leeway_deg)
        self.assertLess(without_keel.vmg, with_keel.vmg)
        self.assertNotEqual(without_keel.course_angle_deg, with_keel.course_angle_deg)

    def test_heading_maps_to_world_at_course_angle(self):
        import math
        from agi_evolution.knowledge.hypotheses.sailing_upwind import to_world

        beta = 40.0
        heading = to_world((1.0, 0.0), beta)
        self.assertAlmostEqual(heading[0], math.sin(math.radians(beta)), places=6)
        self.assertAlmostEqual(heading[1], math.cos(math.radians(beta)), places=6)
        # [ru] Истинный ветер фиксирован: поток сверху вниз.
        self.assertEqual(to_world((0.0, 1.0), beta)[0], -math.cos(math.radians(beta)))  # sanity

    def test_candidates_include_angles_consistent_with_roles(self):
        graph = build_graph()
        discovery = discover_sailing_roles(graph, DEFAULT_TASK)
        candidates = enumerate_sailing_candidates(graph, discovery)
        for candidate in candidates:
            has_sail = candidate.role_nodes.get("sail") is not None
            if has_sail:
                self.assertIsNotNone(candidate.angles, msg=candidate.label)
                for key in (
                    "course_angle_deg", "attack_deg", "apparent_wind_angle_deg",
                    "sail_to_course_deg", "sail_to_true_wind_deg", "boat_speed",
                    "leeway_deg", "vmg",
                ):
                    self.assertIn(key, candidate.angles)
                self.assertEqual(candidate.to_dict()["angles"]["vmg"], candidate.angles["vmg"])
            else:
                self.assertIsNone(candidate.angles, msg=candidate.label)


if __name__ == "__main__":
    unittest.main()
