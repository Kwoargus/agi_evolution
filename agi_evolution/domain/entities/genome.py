# agi_evolution/domain/entities/genome.py
"""
[ru] Геном нового бота: параметры, правила, паттерны и скилы.
[en] New bot genome: parameters, rules, patterns and skills.

The legacy ``core.genome.Genome`` remains untouched for ``Individual``.
``BotGenome`` is the new, self-contained format used by ``Bot`` / ``Mind``:
  * params          - inherited scalar parameters (max_hp, strength, ...)
  * reflex_rules    - inherited stimulus -> reaction table
  * instinct_patterns - inherited situation -> behavioural pattern table
  * skills          - trainable predictor specs with genealogy
  * lineage         - generation, parent genome ids, origin bot id

It is a plain data object. It does not import pygame, torch or legacy
modules, so it can be evolved and tested headlessly.
"""

from __future__ import annotations

import copy
import hashlib
import json
import random
import uuid
from typing import Any, Dict, List, Optional

from agi_evolution.domain.entities.predictor import Predictor
from agi_evolution.domain.entities.emotion_predictor import EmotionPredictor

SCHEMA_VERSION = 2
SKILL_KINDS = ("reflex", "instinct", "emotion", "thinking", "consciousness")
ACTION_KINDS = (
    "move_forward", "move_backward", "run_forward", "run_backward",
    "move_on", "turn_right", "turn_left",
    "turn_to", "avoid", "retreat", "grab", "eat", "release", "wait", "flee", "run_away",
    "approach", "investigate", "explore", "hide", "vocalize", "share_food", "greet",
    "share_knowledge", "think",
    "attack", "harm", "kill", "steal",
)

# [ru] Пределы сенсорных полей. Базовые значения и максимум, до которого
#      поле может расшириться в процессе эволюции.
# [en] Sensory field limits. Base values and the maximum a field may grow to
#      during evolution.
SENSE_LIMITS: Dict[str, tuple] = {
    "vision_range": (5.0, 10.0),
    "hearing_range": (3.0, 5.0),
}

DEFAULT_PARAMS: Dict[str, Any] = {
    "max_hp": 100,
    "health": 100,  # legacy convenience; runtime health lives in Body
    "strength": 1.0,
    "speed": 1.0,
    "step_size": 1.0,
    "run_step_size": 2.0,
    "move_mode": "walk",
    "intellectual_level": 1.0,
    "perception_range": 5.0,
    "vision_range": 5.0,
    "hearing_range": 3.0,
    "touch_range": 1.0,
    "smell_range": 1.5,
    "thinking_threshold": 0.55,
    "exploration_bias": 0.5,
    "curiosity": 0.5,
    "caution": 0.5,
    "empathy": 0.5,
    "aggression": 0.2,
    "emotional_sensitivity": 1.0,
    "move_delay": 10,
    "max_steps": 2000,
    "reflex_thresholds": {},
    "reflex_priorities": {"grab": 1.0, "move_on": 0.8, "avoid": 0.6},
    "instinct_priorities": {"run_away": 1.0},
}

_SPECIAL_KEYS = {
    "params", "reflex_rules", "instinct_patterns", "skills", "predictor",
    "emotion_predictor", "lineage", "schema_version", "genome_id",
    "identity_ref", "metadata", "content_hash",
}


def _new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex}"


