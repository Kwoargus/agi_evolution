# tests/test_universe.py
"""
[ru] Тесты виртуальной среды Universe.
[en] Tests for the Universe virtual environment.

Run with:
    python3 -m unittest tests.test_universe -v
"""

from __future__ import annotations

import unittest

from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.cognition.memory import MapMemory
from agi_evolution.domain.values.action import Action, ActionResult, Decision
from agi_evolution.environment import (
    Landscape,
    Universe,
    UniverseConfig,
    make_object,
)
from agi_evolution.runtime.action_executor import Executor
from agi_evolution.runtime.agent import Bot
from agi_evolution.runtime.embodiment import GridBody


class DummyBody:
    def __init__(self, x=0.0, z=0.0, health=100.0) -> None:
        self.x = float(x)
        self.z = float(z)
        self.max_hp = 100.0
        self.health = float(health)
        self.alive = self.health > 0
        self.dir_index = 0
        self.food_reserve = 0
        self.food_collected = 0
        self.external_signals = {}

    def receive_sensation(self, channel, payload=None, **kwargs):
        entry = {"channel": channel, "payload": payload, "kwargs": kwargs}
        self.external_signals[str(channel)] = entry
        return entry

    def reset(self, x=0.0, z=0.0, heading=0, **kwargs) -> None:
        self.x = float(x)
        self.z = float(z)
        self.dir_index = int(heading) % 4
        self.health = self.max_hp
        self.alive = True
        self.external_signals = {}


class DummyBot:
    def __init__(self, bot_id="bot-1", x=0.0, z=0.0, health=100.0, on_step=None) -> None:
        self.bot_id = bot_id
        self.full_name = "Тестовый Бот Тестович"
        self.body = DummyBody(x=x, z=z, health=health)
        self.step_index = 0
        self.on_step = on_step

    @property
    def x(self):
        return self.body.x

    @x.setter
    def x(self, value):
        self.body.x = float(value)

    @property
    def z(self):
        return self.body.z

    @z.setter
    def z(self, value):
        self.body.z = float(value)

    @property
    def health(self):
        return self.body.health

    @health.setter
    def health(self, value):
        self.body.health = float(value)
        if self.body.health <= 0:
            self.body.alive = False

    @property
    def alive(self):
        return self.body.alive

    @alive.setter
    def alive(self, value):
        self.body.alive = bool(value)

    @property
    def food_reserve(self):
        return self.body.food_reserve

    def step(self, world, scenario=None):
        self.step_index += 1
        if self.on_step is not None:
            self.on_step(self, world)
        return ActionResult(action=Action("wait"), success=True, reason="ok")

    def reset(self, *, full=False, x=0.0, z=0.0) -> None:
        self.body.reset(x=x, z=z)
        self.step_index = 0

    def receive_sensation(self, channel, payload=None, **kwargs):
        return self.body.receive_sensation(channel, payload, **kwargs)


def reflex_grab_genome() -> BotGenome:
    return BotGenome(
        skills=[
            spec
            for spec in BotGenome.default().skills
            if spec["kind"] in ("reflex", "consciousness")
        ],
        reflex_rules=[{
            "id": "rf-food",
            "signal_type": "food_smell",
            "signal_threshold": 0.2,
            "action": "grab",
            "priority": 2.0,
        }],
        instinct_patterns=[],
    )


class LandscapeTests(unittest.TestCase):
    def test_default_grid_is_twenty_by_twenty(self):
        landscape = Landscape.default()
        self.assertEqual(landscape.width, 20)
        self.assertEqual(landscape.height, 20)
        self.assertEqual(landscape.cell_count, 400)
        self.assertEqual(landscape.bounds, (-10, -10, 9, 9))
        self.assertEqual(landscape.counts(), {"plain": 400})
        self.assertTrue(landscape.in_bounds(0, 0))
        self.assertFalse(landscape.in_bounds(10, 0))

    def test_relief_is_deterministic_and_varied(self):
        landscape = Landscape.relief(20, 20, seed=7)
        again = Landscape.relief(20, 20, seed=7)
        self.assertEqual(landscape.to_dict(), again.to_dict())
        counts = landscape.counts()
        self.assertGreater(counts.get("plain", 0), 0)
        self.assertGreater(counts.get("forest", 0), 0)
        self.assertGreater(counts.get("water", 0), 0)
        self.assertTrue(any(
            abs(cell.elevation) > 0.0
            for _, _, cell in landscape.iter_cells()
        ))

    def test_terrain_editing_and_roundtrip(self):
        landscape = Landscape.default()
        self.assertEqual(landscape.paint_terrain("forest", -2, -2, 2, 2), 25)
        self.assertTrue(landscape.set_terrain(0, 0, "water"))

        self.assertEqual(landscape.terrain_at(1, 1), "forest")
        self.assertTrue(landscape.is_passable(1, 1))
        self.assertEqual(landscape.cell_info(1, 1)["cost"], 1.5)
        self.assertFalse(landscape.is_passable(0, 0))
        self.assertEqual(landscape.terrain_at(0, 0), "water")

        restored = Landscape.from_dict(landscape.to_dict())
        self.assertEqual(restored.counts(), landscape.counts())
        self.assertEqual(restored.cell_info(0, 0)["terrain"], "water")
        self.assertEqual(restored.cell_info(1, 1)["elevation"], 0.0)

    def test_object_factory_builds_world_objects(self):
        food = make_object("food", x=1, z=2)
        fire = make_object({"kind": "fire", "x": 3, "z": 4, "metadata": {"fuel": 2}})
        predator = make_object("predator", x=5, z=6)

        self.assertEqual(food.type, "food")
        self.assertEqual(food.nutrition, 1.0)
        self.assertEqual(fire.type, "fire")
        self.assertEqual(fire.metadata["fuel"], 2)
        self.assertEqual(predator.danger_level, 1.0)

        restored = type(food).from_dict(food.to_dict())
        self.assertEqual(restored.object_id, food.object_id)
        self.assertEqual(restored.position, food.position)


