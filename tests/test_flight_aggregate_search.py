# tests/test_flight_aggregate_search.py
"""
[ru] Тесты словаря полёта, перебора агрегатов «несущая схема × мотор × винт»,
оценки реализуемости и отрисовки узнаваемых эскизов агрегатов.

[en] Tests for the flight-primitive vocabulary overlay, the systematic
aggregate enumeration (platform × motor × propeller), feasibility scoring,
drawing smoke checks and idempotent persistence of missing primitives.
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
for _path in (ROOT, TOOLS):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from agi_evolution.domain.entities.knowledge_graph import KnowledgeGraph
from agi_evolution.knowledge.flight_primitives import (
    FLIGHT_PRIMITIVE_SPECS,
    missing_flight_primitives,
    prepare_flight_graph,
    resolve_flight_primitives,
)
from agi_evolution.knowledge.graphrag import build_seed_knowledge_graph
from agi_evolution.knowledge.hypotheses import (
    COMPONENT_TITLES,
    FEATURE_WEIGHTS,
    TASK_RELEVANCE_THRESHOLD,
    candidate_by_combination,
    enumerate_aggregate_candidates,
    score_aggregate,
    select_best_aggregate,
)

OVERLAY_KEYS = [
    "balloon",
    "horse_team",
    "steam_engine",
    "kite",
    "large_kite",
    "rubber_motor",
]

KEY_SCORES = {
    ("balloon", "none", False): 0.1130,
    ("balloon", "horse_team", False): 0.1588,
    ("balloon", "steam_engine", False): 0.3380,
    ("kite", "steam_engine", False): 0.2332,
    ("large_kite", "rubber_motor", False): 0.4720,
    ("kite", "ice", True): 0.8602,
}


class FlightPrimitiveVocabularyTests(unittest.TestCase):
    def test_prepare_overlays_missing_primitives_without_mutating_input(self):
        graph = build_seed_knowledge_graph()
        self.assertEqual(len(graph.nodes), 21)
        self.assertEqual(len(graph.edges), 24)

        resolved = resolve_flight_primitives(graph)
        self.assertIn("ice", resolved)
        self.assertIn("propeller", resolved)
        self.assertEqual(resolved["propeller"].name, "воздушный винт")
        self.assertEqual(
            resolved["ice"].name, "двигатель внутреннего сгорания"
        )
        missing_keys = [item["key"] for item in missing_flight_primitives(graph)]
        self.assertEqual(missing_keys, OVERLAY_KEYS)

        working, primitives, overlay_keys = prepare_flight_graph(graph)
        self.assertEqual(overlay_keys, OVERLAY_KEYS)
        self.assertEqual(len(graph.nodes), 21)
        self.assertEqual(len(graph.edges), 24)
        self.assertEqual(len(working.nodes), 27)
        self.assertEqual(len(working.edges), 24)
        self.assertEqual(
            set(primitives),
            {spec["key"] for spec in FLIGHT_PRIMITIVE_SPECS},
        )
        self.assertEqual(primitives["ice"].id, resolved["ice"].id)
        self.assertEqual(primitives["propeller"].id, resolved["propeller"].id)
        for key in overlay_keys:
            node = primitives[key]
            self.assertTrue(node.metadata.get("flight_primitive"))
            self.assertEqual(node.metadata.get("primitive_key"), key)
            self.assertEqual(
                node.metadata.get("source"), "flight_vocabulary_overlay"
            )
            self.assertEqual(len(node.embedding), 96)
            self.assertTrue(node.properties)
            self.assertTrue(node.description)

        again, again_primitives, again_overlay = prepare_flight_graph(working)
        self.assertEqual(again_overlay, [])
        self.assertEqual(len(again.nodes), 27)
        self.assertEqual(len(again.edges), 24)
        for key in OVERLAY_KEYS:
            self.assertEqual(again_primitives[key].id, primitives[key].id)

    def test_existing_legacy_aliases_are_reused_instead_of_duplicated(self):
        graph = KnowledgeGraph()
        graph.ensure_node("Винт воздушный", "part")
        graph.ensure_node("Двигатель внутреннего сгорания", "device")
        graph.ensure_node("паровой двигатель", "mechanism")

        resolved = resolve_flight_primitives(graph)
        self.assertEqual(resolved["propeller"].name, "Винт воздушный")
        self.assertEqual(
            resolved["ice"].name, "Двигатель внутреннего сгорания"
        )
        self.assertEqual(resolved["steam_engine"].name, "паровой двигатель")

        working, primitives, overlay = prepare_flight_graph(graph)
        self.assertNotIn("propeller", overlay)
        self.assertNotIn("ice", overlay)
        self.assertNotIn("steam_engine", overlay)
        self.assertEqual(
            overlay,
            ["balloon", "horse_team", "kite", "large_kite", "rubber_motor"],
        )
        self.assertEqual(primitives["propeller"].id, resolved["propeller"].id)
        self.assertEqual(primitives["ice"].id, resolved["ice"].id)
        self.assertEqual(
            primitives["steam_engine"].id, resolved["steam_engine"].id
        )
        self.assertEqual(len(graph.nodes), 3)
        self.assertEqual(len(working.nodes), 8)

    def test_noncanonical_descriptive_aliases_do_not_replace_canonical_nodes(self):
        graph = KnowledgeGraph()
        graph.ensure_node("паровая машина", "mechanism")
        graph.ensure_node("аэростат", "device")

        resolved = resolve_flight_primitives(graph)
        self.assertNotIn("steam_engine", resolved)
        self.assertNotIn("balloon", resolved)
        working, primitives, overlay = prepare_flight_graph(graph)
        self.assertIn("steam_engine", overlay)
        self.assertIn("balloon", overlay)
        self.assertEqual(
            primitives["steam_engine"].name, "паровой двигатель"
        )
        self.assertEqual(primitives["balloon"].name, "воздушный шар")
        self.assertIn("паровая машина", {n.name for n in working.nodes.values()})
        self.assertIn("аэростат", {n.name for n in working.nodes.values()})


class AggregateEnumerationAndScoringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.working, cls.primitives, cls.overlay = prepare_flight_graph(
            build_seed_knowledge_graph()
        )
        cls.candidates = enumerate_aggregate_candidates(cls.working)

    def test_enumerates_platform_motor_propeller_grid(self):
        self.assertEqual(len(self.candidates), 24)
        combos = [
            (c.platform, c.motor, c.has_propeller) for c in self.candidates
        ]
        self.assertEqual(len(set(combos)), 24)
        self.assertEqual(
            [c.enumeration_index for c in self.candidates],
            list(range(1, 25)),
        )
        propeller_by_motor = {}
        for platform, motor, has_propeller in combos:
            propeller_by_motor.setdefault(motor, set()).add(has_propeller)
        self.assertEqual(propeller_by_motor["none"], {False})
        self.assertEqual(propeller_by_motor["horse_team"], {False})
        for motor in ("steam_engine", "rubber_motor", "ice"):
            self.assertEqual(propeller_by_motor[motor], {False, True})
        self.assertEqual(
            set(propeller_by_motor),
            {"none", "horse_team", "steam_engine", "rubber_motor", "ice"},
        )
        for candidate in self.candidates:
            self.assertEqual(
                len(candidate.node_ids), len(candidate.primitive_keys)
            )
            for node_id, node_name in zip(
                candidate.node_ids, candidate.node_names
            ):
                self.assertIn(node_id, self.working.nodes)
                self.assertEqual(
                    self.working.nodes[node_id].name, node_name
                )
            self.assertTrue(candidate.roles.get("platform"))
            self.assertTrue(candidate.verdict)
            self.assertTrue(candidate.reason)
            data = candidate.to_dict()
            self.assertEqual(data["score"], candidate.score)
            self.assertEqual(data["satisfactory"], candidate.satisfactory)

    def test_key_combination_scores_match_expectations(self):
        for combo, expected in KEY_SCORES.items():
            candidate = candidate_by_combination(self.candidates, *combo)
            self.assertIsNotNone(candidate, msg=str(combo))
            assert candidate is not None
            self.assertAlmostEqual(candidate.score, expected, places=4, msg=str(combo))

        for combo in (
            ("balloon", "horse_team", False),
            ("balloon", "steam_engine", False),
            ("kite", "steam_engine", False),
            ("large_kite", "rubber_motor", False),
        ):
            candidate = candidate_by_combination(self.candidates, *combo)
            assert candidate is not None
            self.assertFalse(candidate.satisfactory)
            self.assertIn("Маловероятно", candidate.verdict)

        winner = candidate_by_combination(
            self.candidates, "kite", "ice", True
        )
        assert winner is not None
        self.assertTrue(winner.satisfactory)
        self.assertEqual(
            winner.combination_label,
            "воздушный змей + двигатель внутреннего сгорания + воздушный винт",
        )
        self.assertEqual(
            winner.roles,
            {
                "platform": "воздушный змей",
                "motor": "двигатель внутреннего сгорания",
                "propeller": "воздушный винт",
            },
        )
        self.assertEqual(
            {link["relation"] for link in winner.links},
            {"вращает вал", "установлен на", "создаёт тягу для"},
        )

    def test_only_kite_ice_propeller_passes_threshold(self):
        satisfactory = [c for c in self.candidates if c.satisfactory]
        self.assertEqual(len(satisfactory), 1)
        self.assertEqual(satisfactory[0].platform, "kite")
        self.assertEqual(satisfactory[0].motor, "ice")
        self.assertTrue(satisfactory[0].has_propeller)
        self.assertAlmostEqual(
            satisfactory[0].score, 0.8602, places=4
        )
        self.assertGreater(
            satisfactory[0].score, TASK_RELEVANCE_THRESHOLD
        )
        for candidate in self.candidates:
            if candidate.id == satisfactory[0].id:
                continue
            self.assertLessEqual(
                candidate.score, TASK_RELEVANCE_THRESHOLD
            )
            self.assertFalse(candidate.satisfactory)

        best = select_best_aggregate(self.candidates)
        assert best is not None
        self.assertEqual(best.id, satisfactory[0].id)
        self.assertEqual(best.combination_label, satisfactory[0].combination_label)
        self.assertIsNone(select_best_aggregate([]))

    def test_score_breakdown_is_transparent_and_validated(self):
        self.assertAlmostEqual(sum(FEATURE_WEIGHTS.values()), 1.0, places=9)
        breakdown = score_aggregate("kite", "ice", True)
        self.assertEqual(set(breakdown["breakdown"]), set(COMPONENT_TITLES))
        self.assertEqual(set(breakdown["weighted"]), set(COMPONENT_TITLES))
        self.assertAlmostEqual(
            sum(breakdown["weighted"].values()),
            breakdown["score"],
            places=5,
        )
        self.assertTrue(breakdown["satisfactory"])
        self.assertEqual(breakdown["threshold"], TASK_RELEVANCE_THRESHOLD)

        low = score_aggregate("balloon", "horse_team", False)
        self.assertFalse(low["satisfactory"])
        self.assertLess(low["score"], 0.25)
        # [ru] Отсутствие винта у механического мотора резко снижает передачу
        #     работы движителю.
        without_prop = score_aggregate("kite", "ice", False)
        self.assertLess(without_prop["breakdown"]["drive"], 0.2)
        with_prop = score_aggregate("kite", "ice", True)
        self.assertGreater(with_prop["breakdown"]["drive"], 0.9)

        with self.assertRaises(ValueError):
            score_aggregate("unknown_platform", "ice", True)
        with self.assertRaises(ValueError):
            score_aggregate("kite", "unknown_motor", True)

    def test_custom_threshold_only_affects_threshold_flags(self):
        low_threshold = enumerate_aggregate_candidates(
            self.working, threshold=0.6
        )
        self.assertGreater(
            sum(1 for c in low_threshold if c.satisfactory), 1
        )
        strict = enumerate_aggregate_candidates(
            self.working, threshold=0.9
        )
        self.assertEqual(sum(1 for c in strict if c.satisfactory), 0)
        default_by_combo = {
            (c.platform, c.motor, c.has_propeller): c.score
            for c in self.candidates
        }
        self.assertEqual(
            {
                (c.platform, c.motor, c.has_propeller): c.score
                for c in strict
            },
            default_by_combo,
        )


class AggregateDrawingTests(unittest.TestCase):
    def test_classifier_and_analyzer_recognize_flight_primitives(self):
        from agi_evolution.applications.experiments.blueprint_art import analyze_aggregate, classify_node

        self.assertEqual(classify_node("воздушный шар"), "balloon")
        self.assertEqual(classify_node("конная упряжка"), "horse_team")
        self.assertEqual(classify_node("паровой двигатель"), "steam_engine")
        self.assertEqual(classify_node("воздушный змей"), "kite")
        self.assertEqual(
            classify_node("большой воздушный змей"), "large_kite"
        )
        self.assertEqual(classify_node("резиномотор"), "rubber_motor")
        self.assertEqual(
            classify_node("двигатель внутреннего сгорания"), "engine"
        )
        self.assertEqual(classify_node("Винт воздушный"), "propeller")

        info = analyze_aggregate(
            [
                "воздушный змей",
                "двигатель внутреннего сгорания",
                "воздушный винт",
            ]
        )
        self.assertEqual(info["platform"], "kite")
        self.assertEqual(info["motor"], "engine")
        self.assertTrue(info["has_propeller"])

    def test_draw_aggregate_scene_renders_recognisable_frames(self):
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from PIL import Image
        from agi_evolution.applications.experiments.blueprint_art import draw_aggregate_scene

        cases = [
            (
                ["воздушный шар"],
                "balloon",
                "",
                False,
            ),
            (
                ["воздушный шар", "конная упряжка"],
                "balloon",
                "horse_team",
                False,
            ),
            (
                ["воздушный шар", "паровой двигатель"],
                "balloon",
                "steam_engine",
                False,
            ),
            (
                ["воздушный змей", "паровой двигатель"],
                "kite",
                "steam_engine",
                False,
            ),
            (
                ["большой воздушный змей", "резиномотор"],
                "large_kite",
                "rubber_motor",
                False,
            ),
            (
                [
                    "воздушный змей",
                    "двигатель внутреннего сгорания",
                    "воздушный винт",
                ],
                "kite",
                "engine",
                True,
            ),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            for index, (names, platform, motor, propeller) in enumerate(
                cases
            ):
                fig, ax = plt.subplots(figsize=(8.0, 5.0), dpi=80)
                try:
                    info = draw_aggregate_scene(
                        ax,
                        names,
                        platform=platform,
                        motor=motor,
                        has_propeller=propeller,
                        title=f"Кандидат {index + 1}",
                        caption="тест",
                    )
                    self.assertEqual(info["platform"], platform)
                    self.assertEqual(info["motor"], motor)
                    self.assertEqual(info["has_propeller"], propeller)
                    self.assertEqual(info["node_names"], names)
                    target = tmp_path / f"case_{index}.png"
                    fig.savefig(target, facecolor=fig.get_facecolor())
                finally:
                    plt.close(fig)
                self.assertGreater(target.stat().st_size, 4000)
                with Image.open(target) as image:
                    self.assertEqual(image.format, "PNG")
                    self.assertGreater(image.width, 100)
                    self.assertGreater(image.height, 100)


class FlightPrimitivePersistenceTests(unittest.TestCase):
    repo = None
    schema = ""

    @classmethod
    def setUpClass(cls) -> None:
        try:
            import psycopg2  # noqa: F401
        except Exception as exc:  # pragma: no cover - environment dependent
            raise unittest.SkipTest(f"psycopg2 is not available: {exc}")

        from agi_evolution.infrastructure.repositories.knowledge_graph_repository import (
            PostgresKnowledgeGraphRepository,
        )

        cls.schema = f"agi_evolution_test_{uuid.uuid4().hex[:12]}"
        cls.repo = PostgresKnowledgeGraphRepository(
            os.environ.get("AGI_DB_DSN"),
            schema=cls.schema,
            host=os.environ.get("AGI_DB_HOST", "localhost"),
            port=int(os.environ.get("AGI_DB_PORT", "5432")),
            dbname=os.environ.get("AGI_DB_NAME", "postgres"),
            user=os.environ.get("AGI_DB_USER", "postgres"),
            password=os.environ.get("AGI_DB_PASSWORD", "postgres"),
        )
        try:
            cls.repo.ensure_schema()
            conn = cls.repo.connect()
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        f"""
                        CREATE TABLE IF NOT EXISTS {cls.schema}.knowledge_nodes (
                            id text PRIMARY KEY
                        )
                        """
                    )
                    cur.execute(
                        f"""
                        CREATE TABLE IF NOT EXISTS {cls.schema}.knowledge_edges (
                            id text PRIMARY KEY
                        )
                        """
                    )
                    cur.execute(
                        f"INSERT INTO {cls.schema}.knowledge_nodes (id) "
                        "VALUES ('legacy-node-1')"
                    )
                    cur.execute(
                        f"INSERT INTO {cls.schema}.knowledge_edges (id) "
                        "VALUES ('legacy-edge-1')"
                    )
                conn.commit()
            finally:
                cls.repo.close()
        except Exception as exc:  # pragma: no cover - environment dependent
            cls._drop_schema()
            raise unittest.SkipTest(f"PostgreSQL is not available: {exc}")

    @classmethod
    def tearDownClass(cls) -> None:
        cls._drop_schema()

    @classmethod
    def _drop_schema(cls) -> None:
        repo = getattr(cls, "repo", None)
        schema = getattr(cls, "schema", None)
        if repo is None or not schema:
            return
        try:
            from psycopg2 import sql

            conn = repo.connect()
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        sql.SQL(
                            "DROP SCHEMA IF EXISTS {} CASCADE"
                        ).format(sql.Identifier(schema))
                    )
                conn.commit()
            finally:
                conn.close()
        except Exception:
            pass
        finally:
            repo._conn = None

    def test_ensure_flight_primitives_is_idempotent_and_legacy_safe(self):
        from ensure_flight_primitives import ensure_flight_primitives

        graph_id = f"flight-{uuid.uuid4().hex[:8]}"
        graph = KnowledgeGraph()
        graph.ensure_node("Винт воздушный", "part")
        graph.ensure_node("Двигатель внутреннего сгорания", "device")
        self.repo.save_graph(graph, graph_id=graph_id)

        conn = self.repo.connect()
        try:
            dry = ensure_flight_primitives(
                conn, schema=self.schema, graph_id=graph_id, dry_run=True
            )
            self.assertTrue(dry["dry_run"])
            self.assertEqual(
                dry["missing_primitives"],
                [
                    "воздушный шар",
                    "конная упряжка",
                    "паровой двигатель",
                    "воздушный змей",
                    "большой воздушный змей",
                    "резиномотор",
                ],
            )
            self.assertEqual(dry["existing_nodes_before"], 2)
            self.assertEqual(dry["legacy_nodes"], 1)
            self.assertEqual(dry["legacy_edges"], 1)

            first = ensure_flight_primitives(
                conn, schema=self.schema, graph_id=graph_id
            )
            self.assertEqual(first["inserted_nodes"], 6)
            self.assertEqual(first["final_nodes"], 8)
            self.assertEqual(first["final_edges"], 0)
            self.assertEqual(first["legacy_nodes"], 1)
            self.assertEqual(first["legacy_edges"], 1)

            second = ensure_flight_primitives(
                conn, schema=self.schema, graph_id=graph_id
            )
            self.assertEqual(second["missing_primitives"], [])
            self.assertEqual(second["inserted_nodes"], 0)
            self.assertEqual(second["existing_nodes_before"], 8)
            self.assertEqual(second["final_nodes"], 8)
            self.assertEqual(second["legacy_nodes"], 1)
            self.assertEqual(second["legacy_edges"], 1)
        finally:
            conn.close()

        loaded = self.repo.load_graph(graph_id)
        assert loaded is not None
        self.assertEqual(len(loaded.nodes), 8)
        resolved = resolve_flight_primitives(loaded)
        self.assertEqual(
            set(resolved),
            {
                "balloon",
                "horse_team",
                "steam_engine",
                "kite",
                "large_kite",
                "rubber_motor",
                "ice",
                "propeller",
            },
        )
        self.assertEqual(resolved["propeller"].name, "Винт воздушный")
        self.assertEqual(
            resolved["ice"].name, "Двигатель внутреннего сгорания"
        )
        working, _primitives, overlay = prepare_flight_graph(loaded)
        self.assertEqual(overlay, [])
        candidates = enumerate_aggregate_candidates(working)
        self.assertEqual(len(candidates), 24)
        best = select_best_aggregate(candidates)
        assert best is not None
        self.assertEqual(best.platform, "kite")
        self.assertEqual(best.motor, "ice")
        self.assertTrue(best.has_propeller)
        self.assertAlmostEqual(best.score, 0.8602, places=4)


if __name__ == "__main__":
    unittest.main()
