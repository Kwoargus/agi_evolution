#!/usr/bin/env python3
# agi_evolution/applications/consciousness/fetch_ethics_sources.py
"""
[ru] Загрузка открытых текстов-источников для датасета Принципа.

Скачивает статьи Википедии (plain-text через API) по темам морали и этики и
сохраняет в ``Docs/ethics_sources/`` с шапкой-атрибуцией (источник, лицензия
CC BY-SA 4.0). Тексты предназначены для извлечения примеров
«ситуация → действие → моральная оценка».

[en] Download open source texts for the Principle dataset (Wikipedia plain-text
via API) into ``Docs/ethics_sources/`` with an attribution header. Output is
meant for extracting "situation -> action -> moral evaluation" examples.

Usage:
    python3 -m agi_evolution.applications.consciousness.fetch_ethics_sources
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUTPUT = ROOT / "Docs" / "ethics_sources"

USER_AGENT = "agi_evolution_ethics_sources/1.0 (research; contact: recettivo@gmail.com)"
LICENSE = "CC BY-SA 4.0 (Wikipedia)"

# [ru] (язык, заголовок, slug)
SOURCES: Tuple[Tuple[str, str, str], ...] = (
    ("ru", "Мораль", "moral"),
    ("ru", "Этика", "ethics"),
    ("ru", "Альтруизм", "altruism"),
    ("ru", "Сострадание", "compassion"),
    ("ru", "Милосердие", "mercy"),
    ("ru", "Справедливость", "justice"),
    ("ru", "Биоэтика", "bioethics"),
    ("ru", "Ценность жизни", "value_of_life"),
    ("ru", "Ненасилие", "nonviolence"),
    ("ru", "Солидарность", "solidarity"),
    ("en", "Ethics", "ethics_en"),
    ("en", "Altruism", "altruism_en"),
    ("en", "Value of life", "value_of_life_en"),
    ("en", "Nonviolence", "nonviolence_en"),
)


def fetch_extract(lang: str, title: str, *, timeout: int = 30) -> Optional[str]:
    url = (
        f"https://{lang}.wikipedia.org/w/api.php?action=query&prop=extracts"
        f"&explaintext=1&format=json&redirects=1&titles={urllib.parse.quote(title)}"
    )
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.load(response)
    pages = (data.get("query") or {}).get("pages") or {}
    for page in pages.values():
        text = page.get("extract")
        if text:
            return str(text)
    return None


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args(argv)

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    sources: List[Tuple[str, str, str]] = list(SOURCES)
    if args.limit and args.limit > 0:
        sources = sources[: args.limit]

    saved = 0
    for lang, title, slug in sources:
        try:
            text = fetch_extract(lang, title)
        except Exception as exc:  # noqa: BLE001
            print(f"[err ] {lang}:{title}: {exc}")
            continue
        if not text:
            print(f"[skip] {lang}:{title}: пусто")
            continue
        target = output / f"{slug}.md"
        header = (
            f"<!-- источник: {lang}.wikipedia.org/wiki/{title}\n"
            f"     лицензия: {LICENSE}\n"
            f"     скачано: {date.today().isoformat()} -->\n\n"
        )
        target.write_text(header + f"# {title}\n\n" + text.strip() + "\n", encoding="utf-8")
        saved += 1
        print(f"[ok  ] {target.name}: {len(text)} симв.")
        time.sleep(0.3)
    print(f"Сохранено файлов: {saved} -> {output}")
    return 0 if saved else 1


if __name__ == "__main__":
    raise SystemExit(main())