class UniverseSetupTests(unittest.TestCase):
    def test_objects_can_be_placed_found_and_removed(self):
        universe = Universe(UniverseConfig(seed=1))
        food = universe.add_food(0, 1)
        fire = universe.add_fire(3, 3)
        prey = universe.add_prey(-3, 0)
        predator = universe.add_predator(4, 0)

        self.assertIs(universe.get_object_at(0, 1), food)
        self.assertEqual(universe.metrics()["object_counts"],
                         {"food": 1, "fire": 1, "prey": 1, "predator": 1})
        self.assertEqual(
            universe.execute("get_object", object_id=fire.object_id)["object"]["kind"],
            "fire",
        )
        self.assertTrue(
            universe.execute("remove_object", object_id=predator.object_id)["removed"]
        )
        self.assertIsNone(universe.get_object_at(4, 0))
        self.assertIn(prey.object_id, [obj.object_id for obj in universe.objects])

    def test_terrain_blocks_grid_body_movement(self):
        universe = Universe(UniverseConfig(seed=1))
        universe.set_terrain(0, 1, "water")
        body = GridBody(0, 0, heading=0)
        body.sense(universe)

        self.assertTrue(universe.is_within_world(0, 1))
        self.assertFalse(universe.is_walkable(0, 1))
        result = Executor().execute(Decision(Action("move_forward")), None, body)
        self.assertFalse(result.success)
        self.assertEqual((body.x, body.z), (0.0, 0.0))

    def test_grid_body_senses_food_and_injected_signals(self):
        universe = Universe(UniverseConfig(seed=1))
        food = universe.add_food(0, 1)
        bot = Bot(BotGenome.default(), GridBody(x=0, z=0, seed=1))
        universe.add_bot(bot)

        perception = bot.body.sense(universe)
        self.assertEqual(perception["food_detected"], 1.0)
        self.assertEqual(perception["context"]["nearby_type"], "food")

        entry = universe.notify_bot(
            bot,
            "sound",
            {"value": 0.8, "text": "рык хищника"},
            source="test",
        )
        self.assertEqual(entry["channel"], "sound")
        perception = bot.body.sense(universe)
        self.assertEqual(perception["external_signals"]["sound"]["value"], 0.8)
        self.assertGreaterEqual(perception["sound"], 0.8)
        self.assertIn("sound", bot.body.sensation("sound")["channel"])

        bot.body.clear_sensations("sound")
        self.assertEqual(bot.body.external_signals, {})
        self.assertIsNotNone(food)

    def test_bot_grabs_food_through_universe_objects_api(self):
        universe = Universe(UniverseConfig(seed=1))
        food = universe.add_food(0, 1)
        bot = Bot(reflex_grab_genome(), GridBody(x=0, z=0, seed=1))
        universe.add_bot(bot)

        self.assertTrue(universe.execute("start")["ok"])
        universe.execute("step")

        self.assertNotIn(food, universe.objects)
        self.assertEqual(bot.body.food_collected, 1)
        self.assertEqual(bot.body.fruits, 1)
        self.assertEqual(bot.body.meat, 0)
        self.assertGreaterEqual(universe.metrics()["food_collected"], 1)

    def test_prey_adjacent_is_caught_and_adds_meat(self):
        universe = Universe(
            UniverseConfig(seed=1, prey_flee_range=0.0, prey_catch_range=2.0)
        )
        prey = universe.add_prey(0, 1)
        bot = Bot(BotGenome.default(), GridBody(x=0, z=0, seed=1))
        universe.add_bot(bot)

        self.assertTrue(universe.execute("start")["ok"])
        universe.execute("step")

        self.assertNotIn(prey, universe.objects)
        self.assertFalse(prey.active)
        self.assertEqual(bot.body.meat, 1)
        self.assertEqual(universe.metrics()["prey_caught"], 1)
        self.assertGreaterEqual(universe.metrics()["meat"], 1)

        # [ru] Повторный прогон не должен считать прежние поимки.
        # [en] A restart must not count catches from the previous run.
        universe.execute("restart")
        self.assertEqual(universe.metrics()["prey_caught"], 0)
        universe.execute("step")
        self.assertLessEqual(universe.metrics()["prey_caught"], 1)

    def test_diagonal_adjacent_prey_is_caught(self):
        universe = Universe(
            UniverseConfig(
                seed=1,
                prey_flee_range=0.0,
                success_criteria={"min_prey_caught": 1},
            )
        )
        prey = universe.add_prey(1, 1)
        bot = Bot(BotGenome.default(), GridBody(x=0, z=0, seed=1))
        universe.add_bot(bot)

        universe.execute("start")
        universe.execute("step")

        self.assertNotIn(prey, universe.objects)
        self.assertEqual(universe.metrics()["prey_caught"], 1)
        self.assertEqual(bot.body.meat, 1)

    def test_goal_pursued_only_when_other_tasks_done(self):
        # [ru] Осталась только цель — бот идёт к ней.
        # [en] Only the goal remains — the bot heads for it.
        universe = Universe(
            UniverseConfig(
                seed=1,
                max_steps=20,
                goal=(0, 3),
                success_criteria={"reach_goal": True},
            )
        )
        bot = Bot(BotGenome.default(), GridBody(x=0, z=0, seed=1))
        universe.add_bot(bot)

        universe.execute("start")
        universe.execute("step")

        self.assertGreaterEqual(bot.last_perception.get("goal_priority", 0.0), 0.3)
        self.assertEqual(bot.last_decision.action.kind, "approach")
        self.assertGreater(bot.z, 0.0)

    def test_goal_not_pursued_while_other_tasks_remain(self):
        # [ru] Пока есть незакрытые задачи, цель не притягивает бота и он не
        #      застревает на ней.
        # [en] While other tasks remain the goal does not attract the bot and
        #      it does not get stuck on it.
        universe = Universe(
            UniverseConfig(
                seed=1,
                max_steps=20,
                goal=(0, 2),
                success_criteria={"reach_goal": True, "min_food_collected": 5},
            )
        )
        bot = Bot(BotGenome.default(), GridBody(x=0, z=1, seed=1))
        universe.add_bot(bot, x=0, z=1)

        universe.execute("start")
        universe.execute("step")

        self.assertEqual(bot.last_perception.get("goal_priority", 0.0), 0.0)
        self.assertNotEqual(bot.last_decision.action.kind, "approach")
        self.assertNotEqual(bot.last_decision.rule_id, "rf-goal-approach")

    def test_goal_seeker_flees_from_predator_instead_of_approaching(self):
        # [ru] Осталась только цель, но рядом хищник: бот убегает, а не идёт к
        #      цели напролом.
        # [en] Only the goal remains but a predator is near: the bot flees
        #      instead of walking straight to the goal.
        universe = Universe(
            UniverseConfig(
                seed=1,
                max_steps=40,
                goal=(0, 2),
                success_criteria={"reach_goal": True},
            )
        )
        bot = Bot(BotGenome.default(), GridBody(x=0, z=0, seed=1))
        universe.add_bot(bot, x=0, z=0)
        universe.add_predator(0, -3)

        universe.execute("start")
        universe.execute("step")

        self.assertGreaterEqual(bot.last_perception.get("goal_priority", 0.0), 0.3)
        self.assertGreaterEqual(bot.last_perception.get("predator_vision", 0.0), 0.3)
        self.assertEqual(bot.last_decision.action.kind, "flee")

    def test_goal_holder_flees_predator_then_returns(self):
        # [ru] Бот удерживает цель, ожидая «выжить N шагов»; при появлении
        #      хищника убегает, а после его исчезновения возвращается.
        # [en] The bot holds the goal while waiting for survive-N-steps; when a
        #      predator appears it flees, and returns once the predator is gone.
        universe = Universe(
            UniverseConfig(
                seed=1,
                max_steps=40,
                goal=(0, 0),
                success_criteria={"reach_goal": True, "survive_steps": 10},
            )
        )
        bot = Bot(BotGenome.default(), GridBody(x=0, z=0, seed=1))
        universe.add_bot(bot, x=0, z=0)
        universe.execute("start")
        universe.execute("step")

        self.assertTrue(universe._goal_reached)
        self.assertEqual(bot.last_decision.action.kind, "approach")
        self.assertEqual((universe._bot_x(bot), universe._bot_z(bot)), (0.0, 0.0))

        predator = universe.add_predator(0, -3)
        universe.execute("step")
        self.assertEqual(bot.last_decision.action.kind, "flee")
        self.assertNotEqual((universe._bot_x(bot), universe._bot_z(bot)), (0.0, 0.0))

        universe.objects.remove(predator)
        predator.active = False
        # [ru] Сигналы органов чувств обновляются после хода, поэтому один шаг
        #      бот ещё может видеть хищника по инерции; затем возвращается.
        # [en] Senses are refreshed after a step, so the bot may still "see" the
        #      predator for one more step; then it returns to the goal.
        universe.execute("step")
        universe.execute("step")
        self.assertEqual(bot.last_decision.action.kind, "approach")

    def test_all_tasks_and_health_finish_successfully(self):
        def collect(bot, world):
            bot.body.food_collected += 1
            bot.body.fruits += 1

        universe = Universe(
            UniverseConfig(
                seed=1,
                max_steps=50,
                goal=(0, 0),
                success_criteria={
                    "min_food_collected": 1,
                    "min_health": 1.0,
                    "reach_goal": True,
                },
            )
        )
        universe.add_bot(DummyBot(x=0, z=0, health=100.0, on_step=collect))
        universe.execute("start")
        result = universe.execute("step")

        self.assertEqual(result["state"], "finished")
        self.assertTrue(result["success"])
        self.assertEqual(result["finish_reason"], "criteria_met")

    def test_collect_all_food_counts_prey(self):
        universe = Universe(
            UniverseConfig(
                seed=1,
                max_steps=5,
                success_criteria={"collect_all_food": True},
            )
        )
        universe.add_bot(DummyBot())
        prey = universe.add_prey(0, 4)
        universe.execute("start")
        universe.objects.remove(prey)
        prey.active = False

        result = universe.execute("step")
        self.assertEqual(result["state"], "finished")
        self.assertTrue(result["success"])
        self.assertEqual(result["finish_reason"], "criteria_met")


