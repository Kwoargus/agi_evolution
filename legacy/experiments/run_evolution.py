# experiments/run_evolution.py (исправленный)
import sys
import os
from typing import List, Dict, Optional, Tuple, Any, Union

# Добавляем корневую директорию проекта в путь
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from legacy.core.world import World
from legacy.core.evolution import EvolutionEngine
from legacy.models.gan import GAN

if __name__ == "__main__":
    # Создаём мир
    world = World(width=800, height=600, world_size=20, cell_size=40)

    # Добавляем объекты в мир
    from legacy.core.objects import GameObject, Predator, Food

    # Добавляем огонь
    fire = GameObject(-5, -5, obj_type="fire", temperature=800, size=1.0)
    world.add_object(fire)

    # Добавляем хищника
    predator = Predator(5, 5, name="wolf", obj_type="predator", smell="predator_smell")
    world.add_object(predator)

    # Добавляем еду
    food1 = Food(-6, 6, name="apple", obj_type="food", smell="food_smell")
    food2 = Food(6, -6, name="apple", obj_type="food", smell="food_smell")
    world.add_object(food1)
    world.add_object(food2)

    # Инициализация движка с GAN
    engine = EvolutionEngine(
        world=world,
        population_size=15,
        generations=30,
        steps_per_episode=300,
        elite_count=3,
        mutation_rate=0.15,
        use_gan=True,  # Включаем GAN
        gan_training_epochs=3  # Количество эпох обучения GAN за поколение
    )

    # Запускаем эволюцию
    history = engine.run(save_to_db=True)
    print("Эволюция с GAN завершена.")
    print("История лучших фитнесов:", history)

    # Сохраняем состояние GAN
    if engine.gan:
        engine.gan.save_models('models/gan_evolution')
        print("GAN сохранён в models/gan_evolution_checkpoint.pth")

