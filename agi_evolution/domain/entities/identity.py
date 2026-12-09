# agi_evolution/domain/entities/identity.py
"""
[ru] Идентичность бота: ФИО, поколение, родители.
[en] Bot identity: full name, generation, parents.

FIO is assigned at creation from dictionaries and stored as identity data.
It is deliberately not a mutable part of the genome.
"""

from __future__ import annotations

import random
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional

SURNAMES_M = [
    "Иванов", "Петров", "Смирнов", "Кузнецов", "Соколов", "Попов",
    "Лебедев", "Козлов", "Новиков", "Морозов", "Волков", "Соловьёв",
    "Васильев", "Зайцев", "Павлов", "Семёнов", "Голубев", "Виноградов",
    "Богданов", "Воробьёв", "Фёдоров", "Михайлов", "Беляев", "Тарасов",
]
SURNAMES_F = [
    "Иванова", "Петрова", "Смирнова", "Кузнецова", "Соколова", "Попова",
    "Лебедева", "Козлова", "Новикова", "Морозова", "Волкова", "Соловьёва",
    "Васильева", "Зайцева", "Павлова", "Семёнова", "Голубева", "Виноградова",
    "Богданова", "Воробьёва", "Фёдорова", "Михайлова", "Беляева", "Тарасова",
]
NAMES_M = [
    "Иван", "Пётр", "Александр", "Сергей", "Дмитрий", "Андрей", "Алексей",
    "Михаил", "Николай", "Павел", "Артём", "Владимир", "Георгий", "Максим",
    "Егор", "Кирилл", "Роман", "Денис", "Тимофей", "Фёдор",
]
NAMES_F = [
    "Анна", "Мария", "Елена", "Ольга", "Наталья", "Ирина", "Светлана",
    "Татьяна", "Екатерина", "Дарья", "София", "Вера", "Надежда", "Любовь",
    "Полина", "Алиса", "Ксения", "Валентина", "Галина", "Арина",
]
PATRONYMICS_M = [
    "Иванович", "Петрович", "Александрович", "Сергеевич", "Дмитриевич",
    "Андреевич", "Алексеевич", "Михайлович", "Николаевич", "Павлович",
    "Артёмович", "Владимирович", "Георгиевич", "Максимович", "Егорович",
]
PATRONYMICS_F = [
    "Ивановна", "Петровна", "Александровна", "Сергеевна", "Дмитриевна",
    "Андреевна", "Алексеевна", "Михайловна", "Николаевна", "Павловна",
    "Артёмовна", "Владимировна", "Георгиевна", "Максимовна", "Егоровна",
]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class BotIdentity:
    """[ru] Неизменяемая идентичность бота."""
    """[en] Immutable bot identity."""

    bot_id: str
    full_name: str
    gender: str = "male"
    generation: int = 0
    parent_a: Optional[str] = None
    parent_b: Optional[str] = None
    genome_id: Optional[str] = None
    created_at: str = field(default_factory=_now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bot_id": self.bot_id,
            "full_name": self.full_name,
            "gender": self.gender,
            "generation": self.generation,
            "parent_a": self.parent_a,
            "parent_b": self.parent_b,
            "genome_id": self.genome_id,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BotIdentity":
        return cls(
            bot_id=str(data.get("bot_id") or uuid.uuid4()),
            full_name=str(data.get("full_name") or "Неизвестный Неизвестный Неизвестнович"),
            gender=str(data.get("gender") or "male"),
            generation=int(data.get("generation") or 0),
            parent_a=data.get("parent_a"),
            parent_b=data.get("parent_b"),
            genome_id=data.get("genome_id"),
            created_at=str(data.get("created_at") or _now()),
        )


def generate_identity(
    *,
    seed: Optional[Any] = None,
    bot_id: Optional[str] = None,
    generation: int = 0,
    parent_a: Optional[str] = None,
    parent_b: Optional[str] = None,
    genome_id: Optional[str] = None,
) -> BotIdentity:
    """
    [ru] Создать ФИО из словарей. При seed результат детерминирован.
    [en] Create a full name from dictionaries. Deterministic when seed is set.
    """
    rng = random.Random(seed) if seed is not None else random.SystemRandom()
    gender = rng.choice(("male", "female"))
    if gender == "female":
        full_name = f"{rng.choice(SURNAMES_F)} {rng.choice(NAMES_F)} {rng.choice(PATRONYMICS_F)}"
    else:
        full_name = f"{rng.choice(SURNAMES_M)} {rng.choice(NAMES_M)} {rng.choice(PATRONYMICS_M)}"
    return BotIdentity(
        bot_id=str(bot_id or uuid.uuid4()),
        full_name=full_name,
        gender=gender,
        generation=int(generation),
        parent_a=parent_a,
        parent_b=parent_b,
        genome_id=genome_id,
    )
