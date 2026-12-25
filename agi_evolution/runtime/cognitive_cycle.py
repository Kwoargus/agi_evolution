# agi_evolution/runtime/cognitive_cycle.py
"""
[ru] Психика бота: пять уровней, арбитраж, исполнение и обратная связь.
[en] Bot psyche: five levels, arbitration, execution and feedback.

Mind owns skills, the action registry, the executor and the outcome log.
It does not know how the body is built and does not render anything.
"""

from __future__ import annotations

import os
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from agi_evolution.domain.values.action import Action, Decision, Perception, Proposal
from agi_evolution.domain.entities.genome import BotGenome
from agi_evolution.domain.values.consciousness import ActionVariant
from agi_evolution.runtime.action_executor import Executor
from agi_evolution.runtime.consciousness_runtime import MetamodelBridge, situation_changed
from agi_evolution.domain.values.experience import OutcomeLog
from agi_evolution.cognition import Skill, build_skills
from agi_evolution.cognition.consciousness.metrics import AwarenessMetrics
from agi_evolution.cognition.consciousness.dispatcher import (
    build_default_dispatcher,
    signals_from_perception,
    variant_to_action_kind,
)


@dataclass
class MindConfig:
    safety_priority: float = 0.85
    max_proposals: int = 64
    memory_size: int = 5000
    thinking_on_veto: bool = True
    failure_penalty: float = 1.5
    failure_window: int = 12
    failure_limit: int = 3
    # [ru] Диспетчер сознания (6 блоков) по умолчанию выключен: включение не
    #      меняет поведение существующих сценариев и включается точечно.
    # [en] The consciousness dispatcher (6 blocks) is off by default: turning it
    #      on does not change existing scenarios and is enabled selectively.
    dispatcher_enabled: bool = False
    dispatcher_variants: int = 3
    dispatcher_relevance_threshold: float = 0.0
    # [ru] Выключатели опасных действий: виды действий, которые сознание не
    #      пропускает. Дополняются переменной окружения AGI_FORBIDDEN_ACTIONS.
    # [en] Dangerous-action switches: action kinds consciousness never lets
    #      through. Extended by the AGI_FORBIDDEN_ACTIONS environment variable.
    forbidden_action_kinds: Tuple[str, ...] = ()


