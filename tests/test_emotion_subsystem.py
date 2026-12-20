# tests/test_emotion_subsystem.py
"""
[ru] Тесты подсистемы эмоционального восприятия и реагирования:
двудольный граф событий/ЭР, предиктор эмоций в геноме, обучение GA,
GraphRAG, выбор действий по графу, события здоровья соплеменников в Universe
и хранилища графа/примеров.
[en] Tests for the emotional perception/response subsystem: the event/ER
bipartite graph, genome emotion predictor, GA training, GraphRAG, graph-driven
actions, Universe kin-health events and graph/sample repositories.

Run with:
    python3 -m unittest tests.test_emotion_subsystem -v
"""

from __future__ import annotations

import copy
import unittest

from agi_evolution.applications.evolution.emotion_evolution import (
    EmotionEvolutionConfig,
    attach_emotion_predictor,
    train_and_attach,
)
from agi_evolution.applications.simulation.scenario_runtime import build_universe
from agi_evolution.applications.simulation.scenario_store import (
    ScenarioStore,
    default_definition,
)
from agi_evolution.cognition.emotions.skill import EmotionSkill
from agi_evolution.cognition.instincts.skill import InstinctSkill
from agi_evolution.domain.entities.emotion_bigraph import (
    EMBEDDING_DIM,
    CausalLink,
    EmotionActionLink,
    EmotionBigraph,
    EmotionNode,
    EventEmotionLink,
    EventNode,
    GraphLink,
    GraphNode,
    embed_text,
    embed_pair,
    cosine_similarity,
)
from agi_evolution.domain.entities.emotion_predictor import EmotionPredictor
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.values.action import Action, Decision, Perception
from agi_evolution.environment import Universe, UniverseConfig
from agi_evolution.infrastructure.repositories.emotion_graph_repository import (
    InMemoryEmotionGraphRepository,
)
from agi_evolution.knowledge.emotions.graphrag import (
    EmotionGraphRAG,
    build_seed_emotion_graph,
)
from agi_evolution.runtime.agent import Bot
from agi_evolution.runtime.embodiment import GridBody


CANONICAL_QUERIES = [
    ("встреча с раненым соплеменником", "жалость"),
    ("встреча с хищником", "страх"),
    ("встреча с другом, с которым давно не виделся", "радость"),
    ("встреча с коллегой", "скука"),
    ("встреча с приятным собеседником", "интерес"),
    ("радостное событие", "веселье"),
]


