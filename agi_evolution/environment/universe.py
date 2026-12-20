# agi_evolution/environment/universe.py
"""
[ru] Universe: виртуальная тренировочная, тестовая и демонстрационная среда.
[en] Universe: a virtual training, test and demo environment.

The Universe owns the landscape, world objects, bots, the episode state machine
and developer commands. It is a pure Python logic engine: it does not render,
does not import pygame and does not reach into the psyche of a bot.

Interaction with a bot happens through sensory setters (``receive_sensation``)
and the normal ``Bot.step(world)`` control loop. The Universe never chooses an
action for the bot.
"""

from __future__ import annotations

import copy
import inspect
import math
import random
from collections import deque
from dataclasses import asdict, dataclass, field
from typing import Any, Deque, Dict, Iterable, List, Optional, Tuple

from agi_evolution.environment.landscape import Landscape
from agi_evolution.environment.objects import (
    UniverseObject,
    distance,
    make_object,
)

VALID_MODES = ("training", "test", "demo")
VALID_STATES = ("idle", "running", "paused", "stopped", "finished")


@dataclass
class UniverseConfig:
    """[ru] Настройки эпизода Universe."""
    """[en] Universe episode settings."""

    width: int = 20
    height: int = 20
    cell_size: float = 1.0
    seed: int = 0
    mode: str = "demo"
    scenario: str = "universe"
    max_steps: int = 1000
    default_terrain: str = "plain"
    task: Optional[str] = None
    goal: Optional[Tuple[float, float]] = None
    success_criteria: Dict[str, Any] = field(default_factory=dict)
    # [ru] Костры по умолчанию горят постоянно; расход топлива включается
    #      только явным ненулевым fire_decay.
    # [en] Campfires burn forever by default; fuel consumption is enabled only
    #      by an explicit non-zero fire_decay.
    fire_decay: float = 0.0
    fire_damage: float = 8.0
    predator_damage: float = 10.0
    # [ru] Лечение в укрытии: за шаг бот восстанавливает эту долю от
    #      максимального здоровья (укрытие даёт защиту и бесконечный припас).
    # [en] Recovery inside a shelter: each step the bot regains this share of
    #      its maximum health (a shelter gives protection and an unlimited stock).
    shelter_heal_rate: float = 0.10
    # [ru] Дальность «зрения» хищника: он замечает бота только ближе этого
    #      расстояния и теряет его из вида, когда бот дальше.
    # [en] The predator's "sight" range: it notices the bot only within this
    #      distance and loses it from sight when the bot is farther away.
    predator_range: float = 5.0
    prey_flee_range: float = 3.0
    # [ru] Ловля добычи учитывает и диагональную соседнюю клетку (√2 ≈ 1.41).
    # [en] Prey catching also accepts the diagonal neighbour cell (√2 ≈ 1.41).
    prey_catch_range: float = 1.5
    # [ru] Хищник считается «в соседней клетке» с ботом, если расстояние
    #      не больше этого значения (учитывает диагональ √2 ≈ 1.41).
    # [en] The predator counts as "in an adjacent cell" with the bot when the
    #      distance is within this value (accounts for the diagonal √2 ≈ 1.41).
    predator_adjacent_distance: float = 1.5
    # [ru] Дистанция обмена пищей/знаниями с соплеменником (соседняя клетка).
    # [en] Distance for exchanging food/knowledge with a kinsman (adjacent cell).
    share_range: float = 1.5
    # [ru] Порог здоровья соплеменника: ниже него Universe сообщает соседям
    #      о раненом соплеменнике (событие для эмоциональной оценки).
    # [en] Kinsman health threshold: below it Universe notifies neighbours about
    #      an injured kinsman (an event for emotional appraisal).
    kin_health_threshold: float = 30.0
    # [ru] Оставлено для совместимости со старыми сценариями/тестами; критерий
    #      «убежать от хищника» больше не требует дистанции, а следит, чтобы
    #      хищник не оказался в соседней клетке.
    # [en] Kept for compatibility with old scenarios/tests; the "escape the
    #      predator" criterion no longer needs distance, it watches that the
    #      predator never reaches an adjacent cell.
    predator_escape_distance: float = 8.0
    log_limit: int = 2000
    log_steps: bool = False

    def __post_init__(self) -> None:
        self.width = max(1, int(self.width))
        self.height = max(1, int(self.height))
        self.cell_size = max(0.01, float(self.cell_size))
        self.max_steps = max(0, int(self.max_steps))
        self.fire_decay = max(0.0, float(self.fire_decay))
        self.fire_damage = max(0.0, float(self.fire_damage))
        self.predator_damage = max(0.0, float(self.predator_damage))
        self.shelter_heal_rate = max(0.0, min(1.0, float(self.shelter_heal_rate)))
        self.predator_range = max(0.0, float(self.predator_range))
        self.prey_flee_range = max(0.0, float(self.prey_flee_range))
        self.prey_catch_range = max(0.0, float(self.prey_catch_range))
        self.predator_adjacent_distance = max(0.0, float(self.predator_adjacent_distance))
        self.share_range = max(0.0, float(self.share_range))
        self.kin_health_threshold = max(0.0, float(self.kin_health_threshold))
        self.predator_escape_distance = max(0.0, float(self.predator_escape_distance))
        self.log_limit = max(1, int(self.log_limit))
        if self.mode not in VALID_MODES:
            raise ValueError(f"unknown universe mode: {self.mode!r}")
        if isinstance(self.goal, dict):
            self.goal = (float(self.goal.get("x", 0.0)), float(self.goal.get("z", 0.0)))
        elif self.goal is not None:
            self.goal = (float(self.goal[0]), float(self.goal[1]))


@dataclass
class ViewState:
    """[ru] Состояние камеры для будущего рендера."""
    """[en] Camera state for a future renderer."""

    yaw: float = 45.0
    pitch: float = 30.0
    zoom: float = 1.0
    pan_x: float = 0.0
    pan_z: float = 0.0
    selected_id: Optional[str] = None
    selected_type: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "yaw": self.yaw,
            "pitch": self.pitch,
            "zoom": self.zoom,
            "pan_x": self.pan_x,
            "pan_z": self.pan_z,
            "selected_id": self.selected_id,
            "selected_type": self.selected_type,
        }


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _sign(value: float) -> int:
    if value > 0:
        return 1
    if value < 0:
        return -1
    return 0


