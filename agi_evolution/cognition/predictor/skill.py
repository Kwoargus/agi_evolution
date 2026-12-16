# agi_evolution/cognition/predictor/skill.py
"""
[ru] Скил-предиктор инстинктов: выбирает действие нейросетью (FCFF), обученной
генетическим алгоритмом. Работает рядом с правиловым InstinctSkill (гибрид).
[en] Instinct predictor skill: chooses an action with an FCFF network trained by
a genetic algorithm. Coexists with the rule-based InstinctSkill (hybrid).

Pure cognition layer: it only reads the predictor stored in the genome.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from agi_evolution.domain.values.action import Action, Perception, Proposal
from agi_evolution.domain.entities.predictor import Predictor
from agi_evolution.cognition.base import Skill


class PredictorSkill(Skill):
    kind = "instinct"

    # [ru] Действия, которым нужна цель: без неё тело ответит «no_target»,
    #      и выбор сети превратится в бессмысленное блуждание.
    # [en] Actions that need a target: without one the body answers
    #      "no_target", and the network's choice becomes meaningless wandering.
    _NEEDS_TARGET = (
        "flee",
        "retreat",
        "run_away",
        "avoid",
        "move_backward",
        "approach",
        "grab",
        "hide",
    )
    # [ru] Действия соплеменника: без другого тела рядом они невозможны.
    # [en] Kinsman actions: impossible without another body nearby.
    _NEEDS_KIN = ("share_food", "share_knowledge", "greet")
    # [ru] Отступающие действия. Они имеют смысл только при реальной угрозе:
    #      сеть может выбрать «убегать» и тогда, когда хищник на другом конце
    #      карты, и бот будет весь сценарий убегать вместо еды, цели и
    #      исследования.
    # [en] Retreating actions. They only make sense under a real threat: the
    #      network can pick "flee" even when the predator is on the other side
    #      of the map, and then the bot flees for the whole scenario instead of
    #      eating, reaching the goal and exploring.
    _FLEE_ACTIONS = ("flee", "retreat", "run_away", "avoid", "move_backward")
    # [ru] С какой силы сигнала Universe цель становится главной задачей.
    # [en] Strength of the Universe signal at which the goal becomes the main task.
    _GOAL_PRIORITY = 0.3
    # [ru] Насколько близко укрытие, чтобы прятаться имело смысл: тело бежит две
    #      клетки за шаг, и к жилищу дальше этого расстояния оно доберётся уже
    #      после ударов хищника. Право хода тогда у бегства.
    # [en] How close a shelter must be for hiding to pay off: the body runs two
    #      cells per step, and a home farther than this is reached only after the
    #      predator has already struck, so the turn belongs to fleeing.
    _SHELTER_REACH = 0.15
    # [ru] Дальность, с которой тело действительно может схватить: клетка под
    #      собой и соседние клетки. Хватать еду с другого конца поля зрения
    #      невозможно — тело отвечает «nothing_to_grab», и бот топчется на месте.
    # [en] The distance at which the body can actually grab: its own cell and the
    #      neighbouring ones. Grabbing food at the far end of the field of view is
    #      impossible — the body answers "nothing_to_grab" and the bot stamps there.
    _GRAB_REACH = 1.0

    @staticmethod
    def _same_point(first: Any, second: Any) -> bool:
        """[ru] Одна ли это клетка. [en] Whether both point to the same cell."""
        try:
            return (
                abs(float(first[0]) - float(second[0])) <= 1e-6
                and abs(float(first[1]) - float(second[1])) <= 1e-6
            )
        except (TypeError, ValueError, IndexError, KeyError):
            return False

    def _closer_than(self, first: Any, second: Any, perception: Perception) -> bool:
        """[ru] Ближе ли первая клетка ко второй, чем третья к первой: расстояние
             по клеткам, как его видит тело.
        [en] Whether the first cell is nearer to the body than the second one:
             cell distance, the way the body measures it."""
        position = getattr(perception, "position", None)
        if not isinstance(position, (tuple, list)) or len(position) != 2:
            return False
        try:
            first_distance = max(
                abs(float(first[0]) - float(position[0])),
                abs(float(first[1]) - float(position[1])),
            )
            second_distance = max(
                abs(float(second[0]) - float(position[0])),
                abs(float(second[1]) - float(position[1])),
            )
        except (TypeError, ValueError, IndexError, KeyError):
            return False
        return first_distance < second_distance

    def _context(self, perception: Perception) -> Dict[str, Any]:
        context = getattr(perception, "context", None)
        if not isinstance(context, dict) and isinstance(perception, dict):
            context = perception.get("context")
        return context if isinstance(context, dict) else {}

    def __init__(self, spec, genome, **options):
        super().__init__(spec, genome, **options)
        raw = genome.get("predictor") if hasattr(genome, "get") else None
        self.predictor: Optional[Predictor] = Predictor.from_dict(raw) if raw else None

    def _target(self, kind: str, perception: Perception) -> Any:
        context = self._context(perception)
        if not context:
            return None
        if kind in self._NEEDS_TARGET:
            if kind in self._FLEE_ACTIONS:
                return context.get("threat_position") or context.get("source_position")
            if kind == "approach":
                goal = context.get("goal_position")
                if (
                    float(perception.signal("goal_priority", 0.0)) >= self._GOAL_PRIORITY
                    and isinstance(goal, (tuple, list))
                    and len(goal) == 2
                ):
                    # [ru] Universe сказал, что прочие задачи закрыты: идти нужно
                    #      к цели, а не к очередной еды. Иначе «идти» навсегда
                    #      остаётся ходьбой к еде и цель не закрывается.
                    # [en] Universe reported the other tasks are done: the body
                    #      must walk to the goal, not to yet another food. Otherwise
                    #      "approach" stays a food trip forever and the goal is
                    #      never closed.
                    return (float(goal[0]), float(goal[1]))
                if (
                    isinstance(goal, (tuple, list))
                    and len(goal) == 2
                    and context.get("goal_adjacent")
                ):
                    # [ru] Цель уже вплотную: в неё входят сразу, не дожидаясь
                    #      сигнала приоритета. Иначе бот проходит мимо цели по
                    #      дороге к еде, и задача «дойти до цели» не закрывается.
                    # [en] The goal is right next to the body: step into it at
                    #      once instead of waiting for the priority signal.
                    #      Otherwise the bot walks past the goal on the way to
                    #      food and the reach task never closes.
                    return (float(goal[0]), float(goal[1]))
                food = context.get("nearest_known_food") or context.get("food_position")
                prey = context.get("prey_position")
                if prey is not None and food is not None and self._closer_than(prey, food, perception):
                    # [ru] Добыча ближе известной еды: идти надо к ней. Живое
                    #      убегает, яблоко ждёт — но пока добыча рядом, именно она
                    #      решается первой, иначе охота не начинается никогда и
                    #      задача «добыть мясо» остаётся незакрытой.
                    # [en] The prey is nearer than the known food: walk to it.
                    #      Living things run, an apple waits — but while the prey
                    #      is close it is the one to settle first, otherwise the
                    #      hunt never starts and the "catch prey" task stays open.
                    return prey
                return (
                    food
                    or context.get("nearby_position")
                    # [ru] Еды не видно, но видна добыча: идти имеет смысл к ней,
                    #      иначе охота начинается только тогда, когда добыча сама
                    #      окажется вплотную.
                    # [en] No food in sight but prey is: walking toward it makes
                    #      sense, otherwise the hunt only starts when prey is already
                    #      right next to the body.
                    or prey
                )
            if kind == "grab":
                # [ru] Хватать можно еду и добычу. Ближайший объект — это может
                #      быть укрытие или костёр, и «схватить укрытие» всегда
                #      проваливается, повторяясь шаг за шагом.
                # [en] Only food and prey can be grabbed. The nearest object may be
                #      a shelter or a campfire, and "grab the shelter" always fails,
                #      step after step.
                target = context.get("food_position") or context.get("prey_position")
                if target is None and context.get("nearby_type") in ("food", "prey"):
                    target = context.get("nearby_position")
                return target
            if kind == "hide":
                return (
                    context.get("nearest_shelter_position")
                    or context.get("nearest_known_shelter")
                )
        return None

    def _moving_target(self, kind: str, perception: Perception, target: Any) -> bool:
        """
        [ru] Живая ли цель: добыча отступает на клетку за шаг, и шагом её не
             настигнуть. К еде, укрытию и цели идут пешком — они стоят на месте.
        [en] Whether the target is alive: prey gives ground one cell per step,
             and a walk never catches it. Food, shelters and the goal stand
             still, so the body walks to them.
        """
        if kind != "approach" or target is None:
            return False
        return self._same_point(target, self._context(perception).get("prey_position"))

    def _selectable(self, kind: str, perception: Perception, target: Any) -> bool:
        """[ru] Выполнимо ли выбранное сетью действие сейчас.
        [en] Whether the action the network chose is executable right now."""
        if target is None and kind in self._NEEDS_TARGET:
            return False
        if kind in self._FLEE_ACTIONS and not float(perception.signal("threat", 0.0)) > 0.0:
            # [ru] Угрозы нет: хищник далеко, огня рядом нет. Убегать не от чего,
            #      и это право отдано действиям, которые действительно что-то
            #      дают боту.
            # [en] There is no threat: the predator is far, no fire nearby. There
            #      is nothing to flee from, and the turn belongs to actions that
            #      actually give the bot something.
            return False
        if kind == "eat" and not float(perception.signal("hunger", 0.0)) > 0.0:
            # [ru] Есть можно только когда голоден: при полном здоровье «съесть»
            #      невозможный выбор, и бот тратит на него шаги.
            # [en] Eating is only possible while hungry: at full health "eat" is
            #      an impossible choice, and the body wastes steps on it.
            return False
        if kind == "hide" and float(perception.signal("shelter_proximity", 0.0)) <= self._SHELTER_REACH:
            # [ru] Укрытие слишком далеко: пока тело бежит к нему, хищник успевает
            #      бить каждый шаг. Спрятаться можно только в жилище, до которого
            #      действительно можно добежать.
            # [en] The shelter is too far: while the body runs to it the predator
            #      strikes every step. One can only hide in a home the body can
            #      actually reach in time.
            return False
        if kind == "hide" and float(perception.signal("in_shelter", 0.0)) > 0.0:
            # [ru] Прятаться второй раз бессмысленно: тело уже в укрытии, и если
            #      угроза рядом — право останется у рефлексов безопасности.
            #      Без этого бот сидит в укрытии весь сценарий и не выполняет
            #      остальные задачи.
            # [en] Hiding a second time is pointless: the body is already inside a
            #      shelter, and if a threat is near the safety reflexes keep the
            #      turn. Without this the bot camps in the shelter for the whole
            #      scenario and never finishes the other tasks.
            return False
        if kind in self._NEEDS_KIN:
            return bool(perception.get("kin_nearby", 0.0))
        if kind == "grab":
            position = getattr(perception, "position", None)
            if (
                isinstance(position, (tuple, list))
                and len(position) == 2
                and isinstance(target, (tuple, list))
                and len(target) == 2
                and max(abs(float(target[0]) - float(position[0])),
                        abs(float(target[1]) - float(position[1]))) > self._GRAB_REACH
            ):
                # [ru] Еда в поле зрения, но не рядом: схватить её тело не может,
                #      и вместо провала каждый шаг идёт то, что действительно
                #      приближает к ней.
                # [en] The food is in sight but not near: the body cannot grab it,
                #      so instead of failing every step goes to what actually
                #      brings it closer.
                return False
        return True

    def propose(self, perception: Perception, mind: Any, existing=None) -> Optional[Proposal]:
        if self.predictor is None or not self.predictor.enabled:
            return None
        ranked = self.predictor.ranked(perception)
        if not ranked:
            return None
        kind, confidence, target = None, 0.0, None
        skipped: List[str] = []
        # [ru] Берём самое вероятное ВЫПОЛНИМОЕ действие. Самый вероятный выбор
        #      бывает невозможно исполнить: убегать не от кого, прятаться некуда,
        #      идти не к чему. Брать их нельзя — бот начинает топтаться на месте
        #      и терять шаги.
        # [en] Take the most probable EXECUTABLE action. The most probable choice
        #      can be impossible to carry out: there is nothing to flee from, no
        #      shelter known, nothing to walk to. Choosing those makes the bot
        #      stamp on the spot and waste steps.
        for candidate, probability in ranked:
            name = str(candidate)
            aimed = self._target(name, perception)
            if not self._selectable(name, perception, aimed):
                skipped.append(name)
                continue
            kind, confidence, target = name, float(probability), aimed
            break
        if kind is None:
            return None
        base = float(self.hyperparams.get("predictor_priority", 2.5))
        # [ru] Решающий инстинкт-предиктор: низкая задержка и высокая база
        #      приоритета, чтобы он выбирал действие. Рефлексы безопасности
        #      (бегство при угрозе) всё равно побеждают через safety-фильтр.
        # [en] The predictor is the deciding instinct: low latency and a high
        #      priority base so it picks the action. Safety reflexes (fleeing
        #      under threat) still win via the arbiter's safety filter.
        proposal = Proposal(
            skill_id=self.skill_id,
            level=self.kind,
            action=Action(
                kind=kind,
                target=target,
                params={"moving_target": True} if self._moving_target(kind, perception, target) else {},
            ),
            priority=base,
            confidence=max(0.5, float(confidence)),
            latency_ms=0.2,
            risk=0.1,
            rule_id="instinct:predictor",
            explanation={
                "action": kind,
                "confidence": round(float(confidence), 4),
                "layers": list(self.predictor.layers),
                "skipped": skipped,
            },
        )
        return proposal