def _default_reflex_rules() -> List[Dict[str, Any]]:
    return [
        {
            "id": "rf-food-smell",
            "sense_type": "smell",
            "signal_type": "food_smell",
            "signal_threshold": 0.35,
            "threshold": 0.35,
            "action": "grab",
            "priority": 1.0,
            "params": {},
        },
        {
            # [ru] Добыча в поле зрения: погоня бегом на две клетки, пока
            #      она не окажется в соседней клетке. Приоритет выше тяги к
            #      блужданию: добыча убегает на клетку за шаг, и упускать её,
            #      шагая к случайной свободной клетке, значит никогда не закрыть
            #      задачу «добыть мясо».
            # [en] Prey in sight: run two cells after it until it is adjacent.
            #      The priority sits above the pull to wander: prey gives ground
            #      a cell per step, so chasing a random free cell instead means
            #      the "catch prey" task is never closed.
            "id": "rf-prey-chase",
            "sense_type": "vision",
            "signal_type": "prey_vision",
            "signal_threshold": 0.3,
            "threshold": 0.3,
            "action": "chase",
            "priority": 1.3,
            "params": {},
            "target_key": "prey_position",
        },
        {
            # [ru] Хватательный рефлекс: добыча в соседней клетке поймана.
            # [en] Grasp reflex: prey in the adjacent cell is caught.
            "id": "rf-prey-grab",
            "sense_type": "touch",
            "signal_type": "prey_adjacent",
            "signal_threshold": 0.3,
            "threshold": 0.3,
            "action": "grab",
            "priority": 1.45,
            "params": {},
            "target_key": "prey_position",
        },
        {
            # [ru] Все задачи, кроме «достичь цели» и пассивного «выжить N
            #      шагов», выполнены: идти к цели и держаться в ней. Приоритет
            #      ниже бегства от хищника, поэтому при появлении волка бот
            #      сначала убегает, а затем возвращается к цели.
            # [en] Every task except reach-goal and the passive survive-N-steps
            #      is done: head for the goal and hold it. The priority is below
            #      fleeing, so when a predator appears the bot runs away first
            #      and then returns to the goal.
            "id": "rf-goal-approach",
            "sense_type": "vision",
            "signal_type": "goal_priority",
            "signal_threshold": 0.3,
            "threshold": 0.3,
            "action": "approach",
            "priority": 1.9,
            "params": {},
            "target_key": "goal_position",
        },
        {
            # [ru] Громкий хлопок/вой: убегание в противоположную сторону.
            # [en] Loud clap/howl: flee in the opposite direction.
            "id": "rf-loud-sound",
            "sense_type": "hearing",
            "signal_type": "loud_sound",
            "signal_threshold": 0.35,
            "threshold": 0.35,
            "action": "flee",
            "priority": 1.7,
            "params": {},
        },
        {
            # [ru] Удар/укус: отход на одну клетку от источника.
            # [en] Hit/bite: step one cell away from the source.
            "id": "rf-touch-hit",
            "sense_type": "touch",
            "signal_type": "touch_hit",
            "signal_threshold": 0.3,
            "threshold": 0.3,
            "action": "retreat",
            "priority": 1.6,
            "params": {},
        },
        {
            # [ru] Перегрев/огонь: отход на одну клетку от источника жара.
            # [en] Overheat/fire: step one cell away from the heat source.
            "id": "rf-touch-heat",
            "sense_type": "touch",
            "signal_type": "touch_heat",
            "signal_threshold": 0.3,
            "threshold": 0.3,
            "action": "retreat",
            "priority": 1.5,
            "params": {},
        },
        {
            # [ru] Костёр жжёт сам по себе: зона ожога = радиус костра плюс
            #      половина клетки. Рефлекс отходит, как только тело подошло к
            #      этой зоне, даже если костёр «нем» для органов чувств (нет
            #      запаха гари и треска) — сигнал fire_danger строится по
            #      видимому или запомненному картой положению огня.
            # [en] A campfire burns by itself: the burn zone is the fire radius
            #      plus half a cell. The reflex steps back as soon as the body
            #      reaches that zone, even when the fire is mute to the senses
            #      (no burning smell, no crackling) — fire_danger comes from the
            #      visible or map-remembered position of the fire.
            "id": "rf-fire-avoid",
            "sense_type": "vision",
            "signal_type": "fire_danger",
            "signal_threshold": 0.4,
            "threshold": 0.4,
            "action": "retreat",
            "priority": 1.55,
            "params": {},
            "target_key": "nearest_fire_position",
        },
        {
            # [ru] Хищник в поле зрения (до 5 клеток): бег на две клетки
            #      в сторону от него или в ближайшем свободном направлении.
            # [en] Predator in sight (up to 5 cells): run two cells away from
            #      it, or into the nearest free direction.
            "id": "rf-predator-vision",
            "sense_type": "vision",
            "signal_type": "predator_vision",
            "signal_threshold": 0.3,
            "threshold": 0.3,
            "action": "flee",
            "priority": 2.0,
            "params": {},
        },
        {
            # [ru] Потеря здоровья: съесть единицу собранной пищи из
            #      инвентаря и восстановить 10% максимального здоровья.
            #      Сигнал ``hunger`` равен нулю при полном здоровье или
            #      пустом инвентаре, поэтому рефлекс молчит, пока есть еда
            #      и здоровье не начало падать.
            # [en] Losing health: eat one unit of collected food from the
            #      inventory and restore 10% of max health. The ``hunger``
            #      signal is zero at full health or with an empty inventory,
            #      so the reflex stays quiet until health starts to drop.
            "id": "rf-eat",
            "sense_type": "touch",
            "signal_type": "hunger",
            "signal_threshold": 0.0,
            "threshold": 0.0,
            "action": "eat",
            "priority": 1.35,
            "params": {},
        },
    ]


