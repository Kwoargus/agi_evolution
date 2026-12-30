#!/usr/bin/env python3
# tools/build_agi_articles_graph.py
"""
[ru] Сборка графа знаний из статей об AGI (docx).

Конвейер: ``.docx`` → текст (stdlib, без python-docx) → извлечение сущностей и
связей → граф знаний → JSON.

Два режима извлечения:
  * по умолчанию — детерминированный ``KnowledgeGraphRAG`` (шаблоны предложений;
    даёт «фразовые» узлы);
  * ``--llm`` — извлечение через локальную OpenAI-совместимую LLM (те же промпт и
    контракт ``{"entities":[],"relationships":[]}``, что в
    ``tools/graphrag_extract_sources.py``); качество заметно выше.

[en] Build a knowledge graph from AGI articles (docx): ``.docx`` -> text (stdlib)
-> entity/relation extraction -> knowledge graph -> JSON. Deterministic by
default; ``--llm`` uses a local OpenAI-compatible LLM (same prompt/contract as
``tools/graphrag_extract_sources.py``).

Usage:
    python3 tools/build_agi_articles_graph.py                 # determinants
    python3 tools/build_agi_articles_graph.py --llm \
        --base-url http://localhost:11434/v1 --model qwen2.5:7b
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent
for _path in (ROOT, TOOLS):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import graphrag_extract_sources as gre  # noqa: E402
from agi_evolution.knowledge.graphrag import KnowledgeGraphRAG  # noqa: E402

DEFAULT_SOURCES: Sequence[str] = (
    "Docs/О возможных путях разработки AGI КОНСТРУКЦИОННЫЙ подход.docx",
    "Docs/Структура подсистемы эмоционального восприятия и эмоционального реагирования в психике человека.docx",
    "Docs/Генерация гипотез новых знаний v0.1 20260711.docx",
    "Docs/Сознание как метамодель мира социума и себя в этом мире и в этом социуме v3.0. 261015.docx",
)
DEFAULT_OUT = ROOT / "data" / "knowledge" / "agi_articles_graph.json"
DEFAULT_BASE_URL = "http://localhost:11434/v1"
DEFAULT_MODEL = "qwen2.5:7b"


def docx_text(path: Path) -> str:
    """[ru] Текст из ``.docx`` (zip + XML, только стандартная библиотека)."""
    """[en] Text from ``.docx`` (zip + XML, standard library only)."""
    with zipfile.ZipFile(path) as archive:
        xml = archive.read("word/document.xml").decode("utf-8", "replace")
    paragraphs: List[str] = []
    for block in re.split(r"</w:p>", xml):
        pieces = re.findall(r"<w:t[^>]*>(.*?)</w:t>", block, re.S)
        text = "".join(pieces)
        text = re.sub(r"<[^>]+>", "", text)
        text = text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").strip()
        if text:
            paragraphs.append(text)
    return "\n".join(paragraphs)


def chunk_text(text: str, size: int = 3000, overlap: int = 300) -> List[str]:
    if size <= 0:
        return [text]
    chunks: List[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + size)
        chunks.append(text[start:end])
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def _resolve(name: str) -> Path:
    path = Path(name)
    return path if path.is_absolute() else ROOT / path


# ------------------------------------------------------------------ deterministic
def build_deterministic(files: Sequence[str], *, max_node_len: int) -> Tuple[Any, Dict[str, Any]]:
    rag = KnowledgeGraphRAG()
    stats: Dict[str, Any] = {"files": [], "chars": 0}
    for name in files:
        path = _resolve(name)
        if not path.is_file():
            stats["files"].append({"file": str(name), "error": "not found"})
            continue
        text = docx_text(path)
        records = rag.parse_text(text)
        rag.ingest_records(records)
        stats["chars"] += len(text)
        stats["files"].append(
            {
                "file": path.name,
                "chars": len(text),
                "nodes": sum(1 for r in records if r.get("kind") == "node"),
                "edges": sum(1 for r in records if r.get("kind") == "edge"),
            }
        )
    graph = rag.graph
    dropped = 0
    for node in list(graph.nodes.values()):
        label = str(getattr(node, "name", "") or "")
        if len(label) > max_node_len or len(label.split()) > 8:
            graph.nodes.pop(node.id, None)
            dropped += 1
    graph.edges = {
        eid: edge
        for eid, edge in graph.edges.items()
        if edge.source_id in graph.nodes and edge.target_id in graph.nodes
    }
    stats["dropped_phrase_nodes"] = dropped
    return graph, stats


# ---------------------------------------------------------------------- LLM
def build_llm(
    files: Sequence[str],
    *,
    base_url: str,
    model: str,
    chunk_size: int,
    overlap: int,
    timeout: int,
    max_tokens: int,
    limit: int,
    verbose: bool,
) -> Tuple[Any, Dict[str, Any]]:
    from agi_evolution.infrastructure.language.llm_client import OpenAICompatibleLLM

    client = OpenAICompatibleLLM(
        base_url=base_url,
        model=model,
        timeout=timeout,
        max_tokens=max_tokens,
        temperature=0.0,
        system_prompt=gre.SYSTEM_PROMPT,
        no_think=False,  # [ru] Ollama не любит лишних полей  [en] Ollama dislikes extra fields
    )

    entities: Dict[str, Dict[str, Any]] = {}
    relationships: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    stats: Dict[str, Any] = {"files": [], "chars": 0, "chunks": 0, "failed": 0}

    for name in files:
        path = _resolve(name)
        if not path.is_file():
            stats["files"].append({"file": str(name), "error": "not found"})
            continue
        text = docx_text(path)
        stats["chars"] += len(text)
        chunks = chunk_text(text, chunk_size, overlap)
        if limit:
            chunks = chunks[:limit]
        nodes_before, edges_before = len(entities), len(relationships)
        for index, chunk in enumerate(chunks):
            stats["chunks"] += 1
            try:
                content = client.generate(gre.build_prompt(chunk), {})
            except Exception as exc:  # noqa: BLE001
                stats["failed"] += 1
                if verbose:
                    print(f"    ! чанк {index + 1}: {type(exc).__name__}: {exc}")
                continue
            data = gre.parse_extraction(content)
            chunk_entities = gre.normalize_entities(data.get("entities"))
            known = {e["name"] for e in chunk_entities}
            chunk_rels = gre.normalize_relationships(data.get("relationships"), known)
            for entity in chunk_entities:
                entities.setdefault(entity["name"].lower(), entity)
            for rel in chunk_rels:
                key = (rel["source"].lower(), rel["target"].lower(), rel["edge_type"])
                relationships.setdefault(key, rel)
            if verbose:
                print(f"    чанк {index + 1}/{len(chunks)}: +{len(chunk_entities)} сущн., +{len(chunk_rels)} связей")
        stats["files"].append(
            {
                "file": path.name,
                "chars": len(text),
                "chunks": len(chunks),
                "nodes": len(entities) - nodes_before,
                "edges": len(relationships) - edges_before,
            }
        )

    rag = KnowledgeGraphRAG()
    rag.ingest_entities(list(entities.values()))
    rag.ingest_relationships(list(relationships.values()))
    return rag.graph, stats


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", default=list(DEFAULT_SOURCES))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--llm", action="store_true", help="извлечение через локальную LLM")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--chunk-size", type=int, default=3000)
    parser.add_argument("--overlap", type=int, default=300)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--max-tokens", type=int, default=1600)
    parser.add_argument("--limit", type=int, default=0, help="ограничить число чанков на файл (0 = все)")
    parser.add_argument("--max-node-len", type=int, default=70)
    parser.add_argument("--sample", type=int, default=10)
    parser.add_argument("-q", "--quiet", action="store_true")
    args = parser.parse_args(argv)

    files = args.files or list(DEFAULT_SOURCES)
    if args.llm:
        print(f"LLM-извлечение: {args.base_url} / {args.model}")
        graph, stats = build_llm(
            files,
            base_url=args.base_url,
            model=args.model,
            chunk_size=args.chunk_size,
            overlap=args.overlap,
            timeout=args.timeout,
            max_tokens=args.max_tokens,
            limit=args.limit,
            verbose=not args.quiet,
        )
    else:
        graph, stats = build_deterministic(files, max_node_len=args.max_node_len)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(graph.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== Граф знаний из статей AGI ===")
    for item in stats["files"]:
        if "error" in item:
            print(f"  ! {item['file']}: {item['error']}")
        else:
            extra = f", чанков {item['chunks']}" if "chunks" in item else ""
            print(f"  {item['file']}: {item['chars']} симв.{extra}, узлов {item['nodes']}, связей {item['edges']}")
    edge_types = dict(Counter(str(e.edge_type) for e in graph.edges.values()))
    print(
        f"\nитог: узлов {len(graph.nodes)}, связей {len(graph.edges)}"
        + (f", отброшено фразовых узлов {stats['dropped_phrase_nodes']}" if "dropped_phrase_nodes" in stats else "")
        + (f", ошибок чанков {stats['failed']}" if stats.get("failed") else "")
    )
    print("типы связей:", edge_types)
    print("пример узлов:", [n.name for n in list(graph.nodes.values())[: args.sample]])
    print(f"\nграф сохранён: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
