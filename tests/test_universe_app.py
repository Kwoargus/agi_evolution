# tests/test_universe_app.py
"""
[ru] Тесты адаптера pygame: хранилища сценариев/ботов и безоконный прогон UI.
[en] Tests for the pygame adapter: scenario/bot stores and a headless UI run.

The module forces SDL's dummy video driver before importing pygame, so no real
window is opened in CI. The application still exercises real widgets, layout and
engine commands.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from typing import Optional

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

from agi_evolution.applications.evolution.emotion_evolution import (  # noqa: E402
    EmotionEvolutionConfig,
    train_and_attach,
)
from agi_evolution.applications.simulation.bot_store import BotStore  # noqa: E402
from agi_evolution.applications.simulation.scenario_runtime import build_universe  # noqa: E402
from agi_evolution.applications.simulation.scenario_store import (  # noqa: E402
    ScenarioStore,
    default_definition,
    definition_from_landscape,
)
from agi_evolution.applications.simulation.universe_app import TASK_PRESETS, UniverseApp  # noqa: E402
from agi_evolution.domain.entities.genome import BotGenome  # noqa: E402
from agi_evolution.environment import Landscape, make_object  # noqa: E402
from agi_evolution.knowledge.emotions.graphrag import build_seed_emotion_graph  # noqa: E402
from agi_evolution.runtime.agent import Bot  # noqa: E402
from agi_evolution.runtime.embodiment import GridBody  # noqa: E402


_EMOTION_TRAINING: Optional[dict] = None


def _trained_emotion_genome() -> BotGenome:
    """[ru] Обучить предиктор эмоций один раз для всех UI-тестов."""
    """[en] Train the emotion predictor once and reuse it across UI tests."""
    global _EMOTION_TRAINING
    if _EMOTION_TRAINING is None:
        _EMOTION_TRAINING = train_and_attach(
            graph=build_seed_emotion_graph(),
            config=EmotionEvolutionConfig(generations=30, population_size=16),
        )
    return BotGenome.from_dict(_EMOTION_TRAINING["genome"].to_dict())


class ScenarioStoreTests(unittest.TestCase):
    def test_roundtrip_save_load_list_delete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = ScenarioStore(Path(tmp))
            landscape = Landscape.default(12, 10)
            landscape.set_terrain(-3, 2, "forest")
            objects = [
                make_object("food", x=1, z=1).to_dict(),
                make_object("predator", x=4, z=-2).to_dict(),
            ]
            definition = definition_from_landscape(
                landscape,
                objects,
                name="Лесная задача",
                mode="test",
                task="собрать еду",
                max_steps=64,
                success_criteria={"min_food_collected": 2},
                bot_start={"x": 0.0, "z": 0.0, "heading": 1},
                goal=[5.0, -4.0],
                seed=7,
                kinsmen=[{"x": 1.0, "z": 0.0, "health": 15.0, "food_reserve": 0}],
            )
            saved = store.save(definition)
            self.assertEqual(saved["name"], "Лесная задача")
            self.assertEqual(saved["mode"], "test")

            summaries = store.list()
            self.assertEqual(len(summaries), 1)
            self.assertEqual(summaries[0]["objects"], 2)
            self.assertEqual(summaries[0]["landscape"], (12, 10))

            loaded = store.load(saved["scenario_id"])
            self.assertEqual(loaded["task"], "собрать еду")
            self.assertEqual(loaded["goal"], [5.0, -4.0])
            self.assertEqual(loaded["bot_start"]["heading"], 1)
            self.assertEqual(loaded["landscape"]["width"], 12)
            self.assertEqual(loaded["kinsmen"][0]["health"], 15.0)
            self.assertTrue(store.delete(saved["scenario_id"]))
            self.assertEqual(store.list(), [])

    def test_normalize_rejects_wrong_mode_and_goal_shape(self) -> None:
        data = default_definition(mode="nonsense")
        data["goal"] = {"x": 3, "z": 4}
        data["max_steps"] = 0
        store = ScenarioStore(Path(tempfile.mkdtemp()))
        normalized = store.save(data)
        self.assertEqual(normalized["mode"], "training")
        self.assertEqual(normalized["goal"], [3.0, 4.0])
        self.assertGreaterEqual(normalized["max_steps"], 1)


class BotStoreTests(unittest.TestCase):
    def test_create_save_load(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = BotStore(Path(tmp))
            bot = store.create_new(seed=11)
            bot.body.food_reserve = 2
            bot.body.food_collected = 3
            bot.step_index = 9
            bot.body.map_memory.mark_visited(1, 2, 5)
            bot.body.map_memory.set_terrain(1, 2, "water", 5)
            bot.body.map_memory.record_object(1, 2, "food", 5)
            store.save(bot)

            summaries = store.list()
            self.assertEqual(len(summaries), 1)
            self.assertEqual(summaries[0]["bot_id"], bot.bot_id)

            loaded = store.load(bot.bot_id)
            self.assertEqual(loaded.bot_id, bot.bot_id)
            self.assertEqual(loaded.full_name, bot.full_name)
            self.assertEqual(loaded.food_reserve, 2)
            self.assertEqual(loaded.body.food_collected, 3)
            self.assertEqual(loaded.step_index, 9)
            self.assertEqual(loaded.body.map_memory.known_cells(), 1)
            self.assertEqual(loaded.body.map_memory.nearest("food", 0, 0)[:2], (1, 2))
            self.assertEqual(loaded.body.map_memory.cells[(1, 2)].terrain, "water")


class ScenarioRuntimeTests(unittest.TestCase):
    def test_build_universe_places_objects_and_bot(self) -> None:
        definition = default_definition(width=10, height=8, mode="demo")
        definition["objects"] = [
            make_object("food", x=-2, z=1).to_dict(),
            make_object("fire", x=3, z=-1).to_dict(),
        ]
        definition["bot_start"] = {"x": 0.0, "z": 0.0, "heading": 2}
        bot = BotStore.create_new(seed=3)
        universe = build_universe(definition, bot)
        self.assertEqual(len(universe.objects), 2)
        self.assertEqual(len(universe.bots), 1)
        self.assertTrue(universe.landscape.is_passable(bot.x, bot.z))
        self.assertLessEqual(abs(bot.x) + abs(bot.z), 4)
        self.assertEqual(bot.body.dir_index, 2)
        self.assertEqual(universe.config.mode, "demo")


class UniverseAppTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.app = UniverseApp()
        self.app.bot_store.directory = self.tmp / "bots"
        self.app.scenario_store.directory = self.tmp / "scenarios"

    def tearDown(self) -> None:
        pygame.quit()
        self._tmp.cleanup()

    def test_widgets_do_not_overlap_buttons(self) -> None:
        for name, widget in self.app.menu_inputs.items():
            for button in self.app._menu_buttons():
                self.assertFalse(
                    widget.rect.colliderect(button.rect),
                    f"menu input {name} overlaps {button.action}",
                )
        self.app.open_constructor(default_definition(mode="training"))
        for name, widget in self.app.constructor_inputs.items():
            for button in self.app._constructor_buttons():
                self.assertFalse(
                    widget.rect.colliderect(button.rect),
                    f"constructor input {name} overlaps {button.action}",
                )

    def _confirm_save_modal(self, name: Optional[str]) -> None:
        """[ru] Подтвердить модальное окно сохранения через Enter (как в цикле событий).
        [en] Confirm the save-name modal via Enter (emulating the event loop path)."""
        app = self.app
        if app.modal.input is not None and name is not None:
            app.modal.input.text = name
        event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode="\r")
        modal_input = app.modal.input
        consumed, item = app.modal.handle_event(event)
        if consumed and item is not None and modal_input is not None:
            item["modal_text"] = modal_input.text
        if item is not None:
            app._modal_selected(item)

    def test_constructor_save_name_modal(self) -> None:
        app = self.app
        app.open_constructor(default_definition(mode="training"))
        app._constructor_action("constructor:save")
        self.assertTrue(app.modal.visible)
        self.assertEqual(app.modal.kind, "scenario_save_name")
        self.assertIsNotNone(app.modal.input)
        self.assertIs(app.focus_input, app.modal.input)
        self.assertEqual(app.modal.input.text, "Новый сценарий")

        self._confirm_save_modal("")
        self.assertEqual(app.scenario_store.list(), [])
        self.assertTrue(app.modal.visible)
        self.assertIn("пустым", app.modal.message)

        self._confirm_save_modal("Лесная охота")
        self.assertFalse(app.modal.visible)
        summaries = app.scenario_store.list()
        self.assertEqual(len(summaries), 1)
        self.assertEqual(summaries[0]["name"], "Лесная охота")
        self.assertEqual(app.constructor_inputs["name"].text, "Лесная охота")
        self.assertIn("сохранён", app._scenario_summary(summaries[0]))
        self.assertIn(summaries[0]["scenario_id"][:8], app._scenario_summary(summaries[0]))

        app._draw()

    def test_constructor_count_fields_place_and_remove_objects(self) -> None:
        app = self.app
        app.open_constructor(default_definition(mode="training"))
        app.constructor_inputs["width"].text = "20"
        app.constructor_inputs["height"].text = "20"
        app._constructor_action("constructor:resize")

        app.constructor_inputs["count_food"].text = "6"
        app.constructor_inputs["count_fire"].text = "2"
        app.constructor_inputs["count_prey"].text = "1"
        app.constructor_inputs["count_predator"].text = "3"
        app._constructor_action("constructor:apply")
        counts: dict = {}
        for obj in app.editor_objects:
            counts[obj["kind"]] = counts.get(obj["kind"], 0) + 1
        self.assertEqual(
            counts,
            {"food": 6, "fire": 2, "prey": 1, "predator": 3},
        )
        self.assertEqual(len(app.definition["objects"]), 12)

        start = app.editor_bot_start
        for obj in app.editor_objects:
            if obj["kind"] in {"fire", "predator"}:
                distance = max(
                    abs(int(round(obj["x"])) - int(round(start["x"]))),
                    abs(int(round(obj["z"])) - int(round(start["z"]))),
                )
                self.assertGreater(distance, 2, f"{obj['kind']} too close to bot start")
            self.assertTrue(app.editor_landscape.is_passable(int(obj["x"]), int(obj["z"])))

        # [ru] Излишек удаляется: уменьшили количество — объектов стало ровно столько.
        # [en] Surplus is removed: lowering a count leaves exactly that many objects.
        app.constructor_inputs["count_food"].text = "2"
        app.constructor_inputs["count_predator"].text = "0"
        app._constructor_action("constructor:apply")
        counts = {}
        for obj in app.editor_objects:
            counts[obj["kind"]] = counts.get(obj["kind"], 0) + 1
        self.assertEqual(counts.get("food"), 2)
        self.assertEqual(counts.get("predator", 0), 0)

    def test_headless_menu_constructor_and_simulation(self) -> None:
        app = self.app
        app._menu_action("mode:demo")
        app._menu_action("bot:new")
        app._menu_action("bot:save")
        self.assertEqual(len(app.bot_store.list()), 1)

        app._menu_action("scenario:new")
        app._draw()
        self.assertEqual(app.screen, "constructor")
        app.constructor_inputs["name"].text = "Проверка"
        app.constructor_inputs["width"].text = "14"
        app.constructor_inputs["height"].text = "12"
        app._constructor_action("constructor:resize")
        app.constructor_inputs["count_food"].text = "4"
        app.constructor_inputs["count_fire"].text = "1"
        app.constructor_inputs["count_prey"].text = "1"
        app.constructor_inputs["count_predator"].text = "0"
        app._constructor_action("constructor:random")
        self.assertGreaterEqual(len(app.editor_objects), 4)
        app._constructor_action("constructor:save")
        self.assertTrue(app.modal.visible)
        self._confirm_save_modal("Проверка")
        self.assertEqual(len(app.scenario_store.list()), 1)
        app._constructor_action("constructor:apply")
        self.assertEqual(app.screen, "menu")
        app._draw()

        app._start_simulation()
        self.assertEqual(app.screen, "simulation")
        self.assertIsNotNone(app.universe)
        for _ in range(3):
            if app.universe.state == "running":
                app.universe.execute("step")
        app.selected_sim_id = app.sim_bot.bot_id
        app.selected_sim_type = "bot"
        for window in app.log_windows.values():
            window.visible = True
        app._sim_action("sim:yaw_left")
        app._sim_action("sim:zoom_in")
        app._draw()
        app._sim_action("sim:restart")
        self.assertEqual(app.universe.step_index, 0)
        app._leave_simulation()
        self.assertEqual(app.screen, "menu")
        app._draw()

    def test_constructor_tasks_modal_toggle_and_criteria(self) -> None:
        app = self.app
        app.open_constructor(default_definition(mode="training"))

        app._constructor_action("constructor:tasks")
        self.assertTrue(app.modal.visible)
        self.assertEqual(app.modal.kind, "constructor_tasks")
        items = app.modal.items
        self.assertEqual(len(items), len(TASK_PRESETS))
        self.assertTrue(all(item["checkbox"] is False for item in items))
        self.assertTrue(all("не отмечено" in item["subtitle"] for item in items))
        app._draw()  # строки с чекбоксами должны отрисовываться без ошибок

        food_item = next(item for item in items if item["task_key"] == "collect_all_food")
        app._modal_selected(food_item)
        self.assertTrue(app.modal.visible)  # окно открылось заново
        self.assertTrue(app.task_states["collect_all_food"])
        explore_item = next(item for item in app.modal.items if item["task_key"] == "explore_map")
        app._modal_selected(explore_item)
        self.assertTrue(app.task_states["explore_map"])

        tasks_button = next(
            button for button in app._constructor_buttons() if button.action == "constructor:tasks"
        )
        self.assertEqual(tasks_button.label, "Задачи (2)")

        # [ru] Отмеченные задачи становятся критериями победы после «Применить».
        # [en] Checked tasks become success criteria after applying.
        app.constructor_inputs["count_food"].text = "3"
        app.modal.close()
        app._constructor_action("constructor:apply")
        criteria = app.definition["success_criteria"]
        self.assertTrue(criteria.get("collect_all_food"))
        self.assertEqual(criteria.get("min_explored_percent"), 80.0)
        summary = app._criteria_summary(criteria)
        self.assertIn("вся еда", summary)
        self.assertIn("карта ≥ 80%", summary)
        self.assertEqual(app._active_task_count(), 2)

        # [ru] Задачи не теряются при перечитывании полей меню.
        # [en] Checked tasks survive reading the menu fields.
        app._read_menu_inputs()
        criteria = app.definition["success_criteria"]
        self.assertTrue(criteria.get("collect_all_food"))
        self.assertTrue(criteria.get("min_explored_percent"))

        # [ru] Снятие отметки убирает критерий, остальной список остаётся.
        # [en] Unchecking removes that criterion; the rest of the list survives.
        app.open_constructor(app.definition)
        self.assertTrue(app.task_states["collect_all_food"])  # восстановлено из критериев
        app._constructor_action("constructor:tasks")
        food_item = next(item for item in app.modal.items if item["task_key"] == "collect_all_food")
        self.assertTrue(food_item["checkbox"])
        app._modal_selected(food_item)
        self.assertFalse(app.task_states["collect_all_food"])
        app.modal.close()
        app._constructor_action("constructor:apply")
        criteria = app.definition["success_criteria"]
        self.assertNotIn("collect_all_food", criteria)
        self.assertTrue(criteria.get("min_explored_percent"))

    def test_reach_goal_task_and_explore_percent_field(self) -> None:
        app = self.app
        app.open_constructor(default_definition(mode="training"))

        app._constructor_action("constructor:tasks")
        goal_item = next(item for item in app.modal.items if item["task_key"] == "reach_goal")
        app._modal_selected(goal_item)
        self.assertTrue(app.task_states["reach_goal"])
        self.assertTrue(app.reach_goal)
        # [ru] Отметка задачи ставит цель в стартовую клетку бота.
        # [en] Marking the task places the goal at the bot start cell.
        self.assertIsNotNone(app.editor_goal)

        explore_item = next(item for item in app.modal.items if item["task_key"] == "explore_map")
        app._modal_selected(explore_item)
        app.constructor_inputs["explore"].text = "35"
        app.modal.close()
        app._constructor_action("constructor:apply")
        criteria = app.definition["success_criteria"]
        self.assertTrue(criteria.get("reach_goal"))
        self.assertEqual(criteria.get("min_explored_percent"), 35.0)
        summary = app._criteria_summary(criteria)
        self.assertIn("достичь цели", summary)
        self.assertIn("карта ≥ 35%", summary)

        app._menu_action("bot:new")
        app._start_simulation()
        self.assertIsNotNone(app.universe)
        lines = app._sim_task_lines()
        texts = [text for text, _done in lines]
        self.assertTrue(any("цель:" in text for text in texts))
        self.assertTrue(any("карта ≥ 35%" in text for text in texts))
        app._leave_simulation()

    def test_explore_task_has_inline_percent_input(self) -> None:
        app = self.app
        app.open_constructor(default_definition(mode="training"))
        app._constructor_action("constructor:tasks")

        # [ru] Задача называется «Обойти карту», а в её строке списка стоит
        #      поле ввода минимального процента.
        # [en] The task is called "Обойти карту" and its list row carries an
        #      inline input for the minimum percent.
        self.assertEqual(app.modal.kind, "constructor_tasks")
        self.assertIs(app.modal.inline_input, app.constructor_inputs["explore"])
        self.assertGreaterEqual(app.modal.inline_index, 0)
        explore_item = app.modal.items[app.modal.inline_index]
        self.assertEqual(explore_item["task_key"], "explore_map")
        self.assertEqual(explore_item["name"], "Обойти карту")
        self.assertIsNotNone(app.modal.inline_rect())

        app._modal_selected(explore_item)
        self.assertTrue(app.task_states["explore_map"])
        app.constructor_inputs["explore"].text = "35"
        app.modal.close()
        app._constructor_action("constructor:apply")
        self.assertEqual(app.definition["success_criteria"].get("min_explored_percent"), 35.0)

    def test_goal_placed_with_tool_enables_reach_goal_task(self) -> None:
        app = self.app
        app.open_constructor(default_definition(mode="training"))

        # [ru] Цель, поставленная инструментом «Цель» на карте, должна
        #      включить задачу «достичь цели» и сохранить её критерий.
        # [en] A goal placed with the map "Цель" tool must turn on the
        #      reach-goal task and keep its criterion.
        app.editor_tool = "goal"
        app._constructor_place(3, 3)
        self.assertEqual(app.editor_goal, [3.0, 3.0])
        self.assertTrue(app.reach_goal)
        self.assertTrue(app.task_states.get("reach_goal"))

        app._constructor_action("constructor:tasks")
        goal_item = next(item for item in app.modal.items if item["task_key"] == "reach_goal")
        self.assertTrue(goal_item["checkbox"])
        app.modal.close()

        app._constructor_action("constructor:apply")
        criteria = app.definition["success_criteria"]
        self.assertTrue(criteria.get("reach_goal"))
        self.assertEqual(app.definition.get("goal"), [3.0, 3.0])

        # [ru] Снятие отметки в списке задач выключает критерий,
        #      даже если цель осталась на карте.
        # [en] Unchecking the task removes the criterion even if the goal
        #      marker is still on the map.
        app.open_constructor(app.definition)
        app._constructor_action("constructor:tasks")
        goal_item = next(item for item in app.modal.items if item["task_key"] == "reach_goal")
        app._modal_selected(goal_item)
        app.modal.close()
        app._constructor_action("constructor:apply")
        self.assertNotIn("reach_goal", app.definition["success_criteria"])

    def test_constructor_tasks_warn_about_impossible_tasks(self) -> None:
        app = self.app
        app.open_constructor(default_definition(mode="training"))  # пустая карта: нет еды и хищника
        app.task_states["collect_all_food"] = True
        app.task_states["escape_predator"] = True
        app._constructor_action("constructor:apply")
        warnings = " ".join(app.constructor_reconcile_warnings)
        self.assertIn("Собрать всю еду", warnings)
        self.assertIn("Убежать от хищника", warnings)

    def test_bot_logs_show_both_bots_and_received_food_with_source_labels(self) -> None:
        app = self.app
        definition = default_definition(
            name="ui-emotion-logs",
            mode="demo",
            width=12,
            height=12,
            relief=False,
        )
        definition.update(
            {
                "task": "жалость и помощь раненому соплеменнику",
                "max_steps": 20,
                "success_criteria": {"min_alive": 1, "survive_steps": 20},
                "bot_start": {"x": 0.0, "z": 0.0, "heading": 0},
                "objects": [
                    {
                        "object_id": "obj-ui-food-1",
                        "kind": "food",
                        "x": 0.0,
                        "z": 1.0,
                        "radius": 0.4,
                        "name": "food",
                        "nutrition": 1.0,
                        "smell": "food",
                    },
                    {
                        "object_id": "obj-ui-food-2",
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
        app.definition = definition
        app.selected_bot_id = None
        app.current_bot = Bot(
            _trained_emotion_genome(),
            GridBody(0, 0, heading=0, seed=7),
            emotion_graph=build_seed_emotion_graph(),
        )
        app._start_simulation()
        self.assertIsNotNone(app.universe)
        for _ in range(4):
            if app.universe.state == "running":
                app.universe.execute("step")

        bot_entries = app._log_entries("bot")
        self.assertTrue(bot_entries)
        labels = {
            entry["source"]: entry.get("source_label")
            for entry in bot_entries
            if entry.get("source_label")
        }
        self.assertTrue(any(str(label).startswith("бот ") for label in labels.values()))
        self.assertTrue(
            any(str(label).startswith("соплеменник ") for label in labels.values())
        )
        received = [
            entry
            for entry in bot_entries
            if entry["event"] == "received_food"
        ]
        self.assertTrue(received, bot_entries)
        self.assertTrue(str(received[0]["source_label"]).startswith("соплеменник "))
        self.assertEqual(received[0]["data"]["health_before"], 15.0)
        self.assertEqual(received[0]["data"]["health_after"], 25.0)
        self.assertEqual(received[0]["data"]["health_gain"], 10.0)
        shared = [
            entry
            for entry in bot_entries
            if entry["event"] == "action"
            and entry["data"].get("action") == "share_food"
        ]
        self.assertTrue(shared, bot_entries)
        self.assertTrue(str(shared[0]["source_label"]).startswith("бот "))
        self.assertIn("health", shared[0]["data"])

        decision_entries = app._log_entries("decision")
        self.assertTrue(decision_entries)
        decision_labels = {
            entry.get("source_label", "") for entry in decision_entries
        }
        self.assertTrue(any(label.startswith("бот ") for label in decision_labels))
        self.assertTrue(
            any(label.startswith("соплеменник ") for label in decision_labels)
        )
        self.assertTrue(
            all("health" in entry["data"] for entry in decision_entries)
        )
        # [ru] Окно лога бота рисует все записи с подписями обоих ботов.
        # [en] Bot log window renders all entries with both bot labels.
        for window in app.log_windows.values():
            window.visible = True
        app._draw()
        bot_lines = [
            line
            for line, _color in app.log_windows["bot"]._lines(
                bot_entries, app.fonts
            )
        ]
        self.assertTrue(any("соплеменник" in line for line in bot_lines))
        self.assertTrue(any("received_food" in line for line in bot_lines))
        app._leave_simulation()

    def test_simulation_panel_shows_task_progress(self) -> None:
        app = self.app
        app.open_constructor(default_definition(mode="training"))
        app.constructor_inputs["count_food"].text = "2"
        app.task_states["collect_all_food"] = True
        app.task_states["explore_map"] = True
        app._constructor_action("constructor:apply")
        app._menu_action("bot:new")
        app._start_simulation()
        self.assertIsNotNone(app.universe)

        lines = app._sim_task_lines()
        texts = [text for text, _done in lines]
        self.assertTrue(any("вся еда" in text for text in texts))
        self.assertTrue(any("карта ≥ 80%" in text for text in texts))
        self.assertTrue(all(isinstance(done, bool) for _text, done in lines))

        for _ in range(3):
            if app.universe.state == "running":
                app.universe.execute("step")
        app._draw()  # блок «Задачи» в правой панели рисуется без ошибок
        app._leave_simulation()


if __name__ == "__main__":
    unittest.main()