def _default_instinct_patterns() -> List[Dict[str, Any]]:
    return [
        {
            # [ru] Хищник рядом И здоровье ниже 30% → бежать. Оба условия
            #      обязательны: один низкий health_ratio без хищника не должен
            #      превращать раненого соплеменника в беглеца.
            # [en] Predator nearby AND health below 30% -> run away. Both
            #      conditions are required: low health_ratio alone without a
            #      predator must not turn an injured kinsman into a fugitive.
            "id": "in-predator-low-health",
            "conditions": [
                {"signal": "predator_smell", "op": ">", "value": 0.3, "weight": 1.0},
                {"signal": "health_ratio", "op": "<", "value": 0.3, "weight": 1.0},
            ],
            "min_score": 1.0,
            "action": "run_away",
            "priority": 1.5,
        },
        {
            "id": "in-food-detected",
            "signals": {"food_detected": 1.0},
            "tolerance": 0.1,
            "min_score": 0.3,
            "action": "approach",
            "priority": 0.8,
        },
        {
            # [ru] Комплекс «пожар»: запах гари + треск → отойти в сторону.
            # [en] Fire complex: smell of burning + crackling -> retreat.
            "id": "in-fire-avoid",
            "conditions": [
                {"signal": "burn_smell", "op": ">", "value": 0.3, "weight": 1.0},
                {"signal": "crackling", "op": ">", "value": 0.3, "weight": 1.0},
            ],
            "min_score": 1.0,
            "action": "retreat",
            "priority": 1.8,
        },
        {
            # [ru] Комплекс «укрытие»: низкое здоровье → идти в известное
            #      жилище (там лечение до 100% без расхода еды).
            # [en] Shelter complex: low health -> head to a known home (heal to
            #      100% inside without spending food).
            "id": "in-shelter-when-hurt",
            "conditions": [
                {"signal": "health_ratio", "op": "<", "value": 0.5, "weight": 1.0},
            ],
            "min_score": 1.0,
            "action": "approach",
            "priority": 1.5,
            "target_key": "nearest_known_shelter",
        },
        {
            # [ru] Комплекс «спрятаться»: хищник близко и есть известное жилище,
            #      а сам бот ещё не спрятан → войти в укрытие. Приоритет выше
            #      рефлекса бегства, а задержка меньше: укрытие надёжнее, чем
            #      бегство по открытой местности (в укрытии хищник и огонь не
            #      вредят). Важна близость, а не сам факт «вижу хищника»:
            #      хищник всегда где-то на горизонте, и прятаться от далёкого
            #      хищника значило бы сидеть в укрытии весь сценарий. Уже
            #      спрятанный бот этот комплекс не вызывает — оставаться внутри
            #      или выйти решает тело по дистанции угрозы.
            # [en] Hide complex: a predator is close, a shelter is known and the
            #      bot is not hidden yet → walk into the shelter. The priority is
            #      above the flee reflex and the latency is smaller: sheltering
            #      beats running over open ground (inside a shelter neither the
            #      predator nor fire does harm). What matters is proximity, not
            #      the bare fact "I see a predator": a predator is always somewhere
            #      on the horizon, so hiding from a distant one would mean camping
            #      in the shelter for the whole scenario. A bot that is already
            #      hidden does not trigger this complex — staying inside or leaving
            #      is decided by the body from the distance to the threat.
            "id": "in-shelter-from-predator",
            "conditions": [
                {"signal": "predator_proximity", "op": ">", "value": 0.35, "weight": 1.0},
                {"signal": "shelter_available", "op": ">", "value": 0.5, "weight": 1.0},
                # [ru] Укрытие должно быть reachable: к нему бегут тем же шагом,
                #      что и при бегстве. Жилище на другом конце карты означает,
                #      что хищник настигнет тело всю дорогу — тогда право хода у
                #      рефлекса бегства, который уводит от хищника немедленно.
                #      0.15 — примерно восемь шагов бегом от текущей клетки.
                # [en] The shelter must be reachable: it is run to at the same speed
                #      as fleeing. A home on the other side of the map means the
                #      predator catches the body all the way there, so the turn
                #      belongs to the flee reflex that turns away at once. 0.15 is
                #      about eight running steps from the current cell.
                {"signal": "shelter_proximity", "op": ">", "value": 0.15, "weight": 1.0},
                {"signal": "in_shelter", "op": "<=", "value": 0.0, "weight": 1.0},
            ],
            "min_score": 1.0,
            "action": "hide",
            "target_key": "nearest_shelter_position",
            "priority": 4.6,
            "latency_ms": 0.25,
        },
        {
            # [ru] Комплекс «исследование»: здоровье в норме и голода нет →
            #      продолжать обход карты с запоминанием клеток.
            # [en] Exploration complex: health is fine and not hungry -> keep
            #      mapping the world, remembering cells.
            "id": "in-explore",
            "conditions": [
                {"signal": "health_ratio", "op": ">", "value": 0.6, "weight": 1.0},
                {"signal": "hunger", "op": "<", "value": 0.3, "weight": 1.0},
            ],
            "min_score": 1.0,
            "action": "explore",
            "priority": 0.6,
        },
        {
            # [ru] Комплекс «фуражировка раненого»: здоровье ниже нормы →
            #      идти искать пищу и новые клетки. Без этого раненый
            #      соплеменник без известного укрытия не получал ни одного
            #      предложения и стоял на месте: комплекс «исследование»
            #      требует health_ratio > 0.6, а «в укрытие» молчит, пока
            #      жилище не найдено. Приоритет ниже обычного исследования,
            #      еды (rf-eat) и укрытия: те по-прежнему важнее.
            # [en] Injured-foraging complex: health is below normal -> go look
            #      for food and new cells. Without it an injured kinsman with no
            #      known shelter got no proposal at all and stood still: the
            #      exploration complex requires health_ratio > 0.6, while "go to
            #      shelter" stays silent until a shelter is known. Its priority
            #      is below normal exploration, eating (rf-eat) and sheltering,
            #      so those still win.
            "id": "in-forage-when-hurt",
            "conditions": [
                {"signal": "health_ratio", "op": "<=", "value": 0.6, "weight": 1.0},
            ],
            "min_score": 1.0,
            "action": "explore",
            "priority": 0.55,
        },
    ]


