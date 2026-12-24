#!/usr/bin/env python3
"""
[ru] GraphRAG-извлечение узлов и связей из PDF-описаний патентов на мосты.

Конвейер тот же, что и у scripts/graphrag_extract_sources.py, но источник —
PDF: файлы конвертируются в текст через ``pdftotext -layout`` (с кэшем), затем
для каждого фрагмента локальная OpenAI-совместимая LLM возвращает строгий JSON
``{"entities": [...], "relationships": [...]}``. Результат нормализуется,
объединяется в граф знаний (``KnowledgeGraph``) и сохраняется в JSON:
  * ``<out>`` — узлы и рёбра графа (sources + метрики);
  * ``<out>_extraction.json`` — объединённые сущности/связи с источниками.

Особенности:
  * извлечения кэшируются по файлу — прогон возобновляем;
  * типы узлов/связей ориентированы на конструкции мостов и их компоненты;
  * имена сущностей и связей приводятся к русскому языку.

[en] GraphRAG node/edge extraction from bridge-patent PDFs, reusing the same
pipeline as the source-text extractor: PDF -> text (pdftotext), local LLM ->
entities/relationships, normalize, merge into a KnowledgeGraph, save to JSON.

Usage:
    python scripts/graphrag_extract_bridges.py --dry-run --limit 1
    python scripts/graphrag_extract_bridges.py
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

# [ru] Переиспользуем весь конвейер извлечения из скрипта источников.
# [en] Reuse the whole extraction pipeline from the sources script.
import graphrag_extract_sources as gre  # noqa: E402

DEFAULT_SOURCES = ROOT / "Docs" / "bridges"

# [ru] Типы узлов и связей под конструкции мостов и их компоненты.
# [en] Node/edge types oriented at bridge structures and their components.
NODE_TYPE_VOCAB = (
    "bridge", "structure", "element", "part", "assembly", "support",
    "span", "foundation", "pylon", "abutment", "beam", "arch", "cable",
    "deck", "pier", "bearing", "joint", "material", "force", "process",
    "property", "device", "mechanism", "concept",
)
EDGE_TYPE_VOCAB = (
    "part_of", "has_part", "connected_to", "supports", "holds",
    "transfers_load", "transmits", "resists", "depends_on", "used_for",
    "uses", "used_in", "reinforces", "anchors", "causes", "produces",
    "converts", "at_location", "related_to",
)


def build_prompt(chunk: str) -> str:
    return (
        "Извлеки сущности и связи из текста описания патента на конструкцию "
        "моста и её компоненты. Пиши кратко, по-русски.\n"
        "Правила:\n"
        "- Имена — на русском (переведи, если текст английский), именительный "
        "падеж, 1–5 слов.\n"
        f'- "entities" (не более 16): {{"name": строка, '
        f'"type": одно из {list(NODE_TYPE_VOCAB)}, '
        '"description": ≤ 16 слов, "properties": 2–4 коротких свойства}}.\n'
        f'- "relationships" (не более 20): {{"source": имя, "target": имя, '
        f'"type": одно из {list(EDGE_TYPE_VOCAB)}, '
        '"description": ≤ 12 слов, "weight": 0..1}}.\n'
        "- source и target обязаны совпадать с именами из entities.\n"
        "- Оставляй только узлы и связи, относящиеся к реализации конструкции "
        "моста и её компонентов: элементы, опоры, пролёты, материалы, силы, "
        "способы соединения и монтажа. Только факты из текста, ничего не выдумывай.\n"
        'Ответь одним JSON: {"entities":[...],"relationships":[...]}\n\n'
        "ТЕКСТ:\n" + chunk
    )


# ------------------------------------------------------------------ PDF -> text
def ensure_pdftotext() -> None:
    from shutil import which

    if which("pdftotext") is None:
        raise SystemExit(
            "Не найден pdftotext (пакет poppler-utils). Установите:\n"
            "  sudo apt-get install -y poppler-utils"
        )


def pdf_to_text(pdf_path: Path, txt_cache_dir: Path, *, force: bool) -> str:
    txt_path = txt_cache_dir / (pdf_path.stem + ".txt")
    if txt_path.exists() and not force:
        return txt_path.read_text(encoding="utf-8")
    txt_path.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        ["pdftotext", "-layout", str(pdf_path), str(txt_path)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"pdftotext не смог обработать {pdf_path.name}: {result.stderr.strip()}")
    return txt_path.read_text(encoding="utf-8")


def slugify(name: str) -> str:
    slug = re.sub(r"[^\w.-]+", "_", name, flags=re.UNICODE).strip("_")
    return slug or "doc"


# [ru] Минимум символов: PDF без текстового слоя (скан) даёт почти пустой текст.
# [en] Minimum characters: a PDF without a text layer (scan) yields almost none.
MIN_TEXT_CHARS = 200


# ------------------------------------------------------------------ dedup
# [ru] Дедупликация морфологических вариантов одного узла (Ванта/Ванты,
# Горизонтальная распорка/Горизонтальные распорки). Лёгкий стеммер по
# окончаниям; ключ — все слова имени приведены к стемам, поэтому совпадают и
# прилагательные, и число.
# [en] Merge morphological variants of one node. A light suffix stemmer; the key
# stems every word, so adjective agreement and number both fold together.
_STEM_ENDINGS = (
    "ыми", "ими", "ого", "его", "ому", "ему", "ами", "ями", "ая", "яя",
    "ое", "ее", "ые", "ие", "ой", "ей", "ий", "ый", "ым", "им", "ом",
    "ем", "ах", "ях", "ов", "ев", "ью", "ия", "ии", "ья", "ье",
    "а", "я", "о", "е", "ы", "и", "у", "ю",
)


def _stem(token: str) -> str:
    token = token.lower().replace("ё", "е")
    if len(token) <= 4:
        return token
    for end in _STEM_ENDINGS:
        if token.endswith(end) and len(token) - len(end) >= 3:
            return token[: -len(end)]
    return token


def canonical_key(name: str) -> str:
    tokens = re.findall(r"[0-9a-zA-Zа-яА-ЯёЁ]+", name.lower().replace("ё", "е"))
    return " ".join(_stem(token) for token in tokens)


def dedup_extraction(merged: gre.Extraction) -> gre.Extraction:
    """[ru] Слить сущности с одинаковым ключом и перенаправить связи."""
    """[en] Merge entities sharing a key and redirect their relationships."""
    from collections import Counter

    groups: Dict[str, List[Dict[str, Any]]] = {}
    order: List[str] = []
    for entity in merged.entities:
        key = canonical_key(entity["name"])
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(entity)

    entities: List[Dict[str, Any]] = []
    remap: Dict[str, str] = {}
    for key in order:
        items = groups[key]
        counts = Counter(entity["name"] for entity in items)
        representative = max(counts.items(), key=lambda kv: (kv[1], len(kv[0])))[0]
        description = max((entity.get("description", "") for entity in items), key=len)
        properties: List[str] = []
        sources: List[str] = []
        node_type = "concept"
        for entity in items:
            for prop in entity.get("properties") or []:
                if prop not in properties:
                    properties.append(prop)
            for ref in entity.get("sources") or []:
                if ref not in sources:
                    sources.append(ref)
            if entity.get("node_type") and entity["node_type"] != "concept":
                node_type = entity["node_type"]
        entities.append({
            "name": representative,
            "node_type": node_type,
            "description": description,
            "properties": properties,
            "sources": sources,
        })
        for entity in items:
            remap[entity["name"].lower()] = representative

    relationships: List[Dict[str, Any]] = []
    seen: set = set()
    for rel in merged.relationships:
        source = remap.get(rel["source"].lower(), rel["source"])
        target = remap.get(rel["target"].lower(), rel["target"])
        if source.lower() == target.lower():
            continue
        edge_key = (source.lower(), target.lower(), rel["edge_type"])
        if edge_key in seen:
            continue
        seen.add(edge_key)
        item = dict(rel)
        item["source"] = source
        item["target"] = target
        relationships.append(item)

    return gre.Extraction(entities, relationships)


# ------------------------------------------------------------------ extraction
def extract_text(
    source: gre.SourceFile,
    *,
    base_url: str,
    model: str,
    chunk_size: int,
    overlap: int,
    timeout: int,
    max_tokens: int,
    no_think: bool,
    cache_path: Path,
    force: bool,
    verbose: bool,
) -> gre.Extraction:
    if cache_path.exists() and not force:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        if verbose:
            print(
                f"[cache] {source.slug}: {len(data.get('entities', []))} сущностей, "
                f"{len(data.get('relationships', []))} связей",
                flush=True,
            )
        return gre.Extraction(data.get("entities", []), data.get("relationships", []))

    chunks = gre.chunk_text(source.text, size=chunk_size, overlap=overlap)
    extraction = gre.Extraction()
    for chunk in chunks:
        t0 = time.time()
        content = gre.chat_content(
            base_url,
            model,
            build_prompt(chunk.text),
            timeout=timeout,
            max_tokens=max_tokens,
            no_think=no_think,
        )
        payload = gre.parse_extraction(content)
        entities = gre.normalize_entities(payload.get("entities"))
        names = {entity["name"] for entity in entities}
        relationships = gre.normalize_relationships(payload.get("relationships"), names)
        extraction.entities.extend(entities)
        extraction.relationships.extend(relationships)
        if verbose:
            print(
                f"    чанк {chunk.index + 1}/{len(chunks)}: "
                f"+{len(entities)} сущ, +{len(relationships)} связей "
                f"({time.time() - t0:.1f}s)",
                flush=True,
            )
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps(extraction.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return extraction


def graph_to_readable(graph: Any, *, graph_id: str, sources: List[Dict[str, Any]]) -> Dict[str, Any]:
    """[ru] Сериализовать граф в JSON с читаемыми именами на рёбрах."""
    """[en] Serialize the graph to JSON with readable names on edges."""
    names = {node.id: node.name for node in graph.nodes.values()}
    nodes = [node.to_dict() for node in graph.nodes.values()]
    edges: List[Dict[str, Any]] = []
    for edge in graph.edges.values():
        item = edge.to_dict()
        item["source_name"] = names.get(edge.source_id, edge.source_id)
        item["target_name"] = names.get(edge.target_id, edge.target_id)
        edges.append(item)
    return {
        "graph_id": graph_id,
        "sources": sources,
        "node_count": len(nodes),
        "edge_count": len(edges),
        "nodes": nodes,
        "edges": edges,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", default=str(DEFAULT_SOURCES))
    parser.add_argument("--cache-dir", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--graph-id", default="bridges")
    parser.add_argument("--base-url", default=gre.DEFAULT_BASE_URL)
    parser.add_argument("--model", default=gre.DEFAULT_MODEL)
    parser.add_argument("--chunk-size", type=int, default=20000)
    parser.add_argument("--overlap", type=int, default=400)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--max-tokens", type=int, default=6000)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--think", action="store_true", help="Включить рассуждения модели (медленно)")
    parser.add_argument("--force", action="store_true", help="Игнорировать кэш (PDF и извлечений)")
    parser.add_argument("--no-dedup", action="store_true", help="Не сливать морфологические варианты узлов")
    parser.add_argument("--quiet", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="Только извлечение, без итогового графа в <out>")
    args = parser.parse_args()

    ensure_pdftotext()

    sources_dir = Path(args.sources).resolve()
    cache_dir = Path(args.cache_dir).resolve() if args.cache_dir else sources_dir / "_extracted"
    out_path = Path(args.out).resolve() if args.out else cache_dir / "bridges_graph.json"
    txt_cache_dir = cache_dir / "txt"
    extract_cache_dir = cache_dir / args.graph_id

    if not sources_dir.is_dir():
        print(f"Каталог не найден: {sources_dir}", file=sys.stderr)
        return 1

    pdfs = sorted(sources_dir.glob("*.pdf"))
    if args.limit and args.limit > 0:
        pdfs = pdfs[: args.limit]
    if not pdfs:
        print(f"В {sources_dir} не найдено PDF-файлов.", file=sys.stderr)
        return 1

    model = args.model
    try:
        available = gre.list_models(args.base_url, timeout=10)
        if available and model not in available:
            print(f"[warn] модель {model} не найдена, использую {available[0]}", file=sys.stderr)
            model = available[0]
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] не удалось получить список моделей: {exc}", file=sys.stderr)

    print(
        f"PDF к обработке: {len(pdfs)}; модель: {model}; "
        f"кэш: {cache_dir}; цель graph_id={args.graph_id}"
    )

    verbose = not args.quiet
    sources_meta: List[Dict[str, Any]] = []
    source_files: List[gre.SourceFile] = []
    skipped: List[str] = []
    for pdf in pdfs:
        try:
            text = pdf_to_text(pdf, txt_cache_dir, force=args.force)
        except Exception as exc:  # noqa: BLE001
            print(f"[err ] {pdf.name}: не удалось извлечь текст: {exc}", file=sys.stderr)
            continue
        if len(text.strip()) < MIN_TEXT_CHARS:
            # [ru] Скан без текстового слоя: нужен OCR, иначе извлекать нечего.
            # [en] A scan without a text layer: OCR is required, nothing to extract.
            skipped.append(pdf.name)
            print(
                f"[skip] {pdf.name}: текстовый слой пуст ({len(text.strip())} симв.), "
                f"нужен OCR",
                file=sys.stderr,
            )
            continue
        slug = slugify(pdf.stem)
        source = gre.SourceFile(
            path=pdf,
            topic=args.graph_id,
            slug=slug,
            language="ru",
            source_url="",
            title=pdf.stem,
            text=text,
        )
        source_files.append(source)
        sources_meta.append({"file": pdf.name, "slug": slug, "chars": len(text)})

    if not source_files:
        print("Не удалось получить текст ни из одного PDF.", file=sys.stderr)
        return 1

    import concurrent.futures as futures
    import threading

    lock = threading.Lock()
    counter = {"done": 0}

    def process(source: gre.SourceFile) -> Optional[Tuple[gre.SourceFile, gre.Extraction]]:
        with lock:
            print(f"[start] {source.slug} ({len(source.text)} симв.)", flush=True)
        try:
            extraction = extract_text(
                source,
                base_url=args.base_url,
                model=model,
                chunk_size=args.chunk_size,
                overlap=args.overlap,
                timeout=args.timeout,
                max_tokens=args.max_tokens,
                no_think=not args.think,
                cache_path=extract_cache_dir / f"{source.slug}.json",
                force=args.force,
                verbose=verbose,
            )
        except Exception as exc:  # noqa: BLE001
            with lock:
                print(f"[err ] {source.slug}: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
            return None
        with lock:
            counter["done"] += 1
            print(
                f"[done {counter['done']}/{len(source_files)}] {source.slug}: "
                f"{len(extraction.entities)} сущ, {len(extraction.relationships)} связей",
                flush=True,
            )
        return (source, extraction)

    workers = max(1, int(args.workers))
    if workers == 1:
        results = [process(source) for source in source_files]
    else:
        with futures.ThreadPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(process, source_files))

    pairs: List[Tuple[gre.SourceFile, gre.Extraction]] = []
    errors = 0
    for result in results:
        if result is None:
            errors += 1
            continue
        pairs.append(result)

    merged = gre.merge_extractions(pairs)
    print(
        f"Объединено: {len(merged.entities)} сущностей, "
        f"{len(merged.relationships)} связей (ошибок: {errors})"
    )

    cache_dir.mkdir(parents=True, exist_ok=True)
    extraction_path = out_path.with_name(out_path.stem + "_extraction.json")
    extraction_path.write_text(
        json.dumps(merged.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Сущности/связи (сырые): {extraction_path}")

    if not args.no_dedup:
        before = len(merged.entities)
        merged = dedup_extraction(merged)
        print(
            f"Дедупликация узлов: {before} → {len(merged.entities)} "
            f"(связей {len(merged.relationships)})"
        )

    if args.dry_run:
        print("[dry-run] итоговый граф не записан.")
        return 0

    graph = gre.build_graph(merged, graph_id=args.graph_id)
    payload = graph_to_readable(graph, graph_id=args.graph_id, sources=sources_meta)
    out_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(
        f"Граф сохранён: {out_path} "
        f"({payload['node_count']} узлов, {payload['edge_count']} связей)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
