# agi_evolution/environment/objects.py
"""
[ru] Объекты виртуального мира: пища, костры, добыча, хищники.
[en] Virtual world objects: food, campfires, prey, predators.

The objects are plain data with a small set of functional attributes. The
Universe logic engine changes them; bodies only sense and manipulate them.
"""

from __future__ import annotations

import math
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

DEFAULT_OBJECTS: Dict[str, Dict[str, Any]] = {
    "food": {
        "radius": 0.4,
        "smell": "food_smell",
        "image": "apple",
        "nutrition": 1.0,
        "behavior": "static",
    },
    "fire": {
        "radius": 1.0,
        "temperature": 800.0,
        "danger_level": 1.0,
        "image": "campfire",
        "smell": "burn_smell",
        "sound": "crackling",
        "loudness": 0.5,
        "behavior": "fire",
        "metadata": {"fuel": 5.0},
    },
    "prey": {
        "radius": 0.5,
        "smell": "prey_smell",
        "sound": "prey_call",
        "image": "deer",
        "hp": 20.0,
        "max_hp": 20.0,
        "speed": 1.0,
        "behavior": "prey",
    },
    "predator": {
        "radius": 0.5,
        "smell": "predator_smell",
        "sound": "wolf_howl",
        "image": "wolf",
        "loudness": 0.6,
        "hp": 50.0,
        "max_hp": 50.0,
        "speed": 1.0,
        "danger_level": 1.0,
        "behavior": "predator",
    },
    # [ru] Транзиентный источник звука: громкий хлопок.
    # [en] Transient sound source: a loud clap.
    "clap": {
        "radius": 0.2,
        "sound": "loud_clap",
        "image": "clap",
        "loudness": 1.0,
        "behavior": "static",
    },
    # [ru] Укрытие/жилище: вход только своим (роли player/kin), защита от
    #      хищника и огня, внутри запас еды не ограничен (лечение до 100%).
    # [en] Shelter/home: only own kind (roles player/kin) may enter, it
    #      protects from the predator and fire, food inside is unlimited.
    "shelter": {
        "radius": 0.5,
        "image": "house",
        "behavior": "static",
        "metadata": {"entry_roles": ["player", "kin"], "unlimited_food": True},
    },
}


def _new_object_id() -> str:
    return f"obj-{uuid.uuid4().hex[:12]}"


@dataclass
class UniverseObject:
    """[ru] Объект мира с логическим поведением."""
    """[en] World object with a logical behaviour."""

    object_id: str
    kind: str
    x: float
    z: float
    active: bool = True
    radius: float = 0.5
    size: Optional[float] = None
    name: Optional[str] = None
    smell: Optional[str] = None
    sound: Optional[str] = None
    image: Optional[str] = None
    loudness: float = 0.0
    temperature: Optional[float] = None
    danger_level: float = 0.0
    nutrition: float = 0.0
    hp: Optional[float] = None
    max_hp: Optional[float] = None
    speed: float = 0.0
    behavior: str = "static"
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_step: int = 0
    last_step: int = 0

    @property
    def type(self) -> str:
        """[ru] Совместимость с сенсорами GridBody."""
        return self.kind

    @property
    def position(self) -> Tuple[float, float]:
        return float(self.x), float(self.z)

    @property
    def alive(self) -> bool:
        return bool(self.active)

    def get(self, params: Iterable[str]) -> Dict[str, Any]:
        result: Dict[str, Any] = {}
        for name in params:
            if hasattr(self, name):
                result[name] = getattr(self, name)
        return result

    def to_dict(self) -> Dict[str, Any]:
        return {
            "object_id": self.object_id,
            "kind": self.kind,
            "x": float(self.x),
            "z": float(self.z),
            "active": bool(self.active),
            "radius": float(self.radius),
            "size": self.size,
            "name": self.name,
            "smell": self.smell,
            "sound": self.sound,
            "image": self.image,
            "loudness": float(self.loudness),
            "temperature": self.temperature,
            "danger_level": float(self.danger_level),
            "nutrition": float(self.nutrition),
            "hp": self.hp,
            "max_hp": self.max_hp,
            "speed": float(self.speed),
            "behavior": self.behavior,
            "metadata": dict(self.metadata),
            "created_step": int(self.created_step),
            "last_step": int(self.last_step),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UniverseObject":
        data = dict(data or {})
        return cls(
            object_id=str(data.get("object_id") or _new_object_id()),
            kind=str(data.get("kind") or data.get("type") or "food"),
            x=float(data.get("x", 0.0) or 0.0),
            z=float(data.get("z", 0.0) or 0.0),
            active=bool(data.get("active", True)),
            radius=float(data.get("radius", 0.5) or 0.5),
            size=data.get("size"),
            name=data.get("name"),
            smell=data.get("smell"),
            sound=data.get("sound"),
            image=data.get("image"),
            loudness=float(data.get("loudness", 0.0) or 0.0),
            temperature=data.get("temperature"),
            danger_level=float(data.get("danger_level", 0.0) or 0.0),
            nutrition=float(data.get("nutrition", 0.0) or 0.0),
            hp=data.get("hp"),
            max_hp=data.get("max_hp"),
            speed=float(data.get("speed", 0.0) or 0.0),
            behavior=str(data.get("behavior", "static")),
            metadata=dict(data.get("metadata") or {}),
            created_step=int(data.get("created_step", 0) or 0),
            last_step=int(data.get("last_step", 0) or 0),
        )

    def __repr__(self) -> str:
        return (
            f"UniverseObject({self.kind!r}, id={self.object_id!r}, "
            f"pos=({self.x:.1f},{self.z:.1f}), active={self.active})"
        )


def make_object(spec: Any = None, **kwargs: Any) -> UniverseObject:
    """[ru] Создать объект мира из словаря или kwargs."""
    """[en] Create a world object from a dict or kwargs."""
    if isinstance(spec, UniverseObject):
        if kwargs:
            for key, value in kwargs.items():
                if hasattr(spec, key):
                    setattr(spec, key, value)
        return spec
    data: Dict[str, Any] = {}
    if isinstance(spec, dict):
        data.update(spec)
    elif spec is not None:
        data["kind"] = str(spec)
    data.update(kwargs)
    kind = str(data.pop("kind", data.pop("type", "food")))
    preset = DEFAULT_OBJECTS.get(kind, DEFAULT_OBJECTS["food"])
    for key, value in preset.items():
        if key == "metadata":
            merged = dict(value)
            merged.update(data.get("metadata") or {})
            data["metadata"] = merged
        else:
            data.setdefault(key, value)
    data.setdefault("object_id", _new_object_id())
    data.setdefault("name", kind)
    data.setdefault("x", 0.0)
    data.setdefault("z", 0.0)
    return UniverseObject(kind=kind, **data)


def distance(a: Any, b: Any) -> float:
    ax, az = _position(a)
    bx, bz = _position(b)
    return math.hypot(bx - ax, bz - az)


def _position(value: Any) -> Tuple[float, float]:
    if isinstance(value, UniverseObject):
        return float(value.x), float(value.z)
    if isinstance(value, dict):
        return float(value.get("x", 0.0)), float(value.get("z", 0.0))
    if isinstance(value, (tuple, list)) and len(value) == 2:
        return float(value[0]), float(value[1])
    return float(getattr(value, "x", 0.0)), float(getattr(value, "z", 0.0))
