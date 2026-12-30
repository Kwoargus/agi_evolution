#!/usr/bin/env python3
"""
[ru] GraphRAG-извлечение узлов и связей из текстов-источников.

Читает тексты из ``Docs/knowledge_sources/**/*.md``, для каждого фрагмента
просит локальную OpenAI-совместимую LLM вернуть строгий JSON
``{"entities": [...], "relationships": [...]}``, объединяет результат в граф
знаний (``KnowledgeGraph``) и сохраняет его в PostgreSQL под заданным
``graph_id``.

Особенности:
  * извлечения кэшируются по файлу в ``_extracted/`` — прогон возобновляем;
  * имена сущностей и связей приводятся к русскому языку;
  * узлы получают описание, свойства (properties) и метаданные;
  * связи получают тип, описание, вес и метаданные.

[en] GraphRAG extraction of nodes/edges from the downloaded source texts using
a local OpenAI-compatible LLM, then persist the graph to PostgreSQL. Cached and
resumable.

Usage:
    python tools/graphrag_extract_sources.py --dry-run --limit 2
    python tools/graphrag_extract_sources.py --graph-id sailing
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agi_evolution.domain.entities.knowledge_graph import (  # noqa: E402
    KnowledgeEdge,
    KnowledgeGraph,
    KnowledgeNode,
    normalize_edge_type,
)
from agi_evolution.knowledge.graphrag import normalize_node_type  # noqa: E402

DEFAULT_SOURCES = ROOT / "Docs" / "knowledge_sources"
DEFAULT_BASE_URL = "http://localhost:8080/v1"
DEFAULT_MODEL = "qwen3.8-flash-next-iq3_xxs"

NODE_TYPE_VOCAB = (
    "device", "part", "mechanism", "process", "material", "substance",
    "force", "quantity", "phenomenon", "property", "vessel", "concept",
)
EDGE_TYPE_VOCAB = (
    "causes", "used_for", "part_of", "has_part", "uses", "depends_on",
    "connected_to", "supports", "stores", "related_to", "affects", "resists",
    "drives", "converts", "produces", "opposite_to",
)

SYSTEM_PROMPT = (
    "Ты извлекаешь структуру знаний из текста для графа знаний. "
    "Отвечай СТРОГО одним JSON-объектом без markdown, без комментариев и без пояснений."
)


def build_prompt(chunk: str) -> str:
    return (
        "Извлеки сущности и связи из текста ниже. Пиши кратко.\n"
        "Правила:\n"
        "- Имена — на русском (переведи, если текст английский), именительный падеж, 1–5 слов.\n"
        f'- "entities" (не более 14): {{"name": строка, "type": одно из {list(NODE_TYPE_VOCAB)}, '
        '"description": ≤ 14 слов, "properties": 2–4 коротких свойства}}.\n'
        f'- "relationships" (не более 18): {{"source": имя, "target": имя, '
        f'"type": одно из {list(EDGE_TYPE_VOCAB)}, "description": ≤ 12 слов, "weight": 0..1}}.\n'
        "- source и target обязаны совпадать с именами из entities.\n"
        "- ВСЕ имена, типы-подписи и описания — ТОЛЬКО на русском языке; "
        "китайские иероглифы и прочие не-русские символы запрещены (переводи на русский).\n"
        "- Только факты из текста. Ничего не выдумывай.\n"
        'Ответь одним JSON: {"entities":[...],"relationships":[...]}\n\n'
        "ТЕКСТ:\n" + chunk
    )


@dataclass
class SourceFile:
    path: Path
    topic: str
    slug: str
    language: str
    source_url: str
    title: str
    text: str


@dataclass
class Chunk:
    index: int
    text: str
    start: int


@dataclass
class Extraction:
    entities: List[Dict[str, Any]] = field(default_factory=list)
    relationships: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {"entities": self.entities, "relationships": self.relationships}


# --------------------------------------------------------------------- IO
def read_header(text: str) -> Dict[str, str]:
    header: Dict[str, str] = {}
    match = re.match(r"<!--(.*?)-->", text, re.DOTALL)
    if not match:
        return header
    for line in match.group(1).splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue
        key, value = line.split(":", 1)
        header[key.strip().lower()] = value.strip()
    return header


def load_sources(sources_dir: Path, only_topics: Sequence[str], only_slugs: Sequence[str]) -> List[SourceFile]:
    files: List[SourceFile] = []
    for path in sorted(sources_dir.rglob("*.md")):
        if path.name.startswith("_") or path.name == "README.md":
            continue
        topic = path.parent.name
        slug = path.stem
        if only_topics and topic not in only_topics:
            continue
        if only_slugs and slug not in only_slugs:
            continue
        raw = path.read_text(encoding="utf-8")
        header = read_header(raw)
        body = re.sub(r"<!--.*?-->", "", raw, count=1, flags=re.DOTALL).strip()
        title = ""
        for line in body.splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
                break
        files.append(SourceFile(
            path=path,
            topic=topic,
            slug=slug,
            language=header.get("язык", ""),
            source_url=header.get("источник", ""),
            title=title or slug,
            text=body,
        ))
    return files


def chunk_text(text: str, *, size: int, overlap: int) -> List[Chunk]:
    text = text.strip()
    if not text:
        return []
    chunks: List[Chunk] = []
    start = 0
    index = 0
    length = len(text)
    while start < length:
        end = min(length, start + size)
        if end < length:
            window = text[start:end]
            cut = max(window.rfind("\n\n"), window.rfind(". "), window.rfind("! "), window.rfind("? "))
            if cut > size * 0.5:
                end = start + cut + 1
        chunks.append(Chunk(index=index, text=text[start:end].strip(), start=start))
        index += 1
        if end >= length:
            break
        start = max(end - overlap, start + 1)
    return chunks


# --------------------------------------------------------------------- LLM
def list_models(base_url: str, timeout: int) -> List[str]:
    with urllib.request.urlopen(base_url.rstrip("/") + "/models", timeout=timeout) as response:
        data = json.load(response)
    return [str(item.get("id")) for item in data.get("data", []) if item.get("id")]


def chat_content(
    base_url: str,
    model: str,
    prompt: str,
    *,
    timeout: int,
    max_tokens: int,
    no_think: bool,
    attempts: int = 3,
) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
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
        # [ru] Отключаем «рассуждения» модели: для извлечения они не нужны и
        #     замедляют ответ в десятки раз.
        payload["chat_template_kwargs"] = {"enable_thinking": False}
        payload["reasoning_effort"] = "none"
    body = json.dumps(payload).encode("utf-8")
    last_error: Optional[BaseException] = None
    for attempt in range(max(1, attempts)):
        try:
            request = urllib.request.Request(
                url, data=body, headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = json.load(response)
            return str(data["choices"][0]["message"].get("content") or "")
        except Exception as exc:  # noqa: BLE001 - network/model dependent
            last_error = exc
            if attempt + 1 >= max(1, attempts):
                raise
            time.sleep(1.5 * (attempt + 1))
    raise last_error if last_error else RuntimeError("unreachable")


def _salvage_array(text: str, key: str) -> List[Any]:
    """Extract complete objects from a possibly truncated JSON array."""
    anchor = text.find(f'"{key}"')
    if anchor == -1:
        return []
    start = text.find("[", anchor)
    if start == -1:
        return []
    items: List[Any] = []
    depth = 0
    in_string = False
    escaped = False
    obj_start: Optional[int] = None
    for index in range(start + 1, len(text)):
        ch = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "{":
            if depth == 0:
                obj_start = index
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and obj_start is not None:
                fragment = text[obj_start:index + 1]
                try:
                    items.append(json.loads(fragment))
                except json.JSONDecodeError:
                    pass
                obj_start = None
        elif ch == "]" and depth == 0:
            break
    return items


def parse_extraction(content: str) -> Dict[str, Any]:
    """Parse the model output; tolerate code fences and truncated JSON."""
    text = str(content or "").strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            cleaned = re.sub(r",\s*([}\]])", r"\1", text[start:end + 1])
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                pass
    # [ru] Салваж усечённого ответа: собираем целые объекты по одному.
    return {
        "entities": _salvage_array(text, "entities"),
        "relationships": _salvage_array(text, "relationships"),
    }


def normalize_entities(raw: Any) -> List[Dict[str, Any]]:
    result: List[Dict[str, Any]] = []
    if not isinstance(raw, list):
        return result
    for item in raw:
        if not isinstance(item, dict):
            continue
        name = " ".join(str(item.get("name") or "").strip().split())
        if not name or len(name) > 80:
            continue
        props = item.get("properties") or []
        if isinstance(props, str):
            props = [p.strip() for p in re.split(r"[,;]", props) if p.strip()]
        props = [" ".join(str(p).split()) for p in props if str(p).strip()][:8]
        result.append({
            "name": name,
            "node_type": normalize_node_type(item.get("type")),
            "description": " ".join(str(item.get("description") or "").split()),
            "properties": props,
        })
    return result


def normalize_relationships(raw: Any, known_names: set) -> List[Dict[str, Any]]:
    result: List[Dict[str, Any]] = []
    if not isinstance(raw, list):
        return result
    lowered = {name.lower(): name for name in known_names}
    for item in raw:
        if not isinstance(item, dict):
            continue
        source = " ".join(str(item.get("source") or "").strip().split())
        target = " ".join(str(item.get("target") or "").strip().split())
        source = lowered.get(source.lower(), source)
        target = lowered.get(target.lower(), target)
        if not source or not target or source.lower() == target.lower():
            continue
        try:
            weight = float(item.get("weight", 0.6))
        except (TypeError, ValueError):
            weight = 0.6
        weight = max(0.0, min(1.0, weight))
        result.append({
            "source": source,
            "target": target,
            "edge_type": normalize_edge_type(item.get("type")),
            "description": " ".join(str(item.get("description") or "").split()),
            "weight": weight,
        })
    return result


# ---------------------------------------------------------------- extraction
def extract_file(
    source: SourceFile,
    *,
    base_url: str,
    model: str,
    chunk_size: int,
    overlap: int,
    timeout: int,
    max_tokens: int,
    no_think: bool,
    cache_dir: Path,
    force: bool,
    verbose: bool,
) -> Extraction:
    cache_path = cache_dir / source.topic / f"{source.slug}.json"
    if cache_path.exists() and not force:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        if verbose:
            print(f"[cache] {source.topic}/{source.slug}: "
                  f"{len(data.get('entities', []))} сущностей, "
                  f"{len(data.get('relationships', []))} связей")
        return Extraction(data.get("entities", []), data.get("relationships", []))

    chunks = chunk_text(source.text, size=chunk_size, overlap=overlap)
    extraction = Extraction()
    for chunk in chunks:
        t0 = time.time()
        content = chat_content(
            base_url, model, build_prompt(chunk.text),
            timeout=timeout, max_tokens=max_tokens, no_think=no_think,
        )
        payload = parse_extraction(content)
        entities = normalize_entities(payload.get("entities"))
        names = {entity["name"] for entity in entities}
        relationships = normalize_relationships(payload.get("relationships"), names)
        extraction.entities.extend(entities)
        extraction.relationships.extend(relationships)
        if verbose:
            print(
                f"    чанк {chunk.index + 1}/{len(chunks)}: "
                f"+{len(entities)} сущ, +{len(relationships)} связей "
                f"({time.time() - t0:.1f}s)"
            )
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps(extraction.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return extraction


def merge_extractions(extractions: Iterable[Tuple[SourceFile, Extraction]]) -> Extraction:
    merged = Extraction()
    by_name: Dict[str, Dict[str, Any]] = {}
    edge_seen: set = set()
    for source, extraction in extractions:
        for entity in extraction.entities:
            key = entity["name"].lower()
            entry = by_name.get(key)
            if entry is None:
                entry = dict(entity)
                entry["sources"] = []
                by_name[key] = entry
            if len(entity.get("description", "")) > len(entry.get("description", "")):
                entry["description"] = entity["description"]
            props = list(entry.get("properties") or [])
            for prop in entity.get("properties", []):
                if prop not in props:
                    props.append(prop)
            entry["properties"] = props
            ref = f"{source.topic}/{source.slug}"
            if ref not in entry["sources"]:
                entry["sources"].append(ref)
        for rel in extraction.relationships:
            key = (rel["source"].lower(), rel["target"].lower(), rel["edge_type"])
            if key in edge_seen:
                continue
            edge_seen.add(key)
            merged.relationships.append(dict(rel))
    merged.entities = list(by_name.values())
    return merged


def build_graph(
    merged: Extraction,
    *,
    existing: Optional[KnowledgeGraph] = None,
    graph_id: str,
) -> KnowledgeGraph:
    graph = existing if existing is not None else KnowledgeGraph()
    name_to_node: Dict[str, KnowledgeNode] = {}
    for entity in merged.entities:
        node = graph.ensure_node(
            entity["name"],
            entity.get("node_type") or "concept",
            entity.get("description") or "",
            entity.get("properties") or [],
            metadata={
                "source": "graphrag_extraction",
                "graph_id": graph_id,
                "topics": list(entity.get("sources") or []),
            },
        )
        name_to_node[entity["name"].lower()] = node
    for rel in merged.relationships:
        source_node = name_to_node.get(rel["source"].lower())
        target_node = name_to_node.get(rel["target"].lower())
        if source_node is None:
            source_node = graph.ensure_node(rel["source"], "concept", "")
            name_to_node[rel["source"].lower()] = source_node
        if target_node is None:
            target_node = graph.ensure_node(rel["target"], "concept", "")
            name_to_node[rel["target"].lower()] = target_node
        if source_node.id == target_node.id:
            continue
        graph.connect(
            source_node,
            target_node,
            rel["edge_type"],
            description=rel.get("description") or "",
            weight=float(rel.get("weight", 0.6)),
            metadata={"source": "graphrag_extraction", "graph_id": graph_id},
        )
    return graph


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", default=str(DEFAULT_SOURCES))
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--graph-id", default="sailing")
    parser.add_argument("--schema", default="agi_evolution")
    parser.add_argument("--chunk-size", type=int, default=12000)
    parser.add_argument("--overlap", type=int, default=500)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--max-tokens", type=int, default=6000)
    parser.add_argument("--think", action="store_true", help="Включить рассуждения модели (медленно)")
    parser.add_argument("--workers", type=int, default=4, help="Параллельных файлов")
    parser.add_argument("--only-topic", default="", help="Темы через запятую")
    parser.add_argument("--only-slug", default="", help="Файлы (slug) через запятую")
    parser.add_argument("--limit", type=int, default=0, help="Ограничить число файлов")
    parser.add_argument("--force", action="store_true", help="Не использовать кэш")
    parser.add_argument("--dry-run", action="store_true", help="Не сохранять в БД")
    parser.add_argument("--no-merge", action="store_true", help="Создать граф заново")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    sources_dir = Path(args.sources)
    cache_dir = sources_dir / "_extracted"
    only_topics = [t.strip() for t in args.only_topic.split(",") if t.strip()]
    only_slugs = [s.strip() for s in args.only_slug.split(",") if s.strip()]
    files = load_sources(sources_dir, only_topics, only_slugs)
    if args.limit and args.limit > 0:
        files = files[: args.limit]
    if not files:
        print("Не найдено текстов-источников.", file=sys.stderr)
        return 1

    model = args.model
    try:
        available = list_models(args.base_url, timeout=10)
        if available and model not in available:
            print(f"[warn] модель {model} не найдена, использую {available[0]}", file=sys.stderr)
            model = available[0]
    except Exception as exc:  # noqa: BLE001
        print(f"[warn] не удалось получить список моделей: {exc}", file=sys.stderr)

    print(f"Файлов к обработке: {len(files)}; модель: {model}; цель: graph_id={args.graph_id}")
    verbose = not args.quiet
    pairs: List[Tuple[SourceFile, Extraction]] = []
    errors = 0

    import threading
    import concurrent.futures as futures
    lock = threading.Lock()
    counter = {"done": 0}

    def process(source: SourceFile) -> Optional[Tuple[SourceFile, Extraction]]:
        with lock:
            print(f"[start] {source.topic}/{source.slug} ({len(source.text)} симв.)", flush=True)
        try:
            extraction = extract_file(
                source,
                base_url=args.base_url,
                model=model,
                chunk_size=args.chunk_size,
                overlap=args.overlap,
                timeout=args.timeout,
                max_tokens=args.max_tokens,
                no_think=not args.think,
                cache_dir=cache_dir,
                force=args.force,
                verbose=verbose,
            )
        except Exception as exc:  # noqa: BLE001
            with lock:
                print(f"[err ] {source.topic}/{source.slug}: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
            return None
        with lock:
            counter["done"] += 1
            print(
                f"[done {counter['done']}/{len(files)}] {source.topic}/{source.slug}: "
                f"{len(extraction.entities)} сущ, {len(extraction.relationships)} связей",
                flush=True,
            )
        return (source, extraction)

    workers = max(1, int(args.workers))
    if workers == 1:
        results = [process(source) for source in files]
    else:
        with futures.ThreadPoolExecutor(max_workers=workers) as executor:
            results = list(executor.map(process, files))

    for result in results:
        if result is None:
            errors += 1
            continue
        pairs.append(result)

    merged = merge_extractions(pairs)
    graph_json = cache_dir / "graph.json"
    graph_json.parent.mkdir(parents=True, exist_ok=True)
    graph_json.write_text(
        json.dumps(merged.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(
        f"Объединено: {len(merged.entities)} сущностей, "
        f"{len(merged.relationships)} связей"
    )

    existing = None
    if not args.no_merge:
        try:
            from agi_evolution.infrastructure.repositories.knowledge_graph_repository import (
                PostgresKnowledgeGraphRepository,
            )
            repo = PostgresKnowledgeGraphRepository(schema=args.schema)
            existing = repo.load_graph(args.graph_id)
            repo.close()
            if existing is not None:
                print(f"Загружен существующий граф {args.graph_id}: "
                      f"{len(existing.nodes)} узлов, {len(existing.edges)} связей")
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] не удалось загрузить граф {args.graph_id}: {exc}", file=sys.stderr)

    graph = build_graph(merged, existing=existing, graph_id=args.graph_id)
    print(f"Итоговый граф: {len(graph.nodes)} узлов, {len(graph.edges)} связей")

    if args.dry_run:
        out = cache_dir / f"graph_{args.graph_id}_dryrun.json"
        out.write_text(json.dumps(graph.to_dict(), ensure_ascii=False), encoding="utf-8")
        print(f"[dry-run] граф не сохранён; дамп: {out}")
        return 0

    from agi_evolution.infrastructure.repositories.knowledge_graph_repository import (
        PostgresKnowledgeGraphRepository,
    )
    repo = PostgresKnowledgeGraphRepository(schema=args.schema)
    try:
        repo.save_graph(graph, graph_id=args.graph_id)
    finally:
        repo.close()
    print(f"Граф сохранён в PostgreSQL: schema={args.schema}, graph_id={args.graph_id}")
    print(f"Ошибок при извлечении: {errors}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
