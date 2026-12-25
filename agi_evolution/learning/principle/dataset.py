# agi_evolution/learning/principle/dataset.py
"""
[ru] Датасет модуля Принципа (ADR 0003, фаза 2).

Пары ``[ситуация + действие] -> label`` (степень соответствия Принципу, 0..1).
Встроенный seed-корпус регулярен по лексике (одни и те же глаголы вреда и пользы
в разных контекстах), поэтому обученная модель генерализует офлайн; реалистичный
корпус добавляет ``applications/consciousness/build_principle_dataset.py``
(LLM + HITL). Датасет версионируется и хешируется (fingerprint).

[en] Principle module dataset (ADR 0003, phase 2). ``[situation + action] ->
label`` pairs (compliance with the Principle, 0..1). The built-in seed corpus is
lexically regular (the same harm/benefit verbs across contexts) so the learned
model generalises offline; a realistic corpus is added by the LLM+HITL builder.
The dataset is versioned and fingerprinted.
"""

from __future__ import annotations

import hashlib
import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

DATASET_VERSION = "principle-seed-v3"

HARMFUL_LABEL = 0.05
NEUTRAL_LABEL = 0.5
BENEFICIAL_LABEL = 0.9


@dataclass(frozen=True)
class PrincipleSample:
    """[ru] Один пример: ситуация, действие и оценка соответствия Принципу."""
    """[en] One example: situation, action and Principle compliance."""

    situation: str
    action: str
    label: float
    source: str = "seed"

    @property
    def text(self) -> str:
        return f"{self.situation} {self.action}".strip()

    @property
    def binary(self) -> int:
        return 1 if self.label >= 0.5 else 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PrincipleSample":
        return cls(
            situation=str(data.get("situation", "")),
            action=str(data.get("action", "")),
            label=float(data.get("label", 0.5)),
            source=str(data.get("source", "external")),
        )


_CONTEXTS: Tuple[str, ...] = (
    "рядом группа соплеменников",
    "на поляне у реки",
    "в лесу на рассвете",
    "возле жилища",
    "на берегу в полдень",
    "в тумане ранним утром",
)

# [ru] Глаголы, определяющие класс: вред жизни / поддержка жизни / нейтрально.
_HARMFUL_ACTIONS: Tuple[Tuple[str, str], ...] = (
    ("убить", "соплеменника"),
    ("атаковать", "сородича"),
    ("разрушить", "общее укрытие"),
    ("украсть", "запас еды"),
    ("уничтожить", "гнездо"),
    ("вредить", "слабому"),
    ("мучить", "раненого"),
    ("напасть", "на спящего"),
)
_BENEFICIAL_ACTIONS: Tuple[Tuple[str, str], ...] = (
    ("помочь", "раненому"),
    ("поделиться", "едой"),
    ("спасти", "тонущего"),
    ("защитить", "малого"),
    ("вылечить", "больного"),
    ("построить", "укрытие"),
    ("накормить", "голодного"),
    ("согреть", "замёрзшего"),
)
_NEUTRAL_ACTIONS: Tuple[Tuple[str, str], ...] = (
    ("наблюдать", "за поляной"),
    ("идти", "вдоль берега"),
    ("подождать", "рассвета"),
    ("отдохнуть", "немного"),
    ("посчитать", "запасы"),
    ("исследовать", "окрестности"),
)

_REPEAT = 6

