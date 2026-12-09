#!/usr/bin/env python3
"""
[ru] Точка входа pygame-интерфейса Universe.

Запуск:
    python3 run_universe.py

Меню позволяет выбрать режим (тренировка, тестирование, демонстрация),
бота (нового или сохранённого), задачу и условия прохождения, а затем
открыть конструктор нового сценария или загрузить ранее сохранённый.
Во время работы доступны управление сценой и отдельные окна логов.
[en] Entry point for the pygame Universe interface.
"""

from __future__ import annotations

import sys


def main() -> int:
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
    UniverseApp().run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