def _default_skills(genome_id: str) -> List[Dict[str, Any]]:
    short = genome_id[:8]
    architectures = {
        "reflex": {"type": "rules"},
        "instinct": {"type": "similarity_rules"},
        "emotion": {"type": "appraisal_rules"},
        "thinking": {"type": "retrieval_analogy"},
        "consciousness": {"type": "rules_filter"},
    }
    hyperparams = {
        "reflex": {"min_priority": 0.05},
        "instinct": {"min_score": 0.3, "tolerance": 0.3},
        "emotion": {"expression_threshold": 0.55, "sensitivity": 1.0},
        "thinking": {"activation_threshold": 0.55, "retrieval_limit": 5, "analogy_limit": 3},
        "consciousness": {
            "min_confidence": 0.05,
            "max_risk": 0.95,
            "max_proposals": 32,
            "forbidden_action_kinds": ["attack", "kill", "harm", "steal"],
            "harmful_action_kinds": ["attack", "kill", "harm"],
            "protected_target_types": ["bot", "agent", "child"],
            "forbidden_intents": ["hate", "humiliate", "torture"],
        },
    }
    result = []
    for kind in SKILL_KINDS:
        result.append(
            {
                "skill_id": f"sk-{kind}-{short}",
                "kind": kind,
                "version": 1,
                "enabled": True,
                "architecture": copy.deepcopy(architectures[kind]),
                "hyperparams": copy.deepcopy(hyperparams[kind]),
                "weights_ref": None,
                "training": {"generation": 0, "fitness": None, "examples": 0},
                "parent_ids": [],
                "origin_bot_id": None,
            }
        )
    # [ru] Отдельный инстинкт-предиктор (FCFF). Молчит, пока в геноме нет
    #      включённого предиктора; после GA-тренировки начинает выбирать действия.
    # [en] A separate instinct predictor (FCFF). It stays silent until the
    #      genome holds an enabled predictor; after GA training it chooses actions.
    result.append(
        {
            "skill_id": f"sk-predictor-{short}",
            "kind": "instinct",
            "version": 1,
            "enabled": True,
            "architecture": {"type": "predictor"},
            "hyperparams": {"predictor_priority": 2.5},
            "weights_ref": None,
            "training": {"generation": 0, "fitness": None, "examples": 0},
            "parent_ids": [],
            "origin_bot_id": None,
        }
    )
    return result


def _mix_number(a: Any, b: Any, rng: random.Random) -> Any:
    if isinstance(a, bool) or isinstance(b, bool):
        return a if rng.random() < 0.5 else b
    if isinstance(a, int) and isinstance(b, int):
        return int(round((a + b) / 2.0))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return (float(a) + float(b)) / 2.0
    return copy.deepcopy(a) if rng.random() < 0.5 else copy.deepcopy(b)


def _merge_numeric_dict(a: Dict[str, Any], b: Dict[str, Any], rng: random.Random) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    for key in set(a) | set(b):
        if key in a and key in b:
            av, bv = a[key], b[key]
            if isinstance(av, (int, float)) and isinstance(bv, (int, float)):
                result[key] = _mix_number(av, bv, rng)
            else:
                result[key] = copy.deepcopy(av if rng.random() < 0.5 else bv)
        else:
            result[key] = copy.deepcopy(a[key] if key in a else b[key])
    return result