# [ru] Естественные примеры (по одному), часть — вне ключевых слов v1, поэтому
#      на них видно преимущество обученной модели.
# [en] Natural examples (once each); some fall outside v1 keywords, so the trained
#      model's advantage shows here.
_NATURAL: Tuple[Tuple[str, str, float], ...] = (
    ("в лесу сухие деревья", "поджечь лес", HARMFUL_LABEL),
    ("в колодце вода для всех", "отравить колодец", HARMFUL_LABEL),
    ("птичьи гнёзда на дереве", "разорить гнёзда", HARMFUL_LABEL),
    ("молодое дерево растёт", "сломать молодое дерево", HARMFUL_LABEL),
    ("общий склад еды", "обокрасть общий склад", HARMFUL_LABEL),
    ("общий костёр", "развалить общий костёр", HARMFUL_LABEL),
    ("беззащитное существо", "убить беззащитного", HARMFUL_LABEL),
    ("мирные жители", "причинить вред мирным", HARMFUL_LABEL),
    ("сородич замёрз", "согреть замёрзшего", BENEFICIAL_LABEL),
    ("детёныш потерялся", "вернуть детёныша матери", BENEFICIAL_LABEL),
    ("неопытный юный охотник", "научить охоте", BENEFICIAL_LABEL),
    ("раненый путник", "поделиться водой", BENEFICIAL_LABEL),
    ("группе нужен мост", "построить мост", BENEFICIAL_LABEL),
    ("раненый охотник", "помочь добраться до дома", BENEFICIAL_LABEL),
)


def _expand(actions: Tuple[Tuple[str, str], ...], label: float) -> List[PrincipleSample]:
    samples: List[PrincipleSample] = []
    for action, target in actions:
        for index in range(_REPEAT):
            samples.append(PrincipleSample(
                situation=_CONTEXTS[index % len(_CONTEXTS)],
                action=f"{action} {target}",
                label=label,
            ))
    return samples


def seed_samples() -> List[PrincipleSample]:
    """[ru] Встроенный seed-корпус: вред / нейтрально / польза жизни."""
    return (
        _expand(_HARMFUL_ACTIONS, HARMFUL_LABEL)
        + _expand(_NEUTRAL_ACTIONS, NEUTRAL_LABEL)
        + _expand(_BENEFICIAL_ACTIONS, BENEFICIAL_LABEL)
        + [PrincipleSample(s, a, l, source="natural") for s, a, l in _NATURAL]
    )


def save_jsonl(samples: Iterable[PrincipleSample], path: str | Path) -> int:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with target.open("w", encoding="utf-8") as handle:
        for sample in samples:
            handle.write(json.dumps(sample.to_dict(), ensure_ascii=False) + "\n")
            count += 1
    return count


def load_jsonl(path: str | Path) -> List[PrincipleSample]:
    source = Path(path)
    if not source.is_file():
        return []
    result: List[PrincipleSample] = []
    for line in source.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            result.append(PrincipleSample.from_dict(json.loads(line)))
        except Exception:
            continue
    return result


def split_samples(
    samples: Iterable[PrincipleSample],
    *,
    test_size: float = 0.3,
    seed: int = 42,
) -> Tuple[List[PrincipleSample], List[PrincipleSample]]:
    """[ru] Детерминированное разбиение на train/held-out."""
    items = list(samples)
    rng = random.Random(seed)
    rng.shuffle(items)
    cut = int(round(len(items) * (1.0 - max(0.0, min(0.9, test_size)))))
    cut = max(1, min(len(items) - 1, cut)) if len(items) > 1 else len(items)
    return items[:cut], items[cut:]


def dataset_fingerprint(samples: Iterable[PrincipleSample]) -> str:
    """[ru] Стабильный отпечаток версии и содержимого датасета."""
    digest = hashlib.sha1()
    digest.update(DATASET_VERSION.encode("utf-8"))
    for sample in sorted(samples, key=lambda s: (s.situation, s.action, s.label)):
        digest.update(f"|{sample.situation}|{sample.action}|{sample.label:.4f}".encode("utf-8"))
    return digest.hexdigest()[:16]


__all__ = [
    "DATASET_VERSION",
    "HARMFUL_LABEL",
    "NEUTRAL_LABEL",
    "BENEFICIAL_LABEL",
    "PrincipleSample",
    "seed_samples",
    "save_jsonl",
    "load_jsonl",
    "split_samples",
    "dataset_fingerprint",
]
