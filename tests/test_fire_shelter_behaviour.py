# tests/test_fire_shelter_behaviour.py
"""
[ru] Поведенческие тесты огневой и укрытийной безопасности бота:
     - тело не входит в клетку внутри зоны ожога (костёр = «невидимая стена»);
     - опасность костра воспринимается по зрению и по памяти карты;
     - рефлекс «отползти от огня» и инстинкт «спрятаться в укрытии»;
     - в укрытии тело не выбегает к хищнику, а здоровье восстанавливается;
     - психика не предлагает бегство, когда тело уже спрятано.
[en] Behaviour tests for the bot's fire and shelter safety:
     - the body never enters a cell inside a burn zone (a campfire is an
       invisible wall);
     - campfire danger is perceived through vision and map memory;
     - the "retreat from fire" reflex and the "take shelter" instinct;
     - inside a shelter the body does not run out to a predator, and health
       recovers;
     - the mind offers no fleeing while the body already hides.

Run with:
    python3 -m unittest tests.test_fire_shelter_behaviour -v
"""

from __future__ import annotations

import math
import unittest
from typing import Any, Dict, List, Optional

from agi_evolution.cognition import (
    ConsciousnessSkill,
    EmotionSkill,
    InstinctSkill,
    PredictorSkill,
    ReflexSkill,
)
from agi_evolution.domain.entities.genome import ACTION_KINDS, BotGenome
from agi_evolution.domain.entities.predictor import DEFAULT_ACTIONS, FEATURE_NAMES, Predictor
from agi_evolution.domain.values.action import (
    Action,
    ActionResult,
    EffectorCommand,
    Perception,
    Proposal,
)
from agi_evolution.environment import Universe, UniverseConfig
from agi_evolution.runtime.agent import Bot
from agi_evolution.runtime.cognitive_cycle import Mind
from agi_evolution.runtime.embodiment import GridBody


# ------------------------------------------------------------- test doubles
class WorldObject:
    """[ru] Лёгкий объект мира, совместимый с ожиданиями GridBody."""
    """[en] Lightweight world object compatible with what GridBody expects."""

    def __init__(self, x: float, z: float, type: str, radius: float = 0.4, size: float = 1.0, **attrs: Any):
        self.x = x
        self.z = z
        self.type = type
        self.kind = type
        self.radius = radius
        self.size = size
        self.active = True
        for key, value in attrs.items():
            setattr(self, key, value)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<{self.type} ({self.x},{self.z})>"


class TestWorld:
    """[ru] Мини-мир: сетка без рельефа, только объекты.
         get_object_at повторяет семантику Universe: попадание строго меньше
         половины объекта, иначе соседняя клетка «цепляется» за крупный костёр.
    [en] Mini world: a grid without terrain, objects only. get_object_at mirrors
    Universe semantics: a hit is strictly smaller than half the object, otherwise
    a neighbouring cell "clips" into a large campfire."""

    def __init__(self, objects=None, bots=None, size: int = 20, task=None):
        self.objects = list(objects or [])
        self.bots = list(bots or [])
        self.size = size
        self.task = task
        self.grid_size = size
        self.step_index = 0

    def is_walkable(self, x: float, z: float) -> bool:
        half = self.size / 2
        return -half <= x <= half and -half <= z <= half

    def is_within_world(self, x: float, z: float) -> bool:
        return self.is_walkable(x, z)

    def get_object_at(self, x: float, z: float) -> Optional[WorldObject]:
        for obj in self.objects:
            if not getattr(obj, "active", True):
                continue
            half = float(getattr(obj, "radius", 0.5) or 0.5)
            if abs(x - obj.x) < half and abs(z - obj.z) < half:
                return obj
        return None

    def add_object(self, obj: WorldObject) -> None:
        self.objects.append(obj)


def skill_spec(genome: BotGenome, kind: str) -> Dict[str, Any]:
    spec = genome.skill_spec(kind)
    assert spec is not None
    return spec


def fire(x: float, z: float, radius: float = 1.0) -> WorldObject:
    """[ru] Костёр с нулевыми запахом и звуком — именно так их сохраняет
         конструктор сценариев.
    [en] A campfire with null smell and sound — exactly how the scenario editor
    stores them."""
    return WorldObject(x, z, "fire", radius=radius, temperature=700.0, smell=None, sound=None)


def shelter(x: float, z: float, radius: float = 0.9) -> WorldObject:
    return WorldObject(x, z, "shelter", radius=radius, unlimited_food=True)


def predator(x: float, z: float) -> WorldObject:
    return WorldObject(x, z, "predator", vision="bright_shape")


def food(x: float, z: float) -> WorldObject:
    return WorldObject(x, z, "food", radius=0.4)


def move(op: str, value: Any = None, **params: Any) -> EffectorCommand:
    return EffectorCommand("locomotion", op, value=value, params=dict(params))


def genome_with(*, instincts: bool = True, reflexes: bool = True) -> BotGenome:
    base = BotGenome.default()
    kinds = {"instinct"} if instincts else set()
    if reflexes:
        kinds.add("reflex")
    return BotGenome(
        params=base.params,
        reflex_rules=base.reflex_rules,
        instinct_patterns=base.instinct_patterns,
        skills=[s for s in base.skills if s["kind"] in kinds],
    )


# -------------------------------------------------------- fire: invisible wall
class BodyFireWallTests(unittest.TestCase):
    def test_forward_into_burn_zone_is_blocked_without_self_damage(self):
        world = TestWorld([fire(0, 2)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)
        result = body.apply(move("move_forward"))

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "blocked_by_fire")
        self.assertEqual((body.x, body.z), (0.0, 0.0))
        self.assertEqual(body.health, 100.0, "the body must not burn itself")
        self.assertTrue(result["effects"].get("turned"), "the body turns to an open side")

    def test_approach_never_steps_inside_the_burn_zone(self):
        # [ru] Еда за костром: тело огибает пламя, а не идёт сквозь него.
        #      Ожог не обязателен — опасная клетка просто не выбирается.
        # [en] Food behind a campfire: the body goes around the flame instead of
        # through it. No burn is needed — the unsafe cell is simply never chosen.
        world = TestWorld([fire(0, 3), WorldObject(0, 5, "food", smell="food_smell")])
        body = GridBody(0, 0, heading=0, seed=1)
        burning = False
        for _ in range(8):
            body.sense(world)
            body.apply(move("move_toward", value=(0.0, 5.0)))
            if math.hypot(body.x, body.z - 3.0) <= 1.5:
                burning = True

        self.assertFalse(burning, "the body must never stand in a burn zone")
        self.assertGreater(body.z, 0.0)
        self.assertLess(math.hypot(body.x, body.z - 5.0), 5.0)
        self.assertEqual(body.health, 100.0)

    def test_run_is_blocked_by_the_burn_zone_too(self):
        world = TestWorld([fire(0, 3)])
        body = GridBody(0, 1, heading=0, seed=1)
        body.sense(world)
        result = body.apply(move("run_forward"))

        self.assertFalse(result["success"])
        self.assertEqual((body.x, body.z), (0.0, 1.0))
        self.assertEqual(body.health, 100.0)

    def test_fire_stays_blocked_after_it_left_the_field_of_view(self):
        # [ru] Костёр был в поле зрения, потом ушёл за горизонт: память карты
        #      держит его зону ожога закрытой, хотя сам костёр уже не виден.
        # [en] The campfire was in view and then went beyond the horizon: map
        # memory keeps its burn zone closed even though the fire is no longer seen.
        world = TestWorld([fire(0, 4)])
        body = GridBody(0, 0, heading=0, seed=1, vision_range=5.0)
        body.sense(world)
        self.assertIn((0, 4), body.map_memory.cells)
        self.assertTrue(body._remembered(world, "fire", 0.0, 4.0))

        body.z = -2.0                      # walked away: 6 cells — out of vision
        body.last_move_dir = None
        body._object_cache = {}
        perception = body.sense(world)
        self.assertEqual(perception["fire_nearby"], 0.0, "the fire itself is out of sight")
        known = body._known_fires(world)
        self.assertIn((0.0, 4.0), [position for position, _ in known])
        self.assertTrue(
            body._hazard_blocks(world, 0.0, 3.0),
            "the remembered burn cell stays closed without seeing the fire",
        )
        self.assertFalse(body._hazard_blocks(world, 0.0, 2.0))
        self.assertLess(body._safety(world, 0.0, 3.0), body._safety(world, 0.0, 2.0))

    def test_fire_danger_features_and_context(self):
        world = TestWorld([fire(0, 3, radius=1.0)])
        body = GridBody(0, 1, heading=0, seed=1)
        perception = body.sense(world)

        # [ru] Запас до границы зоны ожога = 2.0 - 1.5 = 0.5 -> опасность 0.67.
        # [en] Margin to the burn border = 2.0 - 1.5 = 0.5 -> danger 0.67.
        self.assertAlmostEqual(perception["fire_danger"], 1.0 - 0.5 / 1.5, places=2)
        self.assertEqual(perception["fire_nearby"], 1.0)
        self.assertGreaterEqual(perception["threat"], 1.0)
        self.assertEqual(perception.context["nearest_fire_position"], (0.0, 3.0))
        self.assertAlmostEqual(perception.context["nearest_fire_distance"], 2.0, places=1)

    def test_shelter_features_and_context(self):
        world = TestWorld([shelter(3, 0)])
        body = GridBody(0, 0, heading=1, seed=1)
        perception = body.sense(world)

        self.assertEqual(perception["shelter_available"], 1.0)
        self.assertAlmostEqual(perception["shelter_proximity"], 1.0 - 3.0 / 5.0, places=2)
        self.assertEqual(perception.context["nearest_shelter_position"], (3.0, 0.0))
        self.assertAlmostEqual(perception.context["nearest_shelter_distance"], 3.0, places=1)

    def test_shelter_is_remembered_after_it_left_the_field_of_view(self):
        # [ru] Укрытие видно не всегда: запомнив его, тело продолжает считать
        #      его доступным и целится в него.
        # [en] A shelter is not always in view: once remembered, the body still
        # treats it as available and aims at it.
        world = TestWorld([shelter(0, 4)])
        body = GridBody(0, 0, heading=0, seed=1, vision_range=5.0)
        body.sense(world)
        self.assertTrue(body._remembered(world, "shelter", 0.0, 4.0))

        body.z = -2.0                      # walked away: 6 cells — out of vision
        body._object_cache = {}
        perception = body.sense(world)
        self.assertIn((0.0, 4.0), [position for position, _ in body._known_shelters(world)])
        self.assertEqual(perception["shelter_available"], 1.0)
        self.assertEqual(perception.context["nearest_shelter_position"], (0.0, 4.0))
        self.assertEqual(perception.context["nearest_known_shelter"], (0.0, 4.0))

    def test_visible_fire_alone_does_not_paralyse_the_bot(self):
        # [ru] Костёр в стороне не запугивает тело: вне зоны ожога угроза от него
        #      не растёт, но опасность для движения остаётся.
        # [en] A fire off to the side does not scare the body: outside the burn zone
        # it does not raise the threat, but movement still treats it as unsafe.
        world = TestWorld([fire(3, 3, radius=1.0)])
        body = GridBody(0, 0, heading=1, seed=1)
        perception = body.sense(world)

        self.assertLess(perception["fire_danger"], 0.5)
        self.assertEqual(perception["threat"], 0.0)
        self.assertEqual(perception["fire_nearby"], 1.0)
        self.assertLess(body._safety(world, 1.0, 3.0), body._safety(world, 1.0, 0.0))


