#!/usr/bin/env python3
# experiments/train_emotion.py
"""
[ru] Обучение предиктора эмоциональных реакций генетическим алгоритмом на
двудольном графе «события -> эмоциональные реакции» и проверка на ситуациях.
[en] Trains the emotional reaction predictor with a GA on the event -> emotion
bigraph and checks it on sample situations.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.applications.evolution.emotion_evolution import (  # noqa: E402
    EmotionEvolutionConfig,
    train_and_attach,
)
from agi_evolution.knowledge.emotions.graphrag import build_seed_emotion_graph  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generations", type=int, default=80)
    parser.add_argument("--population", type=int, default=32)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--save", type=str, default="")
    args = parser.parse_args()

    graph = build_seed_emotion_graph()
    config = EmotionEvolutionConfig(
        generations=args.generations,
        population_size=args.population,
        seed=args.seed,
    )
    result = train_and_attach(graph=graph, config=config)
    predictor = result["predictor"]

    print(json.dumps({
        "samples": len(result["samples"]),
        "fitness": result["fitness"],
        "mean_probability": result["mean_probability"],
        "accuracy": result["accuracy"],
        "best_history": result["history"][-1],
        "graph": {
            "events": len(graph.events()),
            "emotions": len(graph.emotions()),
            "links": len(graph.links),
        },
    }, ensure_ascii=False, indent=2))

    checks = [
        ("встреча с раненым соплеменником", "", "жалость"),
        ("встреча с хищником", "", "страх"),
        ("встреча с другом, с которым давно не виделся", "", "радость"),
        ("встреча с коллегой", "", "скука"),
        ("встреча с приятным собеседником", "", "интерес"),
        ("радостное событие", "", "веселье"),
    ]
    for situation, state, expected in checks:
        top = predictor.ranked(situation, state)[:3]
        print(f"{situation} -> {expected}: {top}")

    if args.save:
        path = Path(args.save)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "predictor": predictor.to_dict(),
                    "genome_emotion_predictor": result["genome"].emotion_predictor,
                    "metrics": {
                        "fitness": result["fitness"],
                        "accuracy": result["accuracy"],
                        "samples": len(result["samples"]),
                    },
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        print(f"saved: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