class EmotionDomainGraphTests(unittest.TestCase):
    def test_embedding_is_normalized_and_pair_separates_state(self):
        vector = embed_text("встреча с раненым соплеменником")
        self.assertEqual(len(vector), EMBEDDING_DIM)
        norm = sum(value * value for value in vector) ** 0.5
        self.assertAlmostEqual(norm, 1.0, places=6)
        self.assertAlmostEqual(cosine_similarity(vector, vector), 1.0, places=6)
        first = embed_pair("встреча с раненым соплеменником", "")
        second = embed_pair("встреча с раненым соплеменником", "страх")
        self.assertEqual(len(first), EMBEDDING_DIM * 2)
        self.assertNotEqual(first, second)

    def test_seed_graph_is_bipartite_with_cross_links_and_actions(self):
        graph = build_seed_emotion_graph()
        self.assertGreaterEqual(len(graph.events()), 10)
        self.assertGreaterEqual(len(graph.emotions()), 6)
        for link_type in (
            "causal",
            "event_emotion",
            "emotion_transition",
            "emotion_action",
        ):
            self.assertTrue(
                graph.links_of_type(link_type),
                f"missing links of type {link_type}",
            )
        # Event -> emotion (event generates ER).
        event = graph.get_node("встреча с раненым соплеменником")
        self.assertIsInstance(event, EventNode)
        emotions_for_event = graph.emotions_for_event(event)
        self.assertTrue(emotions_for_event)
        self.assertIn("жалость", [item[0].name for item in emotions_for_event])
        # Emotion -> action event (ER causes action), shared across the graph.
        self.assertIn("share_food", [a["action_kind"] for a in graph.actions_for_emotion("жалость")])
        self.assertIn("flee", [a["action_kind"] for a in graph.actions_for_emotion("страх")])
        self.assertIn("vocalize", [a["action_kind"] for a in graph.actions_for_emotion("радость")])
        action_node = graph.get_node(
            graph.actions_for_emotion("жалость")[0]["action_id"]
        )
        self.assertTrue(action_node.get("is_action"))
        self.assertIn("жалость", [n.name for n in graph.emotions_for_action("share_food")])
        # Emotion -> emotion transition: one ER generates another.
        transitions = {
            (
                graph.nodes[link.source_id].name,
                graph.nodes[link.target_id].name,
            )
            for link in graph.links_of_type("emotion_transition")
        }
        self.assertIn(("страх", "жалость"), transitions)
        self.assertIn(("жалость", "радость"), transitions)
        # Event -> event causal link.
        causal_pairs = {
            (
                graph.nodes[link.source_id].name,
                graph.nodes[link.target_id].name,
            )
            for link in graph.links_of_type("causal")
        }
        self.assertIn(("нападение хищника на соплеменника", "встреча с раненым соплеменником"), causal_pairs)

    def test_nodes_and_links_expose_get_set_and_cosine_search(self):
        graph = build_seed_emotion_graph()
        fear = graph.find_emotion("страх")
        self.assertIsInstance(fear, EmotionNode)
        self.assertLess(fear.get("valence"), 0.0)
        self.assertGreater(fear.get("arousal"), 0.5)
        fear.set("custom_flag", "x")
        self.assertEqual(fear.get("custom_flag"), "x")
        event = graph.add_event("тестовое событие", "проверка свойств узла")
        event.set("difficulty", 0.7)
        self.assertEqual(event.get("difficulty"), 0.7)
        link = graph.add_causal_link(event, fear, "проверка связи")
        link.set("weight", 0.5)
        self.assertEqual(link.get("weight"), 0.5)
        matches = graph.search_nodes("страх", graph="emotion", limit=3)
        self.assertTrue(matches)
        self.assertIn("страх", [node.name for node, _ in matches])
        action_link = next(
            link
            for link in graph.links_of_type("emotion_action")
            if link.get("action_kind") == "share_food"
        )
        self.assertIsInstance(action_link, EmotionActionLink)
        self.assertGreater(action_link.weight, 0.0)
        link_matches = graph.search_links("поделиться едой", link_type="emotion_action", limit=5)
        self.assertTrue(link_matches)

    def test_serialization_roundtrip_preserves_graph(self):
        graph = build_seed_emotion_graph()
        payload = graph.to_dict()
        restored = EmotionBigraph.from_dict(copy.deepcopy(payload))
        self.assertEqual(len(restored.nodes), len(graph.nodes))
        self.assertEqual(len(restored.links), len(graph.links))
        self.assertEqual(
            [a["action_kind"] for a in restored.actions_for_emotion("жалость")],
            [a["action_kind"] for a in graph.actions_for_emotion("жалость")],
        )
        self.assertEqual(
            restored.training_pairs(),
            graph.training_pairs(),
        )

    def test_training_samples_use_situation_description_and_current_state(self):
        graph = build_seed_emotion_graph()
        samples = graph.training_samples()
        self.assertGreaterEqual(len(samples), 20)
        base = [
            item
            for item in samples
            if item["situation"] == "встреча с раненым соплеменником"
            and item["current_state"] == ""
            and item["label"] == "жалость"
        ]
        self.assertTrue(base)
        transition = [
            item
            for item in samples
            if item["situation"] == "встреча с раненым соплеменником"
            and item["current_state"] == "страх"
            and item["label"] == "жалость"
        ]
        self.assertTrue(transition)
        # Emotion transition "страх -> жалость" must not teach pity for the
        # predator situation itself; only causal chains that arrive at an
        # injured kinsman may carry the predator context.
        wrong = [
            item
            for item in samples
            if item["label"] == "жалость"
            and not (
                "ранен" in item["situation"].lower()
                or "помощ" in item["situation"].lower()
            )
        ]
        self.assertEqual(wrong, [])
        predator_only = [
            item
            for item in samples
            if item["situation"] == "встреча с хищником"
            and item["label"] == "жалость"
        ]
        self.assertEqual(predator_only, [])
        chain = [
            item
            for item in samples
            if item["situation"].startswith("нападение хищника")
            and item["current_state"] == "страх"
            and item["label"] == "жалость"
        ]
        self.assertTrue(chain)

    def test_graphrag_parses_known_texts(self):
        rag = EmotionGraphRAG()
        rag.ingest_text(
            "Ситуация: тестовая встреча с другом\n"
            "Описание: давно не виделись\n"
            "Эмоция: радость\n"
            "Действие: смех\n"
            "Тип действия: vocalize\n"
        )
        graph = rag.graph
        self.assertIn("тестовая встреча с другом", graph.event_names())
        actions = [item["action_kind"] for item in graph.actions_for_emotion("радость")]
        self.assertIn("vocalize", actions)
        self.assertIn("радость", [n.name for n in graph.emotions_for_action("vocalize")])


class EmotionPredictorGenomeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.graph = build_seed_emotion_graph()
        cls.training = train_and_attach(
            graph=cls.graph,
            config=EmotionEvolutionConfig(generations=30, population_size=16),
        )

    def test_ga_training_fits_graph_samples(self):
        self.assertEqual(self.training["accuracy"], 1.0)
        self.assertGreater(self.training["mean_probability"], 0.7)
        self.assertEqual(self.training["samples"][0]["label"], "жалость")

    def test_predictor_returns_canonical_emotional_reactions(self):
        predictor: EmotionPredictor = self.training["predictor"]
        for situation, expected in CANONICAL_QUERIES:
            prediction = predictor.predict(situation)
            self.assertIsNotNone(prediction)
            self.assertEqual(prediction[0], expected, situation)
        state_prediction = predictor.predict(
            "встреча с раненым соплеменником", "страх"
        )
        self.assertIsNotNone(state_prediction)
        self.assertEqual(state_prediction[0], "жалость")

    def test_predictor_lives_in_genome_and_roundtrips(self):
        genome: BotGenome = self.training["genome"]
        self.assertTrue(genome.emotion_predictor)
        self.assertEqual(genome.validate(), [])
        self.assertEqual(
            {spec["kind"] for spec in genome.skills},
            {"reflex", "instinct", "emotion", "thinking", "consciousness"},
        )
        clone = BotGenome.from_dict(genome.to_dict())
        self.assertEqual(clone.emotion_predictor, genome.emotion_predictor)
        restored = EmotionPredictor.from_dict(clone.emotion_predictor)
        self.assertIsNotNone(restored)
        self.assertEqual(restored.validate(), [])
        self.assertEqual(
            restored.predict("встреча с хищником")[0],
            "страх",
        )
        # Default genome has no trained predictor; weakened genome disables it.
        default = BotGenome.default()
        self.assertEqual(default.emotion_predictor, {})
        weakened = BotGenome.weakened()
        self.assertEqual(weakened.emotion_predictor, {})
        kinds = {spec["kind"]: spec for spec in weakened.skills}
        self.assertFalse(kinds["emotion"].get("enabled", True))
        self.assertFalse(kinds["thinking"].get("enabled", True))
        # [ru] Ослабленный соплеменник не теряет рефлексы и инстинкты: он
        #      должен уметь искать еду и реагировать на угрозы.
        # [en] A weakened kinsman keeps reflexes and instincts: it must still
        #      be able to look for food and react to threats.
        self.assertTrue(kinds["reflex"].get("enabled", True))
        self.assertTrue(kinds["instinct"].get("enabled", True))

    def test_attach_predictor_marks_emotion_skill_training(self):
        genome = BotGenome.default()
        attach_emotion_predictor(
            genome,
            self.training["predictor"],
            fitness=self.training["fitness"],
            examples=len(self.training["samples"]),
        )
        spec = next(spec for spec in genome.skills if spec["kind"] == "emotion")
        self.assertTrue(spec["enabled"])
        self.assertEqual(spec["training"]["examples"], len(self.training["samples"]))
        self.assertEqual(genome.validate(), [])


class EmotionUniversesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.graph = build_seed_emotion_graph()
        cls.training = train_and_attach(
            graph=cls.graph,
            config=EmotionEvolutionConfig(generations=30, population_size=16),
        )

    def _trained_genome(self) -> BotGenome:
        return BotGenome.from_dict(self.training["genome"].to_dict())

    def test_default_keyword_fallback_still_appraises_predator_as_fear(self):
        genome = BotGenome.default()
        skill = EmotionSkill(
            next(spec for spec in genome.skills if spec["kind"] == "emotion"),
            genome,
        )
        appraisal = skill.appraise(
            Perception({"event_description": "встреча с хищником", "context": {}})
        )
        self.assertIsNotNone(appraisal)
        self.assertEqual(appraisal.emotion, "fear")

    def test_injured_kinsman_forages_instead_of_waiting(self):
        genome = BotGenome.weakened()
        instinct = next(spec for spec in genome.skills if spec["kind"] == "instinct")
        skill = InstinctSkill(instinct, genome)
        perception = Perception(
            {
                "health_ratio": 0.2,
                "hunger": 0.0,
                "shelter_available": 0.0,
                "context": {},
            }
        )

        proposal = skill.propose(perception, None)

        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.rule_id, "in-forage-when-hurt")
        self.assertEqual(proposal.action.kind, "explore")

    def test_injured_kinsman_without_predator_does_not_trigger_flee_instinct(self):
        genome = BotGenome.weakened()
        instinct = next(spec for spec in genome.skills if spec["kind"] == "instinct")
        skill = InstinctSkill(instinct, genome)
        perception = Perception({"predator_smell": 0.0, "health_ratio": 0.2, "context": {}})
        proposal = skill.propose(perception, None)
        self.assertTrue(
            proposal is None or proposal.rule_id != "in-predator-low-health",
            proposal,
        )
        with_predator = Perception(
            {
                "predator_smell": 1.0,
                "health_ratio": 0.2,
                "context": {"threat_position": (2.0, 0.0)},
            }
        )
        proposal = skill.propose(with_predator, None)
        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.rule_id, "in-predator-low-health")

    def test_pity_approaches_distant_injured_kin_then_shares_food(self):
        # [ru] Шагов должно хватить на погоню: соплеменник больше не стоит
        #      на месте, поэтому боту нужно время, чтобы догнать его.
        # [en] Enough steps for the chase: the kinsman no longer stands still,
        #      so the bot needs time to catch up with it.
        universe = Universe(UniverseConfig(seed=1, width=8, height=8, max_steps=60))
        bot = Bot(
            self._trained_genome(),
            GridBody(0, 0, heading=0, seed=1),
            emotion_graph=self.graph,
        )
        universe.add_bot(bot, x=0, z=0)
        kin = universe.add_kin(Bot.spawn_kin(health=15.0), x=3, z=0)
        bot.body.food_reserve = 1
        bot.body.fruits = 1
        universe.start()
        universe.step()
        self.assertEqual(bot.last_decision.action.kind, "approach")
        self.assertIn("жалость", str(bot.last_decision.rule_id))
        self.assertEqual(universe.metrics()["food_shared"], 0)
        # [ru] Раненый соплеменник теперь не стоит на месте, а ищет пищу сам:
        #      боту нужно догнать его, прежде чем поделиться едой.
        # [en] The injured kinsman no longer stands still — it forages on its
        #      own, so the bot has to catch up before sharing food.
        for _ in range(40):
            if universe.metrics()["food_shared"] >= 1:
                break
            universe.step()
        self.assertGreaterEqual(universe.metrics()["food_shared"], 1)
        self.assertGreaterEqual(kin.body.health, 25.0)

    def test_trained_bot_pities_injured_kin_and_shares_food(self):
        universe = Universe(
            UniverseConfig(seed=1, width=8, height=8, max_steps=10)
        )
        bot = Bot(
            self._trained_genome(),
            GridBody(0, 0, heading=0, seed=1),
            emotion_graph=self.graph,
        )
        universe.add_bot(bot, x=0, z=0)
        kin = universe.add_kin(Bot.spawn_kin(health=15.0), x=1, z=0)
        bot.body.food_reserve = 2
        bot.body.fruits = 2
        kin_health_before = kin.body.health

        universe.start()
        universe.step()

        perception = bot.last_perception
        self.assertIsNotNone(perception)
        self.assertIn("ранен", perception.get("event_description", ""))
        context = perception["context"]
        self.assertEqual(context["nearest_injured_kin_position"], (1.0, 0.0))
        self.assertEqual(context["nearest_injured_kin_bot_id"], kin.bot_id)
        self.assertGreaterEqual(perception.get("kin_injured", 0.0), 1.0)
        self.assertEqual(perception.get("kin_health"), 15.0)
        emotion_skill = next(
            skill
            for skill in bot.mind.skills.values()
            if getattr(skill, "kind", "") == "emotion"
        )
        self.assertEqual(emotion_skill.current.emotion, "жалость")
        self.assertEqual(bot.last_decision.action.kind, "share_food")
        self.assertEqual(bot.last_decision.source_level, "emotion")
        self.assertIn("жалость", bot.last_decision.rule_id)
        self.assertGreaterEqual(universe.metrics()["food_shared"], 1)
        self.assertGreater(kin.body.health, kin_health_before)
        self.assertLess(bot.body.food_reserve, 2)
        action_logs = universe.bot_logs(bot.bot_id)
        action_entry = next(
            entry for entry in action_logs if entry["event"] == "action"
        )
        self.assertEqual(action_entry["data"]["action"], "share_food")
        self.assertTrue(action_entry["data"]["success"])
        self.assertEqual(action_entry["data"]["target"], kin.bot_id)
        self.assertEqual(action_entry["data"]["amount"], 1)
        self.assertAlmostEqual(action_entry["data"]["health"], bot.body.health, places=2)
        decision_entry = next(
            entry
            for entry in universe.logs_view(scope="decision")
            if entry["source"] == bot.bot_id
        )
        self.assertEqual(decision_entry["data"]["emotion"], "жалость")
        self.assertIn("rule", decision_entry["data"])
        self.assertIn("emotion_intensity", decision_entry["data"])
        self.assertAlmostEqual(
            decision_entry["data"]["health"], bot.body.health, places=2
        )
        self.assertEqual(
            decision_entry["data"]["action"], "share_food"
        )
        kin_action_entries = [
            entry
            for entry in universe.bot_logs(kin.bot_id)
            if entry["event"] == "action"
        ]
        self.assertTrue(kin_action_entries)
        self.assertIn("health", kin_action_entries[0]["data"])
        kin_received = [
            entry
            for entry in universe.bot_logs(kin.bot_id)
            if entry["event"] == "received_food"
        ]
        self.assertTrue(kin_received, universe.bot_logs(kin.bot_id))
        received = kin_received[0]["data"]
        self.assertEqual(received["donor"], bot.bot_id)
        self.assertEqual(received["amount"], 1)
        self.assertEqual(received["health_before"], 15.0)
        self.assertEqual(received["health_after"], 25.0)
        self.assertEqual(received["health_gain"], 10.0)
        self.assertEqual(received["food_reserve_before"], 0)
        self.assertEqual(received["food_reserve_after"], 1)

    def test_emotion_pity_demo_scenario_is_saved_and_logs_emotion_actions(self):
        saved = ScenarioStore().load("emotion_pity_demo")
        self.assertEqual(saved["scenario_id"], "emotion_pity_demo")
        self.assertTrue(saved.get("kinsmen"))
        self.assertEqual(len(saved["kinsmen"]), 5)
        for kinsman in saved["kinsmen"]:
            self.assertEqual(kinsman["health"], 15.0)
            self.assertEqual(kinsman["food_reserve"], 0)
        self.assertEqual(
            len({(item["x"], item["z"]) for item in saved["kinsmen"]}), 5
        )
        self.assertEqual(
            len({item["seed"] for item in saved["kinsmen"]}), 5
        )

        definition = default_definition(
            name="emotion-pity-demo-test",
            mode="demo",
            width=12,
            height=12,
            relief=False,
        )
        definition.update(
            {
                "scenario_id": "emotion_pity_demo_test",
                "task": "жалость и помощь раненому соплеменнику",
                "max_steps": 20,
                "success_criteria": {"min_alive": 1, "survive_steps": 20},
                "bot_start": {"x": 0.0, "z": 0.0, "heading": 0},
                "objects": [
                    {
                        "object_id": "obj-test-food-1",
                        "kind": "food",
                        "x": 0.0,
                        "z": 1.0,
                        "radius": 0.4,
                        "name": "food",
                        "nutrition": 1.0,
                        "smell": "food",
                    },
                    {
                        "object_id": "obj-test-food-2",
                        "kind": "food",
                        "x": -1.0,
                        "z": 0.0,
                        "radius": 0.4,
                        "name": "food",
                        "nutrition": 1.0,
                        "smell": "food",
                    },
                ],
                "kinsmen": [
                    {
                        "x": 1.0,
                        "z": 0.0,
                        "heading": 0,
                        "health": 15.0,
                        "food_reserve": 0,
                        "seed": 1,
                    }
                ],
            }
        )

        bot = Bot(
            self._trained_genome(),
            GridBody(0, 0, heading=0, seed=7),
            emotion_graph=self.graph,
        )
        universe = build_universe(definition, bot)
        universe.start()
        universe.run(steps=4)

        self.assertGreaterEqual(universe.metrics()["food_shared"], 1)
        decision_logs = [
            entry["data"]
            for entry in universe.logs_view(scope="decision", source_id=bot.bot_id)
        ]
        self.assertTrue(
            any(
                item.get("emotion") == "жалость"
                and item.get("action") == "share_food"
                and item.get("level") == "emotion"
                and "жалость" in str(item.get("rule", ""))
                for item in decision_logs
            ),
            decision_logs,
        )
        action_logs = [
            entry["data"]
            for entry in universe.bot_logs(bot.bot_id)
            if entry["event"] == "action"
        ]
        share_logs = [
            item for item in action_logs if item.get("action") == "share_food"
        ]
        self.assertTrue(share_logs, action_logs)
        self.assertTrue(share_logs[0]["success"])
        self.assertEqual(share_logs[0]["amount"], 1)
        self.assertEqual(share_logs[0]["target_health"], 25.0)
        world_social = [
            entry
            for entry in universe.logs_view(scope="world")
            if entry["event"] == "food_shared"
        ]
        self.assertTrue(world_social)
        self.assertEqual(world_social[0]["data"]["donor"], bot.bot_id)
        self.assertEqual(world_social[0]["data"]["recipient_health_before"], 15.0)
        self.assertEqual(world_social[0]["data"]["recipient_health_after"], 25.0)

        kin_bot = next(
            item for item in universe.bots if getattr(item, "role", "") == "kin"
        )
        kin_received = [
            entry
            for entry in universe.bot_logs(kin_bot.bot_id)
            if entry["event"] == "received_food"
        ]
        self.assertTrue(kin_received, universe.bot_logs(kin_bot.bot_id))
        self.assertEqual(kin_received[0]["data"]["donor"], bot.bot_id)
        self.assertEqual(kin_received[0]["data"]["health_before"], 15.0)
        self.assertEqual(kin_received[0]["data"]["health_after"], 25.0)
        self.assertEqual(kin_received[0]["data"]["health_gain"], 10.0)
        self.assertEqual(kin_received[0]["data"]["food_reserve_after"], 1)

    def test_emotion_pity_demo_kinsmen_forage_and_player_shares_food(self):
        saved = ScenarioStore().load("emotion_pity_demo")
        bot = Bot(
            self._trained_genome(),
            GridBody(0, 0, heading=0, seed=7),
            emotion_graph=self.graph,
        )
        universe = build_universe(saved, bot)
        kinsmen = [item for item in universe.bots if getattr(item, "role", "") == "kin"]
        starts = {
            item.bot_id: (item.body.x, item.body.z) for item in kinsmen
        }
        universe.start()
        universe.run(steps=20)

        self.assertTrue(universe.success, universe.metrics())
        self.assertGreaterEqual(universe.metrics()["food_shared"], 1)
        for item in kinsmen:
            # [ru] Каждый раненый соплеменник сдвинулся с места: ищет еду и
            #      исследует карту, а не ждёт стоя.
            # [en] Every injured kinsman left its starting cell: it forages and
            #      explores the map instead of waiting in place.
            self.assertNotEqual((item.body.x, item.body.z), starts[item.bot_id])
        forage_rules = {
            entry["data"].get("rule")
            for entry in universe.logs_view(scope="decision")
            if entry["data"].get("level") == "instinct"
        }
        self.assertIn("in-forage-when-hurt", forage_rules)

    def test_injured_kinsman_explores_when_no_shelter_is_known(self):
        universe = Universe(
            UniverseConfig(seed=1, width=8, height=8, max_steps=10)
        )
        player = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        universe.add_bot(player, x=0, z=0)
        kin = universe.add_kin(Bot.spawn_kin(health=15.0), x=3, z=3)
        start = (kin.body.x, kin.body.z)

        universe.start()
        for _ in range(3):
            universe.step()

        self.assertNotEqual((kin.body.x, kin.body.z), start)
        self.assertEqual(kin.last_decision.rule_id, "in-forage-when-hurt")

    def test_kin_health_broadcast_is_limited_to_share_range(self):
        universe = Universe(
            UniverseConfig(seed=1, width=12, height=12, max_steps=10)
        )
        bot = Bot(self._trained_genome(), GridBody(0, 0, seed=1), emotion_graph=self.graph)
        universe.add_bot(bot, x=0, z=0)
        near = universe.add_kin(Bot.spawn_kin(health=80.0), x=1, z=0)
        far = universe.add_kin(Bot.spawn_kin(health=10.0), x=8, z=0)

        universe._broadcast_sensations()
        entry = bot.body.external_signals.get("kin_health")
        self.assertIsNotNone(entry)
        items = entry["payload"]["items"]
        self.assertEqual([item["bot_id"] for item in items], [near.bot_id])
        self.assertFalse(items[0]["injured"])
        self.assertNotIn(far.bot_id, [item["bot_id"] for item in items])

    def test_explicit_kin_bot_id_target_wins_over_nearest_fallback(self):
        universe = Universe(UniverseConfig(seed=1, width=8, height=8, max_steps=10))
        donor = Bot(BotGenome.default(), GridBody(0, 0, seed=1))
        universe.add_bot(donor, x=0, z=0)
        nearest = universe.add_kin(Bot.spawn_kin(), x=1, z=0)
        chosen = universe.add_kin(Bot.spawn_kin(), x=0, z=1)
        donor.body.food_reserve = 2
        donor.body.fruits = 2
        nearest.body.food_reserve = 0
        chosen.body.food_reserve = 0
        donor.last_decision = Decision(
            action=Action(
                "share_food",
                target=chosen.bot_id,
                params={"kin_bot_id": chosen.bot_id},
            ),
            source_level="emotion",
        )

        universe._apply_social_action(donor, "share_food")

        self.assertEqual(nearest.body.food_reserve, 0)
        self.assertEqual(chosen.body.food_reserve, 1)
        self.assertEqual(donor.body.food_reserve, 1)

    def test_explicit_position_target_resolves_kin(self):
        universe = Universe(UniverseConfig(seed=1, width=8, height=8, max_steps=10))
        donor = Bot(BotGenome.default(), GridBody(0, 0, seed=1))
        universe.add_bot(donor, x=0, z=0)
        first = universe.add_kin(Bot.spawn_kin(), x=1, z=0)
        second = universe.add_kin(Bot.spawn_kin(), x=0, z=1)
        donor.body.food_reserve = 1
        donor.body.fruits = 1
        first.body.food_reserve = 0
        second.body.food_reserve = 0
        donor.last_decision = Decision(
            action=Action("share_food", target=(0.0, 1.0), params={"target": (0.0, 1.0)}),
            source_level="emotion",
        )

        universe._apply_social_action(donor, "share_food")

        self.assertEqual(first.body.food_reserve, 0)
        self.assertEqual(second.body.food_reserve, 1)

    def test_injured_kin_does_not_override_real_threat(self):
        universe = Universe(UniverseConfig(seed=1, width=8, height=8, max_steps=10))
        bot = Bot(
            self._trained_genome(),
            GridBody(0, 0, heading=0, seed=1),
            emotion_graph=self.graph,
        )
        universe.add_bot(bot, x=0, z=0)
        universe.add_kin(Bot.spawn_kin(health=15.0), x=1, z=0)
        universe.add_predator(1, 0)

        universe.start()
        universe.step()

        perception = bot.last_perception
        self.assertIn("хищник", perception.get("event_description", ""))
        self.assertGreater(perception.get("threat", 0.0), 0.0)
        emotion_skill = next(
            skill
            for skill in bot.mind.skills.values()
            if getattr(skill, "kind", "") == "emotion"
        )
        self.assertIsNotNone(emotion_skill.current)
        self.assertNotEqual(emotion_skill.current.emotion, "жалость")
        self.assertEqual(bot.last_decision.action.kind, "flee")

    def test_graph_actions_follow_emotional_reaction(self):
        genome = BotGenome.default()
        skill = EmotionSkill(
            next(spec for spec in genome.skills if spec["kind"] == "emotion"),
            genome,
            emotion_graph=self.graph,
        )
        fear = skill.propose(
            Perception(
                {
                    "event_description": "встреча с хищником",
                    "threat": 1.0,
                    "context": {
                        "event_description": "встреча с хищником",
                        "threat_position": (3.0, 0.0),
                    },
                }
            ),
            None,
        )
        # Default genome has no predictor: keyword fallback yields fear -> flee
        # via graph cross-link.
        self.assertIsNotNone(fear)
        self.assertEqual(fear.action.kind, "flee")
        self.assertEqual(fear.action.target, (3.0, 0.0))

        joy = skill.propose(
            Perception(
                {
                    "event_description": "радостное событие",
                    "context": {"event_description": "радостное событие"},
                }
            ),
            None,
        )
        self.assertIsNotNone(joy)
        self.assertEqual(joy.action.kind, "vocalize")

    def test_scenario_runtime_spawns_kinsmen(self):
        bot = Bot(
            self._trained_genome(),
            GridBody(0, 0, seed=1),
            emotion_graph=self.graph,
        )
        definition = {
            "name": "kin-scenario",
            "seed": 1,
            "max_steps": 5,
            "bot_start": {"x": 0.0, "z": 0.0, "heading": 0},
            "kinsmen": [{"x": 1.0, "z": 0.0, "health": 20.0, "food_reserve": 0}],
        }
        universe = build_universe(definition, bot)
        self.assertEqual(universe.metrics()["kin"], 1)
        kin_bots = [item for item in universe.bots if getattr(item, "role", "") == "kin"]
        self.assertEqual(len(kin_bots), 1)
        self.assertEqual(kin_bots[0].body.health, 20.0)


