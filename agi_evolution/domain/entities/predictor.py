# agi_evolution/domain/entities/predictor.py
"""
[ru] Полносвязная сеть (FCFF) выбора действия по сенсорным сигналам, вместе с
мутацией/кроссовером топологии и весов для генетического алгоритма.
[en] A fully-connected network (FCFF) that selects an action from sensor
signals, plus topology/weight mutation and crossover for a genetic algorithm.

Domain entity: math/random/copy only (no third-party). Weights are plain nested
lists so a genome stays JSON-serializable. Cognition re-exports this class.
"""

from __future__ import annotations

import copy
import math
import random
from typing import Any, Dict, List, Optional, Tuple

# [ru] Канонический порядок входных признаков (сенсорные сигналы + контекст).
# [en] Canonical order of input features (sensor signals + context).
FEATURE_NAMES: Tuple[str, ...] = (
    "health_ratio",
    "hunger",
    "threat",
    "predator_vision",
    "predator_smell",
    "fire_temperature",
    "touch_heat",
    "burn_smell",
    "crackling",
    "loud_sound",
    "food_detected",
    "food_smell",
    "prey_vision",
    "prey_adjacent",
    "in_shelter",
    "kin_nearby",
    "goal_priority",
    "known_cells_norm",
    "novelty",
    # [ru] Огонь и укрытие: опасность ожога, факт видимого костра, наличие и
    #      близость жилища, близость хищника. Без этих признаков предиктор не
    #      может ни держаться подальше от костра, ни прятаться в укрытии.
    # [en] Fire and shelter: burn danger, the fact that a campfire is visible,
    #      whether a shelter is available and how near it is, and how near the
    #      predator is. Without them the predictor can neither keep away from a
    #      campfire nor take shelter.
    "fire_danger",
    "fire_nearby",
    "shelter_available",
    "shelter_proximity",
    "predator_proximity",
)

# [ru] Действия, которые может выбрать предиктор.
# [en] Actions the predictor may choose.
DEFAULT_ACTIONS: Tuple[str, ...] = (
    "flee",
    "retreat",
    "approach",
    "grab",
    "eat",
    "hide",
    "explore",
    "share_food",
    "share_knowledge",
    "greet",
)


def _softmax(values: List[float]) -> List[float]:
    if not values:
        return []
    peak = max(values)
    exps = [math.exp(value - peak) for value in values]
    total = sum(exps) or 1.0
    return [value / total for value in exps]


def _random_matrix(out_dim: int, in_dim: int, rng: random.Random) -> List[List[float]]:
    scale = 1.0 / math.sqrt(max(1, in_dim))
    return [
        [rng.uniform(-scale, scale) for _ in range(in_dim)]
        for _ in range(out_dim)
    ]


def _random_vector(size: int, rng: random.Random) -> List[float]:
    return [rng.uniform(-0.1, 0.1) for _ in range(size)]


