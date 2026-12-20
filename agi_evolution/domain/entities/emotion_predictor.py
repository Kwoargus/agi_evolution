# agi_evolution/domain/entities/emotion_predictor.py
"""
[ru] Предиктор эмоциональной реакции: FCFF-сеть, вход которой — эмбеддинг
описания ситуации (цепочки событий) вместе с эмбеддингом текущего
эмоционального состояния (цепочки предыдущих эмоций), выход — распределение
по эмоциональным реакциям.

Предиктор входит в геном бота (``BotGenome.emotion_predictor``) и обучается
генетическим алгоритмом. Модуль чистый: стандартная библиотека и domain.
[en] Emotional reaction predictor: an FCFF network whose input is the embedding
of the situation (event chain) plus the embedding of the current emotional state
(previous emotion chain), and whose output is a distribution over emotional
reactions. Part of the bot genome, trained by GA. Pure domain module.
"""

from __future__ import annotations

import copy
import random
from typing import Any, Dict, List, Optional, Sequence, Tuple

from agi_evolution.domain.entities.emotion_bigraph import (
    EMBEDDING_DIM,
    embed_pair,
)
from agi_evolution.domain.entities.predictor import Predictor

EMOTION_INPUT_DIM = EMBEDDING_DIM * 2

DEFAULT_EMOTIONS: Tuple[str, ...] = (
    "жалость",
    "страх",
    "радость",
    "интерес",
    "скука",
    "веселье",
)


def emotion_feature_names(embedding_dim: int = EMBEDDING_DIM) -> List[str]:
    return (
        [f"situation_emb_{index}" for index in range(embedding_dim)]
        + [f"state_emb_{index}" for index in range(embedding_dim)]
    )


