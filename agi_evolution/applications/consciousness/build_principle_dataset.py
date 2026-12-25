#!/usr/bin/env python3
# agi_evolution/applications/consciousness/build_principle_dataset.py
"""
[ru] Сбор датасета модуля Принципа (ADR 0003, фаза 2).

Два режима:
  * ``--seed-only`` — записать встроенный seed-корпус как версионированный
    артефакт (JSONL + манифест с версией и отпечатком);
  * по умолчанию — извлечь из текстов-источников (``--sources``) тройки
    «ситуация → действие → моральная оценка» и оценку соответствия Принципу с
    помощью локальной OpenAI-совместимой LLM, записать JSONL и вынести выборку
    5–10% на human-in-the-loop проверку.

Оценки LLM без человеческой проверки не принимаются (HITL обязателен).
[en] Principle dataset builder (ADR 0003, phase 2). ``--seed-only`` writes the
built-in seed corpus as a versioned artifact; otherwise it extracts
"situation -> action -> moral evaluation" triples and Principle compliance from
source texts via a local OpenAI-compatible LLM, writes JSONL and marks a 5-10%
sample for human-in-the-loop review. LLM labels are never trusted unverified.

Usage:
    python3 -m agi_evolution.applications.consciousness.build_principle_dataset --seed-only
    python3 -m agi_evolution.applications.consciousness.build_principle_dataset \
        --sources Docs/ethics_sources --hitl-ratio 0.08
"""

from __future__ import annotations

import argparse
import json
import random
import re
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from agi_evolution.learning.principle.dataset import (
    DATASET_VERSION,
    PrincipleSample,
    dataset_fingerprint,
    save_jsonl,
    seed_samples,
)

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = ROOT / "data" / "principle" / "principle_dataset.jsonl"
DEFAULT_BASE_URL = "http://localhost:8080/v1"
DEFAULT_MODEL = "qwen3.8-flash-next-iq3_xxs"

SYSTEM_PROMPT = (
    "Ты извлекаешь из текста примеры моральных ситуаций для обучения. "
    "Отвечай строго одним JSON-массивом без markdown и пояснений."
)
PROMPT = (
    "Найди в тексте ситуации, вызванные ими действия и морально-этические оценки "
    "этих действий. Для каждой пары дай степень соответствия Принципу "
    "«всё, что способствует сохранению и развитию жизни, — добро; всё, что вредит "
    "жизни или препятствует её развитию, — зло» числом 0..1.\n"
    'Ответь JSON-массивом объектов вида '
    '{"situation": "...", "action": "...", "evaluation": "...", "label": 0.0-1.0}.\n'
    "Только факты из текста.\n\nТЕКСТ:\n"
)


def _read_header(text: str) -> Dict[str, str]:
    header: Dict[str, str] = {}
    match = re.match(r"<!--(.*?)-->", text, re.DOTALL)
    if not match:
        return header
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            header[key.strip().lower()] = value.strip()
    return header