class UniverseCommandTests(unittest.TestCase):
    def test_state_machine_start_pause_resume_stop_restart(self):
        universe = Universe(UniverseConfig(seed=1, max_steps=10))
        bot = DummyBot()
        universe.add_bot(bot)

        self.assertEqual(universe.state, "idle")
        self.assertEqual(universe.execute("start")["state"], "running")
        self.assertEqual(universe.execute("pause")["state"], "paused")
        self.assertTrue(universe.execute("step")["ok"])
        self.assertEqual(universe.execute("resume")["state"], "running")
        universe.execute("step", steps=2)
        self.assertEqual(universe.step_index, 3)

        self.assertEqual(universe.execute("stop")["state"], "stopped")
        self.assertFalse(universe.execute("step")["ok"])
        self.assertEqual(universe.execute("restart")["state"], "running")
        self.assertEqual(universe.step_index, 0)

    def test_camera_select_and_focus_commands(self):
        universe = Universe(UniverseConfig(seed=1))
        food = universe.add_food(2, -3)

        view = universe.execute("rotate", delta=15)["view"]
        self.assertEqual(view["yaw"], 60.0)
        view = universe.execute("rotate", yaw=-10, pitch=120)["view"]
        self.assertEqual(view["yaw"], 350.0)
        self.assertEqual(view["pitch"], 89.0)

        self.assertAlmostEqual(universe.execute("zoom", direction="in")["view"]["zoom"], 1.25)
        self.assertAlmostEqual(universe.execute("zoom", factor=100)["view"]["zoom"], 10.0)
        self.assertAlmostEqual(universe.execute("zoom", value=0.01)["view"]["zoom"], 0.1)

        selected = universe.execute("select", object_id=food.object_id)
        self.assertEqual(selected["selected"], food.object_id)
        focused = universe.execute("focus", object_id=food.object_id)
        self.assertEqual(focused["view"]["pan_x"], 2.0)
        self.assertEqual(focused["view"]["pan_z"], -3.0)
        self.assertEqual(focused["view"]["selected_type"], "object")

        universe.execute("pan", dx=-1, dz=1)
        self.assertEqual(universe.view.pan_x, -1.0)
        self.assertEqual(universe.view.pan_z, 1.0)

    def test_logs_are_scoped_to_world_bot_and_object(self):
        universe = Universe(UniverseConfig(seed=1))
        bot = DummyBot()
        universe.add_bot(bot)
        food = universe.add_food(0, 1)
        universe.notify_bot(bot, "smell", {"value": 1.0})
        universe.execute("start")

        all_logs = universe.execute("logs", limit=50)["entries"]
        self.assertTrue(all_logs)
        self.assertTrue(any(e["event"] == "bot_added" for e in all_logs))
        self.assertTrue(universe.world_logs())
        self.assertTrue(universe.bot_logs(bot.bot_id))
        self.assertTrue(
            any(e["event"] == "spawned" for e in universe.object_logs(food.object_id))
        )
        self.assertEqual(
            universe.execute("bot_logs", bot_id=bot.bot_id)["entries"],
            universe.bot_logs(bot.bot_id),
        )

    def test_snapshot_is_serializable_and_contains_metrics(self):
        universe = Universe(UniverseConfig(seed=1, scenario="smoke"))
        universe.add_food(0, 1)
        universe.add_bot(DummyBot(), x=0, z=0)
        snapshot = universe.execute("snapshot")["snapshot"]

        self.assertEqual(snapshot["state"], "idle")
        self.assertEqual(snapshot["metrics"]["scenario"], "smoke")
        self.assertEqual(snapshot["metrics"]["bots"], 1)
        self.assertEqual(snapshot["objects"][0]["kind"], "food")
        self.assertEqual(snapshot["bots"][0]["bot_id"], "bot-1")
        self.assertIn("logs", snapshot)

    def test_unknown_command_and_bad_arguments_return_errors(self):
        universe = Universe(UniverseConfig(seed=1))
        self.assertFalse(universe.execute("does_not_exist")["ok"])
        self.assertFalse(universe.execute("rotate", unknown_argument=1)["ok"])


