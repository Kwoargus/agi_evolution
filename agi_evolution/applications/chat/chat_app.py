#!/usr/bin/env python3
# agi_evolution/applications/chat/chat_app.py
"""
[ru] Запускаемый CLI-чат с ботом.
[en] Runnable CLI chat with the bot.

Текстовое сообщение проходит конвейер:
эмоции (оценка + тон) -> мышление (знания) -> сознание (выбор/план, опыт) -> ответ.
По умолчанию используется офлайн-композитор (шаблонный); ключ ``--llm`` включает
LLM-композитор (OpenAI-совместимый сервер, ``--base-url``/``--model`` или
``AGI_LLM_BASE_URL``/``AGI_LLM_MODEL``).

[en] Each message runs the pipeline: emotions (appraisal + tone) -> thinking
(knowledge) -> consciousness (choice/plan, experience) -> reply. The offline
(template) composer is the default; ``--llm`` enables the LLM composer.

Usage:
    python3 -m agi_evolution.applications.chat.chat_app
    python3 -m agi_evolution.applications.chat.chat_app --knowledge none
    python3 -m agi_evolution.applications.chat.chat_app --once "как построить мост через реку?"
    python3 -m agi_evolution.applications.chat.chat_app --llm --base-url http://localhost:8080/v1
"""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

from agi_evolution.applications.chat.wiring import build_chat_session

EXIT_WORDS = {"выход", "exit", "quit", "q"}


def _configure_stdio() -> None:
    """[ru] Устойчивый ввод/вывод: не падать на не-UTF-8 байтах терминала.

    Кодировка потока не меняется, но ошибки декодирования/кодирования
    заменяются, а не роняют приложение (полезно для IDE-консолей и
    терминалов с не-UTF-8 локалью).

    [en] Robust stdio: do not crash on non-UTF-8 terminal bytes. The stream
    encoding is kept, but decode/encode errors are replaced rather than fatal
    (handy for IDE consoles and non-UTF-8 locales).
    """
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(errors="replace")
        except Exception:  # pragma: no cover - platform dependent
            pass


def format_trace(step) -> str:
    """[ru] Человекочитаемая трасса хода (эмоции/мышление/сознание)."""
    """[en] A human-readable turn trace (emotion/thinking/consciousness)."""
    lines = []
    emotion = step.emotion or {}
    if emotion.get("emotion"):
        lines.append(
            "  эмоция: {name} (инт {intensity}, вал {valence})".format(
                name=emotion.get("emotion"),
                intensity=emotion.get("intensity"),
                valence=emotion.get("valence"),
            )
        )
        boosted = [
            f"{row['kind']}×{row['factor']}"
            for row in (emotion.get("modulation") or [])
            if isinstance(row, dict) and float(row.get("factor", 1.0) or 1.0) > 1.0
        ]
        if boosted:
            lines.append("  влияние эмоции: " + ", ".join(boosted))

    thinking = step.thinking or {}
    if thinking.get("activated"):
        if thinking.get("analogies"):
            sources = [
                str((a or {}).get("source"))
                for a in thinking["analogies"]
                if isinstance(a, dict) and a.get("source")
            ]
            if sources:
                lines.append("  знания: " + "; ".join(sources))
        if thinking.get("questions"):
            lines.append("  вопрос: " + str(thinking["questions"][0]))

    knowledge = step.knowledge or {}
    best = knowledge.get("best")
    if isinstance(best, dict):
        mark = "релевантно" if knowledge.get("relevant") else "ниже порога"
        lines.append(
            f"  знания (ГЗ): {best.get('name')} "
            f"(релевантность {best.get('score')}, {mark})"
        )

    consciousness = step.consciousness or {}
    if "variants" in consciousness:
        variant = consciousness.get("best_variant") or {}
        lines.append(
            "  сознание: вариантов {n}, authorized={a}, выбор='{choice}'".format(
                n=len(consciousness.get("variants") or []),
                a=consciousness.get("authorized"),
                choice=(variant or {}).get("description"),
            )
        )
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser(description="CLI-чат с ботом")
    parser.add_argument("--bot-id", default="chat-bot")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--knowledge", choices=("articles", "seed", "db", "none"), default="articles",
                        help="источник знаний для мышления")
    parser.add_argument("--llm", action="store_true",
                        help="использовать LLM-композитор (OpenAI-совместимый сервер)")
    parser.add_argument("--base-url", default=None, help="URL LLM (по умолчанию из окружения)")
    parser.add_argument("--model", default=None, help="модель LLM (по умолчанию из окружения)")
    parser.add_argument("--no-trace", dest="trace", action="store_false",
                        help="не печатать трассу уровней")
    parser.add_argument("--once", default=None,
                        help="обработать одну реплику и выйти (для скриптов)")
    args = parser.parse_args(argv)

    session = build_chat_session(
        bot_id=args.bot_id,
        seed=args.seed,
        knowledge=args.knowledge,
        use_llm=args.llm,
        base_url=args.base_url,
        model=args.model,
    )

    if args.once is not None:
        reply = session.reply(args.once)
        if args.trace:
            trace = format_trace(session.steps[-1])
            if trace:
                print(trace)
        print(f"Бот: {reply.text}")
        return 0

    print("Чат с ботом. Введите сообщение ('выход' — завершить).")
    while True:
        try:
            text = input("Вы: ")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        except UnicodeError:
            print(
                "  (не удалось прочитать строку: терминал/консоль в не-UTF-8. "
                "Запустите в UTF-8-терминале или задайте "
                "PYTHONIOENCODING=utf-8 и LANG=C.UTF-8)"
            )
            continue
        text = str(text or "").strip()
        if not text:
            continue
        if text.lower() in EXIT_WORDS:
            break
        reply = session.reply(text)
        if args.trace:
            trace = format_trace(session.steps[-1])
            if trace:
                print(trace)
        print(f"Бот: {reply.text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
