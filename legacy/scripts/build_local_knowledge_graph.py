# scripts/build_local_knowledge_graph.py
"""
Создает локальный граф знаний без внешних API.
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, Any
from legacy.core.knowledge.knowledge_node import KnowledgeNode
from legacy.core.knowledge.knowledge_edge import KnowledgeEdge, EdgeType
from legacy.core.knowledge.global_knowledge_graph import GlobalKnowledgeGraph
from legacy.db.knowledge_db import KnowledgeDB


class LocalKnowledgeBuilder:
    """
    Строитель локального графа знаний.
    """

    def __init__(self):
        self.graph = GlobalKnowledgeGraph()
        self.db = KnowledgeDB()

    def build(self):
        """Строит граф знаний."""
        print("=" * 60)
        print("🏗️ ПОСТРОЕНИЕ ЛОКАЛЬНОГО ГРАФА ЗНАНИЙ")
        print("=" * 60)

        # 1. Создаем узлы
        print("\n📦 Создание узлов...")
        self._create_nodes()

        # 2. Создаем связи
        print("\n🔗 Создание связей...")
        self._create_edges()

        # 3. Сохраняем в БД
        print("\n💾 Сохранение в БД...")
        self.graph.save_to_db()

        # 4. Выводим статистику
        stats = self.graph.get_statistics()
        print("\n" + "=" * 60)
        print("📊 СТАТИСТИКА ГРАФА ЗНАНИЙ")
        print("=" * 60)
        print(f"   Узлов: {stats['total_nodes']}")
        print(f"   Связей: {stats['total_edges']}")
        print(f"   Типы узлов: {stats['node_types']}")
        print("=" * 60)

        return self.graph

    def _create_nodes(self):
        """Создает узлы."""

        # Определяем данные узлов
        nodes_data = {
            # Физика и аэродинамика
            "air": {
                "type": "physical_object",
                "properties": ["gas", "fluid", "exerts_pressure", "invisible"],
                "desc": "Газообразное вещество, окружающее Землю"
            },
            "lift": {
                "type": "physical_concept",
                "properties": ["aerodynamic", "force", "upward"],
                "desc": "Аэродинамическая сила, направленная вверх"
            },
            "drag": {
                "type": "physical_concept",
                "properties": ["aerodynamic", "force", "resistance"],
                "desc": "Сила сопротивления движению в воздухе"
            },
            "thrust": {
                "type": "physical_concept",
                "properties": ["force", "forward", "propulsion"],
                "desc": "Сила, двигающая объект вперед"
            },

            # Материалы
            "metal": {
                "type": "material",
                "properties": ["solid", "conductive", "malleable", "strong"],
                "desc": "Твердый материал с высокой прочностью"
            },
            "wood": {
                "type": "material",
                "properties": ["solid", "light", "flammable", "workable"],
                "desc": "Природный материал из древесины"
            },

            # Аэродинамика
            "wing": {
                "type": "physical_object",
                "properties": ["aerodynamic", "curved", "creates_lift"],
                "desc": "Аэродинамическая поверхность для создания подъемной силы"
            },
            "airfoil": {
                "type": "physical_object",
                "properties": ["aerodynamic", "curved", "streamlined"],
                "desc": "Профиль крыла с особым изгибом"
            },

            # Двигатели
            "engine": {
                "type": "system",
                "properties": ["mechanical", "power_producing", "fuel_consuming"],
                "desc": "Устройство для преобразования энергии в механическую работу"
            },
            "propeller": {
                "type": "physical_object",
                "properties": ["rotating", "bladed", "thrust_producing"],
                "desc": "Устройство для создания тяги за счет вращения лопастей"
            },
            "piston": {
                "type": "physical_object",
                "properties": ["moving", "cylindrical", "compression"],
                "desc": "Деталь двигателя, совершающая возвратно-поступательное движение"
            },

            # Механизмы
            "wheel": {
                "type": "physical_object",
                "properties": ["rotating", "round", "load_bearing"],
                "desc": "Устройство для перемещения грузов"
            },
            "gear": {
                "type": "physical_object",
                "properties": ["toothed", "rotating", "transmits_power"],
                "desc": "Зубчатое колесо для передачи вращения"
            },
            "lever": {
                "type": "physical_object",
                "properties": ["rigid", "pivoting", "multiplies_force"],
                "desc": "Простой механизм для увеличения силы"
            },
            "spring": {
                "type": "physical_object",
                "properties": ["elastic", "stores_energy", "coiled"],
                "desc": "Упругий элемент для накопления энергии"
            },

            # Летательные аппараты
            "airplane": {
                "type": "system",
                "properties": ["flying", "fixed_wing", "heavier_than_air"],
                "desc": "Летательный аппарат тяжелее воздуха с неподвижным крылом"
            },
            "helicopter": {
                "type": "system",
                "properties": ["flying", "rotary_wing", "vertical_takeoff"],
                "desc": "Летательный аппарат с вращающимися крыльями"
            },
            "glider": {
                "type": "system",
                "properties": ["flying", "fixed_wing", "no_engine"],
                "desc": "Планер - летательный аппарат без двигателя"
            },
            "kite": {
                "type": "physical_object",
                "properties": ["tethered", "wind_powered", "heavier_than_air"],
                "desc": "Устройство, парящее в воздухе за счет набегающего потока"
            },
            "balloon": {
                "type": "physical_object",
                "properties": ["lighter_than_air", "gas_filled", "floats"],
                "desc": "Устройство, поднимающееся за счет газа легче воздуха"
            },
        }

        # Создаем узлы
        for name, data in nodes_data.items():
            node = KnowledgeNode(
                id=f"kb_{name}",
                name=name,
                node_type=data["type"],
                properties=data["properties"],
                description=data["desc"]
            )
            self.graph.add_node(node)
            print(f"   ✅ {name}: {data['type']}")

    def _create_edges(self):
        """Создает связи между узлами."""

        # Определяем связи (заменяем USES на RELATED_TO или CAUSES)
        edges_data = [
            # Аэродинамические связи
            ("wing", "air", EdgeType.RELATED_TO, 0.9, "Крыло взаимодействует с воздухом"),
            ("wing", "lift", EdgeType.CAUSES, 0.9, "Крыло создает подъемную силу"),
            ("wing", "airfoil", EdgeType.INSTANCE_OF, 0.8, "Крыло имеет профиль"),

            # Двигатель и пропеллер
            ("engine", "propeller", EdgeType.CONTAINS, 0.9, "Двигатель вращает пропеллер"),
            ("engine", "piston", EdgeType.CONTAINS, 0.8, "Двигатель имеет поршень"),
            ("propeller", "air", EdgeType.RELATED_TO, 0.9, "Пропеллер взаимодействует с воздухом"),
            ("propeller", "thrust", EdgeType.CAUSES, 0.9, "Пропеллер создает тягу"),

            # Самолет
            ("airplane", "wing", EdgeType.HAS_PART, 0.9, "У самолета есть крылья"),
            ("airplane", "engine", EdgeType.HAS_PART, 0.9, "У самолета есть двигатель"),
            ("airplane", "propeller", EdgeType.HAS_PART, 0.8, "У самолета есть пропеллер"),
            ("airplane", "lift", EdgeType.DEPENDS_ON, 0.9, "Самолет зависит от подъемной силы"),
            ("airplane", "thrust", EdgeType.DEPENDS_ON, 0.9, "Самолет зависит от тяги"),
            ("airplane", "air", EdgeType.RELATED_TO, 0.9, "Самолет летает в воздухе"),

            # Вертолет
            ("helicopter", "wing", EdgeType.HAS_PART, 0.8, "У вертолета есть несущий винт"),
            ("helicopter", "engine", EdgeType.HAS_PART, 0.9, "У вертолета есть двигатель"),

            # Планер
            ("glider", "wing", EdgeType.HAS_PART, 0.9, "У планера есть крылья"),
            ("glider", "air", EdgeType.RELATED_TO, 0.9, "Планер летает в воздухе"),

            # Воздушный змей
            ("kite", "air", EdgeType.RELATED_TO, 0.9, "Змей летает в воздухе"),
            ("kite", "lift", EdgeType.CAUSES, 0.8, "Змей создает подъемную силу"),

            # Воздушный шар
            ("balloon", "air", EdgeType.RELATED_TO, 0.9, "Шар летает в воздухе"),

            # Механизмы
            ("wheel", "lever", EdgeType.RELATED_TO, 0.7, "Колесо и рычаг - простые механизмы"),
            ("gear", "wheel", EdgeType.RELATED_TO, 0.8, "Шестерня - вид колеса"),
            ("spring", "engine", EdgeType.RELATED_TO, 0.6, "Пружина используется в двигателях"),
        ]

        # Создаем связи
        for source, target, edge_type, weight, desc in edges_data:
            source_id = f"kb_{source}"
            target_id = f"kb_{target}"

            # Проверяем, что оба узла существуют
            if self.graph.get_node(source_id) and self.graph.get_node(target_id):
                edge = KnowledgeEdge(
                    id=f"edge_{source}_{target}",
                    source_id=source_id,
                    target_id=target_id,
                    edge_type=edge_type,
                    weight=weight,
                    description=desc
                )
                self.graph.add_edge(edge)
                print(f"   ✅ {source} → {target} ({edge_type.value})")


def main():
    builder = LocalKnowledgeBuilder()
    graph = builder.build()

    print("\n🔍 ПРИМЕРЫ УЗЛОВ:")
    for name in ["air", "wing", "airplane", "engine"]:
        node = graph.get_node(f"kb_{name}")
        if node:
            print(f"\n   {name.upper()}:")
            print(f"      Тип: {node.node_type}")
            print(f"      Свойства: {node.properties[:5]}")

    print("\n🔗 ПРИМЕРЫ СВЯЗЕЙ:")
    airplane = graph.get_node("kb_airplane")
    if airplane:
        neighbors = graph.get_neighbors("kb_airplane")
        print(f"\n   Соседи 'airplane':")
        for neighbor in neighbors[:5]:
            print(f"      → {neighbor.name}")


if __name__ == "__main__":
    main()
