# core/individual.py
import uuid

import pygame
import math
from core.genome import Genome
from models.reflex_module import ReflexModule
from models.instinct_module import InstinctModule
from core.base_strategy import Perception, ActionSuggestion
import random
from collections import deque
from typing import List, Dict, Optional, Tuple, Any, Union
import numpy as np
from core.emotions.emotion_system import EmotionSystem
from core.emotions.emotion_base import EmotionType
from core.objects import Food, Predator
from core.consciousness import MetaModel
from db.consciousness_db import ConsciousnessDB


class Individual:
    def __init__(self, x=0, z=0, angle=0, move_delay=10, reflex_rules=None, instinct_patterns=None, genome=None, max_buffer_size=10000, bot_id: str = None):
        self.x = x
        self.z = z
        self.angle = angle
        self.body_w = 0.8
        self.body_d = 0.5
        self.body_h = 1.2
        self.head_r = 0.3

        if genome is None:
            genome = Genome({
                'move_delay': move_delay,
                'step_size': 1.0,
                'reflex_rules': reflex_rules if reflex_rules else [],
                'instinct_patterns': instinct_patterns if instinct_patterns else [],
                'max_steps': 2000
            })
        self.genome = genome

        self.fitness = 0.0
        self.alive = True
        self.step_size = 1.0
        self.directions = [(0, 1), (1, 0), (0, -1), (-1, 0)]
        self.dir_index = 0

        self.visited_nodes = [(self.x, self.z)]
        self.visited_edges = []
        self.visited_edges_set = set()
        self.frame_counter = 0
        self.move_delay = genome.get('move_delay', 10)
        self.max_steps = genome.get('max_steps', 2000)

        self.reflex_module = ReflexModule(
            reflex_rules if reflex_rules is not None else genome.get('reflex_rules', [])
        )
        self.instinct_module = InstinctModule(
            instinct_patterns if instinct_patterns is not None else genome.get('instinct_patterns', [])
        )

        self.nearby_object = None
        self.nearby_params = {}
        self.runaway_target = None
        self.awaiting_steps = 0
        self.moving = True
        self.max_buffer_size = max_buffer_size
        self.memory_buffer = deque(maxlen=self.max_buffer_size)
        self.runaway_attempts = 0

        self.food_collected = 0
        self.total_reward = 0.0
        self.reflex_stats = {}
        self.instinct_stats = {}
        self._has_reflex_action = False
        self._has_instinct_action = False

        self.emotion_system = EmotionSystem()
        self.emotions_enabled = False
        self.health = 100
        self.food_reserve = 0
        self.current_emotions = []

        self.meta_model = MetaModel(bot_id=str(id(self))[:8])
        self.consciousness_db = ConsciousnessDB()

        self.bot_id = bot_id or str(uuid.uuid4())[:8]
        self.meta_model = MetaModel(bot_id=self.bot_id)
        self.consciousness_db = ConsciousnessDB()
        loaded = self.consciousness_db.load(self.bot_id)

        # [ru] Пытаемся восстановить сознание из БД
        # [en] Try to restore consciousness from the DB
        loaded = self.consciousness_db.load(self.meta_model.bot_id)
        if loaded is not None:
            self.meta_model = loaded
            print(f"[ru] Сознание {self.meta_model.bot_id} восстановлено из БД "
                  f"(опыт: {len(self.meta_model.self_model.experiences)})")
        else:
            print(f"[ru] Новое сознание: {self.meta_model.bot_id}")
            print(f"[en] New consciousness: {self.meta_model.bot_id}")

    def setInform(self, obj):
        self.nearby_object = obj
        self.nearby_params = obj.get(['type', 'temperature', 'smell', 'sound', 'name'])

    def _add_edge(self, node1, node2):
        if node1 > node2:
            node1, node2 = node2, node1
        self.visited_edges_set.add((node1, node2))

    def _move_one_step(self, world):
        dx, dz = self.directions[self.dir_index]
        next_x = self.x + dx * self.step_size
        next_z = self.z + dz * self.step_size
        if world.is_within_world(next_x, next_z) and world.get_object_at(next_x, next_z) is None:
            self.visited_edges.append(((self.x, self.z), (next_x, next_z)))
            self._add_edge((self.x, self.z), (next_x, next_z))
            self.x, self.z = next_x, next_z
            self.visited_nodes.append((self.x, self.z))
            return True
        return False

    def _turn_right(self):
        self.dir_index = (self.dir_index + 1) % 4

    def execute_action(self, action, world, state):
        if action == 'move_on':
            self.dir_index = (self.dir_index + 2) % 4
            for _ in range(2):
                if not self._move_one_step(world):
                    break
        elif action == 'grab':
            self._grab_object(world, state)
        elif action == 'avoid':
            self._turn_right()
        else:
            print(f"Неизвестное действие: {action}")

    def _grab_object(self, world, state):
        if self.nearby_object is None:
            return False
        target_x = self.nearby_object.x
        target_z = self.nearby_object.z
        dx = target_x - self.x
        dz = target_z - self.z
        if abs(dx) > self.step_size or abs(dz) > self.step_size:
            return False
        world.remove_object(self.nearby_object)
        self.visited_edges.append(((self.x, self.z), (target_x, target_z)))
        self._add_edge((self.x, self.z), (target_x, target_z))
        self.x, self.z = target_x, target_z
        self.visited_nodes.append((self.x, self.z))
        self.food_collected += 1
        if self.health < 100:
            self.health = min(100, self.health + 10)
        else:
            self.food_reserve += 1
        reward = 10.0
        next_state = world.get_state(self)
        self.add_experience(state, 4, reward, next_state)
        self.total_reward += reward
        self.nearby_object = None
        self.nearby_params = {}
        return True

    def notify(self, event_type, data):
        if event_type == 'explosion':
            perception = Perception({
                'sound': data.get('sound'),
                'vision': data.get('vision'),
                'position': data.get('position')
            })
            suggestion = self.instinct_module.get_best_action(perception)
            if suggestion:
                self.execute_instinct(suggestion.action_id, data.get('position'))

    def execute_instinct(self, action_id, target_pos):
        if action_id == 'run_away':
            dx = self.x - target_pos[0]
            dz = self.z - target_pos[1]
            if abs(dx) >= abs(dz):
                dir_vec = (1, 0) if dx >= 0 else (-1, 0)
            else:
                dir_vec = (0, 1) if dz >= 0 else (0, -1)
            self.runaway_target = dir_vec
            self.awaiting_steps = 0
            self.moving = True

    def _update_runaway(self, world):
        dx, dz = self.runaway_target
        next_x = self.x + dx * self.step_size
        next_z = self.z + dz * self.step_size
        if not world.is_within_world(next_x, next_z):
            if self.awaiting_steps == 0:
                self.awaiting_steps = 200
            else:
                self.awaiting_steps -= 1
                if self.awaiting_steps <= 0:
                    self.runaway_target = None
                    self.moving = True
                    self.frame_counter = 0
            return
        if world.get_object_at(next_x, next_z) is None:
            self.runaway_attempts = 0
            self.visited_edges.append(((self.x, self.z), (next_x, next_z)))
            self._add_edge((self.x, self.z), (next_x, next_z))
            self.x, self.z = next_x, next_z
            self.visited_nodes.append((self.x, self.z))
            self.awaiting_steps = 0
            return
        self.runaway_attempts += 1
        if self.runaway_attempts > 5:
            if self.awaiting_steps == 0:
                self.awaiting_steps = 200
            else:
                self.awaiting_steps -= 1
                if self.awaiting_steps <= 0:
                    self.runaway_target = None
                    self.moving = True
                    self.frame_counter = 0
            return
        left = (dz, -dx)
        right = (-dz, dx)
        for (ndx, ndz) in [left, right]:
            nnext_x = self.x + ndx * self.step_size
            nnext_z = self.z + ndz * self.step_size
            if world.is_within_world(nnext_x, nnext_z) and world.get_object_at(nnext_x, nnext_z) is None:
                self.runaway_target = (ndx, ndz)
                self.runaway_attempts = 0
                self.visited_edges.append(((self.x, self.z), (nnext_x, nnext_z)))
                self._add_edge((self.x, self.z), (nnext_x, nnext_z))
                self.x, self.z = nnext_x, nnext_z
                self.visited_nodes.append((self.x, self.z))
                self.awaiting_steps = 0
                return
        if self.awaiting_steps == 0:
            self.awaiting_steps = 200
        else:
            self.awaiting_steps -= 1
            if self.awaiting_steps <= 0:
                self.runaway_target = None
                self.moving = True
                self.frame_counter = 0

    def _perceive_others(self, world):
        others = []
        if not hasattr(world, 'bots'):
            return others
        for other in world.bots:
            if other is not self and other.alive:
                dx = other.x - self.x
                dz = other.z - self.z
                dist = math.hypot(dx, dz)
                if dist < 10.0:
                    others.append({
                        'bot': other,
                        'distance': dist,
                        'health': other.health,
                        'food_reserve': other.food_reserve
                    })
        return others

    def _get_vision(self, world):
        vision = np.zeros(8)
        if self.nearby_object:
            vision[0] = 1.0
        return vision

    def _get_sound(self, world):
        return np.zeros(8)

    def _get_smell(self, world):
        smell = np.zeros(8)
        if self.nearby_params and 'smell' in self.nearby_params:
            smell[0] = 1.0
        return smell

    def _get_sensory_data(self, world) -> Dict:
        # Определяем описание события
        event_desc = "неизвестное событие"
        if self.nearby_object:
            if isinstance(self.nearby_object, Food):
                event_desc = "встреча с едой"
            elif isinstance(self.nearby_object, Predator):
                event_desc = "встреча с хищником"
            else:
                event_desc = self.nearby_params.get('type', 'неизвестный объект')
        else:
            # Проверяем, есть ли раненый бот поблизости
            other_bots = self._perceive_others(world)
            for bot_info in other_bots:
                if bot_info['health'] < 30 and bot_info['distance'] < 5.0:
                    event_desc = "встреча с раненым соплеменником"
                    break

        return {
            'vision': self._get_vision(world),
            'sound': self._get_sound(world),
            'smell': self._get_smell(world),
            'position': (self.x, self.z),
            'context': {
                'nearby_object': self.nearby_params,
                'visited_count': len(self.visited_nodes),
                'food_collected': self.food_collected,
                'other_bots': self._perceive_others(world),
                'event_description': event_desc
            }
        }

    def share_food(self, target_bot, amount=1):
        if self.food_reserve >= amount and target_bot.alive:
            self.food_reserve -= amount
            target_bot.food_reserve += amount
            target_bot.health = min(100, target_bot.health + 10)
            print(f"[ru] Бот поделился едой с {target_bot}")
            print(f"[en] Bot shared food with {target_bot}")
            return True
        return False

    def update(self, world):
        # ----- 1. Эмоции -----
        if self.emotions_enabled:
            sensory_data = self._get_sensory_data(world)
            self.current_emotions = self.emotion_system.process_sensory_input(sensory_data)

        if self.emotions_enabled:
            # self.current_emotions = self.emotion_system.process_sensory_input(sensory_data)
            if self.current_emotions:
                print(f"[DEBUG] Bot {id(self)} emotions: {[e.emotion_type.value for e in self.current_emotions]}")

        if self.emotions_enabled:
            sensory_data = self._get_sensory_data(world)
            self.current_emotions = self.emotion_system.process_sensory_input(sensory_data)
        else:
            sensory_data = self._get_sensory_data(world)

        # ----- 1.6. СОЗНАНИЕ: целеполагание -----
        self.meta_model.set_goal_from_principle({
            "health": self.health,
            "food_reserve": self.food_reserve,
        })

        # ----- 2.1. Эмпатия (активный поиск раненого) -----
        if self.emotions_enabled and self.food_reserve > 0:
            other_bots = self._perceive_others(world)
            for info in other_bots:
                if info['health'] < 30 and info['distance'] < 5.0:
                    # Если есть эмпатия или просто по умолчанию (если эмоция не сработала)
                    if self.current_emotions:
                        sympathy = next((e for e in self.current_emotions if e.emotion_type == EmotionType.EMPATHY), None)
                        if sympathy and sympathy.intensity > 0.5:
                            # Делимся едой, если рядом
                            if info['distance'] < 3.0:
                                if self.share_food(info['bot'], 1):
                                    sympathy.intensity *= 0.5
                                    break
                            else:
                                # Двигаемся к раненому боту
                                dx = info['bot'].x - self.x
                                dz = info['bot'].z - self.z
                                if abs(dx) > abs(dz):
                                    target_dir = (1 if dx > 0 else -1, 0)
                                else:
                                    target_dir = (0, 1 if dz > 0 else -1)
                                current_dir = self.directions[self.dir_index]
                                if current_dir != target_dir:
                                    for i, d in enumerate(self.directions):
                                        if d == target_dir:
                                            diff = (i - self.dir_index) % 4
                                            if diff <= 2:
                                                self.dir_index = (self.dir_index + diff) % 4
                                            else:
                                                self.dir_index = (self.dir_index - (4 - diff)) % 4
                                            break
                                self._move_one_step(world)
                                return  # выходим, чтобы не делать другие действия
                    else:
                        # Если эмоций нет, но мы видим раненого, всё равно помогаем (для демонстрации)
                        if info['distance'] < 3.0 and self.food_reserve > 0:
                            self.share_food(info['bot'], 1)
                            break

        # ----- 2.2. Эмпатия (делиться едой) -----
        if self.emotions_enabled and self.current_emotions:
            sympathy = next((e for e in self.current_emotions if e.emotion_type == EmotionType.EMPATHY), None)
            if sympathy and sympathy.intensity > 0.4 and self.food_reserve > 0:
                other_bots = self._perceive_others(world)
                for info in other_bots:
                    if info['health'] < 30 and info['distance'] < 3.0:
                        if self.share_food(info['bot'], 1):
                            sympathy.intensity *= 0.5
                            break

        # ----- 3. Инстинкты (убегание) -----
        if self.runaway_target:
            if self._is_safe(world):
                self.runaway_target = None
            else:
                self._update_runaway(world)
                self._has_instinct_action = True
                return

        # ----- 4. Избегание хищников (приоритет выше поиска еды) -----
        if not self.runaway_target:
            nearest_predator = None
            min_dist_pred = float('inf')
            for obj in world.objects:
                if isinstance(obj, Predator) and obj.active:
                    dx = obj.x - self.x
                    dz = obj.z - self.z
                    dist = math.hypot(dx, dz)
                    if dist < min_dist_pred:
                        min_dist_pred = dist
                        nearest_predator = obj

            if nearest_predator and min_dist_pred < 4.0:
                dx = self.x - nearest_predator.x
                dz = self.z - nearest_predator.z
                if abs(dx) > abs(dz):
                    target_dir = (1 if dx > 0 else -1, 0)
                else:
                    target_dir = (0, 1 if dz > 0 else -1)

                current_dir = self.directions[self.dir_index]
                if current_dir != target_dir:
                    for i, d in enumerate(self.directions):
                        if d == target_dir:
                            diff = (i - self.dir_index) % 4
                            if diff <= 2:
                                self.dir_index = (self.dir_index + diff) % 4
                            else:
                                self.dir_index = (self.dir_index - (4 - diff)) % 4
                            break

                if self._move_one_step(world):
                    # Проверяем столкновение с хищником
                    for obj in world.objects:
                        if isinstance(obj, Predator) and obj.active:
                            dx = obj.x - self.x
                            dz = obj.z - self.z
                            if abs(dx) < self.step_size and abs(dz) < self.step_size:
                                self.health -= 10
                                if self.health <= 0:
                                    self.alive = False
                                    print(f"[ru] Бот {self} убит хищником!")
                                    print(f"[en] Bot {self} killed by predator!")
                                if dx != 0 or dz != 0:
                                    self.x -= dx * 0.5
                                    self.z -= dz * 0.5
                                break
                    return

        # ----- 5. Активный поиск еды -----
        if not self.runaway_target:
            nearest_food = None
            min_dist = float('inf')
            for obj in world.objects:
                if isinstance(obj, Food) and obj.active:
                    dx = obj.x - self.x
                    dz = obj.z - self.z
                    dist = math.hypot(dx, dz)
                    if dist < min_dist:
                        min_dist = dist
                        nearest_food = obj

            if nearest_food and min_dist < 8.0:
                # Проверяем, нет ли хищника на пути к еде
                path_blocked = False
                for obj in world.objects:
                    if isinstance(obj, Predator) and obj.active:
                        dx = obj.x - nearest_food.x
                        dz = obj.z - nearest_food.z
                        if abs(dx) < 3.0 and abs(dz) < 3.0:
                            path_blocked = True
                            break
                if not path_blocked:
                    dx = nearest_food.x - self.x
                    dz = nearest_food.z - self.z
                    if abs(dx) > abs(dz):
                        target_dir = (1 if dx > 0 else -1, 0)
                    else:
                        target_dir = (0, 1 if dz > 0 else -1)

                    current_dir = self.directions[self.dir_index]
                    if current_dir != target_dir:
                        for i, d in enumerate(self.directions):
                            if d == target_dir:
                                diff = (i - self.dir_index) % 4
                                if diff <= 2:
                                    self.dir_index = (self.dir_index + diff) % 4
                                else:
                                    self.dir_index = (self.dir_index - (4 - diff)) % 4
                                break

                    self._move_one_step(world)
                    for (dx_ch, dz_ch) in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                        check_x = self.x + dx_ch * self.step_size
                        check_z = self.z + dz_ch * self.step_size
                        obj = world.get_object_at(check_x, check_z)
                        if obj and isinstance(obj, Food) and obj.active:
                            self.setInform(obj)
                            state = world.get_state(self)
                            self._grab_object(world, state)
                            break
                    return

        # ----- 6. Взаимодействие с хищниками (если уже рядом) -----
        for obj in world.objects:
            if isinstance(obj, Predator) and obj.active:
                dx = obj.x - self.x
                dz = obj.z - self.z
                dist = math.hypot(dx, dz)
                if dist < self.step_size + 0.5:  # если очень близко
                    self.health -= 5
                    if self.health <= 0:
                        self.alive = False
                        print(f"[ru] Бот {self} убит хищником!")
                        print(f"[en] Bot {self} killed by predator!")
                    # Отталкиваем от хищника
                    if dist > 0.1:
                        self.x -= dx / dist * self.step_size * 0.5
                        self.z -= dz / dist * self.step_size * 0.5
                    else:
                        # Если стоим на месте хищника, отодвигаемся случайно
                        self.x += random.choice([-1, 1]) * self.step_size
                        self.z += random.choice([-1, 1]) * self.step_size
                    break

        # ----- 7. Рефлексы -----
        state = world.get_state(self)
        dirs = [(0, 1), (1, 0), (0, -1), (-1, 0)]
        for (dx, dz) in dirs:
            check_x = self.x + dx * self.step_size
            check_z = self.z + dz * self.step_size
            obj = world.get_object_at(check_x, check_z)
            if obj:
                self.setInform(obj)
                perception = Perception(self.nearby_params.copy())
                thresholds = self.genome.get('reflex_thresholds', {})
                suggestion = self.reflex_module.get_best_action(perception, thresholds)
                # ----- 7.5. СОЗНАНИЕ: оценка и рефлексия -----
                if suggestion:  # если был рефлекс
                    context = {
                        "health": self.health,
                        "food_reserve": self.food_reserve,
                        "nearby_agents": self._perceive_others(world),
                        "danger_level": 0.5,
                    }
                    decisions = self.meta_model.evaluate_actions(
                        [suggestion.action_id, "убежать", "игнорировать"],
                        context,
                    )
                    best = self.meta_model.decide(decisions)
                    if best is None or best.action != suggestion.action_id:
                        # [ru] Сознание заблокировало рефлекс — не выполняем
                        # [en] Consciousness blocked the reflex — do not execute
                        return
                    # [ru] Записываем опыт
                    # [en] Record experience
                    self.meta_model.reflect(
                        event=f"событие: {self.nearby_params.get('type', 'unknown')}",
                        action=suggestion.action_id,
                        consequences="рефлекс сработал",
                        success=True,
                    )

                if suggestion:
                    self.execute_action(suggestion.action_id, world, state)
                    self._has_reflex_action = True
                    self._record_reflex_outcome(suggestion.action_id, True)
                    next_state = world.get_state(self)
                    self.add_experience(state, suggestion.action_id, 1.0, next_state)
                    return

        # ----- 8. Исследование -----
        self._explore(world)

        # ----- 9. СОЗНАНИЕ: периодическое сохранение -----
        if self.meta_model.step % 50 == 0 and self.meta_model.step > 0:
            self.consciousness_db.save(self.meta_model)

    def _is_safe(self, world):
        dirs = [(0, 1), (1, 0), (0, -1), (-1, 0)]
        for (dx, dz) in dirs:
            check_x = self.x + dx * self.step_size * 3
            check_z = self.z + dz * self.step_size * 3
            obj = world.get_object_at(check_x, check_z)
            if obj and hasattr(obj, 'danger_level') and obj.danger_level > 0.5:
                return False
        return True

    def _record_reflex_outcome(self, action_id, success):
        if action_id not in self.reflex_stats:
            self.reflex_stats[action_id] = {'success': 0, 'total': 0}
        self.reflex_stats[action_id]['total'] += 1
        if success:
            self.reflex_stats[action_id]['success'] += 1

    def _record_instinct_outcome(self, pattern_id, success):
        if pattern_id not in self.instinct_stats:
            self.instinct_stats[pattern_id] = {'success': 0, 'total': 0}
        self.instinct_stats[pattern_id]['total'] += 1
        if success:
            self.instinct_stats[pattern_id]['success'] += 1

    def get_reflex_success_rate(self, action_id):
        stats = self.reflex_stats.get(action_id, {'success': 0, 'total': 0})
        if stats['total'] == 0:
            return 0.0
        return stats['success'] / stats['total']

    def _explore(self, world):
        state = world.get_state(self)
        dirs = [(0, 1), (1, 0), (0, -1), (-1, 0)]
        candidates = []
        fallback = []
        for (dx, dz) in dirs:
            next_x = self.x + dx * self.step_size
            next_z = self.z + dz * self.step_size
            if not world.is_within_world(next_x, next_z):
                continue
            obj = world.get_object_at(next_x, next_z)
            if obj is not None:
                if isinstance(obj, Predator):
                    continue
                continue
            node1 = (self.x, self.z)
            node2 = (next_x, next_z)
            if node1 > node2:
                node1, node2 = node2, node1
            if (node1, node2) not in self.visited_edges_set:
                candidates.append((dx, dz))
            else:
                fallback.append((dx, dz))
        if candidates:
            dx, dz = random.choice(candidates)
            reward_step = 1.0
            action_idx = dirs.index((dx, dz))
        elif fallback:
            dx, dz = random.choice(fallback)
            reward_step = -0.1
            action_idx = dirs.index((dx, dz))
        else:
            self.alive = False
            reward_step = -1.0
            next_state = world.get_state(self)
            self.add_experience(state, 0, reward_step, next_state)
            self.total_reward += reward_step
            return
        next_x = self.x + dx * self.step_size
        next_z = self.z + dz * self.step_size
        self.visited_edges.append(((self.x, self.z), (next_x, next_z)))
        self._add_edge((self.x, self.z), (next_x, next_z))
        self.x, self.z = next_x, next_z
        self.visited_nodes.append((self.x, self.z))
        next_state = world.get_state(self)
        self.add_experience(state, action_idx, reward_step, next_state)
        self.total_reward += reward_step
        for (dx_check, dz_check) in dirs:
            check_x = self.x + dx_check * self.step_size
            check_z = self.z + dz_check * self.step_size
            obj = world.get_object_at(check_x, check_z)
            if obj:
                self.setInform(obj)
                perception = Perception(self.nearby_params.copy())
                thresholds = self.genome.get('reflex_thresholds', {})
                suggestion = self.reflex_module.get_best_action(perception, thresholds)
                if suggestion:
                    self.execute_action(suggestion.action_id, world, state)
                    self._has_reflex_action = True
                break
        if len(self.visited_nodes) > self.max_steps:
            self.alive = False

    def calculate_fitness(self):
        visited_score = len(self.visited_nodes) * 1.0
        food_score = self.food_collected * 10.0
        survival_score = 50.0 if self.alive else 0.0
        unique_nodes = len(set(self.visited_nodes))
        repeat_penalty = (len(self.visited_nodes) - unique_nodes) * 0.5
        diversity_bonus = unique_nodes * 0.1
        return max(0, visited_score + food_score + survival_score - repeat_penalty + diversity_bonus)

    def draw_path(self, screen, world_to_screen_func):
        if not self.visited_edges:
            return
        for (x1, z1), (x2, z2) in self.visited_edges:
            p1 = world_to_screen_func(x1, z1, 0.1)
            p2 = world_to_screen_func(x2, z2, 0.1)
            pygame.draw.line(screen, (0, 255, 0), p1, p2, 3)

    def draw(self, screen, world_to_screen_func, scale):
        self.draw_path(screen, world_to_screen_func)
        cx, cz = self.x, self.z
        ang_rad = math.radians(self.angle)

        def rotate_point(lx, lz):
            rx = lx * math.cos(ang_rad) - lz * math.sin(ang_rad)
            rz = lx * math.sin(ang_rad) + lz * math.cos(ang_rad)
            return cx + rx, cz + rz

        corners_local = [
            (-self.body_w / 2, -self.body_d / 2),
            (self.body_w / 2, -self.body_d / 2),
            (self.body_w / 2, self.body_d / 2),
            (-self.body_w / 2, self.body_d / 2)
        ]
        corners_world = [rotate_point(lx, lz) for (lx, lz) in corners_local]
        base_points = [world_to_screen_func(wx, wz, 0) for (wx, wz) in corners_world]
        top_points = [world_to_screen_func(wx, wz, self.body_h) for (wx, wz) in corners_world]
        pygame.draw.polygon(screen, (0, 150, 200), top_points)
        for i in range(4):
            j = (i + 1) % 4
            pts = [base_points[i], base_points[j], top_points[j], top_points[i]]
            pygame.draw.polygon(screen, (0, 100, 150), pts)
        pygame.draw.polygon(screen, (0, 80, 120), base_points)
        head_offset_z = 0.2
        head_x, head_z = rotate_point(0, head_offset_z)
        head_y = self.body_h + self.head_r * 0.8
        head_screen = world_to_screen_func(head_x, head_z, head_y)
        rad_px = int(self.head_r * scale)
        if rad_px > 1:
            pygame.draw.circle(screen, (255, 200, 150), head_screen, rad_px)
        if self.emotions_enabled and self.current_emotions:
            dominant = max(self.current_emotions, key=lambda x: x.intensity)
            pos = world_to_screen_func(self.x, self.z, self.body_h + 1.0)
            font = pygame.font.Font(None, 24)
            text = font.render("EMO", True, (255, 255, 0))
            # text = font.render(dominant.emotion_type.value[:3].upper(), True, (255, 255, 0))
            screen.blit(text, (pos[0] - 20, pos[1] - 30))

    def reset(self, start_x=0, start_z=0):
        self.x = start_x
        self.z = start_z
        self.visited_nodes = [(self.x, self.z)]
        self.visited_edges = []
        self.visited_edges_set = set()
        self.frame_counter = 0
        self.runaway_target = None
        self.awaiting_steps = 0
        self.moving = True
        self.alive = True
        self.nearby_object = None
        self.nearby_params = {}
        self.fitness = 0.0
        self.dir_index = 0

    def evaluate(self, world, max_steps=500):
        self.reset()
        for _ in range(max_steps):
            if not self.alive:
                break
            self.update(world)
        self.fitness = self.calculate_fitness()
        return self.fitness

    def add_experience(self, state, action, reward, next_state):
        self.memory_buffer.append((state, action, reward, next_state))
        if len(self.memory_buffer) > self.max_buffer_size:
            self.memory_buffer.pop(0)

    def get_experiences(self):
        data = list(self.memory_buffer)
        self.memory_buffer.clear()
        return data
