# agi_evolution/runtime/action_executor.py
"""
[ru] Общий эфферентный слой: действие -> команды тела -> результат.
[en] Shared efferent layer: action -> body commands -> result.

Executor is part of the psyche (Mind), but it is not a sixth cognitive level.
It knows the action vocabulary and how to expand each action into body
primitives. It does not choose actions and does not perceive the world.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from agi_evolution.domain.values.action import (
    Action,
    ActionRegistry,
    ActionResult,
    Decision,
    EffectorCommand,
)


def _position(value: Any) -> Optional[tuple]:
    if value is None:
        return None
    if isinstance(value, (tuple, list)) and len(value) == 2:
        try:
            return float(value[0]), float(value[1])
        except (TypeError, ValueError):
            return None
    if isinstance(value, dict):
        if isinstance(value.get("position"), (tuple, list)) and len(value["position"]) == 2:
            return float(value["position"][0]), float(value["position"][1])
        if "x" in value and "z" in value:
            return float(value["x"]), float(value["z"])
    if hasattr(value, "x") and hasattr(value, "z"):
        return float(value.x), float(value.z)
    return None


def _run_cells(body: Any) -> int:
    """[ru] Сколько клеток проходит бег за один шаг."""
    """[en] How many cells a run covers per step."""
    step = max(0.1, float(getattr(body, "step_size", 1.0) or 1.0))
    run = float(getattr(body, "run_step_size", 2.0) or 2.0)
    return max(1, int(round(run / step)))


class BaseSchema:
    kind = "base"
    aliases: tuple = ()

    def can_execute(self, action: Action, body: Any) -> bool:
        return callable(getattr(body, "apply", None))

    def expand(self, action: Action, body: Any) -> List[EffectorCommand]:
        raise NotImplementedError

    def reward(self, action: Action, success: bool, body: Any) -> float:
        return 0.05 if success else -0.02


class MoveForwardSchema(BaseSchema):
    kind = "move_forward"
    aliases = ("move", "forward", "step")

    def expand(self, action, body):
        cells = int(action.params.get("cells", 0) or 0)
        if cells <= 0:
            cells = _run_cells(body) if getattr(body, "move_mode", "walk") == "run" else 1
        return [EffectorCommand("locomotion", "move_forward", params={"cells": cells})]

    def reward(self, action, success, body):
        return 0.1 if success else -0.05


class MoveBackwardSchema(BaseSchema):
    kind = "move_backward"
    aliases = ("back", "retreat_step")

    def expand(self, action, body):
        cells = int(action.params.get("cells", 0) or 0)
        if cells <= 0:
            cells = _run_cells(body) if getattr(body, "move_mode", "walk") == "run" else 1
        return [EffectorCommand("locomotion", "move_backward", params={"cells": cells})]

    def reward(self, action, success, body):
        return 0.05 if success else -0.05


class RunForwardSchema(BaseSchema):
    kind = "run_forward"
    aliases = ("sprint", "run")

    def expand(self, action, body):
        cells = int(action.params.get("cells", _run_cells(body)))
        return [EffectorCommand("locomotion", "move_forward", params={"cells": cells})]

    def reward(self, action, success, body):
        return 0.15 if success else -0.05


class RunBackwardSchema(BaseSchema):
    kind = "run_backward"
    aliases = ("sprint_back",)

    def expand(self, action, body):
        cells = int(action.params.get("cells", _run_cells(body)))
        return [EffectorCommand("locomotion", "move_backward", params={"cells": cells})]

    def reward(self, action, success, body):
        return 0.1 if success else -0.05


class TurnRightSchema(BaseSchema):
    kind = "turn_right"
    aliases = ("turn",)

    def expand(self, action, body):
        return [EffectorCommand("locomotion", "turn_right")]


class TurnLeftSchema(BaseSchema):
    kind = "turn_left"
    aliases = ()

    def expand(self, action, body):
        return [EffectorCommand("locomotion", "turn_left")]


class TurnToSchema(BaseSchema):
    kind = "turn_to"
    aliases = ("face",)

    def expand(self, action, body):
        target = _position(action.target) or _position(action.params.get("target"))
        return [EffectorCommand("locomotion", "turn_to", value=target)]


class MoveOnSchema(BaseSchema):
    kind = "move_on"
    aliases = ("advance",)

    def expand(self, action, body):
        return [
            EffectorCommand("locomotion", "turn_around"),
            EffectorCommand("locomotion", "move_forward"),
            EffectorCommand("locomotion", "move_forward"),
        ]


class AvoidSchema(BaseSchema):
    kind = "avoid"
    aliases = ("dodge",)

    def expand(self, action, body):
        target = (
            _position(action.target)
            or _position(action.params.get("threat_position"))
            or _position(action.params.get("source_position"))
        )
        if target is None:
            return [EffectorCommand("locomotion", "turn_right")]
        return [
            EffectorCommand("locomotion", "move_away", value=target, params={"cells": 1})
        ]


class FleeSchema(BaseSchema):
    kind = "flee"
    aliases = ("run_away", "escape")

    def expand(self, action, body):
        target = _position(action.target) or _position(action.params.get("threat_position"))
        cells = int(action.params.get("cells", _run_cells(body)))
        return [
            EffectorCommand("locomotion", "move_away", value=target, params={"cells": cells})
        ]

    def reward(self, action, success, body):
        return 0.3 if success else -0.05


class RetreatSchema(BaseSchema):
    """[ru] Отход на одну клетку от источника раздражителя."""
    """[en] Step one cell away from the stimulus source."""

    kind = "retreat"
    aliases = ("withdraw", "step_back")

    def expand(self, action, body):
        target = (
            _position(action.target)
            or _position(action.params.get("threat_position"))
            or _position(action.params.get("source_position"))
        )
        return [
            EffectorCommand("locomotion", "move_away", value=target, params={"cells": 1})
        ]

    def reward(self, action, success, body):
        return 0.25 if success else -0.03


class HideSchema(BaseSchema):
    """[ru] Спрятаться: уйти в ближайшее известное укрытие и остаться в нём."""
    """[en] Hide: walk into the nearest known shelter and stay inside it."""

    kind = "hide"
    aliases = ("take_shelter", "shelter", "hide_in_shelter")

    def expand(self, action, body):
        target = _position(action.target) or _position(action.params.get("shelter_position"))
        cells = int(action.params.get("cells", 0) or 0)
        if cells <= 0:
            # [ru] К укрытию бегут, а не идут: хищник догоняет шагом.
            # [en] One runs to a shelter rather than walks: a predator gains on a walk.
            cells = _run_cells(body)
        return [EffectorCommand("locomotion", "hide", value=target, params={"cells": cells})]

    def reward(self, action, success, body):
        return 0.3 if success else -0.04


class ApproachSchema(BaseSchema):
    kind = "approach"
    aliases = ("go_to",)

    def expand(self, action, body):
        target = _position(action.target) or _position(action.params.get("target"))
        cells = int(action.params.get("cells", 0) or 0)
        if cells <= 0:
            # [ru] За добычей бегут: она отступает на клетку за каждый шаг, и
            #      шагом её не настигнуть — дистанция висит на двух клетках всю
            #      смену. К еде, укрытию и цели идут пешком: они стоят на месте,
            #      и лишний раз носиться по полю опаснее, чем быстрее приходить.
            # [en] One runs after prey: it gives ground a cell every step, so a
            #      walk never closes the gap — the distance hangs at two cells
            #      for the whole scenario. To food, shelters and the goal the
            #      body walks: they stand still, and galloping about the field
            #      is riskier than arriving a little later.
            cells = _run_cells(body) if action.params.get("moving_target") else 1
        return [
            EffectorCommand("locomotion", "move_toward", value=target, params={"cells": cells}),
        ]

    def reward(self, action, success, body):
        return 0.2 if success else -0.02


class ChaseSchema(BaseSchema):
    """[ru] Погоня за подвижной добычей: бег на две клетки к цели."""
    """[en] Chase moving prey: run two cells towards the target."""

    kind = "chase"
    aliases = ("hunt", "run_to")

    def expand(self, action, body):
        target = _position(action.target) or _position(action.params.get("target"))
        cells = int(action.params.get("cells", _run_cells(body)))
        return [
            EffectorCommand("locomotion", "move_toward", value=target, params={"cells": cells}),
        ]


class InvestigateSchema(BaseSchema):
    kind = "investigate"
    aliases = ("explore", "search")

    def expand(self, action, body):
        return [EffectorCommand("locomotion", "explore")]

    def reward(self, action, success, body):
        return 0.1 if success else -0.02


class GrabSchema(BaseSchema):
    kind = "grab"
    aliases = ("pick", "take")

    def expand(self, action, body):
        target = action.target or action.params.get("target")
        return [EffectorCommand("manipulator", "grab", value=target)]

    def reward(self, action, success, body):
        return 1.0 if success else -0.05


class ReleaseSchema(BaseSchema):
    kind = "release"
    aliases = ("drop",)

    def expand(self, action, body):
        return [EffectorCommand("manipulator", "release")]


class ShareFoodSchema(BaseSchema):
    kind = "share_food"
    aliases = ("feed", "give_food")

    def expand(self, action, body):
        target = action.target or action.params.get("target")
        amount = int(action.params.get("amount", 1))
        return [EffectorCommand("manipulator", "share_food", value=target, params={"amount": amount})]

    def reward(self, action, success, body):
        return 0.5 if success else -0.02


class EatSchema(BaseSchema):
    """[ru] Съесть единицу собранной пищи из инвентаря и восстановить здоровье."""
    """[en] Eat one unit of collected food from the inventory and heal."""

    kind = "eat"
    aliases = ("consume", "feed_self")

    def expand(self, action, body):
        amount = int(action.params.get("amount", 1) or 1)
        return [EffectorCommand("metabolism", "eat", params={"amount": amount})]

    def reward(self, action, success, body):
        return 0.4 if success else -0.03


class VocalizeSchema(BaseSchema):
    kind = "vocalize"
    aliases = ("emit_sound", "speak")

    def expand(self, action, body):
        return [EffectorCommand("voice", "emit_sound", value=action.params.get("emotion", "sound"), params=dict(action.params))]


class GreetSchema(BaseSchema):
    """[ru] Поприветствовать соплеменника (обмен пиктограммой вида)."""
    """[en] Greet a kinsman (exchange of the appearance pictogram)."""

    kind = "greet"
    aliases = ("hello", "salute")

    def expand(self, action, body):
        target = action.target or action.params.get("target")
        return [EffectorCommand("voice", "greet", value=target, params=dict(action.params))]


class ShareKnowledgeSchema(BaseSchema):
    """[ru] Поделиться знаниями о карте с соплеменником рядом."""
    """[en] Share map knowledge with a nearby kinsman."""

    kind = "share_knowledge"
    aliases = ("teach", "tell")

    def expand(self, action, body):
        target = action.target or action.params.get("target")
        return [EffectorCommand("manipulator", "share_knowledge", value=target)]


class WaitSchema(BaseSchema):
    kind = "wait"
    aliases = ("idle",)

    def expand(self, action, body):
        return [EffectorCommand("whole_body", "wait")]

    def reward(self, action, success, body):
        return 0.0


class ThinkSchema(BaseSchema):
    kind = "think"
    aliases = ("plan",)

    def expand(self, action, body):
        return []

    def reward(self, action, success, body):
        return 0.05 if success else 0.0


class Executor:
    """[ru] Исполнение решения через реестр схем и тело."""
    """[en] Execute a decision through the schema registry and body."""

    def __init__(self, registry: Optional[ActionRegistry] = None) -> None:
        self.registry = registry or build_default_registry()

    def execute(self, decision: Decision, mind: Any, body: Any) -> ActionResult:
        started = time.perf_counter()
        action = decision.action
        schema = self.registry.resolve(action)
        if schema is None:
            return ActionResult(
                action=action,
                success=False,
                reward=-0.1,
                reason=f"unknown_action:{action.kind}",
                latency_ms=(time.perf_counter() - started) * 1000.0,
                skill_id=decision.skill_id,
                rule_id=decision.rule_id,
            )
        if not schema.can_execute(action, body):
            return ActionResult(
                action=action,
                success=False,
                reward=-0.1,
                reason=f"body_cannot_execute:{action.kind}",
                latency_ms=(time.perf_counter() - started) * 1000.0,
                skill_id=decision.skill_id,
                rule_id=decision.rule_id,
            )

        commands = list(schema.expand(action, body))
        command_results: List[Dict[str, Any]] = []
        effects: Dict[str, Any] = {}
        for command in commands:
            try:
                raw = body.apply(command)
            except Exception as exc:  # pragma: no cover - defensive
                raw = {"success": False, "reason": f"{type(exc).__name__}: {exc}", "effects": {}}
            if not isinstance(raw, dict):
                raw = {"success": bool(raw), "reason": "", "effects": {}}
            command_results.append({**command.to_dict(), "result": raw})
            for key, value in (raw.get("effects") or {}).items():
                if isinstance(value, (int, float)) and isinstance(effects.get(key), (int, float)):
                    effects[key] += value
                elif key not in effects:
                    effects[key] = value
                elif isinstance(value, (int, float)):
                    effects[key] = value
                else:
                    effects[key] = value

        if command_results:
            successes = [bool((item.get("result") or {}).get("success")) for item in command_results]
            success = all(successes)
            if schema.kind in ("move_on", "flee") and any(successes):
                success = True
        else:
            success = True

        reasons = [
            str((item.get("result") or {}).get("reason"))
            for item in command_results
            if not (item.get("result") or {}).get("success")
        ]
        base_reward = schema.reward(action, success, body)
        effect_reward = float(effects.get("reward", 0.0) or 0.0)
        return ActionResult(
            action=action,
            success=success,
            reward=base_reward + effect_reward,
            reason="; ".join(reason for reason in reasons if reason) or ("ok" if success else "failed"),
            latency_ms=(time.perf_counter() - started) * 1000.0,
            skill_id=decision.skill_id,
            rule_id=decision.rule_id,
            effects=effects,
            commands=command_results,
        )


def build_default_registry() -> ActionRegistry:
    registry = ActionRegistry()
    for schema in (
        MoveForwardSchema(),
        MoveBackwardSchema(),
        RunForwardSchema(),
        RunBackwardSchema(),
        TurnRightSchema(),
        TurnLeftSchema(),
        TurnToSchema(),
        MoveOnSchema(),
        AvoidSchema(),
        FleeSchema(),
        RetreatSchema(),
        HideSchema(),
        ApproachSchema(),
        ChaseSchema(),
        InvestigateSchema(),
        GrabSchema(),
        EatSchema(),
        ReleaseSchema(),
        ShareFoodSchema(),
        GreetSchema(),
        ShareKnowledgeSchema(),
        VocalizeSchema(),
        WaitSchema(),
        ThinkSchema(),
    ):
        registry.register(schema)
    return registry