class UniverseLogicTests(unittest.TestCase):
    def test_fire_burns_forever_by_default(self):
        universe = Universe(UniverseConfig(seed=1, max_steps=40))
        fire = universe.add_fire(5, 5, metadata={"fuel": 1.0})
        universe.execute("start")
        for _ in range(30):
            universe.execute("step")
        self.assertTrue(fire.active)
        self.assertEqual(fire.metadata["fuel"], 1.0)
        self.assertGreater(fire.temperature, 0.0)

    def test_fire_decays_damages_and_extinguishes(self):
        universe = Universe(
            UniverseConfig(
                seed=1,
                max_steps=20,
                fire_decay=0.5,
                fire_damage=20.0,
            )
        )
        bot = DummyBot(health=100.0)
        universe.add_bot(bot, x=0, z=0)
        fire = universe.add_fire(0, 0, radius=1.5, metadata={"fuel": 1.0})
        universe.execute("start")

        universe.execute("step")
        self.assertEqual(fire.metadata["fuel"], 0.5)
        self.assertLess(bot.health, 100.0)
        health_after_first = bot.health

        universe.execute("step")
        self.assertFalse(fire.active)
        self.assertEqual(bot.health, health_after_first)
        self.assertTrue(
            any(e["event"] == "extinguished" for e in universe.object_logs(fire.object_id))
        )
        self.assertTrue(
            any(e["event"] == "burned_bot" for e in universe.object_logs(fire.object_id))
        )

    def test_predator_chases_and_attacks_nearest_bot(self):
        universe = Universe(
            UniverseConfig(seed=1, max_steps=30, predator_damage=10.0)
        )
        bot = DummyBot(health=100.0)
        universe.add_bot(bot, x=0, z=0)
        predator = universe.add_predator(0, 3)
        universe.execute("start")

        for _ in range(6):
            universe.execute("step")

        self.assertLessEqual(predator.z, 1)
        self.assertLess(bot.health, 100.0)
        self.assertTrue(
            any(e["event"] == "attacked_bot"
                for e in universe.object_logs(predator.object_id))
        )

    def test_prey_flees_from_nearby_bot(self):
        universe = Universe(UniverseConfig(seed=3, max_steps=20))
        bot = DummyBot(health=100.0)
        universe.add_bot(bot, x=1, z=0)
        prey = universe.add_prey(0, 0)
        universe.execute("start")
        universe.execute("step")

        self.assertLess(prey.x, 0.0)
        self.assertLess(prey.z, 1.0)

    def test_scenario_finishes_on_max_steps(self):
        universe = Universe(UniverseConfig(seed=1, max_steps=2))
        universe.add_bot(DummyBot())
        universe.execute("start")
        result = universe.execute("run", steps=10)

        self.assertEqual(result["state"], "finished")
        self.assertFalse(result["success"])
        self.assertEqual(result["finish_reason"], "max_steps")
        self.assertEqual(result["step"], 2)

    def test_scenario_finishes_when_food_criterion_is_met(self):
        def collect(bot, world):
            bot.body.food_collected += 1

        universe = Universe(
            UniverseConfig(
                seed=1,
                max_steps=10,
                success_criteria={"min_food_collected": 2},
            )
        )
        universe.add_bot(DummyBot(on_step=collect))
        universe.execute("start")

        self.assertFalse(universe.execute("step")["state"] == "finished")
        result = universe.execute("step")
        self.assertEqual(result["state"], "finished")
        self.assertTrue(result["success"])
        self.assertEqual(result["finish_reason"], "criteria_met")

    def test_scenario_finishes_when_all_bots_are_dead(self):
        universe = Universe(UniverseConfig(seed=1, max_steps=10))
        bot = DummyBot(health=100.0)
        universe.add_bot(bot)
        universe.execute("start")
        bot.health = 0

        result = universe.execute("step")
        self.assertEqual(result["state"], "finished")
        self.assertFalse(result["success"])
        self.assertEqual(result["finish_reason"], "all_bots_dead")

    def test_reach_goal_is_latched_after_visit(self):
        # [ru] Бот заходит в цель раньше, чем выполняет остальные задачи,
        #      и уходит. Достижение цели должно остаться засчитанным.
        # [en] The bot enters the goal before completing the other tasks and
        #      leaves. The goal visit must stay credited.
        def controller(bot, world):
            if bot.step_index == 1:
                bot.x, bot.z = 0.0, 1.0
            elif bot.step_index == 2:
                bot.x, bot.z = 0.0, 0.0
                bot.body.food_collected += 1
            elif bot.step_index == 3:
                bot.body.food_collected += 1

        universe = Universe(
            UniverseConfig(
                seed=1,
                max_steps=10,
                goal=(0, 1),
                success_criteria={
                    "reach_goal": True,
                    "min_food_collected": 2,
                },
            )
        )
        universe.add_bot(DummyBot(on_step=controller), x=0, z=0)
        universe.execute("start")

        universe.execute("step")  # заходит в цель, еды пока мало
        self.assertNotEqual(universe.state, "finished")
        universe.execute("step")  # уходит с цели, еда 1
        self.assertNotEqual(universe.state, "finished")
        result = universe.execute("step")  # еда 2 вне цели: защёлка держит
        self.assertEqual(result["state"], "finished")
        self.assertTrue(result["success"])
        self.assertEqual(result["finish_reason"], "criteria_met")

    def test_scenario_reach_goal(self):
        universe = Universe(
            UniverseConfig(
                seed=1,
                max_steps=10,
                goal=(0, 0),
                success_criteria={"reach_goal": True},
            )
        )
        universe.add_bot(DummyBot(x=0, z=0))
        universe.execute("start")
        result = universe.execute("step")

        self.assertEqual(result["state"], "finished")
        self.assertTrue(result["success"])
        self.assertEqual(result["finish_reason"], "criteria_met")

    def test_restart_restores_objects_and_bot_runtime(self):
        universe = Universe(UniverseConfig(seed=1, max_steps=10))
        food = universe.add_food(0, 1)
        bot = DummyBot(health=100.0)
        universe.add_bot(bot, x=0, z=0)
        universe.execute("start")
        universe.execute("step")
        bot.health = 40
        bot.x = 5

        result = universe.execute("restart")
        self.assertEqual(result["state"], "running")
        self.assertEqual(universe.step_index, 0)
        self.assertEqual(bot.health, 100.0)
        self.assertEqual((bot.x, bot.z), (0.0, 0.0))
        self.assertEqual(
            [obj.object_id for obj in universe.objects],
            [food.object_id],
        )

    def test_reset_returns_to_construction_state_and_clears_bots(self):
        universe = Universe(
            UniverseConfig(seed=1),
            objects=[{"kind": "food", "x": 0, "z": 1}],
        )
        universe.add_bot(DummyBot())
        universe.set_terrain(0, 0, "water")

        result = universe.execute("reset")
        self.assertEqual(result["state"], "idle")
        self.assertEqual(universe.bots, [])
        self.assertEqual(len(universe.objects), 1)
        self.assertEqual(universe.terrain_at(0, 0), "plain")


