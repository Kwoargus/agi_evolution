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
        perception_range: float = 8.0,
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
        self.perception_range = max(0.0, float(perception_range))
        self.food_reserve = int(food_reserve)
        self.food_collected = 0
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
            return getter(x, z)
        for obj in getattr(world, "objects", []) or []:
            if not _active(obj):
                continue
            position = _position(obj)
            if position is None:
                continue
            ox, oz = position
            half = float(getattr(obj, "radius", getattr(obj, "size", 0.5)) or 0.5)
            if abs(x - ox) < half and abs(z - oz) < half:
                return obj
        return None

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
        summaries: List[Dict[str, Any]] = []
        for obj in objects:
            summary = self._summarize(obj)
            if summary["distance"] <= self.perception_range:
                summaries.append(summary)
        summaries.sort(key=lambda item: item["distance"])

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
        predators = [item for item in summaries if item["kind"] == "predator"]
        fires = [item for item in summaries if item["kind"] in ("fire", "explosion")]
        other_bots: List[Dict[str, Any]] = []
        for other in getattr(world, "bots", []) or []:
            if other is self:
                continue
            position = _position(other)
            if position is None:
                continue
            dx = position[0] - self.x
            dz = position[1] - self.z
            distance = math.hypot(dx, dz)
            if distance > self.perception_range:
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
            if item["health"] < 30 and item["distance"] < 5.0
        ]
        if predators:
            event = "встреча с хищником"
        elif food:
            event = "встреча с едой"
        elif fires:
            event = "рядом огонь"
        elif injured:
            event = "встреча с раненым соплеменником"
        elif summaries:
            event = f"рядом объект: {summaries[0]['kind']}"
        else:
            event = "пусто"

        health_ratio = self.health / max(1.0, float(self.max_hp))
        threat = 1.0 if predators else (0.7 if fires else 0.0)
        novelty = 0.5 if summaries else 0.2
        food_adjacent = any(
            item["distance"] <= self.step_size * 1.5
            for item in food
        )
        perception = Perception({
            "vision": 1.0 if summaries else 0.0,
            "smell": 1.0 if food_adjacent or predators else 0.0,
            "sound": 1.0 if predators else 0.0,
            "touch": 1.0 if adjacent else 0.0,
            "food_smell": 1.0 if food_adjacent else 0.0,
            "food_detected": 1.0 if food else 0.0,
            "predator_smell": 1.0 if predators else 0.0,
            "fire_temperature": min(
                1.0,
                max(
                    [float(item.get("temperature") or 0.0) / 800.0 for item in fires] or [0.0]
                ),
            ),
            "health_ratio": health_ratio,
            "threat": threat,
            "novelty": novelty,
            "event_description": event,
            "position": (self.x, self.z),
            "objects": summaries,
            "context": {
                "event_description": event,
                "nearby_object": self.nearby_params or None,
                "nearby_type": (nearby or {}).get("kind"),
                "nearby_position": (nearby or {}).get("position"),
                "nearby_distance": (nearby or {}).get("distance"),
                "threat_position": predators[0]["position"] if predators else None,
                "food_position": food[0]["position"] if food else None,
                "other_bots": other_bots,
                "position": (self.x, self.z),
                "health": self.health,
                "health_ratio": health_ratio,
                "max_hp": self.max_hp,
                "food_reserve": self.food_reserve,
                "food_collected": self.food_collected,
                "visited_count": len(self.visited_nodes),
                "heading": self.heading,
                "step_size": self.step_size,
                "task": getattr(world, "task", None),
                "goal": getattr(world, "goal", None),
            },
        })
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
        for name, entry in external.items():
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
            context[f"external_{name}"] = value if value is not None else entry.get("payload")
        context["external_signals"] = external

    # ------------------------------------------------------------------ effectors
    def _damage(self, amount: float) -> None:
        self.health = max(0.0, self.health - float(amount))
        if self.health <= 0:
            self.alive = False

    def _move(self, world: Any, sign: float = 1.0) -> Dict[str, Any]:
        if not self.alive:
            return {"success": False, "reason": "dead", "effects": {}}
        dx, dz = self.heading
        next_x = self.x + dx * self.step_size * sign
        next_z = self.z + dz * self.step_size * sign
        if not self._in_bounds(world, next_x, next_z):
            return {"success": False, "reason": "out_of_bounds", "effects": {}}
        obj = self._object_at(world, next_x, next_z)
        if obj is not None:
            if _kind(obj) in ("predator", "fire", "explosion"):
                self._damage(5.0)
                return {"success": False, "reason": f"blocked_by_{_kind(obj)}", "effects": {"damage": 5.0}}
            return {"success": False, "reason": f"blocked_by_{_kind(obj)}", "effects": {}}
        self.visited_edges.append(((self.x, self.z), (next_x, next_z)))
        edge = tuple(sorted(((self.x, self.z), (next_x, next_z))))
        self.visited_edges_set.add(edge)
        self.x, self.z = next_x, next_z
        self.visited_nodes.append((self.x, self.z))
        return {
            "success": True,
            "reason": "moved",
            "effects": {"distance": self.step_size, "position": (self.x, self.z)},
        }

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
        if _kind(obj) != "food":
            return {"success": False, "reason": f"cannot_grab_{_kind(obj)}", "effects": {}}
        self._remove_object(world, obj)
        self.food_collected += 1
        self.food_reserve += 1
        self.health = min(float(self.max_hp), self.health + 5.0)
        return {
            "success": True,
            "reason": "food_grabbed",
            "effects": {"food_collected": 1, "food_reserve": 1, "health": 5.0, "reward": 1.0},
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

    def apply(self, command: EffectorCommand) -> Dict[str, Any]:
        op = str(command.op)
        world = self._world
        if op == "move_forward":
            result = self._move(world, 1.0)
            self.last_command = command.to_dict()
            return result
        if op == "move_backward":
            result = self._move(world, -1.0)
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
            "visited_count": len(self.visited_nodes),
            "last_sound": self.last_sound,
            "external_signals": dict(self.external_signals),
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

    def clone(self, *, fresh: bool = True) -> "GridBody":
        clone = GridBody(
            x=self.x,
            z=self.z,
            heading=self.dir_index,
            max_hp=self.max_hp,
            health=self.max_hp if fresh else self.health,
            step_size=self.step_size,
            perception_range=self.perception_range,
            food_reserve=0 if fresh else self.food_reserve,
            seed=None,
        )
        return clone