class Predictor:
    """[ru] FCFF-предиктор действия."""
    """[en] FCFF action predictor."""

    def __init__(
        self,
        layers: List[int],
        *,
        features: Optional[List[str]] = None,
        actions: Optional[List[str]] = None,
        weights: Optional[List[List[List[float]]]] = None,
        biases: Optional[List[List[float]]] = None,
        seed: Optional[Any] = None,
        enabled: bool = True,
    ) -> None:
        self.features: List[str] = list(features or FEATURE_NAMES)
        self.actions: List[str] = list(actions or DEFAULT_ACTIONS)
        self.layers: List[int] = [int(v) for v in layers]
        if len(self.layers) < 2:
            self.layers = [len(self.features), max(1, len(self.actions))]
        self.layers[0] = len(self.features)
        self.layers[-1] = len(self.actions)
        self.enabled = bool(enabled)
        rng = random.Random(seed) if seed is not None else random.Random()
        if weights is not None and biases is not None:
            self.weights = copy.deepcopy(weights)
            self.biases = copy.deepcopy(biases)
        else:
            self.weights = [
                _random_matrix(self.layers[i + 1], self.layers[i], rng)
                for i in range(len(self.layers) - 1)
            ]
            self.biases = [
                _random_vector(self.layers[i + 1], rng)
                for i in range(len(self.layers) - 1)
            ]

    # ----------------------------------------------------------------- forward
    def forward(self, inputs: List[float]) -> List[float]:
        activation = [float(v) for v in inputs]
        for index in range(len(self.layers) - 1):
            weights = self.weights[index]
            biases = self.biases[index]
            activation = [
                sum(weights[row][col] * activation[col] for col in range(len(activation)))
                + biases[row]
                for row in range(len(biases))
            ]
            if index < len(self.layers) - 2:
                activation = [max(0.0, value) for value in activation]
            else:
                activation = _softmax(activation)
        return activation

    def feature_vector(self, perception: Any) -> List[float]:
        getter = perception.get if hasattr(perception, "get") else lambda key, default=0.0: default
        vector: List[float] = []
        for name in self.features:
            value = getter(name, 0.0)
            if isinstance(value, bool):
                value = 1.0 if value else 0.0
            if not isinstance(value, (int, float)):
                value = 0.0
            vector.append(float(value))
        return vector

    def ranked(self, perception: Any) -> List[Tuple[str, float]]:
        """[ru] Все действия по убыванию вероятности: (действие, вероятность).
        Нужен ранжированный список, потому что самый вероятный выбор не всегда
        выполним (нельзя убегать от того, кого нет, и прятаться там, где укрытие
        не известно), и тогда приходится брать следующий вариант.
        [en] Every action ordered by probability: (action, probability). The
        ranked list exists because the most likely choice is not always
        executable (one cannot flee from something absent or hide where no
        shelter is known), so the next option has to be taken."""
        if not self.enabled or not self.actions:
            return []
        probabilities = self.forward(self.feature_vector(perception))
        if not probabilities:
            return []
        pairs = [
            (self.actions[index], float(probabilities[index]))
            for index in range(min(len(probabilities), len(self.actions)))
        ]
        pairs.sort(key=lambda pair: pair[1], reverse=True)
        return pairs

    def predict(self, perception: Any) -> Optional[Tuple[str, float]]:
        ranked = self.ranked(perception)
        return ranked[0] if ranked else None

    # -------------------------------------------------------------------- GA
    def clone(self) -> "Predictor":
        return Predictor(
            list(self.layers),
            features=list(self.features),
            actions=list(self.actions),
            weights=copy.deepcopy(self.weights),
            biases=copy.deepcopy(self.biases),
            enabled=self.enabled,
        )

    def mutate(
        self,
        rng: random.Random,
        rate: float = 0.1,
        *,
        max_layers: int = 4,
        max_neurons: int = 12,
    ) -> "Predictor":
        # [ru] Возмущение весов.
        # [en] Weight/bias perturbation.
        for matrix in self.weights:
            for row in matrix:
                for col in range(len(row)):
                    if rng.random() < rate:
                        row[col] += rng.gauss(0.0, rate)
        for vector in self.biases:
            for index in range(len(vector)):
                if rng.random() < rate:
                    vector[index] += rng.gauss(0.0, rate)
        # [ru] Топология: добавить/убрать нейрон или слой.
        # [en] Topology: add/remove a neuron or a layer.
        roll = rng.random()
        hidden = list(range(1, len(self.layers) - 1))
        if roll < rate * 0.3 and hidden:
            self._shrink_neuron(rng.choice(hidden))
        elif roll < rate * 0.6 and hidden:
            self._grow_neuron(rng, rng.choice(hidden), max_neurons)
        elif roll < rate * 0.7 and len(self.layers) - 2 < max_layers:
            self._add_layer(rng, max_neurons)
        elif roll < rate * 0.75 and hidden:
            self._remove_layer(rng, rng.choice(hidden))
        return self

    def _grow_neuron(self, rng: random.Random, hidden_index: int, max_neurons: int) -> None:
        if self.layers[hidden_index] >= max_neurons:
            return
        # [ru] Входящие веса нового нейрона имеют длину предыдущего слоя.
        # [en] The new neuron's incoming weights span the previous layer.
        in_dim = self.layers[hidden_index - 1]
        self.weights[hidden_index - 1].append([rng.uniform(-0.2, 0.2) for _ in range(in_dim)])
        self.biases[hidden_index - 1].append(rng.uniform(-0.1, 0.1))
        for row in self.weights[hidden_index]:
            row.append(rng.uniform(-0.2, 0.2))
        self.layers[hidden_index] += 1

    def _shrink_neuron(self, hidden_index: int) -> None:
        if self.layers[hidden_index] <= 1:
            return
        self.weights[hidden_index - 1].pop()
        self.biases[hidden_index - 1].pop()
        for row in self.weights[hidden_index]:
            row.pop()
        self.layers[hidden_index] -= 1

    def _add_layer(self, rng: random.Random, max_neurons: int) -> None:
        width = rng.randint(2, max(2, min(max_neurons, self.layers[-2] + 2)))
        pos = rng.randint(1, len(self.layers) - 1)
        lower = self.layers[pos - 1]
        upper = self.layers[pos]
        self.weights.insert(pos - 1, _random_matrix(width, lower, rng))
        self.biases.insert(pos - 1, _random_vector(width, rng))
        self.weights[pos] = _random_matrix(upper, width, rng)
        self.layers.insert(pos, width)

    def _remove_layer(self, rng: random.Random, hidden_index: int) -> None:
        if len(self.layers) - 2 <= 1:
            return
        lower = self.layers[hidden_index - 1]
        upper = self.layers[hidden_index + 1]
        self.weights.pop(hidden_index - 1)
        self.biases.pop(hidden_index - 1)
        self.weights[hidden_index - 1] = _random_matrix(upper, lower, rng)
        self.biases[hidden_index - 1] = _random_vector(upper, rng)
        self.layers.pop(hidden_index)

    def crossover(self, other: "Predictor", rng: random.Random) -> "Predictor":
        """[ru] Простой кроссовер: при совпадающей топологии — поэлементно от
        родителей; иначе — копия более «широкого» родителя (потом мутирует).
        [en] Simple crossover: same topology -> element-wise from parents; else
        a copy of the wider parent (mutated afterwards)."""
        if self.layers != other.layers:
            parent = self if len(self.layers) >= len(other.layers) else other
            return parent.clone()
        weights: List[List[List[float]]] = []
        biases: List[List[float]] = []
        for matrix_a, matrix_b in zip(self.weights, other.weights):
            weights.append(
                [
                    [
                        av if rng.random() < 0.5 else bv
                        for av, bv in zip(row_a, row_b)
                    ]
                    for row_a, row_b in zip(matrix_a, matrix_b)
                ]
            )
        for vector_a, vector_b in zip(self.biases, other.biases):
            biases.append([av if rng.random() < 0.5 else bv for av, bv in zip(vector_a, vector_b)])
        return Predictor(
            list(self.layers),
            features=list(self.features),
            actions=list(self.actions),
            weights=weights,
            biases=biases,
            enabled=True,
        )

    # ------------------------------------------------------------- (de)serialize
    def to_dict(self) -> Dict[str, Any]:
        return {
            "enabled": bool(self.enabled),
            "features": list(self.features),
            "actions": list(self.actions),
            "layers": list(self.layers),
            "weights": copy.deepcopy(self.weights),
            "biases": copy.deepcopy(self.biases),
        }

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> Optional["Predictor"]:
        if not data:
            return None
        layers = data.get("layers")
        if not isinstance(layers, list) or not layers:
            return None
        return cls(
            [int(v) for v in layers],
            features=list(data.get("features") or FEATURE_NAMES),
            actions=list(data.get("actions") or DEFAULT_ACTIONS),
            weights=data.get("weights"),
            biases=data.get("biases"),
            enabled=bool(data.get("enabled", True)),
        )

    def validate(self) -> List[str]:
        errors: List[str] = []
        if len(self.layers) < 2:
            errors.append("predictor: need at least input and output layers")
            return errors
        if self.layers[0] != len(self.features):
            errors.append("predictor: first layer must equal the number of features")
        if self.layers[-1] != len(self.actions):
            errors.append("predictor: last layer must equal the number of actions")
        if len(self.weights) != len(self.layers) - 1:
            errors.append("predictor: weights do not match the layer count")
        if len(self.biases) != len(self.layers) - 1:
            errors.append("predictor: biases do not match the layer count")
        for index in range(len(self.layers) - 1):
            if index >= len(self.weights) or index >= len(self.biases):
                break
            matrix = self.weights[index]
            vector = self.biases[index]
            if len(matrix) != self.layers[index + 1] or len(vector) != self.layers[index + 1]:
                errors.append(f"predictor: layer {index} output size mismatch")
                continue
            for row in matrix:
                if len(row) != self.layers[index]:
                    errors.append(f"predictor: layer {index} input size mismatch")
                    break
        if not self.actions:
            errors.append("predictor: no actions")
        return errors


def random_predictor(
    *,
    hidden: Optional[List[int]] = None,
    actions: Optional[List[str]] = None,
    features: Optional[List[str]] = None,
    seed: Optional[Any] = None,
) -> Predictor:
    """[ru] Случайный предиктор (начальная особь для GA)."""
    """[en] Random predictor (initial individual for the GA)."""
    features = list(features or FEATURE_NAMES)
    actions = list(actions or DEFAULT_ACTIONS)
    hidden = list(hidden or [8, 6])
    layers = [len(features), *hidden, len(actions)]
    return Predictor(layers, features=features, actions=actions, seed=seed, enabled=True)
