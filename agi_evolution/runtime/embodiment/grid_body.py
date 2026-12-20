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

# [ru] Запас до зоны ожога, при котором направление ещё выбирают по опасности.
#      Дальше этого костёр не влияет на выбор пути: иначе «самая безопасная
#      клетка» всегда оказывается в дальнем углу карты, и исследователь упирается
#      в стену, отмеряя шаги взад-вперёд вместо новых клеток.
# [en] Distance from a burn zone within which direction is still chosen by safety.
#      Beyond it a campfire does not steer the route: otherwise the "safest cell"
#      is always the far corner of the map, and the explorer parks against a wall,
#      pacing back and forth instead of revealing new cells.
FIRE_CAUTION_MARGIN = 2.0

# [ru] Порог здоровья соплеменника: ниже него он считается раненым и нуждается
#      в помощи (сообщение kin_health от Universe и событие «раненый соплеменник»).
# [en] Kinsman health threshold: below it the kinsman is injured and needs help
#      (Universe kin_health message and the "injured kinsman" event).
KIN_HEALTH_THRESHOLD = 30.0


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

    def _remembered(self, world: Any, kind: str, x: float, z: float) -> bool:
        """[ru] Запомнила ли карта клетки, что здесь был объект типа kind.
        [en] Whether the cell memory remembers an object of this kind there."""
        memory = getattr(self, "map_memory", None)
        if memory is None:
            return False
        cells = getattr(memory, "cells", None)
        if not isinstance(cells, dict):
            return False
        record = cells.get((int(round(x)), int(round(z))))
        if record is None:
            return False
        return int(getattr(record, "objects", {}).get(kind, 0) or 0) > 0

    # -------------------------------------------------- hazards and shelters
    @staticmethod
    def _burn_radius(obj: Any) -> float:
        """[ru] Радиус зоны ожога костра: радиус костра плюс половина клетки.
        [en] Campfire burn radius: the fire radius plus half a cell."""
        return float(getattr(obj, "radius", 0.5) or 0.5) + 0.5

    def _world_objects(self, world: Any, kinds: Tuple[str, ...]) -> List[Any]:
        """[ru] Активные объекты нужных типов, с кэшем на один шаг мира:
             тело делает несколько ходов за цикл решений, и повторно
             перебирать всю сцену каждый раз незачем.
        [en] Active objects of the wanted kinds, cached for one world step: the
             body makes several moves per decision cycle, so rescanning the
             whole scene every time is wasteful."""
        objects = list(getattr(world, "objects", []) or [])
        key = (id(world), getattr(world, "step_index", None), len(objects), tuple(kinds))
        cache = getattr(self, "_object_cache", None) or {}
        cached = cache.get(key)
        if cached is not None:
            return cached
        found = [
            obj
            for obj in objects
            if _active(obj) and _kind(obj) in kinds and _position(obj) is not None
        ]
        if len(cache) > 8:
            cache.clear()
        cache[key] = found
        self._object_cache = cache
        return found

    def _known_fires(self, world: Any) -> List[Tuple[Tuple[float, float], float]]:
        """[ru] Костры, известные телу: видимые сейчас и запомненные картой.
             Опасность считаем по клетке огня, а не по запаху или треску:
             костёр может быть «нем» для органов чувств и всё равно жжёт.
        [en] Campfires known to the body: visible now plus remembered by the map.
             The hazard comes from the fire cell itself, not from smell or
             crackling: a fire can be mute to the senses and still burn."""
        found: Dict[Tuple[float, float], float] = {}
        for obj in self._world_objects(world, ("fire", "explosion")):
            position = _position(obj)
            distance = math.hypot(position[0] - self.x, position[1] - self.z)
            if distance > self.vision_range and not self._remembered(world, "fire", *position):
                continue
            found[position] = max(found.get(position, 0.0), self._burn_radius(obj))
        return list(found.items())

    def _known_shelters(self, world: Any) -> List[Tuple[Tuple[float, float], float]]:
        """[ru] Укрытия, известные телу (видимые или запомненные), открытые
             для его роли: (позиция, дистанция), от ближнего к дальнему.
        [en] Shelters known to the body (visible or remembered) that are open to
             its role: (position, distance), nearest first."""
        found: Dict[Tuple[float, float], float] = {}
        for obj in self._world_objects(world, ("shelter",)):
            position = _position(obj)
            distance = math.hypot(position[0] - self.x, position[1] - self.z)
            if distance > self.vision_range and not self._remembered(world, "shelter", *position):
                continue
            if not self._shelter_cell(world, position[0], position[1]):
                continue
            found[position] = distance
        return sorted(found.items(), key=lambda item: item[1])

    def _shelter_cell(self, world: Any, x: float, z: float) -> bool:
        """[ru] Клетка — укрытие, доступное роли тела (без учёта проходимости).
        [en] The cell is a shelter allowed for the body role (ignoring passability)."""
        if world is None:
            return False
        obj = None
        getter = getattr(world, "get_object_at", None)
        if callable(getter):
            obj = getter(float(x), float(z))
        else:
            for candidate in getattr(world, "objects", []) or []:
                if not _active(candidate) or _kind(candidate) != "shelter":
                    continue
                position = _position(candidate)
                if position is None:
                    continue
                half = float(getattr(candidate, "radius", 0.5) or 0.5)
                if abs(float(x) - position[0]) < half and abs(float(z) - position[1]) < half:
                    obj = candidate
                    break
        return self._passable_object(obj)

    def _danger_range(self) -> float:
        """[ru] Дистанция, на которой угроза всё ещё считается близкой: пока
             разрыв меньше, прятаться имеет смысл. Дальше хищник сам теряет бота
             из виду, а вечное сидение в укрытии означало бы перестать жить —
             не есть, не исследовать, не идти к цели.
        [en] Distance at which a threat still counts as close: while the gap is
             shorter, sheltering makes sense. Beyond it the predator loses sight
             of the bot, and camping in the shelter forever would mean stopping
             life — no eating, no exploring, no goal."""
        return max(self.step_size * 2.5, self.vision_range * 0.8)

    def _door_reach(self) -> float:
        """[ru] Клетка, с которой хищник ударит тело своим следующим шагом:
             он проходит клетку за шаг и бьёт при контакте, значит опасна
             клетка в двух шагах от него.
        [en] Reach of a predator's next step: it covers a cell per step and
             strikes on contact, so a cell two of his steps away is already a
             cell under the blow."""
        return self.step_size * 2.0

    def _predator_reach(self, sheltered: bool) -> float:
        """[ru] Дистанция, с которой хищник опасен. Вне укрытия это опасная
             дистанция побега. Внутри укрытия тело недосягаемо, и опасен только
             хищник у самой двери.
        [en] Distance at which a predator is dangerous. Outside a shelter that is
             the fleeing danger distance. Inside a shelter the body is out of
             reach, so only a predator at the door counts."""
        return self._door_reach() if sheltered else self._danger_range()

    def _predator_blocks(self, world: Any, x: float, z: float) -> bool:
        """[ru] Клетка под ударом: видимый сейчас хищник дотянется до неё
             своим следующим шагом. Клетка самого укрытия — не преграда: там
             тело неуязвимо, и прятаться рядом с хищником можно.
        [en] Whether a cell lies under the blow: a predator visible right now
             reaches it with its next step. The shelter cell itself is never a
             wall — there the body is immune, and hiding next to a predator is
             exactly what a shelter is for."""
        if world is None or self._shelter_cell(world, x, z):
            return False
        reach = self._door_reach()
        return any(
            math.hypot(float(x) - position[0], float(z) - position[1]) <= reach
            for position in self._known_predators(world)
        )

    def _walks_into_the_blow(self, world: Any, x: float, z: float) -> bool:
        """[ru] Ход ведёт тело в пасть: клетка оказалась ближе к видимому
             хищнику, чем текущая, и уже под ударом его следующего шага.
             Идти прочь, стоять на месте и входить в укрытие — не такое ход:
             укрытие неуязвимо, а удаление от хищника спасает.
        [en] Whether a step walks the body into the jaws: the cell is nearer to a
             visible predator than the body is now and already under his next
             blow. Stepping away, staying, or entering a shelter is not such a
             move — a shelter is immune, and gaining distance is survival."""
        if world is None or self._shelter_cell(world, x, z):
            return False
        reach = self._door_reach()
        for position in self._known_predators(world):
            here = math.hypot(self.x - position[0], self.z - position[1])
            there = math.hypot(float(x) - position[0], float(z) - position[1])
            if there <= reach and there < here:
                return True
        return False

    def _known_predators(self, world: Any) -> List[Tuple[float, float]]:
        """[ru] Хищники, видимые сейчас. По памяти карты решение не принимается:
             запомненный хищник давно ушёл, и прятаться от него навсегда было
             бы страхом прошлого.
        [en] Predators visible right now. Map memory does not drive this call: a
             remembered predator has moved on, and hiding from it forever would
             be fear of the past."""
        found: List[Tuple[float, float]] = []
        for obj in self._world_objects(world, ("predator",)):
            position = _position(obj)
            if math.hypot(position[0] - self.x, position[1] - self.z) > self.vision_range:
                continue
            found.append(position)
        return found

    def _shelter_locked(self, world: Any) -> bool:
        """[ru] Тело спрятано, и хищник всё ещё в опасной дистанции: все
             выходы из укрытия ведут к нему, поэтому дверь держится закрытой.
             Хищник не видит спрятавшегося бота и уходит бродить; как
             только он выходит за опасную дистанцию, тело выходит следом за
             своими делами. Без этой выдержки бот выбегает наружу ровно туда,
             где его ждут, и загоняется обратно.
        [en] The body is hidden and a predator is still within the danger
             distance: every way out leads towards him, so the door stays shut.
             The predator cannot see a hidden bot and goes off searching; once he
             is beyond that distance the body comes out and resumes its business.
             Without this delay the bot runs out exactly where it is waited for
             and gets driven back in."""
        if world is None or not self._in_shelter():
            return False
        reach = self._predator_reach(False)
        return any(
            math.hypot(position[0] - self.x, position[1] - self.z) <= reach
            for position in self._known_predators(world)
        )

    def _leaves_shelter(self, world: Any, x: float, z: float) -> bool:
        """[ru] Выход из укрытия в клетку под ударом. Такая клетка для
             спрятанного тела — стена.
        [en] Leaving the shelter into a cell under the blow. Such a cell is a
             wall to a hidden body."""
        return self._in_shelter() and self._predator_blocks(world, x, z)

    def _shelter_hold(self, world: Any) -> Optional[Dict[str, Any]]:
        """[ru] Пока хищник в опасной дистанции, каждый выход из укрытия — шаг
             к нему: правильный ответ тот же, что и у бегства внутри дома —
             остаться. Это исполненное решение, а не неудача.
        [en] While a predator is within the danger distance every way out of the
             shelter is a step towards him, so the right answer is the same as
             fleeing indoors: stay. That is a carried out decision, not a
             failure."""
        if world is None or not self._in_shelter() or not self._shelter_locked(world):
            return None
        return {
            "success": True,
            "reason": "safe_in_shelter",
            "effects": {"in_shelter": True},
        }

    def _hazard_margin(self, world: Any, x: float, z: float) -> float:
        """[ru] Запас безопасности клетки: ближайшее знаковое расстояние до
             границы зоны ожога. Ноль или меньше — клетка горит.
        [en] Cell safety margin: the nearest signed distance to a burn border.
             Zero or less means the cell burns."""
        margin = float("inf")
        for position, radius in self._known_fires(world):
            margin = min(
                margin,
                math.hypot(float(x) - position[0], float(z) - position[1]) - radius,
            )
        return margin

    def _hazard_blocks(self, world: Any, x: float, z: float) -> bool:
        """[ru] Нельзя входить в клетку внутри зоны ожога. Исключения:
             разрешённое укрытие и вход, который увеличивает запас
             безопасности (иначе бот, уже стоящий в огне, не смог бы выйти).
        [en] A cell inside a burn zone is forbidden. Exceptions: an allowed
             shelter, and a step that increases the safety margin — otherwise a
             bot already burning could never step out."""
        if world is None:
            return False
        fires = self._known_fires(world)
        if not fires:
            return False
        margin = min(
            math.hypot(float(x) - position[0], float(z) - position[1]) - radius
            for position, radius in fires
        )
        if margin > 1e-9:
            return False
        if self._shelter_cell(world, x, z):
            return False
        here = min(
            math.hypot(self.x - position[0], self.z - position[1]) - radius
            for position, radius in fires
        )
        return margin <= here + 1e-9

    def _hide(self, world: Any, target: Any = None, cells: int = 1) -> Dict[str, Any]:
        """[ru] Спрятаться от хищника: дойти до ближайшего известного
             жилища и остаться в нём. Если путь перекрыт, действие честно
             проваливается: штраф за неудачу (Mind) не даст ему перебивать
             другие решения, и тело пойдёт другим путём.

             Дистанцию до укрытия проходят бегом: хищник делает клетку за шаг,
             и шаг пешком означал бы, что он настигает тело всю дорогу.
        [en] Hide from the predator: reach the nearest known shelter and stay
             inside it. When the way is blocked the action honestly fails; the
             failure penalty keeps it from outvoting the other decisions, so the
             body takes another way.

             The distance to the shelter is covered at a run: a predator covers
             one cell per step, and walking one cell would mean it catches up
             with the body the whole way."""
        if not self.alive:
            return {"success": False, "reason": "dead", "effects": {}}
        if self._in_shelter():
            return {"success": True, "reason": "hidden_in_shelter", "effects": {"in_shelter": True}}
        position = None
        if isinstance(target, (tuple, list)) and len(target) == 2:
            try:
                position = (float(target[0]), float(target[1]))
            except (TypeError, ValueError):
                position = None
            if position is not None and not self._shelter_cell(world, *position):
                position = None
        if position is None:
            shelters = self._known_shelters(world)
            if not shelters:
                return {"success": False, "reason": "no_known_shelter", "effects": {}}
            position = shelters[0][0]
        result = self._move_toward(world, position, cells=max(1, int(cells or 1)))
        effects = result.setdefault("effects", {})
        effects["shelter_target"] = position
        if self._in_shelter():
            effects["in_shelter"] = True
            result["reason"] = "hid_in_shelter"
            result["success"] = True
        return result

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
            "radius": float(getattr(obj, "radius", getattr(obj, "size", 0.5)) or 0.5),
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
            other_body = getattr(other, "body", other)
            role = getattr(other, "role", None) or getattr(other_body, "role", "player")
            other_bots.append({
                "type": "bot",
                "bot": other,
                "bot_id": str(
                    getattr(other, "bot_id", None)
                    or getattr(other_body, "bot_id", "")
                    or ""
                ),
                "role": str(role or "player"),
                "position": position,
                "distance": distance,
                "health": float(
                    getattr(other_body, "health", getattr(other, "health", 0)) or 0
                ),
                "food_reserve": int(
                    getattr(other_body, "food_reserve", getattr(other, "food_reserve", 0))
                    or 0
                ),
                "alive": bool(
                    getattr(other, "alive", getattr(other_body, "alive", True))
                ),
            })
        other_bots.sort(key=lambda item: item["distance"])
        nearest_other = other_bots[0] if other_bots else None
        injured = [
            item for item in other_bots
            if item["alive"]
            and item["health"] < KIN_HEALTH_THRESHOLD
            and item["distance"] < min(5.0, self.vision_range)
        ]
        injured.sort(key=lambda item: item["distance"])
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
        # [ru] Признак укрытия: бот внутри жилища, недоступен хищнику/огню,
        #      запас еды там неограничен.
        # [en] Shelter flag: the bot is inside a home, safe from the predator
        #      and fire, with unlimited food.
        in_shelter = 1.0 if self._in_shelter() else 0.0
        # [ru] Голод: сигнал для рефлекса еды. Он ненулевой, когда здоровье
        #      ниже максимума и есть чем утолить голод: собранная пища в
        #      инвентаре или неограниченный запас внутри укрытия.
        # [en] Hunger: signal for the eat reflex. It is non-zero when health is
        #      below max and there is something to eat: collected food in the
        #      inventory or the unlimited stock inside a shelter.
        edible_food = max(self.food_reserve, self.fruits + self.meat)
        hunger = (
            max(0.0, 1.0 - health_ratio)
            if (edible_food > 0 or in_shelter > 0.0) and self.health < self.max_hp
            else 0.0
        )
        # [ru] Укрытие, доступное боту: видимое или запомненное картой.
        #      Это то, куда можно спрятаться от хищника и огня.
        # [en] A shelter reachable by the bot: visible or remembered by the map.
        #      This is where it can hide from the predator and the fire.
        shelters = self._known_shelters(world)
        shelter_distance = shelters[0][1] if shelters else None
        shelter_available = 1.0 if shelters else 0.0
        shelter_proximity = (
            max(0.0, 1.0 - shelter_distance / max(1e-9, self.vision_range))
            if shelter_distance is not None
            else 0.0
        )
        # [ru] Рядом другой бот/соплеменник (в поле зрения).
        # [en] Another bot/kinsman is nearby (within vision).
        kin_nearby = 1.0 if other_bots else 0.0
        kin_candidates = [item for item in other_bots if item["role"] == "kin"]
        nearest_kin = kin_candidates[0] if kin_candidates else nearest_other
        nearest_injured = injured[0] if injured else None
        # [ru] Угроза вычисляется ниже по близости источника: хищник на другом
        #      конце поля зрения не должен запирать бота в вечном бегстве.
        # [en] Threat is computed below from how close the source is: a predator
        #      on the far side of vision must not lock the body in flee mode.
        threat = 0.0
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
        # [ru] Опасность огня: зона ожога = радиус костра + половина клетки.
        #      fire_danger показывает, насколько близко тело подошло к зоне
        #      ожога (1.0 — уже горит); fire_nearby — лишь то, что костёр
        #      виден. Угрозой огонь считается только когда ожог действительно
        #      близок, иначе любой видимый костёр парализует поведение.
        # [en] Fire hazard: the burn zone is the fire radius plus half a cell.
        #      fire_danger says how close the body came to that zone (1.0 means
        #      it is burning); fire_nearby only says a campfire is visible. Fire
        #      counts as a threat only when a burn is really near, otherwise any
        #      visible campfire would freeze behaviour.
        burn_reach = max(1e-9, self.step_size * 1.5)
        fire_margins = [item["distance"] - (item["radius"] + 0.5) for item in fires]
        fire_danger = min(
            1.0,
            max(
                [
                    1.0 if margin <= 0.0 else max(0.0, 1.0 - margin / burn_reach)
                    for margin in fire_margins
                ]
                or [0.0]
            ),
        )
        fire_danger = max(fire_danger, touch_heat)
        fire_nearby = 1.0 if fires else 0.0
        threat = max(threat, 1.0 if fire_danger >= 0.5 else 0.0)
        # [ru] Насколько близко хищник: 1.0 — в соседней клетке, 0.0 — на
        #      краю поля зрения.
        # [en] How close the predator is: 1.0 in a neighbouring cell, 0.0 at the
        #      edge of vision.
        predator_distance = predators[0]["distance"] if predators else None
        predator_proximity = (
            max(
                0.0,
                1.0
                if predator_distance <= self.step_size * 1.5
                else 1.0 - predator_distance / max(1e-9, self.vision_range),
            )
            if predator_distance is not None
            else 0.0
        )
        # [ru] Угроза равна близости источника: хищник — угроза только внутри
        #      опасной дистанции, костёр — только когда тело может обжечься.
        #      Иначе хищник, услышанный через всю карту, переводит бота в
        #      вечное бегство и отменяет еду, цель и исследование.
        # [en] Threat equals how close the source is: a predator is a threat only
        #      inside the danger distance, a fire only when the body can get
        #      burned. Otherwise a predator heard across the map locks the bot in
        #      permanent flight and cancels food, the goal and exploration.
        predator_threat = 0.0
        if predator_distance is not None:
            # [ru] Внутри укрытия тело недоступно хищнику: среда не даёт ни
            #      ожога, ни раны. Поэтому хищник остаётся угрозой лишь ровно
            #      на том расстоянии, с которого он успевает схватить тело,
            #      выходящее наружу (хищник проходит 1 клетку за шаг, бот убегает
            #      на 2). Иначе хищник, дежурящий в трёх клетках от жилища,
            #      запирал бы бота внутри до конца сценария: он перестал бы
            #      есть, исследовать и идти к цели.
            # [en] Inside a shelter the body is out of the predator's reach: the
            #      world grants neither a burn nor a wound there. So a predator
            #      stays a threat only at the distance from which it can still catch
            #      a body stepping out (the predator covers one cell per step, the
            #      bot flees two). Otherwise a predator loitering three cells from
            #      the home would lock the bot inside for the whole scenario: no
            #      eating, no exploring, no goal.
            reach = self._predator_reach(in_shelter > 0.0)
            if predator_distance <= reach:
                predator_threat = predator_proximity
        threat = max(predator_threat, threat)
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
            "fire_danger": fire_danger,
            "fire_nearby": fire_nearby,
            "shelter_available": shelter_available,
            "shelter_proximity": shelter_proximity,
            "predator_proximity": predator_proximity,
            "images": images,
            "image": images[0] if images else None,
            "voices": voices,
            "health_ratio": health_ratio,
            "hunger": hunger,
            "food_inventory": float(edible_food),
            "in_shelter": in_shelter,
            "kin_nearby": kin_nearby,
            "kin_injured": 1.0 if injured else 0.0,
            "injured_kin_nearby": 1.0 if injured else 0.0,
            "kin_health": nearest_kin["health"] if nearest_kin else 0.0,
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
                "nearest_shelter_position": shelters[0][0] if shelters else None,
                "nearest_shelter_distance": shelter_distance,
                "nearest_fire_position": fires[0]["position"] if fires else None,
                "nearest_fire_distance": fires[0]["distance"] if fires else None,
                "nearest_predator_position": predators[0]["position"] if predators else None,
                "nearest_predator_distance": predator_distance,
                "fire_danger": fire_danger,
                "fire_nearby": fire_nearby,
                "shelter_available": shelter_available,
                "shelter_proximity": shelter_proximity,
                "predator_proximity": predator_proximity,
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
                "nearest_kin_position": nearest_kin["position"] if nearest_kin else None,
                "nearest_kin_bot_id": nearest_kin["bot_id"] if nearest_kin else None,
                "nearest_kin_distance": nearest_kin["distance"] if nearest_kin else None,
                "nearest_kin_health": nearest_kin["health"] if nearest_kin else None,
                "injured_kin": injured,
                "injured_kin_nearby": bool(injured),
                "nearest_injured_kin_position": (
                    nearest_injured["position"] if nearest_injured else None
                ),
                "nearest_injured_kin_bot_id": (
                    nearest_injured["bot_id"] if nearest_injured else None
                ),
                "nearest_injured_kin_distance": (
                    nearest_injured["distance"] if nearest_injured else None
                ),
                "nearest_injured_kin_health": (
                    nearest_injured["health"] if nearest_injured else None
                ),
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
                context["nearest_known_shelter_distance"] = (
                    shelter_near[2] if shelter_near else None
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
            if name == "kin_health":
                # [ru] Сообщение Universe о здоровье соплеменников рядом:
                #      фиксируем ближайшего и раненого, но НЕ считаем их
                #      угрозой/объектом.
                # [en] Universe message about nearby kinsmen's health: record
                #      the nearest and injured ones, but do NOT treat them as
                #      a threat/object.
                kin_payload = payload if isinstance(payload, dict) else {}
                raw_items = kin_payload.get("items")
                if not isinstance(raw_items, list):
                    raw_items = [kin_payload] if kin_payload else []
                kin_items: List[Dict[str, Any]] = []
                for raw in raw_items:
                    if not isinstance(raw, dict):
                        continue
                    raw_position = raw.get("position")
                    if not isinstance(raw_position, (tuple, list)) or len(raw_position) != 2:
                        continue
                    try:
                        pos = (float(raw_position[0]), float(raw_position[1]))
                        health = float(raw.get("health", 0.0) or 0.0)
                        gap = float(raw.get("distance", 0.0) or 0.0)
                    except (TypeError, ValueError):
                        continue
                    threshold_raw = raw.get("threshold")
                    try:
                        threshold_value = (
                            float(threshold_raw)
                            if threshold_raw is not None
                            else KIN_HEALTH_THRESHOLD
                        )
                    except (TypeError, ValueError):
                        threshold_value = KIN_HEALTH_THRESHOLD
                    flag = raw.get("injured")
                    if isinstance(flag, str):
                        is_injured = flag.strip().lower() in ("1", "true", "yes")
                    elif flag is not None:
                        is_injured = bool(flag)
                    else:
                        is_injured = health < threshold_value
                    kin_items.append({
                        "bot_id": str(raw.get("bot_id") or ""),
                        "role": str(raw.get("role") or "kin"),
                        "health": health,
                        "threshold": threshold_value,
                        "injured": is_injured,
                        "position": pos,
                        "distance": gap,
                        "alive": bool(raw.get("alive", True)),
                    })
                if kin_items:
                    kin_items.sort(key=lambda item: item["distance"])
                    nearest_kin_item = kin_items[0]
                    context["nearest_kin_position"] = nearest_kin_item["position"]
                    context["nearest_kin_bot_id"] = nearest_kin_item["bot_id"]
                    context["nearest_kin_distance"] = nearest_kin_item["distance"]
                    context["nearest_kin_health"] = nearest_kin_item["health"]
                    injured_items = [item for item in kin_items if item["injured"]]
                    perception["kin_nearby"] = 1.0
                    perception["kin_health"] = nearest_kin_item["health"]
                    perception["kin_injured"] = 1.0 if injured_items else 0.0
                    perception["injured_kin_nearby"] = 1.0 if injured_items else 0.0
                    if injured_items:
                        injured_nearest = injured_items[0]
                        context["injured_kin"] = injured_items
                        context["injured_kin_nearby"] = True
                        context["nearest_injured_kin_position"] = injured_nearest["position"]
                        context["nearest_injured_kin_bot_id"] = injured_nearest["bot_id"]
                        context["nearest_injured_kin_distance"] = injured_nearest["distance"]
                        context["nearest_injured_kin_health"] = injured_nearest["health"]
                    else:
                        context.setdefault("injured_kin", [])
                        context.setdefault("injured_kin_nearby", False)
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
        # [ru] Раненый соплеменник рядом — событие эмоциональной оценки, если
        #      нет реальной угрозы (хищника/огня): угроза сохраняет приоритет.
        # [en] An injured kinsman nearby is an emotional appraisal event when
        #      there is no real threat (predator/fire): threat keeps priority.
        has_threat = (
            float(perception.get("threat", 0.0) or 0.0) > 0.0
            or float(perception.get("predator_vision", 0.0) or 0.0) > 0.0
            or float(perception.get("predator_smell", 0.0) or 0.0) > 0.0
            or float(perception.get("predator_sound", 0.0) or 0.0) > 0.0
            or float(perception.get("fire_danger", 0.0) or 0.0) >= 0.5
        )
        if (
            context.get("nearest_injured_kin_position") is not None
            and not has_threat
        ):
            event = "встреча с раненым соплеменником"
            perception["event_description"] = event
            context["event_description"] = event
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
        picked: List[Dict[str, Any]] = []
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
            if obj is not None and _kind(obj) == "food":
                # [ru] Еда на пути — не стена: тело подбирает её и идёт дальше.
                #      Иначе одна съедобная клетка в углу способна запереть бота
                #      между хищниками и краем карты.
                # [en] Food on the path is not a wall: the body picks it up and
                #      walks on. Otherwise a single edible cell in a corner can
                #      trap the bot between predators and the edge of the map.
                taken = self._grab(world, obj)
                if taken.get("success"):
                    picked.append(dict(taken.get("effects") or {}))
                    obj = None
            if obj is None and self._hazard_blocks(world, next_x, next_z):
                # [ru] Клетка внутри зоны ожога — невидимая стена: в неё не
                #      входим, а поворачиваем. Реальный ожог даёт среда.
                # [en] A cell inside a burn zone is an invisible wall: we do not
                #      enter it, we turn. The real burn is applied by the world.
                if moved == 0:
                    heading = self._turn_to_open_side(world)
                    return {
                        "success": False,
                        "reason": "blocked_by_fire",
                        "effects": {"heading": heading, "turned": True},
                    }
                break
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
            if world is not None and self._shelter_cell(world, self.x, self.z):
                # [ru] Укрытие — клетка, в которой останавливаются: бег не
                #      проскакивает мимо спасительного дома, иначе убегание
                #      перелетает укрытие и прятаться приходится заново.
                # [en] A shelter is a cell where the body stops: a run does not
                #      dash past the house that would save it, otherwise fleeing
                #      flies over the shelter and hiding has to start again.
                break
        if moved > 0:
            self.last_move_dir = (int(dx), int(dz))
        effects: Dict[str, Any] = {
            "distance": self.step_size * moved,
            "cells": moved,
            "position": (self.x, self.z),
        }
        if damage:
            effects["damage"] = damage
        if picked:
            effects["food_picked_up"] = len(picked)
            effects["food_inventory"] = self._edible_food()
        return {"success": moved > 0, "reason": "moved", "effects": effects}

    def _cell_at(self, index: int) -> Tuple[float, float]:
        """[ru] Клетка в одном шаге по направлению с индексом index."""
        """[en] The cell one step away in the direction with this index."""
        dx, dz = DIRECTIONS[int(index) % len(DIRECTIONS)]
        return self.x + dx * self.step_size, self.z + dz * self.step_size

    def _clear_cells(self, world: Any, dx: float, dz: float, limit: int) -> int:
        """[ru] Сколько клеток свободно в направлении (dx, dz). Еда не считается
             препятствием: тело подбирает её по дороге. Укрытие свободно, но это
             последняя клетка маршрута — в него входят, а не пролетают сквозь
             него, иначе бег над укрытием лишает бота спасения.
        [en] How many cells are free in the (dx, dz) direction. Food is not an
             obstacle: the body picks it up on the way. A shelter is passable but
             it ends the run — the body enters it instead of flying through it,
             otherwise running would carry the bot past its own safety."""
        clear = 0
        for index in range(1, max(1, int(limit)) + 1):
            x = self.x + dx * self.step_size * index
            z = self.z + dz * self.step_size * index
            if world is not None:
                if not self._in_bounds(world, x, z):
                    break
                obj = self._object_at(world, x, z)
                if obj is not None and _kind(obj) != "food":
                    break
                if self._hazard_blocks(world, x, z):
                    # [ru] Клетка внутри зоны ожога — туда не идём.
                    # [en] The cell is inside a burn zone — do not step there.
                    break
                if self._shelter_locked(world) and not self._shelter_cell(world, x, z):
                    # [ru] Спрятанное тело не выходит, пока хищник рядом.
                    # [en] A hidden body stays in while the predator is near.
                    break
                if self._shelter_cell(world, x, z):
                    clear += 1
                    break
            clear += 1
        return clear

    def _safety(self, world: Any, x: float, z: float) -> float:
        """[ru] Оценки направления: запас до зоны ожога (не больше 10 клеток),
             чтобы безопасный путь выигрывал при равных прочих условиях.
             Внутри разрешённого укрытия огонь не страшен.
        [en] Direction score helper: the margin to the burn zone (capped at ten
             cells) so a safe route wins when everything else is equal. Inside an
             allowed shelter the fire cannot hurt."""
        if self._shelter_cell(world, x, z):
            return 10.0
        margin = self._hazard_margin(world, x, z)
        if margin == float("inf"):
            return 10.0
        return max(-1.0, min(10.0, margin))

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

        if (
            world is not None
            and target_position is not None
            and self._in_shelter()
            and not self._shelter_cell(world, *target_position)
            and math.hypot(
                self.x - target_position[0], self.z - target_position[1]
            ) <= self._danger_range()
        ):
            # [ru] В укрытии тело защищено и от хищника, и от огня. Пока угроза
            #      близко, безопаснее оставаться спрятанным, чем выбегать ей
            #      навстречу: укрытие — это не препятствие, это спасение. Когда
            #      угроза далеко, прятаться больше не от кого, и тело выходит,
            #      чтобы продолжать свои дела.
            # [en] Inside a shelter the body is protected from both the predator
            #      and the fire. While the threat is close it is safer to remain
            #      hidden than to run out into it: a shelter is not an obstacle,
            #      it is safety. When the threat is far away there is nobody left
            #      to hide from, so the body comes out and continues its business.
            return {
                "success": True,
                "reason": "safe_in_shelter",
                "effects": {"in_shelter": True, "threat_position": target_position},
            }

        current_dx, current_dz = self.heading
        if target_position is None:
            away_dx, away_dz = -current_dx, -current_dz
        else:
            away_dx = self.x - target_position[0]
            away_dz = self.z - target_position[1]

        # [ru] Убегать безопаснее всего в укрытие: если хищник уже в пределах
        #      досягаемости, а рядом есть известное (видимое или запомненное)
        #      жилище, тело бежит к нему, а не просто «куда подальше». Иначе
        #      бот мотается по карте, спасаясь от хищника, и никогда не
        #      добирается до спасительной клетки.
        # [en] The safest way to run is into a shelter: when the predator is
        #      already within reach and a known (seen or remembered) home is
        #      nearby, the body runs to it instead of just "as far as possible".
        #      Otherwise the bot tosses around the map fleeing a predator and
        #      never reaches the cell that would save it.
        escape_gap: Optional[float] = None
        escape_goal: Optional[Tuple[float, float]] = None
        current_gap = None
        if target_position is not None and not self._in_shelter():
            current_gap = math.hypot(self.x - target_position[0], self.z - target_position[1])
            known_shelters = self._known_shelters(world)
            if known_shelters:
                escape_gap = known_shelters[0][1]
                # [ru] Убегать в укрытие имеет смысл, только пока оно близко:
                #      хищник проходит клетку за шаг, и дом через всю карту
                #      означает пробежать мимо него. Такой «путь к спасению»
                #      привёл бы тело прямо в пасть, поэтому далёкое укрытие
                #      целью побега не становится: тогда тело просто набегает
                #      дистанцию от угрозы и ждёт своего случая.
                # [en] Running to a shelter only makes sense while it is close: a
                #      predator covers a cell per step, and a home on the far side
                #      of the map means sprinting past him. That "way to safety"
                #      would walk the body into the jaws, so a distant shelter does
                #      not become the escape goal — then the body simply gains
                #      distance from the threat and waits for its chance.
                if escape_gap <= self._danger_range() * 2.0:
                    escape_goal = known_shelters[0][0]

        # [ru] Убегать нужно от всех видимых хищников сразу: направление, которое
        #      отдаляет от одного и подводит к другому, и есть ловушка — двумя
        #      хищниками тело зажимают с разных сторон. Безопасным считается ход,
        #      увеличивающий расстояние до ближайшего из всех них.
        # [en] Fleeing means escaping every visible predator at once: a direction
        #      that backs off one while closing on the other is exactly the trap —
        #      two predators squeeze the body from opposite sides. Only a move that
        #      increases the distance to the nearest of them counts as safety.
        other_threats: List[Tuple[float, float]] = []
        if target_position is not None:
            for position in self._known_predators(world):
                if math.hypot(
                    position[0] - target_position[0], position[1] - target_position[1]
                ) < 1e-6:
                    continue
                other_threats.append(position)
                if current_gap is not None:
                    current_gap = min(
                        current_gap, math.hypot(self.x - position[0], self.z - position[1])
                    )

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
        closing: Optional[Tuple[Tuple[float, float, float], int, int]] = None
        best_room = 0.0
        best_hidden = 0.0
        for index, (dx, dz) in enumerate(DIRECTIONS):
            clear = self._clear_cells(world, dx, dz, limit)
            if clear <= 0:
                continue
            final_x = self.x + dx * self.step_size * clear
            final_z = self.z + dz * self.step_size * clear
            # [ru] Сколько свободных клеток остаётся впереди после этого хода:
            #      пробег в тупик не спасает, даже если он на вершок дальше от
            #      угрозы — там тело и стоит, когда хищник подходит.
            # [en] How much room stays open ahead after this move: a run into a
            #      dead end saves nothing, even if it is an inch farther from the
            #      threat — it is where the body stands while the predator closes.
            room = float(self._clear_cells(world, dx, dz, clear + 3) - clear)
            if target_position is None:
                score = (
                    float(dx * away_dx + dz * away_dz),
                    room,
                    clear,
                    self._safety(world, final_x, final_z),
                    float(dx * away_dx + dz * away_dz),
                )
            else:
                distance = math.hypot(
                    final_x - target_position[0],
                    final_z - target_position[1],
                )
                for position in other_threats:
                    distance = min(
                        distance,
                        math.hypot(final_x - position[0], final_z - position[1]),
                    )
                hidden_cell = 1.0 if self._shelter_cell(world, final_x, final_z) else 0.0
                if current_gap is not None and hidden_cell < 1.0 and distance < current_gap:
                    # [ru] «Убегать» означает увеличивать расстояние до угрозы.
                    #      Направление, которое ведёт ближе, спасением не бывает —
                    #      им тело пользуется только когда другого выхода нет.
                    #      В клетку укрытия входят и рядом с хищником: там тело
                    #      неуязвимо.
                    # [en] Fleeing means gaining distance from the threat: a
                    #      direction that closes on it is never safety, and the body
                    #      uses it only when no other way exists. Entering a shelter
                    #      cell is allowed even next to the predator: there the body
                    #      is immune.
                    if not self._predator_blocks(world, final_x, final_z):
                        # [ru] Из «неудачных» направлений сохраняем лучшее: дальше
                        #      всего от угрозы и с простором впереди.
                        # [en] Of the unpromising directions we keep the best one:
                        #      the one that stays furthest from the threat and still
                        #      has room ahead.
                        rank = (distance, room, float(clear))
                        if closing is None or rank > closing[0]:
                            closing = (rank, index, clear)
                    continue
                if escape_goal is None:
                    score = (
                        distance,
                        room,
                        clear,
                        self._safety(world, final_x, final_z),
                        float(dx * away_dx + dz * away_dz),
                    )
                else:
                    # [ru] Ход, который отдаляет от укрытия, не приближает к нему:
                    #      он не получает преимущества, и тогда решает дистанция
                    #      от хищника.
                    # [en] A step that moves away from the shelter does not bring the
                    #      body closer, so it earns no advantage and the distance
                    #      from the predator decides.
                    progress = max(
                        0.0,
                        escape_gap
                        - math.hypot(final_x - escape_goal[0], final_z - escape_goal[1]),
                    )
                    score = (
                        hidden_cell,
                        progress,
                        distance,
                        self._safety(world, final_x, final_z),
                        float(clear),
                    )
            if reverse is not None and (int(dx), int(dz)) == reverse:
                if reverse_best is None or score > reverse_best[0]:
                    reverse_best = (score, index, clear)
                continue
            if best is None or score > best[0]:
                best = (score, index, clear)
                best_room = room
                best_hidden = 1.0 if self._shelter_cell(world, final_x, final_z) else 0.0

        if best is None:
            best = reverse_best
        # [ru] Тупик не спасение: когда единственный «безопасный» ход упирается в
        #      край карты, а хищник уже близко, тело выбирает направление с
        #      простором впереди, даже сделав один шаг чуть ближе. Хищник проходит
        #      одну клетку за ход, тело две: пробежать мимо него можно, запереться
        #      в углу нельзя — там тело получают удар за ударом. Укрытие при этом
        #      всегда остаётся лучшим тупиком.
        # [en] A dead end is not safety: when the only "safe" run ends at the map
        #      edge and the predator is already close, the body takes the direction
        #      with room ahead even after one step nearer. The predator covers one
        #      cell per turn, the body two: running past him is possible, cornering
        #      oneself is not — there the blows fall one after another. A shelter is
        #      always the exception: it is the best dead end there is.
        if (
            best is not None
            and best_room <= 0.0
            and best_hidden <= 0.0
            and closing is not None
            and current_gap is not None
            and current_gap <= self._danger_range() * 1.5
        ):
            best = closing
        if best is None:
            held = self._shelter_hold(world)
            if held is not None:
                return held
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

        best: Optional[Tuple[int, Tuple[float, int], int, int]] = None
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
        for index, (dx, dz) in enumerate(DIRECTIONS):
            if self._leaves_shelter(
                world, self.x + dx * self.step_size, self.z + dz * self.step_size
            ):
                # [ru] Спрятанное тело не выходит в клетку под ударом: внутри
                #      дома оно может двигаться и есть, а за дверь выходит
                #      только когда там не ждут.
                # [en] A hidden body does not step out into a cell under the
                #      blow: inside the house it can still move and eat, and it
                #      goes through the door only when nobody waits there.
                continue
            clear = self._clear_cells(world, dx, dz, limit)
            if clear <= 0:
                continue
            # [ru] Длину рывка выбирают тоже по цели: бежать дальше выгодно,
            #      только пока каждый следующий клетка приближает. Иначе забег в
            #      свободный коридор уносит тело от укрытия в противоположную
            #      сторону.
            # [en] The stride length is judged against the target too: running
            #      farther only pays while every extra cell closes the distance.
            #      Otherwise a dash down an open corridor carries the body away
            #      from the shelter it was aiming at.
            steps = 1
            distance = math.hypot(
                self.x + dx * self.step_size - target_position[0],
                self.z + dz * self.step_size - target_position[1],
            )
            while steps < clear:
                next_x = self.x + dx * self.step_size * (steps + 1)
                next_z = self.z + dz * self.step_size * (steps + 1)
                if self._walks_into_the_blow(world, next_x, next_z):
                    # [ru] Рывок обрывается перед клеткой, которую хищник
                    #      достанет своим следующим шагом: пробежать мимо него
                    #      на полном ходу нельзя.
                    # [en] The run breaks before a cell the predator takes with its
                    #      next step: one does not sprint past him.
                    break
                next_distance = math.hypot(
                    next_x - target_position[0],
                    next_z - target_position[1],
                )
                if next_distance >= distance:
                    break
                steps, distance = steps + 1, next_distance
            clear = steps
            final_x = self.x + dx * self.step_size * clear
            final_z = self.z + dz * self.step_size * clear
            score = (-distance, clear, self._safety(world, final_x, final_z))
            back = reverse is not None and (int(dx), int(dz)) == reverse
            risky = self._predator_blocks(world, final_x, final_z)
            # [ru] Порядок выбора: сначала свободный ход вперёд; потом обратный
            #      (только чтобы не топтаться); и лишь в последнюю очередь —
            #      клетка под ударом хищника. Так тело не идёт к цели через
            #      клетку, которую хищник достанет своим следующим шагом,
            #      если есть другой путь.
            # [en] Choice order: first a free step onward, then the reverse step
            #      (only to avoid shuffling), and last of all a cell under the
            #      predator's blow. The body does not walk to its target through
            #      a cell the predator takes with its next step while another way
            #      exists.
            rank = 2 + int(back) if risky else int(back)
            entry = (rank, score, index, clear)
            if best is None or entry[0] < best[0] or (entry[0] == best[0] and score > best[1]):
                best = entry

        if best is None:
            held = self._shelter_hold(world)
            if held is not None:
                return held
            self.dir_index = (self.dir_index + 1) % len(DIRECTIONS)
            return {
                "success": False,
                "reason": "no_free_direction",
                "effects": {"heading": self.heading},
            }

        _, _, index, clear = best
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
        # [ru] Взятая еда уходит и из карты памяти: без этого «иду к ближайшей
        #      известной еде» весь сценарий шагает к клетке, где яблоко уже
        #      съедено, и до цели не доходит.
        # [en] Taken food leaves the map memory too: without this "walk to the
        #      nearest known food" keeps stepping to a cell whose apple was
        #      already eaten and never arrives at the goal.
        if self.map_memory is not None:
            self.map_memory.consume(float(getattr(obj, "x", 0.0) or 0.0),
                                    float(getattr(obj, "z", 0.0) or 0.0), kind)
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
        return self._shelter_cell(world, self.x, self.z)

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
        if op == "hide":
            run_cells = max(1, int(round(self.run_step_size / max(self.step_size, 0.1))))
            cells = int(command.params.get("cells", run_cells) or run_cells)
            self.last_move_mode = "run" if cells > 1 else "walk"
            result = self._hide(
                world,
                command.value or command.params.get("shelter_position"),
                cells,
            )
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

    def _straight_on(self, choices: List[int]) -> int:
        """[ru] Из свободных направлений берём самое «прямое»: исследователь
             ходит длинными проходами через карту, а не дёргается на месте,
             поэтому новых клеток за те же шаги он видит больше.
        [en] Among the free directions take the straightest one: an explorer
             walks long sweeps across the map instead of jittering in place, so
             the same number of steps reveals more cells."""
        hx, hz = self.heading

        def turn(index: int) -> float:
            dx, dz = DIRECTIONS[index]
            return math.acos(max(-1.0, min(1.0, dx * hx + dz * hz)))

        smallest = min(turn(index) for index in choices)
        straight = [index for index in choices if turn(index) <= smallest + 1e-9]
        return self.rng.choice(straight)

    def _explore(self, world: Any, value: Any = None) -> Dict[str, Any]:
        candidates: List[int] = []
        fallback: List[int] = []
        risky: List[int] = []
        for index, (dx, dz) in enumerate(DIRECTIONS):
            x = self.x + dx * self.step_size
            z = self.z + dz * self.step_size
            if world is not None:
                if not self._in_bounds(world, x, z):
                    continue
                obj = self._object_at(world, x, z)
                if obj is not None and _kind(obj) != "food":
                    # [ru] Еда для исследователя не стена: он идёт в её клетку и
                    #      подбирает её, как при любом другом ходе.
                    # [en] Food is not a wall to the explorer: it steps onto that
                    #      cell and picks the food up, like during any other move.
                    continue
                if self._hazard_blocks(world, x, z):
                    # [ru] Костёр для тела как стена: исследование не ведёт в огонь.
                    # [en] A campfire is a wall to the body: exploring never walks
                    #      into the burn zone.
                    continue
                if self._leaves_shelter(world, x, z) or (
                    self._shelter_locked(world) and not self._shelter_cell(world, x, z)
                ):
                    # [ru] Хищник рядом: исследовать можно только внутри дома.
                    #      Шаг наружу подставился бы под его следующий ход.
                    # [en] A predator is near: exploring continues inside the
                    #      house only. A step out would offer itself to his next move.
                    continue
                if self._walks_into_the_blow(world, x, z):
                    # [ru] В пасть хищника не ходят: такое направление остаётся
                    #      на последний случай, когда другого выхода нет.
                    # [en] Not into the predator's jaws: such a direction stays for
                    #      the last case, when no other way exists.
                    risky.append(index)
                    continue
            edge = tuple(sorted(((self.x, self.z), (x, z))))
            if edge not in self.visited_edges_set:
                candidates.append(index)
            else:
                fallback.append(index)
        choices = candidates or fallback or risky
        if not choices:
            held = self._shelter_hold(world)
            if held is not None:
                return held
            self.dir_index = (self.dir_index + 1) % len(DIRECTIONS)
            return {"success": False, "reason": "no_free_direction", "effects": {"heading": self.heading}}
        margins = {index: self._hazard_margin(world, *self._cell_at(index)) for index in choices}
        if self._known_fires(world) and max(margins.values()) < FIRE_CAUTION_MARGIN:
            # [ru] Костёр в двух шагах: среди свободных направлений берём те, что
            #      дают наибольший запас до зоны ожога. Входить в саму зону уже
            #      запретил _hazard_blocks, поэтому дальше этого запаса безопасность
            #      не должна перебивать прямой ход — иначе бот уходит в дальний угол
            #      и топчется у стены.
            # [en] A campfire is two steps away: among the free directions take the
            #      ones with the largest margin from the burn zone. Entering the zone
            #      itself is already forbidden by _hazard_blocks, so beyond this
            #      margin safety must not outrank a straight walk — otherwise the bot
            #      retreats to the far corner and paces against the wall.
            best_margin = max(margins.values())
            choices = [index for index in choices if margins[index] >= best_margin]
        self.dir_index = self._straight_on(choices)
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