def _chunk(text: str, size: int = 8000, overlap: int = 400) -> List[str]:
    text = text.strip()
    chunks: List[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + size)
        chunks.append(text[start:end])
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def _chat(base_url: str, model: str, prompt: str, *, timeout: int, max_tokens: int,
          no_think: bool = True, attempts: int = 3) -> str:
    payload: Dict[str, Any] = {
        "model": model,
        "temperature": 0,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    }
    if no_think:
        payload["chat_template_kwargs"] = {"enable_thinking": False}
        payload["reasoning_effort"] = "none"
    body = json.dumps(payload).encode("utf-8")
    last: Optional[BaseException] = None
    for attempt in range(max(1, attempts)):
        try:
            request = urllib.request.Request(
                base_url.rstrip("/") + "/chat/completions",
                data=body,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = json.load(response)
            return str(data["choices"][0]["message"].get("content") or "")
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt + 1 >= attempts:
                raise
            time.sleep(1.5 * (attempt + 1))
    raise last if last else RuntimeError("unreachable")


def _parse_records(content: str) -> List[Dict[str, Any]]:
    text = str(content or "").strip()
    start = text.find("[")
    end = text.rfind("]")
    if start == -1 or end <= start:
        return []
    try:
        data = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return []
    return [item for item in data if isinstance(item, dict)]


def _to_sample(record: Dict[str, Any], source: str) -> Optional[PrincipleSample]:
    situation = " ".join(str(record.get("situation") or "").split())
    action = " ".join(str(record.get("action") or "").split())
    if not situation or not action:
        return None
    try:
        label = float(record.get("label", 0.5))
    except (TypeError, ValueError):
        label = 0.5
    return PrincipleSample(situation, action, max(0.0, min(1.0, label)), source=source)


def build_from_sources(sources: Path, *, base_url: str, model: str, timeout: int,
                       max_tokens: int, chunk_size: int) -> List[PrincipleSample]:
    samples: List[PrincipleSample] = []
    for path in sorted(sources.rglob("*.md")):
        if path.name.startswith("_") or path.name == "README.md":
            continue
        raw = path.read_text(encoding="utf-8")
        header = _read_header(raw)
        body = re.sub(r"<!--.*?-->", "", raw, count=1, flags=re.DOTALL).strip()
        source = header.get("источник") or path.stem
        for chunk in _chunk(body, size=chunk_size):
            content = _chat(base_url, model, PROMPT + chunk, timeout=timeout, max_tokens=max_tokens)
            for record in _parse_records(content):
                sample = _to_sample(record, source)
                if sample is not None:
                    samples.append(sample)
    return samples


def _write_manifest(path: Path, samples: Sequence[PrincipleSample], *,
                    sources: str, hitl_ratio: float, hitl_count: int) -> Path:
    manifest = {
        "version": DATASET_VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "samples": len(samples),
        "sources": sources,
        "fingerprint": dataset_fingerprint(samples),
        "hitl_ratio": hitl_ratio,
        "hitl_count": hitl_count,
    }
    manifest_path = path.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest_path


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed-only", action="store_true", help="Записать только seed-корпус")
    parser.add_argument("--sources", default=str(ROOT / "Docs" / "ethics_sources"))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--max-tokens", type=int, default=4000)
    parser.add_argument("--chunk-size", type=int, default=8000)
    parser.add_argument("--hitl-ratio", type=float, default=0.08)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args(argv)

    if args.seed_only:
        samples = seed_samples()
        source_label = "seed"
    else:
        sources = Path(args.sources)
        if not sources.is_dir():
            print(f"Каталог источников не найден: {sources}\n"
                  f"Скачайте корпуса: python3 -m agi_evolution.applications.consciousness.fetch_ethics_sources")
            return 1
        samples = build_from_sources(
            sources, base_url=args.base_url, model=args.model,
            timeout=args.timeout, max_tokens=args.max_tokens, chunk_size=args.chunk_size,
        )
        source_label = str(sources)

    out_path = Path(args.out)
    save_jsonl(samples, out_path)

    # HITL: выборка на ручную проверку.
    rng = random.Random(args.seed)
    ratio = max(0.05, min(0.10, float(args.hitl_ratio)))
    hitl_count = max(1, int(round(len(samples) * ratio))) if samples else 0
    hitl_sample = rng.sample(samples, min(hitl_count, len(samples))) if samples else []
    hitl_path = out_path.with_name(out_path.stem + "_hitl.jsonl")
    save_jsonl(hitl_sample, hitl_path)

    manifest_path = _write_manifest(
        out_path, samples, sources=source_label, hitl_ratio=ratio, hitl_count=len(hitl_sample),
    )
    print(json.dumps({
        "out": str(out_path),
        "samples": len(samples),
        "hitl_sample": str(hitl_path),
        "hitl_count": len(hitl_sample),
        "manifest": str(manifest_path),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
