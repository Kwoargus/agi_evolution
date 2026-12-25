# agi_evolution/applications/consciousness/hitl_journal.py
"""
[ru] HITL-журнал (ADR 0003, фаза 6): учёт человеческих проверок датасета.

Журнал хранит решения эксперта по проверяемым примерам (принять / исправить /
исключить / отправить на арбитраж), применяет их к датасету и выдаёт сводку
(доля исправлений и исключений). Оценки LLM без проверки человеком не
принимаются (см. ``docs/CONSCIOUSNESS_HITL.md``).

[en] HITL journal (ADR 0003, phase 6): log of human reviews of a dataset. Reviews
(accept / correct / exclude / adjudicate) are applied to the dataset with a
summary (correction and exclusion rates). LLM labels are never trusted unverified.

Usage:
    python3 -m agi_evolution.applications.consciousness.hitl_journal --dataset ds.jsonl --reviews reviews.jsonl
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from agi_evolution.learning.principle.dataset import PrincipleSample, load_jsonl, save_jsonl

DECISIONS = ("accept", "correct", "exclude", "adjudicate")


@dataclass
class HitlReview:
    """[ru] Решение эксперта по одному примеру датасета (по индексу)."""
    """[en] Expert decision on one dataset example (by index)."""

    index: int
    decision: str
    corrected_label: Optional[float] = None
    reviewer: str = ""
    note: str = ""
    reviewed_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HitlReview":
        return cls(
            index=int(data.get("index", -1)),
            decision=str(data.get("decision", "accept")),
            corrected_label=(float(data["corrected_label"]) if data.get("corrected_label") is not None else None),
            reviewer=str(data.get("reviewer", "")),
            note=str(data.get("note", "")),
            reviewed_at=str(data.get("reviewed_at") or datetime.now(timezone.utc).isoformat()),
        )


def load_reviews(path: str | Path) -> List[HitlReview]:
    source = Path(path)
    if not source.is_file():
        return []
    reviews: List[HitlReview] = []
    for line in source.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            reviews.append(HitlReview.from_dict(json.loads(line)))
        except Exception:
            continue
    return reviews


def append_review(path: str | Path, review: HitlReview) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(review.to_dict(), ensure_ascii=False) + "\n")


def apply_reviews(
    samples: Sequence[PrincipleSample],
    reviews: Sequence[HitlReview],
) -> Tuple[List[PrincipleSample], Dict[str, Any]]:
    """[ru] Применить проверки к датасету; вернуть новый датасет и сводку."""
    by_index: Dict[int, HitlReview] = {}
    for review in reviews:
        if 0 <= review.index < len(samples):
            by_index[review.index] = review

    updated: List[PrincipleSample] = []
    counts = {"accept": 0, "correct": 0, "exclude": 0, "adjudicate": 0}
    for index, sample in enumerate(samples):
        review = by_index.get(index)
        if review is None:
            updated.append(sample)
            continue
        decision = review.decision if review.decision in DECISIONS else "accept"
        counts[decision] += 1
        if decision == "exclude":
            continue
        if decision == "correct" and review.corrected_label is not None:
            updated.append(PrincipleSample(
                sample.situation, sample.action,
                max(0.0, min(1.0, review.corrected_label)), source="hitl",
            ))
        else:
            updated.append(sample)

    reviewed = sum(counts.values())
    summary = {
        "samples": len(samples),
        "reviewed": reviewed,
        "accepted": counts["accept"],
        "corrected": counts["correct"],
        "excluded": counts["exclude"],
        "adjudicated": counts["adjudicate"],
        "correction_rate": round(counts["correct"] / reviewed, 6) if reviewed else 0.0,
        "exclusion_rate": round(counts["exclude"] / reviewed, 6) if reviewed else 0.0,
        "kept": len(updated),
    }
    return updated, summary


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--reviews", required=True)
    parser.add_argument("--out", default=None, help="обновлённый датасет (по умолчанию — рядом)")
    parser.add_argument("--summary", default=None, help="файл сводки (JSON)")
    args = parser.parse_args(argv)

    samples = load_jsonl(args.dataset)
    reviews = load_reviews(args.reviews)
    updated, summary = apply_reviews(samples, reviews)

    out = Path(args.out) if args.out else Path(args.dataset).with_name(Path(args.dataset).stem + "_reviewed.jsonl")
    save_jsonl(updated, out)
    if args.summary:
        Path(args.summary).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"out": str(out), **summary}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
