# agi_evolution/domain/ports/body.py
"""
[ru] Протокол тела: сенсоры и манипуляторы, без целей и решений.
[en] Body protocol: sensors and manipulators, without goals or decisions.

The body is a component of a Bot, not an agent. It can sense the world and
apply efferent commands, but it never chooses an action.
"""

from __future__ import annotations

from typing import Any, Dict, Protocol, runtime_checkable

from agi_evolution.domain.values.action import EffectorCommand, Perception


@runtime_checkable
class Body(Protocol):
    """[ru] Минимальный сенсомоторный интерфейс."""
    """[en] Minimal sensorimotor interface."""

    x: float
    z: float
    health: float
    alive: bool

    def sense(self, world: Any) -> Perception:
        """[ru] Вернуть восприятие текущей ситуации."""
        ...

    def receive_sensation(
        self,
        channel: str,
        payload: Any = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """
        [ru] Сеттер органа чувств: среда подаёт сигнал в тело.
        [en] Sensory setter: the environment injects a signal into the body.

        The body merges the injected signal into the next ``Perception`` and
        does not decide what it means. Meaning belongs to the psyche.
        """
        ...

    def apply(self, command: EffectorCommand) -> Dict[str, Any]:
        """
        [ru] Исполнить одну эфферентную команду.
        [en] Apply one efferent command.

        Returns a dict with at least:
          success: bool
          reason: str
          effects: dict
        """
        ...

    def status(self) -> Dict[str, Any]:
        """[ru] Текущее состояние тела."""
        ...

    def reset(self, *args: Any, **kwargs: Any) -> None:
        """[ru] Сбросить рантайм-состояние, не трогая геном."""
        ...