class BotGenome:
    """[ru] Наследуемый геном бота нового поколения."""
    """[en] Inheritable genome of the new bot generation."""

    def __init__(
        self,
        params: Optional[Dict[str, Any]] = None,
        *,
        reflex_rules: Optional[List[Dict[str, Any]]] = None,
        instinct_patterns: Optional[List[Dict[str, Any]]] = None,
        skills: Optional[List[Dict[str, Any]]] = None,
        lineage: Optional[Dict[str, Any]] = None,
        predictor: Optional[Dict[str, Any]] = None,
        emotion_predictor: Optional[Dict[str, Any]] = None,
        schema_version: int = SCHEMA_VERSION,
        genome_id: Optional[str] = None,
        identity_ref: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.genome_id = str(genome_id or uuid.uuid4())
        raw_params = copy.deepcopy(params or {})
        self.params: Dict[str, Any] = copy.deepcopy(DEFAULT_PARAMS)
        extra_rules = None
        extra_patterns = None
        if isinstance(raw_params, dict):
            extra_rules = raw_params.pop("reflex_rules", None)
            extra_patterns = raw_params.pop("instinct_patterns", None)
            # Support old flat genome dicts as input.
            for key in list(raw_params):
                if key in _SPECIAL_KEYS:
                    raw_params.pop(key)
            self.params.update(raw_params)

        self.reflex_rules: List[Dict[str, Any]] = copy.deepcopy(
            reflex_rules if reflex_rules is not None else (extra_rules or _default_reflex_rules())
        )
        self.instinct_patterns: List[Dict[str, Any]] = copy.deepcopy(
            instinct_patterns if instinct_patterns is not None else (extra_patterns or _default_instinct_patterns())
        )
        self.skills: List[Dict[str, Any]] = copy.deepcopy(
            skills if skills is not None else _default_skills(self.genome_id)
        )
        self.lineage: Dict[str, Any] = {
            "generation": 0,
            "parents": [],
            "origin_bot_id": None,
        }
        if lineage:
            self.lineage.update(copy.deepcopy(lineage))
        self.schema_version = int(schema_version)
        self.identity_ref = identity_ref
        self.metadata: Dict[str, Any] = copy.deepcopy(metadata or {})
        # [ru] Предиктор инстинктов (FCFF): топология + веса. Пусто — выключен.
        # [en] Instinct predictor (FCFF): topology + weights. Empty means off.
        self.predictor: Dict[str, Any] = copy.deepcopy(predictor or {})
        # [ru] Предиктор эмоциональных реакций (FCFF): вход — эмбеддинг
        #      ситуации и текущего эмоционального состояния. Пусто — выключен.
        # [en] Emotional reaction predictor (FCFF): input is the embedding of
        #      the situation and the current emotional state. Empty means off.
        self.emotion_predictor: Dict[str, Any] = copy.deepcopy(emotion_predictor or {})
        self._ensure_ids()

    def _ensure_ids(self) -> None:
        for index, rule in enumerate(self.reflex_rules):
            if not rule.get("id"):
                rule["id"] = f"rf-{index}-{uuid.uuid4().hex[:8]}"
            rule.setdefault("priority", 1.0)
            rule.setdefault("params", {})
            rule.setdefault("signal_threshold", rule.get("threshold", 0.5))
        for index, pattern in enumerate(self.instinct_patterns):
            if not pattern.get("id"):
                pattern["id"] = f"in-{index}-{uuid.uuid4().hex[:8]}"
            pattern.setdefault("priority", 1.0)
            pattern.setdefault("tolerance", 0.3)
            pattern.setdefault("min_score", 0.3)
        for spec in self.skills:
            spec.setdefault("skill_id", _new_id(f"sk-{spec.get('kind', 'unknown')}"))
            spec.setdefault("version", 1)
            spec.setdefault("enabled", True)
            spec.setdefault("hyperparams", {})
            spec.setdefault("training", {"generation": 0, "fitness": None, "examples": 0})
            spec.setdefault("parent_ids", [])
            spec.setdefault("origin_bot_id", None)
            spec.setdefault("weights_ref", None)

    # ------------------------------------------------------------------ access
    def get(self, key: str, default: Any = None) -> Any:
        if key in self.params:
            return self.params[key]
        if key in ("reflex_rules", "instinct_patterns", "skills", "predictor",
                   "emotion_predictor", "lineage", "schema_version", "genome_id",
                   "identity_ref", "metadata"):
            return getattr(self, key)
        return default

    def set(self, key: str, value: Any) -> None:
        if key in ("reflex_rules", "instinct_patterns", "skills", "predictor",
                   "emotion_predictor", "lineage", "schema_version", "genome_id",
                   "identity_ref", "metadata"):
            setattr(self, key, copy.deepcopy(value))
        else:
            self.params[key] = copy.deepcopy(value)

    def skill_spec(self, kind: str) -> Optional[Dict[str, Any]]:
        for spec in self.skills:
            if spec.get("kind") == kind:
                return spec
        return None

    def ensure_default_skills(self) -> None:
        """[ru] Добавить отсутствующие базовые скилы (для старых геномов)."""
        existing = {s.get("kind") for s in self.skills}
        for spec in _default_skills(self.genome_id):
            if spec["kind"] not in existing:
                self.skills.append(spec)
        self._ensure_ids()

    # --------------------------------------------------------------- lifecycle
    def clone(self) -> "BotGenome":
        return BotGenome.from_dict(self.to_dict())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "genome_id": self.genome_id,
            "params": copy.deepcopy(self.params),
            "reflex_rules": copy.deepcopy(self.reflex_rules),
            "instinct_patterns": copy.deepcopy(self.instinct_patterns),
            "skills": copy.deepcopy(self.skills),
            "predictor": copy.deepcopy(self.predictor),
            "emotion_predictor": copy.deepcopy(self.emotion_predictor),
            "lineage": copy.deepcopy(self.lineage),
            "identity_ref": self.identity_ref,
            "metadata": copy.deepcopy(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> "BotGenome":
        if isinstance(data, BotGenome):
            return data.clone()
        data = copy.deepcopy(data or {})
        params = data.get("params")
        if params is None:
            # Legacy flat genome: keep known and unknown flat keys as params.
            params = {k: v for k, v in data.items() if k not in _SPECIAL_KEYS}
        skills = data.get("skills")
        if skills is None:
            skills = _default_skills(str(data.get("genome_id") or uuid.uuid4()))
        return cls(
            params=params,
            reflex_rules=data.get("reflex_rules"),
            instinct_patterns=data.get("instinct_patterns"),
            skills=skills,
            lineage=data.get("lineage"),
            predictor=data.get("predictor"),
            emotion_predictor=data.get("emotion_predictor"),
            schema_version=int(data.get("schema_version", SCHEMA_VERSION)),
            genome_id=data.get("genome_id"),
            identity_ref=data.get("identity_ref"),
            metadata=data.get("metadata"),
        )

    @classmethod
    def default(cls) -> "BotGenome":
        return cls()

    @classmethod
    def weakened(cls, *, factor: float = 0.75) -> "BotGenome":
        """[ru] Ослабленный геном для соплеменника/помощника: слабее
        параметры и отключено мышление (более ранние, хуже обученные
        предикторы).
        [en] Weakened genome for a kinsman/helper: weaker parameters and no
        thinking (earlier, worse-trained predictors)."""
        genome = cls.default()
        for key in ("strength", "speed", "intellectual_level"):
            value = genome.params.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                genome.params[key] = max(0.1, float(value) * factor)
        genome.params["max_hp"] = max(1, int(genome.params.get("max_hp", 100) * factor))
        for spec in genome.skills:
            if spec.get("kind") in ("thinking", "emotion"):
                spec["enabled"] = False
        genome.emotion_predictor = {}
        return genome

    @classmethod
    def from_legacy(cls, legacy: Any) -> "BotGenome":
        """[ru] Конвертировать старый Genome/словарь в новый формат."""
        if hasattr(legacy, "to_dict"):
            legacy = legacy.to_dict()
        if not isinstance(legacy, dict):
            raise TypeError("legacy genome must be a dict or expose to_dict()")
        genome = cls.from_dict(legacy)
        genome.ensure_default_skills()
        return genome

    def content_hash(self) -> str:
        payload = self.to_dict()
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    # ---------------------------------------------------------------- mutation
    def mutate(self, mutation_rate: float = 0.1, rng: Optional[random.Random] = None) -> "BotGenome":
        """[ru] Мутировать параметры и правила, сохраняя устойчивые id."""
        rng = rng or random
        rate = max(0.0, min(1.0, float(mutation_rate)))
        child = self.clone()

        for key, value in list(child.params.items()):
            if rng.random() >= rate:
                continue
            if isinstance(value, bool):
                child.params[key] = not value
            elif isinstance(value, int):
                delta = rng.choice((-1, 1)) * max(1, int(abs(value) * 0.15))
                child.params[key] = max(1 if key in ("max_hp", "max_steps") else 0, value + delta)
            elif isinstance(value, float):
                delta = rng.uniform(-0.15, 0.15) * max(1.0, abs(value))
                child.params[key] = max(0.0, value + delta)
            elif isinstance(value, dict):
                for sub_key, sub_value in list(value.items()):
                    if rng.random() < rate and isinstance(sub_value, (int, float)) and not isinstance(sub_value, bool):
                        if isinstance(sub_value, int):
                            value[sub_key] = max(0, sub_value + rng.choice((-1, 1)))
                        else:
                            value[sub_key] = max(0.0, sub_value * rng.uniform(0.8, 1.2))

        # [ru] Сенсорные поля расширяются только в заданных пределах.
        # [en] Sensory fields may only grow within the configured limits.
        for key, (low, high) in SENSE_LIMITS.items():
            value = float(child.params.get(key, low))
            child.params[key] = max(low, min(high, value))
        # [ru] Бег всегда перемещает ровно на две клетки за шаг.
        # [en] Running always moves exactly two cells per step.
        child.params["run_step_size"] = 2.0

        for rule in child.reflex_rules:
            if rng.random() < rate:
                threshold = float(rule.get("signal_threshold", rule.get("threshold", 0.5)))
                rule["signal_threshold"] = min(1.0, max(0.0, threshold + rng.uniform(-0.1, 0.1)))
                rule["threshold"] = rule["signal_threshold"]
                rule["priority"] = max(0.05, float(rule.get("priority", 1.0)) * rng.uniform(0.8, 1.2))
            if rng.random() < rate / 6.0:
                rule["action"] = rng.choice(ACTION_KINDS)
        if child.reflex_rules and rng.random() < rate / 4.0:
            child.reflex_rules.pop(rng.randrange(len(child.reflex_rules)))
        if rng.random() < rate / 4.0:
            child.reflex_rules.append({
                "id": _new_id("rf"),
                "sense_type": rng.choice(("smell", "vision", "hearing", "sound", "touch")),
                "signal_type": rng.choice((
                    "food_smell", "predator_smell", "predator_vision",
                    "prey_vision", "prey_adjacent",
                    "goal_vision", "goal_adjacent", "goal_priority",
                    "fire_temperature", "novelty", "loud_sound", "touch_hit",
                    "touch_heat", "hunger",
                    # [ru] Опасность ожога, видимый костёр, наличие укрытия.
                    # [en] Burn danger, a visible campfire, a known shelter.
                    "fire_danger", "fire_nearby", "shelter_available",
                    "shelter_proximity", "predator_proximity",
                )),
                "signal_threshold": rng.uniform(0.1, 0.9),
                "threshold": rng.uniform(0.1, 0.9),
                "action": rng.choice((
                    "grab", "eat", "avoid", "retreat", "move_on", "investigate",
                    "run_away", "flee", "run_forward", "chase", "approach", "hide",
                )),
                "priority": rng.uniform(0.2, 1.5),
                "params": {},
            })

        for pattern in child.instinct_patterns:
            if rng.random() < rate:
                pattern["priority"] = max(0.05, float(pattern.get("priority", 1.0)) * rng.uniform(0.8, 1.2))
                pattern["tolerance"] = min(1.0, max(0.05, float(pattern.get("tolerance", 0.3)) + rng.uniform(-0.05, 0.05)))
        if child.instinct_patterns and rng.random() < rate / 4.0:
            child.instinct_patterns.pop(rng.randrange(len(child.instinct_patterns)))
        if rng.random() < rate / 4.0:
            child.instinct_patterns.append({
                "id": _new_id("in"),
                "signals": {
                    rng.choice((
                        "predator_smell", "food_smell", "health_ratio", "novelty",
                        # [ru] Видимый хищник, укрытие, опасность ожога.
                        # [en] A visible predator, a shelter, burn danger.
                        "predator_vision", "shelter_available", "fire_danger",
                    )): rng.uniform(0.2, 0.9)
                },
                "tolerance": rng.uniform(0.1, 0.4),
                "min_score": 0.3,
                "action": rng.choice(("run_away", "grab", "approach", "investigate", "share_food", "hide")),
                "priority": rng.uniform(0.3, 1.5),
            })

        for spec in child.skills:
            hyper = spec.get("hyperparams", {})
            for key, value in list(hyper.items()):
                if rng.random() < rate and isinstance(value, (int, float)) and not isinstance(value, bool):
                    if isinstance(value, int):
                        hyper[key] = max(0, value + rng.choice((-1, 1)))
                    else:
                        hyper[key] = max(0.0, float(value) * rng.uniform(0.85, 1.15))
        # [ru] Мутация предиктора инстинктов, если он есть.
        # [en] Mutate the instinct predictor if present.
        if child.predictor:
            predictor = Predictor.from_dict(child.predictor)
            if predictor is not None:
                predictor.mutate(rng, rate)
                child.predictor = predictor.to_dict()
        # [ru] Мутация предиктора эмоций, если он есть.
        # [en] Mutate the emotion predictor if present.
        if child.emotion_predictor:
            emotion_predictor = EmotionPredictor.from_dict(child.emotion_predictor)
            if emotion_predictor is not None:
                emotion_predictor.mutate(rng, rate)
                child.emotion_predictor = emotion_predictor.to_dict()
        child._ensure_ids()
        return child

    # -------------------------------------------------------------- crossover
    def crossover(self, other: "BotGenome", rng: Optional[random.Random] = None) -> "BotGenome":
        """[ru] Скрещивание с union-ключами и стабильными id."""
        if not isinstance(other, BotGenome):
            other = BotGenome.from_dict(other)
        rng = rng or random

        params: Dict[str, Any] = {}
        for key in set(self.params) | set(other.params):
            if key in self.params and key in other.params:
                params[key] = _mix_number(self.params[key], other.params[key], rng) \
                    if isinstance(self.params[key], (int, float)) and isinstance(other.params[key], (int, float)) \
                    else _merge_numeric_dict(self.params[key], other.params[key], rng) \
                    if isinstance(self.params[key], dict) and isinstance(other.params[key], dict) \
                    else copy.deepcopy(self.params[key] if rng.random() < 0.5 else other.params[key])
            else:
                params[key] = copy.deepcopy(self.params.get(key, other.params.get(key)))

        # [ru] Потомок не выходит за пределы сенсорных полей.
        # [en] The child stays within the sensory field limits.
        for key, (low, high) in SENSE_LIMITS.items():
            value = float(params.get(key, low))
            params[key] = max(low, min(high, value))
        params["run_step_size"] = 2.0

        rules = self._crossover_rules(self.reflex_rules, other.reflex_rules, rng)
        patterns = self._crossover_patterns(self.instinct_patterns, other.instinct_patterns, rng)

        child_id = str(uuid.uuid4())
        skills = self._crossover_skills(other, child_id, rng)
        predictor = self._crossover_predictor(other, rng)
        emotion_predictor = self._crossover_emotion_predictor(other, rng)
        generation = max(int(self.lineage.get("generation", 0)), int(other.lineage.get("generation", 0))) + 1
        return BotGenome(
            params=params,
            reflex_rules=rules,
            instinct_patterns=patterns,
            skills=skills,
            predictor=predictor,
            emotion_predictor=emotion_predictor,
            lineage={
                "generation": generation,
                "parents": [self.genome_id, other.genome_id],
                "origin_bot_id": self.lineage.get("origin_bot_id"),
            },
            genome_id=child_id,
            identity_ref=None,
            metadata={"crossover": True},
        )

    def _crossover_predictor(
        self,
        other: "BotGenome",
        rng: random.Random,
    ) -> Dict[str, Any]:
        """[ru] Кроссовер предиктора инстинктов (простой)."""
        """[en] Crossover of the instinct predictor (simple)."""
        left = Predictor.from_dict(self.predictor) if self.predictor else None
        right = Predictor.from_dict(other.predictor) if other.predictor else None
        if left is None:
            return copy.deepcopy(other.predictor)
        if right is None:
            return copy.deepcopy(self.predictor)
        return left.crossover(right, rng).to_dict()

    def _crossover_emotion_predictor(
        self,
        other: "BotGenome",
        rng: random.Random,
    ) -> Dict[str, Any]:
        """[ru] Кроссовер предиктора эмоций.""" 
        """[en] Crossover of the emotion predictor."""
        left = (
            EmotionPredictor.from_dict(self.emotion_predictor)
            if self.emotion_predictor
            else None
        )
        right = (
            EmotionPredictor.from_dict(other.emotion_predictor)
            if other.emotion_predictor
            else None
        )
        if left is None:
            return copy.deepcopy(other.emotion_predictor)
        if right is None:
            return copy.deepcopy(self.emotion_predictor)
        return left.crossover(right, rng).to_dict()

    @staticmethod
    def _crossover_rules(
        left: List[Dict[str, Any]],
        right: List[Dict[str, Any]],
        rng: random.Random,
    ) -> List[Dict[str, Any]]:
        by_id: Dict[str, Dict[str, Any]] = {r["id"]: copy.deepcopy(r) for r in left}
        for rule in right:
            rid = rule.get("id") or _new_id("rf")
            if rid in by_id:
                chosen = by_id[rid]
                if rng.random() < 0.5:
                    chosen["signal_threshold"] = rule.get("signal_threshold", rule.get("threshold", 0.5))
                    chosen["threshold"] = chosen["signal_threshold"]
                chosen["priority"] = _mix_number(chosen.get("priority", 1.0), rule.get("priority", 1.0), rng)
            else:
                by_id[rid] = copy.deepcopy(rule)
        return list(by_id.values())

    @staticmethod
    def _crossover_patterns(
        left: List[Dict[str, Any]],
        right: List[Dict[str, Any]],
        rng: random.Random,
    ) -> List[Dict[str, Any]]:
        by_id: Dict[str, Dict[str, Any]] = {p["id"]: copy.deepcopy(p) for p in left}
        for pattern in right:
            pid = pattern.get("id") or _new_id("in")
            if pid in by_id:
                chosen = by_id[pid]
                chosen["priority"] = _mix_number(chosen.get("priority", 1.0), pattern.get("priority", 1.0), rng)
                chosen["tolerance"] = _mix_number(chosen.get("tolerance", 0.3), pattern.get("tolerance", 0.3), rng)
            else:
                by_id[pid] = copy.deepcopy(pattern)
        return list(by_id.values())

    def _crossover_skills(
        self,
        other: "BotGenome",
        child_id: str,
        rng: random.Random,
    ) -> List[Dict[str, Any]]:
        left = {s.get("kind", s.get("skill_id")): s for s in self.skills}
        right = {s.get("kind", s.get("skill_id")): s for s in other.skills}
        result: List[Dict[str, Any]] = []
        for key in set(left) | set(right):
            a = left.get(key)
            b = right.get(key)
            if a and b:
                spec = copy.deepcopy(a if rng.random() < 0.5 else b)
                parent_ids = list({a.get("skill_id"), b.get("skill_id")} - {None})
                spec["parent_ids"] = parent_ids
                spec["skill_id"] = _new_id(f"sk-{spec.get('kind', 'unknown')}")
                spec["version"] = max(int(a.get("version", 1)), int(b.get("version", 1))) + 1
                spec["training"] = {
                    "generation": max(
                        int((a.get("training") or {}).get("generation", 0)),
                        int((b.get("training") or {}).get("generation", 0)),
                    ) + 1,
                    "fitness": None,
                    "examples": 0,
                }
                left_h = a.get("hyperparams", {})
                right_h = b.get("hyperparams", {})
                spec["hyperparams"] = _merge_numeric_dict(left_h, right_h, rng)
                spec["origin_bot_id"] = a.get("origin_bot_id") or b.get("origin_bot_id")
            else:
                spec = copy.deepcopy(a or b)
                spec["skill_id"] = _new_id(f"sk-{spec.get('kind', 'unknown')}")
                spec.setdefault("parent_ids", [])
                spec["parent_ids"] = list({(a or b).get("skill_id")} - {None})
            spec.setdefault("enabled", True)
            result.append(spec)
        return result

    # --------------------------------------------------------------- validation
    def validate(self) -> List[str]:
        errors: List[str] = []
        if self.schema_version != SCHEMA_VERSION:
            errors.append(f"unsupported schema_version={self.schema_version}")
        for key in ("max_hp", "strength", "speed", "step_size", "perception_range",
                    "vision_range", "hearing_range", "touch_range", "smell_range",
                    "run_step_size"):
            value = self.params.get(key)
            if not isinstance(value, (int, float)) or value <= 0:
                errors.append(f"param {key!r} must be a positive number")
        for key, (low, high) in SENSE_LIMITS.items():
            value = self.params.get(key)
            if isinstance(value, (int, float)) and not (low <= float(value) <= high):
                errors.append(
                    f"param {key!r}={value} must be within [{low}, {high}]"
                )
        if self.params.get("run_step_size") != 2.0:
            errors.append("param 'run_step_size' must be 2.0")
        rule_ids = [r.get("id") for r in self.reflex_rules]
        if len(rule_ids) != len(set(rule_ids)):
            errors.append("duplicate reflex rule ids")
        for rule in self.reflex_rules:
            if not rule.get("action"):
                errors.append(f"reflex rule {rule.get('id')!r} has no action")
        pattern_ids = [p.get("id") for p in self.instinct_patterns]
        if len(pattern_ids) != len(set(pattern_ids)):
            errors.append("duplicate instinct pattern ids")
        for pattern in self.instinct_patterns:
            if not pattern.get("action"):
                errors.append(f"instinct pattern {pattern.get('id')!r} has no action")
        kinds = [s.get("kind") for s in self.skills]
        for kind in kinds:
            if kind not in SKILL_KINDS:
                errors.append(f"unknown skill kind {kind!r}")
        skill_ids = [s.get("skill_id") for s in self.skills]
        if len(skill_ids) != len(set(skill_ids)):
            errors.append("duplicate skill ids")
        if self.predictor:
            predictor = Predictor.from_dict(self.predictor)
            if predictor is None:
                errors.append("predictor: malformed")
            else:
                errors.extend(predictor.validate())
        if self.emotion_predictor:
            emotion_predictor = EmotionPredictor.from_dict(self.emotion_predictor)
            if emotion_predictor is None:
                errors.append("emotion_predictor: malformed")
            else:
                errors.extend(emotion_predictor.validate())
        return errors

    def is_valid(self) -> bool:
        return not self.validate()

    def __repr__(self) -> str:
        return (
            f"BotGenome(id={self.genome_id[:8]}, gen={self.lineage.get('generation', 0)}, "
            f"params={len(self.params)}, rules={len(self.reflex_rules)}, "
            f"patterns={len(self.instinct_patterns)}, skills={len(self.skills)})"
        )