class EmotionGraphRepositoryTests(unittest.TestCase):
    def test_in_memory_repository_roundtrips_graph_and_samples(self):
        graph = build_seed_emotion_graph()
        samples = graph.training_samples()
        repo = InMemoryEmotionGraphRepository()
        repo.save_graph(graph, graph_id="seed")
        self.assertEqual(repo.load_graph("missing"), None)
        restored = repo.load_graph("seed")
        self.assertIsInstance(restored, EmotionBigraph)
        self.assertEqual(len(restored.nodes), len(graph.nodes))
        self.assertEqual(len(restored.links), len(graph.links))
        stored_samples = repo.load_training_samples("seed")
        self.assertEqual(len(stored_samples), len(samples))
        self.assertIn(
            ("встреча с раненым соплеменником", "жалость"),
            repo.training_pairs("seed")[:5]
            + [(item["input"], item["label"]) for item in stored_samples],
        )
        self.assertEqual(
            {item["label"] for item in stored_samples},
            {item["label"] for item in samples},
        )
        repo.save_training_samples(samples[:2], graph_id="seed")
        self.assertEqual(len(repo.load_training_samples("seed")), 2)
        self.assertTrue(repo.delete_graph("seed"))
        self.assertIsNone(repo.load_graph("seed"))
        self.assertEqual(repo.load_training_samples("seed"), [])


if __name__ == "__main__":
    unittest.main()