class Universe:
    """[ru] Логический движок виртуальной среды."""
    """[en] Logic engine of the virtual environment."""

    def __init__(
        self,
        config: Optional[UniverseConfig] = None,
        *,
        landscape: Any = None,
        landscape_patches: Optional[Iterable[Dict[str, Any]]] = None,
        objects: Optional[Iterable[Any]] = None,
        bots: Optional[Iterable[Any]] = None,
    ) -> None:
        self.config = config or UniverseConfig()
        self.rng = random.Random(self.config.seed)
        self.landscape = self._build_landscape(landscape, landscape_patches)
        self.objects: List[UniverseObject] = []
        self.bots: List[Any] = []
        self.task: Optional[str] = self.config.task
        self.goal: Optional[Tuple[float, float]] = self.config.goal
        self.state = "idle"
        self.step_index = 0
        self.success: Optional[bool] = None
        self.finish_reason: Optional[str] = None
        self.logs: Deque[Dict[str, Any]] = deque(maxlen=self.config.log_limit)
        self.view = ViewState()
        self._baseline_objects: Optional[List[Dict[str, Any]]] = None
        self._baseline_bots: Optional[Dict[str, Dict[str, Any]]] = None
        # [ru] Счётчики задач: пойманная добыча, обойдённые клетки, атаки хищника.
        # [en] Task counters: caught prey, visited cells, predator strikes.
        self._caught_prey_ids: set = set()
        self._visited_cells: set = set()
        self._predator_struck = False
        # [ru] «Убежать от хищника»: защёлка взводится, если хищник хотя бы раз
        #      оказался в соседней клетке с ботом (недопустимо).
        # [en] "Escape the predator": latched when a predator ever ends up in a
        #      cell adjacent to the bot (which is forbidden).
        self._predator_adjacent = False
        # [ru] Счётчики огня и укрытия: сколько ожогов получил бот, сколько
        #      шагов он провёл в жилище и сколько здоровья там восстановил.
        # [en] Fire and shelter counters: burn damage the bot took, how many
        #      steps it spent inside a shelter and how much health it regained.
        self._fire_damage_taken = 0.0
        self._sheltered_steps = 0
        self._healed_in_shelter = 0.0
        # [ru] Социальные счётчики и уже приветствованные пары.
        # [en] Social counters and already greeted pairs.
        self._greetings = 0
        self._food_shared = 0
        self._knowledge_shared = 0
        self._greeted: set = set()
        # [ru] Достижение цели засчитывается один раз: если бот уже заходил
        #      в клетку цели, задача остаётся выполненной и после ухода.
        # [en] Reaching the goal is latched: once the bot has stepped into the
        #      goal cell the task stays done even after leaving it.
        self._goal_reached = False
        self._initial_counts: Dict[str, int] = {}
        self._passable_cells = 0

        for spec in objects or []:
            self.add_object(spec)
        for bot in bots or []:
            self.add_bot(bot)

        # [ru] Полный reset возвращает сцену к состоянию конструирования.
        # [en] A full reset returns the stage to its construction state.
        self._construction_landscape = copy.deepcopy(self.landscape.to_dict())
        self._construction_objects = [
            copy.deepcopy(obj.to_dict()) for obj in self.objects
        ]
        self._construction_bots = list(self.bots)
        self._recompute_initial_counts()

        self.log(
            "world",
            "universe",
            "created",
            mode=self.config.mode,
            scenario=self.config.scenario,
            bounds=self.landscape.bounds,
            objects=len(self.objects),
            bots=len(self.bots),
        )

    # ------------------------------------------------------------------- setup
    def _build_landscape(
        self,
        landscape: Any,
        patches: Optional[Iterable[Dict[str, Any]]],
    ) -> Landscape:
        if isinstance(landscape, Landscape):
            result = landscape
        elif isinstance(landscape, dict):
            result = Landscape.from_dict(landscape)
        else:
            result = Landscape.default(
                self.config.width,
                self.config.height,
                terrain=self.config.default_terrain,
                patches=patches,
            )
        result.cell_size = self.config.cell_size
        return result

    @property
    def world_size(self) -> int:
        return self.landscape.width

    @property
    def bounds(self) -> Tuple[int, int, int, int]:
        return self.landscape.bounds

    @property
    def running(self) -> bool:
        return self.state == "running"

    @property
    def finished(self) -> bool:
        return self.state == "finished"

    # ------------------------------------------------------------------- world
    def is_within_world(self, x: Any, z: Any) -> bool:
        """[ru] Координата внутри границ сетки."""
        return bool(self.landscape.in_bounds(x, z))

    def is_walkable(self, x: Any, z: Any) -> bool:
        """[ru] Координата внутри сетки и проходима по рельефу."""
        return bool(self.landscape.in_bounds(x, z) and self.landscape.is_passable(x, z))

    def terrain_at(self, x: Any, z: Any) -> Optional[str]:
        return self.landscape.terrain_at(x, z)

    def terrain_cost(self, x: Any, z: Any) -> Optional[float]:
        cell = self.landscape.cell_at(x, z)
        if cell is None:
            return None
        return float(cell.resolved()["cost"])

    def get_object_at(self, x: Any, z: Any) -> Optional[UniverseObject]:
        for obj in self.objects:
            if not obj.active:
                continue
            half = float(obj.radius or 0.5)
            if abs(float(x) - obj.x) < half and abs(float(z) - obj.z) < half:
                return obj
        return None

    def object_by_id(self, object_id: str) -> Optional[UniverseObject]:
        for obj in self.objects:
            if obj.object_id == object_id:
                return obj
        return None

    def add_object(
        self,
        spec: Any = None,
        *,
        kind: Optional[str] = None,
        x: Optional[float] = None,
        z: Optional[float] = None,
        **kwargs: Any,
    ) -> UniverseObject:
        if kind is not None:
            kwargs["kind"] = kind
        if x is not None:
            kwargs["x"] = float(x)
        if z is not None:
            kwargs["z"] = float(z)
        obj = make_object(spec, **kwargs)
        obj.created_step = self.step_index
        obj.last_step = self.step_index
        self.objects.append(obj)
        in_bounds = self.landscape.in_bounds(obj.x, obj.z)
        passable = self.landscape.is_passable(obj.x, obj.z)
        self.log(
            "object",
            obj.object_id,
            "spawned",
            kind=obj.kind,
            x=obj.x,
            z=obj.z,
            in_bounds=in_bounds,
            passable=passable,
        )
        if not in_bounds:
            self.log("world", "universe", "object_out_of_bounds", object_id=obj.object_id)
        elif not passable:
            self.log("world", "universe", "object_on_impassable_terrain", object_id=obj.object_id)
        return obj

    def add_food(self, x: float, z: float, **kwargs: Any) -> UniverseObject:
        return self.add_object(kind="food", x=x, z=z, **kwargs)

    def add_fire(self, x: float, z: float, **kwargs: Any) -> UniverseObject:
        return self.add_object(kind="fire", x=x, z=z, **kwargs)

    def add_prey(self, x: float, z: float, **kwargs: Any) -> UniverseObject:
        return self.add_object(kind="prey", x=x, z=z, **kwargs)

    def add_predator(self, x: float, z: float, **kwargs: Any) -> UniverseObject:
        return self.add_object(kind="predator", x=x, z=z, **kwargs)

    def add_shelter(
        self,
        x: float,
        z: float,
        *,
        entry_roles: Optional[List[str]] = None,
        unlimited_food: bool = True,
        **kwargs: Any,
    ) -> UniverseObject:
        """[ru] Поставить укрытие/жилище: вход только для указанных ролей,
        защита от хищника и огня, неограниченный запас еды внутри.
        [en] Place a shelter/home: only the given roles may enter, it protects
        from the predator and fire and holds unlimited food."""
        metadata = dict(kwargs.pop("metadata", {}) or {})
        metadata.setdefault("entry_roles", list(entry_roles or ["player", "kin"]))
        metadata.setdefault("unlimited_food", bool(unlimited_food))
        return self.add_object(kind="shelter", x=x, z=z, metadata=metadata, **kwargs)

    def add_kin(
        self,
        bot: Any,
        *,
        x: Optional[float] = None,
        z: Optional[float] = None,
        heading: Optional[int] = None,
    ) -> Any:
        """[ru] Добавить соплеменника: переданный бот с ролью "kin".
        Создание бота — забота вызывающего слоя (Bot.spawn_kin)."""
        """[en] Add a kinsman: the given bot with role "kin". Bot creation is
        the caller's job (Bot.spawn_kin)."""
        if bot is None:
            raise ValueError("add_kin requires a bot instance; use Bot.spawn_kin()")
        try:
            setattr(bot, "role", "kin")
            body = getattr(bot, "body", None)
            if body is not None:
                setattr(body, "role", "kin")
        except Exception:  # pragma: no cover - defensive
            pass
        self.add_bot(bot, x=x, z=z, heading=heading)
        return bot

    def emit_sound(
        self,
        x: float,
        z: float,
        *,
        sound: str = "loud_clap",
        loudness: float = 1.0,
        **kwargs: Any,
    ) -> UniverseObject:
        """[ru] Создать слышимый объект-источник звука (например, хлопок)."""
        """[en] Create an audible sound-source object (for example, a clap)."""
        kwargs.setdefault("image", "clap")
        kwargs.setdefault("name", sound)
        return self.add_object(
            kind="clap",
            x=x,
            z=z,
            sound=sound,
            loudness=max(0.0, float(loudness)),
            **kwargs,
        )

    def clap(self, x: float, z: float, *, loudness: float = 1.0) -> UniverseObject:
        return self.emit_sound(x, z, sound="loud_clap", loudness=loudness)

    def remove_object(self, target: Any = None, *, object_id: Optional[str] = None) -> bool:
        obj = self._resolve_object(target if target is not None else object_id)
        if obj is None:
            return False
        if obj in self.objects:
            self.objects.remove(obj)
        obj.active = False
        self.log("object", obj.object_id, "removed", kind=obj.kind, x=obj.x, z=obj.z)
        return True

    def _resolve_object(self, target: Any) -> Optional[UniverseObject]:
        if isinstance(target, UniverseObject):
            return target
        if isinstance(target, str):
            return self.object_by_id(target)
        if isinstance(target, dict):
            return self.object_by_id(str(target.get("object_id") or target.get("id")))
        return None

    # -------------------------------------------------------------------- bots
    def add_bot(
        self,
        bot: Any,
        *,
        x: Optional[float] = None,
        z: Optional[float] = None,
        heading: Optional[int] = None,
    ) -> Any:
        if bot is None:
            raise ValueError("bot is required")
        if bot not in self.bots:
            self.bots.append(bot)
        self._place_bot(bot, x=x, z=z, heading=heading)
        self.log(
            "world",
            "universe",
            "bot_added",
            bot_id=self._bot_id(bot),
            x=self._bot_x(bot),
            z=self._bot_z(bot),
        )
        return bot

    def remove_bot(self, target: Any = None) -> bool:
        bot = self._resolve_bot(target)
        if bot is None:
            return False
        if bot in self.bots:
            self.bots.remove(bot)
        self.log("world", "universe", "bot_removed", bot_id=self._bot_id(bot))
        return True

    def _place_bot(
        self,
        bot: Any,
        *,
        x: Optional[float] = None,
        z: Optional[float] = None,
        heading: Optional[int] = None,
    ) -> None:
        if x is not None:
            try:
                bot.x = float(x)
            except Exception:
                body = getattr(bot, "body", None)
                if body is not None:
                    body.x = float(x)
        if z is not None:
            try:
                bot.z = float(z)
            except Exception:
                body = getattr(bot, "body", None)
                if body is not None:
                    body.z = float(z)
        if heading is not None:
            body = getattr(bot, "body", bot)
            if hasattr(body, "dir_index"):
                body.dir_index = int(heading) % 4
            elif hasattr(bot, "angle"):
                bot.angle = float(heading) * 90.0

    def _resolve_bot(self, target: Any) -> Optional[Any]:
        if target is None:
            return None
        if target in self.bots:
            return target
        if isinstance(target, str):
            for bot in self.bots:
                if self._bot_id(bot) == target:
                    return bot
            return None
        bot_id = getattr(target, "bot_id", None)
        if bot_id is not None:
            for bot in self.bots:
                if self._bot_id(bot) == bot_id:
                    return bot
        return None

    @staticmethod
    def _bot_id(bot: Any) -> str:
        return str(getattr(bot, "bot_id", None) or f"bot-{id(bot):x}")

    @staticmethod
    def _bot_emotion_state(bot: Any) -> Tuple[Optional[str], float]:
        """[ru] Текущая эмоция и интенсивность из эмоционального скила бота.
        [en] Current emotion and intensity from the bot's emotion skill."""
        mind = getattr(bot, "mind", None)
        skills = getattr(mind, "skills", None)
        if isinstance(skills, dict):
            for skill in skills.values():
                if getattr(skill, "kind", "") != "emotion":
                    continue
                current = getattr(skill, "current", None)
                if current is None:
                    continue
                emotion = str(getattr(current, "emotion", "") or "")
                if not emotion:
                    continue
                try:
                    intensity = float(getattr(current, "intensity", 0.0) or 0.0)
                except (TypeError, ValueError):
                    intensity = 0.0
                return emotion, intensity
        return None, 0.0

    @staticmethod
    def _bot_x(bot: Any) -> float:
        return float(getattr(bot, "x", getattr(getattr(bot, "body", None), "x", 0.0)) or 0.0)

    @staticmethod
    def _bot_z(bot: Any) -> float:
        return float(getattr(bot, "z", getattr(getattr(bot, "body", None), "z", 0.0)) or 0.0)

    @staticmethod
    def _bot_health(bot: Any) -> float:
        value = getattr(bot, "health", None)
        if value is None:
            value = getattr(getattr(bot, "body", None), "health", 0.0)
        return float(value or 0.0)

    @staticmethod
    def _bot_alive(bot: Any) -> bool:
        value = getattr(bot, "alive", None)
        if value is None:
            return Universe._bot_health(bot) > 0.0
        return bool(value)

    @staticmethod
    def _bot_food_collected(bot: Any) -> int:
        body = getattr(bot, "body", None)
        if body is not None and hasattr(body, "food_collected"):
            return int(getattr(body, "food_collected", 0) or 0)
        return int(getattr(bot, "food_collected", 0) or 0)

    @staticmethod
    def _bot_role(bot: Any) -> str:
        """[ru] Роль бота: игрок или соплеменник/помощник."""
        """[en] Bot role: player or kinsman/helper."""
        role = getattr(bot, "role", None)
        if role is None:
            role = getattr(getattr(bot, "body", None), "role", None)
        return str(role or "player")

    def _player_bots(self) -> List[Any]:
        """[ru] Боты-игроки: без соплеменников (role='kin')."""
        """[en] Player bots only: kinsmen (role='kin') are excluded."""
        return [bot for bot in self.bots if self._bot_role(bot) != "kin"]

    def _bot_sheltered(self, bot: Any) -> bool:
        """[ru] Стоит ли бот в укрытии, доступном его роли.
        [en] Whether the bot stands inside a shelter allowed for its role."""
        obj = self.get_object_at(self._bot_x(bot), self._bot_z(bot))
        if obj is None or getattr(obj, "kind", None) != "shelter":
            return False
        allowed = obj.metadata.get("entry_roles") or ["player", "kin"]
        return self._bot_role(bot) in allowed

    # ------------------------------------------------------------- social layer
    def _nearest_other_bot(self, bot: Any, distance_limit: float) -> Optional[Any]:
        best: Optional[Any] = None
        best_dist = float(distance_limit)
        for other in self.bots:
            if other is bot or not self._bot_alive(other):
                continue
            gap = distance(bot, other)
            if gap <= best_dist:
                best = other
                best_dist = gap
        return best

    def _transfer_food(self, donor: Any, recipient: Any, amount: int = 1) -> bool:
        donor_body = getattr(donor, "body", donor)
        recipient_body = getattr(recipient, "body", recipient)
        giver = getattr(donor_body, "_share_food", None)
        if callable(giver):
            donor_id = self._bot_id(donor)
            recipient_id = self._bot_id(recipient)
            health_before = self._bot_health(recipient)
            food_before = int(getattr(recipient_body, "food_reserve", 0) or 0)
            result = giver(recipient_body, amount)
            if isinstance(result, dict) and result.get("success"):
                self._food_shared += int(amount)
                health_after = self._bot_health(recipient)
                food_after = int(getattr(recipient_body, "food_reserve", 0) or 0)
                self.log(
                    "world",
                    "universe",
                    "food_shared",
                    donor=donor_id,
                    recipient=recipient_id,
                    amount=int(amount),
                    donor_health=round(self._bot_health(donor), 2),
                    recipient_health_before=round(health_before, 2),
                    recipient_health_after=round(health_after, 2),
                )
                # [ru] Запись в логе получателя: по ней видно, что соплеменник
                #      действительно получил еду и его здоровье выросло.
                # [en] Recipient-side log entry: shows the kinsman actually
                #      received food and their health increased.
                self.log(
                    "bot",
                    recipient_id,
                    "received_food",
                    donor=donor_id,
                    amount=int(amount),
                    health_before=round(health_before, 2),
                    health_after=round(health_after, 2),
                    health_gain=round(health_after - health_before, 2),
                    food_reserve_before=food_before,
                    food_reserve_after=food_after,
                )
                return True
        return False

    def _transfer_knowledge(self, donor: Any, recipient: Any) -> int:
        donor_mem = getattr(getattr(donor, "body", donor), "map_memory", None)
        recipient_mem = getattr(getattr(recipient, "body", recipient), "map_memory", None)
        if donor_mem is None or recipient_mem is None:
            return 0
        added = int(recipient_mem.merge(donor_mem.diff(recipient_mem)))
        if added:
            self._knowledge_shared += added
            self.log(
                "world",
                "universe",
                "knowledge_shared",
                donor=self._bot_id(donor),
                recipient=self._bot_id(recipient),
                cells=added,
            )
        return added

    def _deliver_greeting(self, a: Any, b: Any) -> None:
        """[ru] Обоюдная передача пиктограмм внешнего вида."""
        """[en] Mutual exchange of appearance pictograms."""
        for bot, other in ((a, b), (b, a)):
            self.notify_bot(
                bot,
                "greeting",
                {
                    "value": 1.0,
                    "appearance": getattr(other, "appearance", self._bot_role(other)),
                    "bot_id": self._bot_id(other),
                    "role": self._bot_role(other),
                    "position": (self._bot_x(other), self._bot_z(other)),
                },
                source=self._bot_id(other),
                log_sensation=False,
            )
        self._greetings += 1
        self.log("world", "universe", "greeted")

    def _explicit_social_target(
        self, bot: Any, kind: str, reach: float
    ) -> Optional[Any]:
        """[ru] Явная цель социального действия из последнего решения бота:
        объект-бот, bot_id, словарь или позиция в пределах досягаемости.
        [en] Explicit target of a social action from the bot's last decision:
        a bot object, bot_id, dict or position within reach."""
        actions: List[Any] = []
        decision = getattr(bot, "last_decision", None)
        if decision is not None:
            action = getattr(decision, "action", None)
            if action is not None:
                actions.append(action)
        result = getattr(bot, "last_result", None)
        if result is not None:
            action = getattr(result, "action", None)
            if action is not None:
                actions.append(action)
        for action in actions:
            action_kind = getattr(action, "kind", None)
            if action_kind is not None and str(action_kind) != kind:
                continue
            params = getattr(action, "params", None)
            params = params if isinstance(params, dict) else {}
            candidates: List[Any] = []
            for key in (
                "kin_bot_id",
                "bot_id",
                "recipient",
                "recipient_id",
                "other_bot",
                "partner",
                "target",
            ):
                if key in params and params.get(key) is not None:
                    candidates.append(params.get(key))
            target = getattr(action, "target", None)
            if target is not None:
                candidates.append(target)
            for candidate in candidates:
                resolved = self._resolve_social_target_value(bot, candidate, reach)
                if resolved is not None:
                    return resolved
        return None

    def _resolve_social_target_value(
        self, bot: Any, value: Any, reach: float
    ) -> Optional[Any]:
        if value is None:
            return None
        target: Optional[Any] = None
        if isinstance(value, dict):
            for key in ("bot_id", "recipient_id", "id"):
                if value.get(key):
                    target = self._resolve_social_target_value(bot, value[key], reach)
                    if target is not None:
                        return target
            for key in ("bot", "recipient", "target", "position"):
                if value.get(key) is not None:
                    target = self._resolve_social_target_value(bot, value[key], reach)
                    if target is not None:
                        return target
            return None
        if isinstance(value, (tuple, list)) and len(value) == 2:
            try:
                point = (float(value[0]), float(value[1]))
            except (TypeError, ValueError):
                return None
            best: Optional[Any] = None
            best_gap: Optional[float] = None
            for other in self.bots:
                if other is bot or not self._bot_alive(other):
                    continue
                gap_to_point = math.hypot(
                    self._bot_x(other) - point[0],
                    self._bot_z(other) - point[1],
                )
                if best_gap is None or gap_to_point < best_gap:
                    best = other
                    best_gap = gap_to_point
            if best is None or best_gap is None or best_gap > reach:
                return None
            target = best
        elif isinstance(value, str):
            target = self._resolve_bot(value)
        else:
            target = self._resolve_bot(value)
        if target is None or target is bot or not self._bot_alive(target):
            return None
        if distance(bot, target) > reach + 1e-9:
            return None
        return target

    def _apply_social_action(self, bot: Any, kind: str) -> Optional[Dict[str, Any]]:
        """[ru] Выполнить социальное намерение бота, адресовав его соседу.
        [en] Carry out a bot's social intent against a nearby neighbour."""
        if kind not in ("greet", "share_food", "share_knowledge"):
            return None
        if kind == "greet":
            reach = float(getattr(getattr(bot, "body", bot), "vision_range", 5.0) or 5.0)
        else:
            reach = float(self.config.share_range)
        target = self._explicit_social_target(bot, kind, reach)
        if target is None:
            target = self._nearest_other_bot(bot, reach)
        if target is None:
            return {"success": False, "reason": "no_target_in_range"}
        target_id = self._bot_id(target)
        if kind == "greet":
            key = tuple(sorted((self._bot_id(bot), target_id)))
            if key not in self._greeted:
                self._greeted.add(key)
                self._deliver_greeting(bot, target)
                return {"success": True, "reason": None, "target": target_id}
            return {"success": False, "reason": "already_greeted", "target": target_id}
        if kind == "share_food":
            if self._transfer_food(bot, target):
                return {
                    "success": True,
                    "reason": None,
                    "target": target_id,
                    "amount": 1,
                    "target_health": round(self._bot_health(target), 2),
                }
            return {"success": False, "reason": "transfer_failed", "target": target_id}
        shared = self._transfer_knowledge(bot, target)
        if shared > 0:
            return {
                "success": True,
                "reason": None,
                "target": target_id,
                "amount": int(shared),
            }
        return {"success": False, "reason": "nothing_to_share", "target": target_id}

    # -------------------------------------------------------------- sensations
    def notify_bot(
        self,
        bot: Any,
        channel: str = "signal",
        payload: Any = None,
        *,
        log_sensation: bool = True,
        **kwargs: Any,
    ) -> Optional[Dict[str, Any]]:
        """
        [ru] Подать сигнал боту через сеттер органа чувств.
        [en] Inject a signal into a bot through its sensory setter.
        """
        target = self._resolve_bot(bot)
        if target is None:
            self.log("world", "universe", "notify_unknown_bot", bot_id=str(bot))
            return None
        result: Optional[Dict[str, Any]] = None
        receiver = getattr(target, "receive_sensation", None)
        if callable(receiver):
            result = receiver(channel, payload, **kwargs)
        else:
            body = getattr(target, "body", None)
            body_receiver = getattr(body, "receive_sensation", None)
            if callable(body_receiver):
                result = body_receiver(channel, payload, **kwargs)
            else:
                notifier = getattr(target, "notify", None)
                if callable(notifier):
                    notifier(channel, payload)
                    result = {"channel": channel, "payload": payload}
        if log_sensation:
            self.log(
                "bot",
                self._bot_id(target),
                "sensation",
                channel=channel,
                payload=payload,
            )
        return result

    def notify_bots(
        self,
        channel: str = "signal",
        payload: Any = None,
        **kwargs: Any,
    ) -> List[Optional[Dict[str, Any]]]:
        return [self.notify_bot(bot, channel, payload, **kwargs) for bot in self.bots]

    # ------------------------------------------------- environment -> senses
    @staticmethod
    def _bot_ranges(bot: Any) -> Dict[str, float]:
        """[ru] Сенсорные поля конкретного бота в клетках."""
        """[en] A concrete bot's sensory fields in cells."""
        body = getattr(bot, "body", bot)

        def number(name: str, default: float) -> float:
            value = getattr(body, name, None)
            try:
                return max(0.0, float(value))
            except (TypeError, ValueError):
                return default

        return {
            "vision": number("vision_range", number("perception_range", 5.0)),
            "hearing": number("hearing_range", 3.0),
            "touch": number("touch_range", 1.0),
            "smell": number("smell_range", 1.5),
        }

    def _broadcast_sensations(self) -> None:
        """[ru] После шага бота просмотреть объекты и подать сигналы в сенсоры.

        Объект сообщает запах, голос, изображение-пиктограмму и контактное
        воздействие. Бот получит сигналы на следующей итерации своего шага и
        сверит их со своими рефлексами.
        """
        """[en] After a bot step, scan objects and push signals into its senses.

        Every object reports smell, voice, pictogram image and contact effect.
        The bot consumes them on its next step and matches its reflexes.
        """
        for bot in list(self.bots):
            if not self._bot_alive(bot):
                continue
            body = getattr(bot, "body", bot)
            clearer = getattr(body, "clear_sensations", None)
            if callable(clearer):
                try:
                    clearer()
                except TypeError:  # pragma: no cover - defensive
                    pass
            ranges = self._bot_ranges(bot)
            bx = self._bot_x(bot)
            bz = self._bot_z(bot)
            smell_items: List[Dict[str, Any]] = []
            sound_items: List[Dict[str, Any]] = []
            vision_items: List[Dict[str, Any]] = []
            touch_items: List[Dict[str, Any]] = []
            for obj in self.objects:
                if not obj.active:
                    continue
                dx = float(obj.x) - bx
                dz = float(obj.z) - bz
                dist = math.hypot(dx, dz)
                position = [float(obj.x), float(obj.z)]
                base = {
                    "object_id": obj.object_id,
                    "kind": obj.kind,
                    "position": position,
                }
                if obj.smell and dist <= ranges["smell"]:
                    smell_items.append({
                        **base,
                        "signal": obj.smell,
                        "value": 1.0,
                    })
                if obj.sound and dist <= ranges["hearing"]:
                    loudness = float(obj.loudness or 0.0)
                    if loudness <= 0.0:
                        loudness = 0.3
                    sound_items.append({
                        **base,
                        "signal": "loud_sound",
                        "value": loudness,
                        "sound": obj.sound,
                        "text": obj.sound,
                        "loudness": loudness,
                        # [ru] Разложенный сигнал: и общий loud_sound, и имя
                        #      звука (crackling/wolf_howl/prey_call).
                        # [en] Per-item signals: generic loud_sound plus the
                        #      sound name (crackling/wolf_howl/prey_call).
                        "signals": {"loud_sound": loudness, str(obj.sound): loudness},
                    })
                if obj.image and dist <= ranges["vision"]:
                    vision_items.append({
                        **base,
                        "signal": "image",
                        "value": 1.0,
                        "image": obj.image,
                    })
                contact = max(ranges["touch"], float(obj.radius or 0.0) + 0.5)
                if dist > contact:
                    continue
                if obj.kind in ("fire", "explosion") or (
                    obj.temperature is not None and float(obj.temperature) > 60.0
                ):
                    heat = min(1.0, float(obj.temperature or 800.0) / 800.0)
                    touch_items.append({
                        **base,
                        "signal": "touch_heat",
                        "value": max(0.3, heat),
                        "temperature": obj.temperature,
                    })
                elif obj.kind in ("predator",) or float(obj.danger_level or 0.0) > 0.0:
                    touch_items.append({
                        **base,
                        "signal": "touch_hit",
                        "value": 1.0,
                    })
            packets = (
                ("smell", smell_items),
                ("sound", sound_items),
                ("vision", vision_items),
                ("touch", touch_items),
            )
            for channel, items in packets:
                if not items:
                    continue
                signals: Dict[str, float] = {}
                for item in items:
                    signal = str(item.get("signal"))
                    signals[signal] = max(
                        float(signals.get(signal, 0.0)),
                        float(item.get("value", 0.0)),
                    )
                    # [ru] Для звуков добавляем индивидуальный сигнал по имени
                    #      звука (crackling, wolf_howl, prey_call), чтобы
                    #      инстинкты могли различать источники по комплексу.
                    # [en] For sounds also add a per-name signal (crackling,
                    #      wolf_howl, prey_call) so instincts can tell sources
                    #      apart within a complex.
                    specific = item.get("sound")
                    if channel == "sound" and specific:
                        name = str(specific)
                        signals[name] = max(
                            float(signals.get(name, 0.0)),
                            float(item.get("value", 0.0)),
                        )
                payload = {
                    "value": max(float(item.get("value", 0.0)) for item in items),
                    "items": items,
                    "signals": signals,
                }
                self.notify_bot(
                    bot,
                    channel,
                    payload,
                    source="universe",
                    log_sensation=False,
                )
            # [ru] Сообщение о здоровье соседних соплеменников: раненый
            #      соплеменник (health < порога) — событие для эмоциональной
            #      оценки и помощи (share_food).
            # [en] Message about nearby kinsmen's health: an injured kinsman
            #      (health below threshold) is an event for emotional appraisal
            #      and help (share_food).
            kin_items: List[Dict[str, Any]] = []
            for other in list(self.bots):
                if other is bot or not self._bot_alive(other):
                    continue
                if self._bot_role(other) != "kin":
                    continue
                gap = distance(bot, other)
                if gap > float(self.config.share_range) + 1e-9:
                    continue
                health = self._bot_health(other)
                kind_health = health < float(self.config.kin_health_threshold)
                kin_items.append({
                    "bot_id": self._bot_id(other),
                    "role": self._bot_role(other),
                    "health": health,
                    "threshold": float(self.config.kin_health_threshold),
                    "injured": bool(kind_health),
                    "position": [self._bot_x(other), self._bot_z(other)],
                    "distance": float(gap),
                    "alive": True,
                })
            if kin_items:
                kin_items.sort(key=lambda item: item["distance"])
                injured_count = sum(1 for item in kin_items if item["injured"])
                self.notify_bot(
                    bot,
                    "kin_health",
                    {
                        "value": 1.0 if injured_count else 0.0,
                        "items": kin_items,
                        "signals": {
                            "kin_injured": 1.0 if injured_count else 0.0,
                            "kin_health": kin_items[0]["health"],
                        },
                    },
                    source="universe",
                    log_sensation=False,
                )
            if self.goal is not None:
                # [ru] Пока в поле зрения бот получает сигнал о приближении к
                #      цели. Но преследовать её он начинает только когда все
                #      прочие задачи (кроме пассивного «выжить N шагов») уже
                #      выполнены — тогда Universe сообщает и приоритет, и
                #      координату цели, чтобы бот мог дойти и удержать её,
                #      убегая от хищника и возвращаясь.
                # [en] While the goal is in sight the bot gets a proximity
                #      signal. It only starts pursuing the goal once every
                #      other task (except the passive survive-N-steps) is done;
                #      then the Universe also reports the priority and the goal
                #      position so the bot can reach and hold it, fleeing from
                #      a predator and coming back.
                goal_x = float(self.goal[0])
                goal_z = float(self.goal[1])
                goal_distance = math.hypot(goal_x - bx, goal_z - bz)
                in_vision = goal_distance <= ranges["vision"]
                pursuing = self._only_goal_remaining()
                if in_vision or pursuing:
                    signals = {}
                    if in_vision:
                        signals["goal_vision"] = 1.0
                    if pursuing:
                        signals["goal_priority"] = 1.0
                    self.notify_bot(
                        bot,
                        "goal",
                        {
                            "value": 1.0,
                            "signal": "goal_vision" if in_vision else "goal_priority",
                            "signals": signals,
                            "position": [goal_x, goal_z],
                            "distance": goal_distance,
                        },
                        source="universe",
                        log_sensation=False,
                    )

    # ------------------------------------------------------------------- state
    def start(self) -> Dict[str, Any]:
        if self.state == "finished":
            return {"ok": False, "error": "finished; restart or reset first"}
        if self.state == "stopped":
            return {"ok": False, "error": "stopped; restart or reset first"}
        if self.state == "running":
            return {"ok": True, "state": self.state, "already_running": True}
        if self._baseline_objects is None:
            self._capture_baseline()
            # [ru] Считаем «исходное» количество объектов на момент старта:
            #      объекты, добавленные после конструктора, тоже учитываются.
            # [en] Initial counts are taken at start time, including objects
            #      added after construction.
            self._recompute_initial_counts()
        if self.state == "paused":
            self.state = "running"
            self.log("world", "universe", "resumed")
            return {"ok": True, "state": self.state}
        self.state = "running"
        self.log("world", "universe", "started", scenario=self.config.scenario)
        self._broadcast_sensations()
        return {"ok": True, "state": self.state}

    def pause(self) -> Dict[str, Any]:
        if self.state != "running":
            return {"ok": False, "error": f"cannot pause from {self.state}"}
        self.state = "paused"
        self.log("world", "universe", "paused")
        return {"ok": True, "state": self.state}

    def resume(self) -> Dict[str, Any]:
        if self.state == "paused":
            self.state = "running"
            self.log("world", "universe", "resumed")
            return {"ok": True, "state": self.state}
        if self.state == "idle":
            return self.start()
        return {"ok": False, "error": f"cannot resume from {self.state}"}

    def stop(self) -> Dict[str, Any]:
        if self.state == "stopped":
            return {"ok": True, "state": self.state, "already_stopped": True}
        self.state = "stopped"
        self.log("world", "universe", "stopped", step=self.step_index)
        return {"ok": True, "state": self.state}

    def restart(self, *, autostart: bool = True) -> Dict[str, Any]:
        if self._baseline_objects is None:
            self._capture_baseline()
        self.objects = [
            UniverseObject.from_dict(copy.deepcopy(data))
            for data in (self._baseline_objects or [])
        ]
        self._restore_bots(self._baseline_bots or {})
        self.step_index = 0
        self.success = None
        self.finish_reason = None
        self._reset_task_counters()
        self.state = "running" if autostart else "idle"
        self.log(
            "world",
            "universe",
            "restarted",
            autostart=autostart,
            objects=len(self.objects),
        )
        return {"ok": True, "state": self.state}

    def reset(self) -> Dict[str, Any]:
        self.landscape = Landscape.from_dict(
            copy.deepcopy(self._construction_landscape)
        )
        self.landscape.cell_size = self.config.cell_size
        self.objects = [
            UniverseObject.from_dict(copy.deepcopy(data))
            for data in self._construction_objects
        ]
        self.bots = []
        for bot in self._construction_bots:
            self._reset_bot(bot)
            self.bots.append(bot)
        self.step_index = 0
        self.state = "idle"
        self.success = None
        self.finish_reason = None
        self._baseline_objects = None
        self._baseline_bots = None
        self._reset_task_counters()
        self._recompute_initial_counts()
        self.log("world", "universe", "reset")
        return {"ok": True, "state": self.state}

    def _capture_baseline(self) -> None:
        self._baseline_objects = [
            copy.deepcopy(obj.to_dict()) for obj in self.objects
        ]
        self._baseline_bots = {
            self._bot_id(bot): self._bot_state(bot) for bot in self.bots
        }

    def _recompute_initial_counts(self) -> None:
        """[ru] Исходное количество объектов и проходимых клеток для задач.
        [en] Initial object counts and passable-cell total used by task goals."""
        counts: Dict[str, int] = {}
        for obj in self.objects:
            counts[obj.kind] = counts.get(obj.kind, 0) + 1
        self._initial_counts = counts
        min_x, min_z, max_x, max_z = self.bounds
        self._passable_cells = sum(
            1
            for x in range(min_x, max_x + 1)
            for z in range(min_z, max_z + 1)
            if self.is_walkable(x, z)
        )

    def _reset_task_counters(self) -> None:
        """[ru] Обнулить прогресс задач перед новым прогоном."""
        """[en] Zero task progress before a new episode."""
        self._caught_prey_ids.clear()
        self._visited_cells.clear()
        self._predator_struck = False
        self._predator_adjacent = False
        self._fire_damage_taken = 0.0
        self._sheltered_steps = 0
        self._healed_in_shelter = 0.0
        self._goal_reached = False
        self._greetings = 0
        self._food_shared = 0
        self._knowledge_shared = 0
        self._greeted.clear()

    def _bot_state(self, bot: Any) -> Dict[str, Any]:
        body = getattr(bot, "body", None)
        return {
            "x": self._bot_x(bot),
            "z": self._bot_z(bot),
            "health": self._bot_health(bot),
            "alive": self._bot_alive(bot),
            "food_reserve": int(getattr(bot, "food_reserve", 0) or 0),
            "food_collected": self._bot_food_collected(bot),
            "fruits": int(getattr(body, "fruits", 0) or 0),
            "meat": int(getattr(body, "meat", 0) or 0),
            "heading": int(getattr(body, "dir_index", 0) or 0),
        }

    def _restore_bots(self, states: Dict[str, Dict[str, Any]]) -> None:
        for bot in self.bots:
            state = states.get(self._bot_id(bot))
            self._reset_bot(bot)
            if state is None:
                continue
            self._place_bot(bot, x=state["x"], z=state["z"], heading=state["heading"])
            self._set_bot_health(bot, state["health"])
            body = getattr(bot, "body", bot)
            if hasattr(body, "food_reserve"):
                body.food_reserve = int(state["food_reserve"])
            if hasattr(body, "food_collected"):
                body.food_collected = int(state["food_collected"])
            if hasattr(body, "fruits"):
                body.fruits = int(state.get("fruits", 0) or 0)
            if hasattr(body, "meat"):
                body.meat = int(state.get("meat", 0) or 0)
            if hasattr(body, "caught_prey_ids"):
                body.caught_prey_ids = []
            if hasattr(body, "alive"):
                body.alive = bool(state["alive"]) and float(state["health"]) > 0.0

    def _reset_bot(self, bot: Any) -> None:
        resetter = getattr(bot, "reset", None)
        if callable(resetter):
            try:
                resetter(full=False)
            except TypeError:
                resetter()
            return
        body = getattr(bot, "body", bot)
        resetter = getattr(body, "reset", None)
        if callable(resetter):
            resetter()
        self._set_bot_health(bot, float(getattr(body, "max_hp", 100) or 100))

    # ------------------------------------------------------------------- engine
    def step(self) -> Dict[str, Any]:
        if self.state in ("stopped", "finished"):
            return {"ok": False, "error": f"cannot step from {self.state}"}
        if self._baseline_objects is None:
            self._capture_baseline()
        self.step_index += 1
        self._update_objects()
        self._step_bots()
        self._broadcast_sensations()
        self._update_interactions()
        self._update_shelter_recovery()
        self._check_completion()
        if self.config.log_steps:
            self.log("world", "universe", "step", state=self.state)
        return {
            "ok": True,
            "state": self.state,
            "step": self.step_index,
        }

    def run(self, steps: Optional[int] = None) -> Dict[str, Any]:
        if self.state != "running":
            return {
                "ok": False,
                "error": f"cannot run from {self.state}; call start first",
                "state": self.state,
            }
        limit = int(self.config.max_steps if steps is None else steps)
        ran = 0
        for _ in range(max(0, limit)):
            if self.state != "running":
                break
            self.step()
            ran += 1
        result = self.metrics()
        result.update({"ok": True, "ran": ran})
        return result

    def _step_bots(self) -> None:
        for bot in list(self.bots):
            if not self._bot_alive(bot):
                continue
            stepper = getattr(bot, "step", None)
            if not callable(stepper):
                self.log("bot", self._bot_id(bot), "step_skipped", reason="no_step_method")
                continue
            was_alive = True
            try:
                result = stepper(self, scenario=self.config.scenario)
            except Exception as exc:  # pragma: no cover - defensive isolation
                self.log(
                    "bot",
                    self._bot_id(bot),
                    "step_error",
                    error=f"{type(exc).__name__}: {exc}",
                )
                continue
            action = getattr(result, "action", None)
            action_kind = getattr(action, "kind", None)
            social: Optional[Dict[str, Any]] = None
            if action_kind:
                # [ru] Социальные намерения (приветствие, обмен пищей/знаниями)
                #      исполняет Universe, адресуя их соседу. В лог действия
                #      пишем фактический результат мира, а не ответ тела.
                # [en] Social intents (greeting, food/knowledge exchange) are
                #      carried out by the Universe against a neighbour. Log the
                #      actual world outcome instead of the body's reply.
                social = self._apply_social_action(bot, str(action_kind))
            if social is not None:
                success = bool(social.get("success", False))
                reason = social.get("reason")
            else:
                success = bool(getattr(result, "success", False))
                reason = getattr(result, "reason", None)
            action_data: Dict[str, Any] = {
                "action": action_kind,
                "success": success,
                "reason": reason,
                "reward": float(getattr(result, "reward", 0.0) or 0.0),
                # [ru] Здоровье действующего бота (игрока или соплеменника).
                # [en] Health of the acting bot (player or kinsman).
                "health": round(self._bot_health(bot), 2),
            }
            if social is not None:
                if social.get("target"):
                    action_data["target"] = social["target"]
                if social.get("amount") is not None:
                    action_data["amount"] = social["amount"]
                if social.get("target_health") is not None:
                    action_data["target_health"] = social["target_health"]
            self.log(
                "bot",
                self._bot_id(bot),
                "action",
                **action_data,
            )
            decision = getattr(bot, "last_decision", None)
            if decision is not None:
                # [ru] Отдельный лог решений: чем (рефлекс/инстинкт/…) и по
                #      какому правилу выбран действие, а также текущая эмоция.
                # [en] A dedicated decision log: which level (reflex/instinct/…)
                #      and rule picked the action, plus the current emotion.
                decision_data: Dict[str, Any] = {
                    "action": action_kind,
                    "level": getattr(decision, "source_level", None),
                    "rule": getattr(decision, "rule_id", None),
                    # [ru] Здоровье бота, принявшего решение.
                    # [en] Health of the bot that made the decision.
                    "health": round(self._bot_health(bot), 2),
                }
                emotion, intensity = self._bot_emotion_state(bot)
                if emotion:
                    decision_data["emotion"] = emotion
                    decision_data["emotion_intensity"] = round(intensity, 3)
                self.log(
                    "decision",
                    self._bot_id(bot),
                    "decide",
                    **decision_data,
                )
            if was_alive and not self._bot_alive(bot):
                self.log("bot", self._bot_id(bot), "died", step=self.step_index)

    # ------------------------------------------------------------ object logic
    def _update_objects(self) -> None:
        for obj in list(self.objects):
            if not obj.active:
                continue
            obj.last_step = self.step_index
            if obj.behavior == "fire":
                self._update_fire(obj)
            elif obj.behavior == "prey":
                self._update_prey(obj)
            elif obj.behavior == "predator":
                self._update_predator(obj)

    def _update_fire(self, obj: UniverseObject) -> None:
        initial = float(obj.metadata.setdefault("initial_fuel", max(1.0, float(obj.metadata.get("fuel", 5.0)))))
        fuel = max(0.0, float(obj.metadata.get("fuel", initial)) - self.config.fire_decay)
        obj.metadata["fuel"] = fuel
        ratio = fuel / max(1e-9, initial)
        obj.temperature = float(obj.metadata.get("temperature_base", 800.0)) * max(0.1, ratio)
        if fuel <= 0.0:
            obj.active = False
            obj.temperature = 0.0
            self.log("object", obj.object_id, "extinguished", step=self.step_index)
            return
        for bot in self.bots:
            if not self._bot_alive(bot):
                continue
            if self._bot_sheltered(bot):
                # [ru] В укрытии бот защищён от огня.
                # [en] Inside a shelter the bot is protected from fire.
                continue
            if distance(bot, obj) <= float(obj.radius) + 0.5:
                amount = self.config.fire_damage * max(0.25, ratio)
                dealt = self._damage_bot(bot, amount, source=obj, cause="fire")
                self.log(
                    "object",
                    obj.object_id,
                    "burned_bot",
                    bot_id=self._bot_id(bot),
                    damage=dealt,
                )

    def _update_predator(self, obj: UniverseObject) -> None:
        # [ru] Хищник не видит ботов, укрывшихся в жилище.
        # [en] The predator does not see bots hidden in a shelter.
        bot = self._nearest_bot(obj, exclude_sheltered=True)
        if bot is None:
            # [ru] Все боты спрятались: хищник их не видит, но и не должен
            #      караулить у двери жилища — он идёт искать, пока добыча
            #      не покажется снова. Стоящий у двери хищник запирал бы бота
            #      в укрытии навсегда.
            # [en] Every bot is hidden: the predator cannot see them, but it must
            #      not ambush the shelter door either — it goes off searching until
            #      prey shows itself again. A predator waiting at the door would
            #      lock the bot in the shelter forever.
            hidden = self._nearest_bot(obj)
            if (
                hidden is not None
                and distance(hidden, obj) <= self.config.predator_range
            ):
                self._wander(obj)
                return
            if self.rng.random() < 0.25:
                self._wander(obj)
            return
        gap = distance(bot, obj)
        if gap <= 1.05 and not self._bot_sheltered(bot):
            amount = self._damage_bot(bot, self.config.predator_damage, source=obj, cause="predator")
            self.log(
                "object",
                obj.object_id,
                "attacked_bot",
                bot_id=self._bot_id(bot),
                damage=amount,
            )
            return
        # [ru] Хищник «видит» бота только ближе predator_range (по умолчанию
        #      5 клеток) и преследует его. Дальше — «теряет из вида» и просто
        #      бродит, не зная, куда ушёл бот.
        # [en] The predator "sees" the bot only within predator_range (5 cells
        #      by default) and chases it. Beyond that it "loses sight" and just
        #      wanders without knowing where the bot went.
        if gap <= self.config.predator_range:
            self._move_object_toward(obj, self._bot_x(bot), self._bot_z(bot))
            return
        if self.rng.random() < 0.25:
            self._wander(obj)

    def _update_prey(self, obj: UniverseObject) -> None:
        bot = self._nearest_bot(obj)
        if bot is not None and distance(bot, obj) <= self.config.prey_flee_range:
            self._move_object_away(obj, self._bot_x(bot), self._bot_z(bot))
            return
        if self.rng.random() < 0.5:
            self._wander(obj)

    # -------------------------------------------------------- task interactions
    def _update_interactions(self) -> None:
        """[ru] Отметить посещённые клетки и поимку добычи после хода ботов.
        [en] Record visited cells and prey catches after the bots move."""
        for bot in self.bots:
            if not self._bot_alive(bot):
                continue
            self._visited_cells.add(
                (int(round(self._bot_x(bot))), int(round(self._bot_z(bot))))
            )
            # [ru] Добыча, пойманная телом во время собственного действия,
            #      уже удалена с карты: просто учитываем её для метрик.
            # [en] Prey caught by the body during its own action is already
            #      gone from the map: just account for it in the metrics.
            body = getattr(bot, "body", None)
            for prey_id in list(getattr(body, "caught_prey_ids", []) or []):
                self._caught_prey_ids.add(str(prey_id))
            for obj in list(self.objects):
                if not obj.active or obj.kind != "prey":
                    continue
                if obj.object_id in self._caught_prey_ids:
                    continue
                if distance(obj, bot) <= self.config.prey_catch_range:
                    self._catch_prey(bot, obj)
        # [ru] Засчитываем заход в клетку цели один раз за прогон (по игрокам).
        # [en] Latch the goal visit once per run (players only).
        if self.goal is not None and not self._goal_reached:
            goal_x = float(self.goal[0])
            goal_z = float(self.goal[1])
            for bot in self._player_bots():
                if not self._bot_alive(bot):
                    continue
                if math.hypot(
                    self._bot_x(bot) - goal_x,
                    self._bot_z(bot) - goal_z,
                ) <= 0.5:
                    self._goal_reached = True
                    self.log(
                        "world",
                        "universe",
                        "goal_reached",
                        bot_id=self._bot_id(bot),
                        step=self.step_index,
                    )
                    break
        # [ru] «Убежать от хищника»: недопустимо, чтобы хищник оказался в
        #      соседней клетке с ботом. Защёлкиваем нарушение один раз.
        # [en] "Escape the predator": a predator must never end up in a cell
        #      adjacent to the bot. Latch the violation once.
        if not self._predator_adjacent:
            for obj in self.objects:
                if not obj.active or obj.kind != "predator":
                    continue
                for bot in self._player_bots():
                    if not self._bot_alive(bot):
                        continue
                    # [ru] Спрятавшийся в укрытии бот недоступен хищнику:
                    #      тот не может войти в жилище, поэтому соседняя клетка
                    #      снаружи не считается нарушением «убежать».
                    # [en] A bot hidden in a shelter is out of the predator's
                    #      reach: it cannot enter the shelter, so the adjacent
                    #      cell outside does not violate "escape the predator".
                    if self._bot_sheltered(bot):
                        continue
                    if distance(obj, bot) <= self.config.predator_adjacent_distance:
                        self._predator_adjacent = True
                        self.log(
                            "world",
                            "universe",
                            "predator_adjacent",
                            bot_id=self._bot_id(bot),
                            predator_id=obj.object_id,
                            step=self.step_index,
                        )
                        break
                if self._predator_adjacent:
                    break
        # [ru] Приветствие при сближении: как только расстояние между ботами
        #      становится меньше радиуса видимости, они обмениваются
        #      пиктограммами внешнего вида (один раз за прогон на пару).
        # [en] Greeting on approach: once the distance between two bots drops
        #      below the vision radius they exchange appearance pictograms
        #      (once per run per pair).
        bots = [bot for bot in self.bots if self._bot_alive(bot)]
        for index, first in enumerate(bots):
            vision = float(getattr(getattr(first, "body", first), "vision_range", 5.0) or 5.0)
            for second in bots[index + 1:]:
                if distance(first, second) > vision:
                    continue
                key = tuple(sorted((self._bot_id(first), self._bot_id(second))))
                if key in self._greeted:
                    continue
                self._greeted.add(key)
                self._deliver_greeting(first, second)

    def _update_shelter_recovery(self) -> None:
        """[ru] Жизнь в укрытии: шаги в жилище засчитываются, а здоровье
             восстанавливается (там защита от хищника и огня и бесконечный
             припас).
        [en] Life inside a shelter: sheltered steps are counted and health
             regains (there the bot is safe from predator and fire and the food
             stock is unlimited)."""
        rate = float(self.config.shelter_heal_rate)
        if rate <= 0.0:
            return
        for bot in self.bots:
            if not self._bot_alive(bot) or not self._bot_sheltered(bot):
                continue
            self._sheltered_steps += 1
            health = self._bot_health(bot)
            body = getattr(bot, "body", bot)
            maximum = float(getattr(body, "max_hp", 100.0) or 100.0)
            if health >= maximum:
                continue
            regain = min(maximum - health, max(0.1, maximum * rate))
            self._set_bot_health(bot, health + regain)
            self._healed_in_shelter += regain
            self.log(
                "bot",
                self._bot_id(bot),
                "healed_in_shelter",
                step=self.step_index,
                amount=round(regain, 2),
                health=round(self._bot_health(bot), 2),
            )

    def _catch_prey(self, bot: Any, obj: UniverseObject) -> None:
        """[ru] Поймать добычу: убрать с карты и положить мясо в инвентарь."""
        """[en] Catch prey: remove it from the map and add meat to inventory."""
        if obj.object_id in self._caught_prey_ids:
            return
        self._caught_prey_ids.add(obj.object_id)
        body = getattr(bot, "body", bot)
        if hasattr(body, "meat"):
            body.meat = int(getattr(body, "meat", 0) or 0) + 1
        if hasattr(body, "caught_prey_ids"):
            try:
                body.caught_prey_ids.append(str(obj.object_id))
            except Exception:  # pragma: no cover - defensive
                pass
        if hasattr(body, "food_collected"):
            body.food_collected = int(getattr(body, "food_collected", 0) or 0) + 1
        if hasattr(body, "food_reserve"):
            body.food_reserve = int(getattr(body, "food_reserve", 0) or 0) + 1
        if obj in self.objects:
            self.objects.remove(obj)
        obj.active = False
        self.log(
            "bot",
            self._bot_id(bot),
            "caught_prey",
            prey_id=obj.object_id,
            step=self.step_index,
        )

    def _explored_percent(self) -> float:
        if self._passable_cells <= 0:
            return 0.0
        return 100.0 * len(self._visited_cells) / float(self._passable_cells)

    def _nearest_bot(self, obj: UniverseObject, *, exclude_sheltered: bool = False) -> Optional[Any]:
        alive = [bot for bot in self.bots if self._bot_alive(bot)]
        if exclude_sheltered:
            # [ru] Хищник не видит и не выбирает ботов, укрывшихся в жилище.
            # [en] The predator neither sees nor targets bots hidden in a shelter.
            alive = [bot for bot in alive if not self._bot_sheltered(bot)]
        if not alive:
            return None
        return min(alive, key=lambda bot: distance(bot, obj))

    def _move_object_toward(self, obj: UniverseObject, x: float, z: float) -> bool:
        dx = float(x) - obj.x
        dz = float(z) - obj.z
        if abs(dx) >= abs(dz):
            preferred = [(_sign(dx), 0), (0, _sign(dz))]
        else:
            preferred = [(0, _sign(dz)), (_sign(dx), 0)]
        return self._move_object(obj, preferred)

    def _move_object_away(self, obj: UniverseObject, x: float, z: float) -> bool:
        dx = obj.x - float(x)
        dz = obj.z - float(z)
        if abs(dx) >= abs(dz):
            preferred = [(_sign(dx), 0), (0, _sign(dz))]
        else:
            preferred = [(0, _sign(dz)), (_sign(dx), 0)]
        return self._move_object(obj, preferred)

    def _wander(self, obj: UniverseObject) -> bool:
        directions = [(0, 1), (1, 0), (0, -1), (-1, 0)]
        self.rng.shuffle(directions)
        return self._move_object(obj, directions)

    def _move_object(self, obj: UniverseObject, preferred: List[Tuple[int, int]]) -> bool:
        seen = set()
        for dx, dz in list(preferred) + [(0, 1), (1, 0), (0, -1), (-1, 0)]:
            if dx == 0 and dz == 0:
                continue
            step = (int(dx), int(dz))
            if step in seen:
                continue
            seen.add(step)
            nx = obj.x + step[0]
            nz = obj.z + step[1]
            if not self.is_walkable(nx, nz):
                continue
            if self._object_at_excluding(nx, nz, obj) is not None:
                continue
            if self._bot_at(nx, nz) is not None:
                continue
            obj.x, obj.z = nx, nz
            return True
        return False

    def _object_at_excluding(
        self,
        x: float,
        z: float,
        excluded: UniverseObject,
    ) -> Optional[UniverseObject]:
        for obj in self.objects:
            if obj is excluded or not obj.active:
                continue
            half = float(obj.radius or 0.5)
            if abs(float(x) - obj.x) < half and abs(float(z) - obj.z) < half:
                return obj
        return None

    def _bot_at(self, x: float, z: float) -> Optional[Any]:
        for bot in self.bots:
            if not self._bot_alive(bot):
                continue
            if abs(float(x) - self._bot_x(bot)) < 0.5 and abs(float(z) - self._bot_z(bot)) < 0.5:
                return bot
        return None

    def _set_bot_health(self, bot: Any, value: float) -> None:
        try:
            bot.health = float(value)
        except Exception:
            body = getattr(bot, "body", None)
            if body is not None:
                body.health = float(value)
        if float(value) <= 0.0:
            body = getattr(bot, "body", bot)
            if hasattr(body, "alive"):
                body.alive = False

    def _damage_bot(
        self,
        bot: Any,
        amount: float,
        *,
        source: Any = None,
        cause: str = "damage",
    ) -> float:
        if amount <= 0 or not self._bot_alive(bot):
            return 0.0
        # [ru] В укрытии бот защищён от хищника и огня.
        # [en] Inside a shelter the bot is protected from the predator and fire.
        if cause in ("predator", "fire") and self._bot_sheltered(bot):
            return 0.0
        if cause == "predator":
            self._predator_struck = True
        before = self._bot_health(bot)
        after = max(0.0, before - float(amount))
        self._set_bot_health(bot, after)
        dealt = before - after
        if cause == "fire":
            self._fire_damage_taken += dealt
        if dealt > 0:
            source_id = getattr(source, "object_id", None)
            source_position = None
            if source is not None and hasattr(source, "x") and hasattr(source, "z"):
                source_position = [float(source.x), float(source.z)]
            signal = "touch_heat" if cause in ("fire", "heat") else "touch_hit"
            self.notify_bot(
                bot,
                "touch",
                {
                    "value": 1.0,
                    "signal": signal,
                    "damage": dealt,
                    "cause": cause,
                    "source": source_id,
                    "kind": getattr(source, "kind", cause),
                    "position": source_position,
                },
                source=source_id,
            )
            self.log(
                "world",
                "universe",
                "bot_damaged",
                bot_id=self._bot_id(bot),
                cause=cause,
                source_id=source_id,
                damage=dealt,
                health=after,
            )
            if after <= 0:
                self.log(
                    "bot",
                    self._bot_id(bot),
                    "died",
                    cause=cause,
                    source_id=source_id,
                )
        return dealt

    # --------------------------------------------------------------- scenario
    def _check_completion(self) -> None:
        if not self.bots:
            return
        criteria = dict(self.config.success_criteria or {})
        # [ru] Смерть/жизнь считаем по игрокам: соплеменники не решают исход.
        # [en] Life/death is judged on players: kinsmen do not decide the outcome.
        alive = sum(1 for bot in self._player_bots() if self._bot_alive(bot))
        if criteria.get("all_dead") and alive == 0:
            self._finish(False, "all_dead")
            return
        if alive == 0:
            self._finish(False, "all_bots_dead")
            return
        if self.step_index >= self.config.max_steps:
            self._finish(self._criteria_met(criteria), "max_steps")
            return
        if criteria and self._criteria_met(criteria):
            self._finish(True, "criteria_met")

    def _only_goal_remaining(self) -> bool:
        """[ru] Выполнены ли все задачи, кроме «достичь цели» и пассивного
        «выжить N шагов». Пока это не так, бот не идёт к цели и не
        застревает на ней, а продолжает работу над остальными задачами.
        """
        """[en] Whether every task except reach-goal and the passive
        survive-N-steps is already met. Until then the bot neither heads for
        the goal nor gets stuck on it; it keeps working on the other tasks."""
        criteria = dict(self.config.success_criteria or {})
        if not criteria.get("reach_goal") or self.goal is None:
            return False
        # [ru] «Выжить N шагов» — пассивная задача: она просто ждёт времени
        #      и не должна мешать боту дойти до цели и удерживать её.
        # [en] Survive-N-steps is passive: it just waits for time and must not
        #      stop the bot from reaching and holding the goal.
        others = {
            key: value
            for key, value in criteria.items()
            if key not in ("reach_goal", "survive_steps")
        }
        if not others:
            # [ru] Кроме цели осталась только пассивная задача (или ничего).
            # [en] Only the goal and a passive task (or nothing) remain.
            return True
        return self._criteria_met(others)

    def _criteria_met(self, criteria: Dict[str, Any]) -> bool:
        checks: List[bool] = []
        # [ru] Критерии считаются по ботам-игрокам; соплеменники (role='kin')
        #      не засчитываются как «живые»/«здоровые» и не портят задачи.
        # [en] Criteria count player bots only; kinsmen (role='kin') are not
        #      counted as alive/healthy and do not spoil the tasks.
        players = self._player_bots()
        total_food = sum(self._bot_food_collected(bot) for bot in players)
        if "min_food_collected" in criteria:
            checks.append(total_food >= int(criteria["min_food_collected"]))
        if criteria.get("collect_all_food"):
            # [ru] Добыча — тоже пища: сбор завершён, когда на карте не
            #      осталось ни яблок, ни добычи.
            # [en] Prey is food too: collection is complete when neither
            #      apples nor prey remain on the map.
            remaining_food = sum(
                1
                for obj in self.objects
                if obj.active and obj.kind in ("food", "prey")
            )
            initial_food = self._initial_counts.get("food", 0) + self._initial_counts.get(
                "prey", 0
            )
            checks.append(initial_food > 0 and remaining_food == 0)
        if "min_prey_caught" in criteria:
            checks.append(
                len(self._caught_prey_ids) >= int(criteria["min_prey_caught"])
            )
        if "min_alive" in criteria:
            checks.append(
                sum(1 for bot in players if self._bot_alive(bot))
                >= int(criteria["min_alive"])
            )
        if "min_health" in criteria:
            threshold = float(criteria["min_health"])
            alive_bots = [bot for bot in players if self._bot_alive(bot)]
            checks.append(
                bool(alive_bots)
                and all(self._bot_health(bot) >= threshold for bot in alive_bots)
            )
        if "survive_steps" in criteria:
            checks.append(
                self.step_index >= int(criteria["survive_steps"])
                and any(self._bot_alive(bot) for bot in players)
            )
        if criteria.get("escape_predator"):
            # [ru] Задача выполнена, если на карте были хищники, бот жив и
            #      хищник ни разу не оказался в соседней клетке с ботом.
            # [en] The task is done when the map had predators, the bot is
            #      alive and no predator ever came into a cell adjacent to it.
            checks.append(
                self._initial_counts.get("predator", 0) > 0
                and not self._predator_adjacent
                and any(self._bot_alive(bot) for bot in players)
            )
        if "min_explored_percent" in criteria:
            checks.append(
                self._explored_percent() >= float(criteria["min_explored_percent"])
            )
        if criteria.get("reach_goal") and self.goal is not None:
            # [ru] Достижение цели засчитывается, если бот заходил в неё
            #      хотя бы раз за прогон (защёлка), а не только сейчас.
            # [en] Reach-goal counts if the bot has entered the goal at least
            #      once this run (latched), not only at the current moment.
            checks.append(self._goal_reached)
        return bool(checks) and all(checks)

    def _finish(self, success: bool, reason: str) -> None:
        self.state = "finished"
        self.success = bool(success)
        self.finish_reason = reason
        self.log(
            "world",
            "universe",
            "finished",
            success=self.success,
            reason=reason,
            step=self.step_index,
        )

    # ------------------------------------------------------------------ camera
    def rotate(
        self,
        delta: Optional[float] = None,
        *,
        yaw: Optional[float] = None,
        pitch: Optional[float] = None,
    ) -> Dict[str, Any]:
        if yaw is not None:
            self.view.yaw = float(yaw) % 360.0
        elif delta is not None:
            self.view.yaw = (self.view.yaw + float(delta)) % 360.0
        if pitch is not None:
            self.view.pitch = _clamp(float(pitch), 0.0, 89.0)
        return {"ok": True, "view": self.view.to_dict()}

    def zoom(
        self,
        factor: Optional[float] = None,
        *,
        value: Optional[float] = None,
        direction: Optional[str] = None,
    ) -> Dict[str, Any]:
        if value is not None:
            self.view.zoom = float(value)
        elif direction is not None:
            normalized = str(direction).lower()
            if normalized in ("in", "+", "closer"):
                self.view.zoom *= 1.25
            elif normalized in ("out", "-", "farther"):
                self.view.zoom *= 0.8
            else:
                return {"ok": False, "error": f"unknown zoom direction: {direction}"}
        elif factor is not None:
            self.view.zoom *= float(factor)
        self.view.zoom = _clamp(self.view.zoom, 0.1, 10.0)
        return {"ok": True, "view": self.view.to_dict()}

    def pan(self, dx: float = 0.0, dz: float = 0.0) -> Dict[str, Any]:
        self.view.pan_x = float(dx)
        self.view.pan_z = float(dz)
        return {"ok": True, "view": self.view.to_dict()}

    def focus(self, target: Any = None, *, object_id: Optional[str] = None) -> Dict[str, Any]:
        if target is None:
            target = object_id
        obj = self._resolve_object(target)
        if obj is not None:
            self.view.pan_x = obj.x
            self.view.pan_z = obj.z
            self.view.selected_id = obj.object_id
            self.view.selected_type = "object"
            return {"ok": True, "view": self.view.to_dict(), "target": obj.to_dict()}
        bot = self._resolve_bot(target)
        if bot is not None:
            self.view.pan_x = self._bot_x(bot)
            self.view.pan_z = self._bot_z(bot)
            self.view.selected_id = self._bot_id(bot)
            self.view.selected_type = "bot"
            return {"ok": True, "view": self.view.to_dict(), "bot_id": self._bot_id(bot)}
        if isinstance(target, (tuple, list)) and len(target) == 2:
            self.view.pan_x = float(target[0])
            self.view.pan_z = float(target[1])
            return {"ok": True, "view": self.view.to_dict()}
        return {"ok": False, "error": "target_not_found"}

    def select(self, target: Any = None, *, object_id: Optional[str] = None) -> Dict[str, Any]:
        if target is None:
            target = object_id
        obj = self._resolve_object(target)
        if obj is not None:
            self.view.selected_id = obj.object_id
            self.view.selected_type = "object"
            return {"ok": True, "selected": obj.object_id, "type": "object"}
        bot = self._resolve_bot(target)
        if bot is not None:
            self.view.selected_id = self._bot_id(bot)
            self.view.selected_type = "bot"
            return {"ok": True, "selected": self.view.selected_id, "type": "bot"}
        return {"ok": False, "error": "target_not_found"}

    # ----------------------------------------------------------------- terrain
    def set_terrain(self, x: Any, z: Any, terrain: str, **overrides: Any) -> Dict[str, Any]:
        changed = self.landscape.set_terrain(x, z, terrain, **overrides)
        info = self.landscape.cell_info(x, z)
        if changed:
            self.log("world", "universe", "terrain_changed", x=x, z=z, terrain=terrain)
        return {"ok": bool(changed), "cell": info}

    def paint_terrain(
        self,
        terrain: str,
        x0: int,
        z0: int,
        x1: int,
        z1: int,
        **overrides: Any,
    ) -> Dict[str, Any]:
        changed = self.landscape.paint_terrain(
            terrain, x0, z0, x1, z1, **overrides
        )
        self.log(
            "world",
            "universe",
            "terrain_painted",
            terrain=terrain,
            rect=[x0, z0, x1, z1],
            changed=changed,
        )
        return {"ok": changed > 0, "changed": changed}

    def load_landscape(self, landscape: Any) -> Dict[str, Any]:
        self.landscape = self._build_landscape(landscape, None)
        self.log(
            "world",
            "universe",
            "landscape_loaded",
            bounds=self.landscape.bounds,
        )
        return {
            "ok": True,
            "bounds": self.landscape.bounds,
            "counts": self.landscape.counts(),
        }

    # ----------------------------------------------------------------- logging
    def log(self, scope: str, source: str, event: str, **data: Any) -> Dict[str, Any]:
        entry = {
            "step": self.step_index,
            "scope": str(scope),
            "source": str(source),
            "event": str(event),
            "data": data,
        }
        self.logs.append(entry)
        return entry

    def logs_view(
        self,
        scope: Optional[str] = None,
        source_id: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        selected = list(self.logs)
        if scope is not None:
            selected = [entry for entry in selected if entry["scope"] == scope]
        if source_id is not None:
            selected = [entry for entry in selected if entry["source"] == source_id]
        return selected[-max(1, int(limit)):]

    def world_logs(self, limit: int = 100) -> List[Dict[str, Any]]:
        return self.logs_view(scope="world", limit=limit)

    def bot_logs(self, bot_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        return self.logs_view(scope="bot", source_id=str(bot_id), limit=limit)

    def object_logs(self, object_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        return self.logs_view(scope="object", source_id=str(object_id), limit=limit)

    # ----------------------------------------------------------------- reports
    def _bot_summary(self, bot: Any) -> Dict[str, Any]:
        body = getattr(bot, "body", None)
        return {
            "bot_id": self._bot_id(bot),
            "name": getattr(bot, "full_name", None),
            "x": self._bot_x(bot),
            "z": self._bot_z(bot),
            "health": self._bot_health(bot),
            "max_hp": float(getattr(body, "max_hp", getattr(bot, "max_hp", 0)) or 0),
            "alive": self._bot_alive(bot),
            "food_reserve": int(getattr(bot, "food_reserve", 0) or 0),
            "food_collected": self._bot_food_collected(bot),
            "fruits": int(getattr(body, "fruits", 0) or 0),
            "meat": int(getattr(body, "meat", 0) or 0),
            "step_index": int(getattr(bot, "step_index", 0) or 0),
        }

    def metrics(self) -> Dict[str, Any]:
        active_objects = [obj for obj in self.objects if obj.active]
        by_kind: Dict[str, int] = {}
        for obj in active_objects:
            by_kind[obj.kind] = by_kind.get(obj.kind, 0) + 1
        alive = [bot for bot in self.bots if self._bot_alive(bot)]
        goal_distance = None
        if self.goal is not None and alive:
            goal_distance = min(
                math.hypot(
                    self._bot_x(bot) - float(self.goal[0]),
                    self._bot_z(bot) - float(self.goal[1]),
                )
                for bot in alive
            )
        predators = [obj for obj in active_objects if obj.kind == "predator"]
        predator_distance = None
        if predators and alive:
            predator_distance = min(
                distance(bot, obj) for bot in alive for obj in predators
            )
        # [ru] Игроки отдельно: задачи сценария («собрать еду», «выжить»,
        #      «здоровье») проверяются по ботам-игрокам, а соплеменник —
        #      помощник, чья добытая еда не должна закрывать задачи игрока.
        # [en] Players counted apart: the scenario tasks ("collect food",
        #      "survive", "health") are judged on player bots, and a kinsman's
        #      gathered food must not complete the player's tasks.
        players = self._player_bots()
        return {
            "scenario": self.config.scenario,
            "mode": self.config.mode,
            "state": self.state,
            "step": self.step_index,
            "max_steps": self.config.max_steps,
            "progress": (
                round(self.step_index / self.config.max_steps, 4)
                if self.config.max_steps
                else 0.0
            ),
            "success": self.success if self.state == "finished" else None,
            "finish_reason": self.finish_reason,
            "bots": len(self.bots),
            "alive": len(alive),
            "dead": len(self.bots) - len(alive),
            "food_collected": sum(self._bot_food_collected(bot) for bot in self.bots),
            # [ru] Метрики игроков отдельно: задачи сценария («собрать N еды»,
            #      «выжить», «здоровье») judged по игрокам, а соплеменник —
            #      помощник, чья еда не должна закрывать задачи игрока.
            # [en] Player-only metrics: the scenario tasks ("collect N food",
            #      "survive", "health") are judged on player bots, and a kinsman's
            #      gathered food must not complete the player's tasks.
            "player_food_collected": sum(self._bot_food_collected(bot) for bot in players),
            "player_alive": sum(1 for bot in players if self._bot_alive(bot)),
            "player_total_health": round(sum(self._bot_health(bot) for bot in players), 2),
            "fruits": sum(int(getattr(getattr(bot, "body", None), "fruits", 0) or 0) for bot in self.bots),
            "meat": sum(int(getattr(getattr(bot, "body", None), "meat", 0) or 0) for bot in self.bots),
            "food_eaten": sum(int(getattr(getattr(bot, "body", None), "food_eaten", 0) or 0) for bot in self.bots),
            "total_health": sum(self._bot_health(bot) for bot in self.bots),
            "objects": len(active_objects),
            "objects_total": len(self.objects),
            "object_counts": by_kind,
            "predators": by_kind.get("predator", 0),
            "prey": by_kind.get("prey", 0),
            "fires": by_kind.get("fire", 0),
            "shelters": by_kind.get("shelter", 0),
            "food": by_kind.get("food", 0),
            "initial_food": self._initial_counts.get("food", 0),
            "initial_prey": self._initial_counts.get("prey", 0),
            "initial_predators": self._initial_counts.get("predator", 0),
            "prey_caught": len(self._caught_prey_ids),
            "explored_percent": round(self._explored_percent(), 1),
            "predator_struck": self._predator_struck,
            "predator_adjacent": self._predator_adjacent,
            "fire_damage_taken": round(self._fire_damage_taken, 2),
            "sheltered_steps": self._sheltered_steps,
            "healed_in_shelter": round(self._healed_in_shelter, 2),
            "predator_distance": predator_distance,
            "goal": list(self.goal) if self.goal is not None else None,
            "goal_distance": goal_distance,
            "goal_reached": self._goal_reached,
            "kin": sum(1 for bot in self.bots if self._bot_role(bot) == "kin"),
            "players": len(players),
            "sheltered": sum(1 for bot in players if self._bot_sheltered(bot)),
            "greetings": self._greetings,
            "food_shared": self._food_shared,
            "knowledge_shared": self._knowledge_shared,
            "logs": len(self.logs),
        }

    def status(self) -> Dict[str, Any]:
        result = self.metrics()
        result.update(
            {
                "bounds": self.landscape.bounds,
                "terrain": self.landscape.counts(),
                "view": self.view.to_dict(),
                "task": self.task,
            }
        )
        return result

    def snapshot(self, *, log_limit: int = 20) -> Dict[str, Any]:
        return {
            "state": self.state,
            "step": self.step_index,
            "config": asdict(self.config),
            "bounds": self.landscape.bounds,
            "terrain": self.landscape.counts(),
            "objects": [obj.to_dict() for obj in self.objects],
            "bots": [self._bot_summary(bot) for bot in self.bots],
            "view": self.view.to_dict(),
            "task": self.task,
            "goal": list(self.goal) if self.goal is not None else None,
            "metrics": self.metrics(),
            "logs": self.logs_view(limit=log_limit),
        }

    def set_task(self, task: Optional[str]) -> Dict[str, Any]:
        self.task = None if task is None else str(task)
        return {"ok": True, "task": self.task}

    def set_goal(self, goal: Any) -> Dict[str, Any]:
        if goal is None:
            self.goal = None
        elif isinstance(goal, dict):
            self.goal = (float(goal.get("x", 0.0)), float(goal.get("z", 0.0)))
        else:
            self.goal = (float(goal[0]), float(goal[1]))
        return {"ok": True, "goal": list(self.goal) if self.goal is not None else None}

    # ----------------------------------------------------------------- commands
    def execute(self, command: Any, **kwargs: Any) -> Dict[str, Any]:
        """[ru] Выполнить команду разработчика."""
        """[en] Execute a developer command."""
        if isinstance(command, dict):
            payload = dict(command)
            name = str(
                payload.pop("name", payload.pop("command", ""))
            ).strip().lower()
            payload.update(kwargs)
            kwargs = payload
        else:
            name = str(command or "").strip().lower().replace("-", "_")
        handler = self._command_map().get(name)
        if handler is None:
            return self._reply(False, name, error=f"unknown_command:{name}")
        try:
            inspect.signature(handler).bind(**kwargs)
        except TypeError as exc:
            return self._reply(False, name, error=f"bad_arguments:{exc}")
        try:
            payload = handler(**kwargs)
        except Exception as exc:  # pragma: no cover - developer safety net
            return self._reply(
                False,
                name,
                error=f"{type(exc).__name__}: {exc}",
            )
        if isinstance(payload, dict):
            result = dict(payload)
        elif payload is None:
            result = {}
        else:
            result = {"result": payload}
        result.setdefault("ok", True)
        result.setdefault("command", name)
        result.setdefault("state", self.state)
        return result

    def _reply(self, ok: bool, command: str, **payload: Any) -> Dict[str, Any]:
        result = {"ok": bool(ok), "command": command, "state": self.state}
        result.update(payload)
        return result

    def _command_step(self, steps: int = 1) -> Dict[str, Any]:
        if self.state in ("stopped", "finished"):
            return {
                "ok": False,
                "error": f"cannot step from {self.state}",
                "state": self.state,
            }
        ran = 0
        last: Dict[str, Any] = {}
        for _ in range(max(0, int(steps))):
            if self.state in ("stopped", "finished"):
                break
            last = self.step()
            ran += 1
        result = self.metrics()
        result.update({"ran": ran})
        if last and not last.get("ok", True):
            result["ok"] = False
            result["error"] = last.get("error")
        return result

    def _command_snapshot(self, log_limit: int = 20) -> Dict[str, Any]:
        return {"snapshot": self.snapshot(log_limit=log_limit)}

    def _command_logs(
        self,
        scope: Optional[str] = None,
        source_id: Optional[str] = None,
        limit: int = 100,
    ) -> Dict[str, Any]:
        return {"entries": self.logs_view(scope=scope, source_id=source_id, limit=limit)}

    def _command_world_logs(self, limit: int = 100) -> Dict[str, Any]:
        return {"entries": self.world_logs(limit=limit)}

    def _command_bot_logs(self, bot_id: str, limit: int = 100) -> Dict[str, Any]:
        return {"entries": self.bot_logs(bot_id, limit=limit)}

    def _command_object_logs(self, object_id: str, limit: int = 100) -> Dict[str, Any]:
        return {"entries": self.object_logs(object_id, limit=limit)}

    def _command_remove_object(
        self,
        target: Any = None,
        object_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        removed = self.remove_object(target if target is not None else object_id)
        return {"ok": removed, "removed": removed}

    def _command_remove_bot(self, target: Any = None, bot_id: Optional[str] = None) -> Dict[str, Any]:
        removed = self.remove_bot(target if target is not None else bot_id)
        return {"ok": removed, "removed": removed}

    def _command_select(
        self,
        target: Any = None,
        object_id: Optional[str] = None,
        id: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self.select(target if target is not None else (object_id or id))

    def _command_focus(
        self,
        target: Any = None,
        object_id: Optional[str] = None,
        id: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self.focus(target if target is not None else (object_id or id))

    def _command_add_food(self, x: float, z: float, **kwargs: Any) -> Dict[str, Any]:
        return {"object": self.add_food(x, z, **kwargs).to_dict()}

    def _command_add_fire(self, x: float, z: float, **kwargs: Any) -> Dict[str, Any]:
        return {"object": self.add_fire(x, z, **kwargs).to_dict()}

    def _command_add_prey(self, x: float, z: float, **kwargs: Any) -> Dict[str, Any]:
        return {"object": self.add_prey(x, z, **kwargs).to_dict()}

    def _command_add_predator(self, x: float, z: float, **kwargs: Any) -> Dict[str, Any]:
        return {"object": self.add_predator(x, z, **kwargs).to_dict()}

    def _command_emit_sound(
        self,
        x: float = 0.0,
        z: float = 0.0,
        sound: str = "loud_clap",
        loudness: float = 1.0,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        obj = self.emit_sound(x, z, sound=sound, loudness=loudness, **kwargs)
        return {"object": obj.to_dict()}

    def _command_clap(self, x: float = 0.0, z: float = 0.0, **kwargs: Any) -> Dict[str, Any]:
        obj = self.clap(x, z, **kwargs)
        return {"object": obj.to_dict()}

    def _command_add_object(
        self,
        spec: Any = None,
        kind: Optional[str] = None,
        x: Optional[float] = None,
        z: Optional[float] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        obj = self.add_object(spec, kind=kind, x=x, z=z, **kwargs)
        return {"object": obj.to_dict()}

    def _command_add_bot(
        self,
        bot: Any = None,
        x: Optional[float] = None,
        z: Optional[float] = None,
        heading: Optional[int] = None,
    ) -> Dict[str, Any]:
        added = self.add_bot(bot, x=x, z=z, heading=heading)
        return {"bot": self._bot_summary(added)}

    def _command_notify_bot(
        self,
        bot: Any = None,
        channel: str = "signal",
        payload: Any = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        if bot is None and self.bots:
            bot = self.bots[0]
        signal = self.notify_bot(bot, channel, payload, **kwargs)
        return {"signal": signal}

    def _command_get_object(self, object_id: str) -> Dict[str, Any]:
        obj = self.object_by_id(object_id)
        if obj is None:
            return {"ok": False, "error": "object_not_found"}
        return {"object": obj.to_dict()}

    def _command_map(self) -> Dict[str, Any]:
        return {
            "start": self.start,
            "pause": self.pause,
            "resume": self.resume,
            "stop": self.stop,
            "restart": self.restart,
            "reset": self.reset,
            "step": self._command_step,
            "run": self.run,
            "rotate": self.rotate,
            "zoom": self.zoom,
            "pan": self.pan,
            "focus": self._command_focus,
            "select": self._command_select,
            "add_object": self._command_add_object,
            "spawn": self._command_add_object,
            "place": self._command_add_object,
            "add_food": self._command_add_food,
            "add_fire": self._command_add_fire,
            "add_campfire": self._command_add_fire,
            "add_prey": self._command_add_prey,
            "add_predator": self._command_add_predator,
            "emit_sound": self._command_emit_sound,
            "sound": self._command_emit_sound,
            "clap": self._command_clap,
            "remove_object": self._command_remove_object,
            "despawn": self._command_remove_object,
            "remove": self._command_remove_object,
            "get_object": self._command_get_object,
            "add_bot": self._command_add_bot,
            "spawn_bot": self._command_add_bot,
            "remove_bot": self._command_remove_bot,
            "set_terrain": self.set_terrain,
            "paint": self.paint_terrain,
            "paint_terrain": self.paint_terrain,
            "load_landscape": self.load_landscape,
            "notify": self._command_notify_bot,
            "notify_bot": self._command_notify_bot,
            "sensation": self._command_notify_bot,
            "logs": self._command_logs,
            "world_logs": self._command_world_logs,
            "bot_logs": self._command_bot_logs,
            "object_logs": self._command_object_logs,
            "status": self.status,
            "metrics": self.metrics,
            "snapshot": self._command_snapshot,
            "set_task": self.set_task,
            "set_goal": self.set_goal,
        }

    def __repr__(self) -> str:
        return (
            f"Universe({self.config.scenario!r}, state={self.state!r}, "
            f"step={self.step_index}, bounds={self.bounds}, "
            f"objects={len(self.objects)}, bots={len(self.bots)})"
        )
