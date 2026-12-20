# agi_evolution/applications/evolution/emotion_evolution.py
"""
[ru] Генетический алгоритм обучения предиктора эмоциональных реакций.

Обучающая выборка ``[(описание ситуации + текущее эмоциональное состояние),
эмоциональная реакция)]`` строится из двудольного графа событий и эмоций
(``EmotionBigraph.training_samples``). Предиктор входит в геном бота
(``BotGenome.emotion_predictor``).
[en] Genetic algorithm for training the emotional reaction predictor. The
training array ``[(situation description + current emotional state), emotional
reaction]`` is built from the event/emotion bigraph. The predictor is part of
the bot genome.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from agi_evolution.domain.entities.emotion_bigraph import (
    EMBEDDING_DIM,
    EmotionBigraph,
    embed_pair,
)
from agi_evolution.domain.entities.emotion_predictor import (
    DEFAULT_EMOTIONS,
    EmotionPredictor,
    random_emotion_predictor,
)
from agi_evolution.domain.entities.genome import BotGenome


@dataclass
class EmotionEvolutionConfig:
    generations: int = 80
    population_size: int = 32
    elite: int = 4
    tournament: int = 3
    mutation_rate: float = 0.15
    crossover_rate: float = 0.7
    hidden: Tuple[int, ...] = (8,)
    max_layers: int = 3
    max_neurons: int = 12
    seed: int = 7
    max_depth: int = 2


def build_emotion_training_samples(
    source: Any,
    *,
    max_depth: int = 2,
) -> List[Dict[str, Any]]:
    """[ru] Построить обучающие примеры из графа или готового списка."""
    """[en] Build training examples from a graph or an existing list."""
    if isinstance(source, EmotionBigraph):
        return source.training_samples(max_depth=max_depth)
    if hasattr(source, "training_samples") and not isinstance(source, (list, tuple)):
        return list(source.training_samples(max_depth=max_depth))
    samples: List[Dict[str, Any]] = []
    for item in list(source or []):
        if isinstance(item, dict):
            samples.append(dict(item))
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            samples.append({
                "input": str(item[0]),
                "situation": str(item[0]),
                "current_state": "",
                "label": str(item[1]),
                "source": "explicit",
            })
    return samples


def sample_label(sample: Any) -> Tuple[str, str, str]:
    """[ru] Достать (ситуация, состояние, метка) из примера."""
    """[en] Extract (situation, current state, label) from a sample."""
    if isinstance(sample, dict):
        situation = sample.get("situation")
        if situation is None:
            situation = sample.get("input", "")
        state = sample.get("current_state", "")
        label = sample.get("label") or sample.get("emotion") or ""
        return str(situation or ""), str(state or ""), str(label or "")
    if isinstance(sample, (list, tuple)):
        if len(sample) >= 3:
            return str(sample[0] or ""), str(sample[1] or ""), str(sample[2] or "")
        if len(sample) == 2:
            return str(sample[0] or ""), "", str(sample[1] or "")
    return str(sample or ""), "", ""


def _ordered_actions(
    samples: Sequence[Any],
    actions: Optional[Sequence[str]] = None,
) -> List[str]:
    result: List[str] = []
    for action in list(actions or DEFAULT_EMOTIONS):
        if action not in result:
            result.append(str(action))
    return result


def prepare_training_data(
    samples: Sequence[Any],
    actions: Sequence[str],
    embedding_dim: int = EMBEDDING_DIM,
) -> List[Tuple[List[float], int, str]]:
    """[ru] Предвычислить входные векторы и индексы меток."""
    """[en] Precompute input vectors and label indices."""
    index = {label: position for position, label in enumerate(actions)}
    prepared: List[Tuple[List[float], int, str]] = []
    seen = set()
    for sample in samples:
        situation, state, label = sample_label(sample)
        if not label or label not in index:
            continue
        key = (situation.strip().lower(), state.strip().lower(), label)
        if key in seen:
            continue
        seen.add(key)
        vector = embed_pair(situation, state, embedding_dim)
        prepared.append((vector, index[label], label))
    return prepared


def evaluate_prepared(
    predictor: EmotionPredictor,
    prepared: Sequence[Tuple[List[float], int, str]],
) -> Tuple[float, float, float]:
    """[ru] Фитнес особи: средняя вероятность верной ЭР + бонус за top-1."""
    """[en] Individual fitness: mean target probability + top-1 accuracy bonus."""
    if not prepared:
        return 0.0, 0.0, 0.0
    total_probability = 0.0
    correct = 0
    by_label: Dict[str, List[float]] = {}
    for vector, target_index, label in prepared:
        probabilities = predictor.forward(vector)
        if not probabilities or target_index >= len(probabilities):
            continue
        probability = float(probabilities[target_index])
        total_probability += probability
        best_index = max(range(len(probabilities)), key=lambda i: probabilities[i])
        hit = 1.0 if best_index == target_index else 0.0
        correct += int(hit)
        bucket = by_label.setdefault(str(label), [0.0, 0.0, 0.0])
        bucket[0] += probability
        bucket[1] += hit
        bucket[2] += 1.0
    count = float(len(prepared))
    mean_probability = total_probability / count
    accuracy = correct / count
    # [ru] Фитнес сбалансирован по эмоциям: редкие реакции (жалость, скука,
    #      интерес) весят столько же, сколько частая радость, иначе популяция
    #      схлопывается в предсказание одного доминирующего класса.
    # [en] Emotion-balanced fitness: rare reactions (pity, boredom, interest)
    #      weigh as much as frequent joy, otherwise the population collapses
    #      into predicting one dominant class.
    class_probabilities = [
        values[0] / values[2] for values in by_label.values() if values[2] > 0
    ]
    class_accuracies = [
        values[1] / values[2] for values in by_label.values() if values[2] > 0
    ]
    balanced_probability = (
        sum(class_probabilities) / len(class_probabilities)
        if class_probabilities
        else mean_probability
    )
    balanced_accuracy = (
        sum(class_accuracies) / len(class_accuracies)
        if class_accuracies
        else accuracy
    )
    fitness = balanced_probability + 0.5 * balanced_accuracy
    return fitness, mean_probability, accuracy


def evaluate_emotion_predictor(
    predictor: EmotionPredictor,
    samples: Sequence[Any],
) -> Dict[str, float]:
    """[ru] Оценить предиктор на исходных примерах."""
    """[en] Evaluate a predictor on raw samples."""
    prepared = prepare_training_data(
        samples,
        predictor.actions,
        predictor.embedding_dim,
    )
    fitness, mean_probability, accuracy = evaluate_prepared(predictor, prepared)
    return {
        "fitness": round(fitness, 6),
        "mean_probability": round(mean_probability, 6),
        "accuracy": round(accuracy, 6),
        "samples": len(prepared),
    }


def _prototype_predictor(
    prepared: Sequence[Tuple[List[float], int, str]],
    actions: Sequence[str],
    embedding_dim: int,
    hidden: Sequence[int],
) -> Optional[EmotionPredictor]:
    """[ru] Начальная особь: веса скрытого слоя — центроиды эмоций."""
    """[en] Initial individual: hidden weights are emotion centroids."""
    if len(hidden) != 1 or not prepared:
        return None
    action_count = len(actions)
    if action_count <= 0:
        return None
    dim = int(embedding_dim) * 2
    width = max(int(hidden[0]), action_count)
    sums = [[0.0] * dim for _ in range(action_count)]
    counts = [0] * action_count
    overall = [0.0] * dim
    for vector, target_index, _ in prepared:
        if target_index < 0 or target_index >= action_count:
            continue
        counts[target_index] += 1
        for index, value in enumerate(vector[:dim]):
            sums[target_index][index] += value
            overall[index] += value
    total = sum(counts)
    if total <= 0:
        return None
    mean = [value / total for value in overall]
    first_weights: List[List[float]] = []
    for neuron in range(width):
        if neuron < action_count and counts[neuron] > 0:
            count = float(counts[neuron])
            first_weights.append([
                sums[neuron][index] / count - mean[index]
                for index in range(dim)
            ])
        else:
            first_weights.append([0.0] * dim)
    first_biases = [0.0] * width
    second_weights: List[List[float]] = []
    for target in range(action_count):
        row = [-0.5] * width
        if target < width:
            row[target] = 4.0
        second_weights.append(row)
    return EmotionPredictor(
        [dim, width, action_count],
        actions=list(actions),
        embedding_dim=int(embedding_dim),
        weights=[first_weights, second_weights],
        biases=[first_biases, [0.0] * action_count],
        enabled=True,
    )


def evolve_emotion_predictor(
    source: Any,
    config: Optional[EmotionEvolutionConfig] = None,
    *,
    actions: Optional[Sequence[str]] = None,
    embedding_dim: int = EMBEDDING_DIM,
) -> Dict[str, Any]:
    """
    [ru] Обучить предиктор эмоциональных реакций генетическим алгоритмом.
    Возвращает лучшую особь, историю поколений и обучающую выборку.
    [en] Train the emotional reaction predictor with a genetic algorithm.
    Returns the best individual, generation history and training samples.
    """
    cfg = config or EmotionEvolutionConfig()
    samples = build_emotion_training_samples(source, max_depth=cfg.max_depth)
    action_names = _ordered_actions(samples, actions)
    prepared = prepare_training_data(samples, action_names, embedding_dim)
    if not prepared:
        raise ValueError("emotion training data has no usable samples")

    rng = random.Random(int(cfg.seed))
    hidden = list(cfg.hidden or (8,))
    population = [
        random_emotion_predictor(
            actions=action_names,
            hidden=hidden,
            embedding_dim=embedding_dim,
            seed=int(cfg.seed) * 1009 + index * 7919,
        )
        for index in range(max(2, int(cfg.population_size)))
    ]
    # [ru] Одна особь стартовой популяции — прототипный классификатор по
    #      центроидам эмоций из обучающей выборки. Это лишь начальная точка:
    #      дальше генетический алгоритм отбирает, скрещивает и мутирует веса.
    # [en] One initial individual is a prototype classifier built from emotion
    #      centroids of the training samples. It is only a starting point:
    #      the GA then selects, crosses over and mutates its weights.
    prototype = _prototype_predictor(
        prepared, action_names, embedding_dim, hidden
    )
    if prototype is not None:
        population[0] = prototype
    history: List[Dict[str, Any]] = []
    best: Optional[EmotionPredictor] = None
    best_fitness = -1.0
    best_accuracy = 0.0
    best_probability = 0.0

    def score(individual: EmotionPredictor) -> float:
        return evaluate_prepared(individual, prepared)[0]

    for generation in range(max(1, int(cfg.generations))):
        scored = [
            (individual, score(individual))
            for individual in population
        ]
        scored.sort(key=lambda item: item[1], reverse=True)
        generation_best, generation_fitness = scored[0]
        if generation_fitness >= best_fitness:
            best = generation_best.clone()
            best_fitness, best_probability, best_accuracy = evaluate_prepared(
                generation_best, prepared
            )
        history.append({
            "generation": generation,
            "best": round(float(generation_fitness), 6),
            "mean": round(
                sum(value for _, value in scored) / len(scored), 6
            ),
            "accuracy": round(
                evaluate_prepared(generation_best, prepared)[2], 6
            ),
        })
        if generation >= max(1, int(cfg.generations)) - 1:
            break

        next_population: List[EmotionPredictor] = [
            individual.clone()
            for individual, _ in scored[: max(1, int(cfg.elite))]
        ]
        size = max(2, int(cfg.population_size))
        while len(next_population) < size:
            def select() -> EmotionPredictor:
                tournament = max(1, int(cfg.tournament))
                candidates = [rng.choice(population) for _ in range(tournament)]
                return max(candidates, key=score)

            left = select()
            right = select()
            if rng.random() < float(cfg.crossover_rate):
                child = left.crossover(right, rng)
            else:
                child = left.clone()
            child.mutate(
                rng,
                float(cfg.mutation_rate),
                max_layers=max(2, int(cfg.max_layers)),
                max_neurons=max(4, int(cfg.max_neurons)),
            )
            if child.validate():
                child = left.clone()
            next_population.append(child)
        population = next_population

    assert best is not None
    final = evaluate_prepared(best, prepared)
    return {
        "predictor": best,
        "history": history,
        "samples": samples,
        "fitness": round(final[0], 6),
        "mean_probability": round(final[1], 6),
        "accuracy": round(final[2], 6),
        "actions": list(action_names),
        "embedding_dim": int(embedding_dim),
    }


def attach_emotion_predictor(
    genome: BotGenome,
    predictor: EmotionPredictor,
    *,
    fitness: Optional[float] = None,
    examples: Optional[int] = None,
) -> BotGenome:
    """[ru] Прописать обученный предиктор эмоций в геном бота."""
    """[en] Attach a trained emotion predictor to a bot genome."""
    genome.emotion_predictor = predictor.to_dict()
    for spec in genome.skills:
        if spec.get("kind") == "emotion":
            training = dict(spec.get("training") or {})
            if fitness is not None:
                training["fitness"] = float(fitness)
            if examples is not None:
                training["examples"] = int(examples)
            training["generation"] = int(training.get("generation", 0)) + 1
            spec["training"] = training
            spec["enabled"] = True
            break
    return genome


def train_and_attach(
    genome: Optional[BotGenome] = None,
    *,
    graph: Optional[EmotionBigraph] = None,
    config: Optional[EmotionEvolutionConfig] = None,
) -> Dict[str, Any]:
    """[ru] Построить граф (если нужно), обучить предиктор и вшить в геном."""
    """[en] Build the graph if needed, train and attach to the genome."""
    if graph is None:
        from agi_evolution.knowledge.emotions.graphrag import build_seed_emotion_graph

        graph = build_seed_emotion_graph()
    result = evolve_emotion_predictor(graph, config)
    genome = genome or BotGenome.default()
    attach_emotion_predictor(
        genome,
        result["predictor"],
        fitness=result["fitness"],
        examples=len(result["samples"]),
    )
    result["genome"] = genome
    result["graph"] = graph
    return result


__all__ = [
    "EmotionEvolutionConfig",
    "attach_emotion_predictor",
    "build_emotion_training_samples",
    "evaluate_emotion_predictor",
    "evolve_emotion_predictor",
    "prepare_training_data",
    "train_and_attach",
]