# --------------------------------------------------------- new reflex/instinct
class FireShelterSkillTests(unittest.TestCase):
    def test_new_default_rules_exist(self):
        genome = BotGenome.default()
        reflex_ids = {rule["id"] for rule in genome.reflex_rules}
        instinct_ids = {pattern["id"] for pattern in genome.instinct_patterns}
        self.assertIn("rf-fire-avoid", reflex_ids)
        self.assertIn("in-shelter-from-predator", instinct_ids)
        self.assertIn("hide", ACTION_KINDS)

    def test_fire_reflex_rule_proposes_retreat(self):
        world = TestWorld([fire(0, 3)])
        body = GridBody(0, 2, heading=0, seed=1)
        perception = Perception(body.sense(world))
        genome = genome_with(reflexes=True, instincts=False)
        proposal = ReflexSkill(skill_spec(genome, "reflex"), genome).propose(perception, None)

        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.kind, "retreat")
        self.assertEqual(proposal.rule_id, "rf-fire-avoid")
        self.assertEqual(proposal.action.target, (0.0, 3.0))

    def test_shelter_instinct_proposes_hide(self):
        world = TestWorld([shelter(-4, 0), predator(2, 2)])
        body = GridBody(0, 1, heading=0, seed=1)
        perception = Perception(body.sense(world))
        self.assertEqual(perception["predator_vision"], 1.0)
        self.assertEqual(perception["shelter_available"], 1.0)

        genome = genome_with(instincts=True, reflexes=False)
        proposal = InstinctSkill(skill_spec(genome, "instinct"), genome).propose(perception, None)

        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.kind, "hide")
        self.assertEqual(proposal.rule_id, "in-shelter-from-predator")
        self.assertEqual(proposal.action.target, (-4.0, 0.0))

    def test_shelter_instinct_is_quiet_when_the_predator_is_far(self):
        # [ru] Хищник на краю поля зрения: прятаться из-за него весь сценарий
        #      нерационально, бот продолжает свои дела.
        # [en] A predator at the edge of vision: hiding from it for the whole
        # scenario would be irrational, so the bot keeps working.
        world = TestWorld([shelter(-4, 0), predator(0, 5)])
        body = GridBody(0, 1, heading=0, seed=1)
        perception = Perception(body.sense(world))

        self.assertEqual(perception["predator_vision"], 1.0)
        self.assertLess(perception["predator_proximity"], 0.35)

        genome = genome_with(instincts=True, reflexes=False)
        proposal = InstinctSkill(skill_spec(genome, "instinct"), genome).propose(perception, None)
        self.assertTrue(
            proposal is None or proposal.rule_id != "in-shelter-from-predator",
            "a distant predator must not lock the bot into a shelter",
        )

    def test_shelter_instinct_is_quiet_when_the_bot_is_already_hidden(self):
        # [ru] Бот уже в укрытии: комплекс «войти в укрытие» больше не нужен,
        #      а остаться внутри или выйти решает тело по дистанции угрозы.
        # [en] The bot is already hidden: the "enter the shelter" complex is not
        # needed any more, and the body decides whether to stay by threat distance.
        world = TestWorld([shelter(0, 2), predator(0, 3)])
        body = GridBody(0, 2, heading=0, seed=1)
        perception = Perception(body.sense(world))

        self.assertTrue(perception["in_shelter"])
        self.assertGreater(perception["predator_proximity"], 0.35)

        genome = genome_with(instincts=True, reflexes=False)
        proposal = InstinctSkill(skill_spec(genome, "instinct"), genome).propose(perception, None)
        self.assertTrue(
            proposal is None or proposal.rule_id != "in-shelter-from-predator",
            "a hidden bot must not keep re-hiding forever",
        )

    def test_shelter_instinct_is_quiet_when_the_shelter_is_too_far(self):
        # [ru] Укрытие видно, но на другом конце поля зрения: пока тело бежит к
        #      нему, хищник успевает бить каждый шаг. Прятаться там нечем, и ход
        #      достаётся другим комплексам, а не бессмысленному забегу.
        # [en] The shelter is visible but at the far end of the field of view: while
        # the body runs to it the predator strikes every step. Hiding there pays
        # nothing, and the turn goes to another complex instead of that long dash.
        world = TestWorld([shelter(4, 2), predator(0, 1)])
        body = GridBody(0, 0, heading=0, seed=1)
        perception = Perception(body.sense(world))

        self.assertEqual(perception["shelter_available"], 1.0)
        self.assertLess(perception["shelter_proximity"], 0.15)
        self.assertGreater(perception["predator_proximity"], 0.35)

        genome = genome_with(instincts=True, reflexes=False)
        proposal = InstinctSkill(skill_spec(genome, "instinct"), genome).propose(perception, None)

        self.assertTrue(
            proposal is None or proposal.action.kind != "hide",
            "a shelter beyond running reach is not a place to hide",
        )

    def test_hide_instinct_beats_the_predator_flee_reflex(self):
        # [ru] Укрытие рядом: прятаться выгоднее, чем бежать вслепую.
        # [en] With a shelter at hand, hiding beats running blindly.
        world = TestWorld([shelter(-3, 0), predator(2, 2)])
        body = GridBody(0, 0, heading=1, seed=1)
        perception = Perception(body.sense(world))
        genome = BotGenome.default()
        instinct = InstinctSkill(skill_spec(genome, "instinct"), genome).propose(perception, None)
        reflex = ReflexSkill(skill_spec(genome, "reflex"), genome).propose(perception, None)

        self.assertEqual(instinct.action.kind, "hide")
        self.assertEqual(reflex.action.kind, "flee")
        self.assertGreater(instinct.score(), reflex.score())

    def test_emotion_fear_boosts_hiding_too(self):
        world = TestWorld([shelter(-3, 0), fire(2, 2)])
        body = GridBody(0, 1, heading=0, seed=1)
        perception = Perception(body.sense(world))
        genome = BotGenome.default()
        skill = EmotionSkill(skill_spec(genome, "emotion"), genome)

        appraisal = skill.appraise(perception)
        self.assertIsNotNone(appraisal)
        self.assertEqual(appraisal.emotion, "fear")

        proposal = Proposal(
            skill_id="instinct",
            level="instinct",
            action=Action("hide", target=(-3.0, 0.0)),
            priority=4.6,
        )
        boosted = skill.modulate([proposal], perception, None)[0]
        self.assertGreater(boosted.priority, proposal.priority)
        self.assertEqual(boosted.explanation.get("emotion"), "fear")


