#!/usr/bin/env python3
# tools/fetch_topic_sources.py
"""
[ru] Загрузка текстов-источников по теме из Википедии (ru/en) для GraphRAG.

Для каждого (язык, заголовок) скачивает plain-text статьи через API и сохраняет
в ``Docs/knowledge_sources/<topic>/<slug>.md`` с шапкой-атрибуцией (источник,
лицензия CC BY-SA 4.0, дата). Если заголовок не найден — ищет его через
поисковый API. Результат — вход для ``tools/graphrag_extract_sources.py``.

[en] Download topic source texts from Wikipedia (ru/en) for GraphRAG. For each
(language, title) fetch the plain-text article via the API and save it to
``Docs/knowledge_sources/<topic>/<slug>.md`` with an attribution header; missing
titles are resolved via the search API.

Usage:
    python3 tools/fetch_topic_sources.py --topic social_dynamics \
        --titles "ru:Социальная динамика;en:Cliodynamics;en:Opinion dynamics"
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

USER_AGENT = (
    "agi_evolution_knowledge_sources/1.0 "
    "(research knowledge-graph ingestion; contact: recettivo@gmail.com)"
)
LICENSE = "CC BY-SA 4.0 (Wikipedia)"
API = {"ru": "https://ru.wikipedia.org/w/api.php", "en": "https://en.wikipedia.org/w/api.php"}


_TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch", "ъ": "",
    "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}


def _slug(title: str) -> str:
    text = str(title or "").lower()
    text = "".join(_TRANSLIT.get(ch, ch) for ch in text)
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
    return text[:60] or "article"


def _get(url: str, timeout: int, retries: int) -> Optional[dict]:
    last: Optional[BaseException] = None
    for attempt in range(max(1, retries)):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.load(response)
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt + 1 >= max(1, retries):
                raise
            time.sleep(min(10.0, 1.5 * (2 ** attempt)))
    raise last if last else RuntimeError("unreachable")


def fetch_extract(lang: str, title: str, *, timeout: int, retries: int) -> Optional[Dict[str, str]]:
    """[ru] Получить ``{"title","extract","url"}`` статьи (или None)."""
    api = API.get(lang) or API["ru"]
    params = {
        "action": "query", "format": "json", "prop": "extracts",
        "explaintext": "1", "redirects": "1", "titles": title,
    }
    data = _get(api + "?" + urllib.parse.urlencode(params), timeout, retries)
    pages = data.get("query", {}).get("pages", {})
    for page in pages.values():
        if "missing" in page:
            return None
        extract = str(page.get("extract") or "")
        resolved = str(page.get("title") or title)
        if len(extract) < 200:
            return None
        url = api.rsplit("/api.php", 1)[0] + "/wiki/" + resolved.replace(" ", "_")
        return {"title": resolved, "extract": extract, "url": url}
    return None


def search_title(lang: str, query: str, *, timeout: int, retries: int) -> Optional[str]:
    """[ru] Найти наиболее подходящий заголовок статьи по запросу."""
    api = API.get(lang) or API["ru"]
    params = {"action": "query", "format": "json", "list": "search",
              "srsearch": query, "srlimit": "1"}
    data = _get(api + "?" + urllib.parse.urlencode(params), timeout, retries)
    hits = data.get("query", {}).get("search", [])
    return str(hits[0]["title"]) if hits else None


def build_document(topic: str, lang: str, role: str, fetched: Dict[str, str], retrieved: str) -> str:
    return (
        "<!--\n"
        f" Источник: {fetched['url']}\n"
        f" Лицензия: {LICENSE}\n"
        f" Язык: {lang}\n"
        f" Тема: {topic}\n"
        f" Роль: {role}\n"
        f" Получено: {retrieved}\n"
        " Назначение: исходный текст для извлечения узлов и рёбер графа знаний (GraphRAG).\n"
        "-->\n\n"
        f"# {fetched['title']}\n\n"
        f"{fetched['extract'].strip()}\n"
    )


def parse_titles(spec: str) -> List[Tuple[str, str, str]]:
    """[ru] Разобрать ``lang:Title[|role]`` через ``;``."""
    items: List[Tuple[str, str, str]] = []
    for chunk in str(spec or "").split(";"):
        chunk = chunk.strip()
        if not chunk:
            continue
        lang, _, rest = chunk.partition(":")
        role = ""
        if "|" in rest:
            rest, role = rest.split("|", 1)
        items.append((lang.strip() or "ru", rest.strip(), role.strip()))
    return items


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topic", required=True)
    parser.add_argument("--titles", required=True, help="lang:Title[|role];lang:Title;…")
    parser.add_argument("--out", default=str(ROOT / "Docs" / "knowledge_sources"))
    parser.add_argument("--timeout", type=int, default=40)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--delay", type=float, default=0.3)
    args = parser.parse_args(argv)

    out_dir = Path(args.out) / args.topic
    out_dir.mkdir(parents=True, exist_ok=True)
    retrieved = date.today().isoformat()
    items = parse_titles(args.titles)
    ok = 0
    for lang, title, role in items:
        fetched = None
        try:
            fetched = fetch_extract(lang, title, timeout=args.timeout, retries=args.retries)
            if fetched is None:
                alt = search_title(lang, title, timeout=args.timeout, retries=args.retries)
                if alt and alt != title:
                    fetched = fetch_extract(lang, alt, timeout=args.timeout, retries=args.retries)
                    if fetched is not None:
                        print(f"  [{lang}] «{title}» → найдено: «{fetched['title']}»")
        except Exception as exc:  # noqa: BLE001
            print(f"  ! [{lang}] {title}: {type(exc).__name__}: {exc}")
        if fetched is None:
            print(f"  - [{lang}] {title}: не найдено")
            continue
        path = out_dir / f"{lang}_{_slug(fetched['title'])}.md"
        path.write_text(build_document(args.topic, lang, role or title, fetched, retrieved),
                        encoding="utf-8")
        print(f"  + [{lang}] {fetched['title']} → {path.name} ({len(fetched['extract'])} симв.)")
        ok += 1
        time.sleep(max(0.0, args.delay))
    print(f"\nСохранено статей: {ok} из {len(items)} в {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