class UniverseTaskCriteriaTests(unittest.TestCase):
    def test_collect_all_food_criterion(self):
        def eat_one(bot, world):
            for obj in world.objects:
                if obj.active and obj.kind == "food":
                    world.remove_object(obj)
                    return

        universe = Universe(
            UniverseConfig(
                seed=2,
                max_steps=10,
                success_criteria={"collect_all_food": True},
            )
        )
        universe.add_bot(DummyBot(on_step=eat_one))
        universe.add_food(1, 0)
        universe.add_food(0, 2)
        universe.execute("start")

        result = universe.execute("step")
        self.assertNotEqual(result["state"], "finished")
        result = universe.execute("step")
        self.assertEqual(result["state"], "finished")
        self.assertTrue(result["success"])
        self.assertEqual(result["finish_reason"], "criteria_met")
        metrics = universe.metrics()
        self.assertEqual(metrics["initial_food"], 2)
        self.assertEqual(metrics["food"], 0)

    def test_collect_all_food_is_impossible_without_initial_food(self):
        universe = Universe(
            UniverseConfig(
                seed=2,
                max_steps=2,
                success_criteria={"collect_all_food": True},
            )
        )
        universe.add_bot(DummyBot())
        universe.execute("start")
        result = universe.execute("run", steps=5)
        self.assertEqual(result["finish_reason"], "max_steps")
        self.assertFalse(result["success"])

    def test_min_prey_caught_criterion_and_restart_reset(self):
        def chase(bot, world):
            prey = next(
                (obj for obj in world.objects if obj.active and obj.kind == "prey"),
                None,
            )
            if prey is None:
                return
            if prey.x > bot.x:
                bot.x = bot.x + 1.0
            elif prey.x < bot.x:
                bot.x = bot.x - 1.0
            if prey.z > bot.z:
                bot.z = bot.z + 1.0
            elif prey.z < bot.z:
                bot.z = bot.z - 1.0

        universe = Universe(
            UniverseConfig(
                seed=4,
                max_steps=40,
                prey_flee_range=0.0,
                success_criteria={"min_prey_caught": 1},
            )
        )
        universe.add_bot(DummyBot(on_step=chase), x=0, z=0)
        universe.add_prey(4, 1)
        universe.execute("start")

        result = universe.execute("run", steps=40)
        self.assertEqual(result["state"], "finished")
        self.assertTrue(result["success"])
        self.assertEqual(result["finish_reason"], "criteria_met")
        self.assertEqual(universe.metrics()["prey_caught"], 1)

        universe.execute("restart")
        self.assertEqual(universe.metrics()["prey_caught"], 0)
        self.assertEqual(universe.metrics()["explored_percent"], 0.0)

    def test_min_health_criterion_succeeds_and_fails(self):
        universe = Universe(
            UniverseConfig(
                seed=1,
                max_steps=5,
                success_criteria={"min_health": 80.0},
            )
        )
        universe.add_bot(DummyBot(health=95.0))
        universe.execute("start")
        result = universe.execute("step")
        self.assertEqual(result["finish_reason"], "criteria_met")
        self.assertTrue(result["success"])

        burning = Universe(
            UniverseConfig(
                seed=1,
                max_steps=2,
                fire_decay=0.0,
                fire_damage=25.0,
                success_criteria={"min_health": 80.0},
            )
        )
        bot = DummyBot(health=100.0)
        burning.add_bot(bot, x=0, z=0)
        burning.add_fire(0, 0, radius=1.5, metadata={"fuel": 10.0})
        burning.execute("start")
        result = burning.execute("run", steps=5)
        self.assertEqual(result["finish_reason"], "max_steps")
        self.assertFalse(result["success"])
        self.assertLess(bot.health, 80.0)

    def test_escape_predator_criterion(self):
        # [ru] Хищник далеко (вне 5 клеток) и не подходит вплотную — задача
        #      «убежать от хищника» выполнена.
        # [en] The predator is far (beyond 5 cells) and never gets adjacent —
        #      the "escape the predator" task is done.
        universe = Universe(
            UniverseConfig(
                seed=1,
                max_steps=6,
                predator_damage=10.0,
                success_criteria={"escape_predator": True, "survive_steps": 3},
            )
        )
        universe.add_bot(DummyBot(health=100.0), x=0, z=0)
        universe.add_predator(0, 8)
        universe.execute("start")

        result = universe.execute("run", steps=6)
        self.assertEqual(result["finish_reason"], "criteria_met")
        self.assertTrue(result["success"])
        self.assertFalse(universe.metrics()["predator_adjacent"])
        self.assertEqual(universe.metrics()["initial_predators"], 1)

        # [ru] Хищник успел встать в соседнюю клетку — задача провалена
        #      (нарушение защёлкивается на весь прогон).
        # [en] The predator managed to reach an adjacent cell — the task fails
        #      (the violation is latched for the whole run).
        close = Universe(
            UniverseConfig(
                seed=1,
                max_steps=4,
                predator_damage=10.0,
                success_criteria={"escape_predator": True, "survive_steps": 3},
            )
        )
        bot = DummyBot(health=100.0)
        close.add_bot(bot, x=0, z=0)
        close.add_predator(0, 2)
        close.execute("start")
        result = close.execute("run", steps=6)
        self.assertFalse(result["success"])
        self.assertTrue(close.metrics()["predator_adjacent"])

    def test_predator_detects_bot_only_within_sight_range(self):
        class _NoWanderRng:
            """[ru] Отключает случайное блуждание: random() всегда велик."""
            """[en] Disables random wandering: random() is always large."""

            def random(self) -> float:
                return 0.99

            def shuffle(self, seq) -> None:
                return None

            def choice(self, seq):
                return seq[0]

        # [ru] В пределах 5 клеток хищник идёт к боту.
        # [en] Within 5 cells the predator moves towards the bot.
        near = Universe(UniverseConfig(seed=1, max_steps=10))
        near.rng = _NoWanderRng()
        near.add_bot(DummyBot(health=100.0), x=0, z=0)
        p_near = near.add_predator(0, 4)
        near.execute("start")
        near.execute("step")
        self.assertEqual((p_near.x, p_near.z), (0.0, 3.0))

        # [ru] Дальше 5 клеток хищник «не видит» бота и не преследует его.
        # [en] Beyond 5 cells the predator "sees" nothing and does not chase.
        far = Universe(UniverseConfig(seed=1, max_steps=10))
        far.rng = _NoWanderRng()
        far.add_bot(DummyBot(health=100.0), x=0, z=0)
        p_far = far.add_predator(0, 6)
        far.execute("start")
        far.execute("step")
        self.assertEqual((p_far.x, p_far.z), (0.0, 6.0))

    def test_min_explored_percent_criterion(self):
        path = [(1, 0), (2, 0), (2, 1), (2, 2), (1, 2)]

        def walk(bot, world, _counter=[0]):
            _counter[0] += 1
            if _counter[0] <= len(path):
                bot.x, bot.z = float(path[_counter[0] - 1][0]), float(path[_counter[0] - 1][1])

        universe = Universe(
            UniverseConfig(
                seed=1,
                width=4,
                height=4,
                max_steps=10,
                success_criteria={"min_explored_percent": 30.0},
            )
        )
        universe.add_bot(DummyBot(on_step=walk), x=0, z=0)
        universe.execute("start")

        result = universe.execute("run", steps=10)
        self.assertEqual(result["finish_reason"], "criteria_met")
        self.assertTrue(result["success"])
        self.assertGreaterEqual(universe.metrics()["explored_percent"], 30.0)


