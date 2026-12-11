# agi_evolution/runtime/embodiment/grid_body.py
"""
[ru] Сеточное тело: сенсоры и манипуляторы без психики.
[en] Grid body: sensors and manipulators without a psyche.

It is compatible with the legacy World duck-type API:
  world.is_within_world(x, z)
  world.get_object_at(x, z)
  world.objects
  world.bots
  world.remove_object(obj)

It does not import pygame, numpy or legacy classes.
"""

from __future__ import annotations

import math
import random
from typing import Any, Dict, List, Optional, Tuple

from agi_evolution.domain.values.action import EffectorCommand, Perception
from agi_evolution.cognition.memory.map_memory import MapMemory

DIRECTIONS: Tuple[Tuple[int, int], ...] = ((0, 1), (1, 0), (0, -1), (-1, 0))


def _kind(obj: Any) -> str:
    value = getattr(obj, "type", None)
    if value is None:
        value = obj.__class__.__name__
    return str(value).lower()


def _position(obj: Any) -> Optional[Tuple[float, float]]:
    if isinstance(obj, dict):
        position = obj.get("position")
        if isinstance(position, (tuple, list)) and len(position) == 2:
            return float(position[0]), float(position[1])
        if "x" in obj and "z" in obj:
            return float(obj["x"]), float(obj["z"])
    if hasattr(obj, "x") and hasattr(obj, "z"):
        return float(obj.x), float(obj.z)
    return None


def _active(obj: Any) -> bool:
    return bool(getattr(obj, "active", True))


