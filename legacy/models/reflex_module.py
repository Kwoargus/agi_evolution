# models/reflex_module.py
"""
Модуль рефлексов - быстрые реакции на стимулы.
"""

from typing import Dict, Any, Optional, List
from legacy.core.base_strategy import Perception, ActionSuggestion


class ReflexModule:
    """
    Модуль рефлексов бота.

    Рефлексы - это быстрые, автоматические реакции на внешние стимулы.
    Они имеют приоритет ниже инстинктов, но выше исследования.
    """

    def __init__(self, rules: Optional[List[Dict]] = None):
        """
        Инициализирует модуль рефлексов.

        Args:
            rules: Список правил рефлексов. Каждое правило - словарь с полями:
                - sense_type: тип сенсора ('smell', 'sound', 'vision', 'touch')
                - signal_type: тип сигнала ('food_smell', 'predator_smell', и т.д.)
                - signal_threshold: порог срабатывания (0.0 - 1.0)
                - action: действие ('grab', 'move_on', 'avoid')
                - priority: приоритет (чем выше, тем важнее)
        """
        self.rules = rules or []
        self._boost_factors: Dict[str, float] = {}  # {action_id: boost_multiplier}
        self._suppress_factors: Dict[str, float] = {}  # {action_id: suppress_multiplier}

    def get_best_action(self, perception: Perception, thresholds: Optional[Dict[str, float]] = None) -> Optional[ActionSuggestion]:
        """
        Возвращает лучшее действие на основе восприятия.

        Args:
            perception: Словарь с сенсорными данными
            thresholds: Пороги из генома {'food_smell': 0.3, ...}

        Returns:
            ActionSuggestion или None, если нет подходящего рефлекса
        """
        thresholds = thresholds or {}

        # Получаем boost-факторы
        boosts = self._boost_factors

        # Сортируем правила по приоритету (чем выше, тем важнее)
        sorted_rules = sorted(
            self.rules,
            key=lambda r: r.get('priority', 0),
            reverse=True
        )

        for rule in sorted_rules:
            sense_type = rule.get('sense_type')
            signal_type = rule.get('signal_type')

            # Получаем значение восприятия
            value = perception.get(sense_type, 0)
            if signal_type:
                value = perception.get(signal_type, value)

            # Если значение - строка, сравниваем по точному совпадению
            if isinstance(value, str):
                if signal_type and value == signal_type:
                    # Строковое совпадение
                    pass
                else:
                    continue
            else:
                # Числовое значение - проверяем порог
                # Получаем порог (сначала из thresholds, потом из rule)
                threshold = thresholds.get(sense_type, rule.get('signal_threshold', 0.5))

                # Применяем boost
                action = rule.get('action')
                if action in boosts:
                    threshold *= (1.0 / boosts[action])

                # Применяем подавление
                if action in self._suppress_factors:
                    threshold *= (1.0 / self._suppress_factors[action])

                # Проверяем
                if value <= threshold:
                    continue

            # Нашли подходящее правило
            action = rule.get('action')
            if action:
                priority = rule.get('priority', 1.0)
                if action in boosts:
                    priority *= boosts[action]
                if action in self._suppress_factors:
                    priority *= self._suppress_factors[action]

                return ActionSuggestion(
                    action_id=action,
                    priority=priority,
                    params=rule.get('params', {})
                )

        return None

    def add_rule(self, rule: Dict) -> None:
        """Добавляет новое правило рефлекса."""
        self.rules.append(rule)

    def remove_rule(self, rule_id: str) -> bool:
        """Удаляет правило по ID."""
        for i, rule in enumerate(self.rules):
            if rule.get('id') == rule_id:
                self.rules.pop(i)
                return True
        return False

    def boost_reflex(self, action_id: str, factor: float = 1.5) -> None:
        """
        Усиливает рефлекс (например, под влиянием эмоций).

        Args:
            action_id: ID действия
            factor: Множитель усиления (>1.0 усиливает)
        """
        self._boost_factors[action_id] = factor
        print(f"🔊 Рефлекс {action_id} усилен в {factor}x")

    def suppress_reflex(self, action_id: str, factor: float = 0.5) -> None:
        """
        Подавляет рефлекс.

        Args:
            action_id: ID действия
            factor: Множитель подавления (<1.0 подавляет)
        """
        self._suppress_factors[action_id] = factor
        print(f"🔇 Рефлекс {action_id} подавлен в {factor}x")

    def reset_boosts(self) -> None:
        """Сбрасывает все усиления и подавления."""
        self._boost_factors.clear()
        self._suppress_factors.clear()

    def get_rules(self) -> List[Dict]:
        """Возвращает все правила рефлексов."""
        return self.rules.copy()

    def get_boost_factors(self) -> Dict[str, float]:
        """Возвращает текущие факторы усиления."""
        return self._boost_factors.copy()