class SensationBroadcastTests(unittest.TestCase):
    def test_universe_broadcasts_smell_voice_and_image(self):
        universe = Universe(UniverseConfig(seed=1))
        universe.set_terrain(0, 1, "grass")
        universe.set_terrain(0, 2, "grass")
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        universe.add_bot(bot)
        food = universe.add_food(0, 1)
        wolf = universe.add_predator(0, 2)

        self.assertTrue(universe.execute("start")["ok"])
        perception = bot.body.sense(universe)
        external = perception["external_signals"]

        self.assertIn("smell", external)
        self.assertIn("sound", external)
        self.assertIn("vision", external)
        self.assertEqual(perception["food_smell"], 1.0)
        self.assertIn("wolf_howl", perception["voices"])
        self.assertIn("wolf", perception["images"])
        self.assertIsInstance(perception["image"], str)
        self.assertEqual(perception["context"]["sound_position"], (0.0, 2.0))
        vision_items = external["vision"]["payload"]["items"]
        self.assertTrue(any(item.get("image") == "wolf" for item in vision_items))
        self.assertIsNotNone(food)
        self.assertIsNotNone(wolf)

    def test_clap_makes_bot_flee_opposite_direction(self):
        universe = Universe(UniverseConfig(seed=1))
        universe.set_terrain(0, 2, "grass")
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        universe.add_bot(bot)
        universe.clap(0, 2, loudness=1.0)

        universe.execute("start")
        universe.execute("step")

        self.assertEqual(bot.last_decision.action.kind, "flee")
        self.assertLessEqual(bot.z, -2.0)
        self.assertGreaterEqual(bot.last_perception.get("loud_sound", 0.0), 0.35)

    def test_predator_in_vision_triggers_two_cell_flee(self):
        universe = Universe(UniverseConfig(seed=1))
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1, health=100))
        universe.add_bot(bot, x=0, z=0)
        universe.add_predator(0, 5)

        universe.execute("start")
        universe.execute("step")

        self.assertGreaterEqual(bot.last_perception.get("predator_vision", 0.0), 0.3)
        self.assertEqual(bot.last_decision.action.kind, "flee")
        # [ru] Бег уводит на две клетки от хищника.
        # [en] The run carries the bot two cells away from the predator.
        self.assertLessEqual(bot.z, -2.0)

    def test_contact_with_predator_triggers_touch_hit_and_retreat(self):
        universe = Universe(UniverseConfig(seed=1))
        universe.set_terrain(0, 1, "grass")
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1, health=100))
        universe.add_bot(bot)
        universe.add_predator(0, 1)

        universe.execute("start")
        universe.execute("step")

        self.assertLess(bot.health, 100.0)
        self.assertIn(bot.last_decision.action.kind, ("retreat", "flee"))
        self.assertLess(bot.z, 0.0)

    def test_contact_with_fire_triggers_touch_heat_and_retreat(self):
        universe = Universe(UniverseConfig(seed=1))
        universe.set_terrain(0, 1, "grass")
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1, health=100))
        universe.add_bot(bot)
        universe.add_fire(0, 1)

        universe.execute("start")
        universe.execute("step")

        self.assertLess(bot.health, 100.0)
        self.assertEqual(bot.last_decision.action.kind, "retreat")
        self.assertGreaterEqual(bot.last_perception.get("touch_heat", 0.0), 0.3)
        self.assertLess(bot.z, 0.0)

    def test_wounded_bot_with_food_eats_and_heals(self):
        # [ru] Раненый бот с едой в инвентаре съедает единицу и восстанавливает
        #      10% максимального здоровья; метрика food_eaten растёт.
        # [en] A wounded bot with food in its inventory eats a unit and restores
        #      10% of max health; the food_eaten metric grows.
        universe = Universe(UniverseConfig(seed=1))
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1, health=50))
        bot.body.food_reserve = 2
        bot.body.fruits = 2
        universe.add_bot(bot, x=0, z=0)

        universe.execute("start")
        universe.execute("step")

        self.assertEqual(bot.last_decision.action.kind, "eat")
        self.assertAlmostEqual(bot.health, 60.0)
        self.assertEqual(bot.food_eaten, 1)
        self.assertEqual(universe.metrics()["food_eaten"], 1)

    def test_emit_sound_and_clap_commands_create_audible_objects(self):
        universe = Universe(UniverseConfig(seed=1))
        clap = universe.execute("clap", x=1, z=1)
        self.assertTrue(clap["ok"])
        self.assertEqual(clap["object"]["kind"], "clap")
        self.assertEqual(clap["object"]["sound"], "loud_clap")
        self.assertEqual(clap["object"]["loudness"], 1.0)

        whistle = universe.execute("emit_sound", x=2, z=2, sound="whistle", loudness=0.7)
        self.assertTrue(whistle["ok"])
        self.assertEqual(whistle["object"]["sound"], "whistle")
        self.assertEqual(whistle["object"]["loudness"], 0.7)