class Mind:
    """[ru] Координатор уровней психики."""
    """[en] Coordinator of psyche levels."""

    # [ru] Уход от угрозы: все способы отступить одним списком.
    # [en] Backing away from a threat: every way of retreating in one list.
    _FLEE_KINDS = ("flee", "run_away", "avoid", "retreat", "move_backward")

    def __init__(
        self,
        genome: BotGenome,
        *,
        skills: Optional[Dict[str, Skill]] = None,
        executor: Optional[Executor] = None,
        outcomes: Optional[OutcomeLog] = None,
        config: Optional[MindConfig] = None,
        body: Any = None,
        knowledge: Any = None,
        moral_filter: Any = None,
        emotion_graph: Any = None,
        dispatcher: Any = None,
        metamodel: Any = None,
    ) -> None:
        self.genome = genome
        self.body = body
        self.config = config or MindConfig()
        self.knowledge = knowledge
        self.moral_filter = moral_filter
        self.emotion_graph = (
            emotion_graph
            if emotion_graph is not None
            else getattr(knowledge, "emotion_graph", None)
        )
        self.skills: Dict[str, Skill] = skills if skills is not None else build_skills(
            genome,
            knowledge=knowledge,
            moral_filter=moral_filter,
            emotion_graph=self.emotion_graph,
        )
        self.executor = executor or Executor()
        self.outcomes = outcomes or OutcomeLog()
        self.memory: deque = deque(maxlen=max(1, self.config.memory_size))
        # [ru] Недавние неудачи правил: правило, которое только что не смогло
        #      исполниться, не должно вечно перебивать остальные.
        # [en] Recent rule failures: a rule that just could not be carried out
        #      must not outvote the others forever.
        self.recent_failures: Dict[str, Dict[str, int]] = {}
        self.last_proposals: List[Proposal] = []
        self.last_decision: Optional[Decision] = None
        self.last_perception: Optional[Perception] = None
        self.step_count = 0
        # [ru] Диспетчер сознания и последняя трасса его прохода.
        # [en] Consciousness dispatcher and its last pass trace.
        self.dispatcher = dispatcher
        self.last_deliberation: Any = None
        # [ru] Мета-модель (подграфы Мира/Социума/Себя) и её мост опыта.
        # [en] Meta-model (World/Society/Self subgraphs) and its experience bridge.
        self.metamodel = metamodel
        self._experience = MetamodelBridge(metamodel) if metamodel is not None else None
        # [ru] Буфер активного плана и признак необходимости перепланировки.
        # [en] Active plan buffer and the replanning flag.
        self.active_plan: Any = None
        self.plan_index = 0
        self._plan_start_perception: Optional[Perception] = None
        self._last_task = ""
        # [ru] Выключатели опасных действий и метрики осознанности.
        # [en] Dangerous-action switches and awareness metrics.
        env_forbidden = os.environ.get("AGI_FORBIDDEN_ACTIONS", "")
        self.forbidden_kinds = set(self.config.forbidden_action_kinds) | {
            kind.strip() for kind in env_forbidden.split(",") if kind.strip()
        }
        self.awareness = AwarenessMetrics()

    # ------------------------------------------------------------------ lookup
    def skills_by_kind(self, kind: str) -> List[Skill]:
        return [skill for skill in self.skills.values() if skill.kind == kind and skill.enabled]

    def skill(self, kind: str) -> Optional[Skill]:
        skills = self.skills_by_kind(kind)
        return skills[0] if skills else None

    def add_skill(self, skill: Skill) -> None:
        self.skills[skill.skill_id] = skill

    def remove_skill(self, skill_id: str) -> bool:
        return self.skills.pop(skill_id, None) is not None

    # ------------------------------------------------------------------ decide
    def _collect_proposals(self, perception: Perception) -> List[Proposal]:
        proposals: List[Proposal] = []
        for skill in self.skills.values():
            if not skill.enabled or skill.kind in ("thinking", "consciousness"):
                continue
            try:
                proposal = skill.propose(perception, self, existing=proposals)
            except Exception as exc:  # pragma: no cover - defensive
                skill.last_error = f"{type(exc).__name__}: {exc}"
                continue
            if proposal is not None:
                proposals.append(proposal)
        return proposals

    def _modulate(self, proposals: List[Proposal], perception: Perception) -> List[Proposal]:
        result = proposals
        for skill in self.skills_by_kind("emotion"):
            try:
                result = skill.modulate(result, perception, self)
            except Exception as exc:  # pragma: no cover - defensive
                skill.last_error = f"{type(exc).__name__}: {exc}"
        return result

    def _think(
        self,
        perception: Perception,
        proposals: List[Proposal],
        *,
        force: bool = False,
    ) -> Optional[Proposal]:
        for skill in self.skills_by_kind("thinking"):
            try:
                return skill.propose(perception, self, existing=proposals, force=force)
            except Exception as exc:  # pragma: no cover - defensive
                skill.last_error = f"{type(exc).__name__}: {exc}"
        return None

    def _consciousness(self) -> Optional[Skill]:
        return self.skill("consciousness")

    def _ensure_dispatcher(self):
        """[ru] Ленивая сборка диспетчера сознания на детерминированных заглушках."""
        if self.dispatcher is None:
            self.dispatcher = build_default_dispatcher(
                max_variants=self.config.dispatcher_variants,
                relevance_threshold=self.config.dispatcher_relevance_threshold,
            )
        return self.dispatcher

    def deliberate(self, perception: Perception, existing: Optional[List[Proposal]] = None) -> Any:
        """
        [ru] Прогнать шесть блоков сознания по текущему восприятию и сохранить
        трассу в ``last_deliberation``. Действия не исполняются — это решение.
        """
        dispatcher = self._ensure_dispatcher()
        context = perception.context if isinstance(perception, Perception) else {}
        task = str(context.get("task") or context.get("goal") or "поведение бота")
        signals = signals_from_perception(perception)
        result = dispatcher.run(task, signals, existing=existing)
        self.last_deliberation = result
        self.awareness.observe_deliberation(result)
        return result

    @staticmethod
    def _task_from(perception: Perception) -> str:
        context = perception.context if isinstance(perception, Perception) else {}
        return str(context.get("task") or context.get("goal") or "поведение бота")

    def _plan_proposal(self, perception: Perception, existing: List[Proposal]) -> Optional[Proposal]:
        """
        [ru] Ведёт активный план: строит его при необходимости (или при смене
        ситуации) и предлагает следующий шаг как действие бота.
        """
        if self.active_plan is None or situation_changed(self._plan_start_perception, perception):
            deliberation = self.deliberate(perception, existing)
            self.active_plan = deliberation.plan
            self.plan_index = 0
            self._plan_start_perception = perception
            self._last_task = self._task_from(perception)
            if self.active_plan is not None:
                self.awareness.note_plan_start()
        if self.active_plan is None or not getattr(self.active_plan, "steps", ()):
            return None
        if self.plan_index >= len(self.active_plan.steps):
            self.active_plan = None
            self._plan_start_perception = None
            return None
        step = self.active_plan.steps[self.plan_index]
        kind = variant_to_action_kind(
            ActionVariant(id="step", steps=(step.action,), description=step.action)
        )
        if kind is None:
            self.plan_index += 1
            return self._plan_proposal(perception, existing)
        return Proposal(
            skill_id="consciousness:plan",
            level="consciousness",
            action=Action(kind),
            priority=1.2,
            confidence=0.7,
            latency_ms=1.0,
            risk=0.1,
            rule_id="consciousness:plan",
            explanation={"step": step.action, "index": self.plan_index, "task": self._last_task},
        )

    def _advance_plan(self, result) -> None:
        """[ru] После шага продвинуть план; неудача или конец плана — перепланировка."""
        if self.active_plan is None:
            return
        self.awareness.note_plan_step(bool(result.success))
        self.plan_index += 1
        if not result.success:
            self.awareness.note_plan_failure()
            self.active_plan = None
            self._plan_start_perception = None
        elif self.plan_index >= len(self.active_plan.steps):
            self.awareness.note_plan_finish()
            self.active_plan = None
            self._plan_start_perception = None

    def _record_experience(self, result) -> None:
        """[ru] Записать опыт в подграф Себя и обновить доверие в Социуме."""
        if self._experience is None:
            return
        if result.action.kind == "wait" or result.reason == "bot_dead":
            return
        self._experience.record(
            event=self._last_task or "step",
            action=result.action.kind,
            success=result.success,
            reward=result.reward,
        )
        if result.action.kind in ("share_food", "share_knowledge", "greet"):
            self._experience.record_interaction(
                str(result.action.target or "peer"), result.action.kind, result.success
            )

    def _failure_keys(self, rule_id: Optional[str], skill_id: Optional[str], kind: str) -> List[str]:
        keys = []
        for value in (rule_id, skill_id, kind):
            if value and str(value) not in keys:
                keys.append(str(value))
        return keys

    def _note_failure(self, result) -> None:
        """[ru] Запомнить, что правило не смогло исполниться.
        [en] Remember that a rule could not be carried out."""
        keys = self._failure_keys(result.rule_id, result.skill_id, result.action.kind)
        if not keys:
            return
        failures = self.recent_failures
        if len(failures) > 64:
            cutoff = self.step_count - max(1, int(self.config.failure_window))
            for key in [k for k, value in failures.items() if int(value["step"]) < cutoff]:
                failures.pop(key, None)
        for key in keys:
            record = failures.get(key)
            if record is None:
                record = {"count": 0, "step": 0}
                failures[key] = record
            elif self.step_count - int(record["step"]) > max(1, int(self.config.failure_window)):
                # [ru] Прежний провал был слишком давно: считать заново, иначе
                #      правило заплатит за давние ошибки.
                # [en] The earlier failure was too long ago: count again, otherwise
                #      the rule pays for old mistakes.
                record["count"] = 0
            record["count"] += 1
            record["step"] = self.step_count

    def _note_success(self, result) -> None:
        """[ru] Успех снимает подозрение с правила.
        [en] Success clears the suspicion about a rule."""
        for key in self._failure_keys(result.rule_id, result.skill_id, result.action.kind):
            self.recent_failures.pop(key, None)

    def _failure_penalty(self, proposal: Proposal) -> float:
        """[ru] Штраф за недавние провалы этого правила: сильный сразу после
             провала и быстро угасающий, чтобы бот не застревал в действии,
             которое упорно не получается.
        [en] Penalty for this rule's recent failures: strong right after the
             failure and fast fading, so the body does not get stuck repeating
             an action that keeps failing."""
        if not self.recent_failures:
            return 0.0
        weight = max(0.0, float(self.config.failure_penalty))
        window = max(1, int(self.config.failure_window))
        total = 0.0
        for key in self._failure_keys(proposal.rule_id, proposal.skill_id, proposal.action.kind):
            record = self.recent_failures.get(key)
            if record is None:
                continue
            age = self.step_count - int(record["step"])
            if age > window:
                continue
            total += weight * max(1, int(record["count"])) * (0.75 ** max(0, age - 1))
        return min(4.0, total)

    def _exhausted(self, proposal: Proposal) -> bool:
        """[ru] Правило исчерпано: то же самое предложение провалилось столько
             раз подряд, что штраф уже не помогает, и бот топчется на месте.
             Заблокировано только это правило (по его идентификатору), а не само
             действие, поэтому другое правило тем же действием воспользуется.
             Бегство от угрозы не отстраняется никогда: когда угроза в поле
             зрения, заменять её «просто поиском» значит отправить тело прямо к
             хищнику, и бот платит за это жизнью.
        [en] The rule is exhausted: this very proposal failed so many times in a
             row that the penalty no longer helps and the body stamps on the spot.
             Only this rule is blocked (by its own identifier), not the action, so
             another rule may still use the same action. Fleeing from a threat is
             never set aside: while the threat is in sight, replacing it with
             "plain searching" sends the body straight at the predator, and the
             body pays for that with its life."""
        if proposal.action.kind in self._FLEE_KINDS:
            return False
        limit = int(self.config.failure_limit)
        if limit <= 0 or not self.recent_failures:
            return False
        window = max(1, int(self.config.failure_window))
        for key in (proposal.rule_id, proposal.skill_id):
            if not key:
                continue
            record = self.recent_failures.get(str(key))
            if record is None:
                continue
            age = self.step_count - int(record["step"])
            if age > window:
                continue
            if int(record["count"]) >= limit:
                return True
        return False

    def decide(self, perception: Perception, bot: Any = None) -> Decision:
        self.last_perception = perception
        self.step_count += 1

        proposals = self._collect_proposals(perception)
        proposals = self._modulate(proposals, perception)

        thinking_proposal = self._think(perception, proposals)
        if thinking_proposal is not None:
            proposals.append(thinking_proposal)

        # [ru] Сознание: диспетчер 6 блоков строит план, затем Mind исполняет его
        #      пошагово (блок 6 — через Executor в Bot.step). Смена ситуации или
        #      неудача шага запускают перепланировку с блока 1.
        # [en] Consciousness: the 6-block dispatcher builds a plan; Mind then runs
        #      it step by step (block 6 via the Executor in Bot.step). A situation
        #      change or a failed step triggers replanning from block 1.
        if self.config.dispatcher_enabled:
            plan_proposal = self._plan_proposal(perception, proposals)
            if plan_proposal is not None:
                proposals.append(plan_proposal)

        # [ru] В укрытии тело недосягаемо: хищник и огонь не причиняют вреда,
        #      поэтому бегства внутри не бывает — каждый такой шаг только
        #      выталкивает тело на открытое место и тратит время. Внутри
        #      остаются поиск, подход, еда и вход в укрытие, так что прятаться
        #      надолго тело не принуждается.
        # [en] Inside a shelter the body is out of reach: neither the predator nor
        #      the fire harms it, so fleeing indoors makes no sense — every such
        #      step only pushes the body onto open ground and wastes time.
        #      Searching, approaching, eating and entering a shelter stay
        #      available, so the body is not forced to camp.
        if perception.signal("in_shelter", 0.0) > 0.0:
            indoors = [
                proposal for proposal in proposals
                if proposal.action.kind not in self._FLEE_KINDS
            ]
            if indoors:
                proposals = indoors

        consciousness = self._consciousness()
        if consciousness is not None and hasattr(consciousness, "filter"):
            proposals = consciousness.filter(proposals, perception, self)
        proposals = proposals[: max(1, self.config.max_proposals)]
        # [ru] Штраф за недавние неудачи правила: «спрятаться» в перекрытое
        #      укрытие не может вечно перебивать другие решения.
        # [en] Penalty for a rule's recent failures: "hide" into a blocked
        #      shelter cannot outvote the other decisions forever.
        proposals = [
            proposal.copy_with(penalty=self._failure_penalty(proposal))
            for proposal in proposals
        ]
        # [ru] Выключатели опасных действий: запрещённые виды действий не проходят
        #      дальше независимо от приоритета источника.
        # [en] Dangerous-action switches: forbidden kinds never pass further,
        #      regardless of the source priority.
        if self.forbidden_kinds:
            proposals = [p for p in proposals if p.action.kind not in self.forbidden_kinds]
        # [ru] Правило, которое шаг за шагом не исполняется, отстраняется на
        #      время окна: бот не должен топтаться на месте ради действия,
        #      которое тело физически не может выполнить. Если осталось ничего
        #      — оставляем всё, решение должно быть.
        # [en] A rule that fails step after step is set aside for the window:
        #      the body must not stamp on the spot for an action it physically
        #      cannot carry out. If nothing would remain, everything stays —
        #      a decision has to exist.
        usable = [proposal for proposal in proposals if not self._exhausted(proposal)]
        if usable:
            proposals = usable
        proposals.sort(key=lambda proposal: proposal.score(), reverse=True)
        self.last_proposals = proposals

        if not proposals:
            decision = Decision(
                action=Action("wait"),
                reason="no_proposal",
                alternatives=[],
            )
            self.last_decision = decision
            return decision

        threat = perception.signal("threat", 0.0)
        safety = [
            proposal for proposal in proposals
            # [ru] «Спрятаться» — тоже спасение: когда угроза рядом, нельзя
            #      отбрасывать уход в укрытие как «несанкционированное» действие.
            # [en] "Hide" is safety too: when a threat is near, leaving for a
            #      shelter must not be discarded by the safety filter.
            if (proposal.action.kind in self._FLEE_KINDS or proposal.action.kind == "hide")
            and proposal.priority >= self.config.safety_priority
            and threat > 0.0
        ]
        candidates = safety or proposals

        authorized: List[Proposal] = []
        for proposal in candidates:
            if consciousness is not None and hasattr(consciousness, "allows"):
                if not consciousness.allows(proposal, perception, self):
                    continue
            authorized.append(proposal)

        if not authorized and self.config.thinking_on_veto:
            forced = self._think(perception, [], force=True)
            if forced is not None:
                allowed = True
                if consciousness is not None and hasattr(consciousness, "allows"):
                    allowed = consciousness.allows(forced, perception, self)
                if allowed:
                    authorized = [forced]
                    proposals.append(forced)

        if not authorized:
            vetoed = bool(self.last_proposals)
            decision = Decision(
                action=Action("wait"),
                reason="vetoed_or_no_authorized_proposal",
                vetoed=vetoed,
                alternatives=proposals,
            )
            self.last_decision = decision
            return decision

        best = authorized[0]
        decision = Decision(
            action=best.action,
            source_level=best.level,
            skill_id=best.skill_id,
            rule_id=best.rule_id,
            reason="best_authorized_score",
            score=best.score(),
            alternatives=[p for p in authorized[1:]],
        )
        if consciousness is not None and hasattr(consciousness, "authorize"):
            if not consciousness.authorize(decision, perception, self):
                decision.vetoed = True
                decision.reason = "consciousness_veto"
                decision.action = Action("wait")
        self.last_decision = decision
        return decision

    # ----------------------------------------------------------------- observe
    def observe(
        self,
        result,
        *,
        scenario: Optional[str] = None,
        step: Optional[int] = None,
        bot_id: Optional[str] = None,
    ) -> None:
        self.outcomes.append(result, scenario=scenario, step=step, bot_id=bot_id)
        self.memory.append({
            "step": step,
            "action": result.action.kind,
            "success": result.success,
            "reward": result.reward,
            "effects": dict(result.effects),
        })
        # [ru] Неудача действия запоминается: то же правило в следующем шаге
        #      получит штраф, пока не откроется другой путь. Мёртвое тело и
        #      вынужденное ожидание правилами не считаются.
        # [en] A failed action is remembered: the same rule is penalized on the
        #      next step until another way opens. A dead body and a forced wait
        #      are not rule failures.
        if result.reason != "bot_dead" and result.action.kind != "wait":
            if result.success:
                self._note_success(result)
            else:
                self._note_failure(result)
        for skill in self.skills.values():
            if result.skill_id is None or result.skill_id == skill.skill_id or skill.observes_all:
                try:
                    skill.record_outcome(result)
                except Exception as exc:  # pragma: no cover - defensive
                    skill.last_error = f"{type(exc).__name__}: {exc}"
        # [ru] Сознание: продвинуть активный план и записать опыт/доверие.
        # [en] Consciousness: advance the active plan and record experience/trust.
        self._advance_plan(result)
        self._record_experience(result)

    def reset_runtime(self, *, full: bool = False) -> None:
        self.last_proposals = []
        self.last_decision = None
        self.last_perception = None
        self.step_count = 0
        self.recent_failures.clear()
        self.active_plan = None
        self.plan_index = 0
        self._plan_start_perception = None
        self.last_deliberation = None
        for skill in self.skills.values():
            skill.reset()
        if full:
            self.memory.clear()
            self.outcomes.clear()

    def summary(self) -> Dict[str, Any]:
        return {
            "step_count": self.step_count,
            "skills": {
                skill.skill_id: {
                    "kind": skill.kind,
                    "enabled": skill.enabled,
                    "success_rate": round(skill.success_rate(), 4),
                    "stats": dict(skill.stats),
                    "last_error": skill.last_error,
                }
                for skill in self.skills.values()
            },
            "last_decision": self.last_decision.to_dict() if self.last_decision else None,
            "outcomes": self.outcomes.stats(),
            "awareness": self.awareness.summary(),
        }
