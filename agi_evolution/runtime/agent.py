# agi_evolution/runtime/agent.py
"""
[ru] Бот: целостная сущность из идентичности, генома, психики и тела.
[en] Bot: an embodied entity made of identity, genome, psyche and body.

Bot is the aggregate root. It coordinates Mind and Body, but does not
implement perception, decision policy or motor primitives itself.
"""

from __future__ import annotations

import random
import uuid
from dataclasses import dataclass, replace
from typing import Any, Dict, Optional

from agi_evolution.domain.values.action import Action, ActionResult, Decision
from agi_evolution.runtime.embodiment.grid_body import GridBody
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.entities.identity import BotIdentity, generate_identity
from agi_evolution.runtime.cognitive_cycle import Mind, MindConfig


@dataclass
class BotConfig:
    max_steps: int = 2000
    save_outcomes: bool = True
    scenario_name: Optional[str] = None
    auto_save: bool = False


class Bot:
    """[ru] Воплощённый бот: identity + genome + mind + body."""
    """[en] Embodied bot: identity + genome + mind + body."""

    def __init__(
        self,
        genome: BotGenome,
        body: Any,
        *,
        identity: Optional[BotIdentity] = None,
        mind: Optional[Mind] = None,
        repository: Any = None,
        config: Optional[BotConfig] = None,
        knowledge: Any = None,
        moral_filter: Any = None,
        emotion_graph: Any = None,
        role: str = "player",
        appearance: Optional[str] = None,
    ) -> None:
        self.genome = genome
        self.body = body
        self.role = str(role or "player")
        # [ru] Пиктограмма внешнего вида: чем бот «представляется» сородичам.
        # [en] Appearance pictogram: how the bot "introduces" itself to kin.
        self.appearance = str(appearance or self.role)
        self._apply_body_traits()
        self.identity = identity or generate_identity(genome_id=genome.genome_id)
        if self.identity.genome_id is None:
            self.identity = replace(self.identity, genome_id=genome.genome_id)
        self.config = config or BotConfig()
        self.repository = repository
        self.mind = mind or Mind(
            genome,
            body=body,
            config=MindConfig(),
            knowledge=knowledge,
            moral_filter=moral_filter,
            emotion_graph=emotion_graph,
        )
        self.mind.body = body
        self.max_hp = int(genome.get("max_hp", getattr(body, "max_hp", 100)) or 100)
        self.step_index = 0
        self.last_perception = None
        self.last_decision: Optional[Decision] = None
        self.last_result: Optional[ActionResult] = None

    @classmethod
    def spawn(
        cls,
        genome: Optional[BotGenome] = None,
        *,
        role: str = "player",
        seed: Optional[Any] = None,
        emotion_graph: Any = None,
        knowledge: Any = None,
        moral_filter: Any = None,
        health: Optional[float] = None,
        food_reserve: int = 0,
        x: float = 0.0,
        z: float = 0.0,
        heading: int = 0,
    ) -> "Bot":
        """[ru] Создать бота с телом из генома (для соплеменников и т.п.)."""
        """[en] Build a bot with a body from the genome (for kinsmen etc.)."""
        genome = genome or BotGenome.default()
        body = GridBody(
            x=float(x),
            z=float(z),
            heading=int(heading),
            max_hp=int(genome.get("max_hp", 100) or 100),
            health=health,
            food_reserve=int(food_reserve or 0),
            step_size=float(genome.get("step_size", 1.0) or 1.0),
            run_step_size=float(genome.get("run_step_size", 2.0) or 2.0),
            move_mode=str(genome.get("move_mode", "walk") or "walk"),
            perception_range=float(
                genome.get("vision_range", genome.get("perception_range", 5.0)) or 5.0
            ),
            vision_range=float(genome.get("vision_range", 5.0) or 5.0),
            hearing_range=float(genome.get("hearing_range", 3.0) or 3.0),
            touch_range=float(genome.get("touch_range", 1.0) or 1.0),
            smell_range=float(genome.get("smell_range", 1.5) or 1.5),
            seed=seed,
        )
        return cls(
            genome,
            body,
            identity=generate_identity(seed=seed, genome_id=genome.genome_id),
            role=role,
            emotion_graph=emotion_graph,
            knowledge=knowledge,
            moral_filter=moral_filter,
        )

    @classmethod
    def spawn_kin(
        cls,
        *,
        seed: Optional[Any] = None,
        emotion_graph: Any = None,
        knowledge: Any = None,
        moral_filter: Any = None,
        health: Optional[float] = None,
        food_reserve: int = 0,
        x: float = 0.0,
        z: float = 0.0,
        heading: int = 0,
    ) -> "Bot":
        """[ru] Соплеменник: бот с ослабленным геномом и ролью "kin"."""
        """[en] Kinsman: a bot with a weakened genome and role "kin"."""
        return cls.spawn(
            BotGenome.weakened(),
            role="kin",
            seed=seed,
            emotion_graph=emotion_graph,
            knowledge=knowledge,
            moral_filter=moral_filter,
            health=health,
            food_reserve=food_reserve,
            x=x,
            z=z,
            heading=heading,
        )

    def _apply_body_traits(self) -> None:
        """[ru] Перенести наследуемые сенсорные поля и походку в тело."""
        """[en] Copy inherited sensory fields and gait into the body."""
        body = self.body
        if body is None:
            return
        if hasattr(body, "role"):
            body.role = self.role
        vision = self.genome.get("vision_range", None)
        for attr in ("vision_range", "hearing_range", "touch_range", "smell_range"):
            value = self.genome.get(attr, None)
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                continue
            if hasattr(body, attr):
                setattr(body, attr, max(0.0, float(value)))
        # [ru] Совместимость: perception_range следует за полем зрения.
        # [en] Compatibility: perception_range follows the vision field.
        if hasattr(body, "vision_range"):
            if isinstance(vision, (int, float)) and not isinstance(vision, bool):
                if hasattr(body, "perception_range"):
                    body.perception_range = max(float(vision), 0.0)
        run_step = self.genome.get("run_step_size", None)
        if hasattr(body, "run_step_size"):
            try:
                body.run_step_size = max(
                    float(getattr(body, "step_size", 1.0) or 1.0),
                    float(run_step if run_step is not None else 2.0),
                )
            except (TypeError, ValueError):
                body.run_step_size = 2.0
        if hasattr(body, "move_mode"):
            mode = str(self.genome.get("move_mode", "walk") or "walk").strip().lower()
            body.move_mode = "run" if mode in ("run", "running", "sprint") else "walk"

    # ---------------------------------------------------------------- properties
    @property
    def bot_id(self) -> str:
        return self.identity.bot_id

    @property
    def full_name(self) -> str:
        return self.identity.full_name

    @property
    def x(self) -> float:
        return float(getattr(self.body, "x", 0.0))

    @x.setter
    def x(self, value: float) -> None:
        self.body.x = float(value)

    @property
    def z(self) -> float:
        return float(getattr(self.body, "z", 0.0))

    @z.setter
    def z(self, value: float) -> None:
        self.body.z = float(value)

    @property
    def health(self) -> float:
        return float(getattr(self.body, "health", 0.0))

    @health.setter
    def health(self, value: float) -> None:
        self.body.health = float(value)
        if self.health <= 0:
            self.body.alive = False

    @property
    def alive(self) -> bool:
        return bool(getattr(self.body, "alive", True)) and self.health > 0

    @property
    def food_reserve(self) -> int:
        return int(getattr(self.body, "food_reserve", 0))

    @property
    def fruits(self) -> int:
        return int(getattr(self.body, "fruits", 0))

    @property
    def meat(self) -> int:
        return int(getattr(self.body, "meat", 0))

    @property
    def food_collected(self) -> int:
        return int(getattr(self.body, "food_collected", 0))

    @property
    def food_eaten(self) -> int:
        return int(getattr(self.body, "food_eaten", 0))

    # ---------------------------------------------------------------- sensations
    def receive_sensation(
        self,
        channel: str,
        payload: Any = None,
        **kwargs: Any,
    ) -> Optional[Dict[str, Any]]:
        """
        [ru] Принять сигнал среды через тело.
        [en] Accept an environment signal through the body.

        The aggregate exposes this setter so the Universe does not need to know
        how a concrete body stores sensory input.
        """
        receiver = getattr(self.body, "receive_sensation", None)
        if callable(receiver):
            return receiver(channel, payload, **kwargs)
        notifier = getattr(self.body, "notify", None)
        if callable(notifier):
            notifier(channel, payload)
        return None

    # --------------------------------------------------------------------- cycle
    def step(self, world: Any, scenario: Optional[str] = None) -> ActionResult:
        if not self.alive:
            result = ActionResult(
                action=Action("wait"),
                success=False,
                reason="bot_dead",
            )
            self.last_result = result
            return result

        perception = self.body.sense(world)
        self.last_perception = perception
        decision = self.mind.decide(perception, bot=self)
        self.last_decision = decision
        result = self.mind.executor.execute(decision, self.mind, self.body)
        self.last_result = result
        self.mind.observe(
            result,
            scenario=scenario or self.config.scenario_name,
            step=self.step_index,
            bot_id=self.bot_id,
        )
        if self.repository is not None and self.config.save_outcomes:
            try:
                self.repository.log_outcome(
                    self.bot_id,
                    result,
                    scenario=scenario or self.config.scenario_name,
                    step=self.step_index,
                )
            except Exception:
                # Persistence must never break the control loop.
                pass
        self.step_index += 1
        if self.config.auto_save and self.repository is not None and self.step_index % 50 == 0:
            self.save()
        return result

    def run(self, world: Any, steps: Optional[int] = None, scenario: Optional[str] = None) -> Dict[str, Any]:
        limit = int(steps if steps is not None else self.config.max_steps)
        for _ in range(limit):
            if not self.alive:
                break
            self.step(world, scenario=scenario)
        return self.summary()

    # ------------------------------------------------------------------ lifecycle
    def save(self) -> None:
        if self.repository is not None:
            self.repository.save_bot(self)

    @classmethod
    def load(
        cls,
        bot_id: str,
        repository: Any,
        *,
        body: Any = None,
        config: Optional[BotConfig] = None,
        emotion_graph: Any = None,
        knowledge: Any = None,
        moral_filter: Any = None,
    ) -> "Bot":
        data = repository.load_bot(bot_id)
        genome = BotGenome.from_dict(data.get("genome"))
        identity = BotIdentity.from_dict(data.get("identity") or {"bot_id": bot_id})
        if body is None:
            body = GridBody(
                max_hp=int(genome.get("max_hp", 100)),
                step_size=float(genome.get("step_size", 1.0)),
                run_step_size=float(genome.get("run_step_size", 2.0) or 2.0),
                move_mode=str(genome.get("move_mode", "walk") or "walk"),
                perception_range=float(genome.get("vision_range", genome.get("perception_range", 5.0)) or 5.0),
                vision_range=float(genome.get("vision_range", 5.0) or 5.0),
                hearing_range=float(genome.get("hearing_range", 3.0) or 3.0),
                touch_range=float(genome.get("touch_range", 1.0) or 1.0),
                smell_range=float(genome.get("smell_range", 1.5) or 1.5),
            )
        bot = cls(
            genome,
            body,
            identity=identity,
            repository=repository,
            config=config,
            emotion_graph=emotion_graph,
            knowledge=knowledge,
            moral_filter=moral_filter,
        )
        for spec in data.get("skills") or []:
            skill = bot.mind.skills.get(spec.get("skill_id"))
            if skill is not None and isinstance(spec.get("stats"), dict):
                skill.stats.update(spec["stats"])
        return bot

    def reproduce(
        self,
        other: "Bot",
        *,
        body_factory: Any = None,
        repository: Any = None,
        rng: Optional[random.Random] = None,
        emotion_graph: Any = None,
        knowledge: Any = None,
        moral_filter: Any = None,
    ) -> "Bot":
        child_genome = self.genome.crossover(other.genome, rng=rng)
        generation = int(child_genome.lineage.get("generation", 0))
        identity = generate_identity(
            seed=child_genome.genome_id,
            generation=generation,
            parent_a=self.bot_id,
            parent_b=other.bot_id,
            genome_id=child_genome.genome_id,
        )
        if body_factory is not None:
            body = body_factory()
        elif hasattr(self.body, "clone"):
            body = self.body.clone(fresh=True)
        else:
            body = GridBody(
                max_hp=int(child_genome.get("max_hp", 100)),
                step_size=float(child_genome.get("step_size", 1.0)),
                run_step_size=float(child_genome.get("run_step_size", 2.0) or 2.0),
                move_mode=str(child_genome.get("move_mode", "walk") or "walk"),
                perception_range=float(child_genome.get("vision_range", child_genome.get("perception_range", 5.0)) or 5.0),
                vision_range=float(child_genome.get("vision_range", 5.0) or 5.0),
                hearing_range=float(child_genome.get("hearing_range", 3.0) or 3.0),
                touch_range=float(child_genome.get("touch_range", 1.0) or 1.0),
                smell_range=float(child_genome.get("smell_range", 1.5) or 1.5),
            )
        return Bot(
            child_genome,
            body,
            identity=identity,
            repository=repository if repository is not None else self.repository,
            emotion_graph=(
                emotion_graph
                if emotion_graph is not None
                else getattr(self.mind, "emotion_graph", None)
            ),
            knowledge=(
                knowledge
                if knowledge is not None
                else getattr(self.mind, "knowledge", None)
            ),
            moral_filter=(
                moral_filter
                if moral_filter is not None
                else getattr(self.mind, "moral_filter", None)
            ),
        )

    def reset(self, *, full: bool = False, x: float = 0.0, z: float = 0.0) -> None:
        if hasattr(self.body, "reset"):
            self.body.reset(x=x, z=z)
        self.mind.reset_runtime(full=full)
        self.step_index = 0
        self.last_perception = None
        self.last_decision = None
        self.last_result = None

    def genealogy(self) -> Dict[str, Any]:
        if self.repository is None:
            return {
                "bot": self.identity.to_dict(),
                "genome": self.genome.lineage,
                "skills": [
                    {
                        "skill_id": spec.get("skill_id"),
                        "kind": spec.get("kind"),
                        "parent_ids": spec.get("parent_ids", []),
                    }
                    for spec in self.genome.get("skills", [])
                ],
            }
        return self.repository.genealogy(self.bot_id)

    # -------------------------------------------------------------------- reports
    def summary(self) -> Dict[str, Any]:
        return {
            "bot_id": self.bot_id,
            "full_name": self.full_name,
            "generation": self.identity.generation,
            "parents": [self.identity.parent_a, self.identity.parent_b],
            "genome_id": self.genome.genome_id,
            "body": self.body.status() if hasattr(self.body, "status") else {},
            "mind": self.mind.summary(),
            "alive": self.alive,
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "identity": self.identity.to_dict(),
            "genome": self.genome.to_dict(),
            "body": self.body.status() if hasattr(self.body, "status") else {},
            "mind": self.mind.summary(),
            "step_index": self.step_index,
        }

    def __repr__(self) -> str:
        return (
            f"Bot(id={self.bot_id[:8]}, name={self.full_name!r}, "
            f"gen={self.identity.generation}, pos=({self.x:.1f},{self.z:.1f}), "
            f"hp={self.health:.0f}/{self.max_hp})"
        )