class GridBody:
    """[ru] Тело для двумерной сетки."""
    """[en] Body for a 2D grid."""

    def __init__(
        self,
        x: float = 0.0,
        z: float = 0.0,
        heading: int = 0,
        *,
        max_hp: int = 100,
        health: Optional[float] = None,
        step_size: float = 1.0,
        run_step_size: float = 2.0,
        move_mode: str = "walk",
        perception_range: float = 5.0,
        vision_range: Optional[float] = None,
        hearing_range: float = 3.0,
        touch_range: float = 1.0,
        smell_range: float = 1.5,
        food_reserve: int = 0,
        seed: Optional[int] = None,
    ) -> None:
        self.x = float(x)
        self.z = float(z)
        self.dir_index = int(heading) % len(DIRECTIONS)
        self.max_hp = max(1, int(max_hp))
        self.health = float(self.max_hp if health is None else health)
        self.alive = self.health > 0
        self.step_size = max(0.1, float(step_size))
        # [ru] Бег перемещает на две клетки за шаг.
        # [en] Running moves two cells per step.
        self.run_step_size = max(self.step_size, float(run_step_size))
        self.move_mode = (
            "run" if str(move_mode or "walk").strip().lower() in ("run", "running", "sprint")
            else "walk"
        )
        self.last_move_mode = "walk"
        # [ru] Направление последнего успешного шага: нужно, чтобы не
        #      разворачиваться назад и не зацикливаться между двумя угрозами.
        # [en] Direction of the last successful step: used to avoid reversing
        #      and looping between two threats.
        self.last_move_dir: Optional[Tuple[int, int]] = None
        # [ru] Роль тела: player или kin. Влияет на доступ в укрытие.
        # [en] Body role: player or kin. Affects shelter access.
        self.role: str = "player"
        # [ru] Память карты: известные клетки, ландшафт, объекты, встречи с хищником.
        # [en] Map memory: known cells, terrain, objects, predator sightings.
        self.map_memory: MapMemory = MapMemory()
        # [ru] perception_range оставлен для совместимости: если vision_range
        #      не задан явно, он становится полем зрения.
        # [en] perception_range is kept for compatibility: when vision_range is
        #      not given explicitly it becomes the vision field.
        self.perception_range = max(0.0, float(perception_range))
        self.vision_range = (
            self.perception_range if vision_range is None else max(0.0, float(vision_range))
        )
        self.hearing_range = max(0.0, float(hearing_range))
        self.touch_range = max(0.0, float(touch_range))
        self.smell_range = max(0.0, float(smell_range))
        self.food_reserve = int(food_reserve)
        self.food_collected = 0
        # [ru] Раздельный инвентарь: фрукты и мясо. food_collected остаётся
        #      суммарным счётчиком для метрик и старых критериев.
        # [en] Separate inventory: fruits and meat. food_collected stays the
        #      total counter used by metrics and legacy criteria.
        self.fruits = 0
        self.meat = 0
        # [ru] Сколько единиц пищи съедено из инвентаря (для метрик и UI).
        # [en] How many food units were eaten from the inventory (metrics/UI).
        self.food_eaten = 0
        self.caught_prey_ids: List[str] = []
        self.visited_nodes: List[Tuple[float, float]] = [(self.x, self.z)]
        self.visited_edges: List[Tuple[Tuple[float, float], Tuple[float, float]]] = []
        self.visited_edges_set = set()
        self.nearby_object: Any = None
        self.nearby_params: Dict[str, Any] = {}
        self.last_sound: Optional[Dict[str, Any]] = None
        self.last_command: Optional[Dict[str, Any]] = None
        # [ru] Сигналы, которые среда подаёт через сеттеры органов чувств.
        # [en] Signals injected by the environment through sensory setters.
        self.external_signals: Dict[str, Dict[str, Any]] = {}
        self.sensation_history: List[Dict[str, Any]] = []
        self._world: Any = None
        self.rng = random.Random(seed) if seed is not None else random

    # ------------------------------------------------------------------ helpers
    @property
    def heading(self) -> Tuple[int, int]:
        return DIRECTIONS[self.dir_index]

    @property
    def visited_count(self) -> int:
        return len(self.visited_nodes)

    @property
    def angle(self) -> float:
        dx, dz = self.heading
        return math.degrees(math.atan2(dz, dx))

    def _in_bounds(self, world: Any, x: float, z: float) -> bool:
        checker = getattr(world, "is_walkable", None)
        if callable(checker):
            return bool(checker(x, z))
        checker = getattr(world, "is_within_world", None)
        if callable(checker):
            return bool(checker(x, z))
        return True

    def _object_at(self, world: Any, x: float, z: float) -> Any:
        getter = getattr(world, "get_object_at", None)
        if callable(getter):
            obj = getter(x, z)
            return None if self._passable_object(obj) else obj
        for obj in getattr(world, "objects", []) or []:
            if not _active(obj):
                continue
            position = _position(obj)
            if position is None:
                continue
            ox, oz = position
            half = float(getattr(obj, "radius", getattr(obj, "size", 0.5)) or 0.5)
            if abs(x - ox) < half and abs(z - oz) < half:
                return None if self._passable_object(obj) else obj
        return None

    def _passable_object(self, obj: Any) -> bool:
        """[ru] Укрытие проходимо только для разрешённых ролей (своих).
        [en] A shelter is passable only for allowed roles (own kin)."""
        if obj is None or _kind(obj) != "shelter":
            return False
        metadata = getattr(obj, "metadata", None) or {}
        allowed = metadata.get("entry_roles") or ["player", "kin"]
        return str(getattr(self, "role", "player")) in allowed


    def _remove_object(self, world: Any, obj: Any) -> None:
        remover = getattr(world, "remove_object", None)
        if callable(remover):
            remover(obj)
            return
        objects = getattr(world, "objects", None)
        if isinstance(objects, list) and obj in objects:
            objects.remove(obj)

    def _summarize(self, obj: Any) -> Dict[str, Any]:
        position = _position(obj) or (self.x, self.z)
        dx = position[0] - self.x
        dz = position[1] - self.z
        kind = _kind(obj)
        danger = 1.0 if kind in ("predator", "fire", "explosion") else 0.0
        return {
            "type": kind,
            "kind": kind,
            "name": getattr(obj, "name", None),
            "x": position[0],
            "z": position[1],
            "position": position,
            "dx": dx,
            "dz": dz,
            "distance": math.hypot(dx, dz),
            "smell": getattr(obj, "smell", None),
            "sound": getattr(obj, "sound", None),
            "image": getattr(obj, "image", None),
            "loudness": float(getattr(obj, "loudness", 0.0) or 0.0),
            "temperature": getattr(obj, "temperature", None),
            "danger_level": float(getattr(obj, "danger_level", danger) or danger),
            "active": _active(obj),
            "object": obj,
        }

    # ------------------------------------------------------------- sensations
    @staticmethod
    def _sensation_value(payload: Any) -> Any:
        if isinstance(payload, dict):
            for key in ("value", "intensity", "strength", "level", "text"):
                if key in payload:
                    return payload[key]
            return None
        return payload

    def receive_sensation(
        self,
        channel: str,
        payload: Any = None,
        *,
        source: Optional[str] = None,
        strength: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        [ru] Сеттер органа чувств: среда подаёт сигнал в тело.
        [en] Sensory setter: the environment injects a signal into the body.

        The signal stays in ``external_signals`` until it is replaced or
        cleared. ``sense`` merges it into the normal perception dictionary.
        """
        name = str(channel or "signal").strip().lower()
        value = self._sensation_value(payload)
        if strength is None and isinstance(payload, dict):
            for key in ("strength", "intensity", "level"):
                candidate = payload.get(key)
                if isinstance(candidate, (int, float)) and not isinstance(candidate, bool):
                    strength = float(candidate)
                    break
        if strength is None and isinstance(value, (int, float)) and not isinstance(value, bool):
            strength = float(value)
        entry = {
            "channel": name,
            "value": value,
            "payload": payload,
            "source": source,
            "strength": strength,
        }
        self.external_signals[name] = entry
        self.sensation_history.append(entry)
        if len(self.sensation_history) > 200:
            del self.sensation_history[:-200]
        return entry

    def clear_sensations(self, channel: Optional[str] = None) -> None:
        if channel is None:
            self.external_signals.clear()
            return
        self.external_signals.pop(str(channel).strip().lower(), None)

    def sensation(self, channel: str) -> Optional[Dict[str, Any]]:
        return self.external_signals.get(str(channel).strip().lower())

    # -------------------------------------------------------------------- senses
    def sense(self, world: Any) -> Perception:
        self._world = world
        objects = [obj for obj in (getattr(world, "objects", []) or []) if _active(obj)]
        # [ru] Все объекты с дистанцией; затем каждое поле фильтрует их само.
        # [en] Every object with distance; each field then filters on its own.
        all_summaries = [self._summarize(obj) for obj in objects]
        summaries: List[Dict[str, Any]] = sorted(
            [item for item in all_summaries if item["distance"] <= self.vision_range],
            key=lambda item: item["distance"],
        )
        smelled: List[Dict[str, Any]] = sorted(
            [
                item for item in all_summaries
                if item.get("smell") and item["distance"] <= self.smell_range
            ],
            key=lambda item: item["distance"],
        )
        heard: List[Dict[str, Any]] = sorted(
            [
                item for item in all_summaries
                if item.get("sound") and item["distance"] <= self.hearing_range
            ],
            key=lambda item: item["distance"],
        )

        adjacent: List[Dict[str, Any]] = []
        for dx, dz in DIRECTIONS:
            x = self.x + dx * self.step_size
            z = self.z + dz * self.step_size
            if not self._in_bounds(world, x, z):
                continue
            obj = self._object_at(world, x, z)
            if obj is not None and _active(obj):
                adjacent.append(self._summarize(obj))
        adjacent.sort(key=lambda item: item["distance"])

        nearby = adjacent[0] if adjacent else (summaries[0] if summaries else None)
        self.nearby_object = nearby.get("object") if nearby else None
        self.nearby_params = {
            key: value for key, value in (nearby or {}).items() if key != "object"
        }

        food = [item for item in summaries if item["kind"] == "food"]
        smelled_food = [item for item in smelled if item["kind"] == "food"]
        prey_seen = [item for item in summaries if item["kind"] == "prey"]
        prey_smelled = [item for item in smelled if item["kind"] == "prey"]
        # [ru] Добыча «под рукой»: прямая или диагональная соседняя клетка.
        # [en] Prey "at hand": an orthogonal or diagonal neighbouring cell.
        prey_adjacent = sorted(
            [
                item
                for item in (prey_seen + prey_smelled)
                if item["distance"] <= self.step_size * 1.5
            ],
            key=lambda item: item["distance"],
        )
        # [ru] Цель сценария: как только она попадает в поле зрения, бот
        #      получает сигнал приближения и может идти к ней.
        # [en] Scenario goal: as soon as it enters the vision field the bot
        #      receives a proximity signal and can move towards it.
        raw_goal = getattr(world, "goal", None)
        goal_position: Optional[Tuple[float, float]] = None
        goal_distance: Optional[float] = None
        if isinstance(raw_goal, (tuple, list)) and len(raw_goal) == 2:
            try:
                goal_position = (float(raw_goal[0]), float(raw_goal[1]))
            except (TypeError, ValueError):
                goal_position = None
        if goal_position is not None:
            goal_distance = math.hypot(
                goal_position[0] - self.x,
                goal_position[1] - self.z,
            )
        goal_vision = (
            1.0
            if goal_distance is not None
            and self.step_size * 0.5 < goal_distance <= self.vision_range
            else 0.0
        )
        # [ru] Цель в соседней клетке: можно войти в неё при первой
        #      возможности, даже если рядом хищник. Сигнал не срабатывает,
        #      когда бот уже стоит на клетке цели, чтобы не топтаться на месте.
        # [en] Goal in the adjacent cell: step in at the first opportunity,
        #      even if a predator is nearby. The signal is off once the bot
        #      already stands on the goal, so it does not hover in place.
        goal_adjacent = (
            1.0
            if goal_distance is not None
            and self.step_size * 0.5 < goal_distance <= self.step_size * 1.5
            else 0.0
        )
        seen_predators = [item for item in summaries if item["kind"] == "predator"]
        predators = list(seen_predators)
        known_predator_ids = {id(item.get("object")) for item in predators}
        for item in heard + smelled:
            if item["kind"] != "predator":
                continue
            if id(item.get("object")) in known_predator_ids:
                continue
            known_predator_ids.add(id(item.get("object")))
            predators.append(item)
        predators.sort(key=lambda item: item["distance"])
        fires = [item for item in summaries if item["kind"] in ("fire", "explosion")]
        other_bots: List[Dict[str, Any]] = []
        for other in getattr(world, "bots", []) or []:
            # [ru] Пропускаем собственного бота (world.bots хранит Bot, а не тело).
            # [en] Skip our own bot (world.bots holds Bots, not the body).
            if other is self or getattr(other, "body", None) is self:
                continue
            position = _position(other)
            if position is None:
                continue
            dx = position[0] - self.x
            dz = position[1] - self.z
            distance = math.hypot(dx, dz)
            if distance > self.vision_range:
                continue
            other_bots.append({
                "type": "bot",
                "bot": other,
                "position": position,
                "distance": distance,
                "health": float(getattr(other, "health", 0) or 0),
                "food_reserve": int(getattr(other, "food_reserve", 0) or 0),
            })

        injured = [
            item for item in other_bots
            if item["health"] < 30 and item["distance"] < min(5.0, self.vision_range)
        ]
        if predators:
            event = "встреча с хищником"
        elif food:
            event = "встреча с едой"
        elif fires:
            event = "рядом огонь"
        elif heard:
            event = f"слышен звук: {heard[0].get('sound')}"
        elif injured:
            event = "встреча с раненым соплеменником"
        elif summaries:
            event = f"рядом объект: {summaries[0]['kind']}"
        else:
            event = "пусто"

        health_ratio = self.health / max(1.0, float(self.max_hp))
        # [ru] Голод: сигнал для рефлекса еды. Он ненулевой, только когда
        #      здоровье ниже максимума и в инвентаре есть собранная пища.
        # [en] Hunger: signal for the eat reflex. It is non-zero only when
        #      health is below max and the inventory holds collected food.
        edible_food = max(self.food_reserve, self.fruits + self.meat)
        hunger = (
            max(0.0, 1.0 - health_ratio)
            if edible_food > 0 and self.health < self.max_hp
            else 0.0
        )
        # [ru] Признак укрытия: бот внутри жилища, недоступен хищнику/огню,
        #      запас еды там неограничен.
        # [en] Shelter flag: the bot is inside a home, safe from the predator
        #      and fire, with unlimited food.
        in_shelter = 1.0 if self._in_shelter() else 0.0
        # [ru] Рядом другой бот/соплеменник (в поле зрения).
        # [en] Another bot/kinsman is nearby (within vision).
        kin_nearby = 1.0 if other_bots else 0.0
        # [ru] Огонь — контактная опасность: он не блокирует поведение на
        #      расстоянии, пока Universe не передаст ожог (touch_heat).
        # [en] Fire is a contact hazard: it does not stall distant behaviour
        #      until the Universe reports a burn (touch_heat).
        threat = 1.0 if predators else 0.0
        novelty = 0.5 if summaries else 0.2
        food_adjacent = any(
            item["distance"] <= min(self.smell_range, self.step_size * 1.5)
            for item in smelled_food
        )
        loud_levels = [
            float(item["loudness"]) if float(item["loudness"]) > 0.0 else 0.3
            for item in heard
        ]
        loudness = max(loud_levels or [0.0])
        touch_heat = max(
            [
                min(1.0, float(item.get("temperature") or 0.0) / 800.0)
                for item in adjacent
                if item["kind"] in ("fire", "explosion")
            ]
            or [0.0]
        )
        images = [item["image"] for item in summaries if item.get("image")]
        voices = [item["sound"] for item in heard if item.get("sound")]
        sound_position = heard[0]["position"] if heard else None
        threat_position = predators[0]["position"] if predators else None
        if threat_position is None and fires:
            threat_position = fires[0]["position"]
        if threat_position is None and (heard or adjacent):
            threat_position = (heard[0]["position"] if heard else adjacent[0]["position"])
        perception = Perception({
            "vision": 1.0 if summaries else 0.0,
            "smell": 1.0 if smelled else 0.0,
            "sound": loudness,
            "hearing": 1.0 if heard else 0.0,
            "loud_sound": loudness,
            "touch": 1.0 if adjacent else 0.0,
            "food_smell": 1.0 if food_adjacent else 0.0,
            "food_detected": 1.0 if food else 0.0,
            "prey_smell": 1.0 if prey_smelled else 0.0,
            "prey_vision": 1.0 if prey_seen else 0.0,
            "prey_adjacent": 1.0 if prey_adjacent else 0.0,
            "goal_vision": goal_vision,
            "goal_adjacent": goal_adjacent,
            "goal_reached": (
                1.0
                if goal_distance is not None
                and goal_distance <= max(0.5, self.step_size * 0.5)
                else 0.0
            ),
            "predator_smell": 1.0 if predators else 0.0,
            "predator_vision": 1.0 if seen_predators else 0.0,
            "predator_sound": 1.0 if any(
                item["kind"] == "predator" for item in heard
            ) else 0.0,
            "fire_temperature": min(
                1.0,
                max(
                    [float(item.get("temperature") or 0.0) / 800.0 for item in fires] or [0.0]
                ),
            ),
            "touch_heat": touch_heat,
            "images": images,
            "image": images[0] if images else None,
            "voices": voices,
            "health_ratio": health_ratio,
            "hunger": hunger,
            "food_inventory": float(edible_food),
            "in_shelter": in_shelter,
            "kin_nearby": kin_nearby,
            "threat": threat,
            "novelty": novelty,
            "event_description": event,
            "position": (self.x, self.z),
            "objects": summaries,
            "heard": heard,
            "smelled": smelled,
            "context": {
                "event_description": event,
                "nearby_object": self.nearby_params or None,
                "nearby_type": (nearby or {}).get("kind"),
                "nearby_position": (nearby or {}).get("position"),
                "nearby_distance": (nearby or {}).get("distance"),
                "threat_position": threat_position,
                "food_position": food[0]["position"] if food else None,
                "prey_position": (
                    prey_adjacent[0]["position"]
                    if prey_adjacent
                    else prey_seen[0]["position"]
                    if prey_seen
                    else None
                ),
                "prey_adjacent": bool(prey_adjacent),
                "goal_position": goal_position,
                "goal_distance": goal_distance,
                "goal_vision": goal_vision,
                "goal_adjacent": bool(goal_adjacent),
                "sound_position": sound_position,
                "heard": heard,
                "smelled": smelled,
                "images": images,
                "voices": voices,
                "other_bots": other_bots,
                "position": (self.x, self.z),
                "health": self.health,
                "health_ratio": health_ratio,
                "hunger": hunger,
                "food_inventory": float(edible_food),
                "in_shelter": in_shelter,
                "max_hp": self.max_hp,
                "food_reserve": self.food_reserve,
                "food_collected": self.food_collected,
                "fruits": self.fruits,
                "meat": self.meat,
                "food_eaten": self.food_eaten,
                "visited_count": len(self.visited_nodes),
                "heading": self.heading,
                "step_size": self.step_size,
                "run_step_size": self.run_step_size,
                "move_mode": self.move_mode,
                "vision_range": self.vision_range,
                "hearing_range": self.hearing_range,
                "touch_range": self.touch_range,
                "smell_range": self.smell_range,
                "task": getattr(world, "task", None),
                "goal": getattr(world, "goal", None),
            },
        })
        # [ru] Обновляем память карты: посещённая клетка и объекты в поле зрения.
        # [en] Update map memory: the visited cell and objects within vision.
        if self.map_memory is not None:
            self.map_memory.update_from_world(
                world,
                self.x,
                self.z,
                self.vision_range,
                step=int(getattr(world, "step_index", 0) or 0),
            )
            summary = self.map_memory.summary()
            perception["known_cells"] = float(summary["known_cells"])
            perception["known_visited_cells"] = float(summary["visited_cells"])
            perception["known_predator_cells"] = float(summary["known_predator_cells"])
            context = perception.get("context")
            if isinstance(context, dict):
                food_near = self.map_memory.nearest("food", self.x, self.z)
                shelter_near = self.map_memory.nearest("shelter", self.x, self.z)
                context["nearest_known_food"] = (
                    (food_near[0], food_near[1]) if food_near else None
                )
                context["nearest_known_shelter"] = (
                    (shelter_near[0], shelter_near[1]) if shelter_near else None
                )
                context["nearest_known_food_distance"] = (
                    food_near[2] if food_near else None
                )
        self._merge_external_signals(perception)
        return perception

    def _merge_external_signals(self, perception: Perception) -> None:
        """[ru] Влить сигналы среды в восприятие."""
        """[en] Merge environment-injected signals into perception."""
        if not self.external_signals:
            perception["external_signals"] = {}
            return
        external = {
            name: dict(entry) for name, entry in self.external_signals.items()
        }
        perception["external_signals"] = external
        context = perception.get("context")
        if not isinstance(context, dict):
            context = {}
            perception["context"] = context
        scalar_channels = ("vision", "smell", "sound", "touch")
        threat_position = context.get("threat_position")
        # [ru] Приоритет источника угрозы: хищник важнее огня, огонь важнее
        #      обычного звука/касания. Иначе пакет ожога мог бы заменить
        #      цель побега с хищника на костёр.
        # [en] Threat-source priority: predator beats fire, fire beats an
        #      ordinary sound/touch packet. Otherwise a burn packet could
        #      replace the flee target from a predator with a campfire.
        threat_priority = -1
        if threat_position is not None:
            if (
                perception.signal("predator_vision", 0.0) > 0.0
                or perception.signal("predator_smell", 0.0) > 0.0
                or perception.signal("predator_sound", 0.0) > 0.0
            ):
                threat_priority = 3
            elif (
                perception.signal("fire_temperature", 0.0) > 0.0
                or perception.signal("touch_heat", 0.0) > 0.0
            ):
                threat_priority = 2
            else:
                threat_priority = 1
        sound_position = context.get("sound_position")
        touch_position = None
        merged_signals: Dict[str, float] = {}
        for name, entry in external.items():
            payload = entry.get("payload")
            value = entry.get("value")
            strength = entry.get("strength")
            if name in scalar_channels:
                boost = strength if strength is not None else value
                if isinstance(boost, (int, float)) and not isinstance(boost, bool):
                    current = perception.get(name, 0.0)
                    current = float(current) if isinstance(current, (int, float)) else 0.0
                    perception[name] = max(current, float(boost))
            elif (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and isinstance(perception.get(name), (int, float))
            ):
                perception[name] = max(float(perception[name]), float(value))
            if name in ("event", "event_description") and isinstance(value, str) and value:
                perception["event_description"] = value
                context["event_description"] = value
            context[f"external_{name}"] = value if value is not None else payload
            if name == "greeting":
                # [ru] Приветствие соплеменника: фиксируем пиктограмму вида и
                #      НЕ трактуем как угрозу/объект.
                # [en] Kinsman greeting: record the appearance pictogram and do
                #      NOT treat it as a threat/object.
                greeting = payload if isinstance(payload, dict) else {}
                perception["greeting"] = 1.0
                context["greeting_appearance"] = greeting.get("appearance")
                context["greeting_bot_id"] = greeting.get("bot_id")
                context["greeting_role"] = greeting.get("role")
                continue
            if not isinstance(payload, dict):
                continue

            # [ru] Агрегированный пакет от Universe: список объектов канала.
            # [en] Aggregated Universe packet: a list of channel items.
            items = payload.get("items")
            if not isinstance(items, list):
                items = [payload]
            for item in items:
                if not isinstance(item, dict):
                    continue
                signals = item.get("signals")
                if isinstance(signals, dict):
                    signal_map = signals
                else:
                    signal = item.get("signal")
                    signal_map = {signal: item.get("value")} if signal else {}
                for signal_name, signal_value in signal_map.items():
                    if not isinstance(signal_value, (int, float)) or isinstance(signal_value, bool):
                        continue
                    key = str(signal_name)
                    current = perception.get(key)
                    numeric = float(signal_value)
                    if isinstance(current, str):
                        # [ru] Текстовые значения (например, image) не
                        #      затираются числовым маркером пакета.
                        # [en] Textual values (for example, image) are not
                        #      overwritten by the packet's numeric marker.
                        continue
                    if not isinstance(current, (int, float)) or isinstance(current, bool):
                        perception[key] = numeric
                    else:
                        perception[key] = max(float(current), numeric)
                    merged_signals[key] = max(merged_signals.get(key, 0.0), numeric)
                position = item.get("position")
                if not isinstance(position, (tuple, list)) or len(position) != 2:
                    continue
                pos = (float(position[0]), float(position[1]))
                kind = str(item.get("kind") or "")
                if name == "sound" and sound_position is None:
                    sound_position = pos
                if name == "touch" and touch_position is None:
                    touch_position = pos
                if name == "vision" and kind == "predator":
                    # [ru] Явный сигнал от Universe: хищник виден.
                    # [en] Explicit Universe signal: a predator is visible.
                    perception["predator_vision"] = 1.0
                if name == "goal":
                    # [ru] Universe сообщил о приближении к цели.
                    # [en] Universe reported that the goal is close/visible.
                    current = perception.get("goal_vision", 0.0)
                    current = float(current) if isinstance(current, (int, float)) else 0.0
                    perception["goal_vision"] = max(current, 1.0)
                    context["goal_position"] = pos
                    if isinstance(item.get("distance"), (int, float)):
                        context["goal_distance"] = float(item["distance"])
                priority = (
                    3
                    if kind == "predator"
                    else 2
                    if kind in ("fire", "explosion")
                    else 1
                    if name in ("sound", "touch")
                    else 0
                )
                if priority > threat_priority:
                    threat_position = pos
                    threat_priority = priority
                if kind in ("predator", "fire", "explosion") or name in ("sound", "touch"):
                    context.setdefault("source_position", pos)
        if merged_signals:
            context["external_signal_values"] = merged_signals
        if threat_position is not None:
            context["threat_position"] = threat_position
        if sound_position is not None:
            context["sound_position"] = sound_position
        if touch_position is not None:
            context["touch_position"] = touch_position
        context["external_signals"] = external

    # ------------------------------------------------------------------ effectors
    def _damage(self, amount: float) -> None:
        self.health = max(0.0, self.health - float(amount))
        if self.health <= 0:
            self.alive = False

    def _move(self, world: Any, sign: float = 1.0) -> Dict[str, Any]:
        return self._move_cells(world, sign, 1)

    def _move_cells(self, world: Any, sign: float = 1.0, cells: int = 1) -> Dict[str, Any]:
        """[ru] Пройти до ``cells`` клеток за один шаг (ходьба = 1, бег = 2)."""
        """[en] Traverse up to ``cells`` cells in one step (walk = 1, run = 2)."""
        if not self.alive:
            return {"success": False, "reason": "dead", "effects": {}}
        steps = max(1, int(cells))
        moved = 0
        damage = 0.0
        for _ in range(steps):
            dx, dz = self.heading
            next_x = self.x + dx * self.step_size * sign
            next_z = self.z + dz * self.step_size * sign
            if not self._in_bounds(world, next_x, next_z):
                if moved == 0:
                    # [ru] Упёрлись в край карты — меняем направление.
                    # [en] Hit the map edge — change direction.
                    heading = self._turn_to_open_side(world)
                    return {
                        "success": False,
                        "reason": "out_of_bounds",
                        "effects": {"heading": heading, "turned": True},
                    }
                break
            obj = self._object_at(world, next_x, next_z)
            if obj is not None:
                kind = _kind(obj)
                if kind in ("predator", "fire", "explosion"):
                    self._damage(5.0)
                    damage += 5.0
                    if moved == 0:
                        heading = self._turn_to_open_side(world)
                        return {
                            "success": False,
                            "reason": f"blocked_by_{kind}",
                            "effects": {"damage": 5.0, "heading": heading, "turned": True},
                        }
                    break
                if moved == 0:
                    # [ru] Упёрлись в препятствие — поворачиваем в свободную
                    #      сторону, а не топчемся на месте.
                    # [en] Blocked by an obstacle — turn to a free side instead
                    #      of shuffling in place.
                    heading = self._turn_to_open_side(world)
                    return {
                        "success": False,
                        "reason": f"blocked_by_{kind}",
                        "effects": {"heading": heading, "turned": True},
                    }
                break
            self.visited_edges.append(((self.x, self.z), (next_x, next_z)))
            edge = tuple(sorted(((self.x, self.z), (next_x, next_z))))
            self.visited_edges_set.add(edge)
            self.x, self.z = next_x, next_z
            self.visited_nodes.append((self.x, self.z))
            moved += 1
        if moved > 0:
            self.last_move_dir = (int(dx), int(dz))
        effects: Dict[str, Any] = {
            "distance": self.step_size * moved,
            "cells": moved,
            "position": (self.x, self.z),
        }
        if damage:
            effects["damage"] = damage
        return {"success": moved > 0, "reason": "moved", "effects": effects}

    def _clear_cells(self, world: Any, dx: float, dz: float, limit: int) -> int:
        """[ru] Сколько клеток свободно в направлении (dx, dz)."""
        """[en] How many cells are free in the (dx, dz) direction."""
        clear = 0
        for index in range(1, max(1, int(limit)) + 1):
            x = self.x + dx * self.step_size * index
            z = self.z + dz * self.step_size * index
            if world is not None:
                if not self._in_bounds(world, x, z):
                    break
                if self._object_at(world, x, z) is not None:
                    break
            clear += 1
        return clear

    def _turn_to_open_side(self, world: Any, look: int = 3) -> Tuple[int, int]:
        """[ru] Повернуть в сторону (влево/вправо), где больше свободного
        пути. Уперевшись в препятствие, бот меняет направление, а не
        повторяет «шаг вперёд — шаг назад».
        """
        """[en] Turn to the side (left/right) with more free path. Blocked by
        an obstacle, the bot changes direction instead of repeating
        "step forward — step back"."""
        best_index = (self.dir_index + 1) % len(DIRECTIONS)
        best_clear = -1
        for offset in (-1, 1):
            index = (self.dir_index + offset) % len(DIRECTIONS)
            dx, dz = DIRECTIONS[index]
            clear = self._clear_cells(world, dx, dz, max(1, int(look)))
            if clear > best_clear:
                best_clear = clear
                best_index = index
        self.dir_index = best_index
        return self.heading

    def _move_away(self, world: Any, target: Any = None, cells: int = 1) -> Dict[str, Any]:
        """[ru] Отойти от цели по самому свободному направлению.

        Прямое противоположное направление может быть занято камнем,
        водой или другим объектом. В этом случае тело выбирает другое
        доступное направление, которое увеличивает дистанцию до угрозы.
        """
        """[en] Move away from the target along the freest direction.

        The direct opposite direction may be blocked by a rock, water or
        another object. In that case the body picks another available
        direction that increases the distance from the threat.
        """
        if not self.alive:
            return {"success": False, "reason": "dead", "effects": {}}
        limit = max(1, int(cells))
        if isinstance(target, (tuple, list)) and len(target) == 2:
            try:
                target_position = (float(target[0]), float(target[1]))
            except (TypeError, ValueError):
                target_position = None
        else:
            target_position = _position(target)

        current_dx, current_dz = self.heading
        if target_position is None:
            away_dx, away_dz = -current_dx, -current_dz
        else:
            away_dx = self.x - target_position[0]
            away_dz = self.z - target_position[1]

        best: Optional[Tuple[Tuple[float, int, float], int, int]] = None
        # [ru] Обратное направление (назад в предыдущую клетку) держим в
        #      резерве: если между ботом и угрозой есть другой свободный путь,
        #      бот меняет направление, а не разворачивается и не зацикливается
        #      «шаг туда — шаг назад» между двумя угрозами или у стены.
        # [en] The reverse direction (back into the previous cell) is kept in
        #      reserve: when another path is free the bot changes direction
        #      instead of reversing and looping "step there — step back"
        #      between two threats or against a wall.
        reverse: Optional[Tuple[int, int]] = None
        if self.last_move_dir is not None:
            reverse = (-int(self.last_move_dir[0]), -int(self.last_move_dir[1]))
        reverse_best: Optional[Tuple[Tuple[float, int, float], int, int]] = None
        for index, (dx, dz) in enumerate(DIRECTIONS):
            clear = self._clear_cells(world, dx, dz, limit)
            if clear <= 0:
                continue
            final_x = self.x + dx * self.step_size * clear
            final_z = self.z + dz * self.step_size * clear
            if target_position is None:
                score = (
                    float(dx * away_dx + dz * away_dz),
                    clear,
                    float(dx * away_dx + dz * away_dz),
                )
            else:
                distance = math.hypot(
                    final_x - target_position[0],
                    final_z - target_position[1],
                )
                score = (
                    distance,
                    clear,
                    float(dx * away_dx + dz * away_dz),
                )
            if reverse is not None and (int(dx), int(dz)) == reverse:
                if reverse_best is None or score > reverse_best[0]:
                    reverse_best = (score, index, clear)
                continue
            if best is None or score > best[0]:
                best = (score, index, clear)

        if best is None:
            best = reverse_best
        if best is None:
            self.dir_index = (self.dir_index + 2) % len(DIRECTIONS)
            return {
                "success": False,
                "reason": "no_free_direction",
                "effects": {"heading": self.heading},
            }

        _, index, clear = best
        self.dir_index = index
        result = self._move_cells(world, 1.0, clear)
        effects = result.setdefault("effects", {})
        effects["direction"] = self.heading
        effects["escape_target"] = target_position
        return result

    def _move_toward(self, world: Any, target: Any = None, cells: int = 1) -> Dict[str, Any]:
        """[ru] Приблизиться к цели по самому выгодному свободному направлению.

        Прямое направление может быть занято препятствием. Тело перебирает
        четыре направления и выбирает то, которое после хода даёт наименьшую
        дистанцию до цели, предпочитая более свободные пути.
        """
        """[en] Approach the target along the best free direction.

        The direct direction may be blocked. The body scans the four directions
        and picks the one that yields the smallest distance to the target after
        the move, preferring clearer paths.
        """
        if not self.alive:
            return {"success": False, "reason": "dead", "effects": {}}
        limit = max(1, int(cells))
        if isinstance(target, (tuple, list)) and len(target) == 2:
            try:
                target_position: Optional[Tuple[float, float]] = (
                    float(target[0]),
                    float(target[1]),
                )
            except (TypeError, ValueError):
                target_position = None
        else:
            target_position = _position(target)
        if target_position is None:
            return {"success": False, "reason": "no_target", "effects": {}}
        if math.hypot(self.x - target_position[0], self.z - target_position[1]) <= self.step_size * 0.5:
            # [ru] Уже на месте: не топтаться и не сходить с цели.
            # [en] Already there: do not shuffle or step off the target.
            return {"success": True, "reason": "already_at_target", "effects": {"arrived": True}}

        best: Optional[Tuple[Tuple[float, int], int, int]] = None
        # [ru] Обратный шаг (назад в предыдущую клетку) пробуем только если
        #      другого свободного пути к цели нет: иначе в тупике или у
        #      препятствия бот зацикливается «шаг туда — шаг назад», а не
        #      обходит помеху.
        # [en] The reverse step (back into the previous cell) is tried only when
        #      no other free path to the target exists; otherwise, in a dead end
        #      or against an obstacle the bot loops "step there — step back"
        #      instead of going around.
        reverse: Optional[Tuple[int, int]] = None
        if self.last_move_dir is not None:
            reverse = (-int(self.last_move_dir[0]), -int(self.last_move_dir[1]))
        reverse_best: Optional[Tuple[Tuple[float, int], int, int]] = None
        for index, (dx, dz) in enumerate(DIRECTIONS):
            clear = self._clear_cells(world, dx, dz, limit)
            if clear <= 0:
                continue
            final_x = self.x + dx * self.step_size * clear
            final_z = self.z + dz * self.step_size * clear
            distance = math.hypot(
                final_x - target_position[0],
                final_z - target_position[1],
            )
            score = (-distance, clear)
            if reverse is not None and (int(dx), int(dz)) == reverse:
                if reverse_best is None or score > reverse_best[0]:
                    reverse_best = (score, index, clear)
                continue
            if best is None or score > best[0]:
                best = (score, index, clear)

        if best is None:
            best = reverse_best
        if best is None:
            self.dir_index = (self.dir_index + 1) % len(DIRECTIONS)
            return {
                "success": False,
                "reason": "no_free_direction",
                "effects": {"heading": self.heading},
            }

        _, index, clear = best
        self.dir_index = index
        result = self._move_cells(world, 1.0, clear)
        effects = result.setdefault("effects", {})
        effects["direction"] = self.heading
        effects["approach_target"] = target_position
        return result

    def _turn_to(self, value: Any) -> Dict[str, Any]:
        if isinstance(value, int):
            self.dir_index = value % len(DIRECTIONS)
            return {"success": True, "reason": "turned", "effects": {"heading": self.heading}}
        target = _position(value) if not isinstance(value, (tuple, list)) else None
        if isinstance(value, (tuple, list)) and len(value) == 2:
            target = float(value[0]), float(value[1])
        if target is None:
            return {"success": False, "reason": "no_target", "effects": {}}
        dx = target[0] - self.x
        dz = target[1] - self.z
        if dx == 0 and dz == 0:
            return {"success": False, "reason": "same_position", "effects": {}}
        dot_products = [dx * ddx + dz * ddz for ddx, ddz in DIRECTIONS]
        self.dir_index = max(range(len(DIRECTIONS)), key=dot_products.__getitem__)
        return {"success": True, "reason": "turned", "effects": {"heading": self.heading}}

    def _turn_away(self, value: Any) -> Dict[str, Any]:
        target = _position(value) if not isinstance(value, (tuple, list)) else None
        if isinstance(value, (tuple, list)) and len(value) == 2:
            target = float(value[0]), float(value[1])
        if target is None:
            self.dir_index = (self.dir_index + 2) % len(DIRECTIONS)
            return {"success": True, "reason": "turned_around", "effects": {"heading": self.heading}}
        dx = self.x - target[0]
        dz = self.z - target[1]
        dot_products = [dx * ddx + dz * ddz for ddx, ddz in DIRECTIONS]
        self.dir_index = max(range(len(DIRECTIONS)), key=dot_products.__getitem__)
        return {"success": True, "reason": "turned_away", "effects": {"heading": self.heading}}

    def _grab(self, world: Any, target: Any = None) -> Dict[str, Any]:
        obj = target if target is not None and not isinstance(target, (dict, tuple, list)) else None
        if isinstance(target, dict) and target.get("position"):
            obj = self._object_at(world, *target["position"])
        if isinstance(target, (tuple, list)) and len(target) == 2:
            obj = self._object_at(world, float(target[0]), float(target[1]))
        if obj is None:
            # Check adjacent cells using the current heading first.
            for dx, dz in DIRECTIONS:
                candidate = self._object_at(
                    world,
                    self.x + dx * self.step_size,
                    self.z + dz * self.step_size,
                )
                if candidate is not None:
                    obj = candidate
                    break
        if obj is None:
            return {"success": False, "reason": "nothing_to_grab", "effects": {}}
        kind = _kind(obj)
        if kind not in ("food", "prey"):
            return {"success": False, "reason": f"cannot_grab_{kind}", "effects": {}}
        prey_id = None
        if kind == "prey":
            prey_id = getattr(obj, "object_id", None)
            if prey_id is None:
                prey_id = getattr(obj, "id", None)
        self._remove_object(world, obj)
        self.food_collected += 1
        self.food_reserve += 1
        if kind == "prey":
            # [ru] Пойманная добыча исчезает с карты, а мясо попадает
            #      в отдельный инвентарь.
            # [en] The caught prey disappears from the map and meat goes
            #      into a separate inventory slot.
            self.meat += 1
            if prey_id is not None:
                self.caught_prey_ids.append(str(prey_id))
            self.health = min(float(self.max_hp), self.health + 3.0)
            return {
                "success": True,
                "reason": "prey_caught",
                "effects": {
                    "meat": 1,
                    "food_collected": 1,
                    "food_reserve": 1,
                    "health": 3.0,
                    "reward": 1.5,
                    "prey_id": prey_id,
                },
            }
        self.fruits += 1
        self.health = min(float(self.max_hp), self.health + 5.0)
        return {
            "success": True,
            "reason": "food_grabbed",
            "effects": {
                "fruits": 1,
                "food_collected": 1,
                "food_reserve": 1,
                "health": 5.0,
                "reward": 1.0,
            },
        }

    def _share_food(self, target: Any, amount: int = 1) -> Dict[str, Any]:
        if target is None:
            return {"success": False, "reason": "no_target", "effects": {}}
        if self.food_reserve < amount:
            return {"success": False, "reason": "no_food_reserve", "effects": {}}
        if not bool(getattr(target, "alive", True)):
            return {"success": False, "reason": "target_dead", "effects": {}}
        if not hasattr(target, "food_reserve"):
            return {"success": False, "reason": "target_cannot_receive_food", "effects": {}}
        self.food_reserve -= amount
        target.food_reserve = int(getattr(target, "food_reserve", 0)) + amount
        max_hp = float(getattr(target, "max_hp", 100))
        target.health = min(max_hp, float(getattr(target, "health", 0)) + 10.0)
        return {
            "success": True,
            "reason": "food_shared",
            "effects": {"food_given": amount, "target_health": 10.0, "reward": 0.5},
        }

    def _edible_food(self) -> int:
        """[ru] Сколько единиц собранной пищи лежит в инвентаре."""
        """[en] How many units of collected food the inventory holds."""
        return max(int(self.food_reserve), int(self.fruits) + int(self.meat))

    def _consume_food(self, amount: int = 1) -> bool:
        """[ru] Изъять пищу из инвентаря: сначала фрукты, затем мясо,
        с параллельным уменьшением общего запаса."""
        """[en] Take food from the inventory: fruits first, then meat, keeping
        the total stock in step."""
        amount = max(1, int(amount))
        if self._edible_food() < amount:
            return False
        self.food_reserve = max(0, int(self.food_reserve) - amount)
        remaining = amount
        take_fruit = min(int(self.fruits), remaining)
        self.fruits -= take_fruit
        remaining -= take_fruit
        if remaining:
            take_meat = min(int(self.meat), remaining)
            self.meat -= take_meat
            remaining -= take_meat
        return True

    def _in_shelter(self) -> bool:
        """[ru] Стоит ли тело в укрытии, доступном его роли."""
        """[en] Whether the body stands in a shelter allowed for its role."""
        world = self._world
        if world is None:
            return False
        getter = getattr(world, "get_object_at", None)
        if not callable(getter):
            return False
        obj = getter(self.x, self.z)
        if obj is None or _kind(obj) != "shelter":
            return False
        metadata = getattr(obj, "metadata", None) or {}
        allowed = metadata.get("entry_roles") or ["player", "kin"]
        return self.role in allowed

    def _eat(self, amount: int = 1) -> Dict[str, Any]:
        """[ru] Съесть пищу: в укрытии запас неограничен (лечение до 100% без
        расхода инвентаря), иначе каждая единица из инвентаря даёт 10% здоровья."""
        """[en] Eat food: inside a shelter the stock is unlimited (heal to 100%
        without spending inventory), otherwise each inventory unit gives 10%."""
        amount = max(1, int(amount))
        if self._in_shelter():
            if self.health >= float(self.max_hp):
                return {"success": False, "reason": "not_hungry", "effects": {}}
            before = self.health
            self.health = float(self.max_hp)
            self.alive = True
            return {
                "success": True,
                "reason": "shelter_healed",
                "effects": {"health": round(self.health - before, 6), "in_shelter": True},
            }
        if self._edible_food() <= 0:
            return {"success": False, "reason": "no_food_inventory", "effects": {}}
        if self.health >= float(self.max_hp):
            return {"success": False, "reason": "not_hungry", "effects": {}}
        heal_per_unit = float(self.max_hp) * 0.10
        eaten = 0
        healed = 0.0
        for _ in range(amount):
            if self._edible_food() <= 0:
                break
            self._consume_food(1)
            self.food_eaten += 1
            eaten += 1
            before = self.health
            self.health = min(float(self.max_hp), self.health + heal_per_unit)
            healed += self.health - before
            if self.health >= float(self.max_hp):
                break
        if eaten == 0:
            return {"success": False, "reason": "no_food_inventory", "effects": {}}
        self.alive = self.health > 0
        return {
            "success": True,
            "reason": "food_eaten",
            "effects": {
                "food_eaten": eaten,
                "health": round(healed, 6),
                "food_inventory": self._edible_food(),
            },
        }

    def apply(self, command: EffectorCommand) -> Dict[str, Any]:
        op = str(command.op)
        world = self._world
        if op == "move_away":
            target = command.value
            if target is None:
                target = command.params.get("target")
            cells = int(command.params.get("cells", 1) or 1)
            self.last_move_mode = "run" if cells > 1 else "walk"
            result = self._move_away(world, target, cells)
            self.last_command = command.to_dict()
            return result
        if op == "move_toward":
            target = command.value
            if target is None:
                target = command.params.get("target")
            cells = int(command.params.get("cells", 1) or 1)
            self.last_move_mode = "run" if cells > 1 else "walk"
            result = self._move_toward(world, target, cells)
            self.last_command = command.to_dict()
            return result
        if op in ("move_forward", "move_backward", "run_forward", "run_backward"):
            forward = op in ("move_forward", "run_forward")
            default_cells = 1
            if op in ("run_forward", "run_backward"):
                default_cells = max(
                    1, int(round(self.run_step_size / max(self.step_size, 0.1)))
                )
            cells = int(command.params.get("cells", default_cells) or default_cells)
            self.last_move_mode = "run" if cells > 1 else "walk"
            result = self._move_cells(world, 1.0 if forward else -1.0, cells)
            self.last_command = command.to_dict()
            return result
        if op == "turn_right":
            self.dir_index = (self.dir_index + 1) % len(DIRECTIONS)
            self.last_command = command.to_dict()
            return {"success": True, "reason": "turned_right", "effects": {"heading": self.heading}}
        if op == "turn_left":
            self.dir_index = (self.dir_index - 1) % len(DIRECTIONS)
            self.last_command = command.to_dict()
            return {"success": True, "reason": "turned_left", "effects": {"heading": self.heading}}
        if op == "turn_around":
            self.dir_index = (self.dir_index + 2) % len(DIRECTIONS)
            self.last_command = command.to_dict()
            return {"success": True, "reason": "turned_around", "effects": {"heading": self.heading}}
        if op == "turn_to":
            result = self._turn_to(command.value)
            self.last_command = command.to_dict()
            return result
        if op == "turn_away":
            result = self._turn_away(command.value)
            self.last_command = command.to_dict()
            return result
        if op == "explore":
            result = self._explore(world, command.value)
            self.last_command = command.to_dict()
            return result
        if op == "grab":
            if world is None:
                self.last_command = command.to_dict()
                return {"success": False, "reason": "no_world_for_grab", "effects": {}}
            result = self._grab(world, command.value if command.value is not None else command.params.get("target"))
            self.last_command = command.to_dict()
            return result
        if op == "release":
            self.last_command = command.to_dict()
            return {"success": True, "reason": "released", "effects": {}}
        if op == "share_food":
            target = command.value if command.value is not None else command.params.get("target")
            amount = int(command.params.get("amount", 1))
            result = self._share_food(target, amount)
            self.last_command = command.to_dict()
            return result
        if op == "greet":
            # [ru] Намерение поприветствовать: Universe доставит обмен
            #      пиктограммами вида ближайшему соплеменнику.
            # [en] Greeting intent: the Universe delivers the appearance
            #      exchange to the nearest kinsman.
            self.last_sound = {"value": "greet", "params": {}, "position": (self.x, self.z)}
            self.last_command = command.to_dict()
            return {"success": True, "reason": "greeted", "effects": {"greet": 1}}
        if op == "share_knowledge":
            target = command.value if command.value is not None else command.params.get("target")
            self.last_command = command.to_dict()
            return {
                "success": True,
                "reason": "knowledge_shared",
                "effects": {"share_knowledge": 1, "target": target},
            }
        if op == "eat":
            amount = command.value if command.value is not None else command.params.get("amount", 1)
            result = self._eat(int(amount or 1))
            self.last_command = command.to_dict()
            return result
        if op == "emit_sound":
            self.last_sound = {
                "value": command.value,
                "params": dict(command.params),
                "position": (self.x, self.z),
            }
            self.last_command = command.to_dict()
            return {"success": True, "reason": "sound_emitted", "effects": {"sound": command.value}}
        if op == "damage":
            amount = float(command.value or command.params.get("amount", 0.0))
            self._damage(amount)
            self.last_command = command.to_dict()
            return {"success": True, "reason": "damaged", "effects": {"damage": amount}}
        if op == "heal":
            amount = float(command.value or command.params.get("amount", 0.0))
            self.health = min(float(self.max_hp), self.health + amount)
            self.alive = self.health > 0
            self.last_command = command.to_dict()
            return {"success": True, "reason": "healed", "effects": {"health": amount}}
        if op == "wait":
            self.last_command = command.to_dict()
            return {"success": True, "reason": "waited", "effects": {}}
        self.last_command = command.to_dict()
        return {"success": False, "reason": f"unknown_op:{op}", "effects": {}}

    def _explore(self, world: Any, value: Any = None) -> Dict[str, Any]:
        candidates: List[int] = []
        fallback: List[int] = []
        for index, (dx, dz) in enumerate(DIRECTIONS):
            x = self.x + dx * self.step_size
            z = self.z + dz * self.step_size
            if world is not None:
                if not self._in_bounds(world, x, z):
                    continue
                if self._object_at(world, x, z) is not None:
                    continue
            edge = tuple(sorted(((self.x, self.z), (x, z))))
            if edge not in self.visited_edges_set:
                candidates.append(index)
            else:
                fallback.append(index)
        choices = candidates or fallback
        if not choices:
            self.dir_index = (self.dir_index + 1) % len(DIRECTIONS)
            return {"success": False, "reason": "no_free_direction", "effects": {"heading": self.heading}}
        self.dir_index = self.rng.choice(choices)
        return self._move(world, 1.0) if world is not None else {
            "success": False,
            "reason": "no_world_for_explore",
            "effects": {"heading": self.heading},
        }

    def status(self) -> Dict[str, Any]:
        return {
            "x": self.x,
            "z": self.z,
            "heading": self.heading,
            "angle": self.angle,
            "health": self.health,
            "max_hp": self.max_hp,
            "alive": self.alive,
            "food_reserve": self.food_reserve,
            "food_collected": self.food_collected,
            "fruits": self.fruits,
            "meat": self.meat,
            "food_eaten": self.food_eaten,
            "visited_count": len(self.visited_nodes),
            "last_sound": self.last_sound,
            "move_mode": self.move_mode,
            "last_move_mode": self.last_move_mode,
            "step_size": self.step_size,
            "run_step_size": self.run_step_size,
            "vision_range": self.vision_range,
            "hearing_range": self.hearing_range,
            "touch_range": self.touch_range,
            "smell_range": self.smell_range,
            "external_signals": dict(self.external_signals),
            "map_memory": self.map_memory.to_dict(),
        }

    def reset(self, x: float = 0.0, z: float = 0.0, heading: int = 0, *, reset_counters: bool = False) -> None:
        self.x = float(x)
        self.z = float(z)
        self.dir_index = int(heading) % len(DIRECTIONS)
        self.health = float(self.max_hp)
        self.alive = True
        self.visited_nodes = [(self.x, self.z)]
        self.visited_edges = []
        self.visited_edges_set = set()
        self.nearby_object = None
        self.nearby_params = {}
        self.last_sound = None
        self.last_command = None
        self.external_signals = {}
        self.sensation_history = []
        if reset_counters:
            self.food_reserve = 0
            self.food_collected = 0
            self.fruits = 0
            self.meat = 0
            self.food_eaten = 0
            self.caught_prey_ids = []
            # [ru] Новый прогон — чистая карта памяти.
            # [en] A new run starts with a clean map memory.
            self.map_memory = MapMemory()

    def clone(self, *, fresh: bool = True) -> "GridBody":
        clone = GridBody(
            x=self.x,
            z=self.z,
            heading=self.dir_index,
            max_hp=self.max_hp,
            health=self.max_hp if fresh else self.health,
            step_size=self.step_size,
            run_step_size=self.run_step_size,
            move_mode=self.move_mode,
            perception_range=self.perception_range,
            vision_range=self.vision_range,
            hearing_range=self.hearing_range,
            touch_range=self.touch_range,
            smell_range=self.smell_range,
            food_reserve=0 if fresh else self.food_reserve,
            seed=None,
        )
        if not fresh:
            clone.food_collected = self.food_collected
            clone.fruits = self.fruits
            clone.meat = self.meat
            clone.food_eaten = self.food_eaten
            clone.caught_prey_ids = list(self.caught_prey_ids)
            # [ru] Копируем карту памяти (независимо от оригинала).
            # [en] Copy the map memory (independent of the original).
            clone.map_memory = MapMemory.from_dict(self.map_memory.to_dict())
        return clone
