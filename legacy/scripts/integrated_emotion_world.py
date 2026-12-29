# scripts/integrated_emotion_world.py
"""
Интегрированная визуализация: мир + эмоции + интуиция бота.
Интуиция помогает боту предвидеть опасность на основе прошлого опыта.
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame
import numpy as np
import math
from typing import List, Dict, Any, Tuple, Optional
import warnings

warnings.filterwarnings('ignore')

from legacy.core.world import World
from legacy.core.individual import Individual
from legacy.core.genome import Genome
from legacy.core.objects import Food, Predator, GameObject
from legacy.core.emotions.emotion_system import EmotionSystem
from legacy.core.emotions.emotion_base import EmotionalEvent, EmotionalResponse, EmotionType


class IntegratedEmotionWorld:
    """
    Интегрированная визуализация: мир + эмоции + интуиция бота.
    """

    def __init__(self, world_size: int = 20, cell_size: int = 40):
        # Параметры мира
        self.world_size = world_size
        self.cell_size = cell_size

        # Инициализируем мир
        self.world = World(width=1200, height=800, world_size=world_size, cell_size=cell_size)

        # Создаем бота
        self.bot = Individual(x=0, z=0)

        # Создаем эмоциональную систему с интуицией
        self.emotion_system = EmotionSystem()
        self.bot.emotion_system = self.emotion_system

        # Создаем события и связи для эмоций
        self._create_emotion_events()

        # История эмоций и опыта
        self.emotion_history = []
        self.emotion_counts = {}
        self.intuition_warnings = []  # История предупреждений интуиции
        self.experience_count = 0  # Счетчик накопленного опыта

        # Цвета для эмоций
        self.emotion_colors = {
            'joy': '#FFD700',
            'sadness': '#4169E1',
            'anger': '#FF0000',
            'fear': '#8B008B',
            'surprise': '#FFA500',
            'disgust': '#228B22',
            'trust': '#00CED1',
            'anticipation': '#FF69B4',
            'love': '#FF1493',
            'resentment': '#8B0000',
            'hatred': '#000000',
        }

        # Заполняем мир объектами
        self._populate_world()

        # Инициализируем Pygame
        pygame.init()
        self.screen = pygame.display.set_mode((1600, 900))
        pygame.display.set_caption("Интегрированный мир: Ландшафт + Эмоции + Интуиция")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 18)
        self.tiny_font = pygame.font.Font(None, 14)

        print("✅ Интегрированная визуализация с интуицией инициализирована")
        print(f"   Объектов в мире: {len(self.world.objects)}")
        print("\n🧠 Бот теперь использует ИНТУИЦИЮ!")
        print("   - Опыт накапливается при взаимодействии с объектами")
        print("   - Интуиция предупреждает об опасности")
        print("   - Со временем бот становится умнее")

    def _create_emotion_events(self):
        """Создает события и связи для эмоциональной системы."""
        events_data = {
            'danger': {'desc': 'Опасность!', 'pattern': [0.9, 0.8, 0.1, 0.0, 0.0]},
            'success': {'desc': 'Успех!', 'pattern': [0.1, 0.0, 0.9, 0.8, 0.0]},
            'failure': {'desc': 'Неудача...', 'pattern': [0.0, 0.9, 0.8, 0.1, 0.0]},
            'food': {'desc': 'Еда!', 'pattern': [0.2, 0.0, 0.7, 0.6, 0.1]},
            'predator': {'desc': 'Хищник!', 'pattern': [0.9, 0.7, 0.1, 0.0, 0.2]},
            'fire': {'desc': 'Огонь!', 'pattern': [0.8, 0.9, 0.1, 0.0, 0.0]},
        }

        event_emotion_map = {
            'danger': EmotionType.FEAR,
            'success': EmotionType.JOY,
            'failure': EmotionType.SADNESS,
            'food': EmotionType.JOY,
            'predator': EmotionType.FEAR,
            'fire': EmotionType.FEAR,
        }

        for event_id, data in events_data.items():
            embedding = np.zeros(128)
            embedding[:len(data['pattern'])] = data['pattern']
            embedding += np.random.randn(128) * 0.05
            norm = np.linalg.norm(embedding) + 1e-8
            embedding = embedding / norm

            event = EmotionalEvent(
                id=event_id,
                description=data['desc'],
                timestamp=0,
                context={'type': event_id},
                participants=['bot'],
                embedding=embedding
            )

            self.emotion_system.engine.graph.add_event(event)

            main_emotion = event_emotion_map[event_id]
            self.emotion_system.engine.graph.add_event_emotion_link(
                event_id, main_emotion, probability=0.8, intensity_factor=1.0
            )

    def _populate_world(self):
        """Заполняет мир объектами."""
        # Еда
        food_positions = [(-5, 5), (5, -5), (-7, -7), (7, 7), (0, 10), (10, 0)]
        for x, z in food_positions[:4]:
            food = Food(x, z, name="apple", obj_type="food", smell="food_smell")
            food.active = True
            self.world.add_object(food)

        # Хищники
        predator_positions = [(6, 6), (-6, -6)]
        for x, z in predator_positions:
            predator = Predator(x, z, name="wolf", obj_type="predator", smell="predator_smell")
            predator.active = True
            self.world.add_object(predator)

        # Огонь
        fire_positions = [(-8, 8), (8, -8)]
        for x, z in fire_positions:
            fire = GameObject(x, z, obj_type="fire", temperature=800, size=1.0)
            fire.active = True
            self.world.add_object(fire)

    def _get_nearby_objects(self, x: float, z: float, radius: float = 3.0) -> List:
        """Возвращает список объектов рядом с позицией."""
        nearby = []
        for obj in self.world.objects:
            if hasattr(obj, 'active') and not obj.active:
                continue
            dist = np.sqrt((obj.x - x) ** 2 + (obj.z - z) ** 2)
            if dist < radius:
                nearby.append((obj, dist))
        return nearby

    def _get_event_from_position(self, x: float, z: float) -> Optional[str]:
        """Определяет событие на основе позиции бота."""
        nearby = self._get_nearby_objects(x, z, radius=2.0)

        for obj, dist in nearby:
            if hasattr(obj, 'type'):
                if obj.type == 'food':
                    return 'food'
                elif obj.type == 'predator':
                    return 'predator'
                elif obj.type == 'fire':
                    return 'fire'

        # Проверяем границы мира
        half = self.world_size // 2
        if abs(x) > half - 2 or abs(z) > half - 2:
            return 'danger'

        return None

    def _check_intuition(self, target_x: float, target_z: float) -> Optional[Dict]:
        """
        Проверяет интуицию для целевой позиции.
        Возвращает предупреждение, если цель опасна.
        """
        nearby = self._get_nearby_objects(target_x, target_z, radius=3.0)

        warnings = []

        for obj, dist in nearby:
            if not hasattr(obj, 'type'):
                continue

            # Создаем ситуацию для интуиции
            situation = f"вижу {obj.type} рядом"
            action = "пойти к цели"

            # Определяем возможные последствия
            if obj.type == 'predator':
                consequence = "волк напал"
                emotion = "страх"
                danger_level = 0.9
            elif obj.type == 'fire':
                consequence = "обжёгся"
                emotion = "страх"
                danger_level = 0.8
            else:
                continue

            # Проверяем интуицию
            prediction = self.emotion_system.intuition.predict_consequence(situation, action)

            if prediction and prediction['probability'] > 0.3:
                warnings.append({
                    'obj_type': obj.type,
                    'consequence': consequence,
                    'emotion': emotion,
                    'probability': prediction['probability'],
                    'confidence': prediction['confidence'],
                    'danger_level': danger_level,
                    'dist_to_target': dist
                })

        if warnings:
            # Сортируем по опасности
            warnings.sort(key=lambda x: x['danger_level'] * x['probability'], reverse=True)
            return warnings[0]

        return None

    def _process_emotion_and_learn(self):
        """Обрабатывает эмоции и обучает интуицию."""
        event_type = self._get_event_from_position(self.bot.x, self.bot.z)

        if event_type:
            event = self.emotion_system.engine.graph.events.get(event_type)
            if event:
                responses = self.emotion_system.process_sensory_input({
                    'vision': event.embedding[:64],
                    'sound': event.embedding[64:96],
                    'smell': event.embedding[96:128],
                    'context': {'type': event_type},
                    'participants': ['bot']
                })

                state = self.emotion_system.get_emotional_state()

                self.emotion_history.append({
                    'step': len(self.emotion_history),
                    'event_type': event_type,
                    'dominant': state['dominant_emotion'],
                    'intensity': state['intensity'],
                    'valence': state['valence'],
                    'arousal': state['arousal']
                })

                if state['dominant_emotion'] not in self.emotion_counts:
                    self.emotion_counts[state['dominant_emotion']] = 0
                self.emotion_counts[state['dominant_emotion']] += 1

                # ============================================================
                # ОБУЧЕНИЕ ИНТУИЦИИ НА ОПЫТЕ
                # ============================================================
                self.experience_count += 1

                if event_type == 'predator':
                    # Бот встретил хищника - негативный опыт
                    situation = "вижу хищника"
                    action = "подойти близко"
                    consequence = "хищник напал"
                    emotion = state['dominant_emotion']
                    self.emotion_system.intuition.learn_from_experience(
                        situation, action, consequence, emotion,
                        success=False, intensity=state['intensity']
                    )
                    print(f"🐺 Бот встретил хищника! Интуиция запомнила: опасно!")

                elif event_type == 'fire':
                    # Бот подошел к огню - негативный опыт
                    situation = "вижу огонь"
                    action = "подойти близко"
                    consequence = "обжёгся"
                    emotion = state['dominant_emotion']
                    self.emotion_system.intuition.learn_from_experience(
                        situation, action, consequence, emotion,
                        success=False, intensity=state['intensity']
                    )
                    print(f"🔥 Бот подошел к огню! Интуиция запомнила: обжигает!")

                elif event_type == 'food':
                    # Бот собрал еду - позитивный опыт
                    situation = "вижу еду"
                    action = "пойти за едой"
                    consequence = "собрал еду"
                    emotion = state['dominant_emotion']
                    self.emotion_system.intuition.learn_from_experience(
                        situation, action, consequence, emotion,
                        success=True, intensity=state['intensity']
                    )

                    # Собираем еду
                    for obj in self.world.objects:
                        if hasattr(obj, 'type') and obj.type == 'food':
                            if hasattr(obj, 'active') and obj.active:
                                dist = np.sqrt((obj.x - self.bot.x) ** 2 + (obj.z - self.bot.z) ** 2)
                                if dist < 1.5:
                                    obj.active = False
                                    print(f"🍎 Бот собрал еду! Интуиция запомнила: это хорошо!")
                                    break

    def _draw_emotion_dashboard(self, screen, x_offset: int):
        """Рисует панель эмоций с интуицией."""
        # Фон панели
        panel_rect = pygame.Rect(x_offset, 0, 400, 900)
        pygame.draw.rect(screen, (40, 40, 50), panel_rect)

        # Заголовок
        title = self.font.render("ЭМОЦИИ И ИНТУИЦИЯ", True, (255, 255, 255))
        screen.blit(title, (x_offset + 10, 10))

        # Текущее состояние
        if self.emotion_history:
            last = self.emotion_history[-1]

            # Текущая эмоция
            emotion_text = self.font.render("Текущая эмоция:", True, (200, 200, 200))
            screen.blit(emotion_text, (x_offset + 10, 50))

            color = self.emotion_colors.get(last['dominant'], (128, 128, 128))
            emotion_name = self.font.render(last['dominant'].upper(), True, color)
            screen.blit(emotion_name, (x_offset + 10, 80))

            # Интенсивность
            intensity_text = self.small_font.render(f"Интенсивность: {last['intensity']:.2f}", True, (200, 200, 200))
            screen.blit(intensity_text, (x_offset + 10, 115))

            # Валентность
            valence_text = self.small_font.render(f"Валентность: {last['valence']:.2f}", True, (200, 200, 200))
            screen.blit(valence_text, (x_offset + 10, 140))

            # Активация
            arousal_text = self.small_font.render(f"Активация: {last['arousal']:.2f}", True, (200, 200, 200))
            screen.blit(arousal_text, (x_offset + 10, 165))

            # Полоса интенсивности
            bar_rect = pygame.Rect(x_offset + 10, 190, 200, 20)
            pygame.draw.rect(screen, (60, 60, 70), bar_rect)
            fill_rect = pygame.Rect(x_offset + 10, 190, int(200 * last['intensity']), 20)
            pygame.draw.rect(screen, color, fill_rect)

        # ============================================================
        # ИНТУИТИВНЫЕ ПРЕДУПРЕЖДЕНИЯ
        # ============================================================
        y = 230
        intuition_title = self.small_font.render("🧠 ИНТУИЦИЯ:", True, (200, 200, 200))
        screen.blit(intuition_title, (x_offset + 10, y))
        y += 25

        # Проверяем интуицию для текущей позиции
        warning = self._check_intuition(self.bot.x, self.bot.z)

        if warning:
            # Показываем предупреждение
            warning_text = self.small_font.render(
                f"⚠️ {warning['consequence'].upper()}!",
                True, (255, 200, 0)
            )
            screen.blit(warning_text, (x_offset + 10, y))
            y += 25

            prob_text = self.tiny_font.render(
                f"Вероятность: {warning['probability']:.0%}  |  Уверенность: {warning['confidence']:.0%}",
                True, (200, 200, 200)
            )
            screen.blit(prob_text, (x_offset + 10, y))
            y += 25

            # Эмоция предупреждения
            emotion_color = self.emotion_colors.get(warning['emotion'], (128, 128, 128))
            emo_text = self.tiny_font.render(
                f"Эмоция: {warning['emotion']}",
                True, emotion_color
            )
            screen.blit(emo_text, (x_offset + 10, y))
            y += 25

            # Расстояние до опасности
            dist_text = self.tiny_font.render(
                f"Расстояние до опасности: {warning['dist_to_target']:.1f}",
                True, (200, 200, 200)
            )
            screen.blit(dist_text, (x_offset + 10, y))
            y += 30

            # Совет
            advice = self.small_font.render("💡 Лучше не ходить туда!", True, (255, 150, 150))
            screen.blit(advice, (x_offset + 10, y))
            y += 40
        else:
            safe_text = self.small_font.render("✅ Путь безопасен", True, (100, 200, 100))
            screen.blit(safe_text, (x_offset + 10, y))
            y += 30

        # Статистика интуиции
        memory_size = sum(len(v) for v in self.emotion_system.intuition.intuition_memory.values())
        exp_text = self.tiny_font.render(
            f"Опыт: {self.experience_count} событий  |  Память: {memory_size} ситуаций",
            True, (150, 150, 200)
        )
        screen.blit(exp_text, (x_offset + 10, y))
        y += 30

        # ============================================================
        # РАСПРЕДЕЛЕНИЕ ЭМОЦИЙ
        # ============================================================
        y += 10
        count_text = self.small_font.render("Распределение эмоций:", True, (200, 200, 200))
        screen.blit(count_text, (x_offset + 10, y))
        y += 25

        if self.emotion_counts:
            sorted_emotions = sorted(self.emotion_counts.items(), key=lambda x: x[1], reverse=True)
            for i, (emotion, count) in enumerate(sorted_emotions[:8]):
                color = self.emotion_colors.get(emotion, (128, 128, 128))

                name_text = self.tiny_font.render(f"{emotion}:", True, (200, 200, 200))
                screen.blit(name_text, (x_offset + 10, y + i * 20))

                bar_rect = pygame.Rect(x_offset + 100, y + i * 20 + 2, 150, 14)
                pygame.draw.rect(screen, (60, 60, 70), bar_rect)
                max_count = max(self.emotion_counts.values()) if self.emotion_counts else 1
                fill_rect = pygame.Rect(x_offset + 100, y + i * 20 + 2, int(150 * count / max_count), 14)
                pygame.draw.rect(screen, color, fill_rect)

                count_text = self.tiny_font.render(str(count), True, (200, 200, 200))
                screen.blit(count_text, (x_offset + 260, y + i * 20))

        # Общая статистика
        y = 550
        stats_text = self.small_font.render(f"Всего реакций: {len(self.emotion_history)}", True, (200, 200, 200))
        screen.blit(stats_text, (x_offset + 10, y))

        y += 25
        if self.emotion_history:
            unique = len(set([h['dominant'] for h in self.emotion_history]))
            stats_text = self.small_font.render(f"Уникальных эмоций: {unique}", True, (200, 200, 200))
            screen.blit(stats_text, (x_offset + 10, y))

        # Легенда объектов
        y = 630
        legend_text = self.small_font.render("Объекты в мире:", True, (200, 200, 200))
        screen.blit(legend_text, (x_offset + 10, y))

        objects_info = [
            ("🍎 Еда (радость)", (100, 200, 100)),
            ("🐺 Хищник (страх)", (200, 100, 100)),
            ("🔥 Огонь (страх)", (255, 150, 0)),
        ]

        for i, (name, color) in enumerate(objects_info):
            y_pos = y + 25 + i * 25
            color_rect = pygame.Rect(x_offset + 10, y_pos, 15, 15)
            pygame.draw.rect(screen, color, color_rect)
            text = self.tiny_font.render(name, True, (200, 200, 200))
            screen.blit(text, (x_offset + 30, y_pos))

        # Подсказка по управлению
        y = 740
        help_text = self.small_font.render("Управление:", True, (200, 200, 200))
        screen.blit(help_text, (x_offset + 10, y))

        controls = [
            "Стрелки - движение бота",
            "Space - сброс позиции",
            "A/D/W/S - камера",
            "Esc - выход"
        ]
        for i, ctrl in enumerate(controls):
            y_pos = y + 20 + i * 20
            text = self.tiny_font.render(ctrl, True, (150, 150, 150))
            screen.blit(text, (x_offset + 10, y_pos))

    def run(self):
        """Запускает интегрированную визуализацию."""
        running = True
        panel_offset = 1200

        # Режимы управления
        CAMERA_CONTROL = False  # По умолчанию управляем ботом

        while running:
            # Обработка событий
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    if event.key == pygame.K_SPACE:
                        self.bot.x = 0
                        self.bot.z = 0
                        # Восстанавливаем еду
                        for obj in self.world.objects:
                            if hasattr(obj, 'type') and obj.type == 'food':
                                obj.active = True
                        print("🔄 Позиция бота сброшена, еда восстановлена")
                    # Переключение режимов управления (Shift + C)
                    if event.key == pygame.K_c and (pygame.key.get_mods() & pygame.KMOD_SHIFT):
                        CAMERA_CONTROL = not CAMERA_CONTROL
                        if CAMERA_CONTROL:
                            print("🎥 Режим: УПРАВЛЕНИЕ КАМЕРОЙ (A/D/W/S)")
                        else:
                            print("🤖 Режим: УПРАВЛЕНИЕ БОТОМ (Стрелки)")
                if event.type == pygame.MOUSEWHEEL:
                    self.world.zoom += event.y * 0.1
                    self.world.zoom = max(0.2, min(3.0, self.world.zoom))

            # Получаем состояние клавиш
            keys = pygame.key.get_pressed()

            # ============================================================
            # УПРАВЛЕНИЕ КАМЕРОЙ (A/D/W/S) - всегда доступно
            # ============================================================
            speed = 0.3 / self.world.zoom
            if keys[pygame.K_w]:
                self.world.cam_x += math.sin(math.radians(self.world.yaw)) * speed
                self.world.cam_z += math.cos(math.radians(self.world.yaw)) * speed
            if keys[pygame.K_s]:
                self.world.cam_x -= math.sin(math.radians(self.world.yaw)) * speed
                self.world.cam_z -= math.cos(math.radians(self.world.yaw)) * speed
            if keys[pygame.K_a]:
                self.world.cam_x -= math.cos(math.radians(self.world.yaw)) * speed
                self.world.cam_z += math.sin(math.radians(self.world.yaw)) * speed
            if keys[pygame.K_d]:
                self.world.cam_x += math.cos(math.radians(self.world.yaw)) * speed
                self.world.cam_z -= math.sin(math.radians(self.world.yaw)) * speed

            # Поворот камеры (Q/E)
            if keys[pygame.K_q]:
                self.world.yaw -= 2.0
            if keys[pygame.K_e]:
                self.world.yaw += 2.0

            # Наклон камеры (R/F)
            if keys[pygame.K_r]:
                self.world.pitch += 1.0
            if keys[pygame.K_f]:
                self.world.pitch -= 1.0
            self.world.pitch = max(10.0, min(85.0, self.world.pitch))

            # ============================================================
            # УПРАВЛЕНИЕ БОТОМ (Стрелки) - только если не в режиме камеры
            # ============================================================
            dx, dz = 0, 0

            if not CAMERA_CONTROL:
                # Стрелки управляют ботом
                if keys[pygame.K_UP]:
                    dz = -0.3
                if keys[pygame.K_DOWN]:
                    dz = 0.3
                if keys[pygame.K_LEFT]:
                    dx = -0.3
                if keys[pygame.K_RIGHT]:
                    dx = 0.3

            # Двигаем бота
            if dx != 0 or dz != 0:
                new_x = self.bot.x + dx
                new_z = self.bot.z + dz
                half = self.world_size // 2
                if -half <= new_x <= half and -half <= new_z <= half:
                    self.bot.x = new_x
                    self.bot.z = new_z
                    self._process_emotion_and_learn()

            # Отрисовка
            self.screen.fill((30, 30, 30))
            self.world.draw(self.screen, self.bot)
            self._draw_emotion_dashboard(self.screen, panel_offset)

            # Подсказка внизу с текущим режимом
            mode_text = "🤖 БОТ" if not CAMERA_CONTROL else "🎥 КАМЕРА"
            help_text = self.tiny_font.render(
                f"Режим: {mode_text} | Стрелки-движение | A/D/W/S-камера | Shift+C-смена режима | Space-сброс | Esc-выход",
                True, (150, 150, 150)
            )
            self.screen.blit(help_text, (10, 880))

            pygame.display.flip()
            self.clock.tick(60)

        pygame.quit()

def main():
    print("=" * 60)
    print("ИНТЕГРИРОВАННАЯ ВИЗУАЛИЗАЦИЯ: МИР + ЭМОЦИИ + ИНТУИЦИЯ")
    print("=" * 60)
    print("\n🧠 Как работает интуиция:")
    print("  1. Бот накапливает опыт при взаимодействии с объектами")
    print("  2. Интуиция предупреждает о возможной опасности")
    print("  3. Со временем бот становится умнее и осторожнее")
    print("\nУправление:")
    print("  Стрелки - движение бота")
    print("  Space - сброс позиции и восстановление еды")
    print("  A/D/W/S - управление камерой")
    print("  Esc - выход")
    print("\n🍎 Собирайте еду - бот учится, что это хорошо!")
    print("🐺 Избегайте хищников - бот запоминает, что это опасно!")
    print("🔥 Огонь тоже опасен - бот запоминает!")

    visualizer = IntegratedEmotionWorld(world_size=20, cell_size=40)
    visualizer.run()

    print("\n✅ Визуализация завершена")


if __name__ == "__main__":
    main()
