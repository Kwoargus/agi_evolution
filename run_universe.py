#!/usr/bin/env python3
"""
[ru] Точка входа pygame-интерфейса Universe.

Запуск:
    python3 run_universe.py
    python3 run_universe.py --scenario "Тест7 укрытие" \\
        --bot 2393e2b8-602a-4eb2-9fd9-59d8a7d98ad6 --start

Меню позволяет выбрать режим (тренировка, тестирование, демонстрация),
бота (нового или сохранённого), задачу и условия прохождения, а затем
открыть конструктор нового сценария или загрузить ранее сохранённый.
Во время работы доступны управление сценой и отдельные окна логов.
[en] Entry point for the pygame Universe interface.
"""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="AGI Universe: сценарии и симуляция")
    parser.add_argument(
        "--scenario",
        help="id или название сохранённого сценария",
    )
    parser.add_argument(
        "--bot",
        help="id или ФИО сохранённого бота",
    )
    parser.add_argument(
        "--start",
        action="store_true",
        help="сразу запустить симуляцию после загрузки",
    )
    args = parser.parse_args(argv)

    try:
        from agi_evolution.applications.simulation.universe_app import UniverseApp
    except ModuleNotFoundError as exc:  # pragma: no cover - friendly guard
        if exc.name == "pygame":
            print(
                "Для графического интерфейса нужен pygame.\n"
                "Установите его командой:  python3 -m pip install pygame",
                file=sys.stderr,
            )
            return 1
        raise
    app = UniverseApp()
    if args.scenario or args.bot or args.start:
        try:
            app.load_saved_state(
                scenario=args.scenario,
                bot=args.bot,
                start=args.start,
            )
        except (OSError, ValueError, KeyError) as exc:
            print(f"Ошибка запуска: {exc}", file=sys.stderr)
            return 1
    app.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