class EmotionPredictor(Predictor):
    """[ru] FCFF-предиктор эмоциональной реакции из генома."""
    """[en] FCFF emotional reaction predictor stored in the genome."""

    def __init__(
        self,
        layers: Optional[List[int]] = None,
        *,
        actions: Optional[Sequence[str]] = None,
        embedding_dim: int = EMBEDDING_DIM,
        features: Optional[Sequence[str]] = None,
        weights: Optional[List[List[List[float]]]] = None,
        biases: Optional[List[List[float]]] = None,
        seed: Optional[Any] = None,
        enabled: bool = True,
    ) -> None:
        self.embedding_dim = max(1, int(embedding_dim))
        action_names = [str(item) for item in (actions or DEFAULT_EMOTIONS)]
        feature_names = list(features or emotion_feature_names(self.embedding_dim))
        input_size = self.embedding_dim * 2
        if layers is None:
            layers = [input_size, 8, len(action_names)]
        super().__init__(
            list(layers),
            features=feature_names,
            actions=action_names,
            weights=weights,
            biases=biases,
            seed=seed,
            enabled=enabled,
        )

    # ----------------------------------------------------------------- input
    @staticmethod
    def _text_from_perception(value: Any) -> str:
        getter = value.get if hasattr(value, "get") else lambda key, default=None: default
        context = getter("context", {}) or {}
        if not isinstance(context, dict):
            context = {}
        parts = [
            str(getter("event_description", "") or ""),
            str(context.get("event_description", "") or ""),
            str(context.get("nearby_type", "") or ""),
            str(context.get("task", "") or ""),
            str(context.get("goal", "") or ""),
        ]
        return " ".join(part for part in parts if part).strip()

    def _split_input(
        self,
        value: Any,
        current_state: Optional[str] = None,
    ) -> Tuple[str, str]:
        if current_state is not None:
            return str(value or ""), str(current_state or "")
        if isinstance(value, dict):
            if "situation" in value or "current_state" in value or "input" in value:
                situation = value.get("situation")
                if situation is None:
                    situation = value.get("input", "")
                state = value.get("current_state", "")
                return str(situation or ""), str(state or "")
            situation = self._text_from_perception(value)
            state = (
                value.get("current_state")
                or value.get("emotion_state")
                or value.get("previous_emotion")
                or ""
            )
            return situation, str(state)
        if (
            isinstance(value, (tuple, list))
            and len(value) == 2
            and all(isinstance(item, str) for item in value)
        ):
            return value[0], value[1]
        return str(value or ""), ""

    def input_vector(
        self, situation: Any, current_state: Optional[str] = None
    ) -> List[float]:
        """[ru] Вектор входа: эмбеддинг ситуации + эмбеддинг состояния."""
        """[en] Input vector: situation embedding + state embedding."""
        text, state = self._split_input(situation, current_state)
        return embed_pair(text, state, self.embedding_dim)

    def feature_vector(self, source: Any) -> List[float]:
        return self.input_vector(source)

    def forward_emotion(
        self, situation: Any, current_state: Optional[str] = None
    ) -> List[float]:
        return self.forward(self.input_vector(situation, current_state))

    def ranked(
        self, situation: Any, current_state: Optional[str] = None
    ) -> List[Tuple[str, float]]:
        if not self.enabled or not self.actions:
            return []
        probabilities = self.forward_emotion(situation, current_state)
        pairs = [
            (self.actions[index], float(probabilities[index]))
            for index in range(min(len(probabilities), len(self.actions)))
        ]
        pairs.sort(key=lambda pair: pair[1], reverse=True)
        return pairs

    def predict(
        self, situation: Any, current_state: Optional[str] = None
    ) -> Optional[Tuple[str, float]]:
        ranked = self.ranked(situation, current_state)
        return ranked[0] if ranked else None

    # -------------------------------------------------------------------- GA
    def clone(self) -> "EmotionPredictor":
        return EmotionPredictor(
            list(self.layers),
            actions=list(self.actions),
            embedding_dim=self.embedding_dim,
            features=list(self.features),
            weights=copy.deepcopy(self.weights),
            biases=copy.deepcopy(self.biases),
            enabled=self.enabled,
        )

    def crossover(
        self, other: Predictor, rng: random.Random
    ) -> "EmotionPredictor":
        other_actions = list(getattr(other, "actions", self.actions))
        other_layers = list(getattr(other, "layers", self.layers))
        if self.layers != other_layers or other_actions != self.actions:
            parent = self if len(self.layers) >= len(other_layers) else other
            if isinstance(parent, EmotionPredictor):
                return parent.clone()
            return self.clone()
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
            biases.append(
                [av if rng.random() < 0.5 else bv for av, bv in zip(vector_a, vector_b)]
            )
        return EmotionPredictor(
            list(self.layers),
            actions=list(self.actions),
            embedding_dim=self.embedding_dim,
            features=list(self.features),
            weights=weights,
            biases=biases,
            enabled=True,
        )

    def mutate(
        self,
        rng: random.Random,
        rate: float = 0.1,
        *,
        max_layers: int = 4,
        max_neurons: int = 12,
    ) -> "EmotionPredictor":
        super().mutate(
            rng, rate, max_layers=max_layers, max_neurons=max_neurons
        )
        return self

    # --------------------------------------------------------- (de)serialize
    def to_dict(self) -> Dict[str, Any]:
        payload = super().to_dict()
        payload["embedding_dim"] = int(self.embedding_dim)
        payload["kind"] = "emotion_predictor"
        return payload

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> Optional["EmotionPredictor"]:
        if not data:
            return None
        layers = data.get("layers")
        if not isinstance(layers, list) or not layers:
            return None
        embedding_dim = int(data.get("embedding_dim") or EMBEDDING_DIM)
        return cls(
            [int(value) for value in layers],
            actions=list(data.get("actions") or DEFAULT_EMOTIONS),
            embedding_dim=embedding_dim,
            features=list(data.get("features") or emotion_feature_names(embedding_dim)),
            weights=data.get("weights"),
            biases=data.get("biases"),
            enabled=bool(data.get("enabled", True)),
        )

    def validate(self) -> List[str]:
        errors = super().validate()
        if self.embedding_dim <= 0:
            errors.append("emotion_predictor: embedding_dim must be positive")
        if len(self.features) != self.embedding_dim * 2:
            errors.append(
                "emotion_predictor: feature count must equal 2 * embedding_dim"
            )
        return errors


def random_emotion_predictor(
    *,
    actions: Optional[Sequence[str]] = None,
    hidden: Optional[Sequence[int]] = None,
    embedding_dim: int = EMBEDDING_DIM,
    seed: Optional[Any] = None,
) -> EmotionPredictor:
    """[ru] Случайный предиктор эмоций — начальная особь для GA."""
    """[en] Random emotion predictor — initial individual for the GA."""
    action_names = [str(item) for item in (actions or DEFAULT_EMOTIONS)]
    hidden_layers = list(hidden or [8])
    layers = [int(embedding_dim) * 2, *hidden_layers, len(action_names)]
    return EmotionPredictor(
        layers,
        actions=action_names,
        embedding_dim=embedding_dim,
        seed=seed,
        enabled=True,
    )