# ------------------------------------------------------------ shelter in body
class ShelterBehaviourTests(unittest.TestCase):
    def test_hide_walks_into_the_nearest_shelter(self):
        world = TestWorld([shelter(3, 0)])
        body = GridBody(0, 0, heading=1, seed=1)
        for _ in range(4):
            body.sense(world)
            body.apply(move("hide"))

        self.assertEqual((body.x, body.z), (3.0, 0.0))
        self.assertTrue(body._in_shelter())
        self.assertTrue(body.sense(world)["in_shelter"])

    def test_hide_with_an_explicit_target(self):
        # [ru] К укрытию бегут: хищник проходит клетку за шаг, и шаг пешком
        #      означал бы, что он настигает тело всю дорогу.
        # [en] One runs to a shelter: a predator covers a cell per step, and a
        # single walking step would mean it gains on the body the whole way.
        world = TestWorld([shelter(0, 3)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)
        result = body.apply(move("hide", value=(0.0, 3.0)))

        self.assertTrue(result["success"])
        self.assertEqual((body.x, body.z), (0.0, 2.0))
        self.assertEqual(result["effects"].get("shelter_target"), (0.0, 3.0))

    def test_body_stays_in_the_shelter_when_the_predator_is_outside(self):
        # [ru] Хищник снаружи укрытия: безопаснее остаться внутри, а не выбегать.
        # [en] The predator is outside: it is safer to stay in than to run out.
        world = TestWorld([shelter(0, 0), predator(0, 3)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)
        result = body.apply(move("move_away", value=(0.0, 3.0)))

        self.assertTrue(result["success"])
        self.assertEqual(result["reason"], "safe_in_shelter")
        self.assertEqual((body.x, body.z), (0.0, 0.0))
        self.assertTrue(result["effects"].get("in_shelter"))

    def test_body_leaves_the_shelter_when_the_threat_is_far(self):
        # [ru] Угроза далеко за опасной дистанцией (три четверти поля зрения):
        #      прятаться больше не от кого, и тело выходит, чтобы продолжить путь.
        # [en] The threat is beyond the danger distance (three quarters of vision):
        #      there is nobody left to hide from, so the body comes out and
        #      continues its way.
        world = TestWorld([shelter(0, 0), predator(0, 6)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)
        result = body.apply(move("move_away", value=(0.0, 6.0)))

        self.assertTrue(result["success"])
        self.assertNotEqual(result["reason"], "safe_in_shelter")
        self.assertEqual((body.x, body.z), (0.0, -1.0))

    def test_hidden_bot_eats_from_the_shelter_store(self):
        # [ru] В укрытии еда есть всегда: «съесть» лечит даже с пустым инвентарём.
        # [en] A shelter always has food: "eat" heals even with an empty inventory.
        world = TestWorld([shelter(0, 0)])
        body = GridBody(0, 0, heading=0, seed=1, health=40.0)
        body.sense(world)
        result = body.apply(move("eat"))

        self.assertTrue(result["success"])
        self.assertEqual(result["reason"], "shelter_healed")
        self.assertEqual(body.health, 100.0)

    def test_mind_prefers_hide_over_the_flee_reflex(self):
        world = TestWorld([shelter(-3, 0), predator(2, 2)])
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=1, seed=1))
        result = bot.step(world)

        self.assertEqual(result.action.kind, "hide")
        self.assertEqual(result.rule_id, "in-shelter-from-predator")

    def test_bot_walks_into_the_shelter_and_stays_there(self):
        # [ru] Хищник близко, укрытие на пути: бот входит в него и остаётся,
        #      пока угроза в пределах опасной дистанции.
        # [en] A predator is close and a shelter lies ahead: the bot walks in and
        # stays while the threat is inside the danger distance.
        world = TestWorld([shelter(0, 2), predator(0, 3)])
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        for _ in range(6):
            bot.step(world)

        self.assertTrue(bot.body._in_shelter(), "the bot must end up inside the shelter")
        self.assertTrue(bot.last_perception["in_shelter"])
        self.assertEqual((bot.body.x, bot.body.z), (0.0, 2.0))
        self.assertEqual(bot.body.health, 100.0, "hidden, the bot is not touched")

    def test_fleeing_body_runs_into_the_known_shelter(self):
        # [ru] Хищник близко, укрытие не в стороне от угрозы: «убегать» несёт
        #      бота в укрытие, а не в дальний угол карты, и бег останавливается
        #      внутри дома, а не перелетает через него.
        # [en] The predator is close and the shelter is not straight away from it:
        #      "flee" carries the bot into the shelter instead of into the far
        #      corner of the map, and the run stops inside the house instead of
        #      flying over it.
        world = TestWorld([shelter(0, 3), predator(3, 0)])
        body = GridBody(0, 0, heading=2, seed=1)
        positions = []
        for _ in range(2):
            body.sense(world)
            result = body.apply(move("move_away", value=(3.0, 0.0), cells=2))
            self.assertTrue(result["success"], result["reason"])
            positions.append((body.x, body.z))

        self.assertTrue(body._in_shelter(), "the run must end inside the shelter")
        self.assertEqual((body.x, body.z), (0.0, 3.0))
        self.assertEqual(body.health, 100.0)

    def test_distant_predator_is_not_a_threat(self):
        # [ru] Хищник на краю поля зрения, за опасной дистанцией: угроза нулевая,
        #      и бот не обязан весь сценарий убегать — он может есть, идти к цели
        #      и исследовать.
        # [en] A predator at the edge of vision, beyond the danger distance, is not
        #      a threat: the bot is not obliged to flee for the whole scenario — it
        #      can eat, approach the goal and explore.
        world = TestWorld([predator(0, 4.5)])
        body = GridBody(0, 0, heading=0, seed=1)
        perception = body.sense(world)

        self.assertEqual(perception["predator_vision"], 1.0)
        self.assertAlmostEqual(perception["predator_proximity"], 0.1)
        self.assertEqual(perception["threat"], 0.0)

    def test_close_predator_is_a_threat(self):
        world = TestWorld([predator(0, 2)])
        body = GridBody(0, 0, heading=0, seed=1)
        perception = body.sense(world)

        self.assertAlmostEqual(perception["predator_proximity"], 0.6)
        self.assertAlmostEqual(perception["threat"], 0.6)

    def test_sheltered_bot_only_fears_a_predator_at_the_door(self):
        # [ru] В укрытии тело недоступно хищнику, поэтому он угроза лишь ровно
        #      на дистанции бегства: иначе хищник, дежурящий в трёх клетках от
        #      дома, запирал бы бота внутри до конца сценария — без еды, цели и
        #      осмотра карты.
        # [en] Inside a shelter the body is out of the predator's reach, so it is a
        # threat only at the fleeing distance: otherwise a predator loitering three
        # cells from the home would lock the bot inside until the scenario ends —
        # no food, no goal, no map.
        for offset in (2, 3, 4):
            world = TestWorld([shelter(0, 0), predator(0, offset)])
            body = GridBody(0, 0, heading=0, seed=1)
            perception = body.sense(world)

            self.assertTrue(perception["in_shelter"])
            self.assertAlmostEqual(perception["predator_vision"], 1.0)
            if offset == 2:
                self.assertGreater(perception["threat"], 0.0)
            else:
                self.assertEqual(perception["threat"], 0.0)

    def test_sheltered_bot_stays_when_every_way_out_is_under_the_blow(self):
        # [ru] Хищник стоит вплотную к дому и достает любой выход своим следующим
        #      шагом: «исследовать» и «идти к цели» дают тот же ответ, что и
        #      бегство внутри дома — остаться. Это исполненное решение, а не
        #      заминка.
        # [en] The predator stands right at the house and reaches every way out
        #      with its next step: "explore" and "go to the goal" give the same
        #      answer as fleeing indoors — stay. That is a carried out decision,
        #      not a stall.
        world = TestWorld([shelter(0, 0), predator(0, 1)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)
        exploring = body.apply(move("explore"))

        self.assertTrue(exploring["success"], exploring["reason"])
        self.assertEqual(exploring["reason"], "safe_in_shelter")
        self.assertEqual((body.x, body.z), (0.0, 0.0))

        body.sense(world)
        walking = body.apply(move("move_toward", value=(6.0, 0.0), cells=1))

        self.assertTrue(walking["success"], walking["reason"])
        self.assertEqual(walking["reason"], "safe_in_shelter")
        self.assertEqual((body.x, body.z), (0.0, 0.0))
        self.assertEqual(body.health, 100.0, "staying inside, the body is not touched")

    def test_approach_goes_around_the_predators_blow(self):
        # [ru] Клетка под ударом хищника — последний выбор: при той же дистанции
        #      до цели тело идёт в свободную клетку, а не под следующий его ход.
        # [en] A cell under the predator's blow is the last choice: at an equal
        #      distance to the target the body takes the free cell instead of the
        #      one his next move will cover.
        world = TestWorld([predator(2, 0)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)
        result = body.apply(move("move_toward", value=(3.0, 0.0), cells=1))

        self.assertTrue(result["success"], result["reason"])
        self.assertNotEqual((body.x, body.z), (1.0, 0.0), "that cell lies under the blow")
        self.assertEqual((body.x, body.z), (0.0, 1.0))

    def test_approach_still_moves_when_the_only_way_is_under_the_blow(self):
        # [ru] Осторожность не должна превращаться в паралич: когда выхода нет,
        #      тело идёт и под удар, потому что стоять на месте — верная смерть.
        # [en] Caution must not turn into paralysis: when there is no other way the
        #      body steps even under the blow, because standing still is certain death.
        world = TestWorld([
            predator(2, -10),
            WorldObject(0, -9, "rock", radius=0.6),
            WorldObject(-1, -10, "rock", radius=0.6),
        ], size=20)
        body = GridBody(0, -10, heading=1, seed=1)
        body.sense(world)
        result = body.apply(move("move_toward", value=(2.0, -10.0), cells=1))

        self.assertTrue(result["success"], result["reason"])
        self.assertEqual((body.x, body.z), (1.0, -10.0))
        self.assertFalse(body._in_shelter())

    def test_pinned_bot_picks_up_the_food_blocking_its_only_way_out(self):
        # [ru] Ловушка: хищники спереди и сбоку, край карты сзади, еда
        #      закрывает единственный выход. Еда — не стена: тело подбирает
        #      её и выходит, а не замирает под ударами.
        # [en] The trap: predators ahead and to the side, the map edge behind,
        # and food closing the only way out. Food is not a wall: the body picks
        # it up and gets out instead of freezing under the attacks.
        world = TestWorld([
            predator(1, -9),
            predator(2, -10),
            food(0, -10),
            shelter(4, -8),
        ], size=20)
        body = GridBody(1, -10, heading=0, seed=1)
        body.sense(world)
        result = body.apply(move("hide"))

        self.assertTrue(result["success"], result["reason"])
        self.assertEqual((body.x, body.z), (0.0, -10.0))
        self.assertEqual(result["effects"].get("food_picked_up"), 1)
        self.assertEqual(body.food_collected, 1)

    def test_hide_covers_two_cells_in_one_step(self):
        # [ru] Хищник проходит клетку за шаг. Если к укрытию идти шагом, он
        #      настигает тело всю дорогу — к дому бегут.
        # [en] A predator covers one cell per step. Walking to a shelter means it
        # gains on the body the whole way there — one runs home.
        world = TestWorld([shelter(0, 4)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)
        result = body.apply(move("hide"))

        self.assertTrue(result["success"], result["reason"])
        self.assertEqual(result["effects"].get("cells"), 2)
        self.assertEqual((body.x, body.z), (0.0, 2.0))
        self.assertEqual(body.last_move_mode, "run")

    def test_hide_stops_inside_the_shelter_instead_of_running_past_it(self):
        # [ru] Рывок длиннее, чем расстояние до дома: тело останавливается
        #      внутри укрытия, а не перелетает через него на другую сторону.
        # [en] The run is longer than the distance home: the body stops inside the
        # shelter instead of flying over it to the other side.
        world = TestWorld([shelter(0, 1)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)
        result = body.apply(move("hide"))

        self.assertTrue(result["success"], result["reason"])
        self.assertEqual((body.x, body.z), (0.0, 1.0))
        self.assertTrue(body._in_shelter())

    def test_exploration_steps_onto_food_instead_of_avoiding_it(self):
        # [ru] Еда на пути исследователя — не стена: он идёт в её клетку и
        #      подбирает её, иначе бот обедал бы кругами вокруг обеда.
        # [en] Food on the explorer's path is not a wall: it steps onto that cell
        # and picks the food up, otherwise it would circle around its own lunch.
        world = TestWorld([food(1, 0)])
        body = GridBody(0, 0, heading=1, seed=1)
        body.sense(world)
        result = body.apply(move("explore"))

        self.assertTrue(result["success"], result["reason"])
        self.assertEqual((body.x, body.z), (1.0, 0.0))
        self.assertEqual(result["effects"].get("food_picked_up"), 1)
        self.assertEqual(body.food_collected, 1)

    def test_exploration_keeps_its_bearing_when_the_fire_is_far(self):
        # [ru] Костёр в четырёх клетках: запас до зоны ожога достаточен, и
        #      безопасность не должна перебивать прямой ход — иначе исследователь
        #      сворачивает к дальнему углу и топчется у стены, вместо того чтобы
        #      обойти карту.
        # [en] A campfire four cells away: the margin from the burn zone is enough,
        # and safety must not outrank a straight walk — otherwise the explorer veers
        # to the far corner and paces against the wall instead of sweeping the map.
        world = TestWorld([fire(0, 4)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)
        result = body.apply(move("explore"))

        self.assertTrue(result["success"], result["reason"])
        self.assertAlmostEqual(body._hazard_margin(world, 0.0, 1.0), 1.5)
        self.assertEqual((body.x, body.z), (0.0, 1.0))

    def test_exploration_turns_to_the_widest_gap_when_the_fire_is_close(self):
        # [ru] Костёр в соседней диагонали: прямой ход ведёт в зону ожога, и тело
        #      сворачивает в сторону наибольшего запаса, не входя в огонь.
        # [en] A campfire in the neighbouring diagonal: the straight way leads into
        # the burn zone, so the body turns to the widest margin without entering it.
        world = TestWorld([fire(1, 1)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)
        result = body.apply(move("explore"))

        self.assertTrue(result["success"], result["reason"])
        self.assertGreaterEqual(body._hazard_margin(world, body.x, body.z), 0.0)
        self.assertEqual((body.x, body.z), (-1.0, 0.0))

    def test_consciousness_allows_eating_inside_a_shelter(self):
        genome = BotGenome.default()
        world = TestWorld([shelter(0, 0)])
        body = GridBody(0, 0, heading=0, seed=1, health=40.0)
        perception = Perception(body.sense(world))
        mind = _PlainMind(body)
        skill = ConsciousnessSkill(skill_spec(genome, "consciousness"), genome)

        eating = Proposal(skill_id="x", level="instinct", action=Action("eat"))
        attacking = Proposal(skill_id="x", level="reflex", action=Action("attack", target={"type": "bot"}))
        self.assertTrue(skill.allows(eating, perception, mind))
        self.assertFalse(skill.allows(attacking, perception, mind))

        # [ru] Вне укрытия еда без запаса по-прежнему запрещена.
        # [en] Outside a shelter, eating without a food reserve is still refused.
        bare = GridBody(0, 0, heading=0, seed=1, health=40.0)
        self.assertFalse(skill.allows(eating, Perception(bare.sense(TestWorld([]))), _PlainMind(bare)))


class FailurePenaltyTests(unittest.TestCase):
    """[ru] Штраф за неудачу: правило, которое упорно не исполняется, не может
         вечно перебивать остальные.
     [en] The failure penalty: a rule that keeps failing cannot outvote the
     others forever."""

    def _bot(self):
        world = TestWorld([shelter(-3, 0), predator(2, 2)])
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=1, seed=1))
        return bot, Perception(bot.body.sense(world))

    def test_blocked_rule_loses_priority_after_a_failure(self):
        bot, perception = self._bot()
        first = bot.mind.decide(perception)
        self.assertEqual(first.action.kind, "hide")

        bot.mind.observe(
            ActionResult(
                action=Action("hide"),
                success=False,
                reason="no_free_direction",
                skill_id="instinct",
                rule_id="in-shelter-from-predator",
            ),
            step=bot.mind.step_count,
        )
        self.assertTrue(bot.mind.recent_failures)

        second = bot.mind.decide(perception)
        self.assertNotEqual(second.action.kind, "hide", "the stuck rule must step aside")
        hiding = next(p for p in bot.mind.last_proposals if p.action.kind == "hide")
        self.assertGreater(hiding.penalty, 0.0)
        self.assertLess(hiding.score(), first.score)

    def test_success_clears_the_failure_penalty(self):
        bot, perception = self._bot()
        bot.mind.decide(perception)
        failed = ActionResult(
            action=Action("hide"),
            success=False,
            reason="no_free_direction",
            skill_id="instinct",
            rule_id="in-shelter-from-predator",
        )
        bot.mind.observe(failed, step=bot.mind.step_count)
        bot.mind.observe(
            ActionResult(
                action=Action("hide"),
                success=True,
                reason="hid_in_shelter",
                skill_id="instinct",
                rule_id="in-shelter-from-predator",
            ),
            step=bot.mind.step_count,
        )
        self.assertEqual(bot.mind.recent_failures, {})

        decision = bot.mind.decide(perception)
        self.assertEqual(decision.action.kind, "hide")

    def test_dead_body_and_wait_are_not_rule_failures(self):
        bot, perception = self._bot()
        bot.mind.decide(perception)
        for reason, kind in (("bot_dead", "hide"), ("vetoed_or_no_authorized_proposal", "wait")):
            bot.mind.observe(
                ActionResult(
                    action=Action(kind),
                    success=False,
                    reason=reason,
                    skill_id="instinct",
                    rule_id="in-shelter-from-predator",
                ),
                step=bot.mind.step_count,
            )
        self.assertEqual(bot.mind.recent_failures, {})

    def test_a_rule_that_never_works_is_set_aside(self):
        # [ru] Правило, которое трижды подряд не исполняется, отстраняется: бот
        #      не должен топтаться ради действия, которое тело не может выполнить.
        #      Отстраняется правило, а не действие — предиктор прячется по-своему.
        # [en] A rule that fails three times in a row is set aside: the body must
        #      not stamp on the spot for an action it cannot carry out. The rule is
        #      set aside, not the action — the predictor still hides in its own way.
        genome = genome_with()
        genome.predictor = biased_predictor("hide", "flee", "explore").to_dict()
        bot = Bot(genome, GridBody(0, 0, heading=1, seed=1))
        perception = Perception(bot.body.sense(TestWorld([shelter(-3, 0), predator(2, 2)])))
        for _ in range(3):
            bot.mind.decide(perception)
            bot.mind.observe(
                ActionResult(
                    action=Action("hide"),
                    success=False,
                    reason="no_free_direction",
                    skill_id="sk-instinct",
                    rule_id="in-shelter-from-predator",
                ),
                step=bot.mind.step_count,
            )

        decision = bot.mind.decide(perception)
        rule_ids = [proposal.rule_id for proposal in bot.mind.last_proposals]
        self.assertNotIn("in-shelter-from-predator", rule_ids, "the exhausted rule must leave")
        self.assertIn("instinct:predictor", rule_ids)
        hiding = next(p for p in bot.mind.last_proposals if p.action.kind == "hide")
        self.assertEqual(hiding.rule_id, "instinct:predictor", "hiding stays available to others")
        self.assertNotEqual(decision.rule_id, "in-shelter-from-predator")

    def test_success_before_the_limit_keeps_the_rule(self):
        # [ru] Две неудачи — правило ещё в игре: третья неудача была бы уже
        #      признаком тупика.
        # [en] Two failures still leave the rule in play: a third would mean a deadlock.
        bot, perception = self._bot()
        for _ in range(2):
            bot.mind.decide(perception)
            bot.mind.observe(
                ActionResult(
                    action=Action("hide"),
                    success=False,
                    reason="no_free_direction",
                    skill_id="sk-instinct",
                    rule_id="in-shelter-from-predator",
                ),
                step=bot.mind.step_count,
            )
        bot.mind.observe(
            ActionResult(
                action=Action("hide"),
                success=True,
                reason="hid_in_shelter",
                skill_id="sk-instinct",
                rule_id="in-shelter-from-predator",
            ),
            step=bot.mind.step_count,
        )

        decision = bot.mind.decide(perception)
        self.assertIn("in-shelter-from-predator", [p.rule_id for p in bot.mind.last_proposals])
        self.assertEqual(decision.action.kind, "hide")

        bot.mind.observe(
            ActionResult(
                action=Action("hide"),
                success=False,
                reason="no_free_direction",
                skill_id="instinct",
                rule_id="in-shelter-from-predator",
            ),
            step=bot.mind.step_count,
        )
        self.assertTrue(bot.mind.recent_failures)
        bot.mind.reset_runtime()
        self.assertEqual(bot.mind.recent_failures, {})


class ShelteredFleeTests(unittest.TestCase):
    """[ru] Внутри укрытия тело недосягаемо, поэтому бегство там бессмысленно:
         оно только выталкивает бота наружу и съедало целые прогоны.
     [en] Inside a shelter the body is out of reach, so fleeing there is
     pointless: it only pushes the bot outside and used to eat whole runs."""

    def _decision(self, objects, x: int = 0, z: int = 0):
        world = TestWorld(objects)
        bot = Bot(BotGenome.default(), GridBody(x, z, heading=0, seed=1))
        perception = Perception(bot.body.sense(world))
        return bot, perception, bot.mind.decide(perception)

    def test_flee_is_dropped_while_the_body_is_sheltered(self):
        bot, perception, decision = self._decision([shelter(0, 0), predator(0, 2)])
        self.assertEqual(perception.get("in_shelter"), 1.0)
        self.assertGreater(perception.get("predator_vision"), 0.3)

        self.assertNotIn(decision.action.kind, Mind._FLEE_KINDS)
        for proposal in bot.mind.last_proposals:
            self.assertNotIn(proposal.action.kind, Mind._FLEE_KINDS)

    def test_sheltered_bot_keeps_doing_something_useful(self):
        # [ru] Отсечь бегство — не значит оставить бота без решения.
        # [en] Cutting fleeing down must not leave the body without a decision.
        bot, perception, decision = self._decision([shelter(0, 0), predator(0, 2)])

        self.assertEqual(decision.action.kind, "explore")
        self.assertTrue(bot.mind.last_proposals)

    def test_flee_still_fires_when_the_body_is_exposed(self):
        bot, perception, decision = self._decision([predator(0, 2)])
        self.assertEqual(perception.get("in_shelter"), 0.0)

        self.assertEqual(decision.action.kind, "flee")
        self.assertEqual(decision.rule_id, "rf-predator-vision")


class _PlainMind:
    """[ru] Минимальный «разум» для тестов фильтров: только тело и память."""
    """[en] A minimal "mind" for filter tests: body and memory only."""

    def __init__(self, body: GridBody):
        self.body = body
        self.memory: List[Dict[str, Any]] = []
        self.genome = BotGenome.default()


# ------------------------------------------------------ predictor schema and GA
class PredictorSchemaTests(unittest.TestCase):
    def test_schema_covers_fire_and_shelter_features_and_hide(self):
        self.assertEqual(len(FEATURE_NAMES), 24)
        for feature in (
            "fire_danger",
            "fire_nearby",
            "shelter_available",
            "shelter_proximity",
            "predator_proximity",
        ):
            self.assertIn(feature, FEATURE_NAMES)
        self.assertIn("hide", DEFAULT_ACTIONS)
        self.assertIn("hide", ACTION_KINDS)

    def test_predictor_can_act_on_shelter_knowledge(self):
        # [ru] Предиктор, обученный прятаться, целируется в ближайшее укрытие;
        #      если укрытия не видно — в запомненное.
        # [en] A predictor trained to hide targets the nearest shelter; when none is
        # seen it targets the remembered one.
        predictor = Predictor([24, 4, 10], seed=7)
        hidden = predictor.actions.index("hide")
        for row in predictor.weights[0]:
            row[:] = [0.0] * 24
        for row in predictor.weights[1]:
            row[:] = [0.0] * 4
        predictor.weights[1][hidden][0] = 6.0
        predictor.biases[1][hidden] = 2.0
        shelter_index = FEATURE_NAMES.index("shelter_available")
        predictor.weights[0][0][shelter_index] = 3.0

        genome = BotGenome.default()
        genome.predictor = predictor.to_dict()
        skill = PredictorSkill(skill_spec(genome, "instinct"), genome)

        perception = Perception(
            shelter_available=1.0,
            shelter_proximity=1.0,
            context={"nearest_shelter_position": (3.0, 0.0), "nearest_known_shelter": (5.0, 0.0)},
        )
        proposal = skill.propose(perception, None)
        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.kind, "hide")
        self.assertEqual(proposal.action.target, (3.0, 0.0))

        proposal = skill.propose(
            Perception(
                shelter_available=1.0,
                shelter_proximity=1.0,
                context={"nearest_known_shelter": (5.0, 0.0)},
            ),
            None,
        )
        self.assertEqual(proposal.action.target, (5.0, 0.0))


def biased_predictor(
    *kinds: str,
    seed: int = 7,
    actions: Optional[List[str]] = None,
) -> Predictor:
    """[ru] Предиктор, который ставит перечисленные действия выше всех прочих:
         так видно, что скил берёт самое вероятное ВЫПОЛНИМОЕ действие.
    [en] A predictor that ranks the listed actions above everything else: that
         makes it visible that the skill takes the most probable EXECUTABLE
         action."""
    predictor = Predictor(
        [len(FEATURE_NAMES), 4, len(actions or DEFAULT_ACTIONS)],
        actions=list(actions) if actions else None,
        seed=seed,
    )
    outputs = len(predictor.actions)
    for row in predictor.weights[0]:
        row[:] = [0.0] * len(predictor.features)
    predictor.weights[1] = [[0.0] * predictor.layers[1] for _ in range(outputs)]
    predictor.biases[1] = [0.0] * outputs
    for rank, name in enumerate(kinds):
        predictor.biases[1][predictor.actions.index(name)] = 6.0 - float(rank)
    return predictor


# -------------------------------------------------- predictor picks what is doable
class PredictorActionabilityTests(unittest.TestCase):
    """[ru] Предиктор не имеет права выбирать невозможное: убегать не от чего,
         прятаться некуда, есть не с чего — такие выборы отдают ход другим.
     [en] The predictor may not pick the impossible: nothing to flee from, no
     shelter to hide in, nothing to eat — such choices hand the turn to others."""

    def _skill(self, *kinds: str) -> PredictorSkill:
        genome = BotGenome.default()
        genome.predictor = biased_predictor(*kinds).to_dict()
        return PredictorSkill(skill_spec(genome, "instinct"), genome)

    def test_flee_is_skipped_without_a_threat(self):
        skill = self._skill("flee", "explore")
        perception = Perception(
            threat=0.0,
            predator_smell=1.0,
            predator_proximity=0.0,
            context={"threat_position": (0.0, 4.0)},
        )
        proposal = skill.propose(perception, None)

        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.kind, "explore")
        self.assertIn("flee", proposal.explanation["skipped"])

    def test_flee_is_kept_when_the_predator_is_close(self):
        skill = self._skill("flee", "explore")
        perception = Perception(
            threat=0.6,
            predator_vision=1.0,
            predator_proximity=0.6,
            context={"threat_position": (0.0, 2.0)},
        )
        proposal = skill.propose(perception, None)

        self.assertEqual(proposal.action.kind, "flee")
        self.assertEqual(proposal.action.target, (0.0, 2.0))
        self.assertEqual(proposal.explanation["skipped"], [])

    def test_hide_is_skipped_when_no_shelter_is_known(self):
        skill = self._skill("hide", "explore")
        proposal = skill.propose(
            Perception(threat=1.0, shelter_available=0.0, context={"threat_position": (0.0, 2.0)}),
            None,
        )

        self.assertEqual(proposal.action.kind, "explore")
        self.assertIn("hide", proposal.explanation["skipped"])

    def test_hide_is_skipped_when_the_shelter_is_out_of_reach(self):
        # [ru] Укрытие есть, но на другом конце поля зрения: пока тело бежит к
        #      нему, хищник бьёт каждый шаг. Сеть не имеет права отправлять бота
        #      в такое «убежище».
        # [en] A shelter exists but at the far end of the field of view: while the
        # body runs to it the predator strikes every step. The network may not send
        # the bot to such a refuge.
        skill = self._skill("hide", "flee")
        perception = Perception(
            threat=0.8,
            predator_proximity=0.8,
            shelter_available=1.0,
            shelter_proximity=0.05,
            context={"nearest_shelter_position": (9.0, 0.0), "threat_position": (0.0, 2.0)},
        )
        proposal = skill.propose(perception, None)

        self.assertEqual(proposal.action.kind, "flee")
        self.assertIn("hide", proposal.explanation["skipped"])

    def test_hide_is_skipped_when_the_bot_is_already_hidden(self):
        # [ru] Второе «спрятаться» бессмысленно: тело уже в укрытии, и без этого
        #      ограничения бот сидел бы в доме весь сценарий.
        # [en] Hiding a second time is pointless: the body is already inside, and
        # without this limit the bot would camp in the home for the whole scenario.
        skill = self._skill("hide", "explore")
        perception = Perception(
            in_shelter=1.0,
            shelter_available=1.0,
            shelter_proximity=1.0,
            context={"nearest_shelter_position": (0.0, 0.0)},
        )
        proposal = skill.propose(perception, None)

        self.assertEqual(proposal.action.kind, "explore")
        self.assertIn("hide", proposal.explanation["skipped"])

    def test_eat_is_skipped_when_the_body_is_not_hungry(self):
        skill = self._skill("eat", "explore")
        proposal = skill.propose(Perception(hunger=0.0, health_ratio=1.0, context={}), None)

        self.assertEqual(proposal.action.kind, "explore")
        self.assertIn("eat", proposal.explanation["skipped"])

    def test_kinsman_actions_are_skipped_without_a_kinsman(self):
        skill = self._skill("greet", "share_food", "explore")
        perception = Perception(
            kin_nearby=0.0, context={"nearest_kin_position": (1.0, 0.0)}
        )
        proposal = skill.propose(perception, None)

        self.assertEqual(proposal.action.kind, "explore")
        self.assertIn("greet", proposal.explanation["skipped"])
        self.assertIn("share_food", proposal.explanation["skipped"])

    def test_impossible_choices_fall_back_to_the_next_action(self):
        skill = self._skill("flee", "hide", "approach")
        proposal = skill.propose(Perception(threat=0.0, shelter_available=0.0, context={}), None)

        self.assertIsNotNone(proposal)
        self.assertEqual(proposal.action.kind, "explore")
        for kind in ("flee", "hide", "approach"):
            self.assertIn(kind, proposal.explanation["skipped"])

    def test_approach_walks_to_the_goal_the_universe_asked_for(self):
        # [ru] Когда Universe объявил цель главной задачей, «идти» ведёт к цели,
        #      а не к очередной еды: иначе «идти к еде» повторяется бесконечно и
        #      цель сценария не закрывается.
        # [en] When Universe declares the goal the main task, "approach" walks to
        # the goal rather than to yet another food: otherwise "walk to food"
        # repeats forever and the scenario goal never closes.
        skill = self._skill("approach", "explore")
        context = {"goal_position": (5.0, 6.0), "nearest_known_food": (1.0, 0.0)}

        proposal = skill.propose(Perception(goal_priority=0.8, context=dict(context)), None)
        self.assertEqual(proposal.action.kind, "approach")
        self.assertEqual(proposal.action.target, (5.0, 6.0))

        proposal = skill.propose(Perception(goal_priority=0.0, context=dict(context)), None)
        self.assertEqual(proposal.action.kind, "approach")
        self.assertEqual(proposal.action.target, (1.0, 0.0))

    def test_approach_walks_to_visible_prey_when_no_food_is_known(self):
        # [ru] Еды нет, но видна добыча: охота начинается с ходьбы к ней, иначе
        #      бот ловит добычу только тогда, когда она сама оказалась вплотную.
        # [en] No food but prey in sight: the hunt begins by walking to it, otherwise
        # the bot catches prey only when it is already right next to the body.
        skill = self._skill("approach", "explore")
        perception = Perception(
            hunger=1.0,
            prey_vision=1.0,
            goal_priority=0.0,
            context={"food_position": None, "prey_position": (0.0, 3.0)},
        )
        proposal = skill.propose(perception, None)

        self.assertEqual(proposal.action.kind, "approach")
        self.assertEqual(proposal.action.target, (0.0, 3.0))

    def test_grab_is_skipped_when_the_food_is_out_of_reach(self):
        # [ru] Еда в поле зрения, но не рядом: схватить её тело не может, и без
        #      этого ограничения бот повторяет невозможный «взять» шаг за шагом.
        # [en] The food is in sight but not near: the body cannot grab it, and without
        # this limit the bot repeats the impossible "grab" step after step.
        skill = self._skill("grab", "approach")
        perception = Perception(
            hunger=1.0,
            food_detected=1.0,
            position=(0.0, 0.0),
            context={"food_position": (6.0, 0.0)},
        )
        proposal = skill.propose(perception, None)

        self.assertEqual(proposal.action.kind, "approach")
        self.assertEqual(proposal.action.target, (6.0, 0.0))
        self.assertIn("grab", proposal.explanation["skipped"])

    def test_grab_is_kept_when_the_food_is_within_reach(self):
        skill = self._skill("grab", "approach")
        perception = Perception(
            hunger=1.0,
            food_detected=1.0,
            position=(0.0, 0.0),
            context={"food_position": (1.0, 0.0)},
        )
        proposal = skill.propose(perception, None)

        self.assertEqual(proposal.action.kind, "grab")
        self.assertEqual(proposal.action.target, (1.0, 0.0))
        self.assertEqual(proposal.explanation["skipped"], [])

    def test_grab_is_never_aimed_at_a_shelter(self):
        # [ru] Ближайший объект — укрытие, в котором бот стоит: «схватить укрытие»
        #      невозможный выбор, он и раньше загонял бота в тупик на 13 шагов.
        # [en] The nearest object is the shelter the body stands in: "grab the
        # shelter" is an impossible choice, and it had already trapped the bot for
        # 13 steps.
        skill = self._skill("grab", "explore")
        perception = Perception(
            hunger=1.0,
            position=(7.0, -10.0),
            context={
                "nearby_type": "shelter",
                "nearby_position": (7.0, -10.0),
                "food_position": None,
                "prey_position": None,
            },
        )
        proposal = skill.propose(perception, None)

        self.assertEqual(proposal.action.kind, "explore")
        self.assertIn("grab", proposal.explanation["skipped"])

    def test_predictor_stays_silent_when_nothing_is_executable(self):
        genome = BotGenome.default()
        genome.predictor = biased_predictor(
            "flee", "hide", actions=["flee", "hide"]
        ).to_dict()
        skill = PredictorSkill(skill_spec(genome, "instinct"), genome)
        proposal = skill.propose(Perception(threat=0.0, shelter_available=0.0, context={}), None)

        self.assertIsNone(proposal)


# ------------------------------------------------------------------ universe
def _mini_scenario(*, seed: int = 806857, max_steps: int = 120) -> Universe:
    """[ru] Мини-сценарий: костёр на пути, укрытие в стороне, хищник рядом.
    [en] A mini scenario: a campfire in the way, a shelter to the side, a predator
    nearby."""
    universe = Universe(UniverseConfig(seed=seed, max_steps=max_steps))
    universe.add_fire(1, -3, radius=1.0)
    universe.add_shelter(3, -2)
    universe.add_predator(-3, -2)
    universe.add_bot(Bot(BotGenome.default(), GridBody(-1, -1, heading=2, seed=1)), x=-1, z=-1)
    universe.execute("start")
    return universe


class UniverseFireShelterTests(unittest.TestCase):
    def test_shelter_heals_the_bot_every_step(self):
        universe = Universe(UniverseConfig(seed=806857, max_steps=120))
        bot = Bot(BotGenome.default(), GridBody(8, -8, heading=0, seed=1, health=40.0))
        universe.add_bot(bot, x=8, z=-8)
        universe.add_shelter(8, -8)

        universe._update_shelter_recovery()
        self.assertAlmostEqual(bot.body.health, 50.0)
        universe._update_shelter_recovery()
        self.assertAlmostEqual(bot.body.health, 60.0)
        metrics = universe.metrics()
        self.assertGreaterEqual(metrics["sheltered_steps"], 2)
        self.assertGreaterEqual(metrics["healed_in_shelter"], 1)

    def test_full_health_in_a_shelter_only_counts_the_step(self):
        universe = Universe(UniverseConfig(seed=5, max_steps=20))
        bot = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        universe.add_bot(bot, x=0, z=0)
        universe.add_shelter(0, 0)

        universe._update_shelter_recovery()
        self.assertEqual(bot.body.health, 100.0)
        self.assertGreaterEqual(universe.metrics()["sheltered_steps"], 1)
        self.assertEqual(universe.metrics()["healed_in_shelter"], 0.0)

    def test_shelter_blocks_fire_damage_and_damage_is_counted(self):
        universe = Universe(UniverseConfig(seed=2, max_steps=20))
        sheltered = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        exposed = Bot(BotGenome.default(), GridBody(2, 0, heading=0, seed=1))
        universe.add_bot(sheltered, x=0, z=0)
        universe.add_bot(exposed, x=2, z=0)
        universe.add_shelter(0, 0)
        universe.add_fire(1, 0, radius=1.0)

        universe._update_objects()
        self.assertEqual(sheltered.body.health, 100.0)
        self.assertLess(exposed.body.health, 100.0)
        self.assertGreater(universe.metrics()["fire_damage_taken"], 0.0)

    def test_sheltered_bot_is_not_hunted(self):
        hunted = Universe(UniverseConfig(seed=3, max_steps=20))
        prey = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        hunted.add_bot(prey, x=0, z=0)
        hunted.add_predator(0, 1)
        hunted._update_objects()
        self.assertLess(prey.body.health, 100.0)

        hidden = Universe(UniverseConfig(seed=3, max_steps=20))
        hider = Bot(BotGenome.default(), GridBody(0, 0, heading=0, seed=1))
        hidden.add_bot(hider, x=0, z=0)
        hidden.add_shelter(0, 0)
        hidden.add_predator(0, 1)
        hidden._update_objects()
        self.assertEqual(hider.body.health, 100.0)
        self.assertFalse(hidden.metrics()["predator_struck"])

    def test_bot_avoids_fire_cells_and_reaches_the_shelter(self):
        universe = _mini_scenario()
        bot = universe.bots[0]

        burn_zone_visited = False
        shelter_visited = False
        for _ in range(40):
            universe.step()
            if math.hypot(bot.body.x - 1.0, bot.body.z + 3.0) <= 1.5:
                burn_zone_visited = True
            if bot.body._in_shelter():
                shelter_visited = True

        self.assertFalse(burn_zone_visited, "the bot must never stand in a burn zone")
        self.assertTrue(shelter_visited, "a hunted bot must reach the shelter")
        self.assertEqual(bot.body.health, 100.0)
        self.assertEqual(universe.metrics()["fire_damage_taken"], 0.0)

    def test_evolution_score_penalises_burns_and_rewards_shelter(self):
        from agi_evolution.applications.evolution.evolve import _score_universe

        class _Stub:
            def __init__(self, metrics: Dict[str, Any]) -> None:
                self._metrics = dict(metrics)
                self.state = "finished"
                self.success = False

            def metrics(self) -> Dict[str, Any]:
                return dict(self._metrics)

        base = {
            "alive": 1,
            "food_collected": 1,
            "explored_cells": 10,
            "steps_survived": 10,
            "prey_caught": 0,
            "food_eaten": 0,
            "actions": 10,
            "goal_reached": 0,
            "predators_killed": 0,
        }
        clean = _score_universe(_Stub(base), None)
        burnt = _score_universe(_Stub(dict(base, fire_damage_taken=40.0)), None)
        sheltered = _score_universe(_Stub(dict(base, sheltered_steps=20, healed_in_shelter=3)), None)

        self.assertLess(burnt, clean)
        self.assertGreater(sheltered, clean)


class PredatorDistanceTests(unittest.TestCase):
    """[ru] Расстояния хищника: клетка под его следующим ходом («дверь»), и
         дистанция, после которой прятаться уже не от кого.
     [en] Predator geometry: the cell covered by his next blow (the "door"), and
     the distance past which there is nobody left to hide from."""

    def test_door_and_danger_range_follow_the_body_size(self):
        body = GridBody(0, 0, heading=0, seed=1)
        # step 1.0, vision 5.0 -> the door is one body stride plus a cell, the
        # danger zone is four cells.
        self.assertAlmostEqual(body._door_reach(), 2.0)
        self.assertAlmostEqual(body._danger_range(), 4.0)
        self.assertAlmostEqual(body._predator_reach(True), body._door_reach())
        self.assertAlmostEqual(body._predator_reach(False), body._danger_range())

    def test_walks_into_the_blow_only_covers_the_predators_next_step(self):
        world = TestWorld([predator(0, 2)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)

        self.assertTrue(body._walks_into_the_blow(world, 0.0, 1.0), "the cell he steps into")
        self.assertTrue(body._walks_into_the_blow(world, 1.0, 1.0), "the diagonal he also reaches")
        self.assertFalse(body._walks_into_the_blow(world, 0.0, -1.0), "away from him")
        self.assertFalse(body._walks_into_the_blow(world, 2.0, 0.0), "out of his stride")
        self.assertTrue(body._predator_blocks(world, 0.0, 1.0))
        self.assertFalse(body._predator_blocks(world, 2.0, 1.0))

    def test_visible_predators_never_come_from_memory(self):
        # [ru] Хищник — существо подвижное: то, где его видели раньше, не должно
        #      рисовать несуществующую угрозу. Клетки тела это видит на самом деле.
        # [en] A predator moves: remembering where he once was must not conjure a
        # threat that is not there.
        world = TestWorld([predator(9, 0)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.map_memory.record_object(9, 0, "predator")
        body.sense(world)

        self.assertEqual(body._known_predators(world), [])

    def test_shelter_hysteresis_holds_while_the_predator_is_close(self):
        world = TestWorld([shelter(0, 0), predator(0, 3)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)
        self.assertTrue(body._shelter_locked(world))

        world.objects[1].z = 9.0
        body._object_cache = {}
        body.sense(world)
        self.assertFalse(body._shelter_locked(world), "he lost sight of the bot")

    def test_shelter_hold_refuses_the_door_but_keeps_the_bot_alive(self):
        world = TestWorld([shelter(0, 0), predator(0, 2)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)
        result = body._shelter_hold(world)

        self.assertTrue(result["success"])
        self.assertEqual(result["reason"], "safe_in_shelter")
        self.assertEqual((body.x, body.z), (0.0, 0.0))
        self.assertTrue(body._in_shelter())

        # [ru] Когда угроза ушла далеко, дом перестаёт быть камерой: тело выходит
        #      и продолжает жить — есть, исследовать, идти к цели.
        # [en] Once the threat is far away the house stops being a cell: the body
        # comes out and goes back to living — eating, exploring, heading for the goal.
        world.objects[1].z = 9.0
        body._object_cache = {}
        body.last_move_dir = None
        body.sense(world)
        result = body._move_away(world, (0.0, 9.0), 2)
        self.assertTrue(result["success"])
        self.assertNotEqual(result["reason"], "safe_in_shelter")
        self.assertNotEqual((body.x, body.z), (0.0, 0.0))


class ApproachRiskTests(unittest.TestCase):
    """[ru] Аккуратность подхода: рывок обрывается под клеткой, куда хищник
         наступит следующим шагом, но парализовать тело не имеет права.
     [en] Approach caution: a run breaks before the cell the predator will step
     into, yet it must never paralyse the body."""

    def test_run_toward_the_goal_breaks_under_the_blow(self):
        world = TestWorld([predator(4, 0)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)
        result = body._move_toward(world, (3.0, 0.0), 2)

        # [ru] Клетка (2,0) — ровно под его следующим шагом: два шага в один рывок
        #      означали бы подставить себя, поэтому тело идёт одну клетку.
        # [en] Cell (2,0) lies exactly under his next step: covering it in one run
        # would offer the body to him, so the body takes a single cell.
        self.assertTrue(result["success"], result["reason"])
        self.assertEqual((body.x, body.z), (1.0, 0.0))

    def test_run_is_full_when_the_predator_stays_out_of_reach(self):
        world = TestWorld([predator(6, 0)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)
        result = body._move_toward(world, (3.0, 0.0), 2)

        self.assertTrue(result["success"], result["reason"])
        self.assertEqual((body.x, body.z), (2.0, 0.0))

    def test_entering_a_shelter_is_never_treated_as_the_blow(self):
        world = TestWorld([shelter(0, 1), predator(0, 3)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.sense(world)

        self.assertFalse(body._predator_blocks(world, 0.0, 1.0))
        self.assertFalse(body._walks_into_the_blow(world, 0.0, 1.0))


class FleeGeometryTests(unittest.TestCase):
    """[ru] Геометрия бегства: укрытие как цель побега, клещи из двух хищников,
         тупик и полностью зажатое тело.
     [en] Flee geometry: a shelter as the escape goal, a two-predator pincer, a
     dead end, and a body squeezed from every side."""

    def test_distant_shelter_is_not_the_escape_goal(self):
        # [ru] Дом через всю карту означает пробежать мимо хищника: такое укрытие
        #      целью побега не становится, тело просто набирает дистанцию.
        # [en] A home on the far side of the map means sprinting past the predator:
        # such a shelter does not become the escape goal, the body only gains distance.
        world = TestWorld([shelter(9, 0)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.map_memory.record_object(9, 0, "shelter")
        body.sense(world)
        body._move_away(world, (0.0, -2.0), 2)

        self.assertEqual((body.x, body.z), (0.0, 2.0), "ran from the threat, not toward the house")

    def test_known_nearby_shelter_becomes_the_escape_goal(self):
        world = TestWorld([shelter(6, 0)])
        body = GridBody(0, 0, heading=0, seed=1)
        body.map_memory.record_object(6, 0, "shelter")
        body.sense(world)
        body._move_away(world, (0.0, -2.0), 2)

        self.assertEqual((body.x, body.z), (2.0, 0.0), "ran home instead of just away")

    def test_flee_escapes_every_visible_predator_at_once(self):
        # [ru] Тело стоит между двумя хищниками. Северный и южный ходы отдаляют от
        #      одного и подводят к другому — это и есть клещи. Тело выбирает тот
        #      ход, который увеличивает дистанцию до ближайшего из всех видимых.
        # [en] The body stands between two predators. Running north backs off the
        # southern one while closing on the northern one, and the other way round —
        # that is the pincer. The body takes the move that increases the distance to
        # the nearest of every predator it sees.
        world = TestWorld([predator(2, 2), predator(2, -2)])
        body = GridBody(3, 0, heading=0, seed=1)
        body.sense(world)
        result = body._move_away(world, (2.0, 2.0), 1)

        self.assertTrue(result["success"], result["reason"])
        self.assertEqual((body.x, body.z), (4.0, 0.0))

    def test_cornered_body_reports_no_free_direction_instead_of_freezing_silently(self):
        world = TestWorld(
            [
                predator(2, -1),
                WorldObject(1, 0, "rock", radius=0.6),
                WorldObject(2, 1, "rock", radius=0.6),
            ],
            size=4,
        )
        body = GridBody(2, 0, heading=0, seed=1)
        body.sense(world)
        result = body._move_away(world, (2.0, -1.0), 2)

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "no_free_direction")
        self.assertEqual((body.x, body.z), (2.0, 0.0))

    def test_dead_end_is_not_safety_when_the_predator_is_close(self):
        world = TestWorld(
            [predator(1, 3), WorldObject(3, -2, "rock", radius=0.6)], size=8
        )
        body = GridBody(3, 0, heading=0, seed=1)
        body.sense(world)
        result = body._move_away(world, (1.0, 3.0), 2)

        # [ru] На полклетки дальше, но в тупике — тело стоит там, пока хищник
        #      подходит. Оно выбирает направление с простором впереди.
        # [en] Half a cell farther but into a dead end — that is where the body
        # stands while the predator closes. It takes the direction with room ahead.
        self.assertTrue(result["success"], result["reason"])
        self.assertEqual((body.x, body.z), (1.0, 0.0))

    def test_shelter_is_the_one_dead_end_that_saves(self):
        world = TestWorld(
            [predator(1, 3), WorldObject(3, -2, "rock", radius=0.6), shelter(3, -1)],
            size=8,
        )
        body = GridBody(3, 0, heading=0, seed=1)
        body.sense(world)
        result = body._move_away(world, (1.0, 3.0), 2)

        self.assertTrue(result["success"], result["reason"])
        self.assertEqual((body.x, body.z), (3.0, -1.0))
        self.assertTrue(body._in_shelter())


class MapMemoryAfterGrabTests(unittest.TestCase):
    """[ru] Взятая еда уходит и из карты памяти: иначе «иду к ближайшей известной
         еде» зацикливается на клетке, где еды уже нет.
     [en] Taken food leaves the map memory too: otherwise "go to the nearest known
     food" loops on a cell that has nothing left."""

    def test_grab_forgets_the_food_it_took(self):
        world = TestWorld([food(1, 0), food(1, 1)])
        body = GridBody(0, 0, heading=1, seed=1)
        body.sense(world)
        self.assertEqual(body.map_memory.cells[(1, 0)].objects.get("food"), 1)

        self.assertEqual(body.apply(move("grab"))["reason"], "food_grabbed")
        self.assertIsNone(body.map_memory.cells[(1, 0)].objects.get("food"))
        self.assertEqual(body.map_memory.cells[(1, 0)].food_count, 0)

        # [ru] Соседняя клетка с едой — в памяти: бот видит, что есть ещё.
        # [en] The neighbouring cell still holds food in memory: the bot knows food remains.
        self.assertEqual(body.map_memory.cells[(1, 1)].objects.get("food"), 1)

    def test_map_memory_forgets_food_the_world_no_longer_has(self):
        world = TestWorld([food(1, 0)])
        body = GridBody(0, 0, heading=1, seed=1)
        body.sense(world)
        self.assertEqual(body.map_memory.cells[(1, 0)].objects.get("food"), 1)

        world.objects.remove(world.objects[0])
        body._object_cache = {}
        body.last_move_dir = None
        body.sense(world)
        self.assertIsNone(body.map_memory.cells[(1, 0)].objects.get("food"))

    def test_consume_reports_what_is_left(self):
        memory = GridBody(0, 0, seed=1).map_memory
        memory.record_object(2, 2, "food")
        memory.record_object(2, 2, "food")
        self.assertEqual(memory.consume(2, 2, "food"), 1)
        self.assertEqual(memory.consume(2, 2, "food"), 0)
        self.assertIsNone(memory.cells[(2, 2)].objects.get("food"))
        self.assertEqual(memory.cells[(2, 2)].food_count, 0)


if __name__ == "__main__":
    unittest.main()