class ShelterAndKinTests(unittest.TestCase):
    def test_shelter_passable_for_player_and_protects_from_predator(self):
        universe = Universe(UniverseConfig(seed=1, max_steps=10, predator_damage=10.0))
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        universe.add_bot(bot, x=0, z=0)
        universe.add_shelter(0, 1)
        predator = universe.add_predator(0, 3)

        result = Executor().execute(Decision(Action("move_forward")), None, bot.body)

        self.assertTrue(result.success)
        self.assertEqual((universe._bot_x(bot), universe._bot_z(bot)), (0.0, 1.0))
        self.assertTrue(universe._bot_sheltered(bot))

        bot.body.health = 50.0
        dealt = universe._damage_bot(bot, 10.0, source=predator, cause="predator")
        self.assertEqual(dealt, 0.0)
        self.assertEqual(bot.body.health, 50.0)

    def test_predator_cannot_enter_shelter(self):
        universe = Universe(UniverseConfig(seed=1, max_steps=10))
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        universe.add_bot(bot, x=5, z=5)
        shelter = universe.add_shelter(0, 0)
        predator = universe.add_predator(0, 3)
        # [ru] Хищник не может занять клетку укрытия.
        # [en] The predator cannot occupy the shelter cell.
        moved = universe._move_object_toward(predator, 0, 0)
        self.assertTrue(moved)
        self.assertNotEqual((predator.x, predator.z), (0.0, 0.0))
        self.assertIsNotNone(shelter)

    def test_shelter_heals_without_inventory(self):
        universe = Universe(UniverseConfig(seed=1, max_steps=10))
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        universe.add_bot(bot, x=0, z=0)
        universe.add_shelter(0, 0)
        bot.body.sense(universe)
        bot.body.health = 30.0
        bot.body.food_reserve = 0
        bot.body.fruits = 0

        self.assertTrue(bot.body._in_shelter())
        result = Executor().execute(Decision(Action("eat")), None, bot.body)

        self.assertTrue(result.success)
        self.assertTrue(result.effects.get("in_shelter"))
        self.assertEqual(bot.body.health, 100.0)
        self.assertEqual(bot.body.food_reserve, 0)

    def test_kin_is_weaker_and_excluded_from_criteria(self):
        universe = Universe(
            UniverseConfig(seed=1, max_steps=10, success_criteria={"min_alive": 1})
        )
        player = Bot(BotGenome.default(), GridBody(0, 0, seed=1))
        universe.add_bot(player, x=0, z=0)
        kin = universe.add_kin(Bot.spawn_kin(), x=3, z=3)

        self.assertEqual(kin.role, "kin")
        self.assertEqual(universe._bot_role(kin), "kin")
        self.assertLess(kin.max_hp, player.max_hp)
        self.assertEqual(universe.metrics()["players"], 1)
        self.assertEqual(universe.metrics()["kin"], 1)

        # [ru] Гибель соплеменника не проваливает задачи игрока.
        # [en] A kinsman's death does not fail the player's tasks.
        kin.body.health = 0.0
        kin.body.alive = False
        self.assertTrue(universe._criteria_met({"min_alive": 1}))
        self.assertFalse(universe._criteria_met({"min_alive": 2}))


class MapMemoryTests(unittest.TestCase):
    def test_body_records_map_memory_and_exposes_known_cells(self):
        universe = Universe(UniverseConfig(seed=1, width=10, height=10))
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        universe.add_bot(bot, x=0, z=0)
        universe.add_food(0, 2)
        universe.add_predator(2, 0)

        universe.execute("start")
        universe.execute("step")

        self.assertGreaterEqual(bot.last_perception.get("known_cells", 0.0), 2.0)
        self.assertEqual(bot.body.map_memory.nearest("food", 0, 0)[:2], (0, 2))
        self.assertEqual(len(bot.body.map_memory.known_predators()), 1)


class CommunicationTests(unittest.TestCase):
    def test_bots_greet_when_they_come_close(self):
        universe = Universe(UniverseConfig(seed=1, max_steps=10))
        player = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        universe.add_bot(player, x=0, z=0)
        kin = universe.add_kin(Bot.spawn_kin(), x=2, z=0)

        universe.execute("start")
        universe.execute("step")
        self.assertGreaterEqual(universe.metrics()["greetings"], 1)

        universe.execute("step")
        self.assertEqual(kin.last_perception.get("greeting"), 1.0)
        self.assertIsNotNone(kin.last_perception["context"].get("greeting_appearance"))

    def test_share_food_moves_inventory_between_bots(self):
        universe = Universe(UniverseConfig(seed=1, max_steps=10))
        donor = Bot(BotGenome.default(), GridBody(0, 0, seed=1))
        universe.add_bot(donor, x=0, z=0)
        recipient = universe.add_kin(Bot.spawn_kin(), x=1, z=0)
        donor.body.food_reserve = 2
        donor.body.fruits = 2
        recipient.body.food_reserve = 0
        recipient.body.fruits = 0

        universe._apply_social_action(donor, "share_food")

        self.assertEqual(donor.body.food_reserve, 1)
        self.assertEqual(recipient.body.food_reserve, 1)
        self.assertGreaterEqual(universe.metrics()["food_shared"], 1)

    def test_share_knowledge_merges_map_memory(self):
        universe = Universe(UniverseConfig(seed=1, max_steps=10))
        donor = Bot(BotGenome.default(), GridBody(0, 0, seed=1))
        universe.add_bot(donor, x=0, z=0)
        recipient = universe.add_kin(Bot.spawn_kin(), x=1, z=0)
        donor.body.map_memory.record_object(0, 2, "food", 1)
        donor.body.map_memory.set_terrain(0, 2, "forest", 1)
        recipient.body.map_memory = MapMemory()

        universe._apply_social_action(donor, "share_knowledge")

        self.assertEqual(recipient.body.map_memory.nearest("food", 0, 0)[:2], (0, 2))
        self.assertEqual(recipient.body.map_memory.cells[(0, 2)].terrain, "forest")
        self.assertGreaterEqual(universe.metrics()["knowledge_shared"], 1)


class InstinctSignalTests(unittest.TestCase):
    def test_fire_broadcasts_burn_smell_and_crackling(self):
        universe = Universe(UniverseConfig(seed=1, max_steps=5))
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        universe.add_bot(bot, x=0, z=0)
        universe.add_fire(0, 1)

        universe._broadcast_sensations()
        perception = bot.body.sense(universe)

        self.assertGreaterEqual(perception.get("burn_smell", 0.0), 0.3)
        self.assertGreaterEqual(perception.get("crackling", 0.0), 0.3)


if __name__ == "__main__":
    unittest.main()
