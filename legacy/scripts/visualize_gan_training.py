# scripts/visualize_gan_training.py
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import matplotlib.pyplot as plt
import matplotlib.animation as animation
import numpy as np
from legacy.models.gan import GAN
import torch
from typing import List, Dict, Optional, Tuple, Any, Union


class GANTrainingVisualizer:
    """
    Визуализатор процесса обучения GAN в реальном времени.
    """

    def __init__(self, gan: GAN, save_path: str = 'gan_training.gif'):
        self.gan = gan
        self.save_path = save_path
        self.fig, self.axes = None, None
        self.frame_count = 0

        # Храним данные для графиков
        self.g_losses = []
        self.d_losses = []
        self.scores = []

    def setup_plot(self):
        """Настраивает окна для визуализации."""
        self.fig, self.axes = plt.subplots(2, 2, figsize=(15, 10))
        self.fig.suptitle('GAN Training Visualization', fontsize=16)

        # 1. Потери - настройка
        ax_loss = self.axes[0, 0]
        ax_loss.set_title('Generator & Discriminator Losses')
        ax_loss.set_xlabel('Iteration')
        ax_loss.set_ylabel('Loss')
        ax_loss.grid(True)
        ax_loss.set_xlim(0, 100)
        ax_loss.set_ylim(0, 2.5)

        # 2. Оценки паттернов
        ax_scores = self.axes[0, 1]
        ax_scores.set_title('Pattern Quality Scores')
        ax_scores.set_xlabel('Pattern #')
        ax_scores.set_ylabel('Score')
        ax_scores.set_ylim(0, 1)
        ax_scores.grid(True)

        # 3. Тепловая карта паттернов
        self.axes[1, 0].set_title('Generated Patterns (Heatmap)')
        self.axes[1, 0].set_xlabel('Pattern Dimension')
        self.axes[1, 0].set_ylabel('Pattern #')

        # 4. Статистика
        self.axes[1, 1].set_title('GAN Statistics')
        self.axes[1, 1].axis('off')

        plt.tight_layout()

    def update_loss_plot(self):
        """Обновляет график потерь."""
        ax = self.axes[0, 0]
        ax.clear()

        # Получаем потери из GAN
        g_losses = self.gan.generator_losses
        d_losses = self.gan.discriminator_losses

        # Настройка осей
        ax.set_title('Generator & Discriminator Losses')
        ax.set_xlabel('Iteration')
        ax.set_ylabel('Loss')
        ax.grid(True)

        # Проверяем, есть ли данные
        if g_losses and len(g_losses) > 0:
            print(f"  [DEBUG] Обновление графика: G_losses={len(g_losses)}, D_losses={len(d_losses) if d_losses else 0}")

            # Показываем последние 200 точек для производительности
            if len(g_losses) > 200:
                x_data = list(range(len(g_losses) - 200, len(g_losses)))
                g_show = g_losses[-200:]
                d_show = d_losses[-200:] if d_losses else []
            else:
                x_data = list(range(len(g_losses)))
                g_show = g_losses
                d_show = d_losses if d_losses else []

            # Рисуем линии
            ax.plot(x_data, g_show, label='Generator', color='blue', alpha=0.7, linewidth=1.5)
            if d_show:
                ax.plot(x_data, d_show, label='Discriminator', color='red', alpha=0.7, linewidth=1.5)

            # Настраиваем масштаб
            if g_show:
                ax.set_xlim(0, max(len(g_show) + 10, 50))
                all_values = g_show + (d_show if d_show else [])
                if all_values:
                    max_val = max(all_values)
                    min_val = min(all_values)
                    y_max = max(max_val * 1.2, 0.5)
                    y_min = max(min_val * 0.8, 0)
                    ax.set_ylim(y_min, min(y_max, 5.0))

            # Легенда
            if d_show:
                ax.legend(loc='upper right')
            else:
                ax.legend(loc='upper right')

            # Добавляем текущие значения
            if g_show:
                last_g = g_show[-1]
                last_d = d_show[-1] if d_show else 0
                ax.text(0.02, 0.95, f'G: {last_g:.4f} | D: {last_d:.4f} | Steps: {len(g_losses)}',
                        transform=ax.transAxes, verticalalignment='top',
                        fontsize=10, fontweight='bold',
                        bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.7))
        else:
            # Если данных нет, показываем сообщение
            ax.text(0.5, 0.5, 'Waiting for data...\n(Need at least 1 training step)',
                    ha='center', va='center', transform=ax.transAxes,
                    fontsize=12, color='gray')

    def update_scores_plot(self):
        """Обновляет график оценок паттернов."""
        ax = self.axes[0, 1]
        ax.clear()

        # Получаем оценки из репозитория
        scores = self.gan.pattern_repository.scores if hasattr(self.gan, 'pattern_repository') else []

        ax.set_title('Pattern Quality Scores')
        ax.set_xlabel('Pattern #')
        ax.set_ylabel('Score')
        ax.set_ylim(0, 1)
        ax.grid(True)

        if scores:
            # Показываем последние 50 оценок
            scores_show = scores[-50:]
            x_data = list(range(len(scores_show)))

            ax.bar(x_data, scores_show, color='green', alpha=0.7, width=0.8)
            ax.axhline(y=0.7, color='red', linestyle='--', label='Quality threshold (0.7)', linewidth=1.5)
            ax.axhline(y=0.5, color='orange', linestyle='--', label='Min threshold (0.5)', alpha=0.5, linewidth=1)

            # Статистика
            avg_score = np.mean(scores_show)
            best_score = max(scores_show)
            ax.text(0.02, 0.95, f'Avg: {avg_score:.3f} | Best: {best_score:.3f} | Count: {len(scores)}',
                    transform=ax.transAxes, verticalalignment='top',
                    fontsize=9, fontweight='bold',
                    bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.7))
            ax.legend(loc='lower right', fontsize=8)
        else:
            ax.text(0.5, 0.5, 'No patterns yet...',
                    ha='center', va='center', transform=ax.transAxes,
                    fontsize=12, color='gray')

    def update_heatmap(self):
        """Обновляет тепловую карту паттернов."""
        ax = self.axes[1, 0]
        ax.clear()
        ax.set_title('Generated Patterns (Heatmap)')
        ax.set_xlabel('Pattern Dimension')
        ax.set_ylabel('Pattern #')

        try:
            patterns = self.gan.generate_batch(10)
            im = ax.imshow(patterns, aspect='auto', cmap='viridis')
            plt.colorbar(im, ax=ax)
        except Exception as e:
            ax.text(0.5, 0.5, f'Error: {str(e)[:50]}',
                    ha='center', va='center', transform=ax.transAxes)

    def update_stats(self):
        """Обновляет панель статистики."""
        ax = self.axes[1, 1]
        ax.clear()
        ax.axis('off')

        stats = self.gan.get_training_stats() if hasattr(self.gan, 'get_training_stats') else {}
        scores = self.gan.pattern_repository.scores if hasattr(self.gan, 'pattern_repository') else []

        # Вычисляем скользящее среднее потерь
        g_losses = self.gan.generator_losses
        d_losses = self.gan.discriminator_losses

        g_avg = np.mean(g_losses[-50:]) if len(g_losses) >= 50 else np.mean(g_losses) if g_losses else 0
        d_avg = np.mean(d_losses[-50:]) if len(d_losses) >= 50 else np.mean(d_losses) if d_losses else 0

        stats_text = f"""
╔══════════════════════════════════════╗
║        GAN TRAINING STATISTICS       ║
╠══════════════════════════════════════╣
║  Buffer Size:        {stats.get('buffer_size', 0):<6}       ║
║  Total Generations:  {stats.get('total_generations', 0):<6}       ║
║  Pattern Dim:        {stats.get('pattern_dim', 0):<6}       ║
║  Latent Dim:         {stats.get('latent_dim', 0):<6}       ║
║                                    ║
║  Generator Loss:     {g_avg:.4f}  ║
║  Discriminator Loss: {d_avg:.4f}  ║
║                                    ║
║  Pattern Scores:                   ║
║    Best:   {max(scores) if scores else 0:.3f}           ║
║    Avg:    {np.mean(scores) if scores else 0:.3f}           ║
║    Count:  {len(scores):<6}           ║
║                                    ║
║  Steps: {len(g_losses):<6}              ║
╚══════════════════════════════════════╝
        """

        ax.text(0.1, 0.9, stats_text, transform=ax.transAxes,
                fontsize=9, verticalalignment='top', fontfamily='monospace')

    def update(self, frame):
        """Обновляет все графики."""
        self.frame_count += 1

        # Обновляем каждый график
        self.update_loss_plot()
        self.update_scores_plot()
        self.update_heatmap()
        self.update_stats()

        # Обновляем заголовок
        self.fig.suptitle(f'GAN Training Visualization - Step {self.frame_count}', fontsize=14)

        plt.tight_layout()
        return self.axes


def train_gan_with_visualization():
    """
    Обучает GAN с визуализацией процесса в реальном времени.
    """
    print("Инициализация GAN...")
    gan = GAN(
        latent_dim=64,
        pattern_dim=None,
        batch_size=16,
        state_dim=8,
        action_dim=4
    )
    print(f"GAN создан: pattern_dim={gan.pattern_dim}")

    # Генерируем синтетические данные с правильной размерностью
    print("Генерация обучающих данных...")
    experiences = []

    # Разные типы опыта для обучения
    for _ in range(200):
        state = np.array([0.8, 0.2, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0])
        action = 0
        reward = 10.0
        next_state = np.array([0.9, 0.3, 0.1, 0.0, 0.0, 0.0, 0.0, 0.0])
        experiences.append((state, action, reward, next_state))

    for _ in range(200):
        state = np.array([0.1, 0.8, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0])
        action = 2
        reward = 8.0
        next_state = np.array([0.1, 0.9, 0.4, 0.0, 0.0, 0.0, 0.0, 0.0])
        experiences.append((state, action, reward, next_state))

    for _ in range(200):
        state = np.array([0.5, 0.5, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0])
        action = 3
        reward = 2.0
        next_state = np.array([0.6, 0.6, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0])
        experiences.append((state, action, reward, next_state))

    gan.add_experiences(experiences)
    print(f"Добавлено {len(experiences)} переходов в буфер")

    # Создаём визуализатор
    visualizer = GANTrainingVisualizer(gan)
    visualizer.setup_plot()

    print("Начинаем обучение с визуализацией...")
    print("Нажмите Ctrl+C для остановки...")

    # Счетчик для вывода прогресса
    step_counter = 0

    # Функция для обновления графиков
    def update_plot(frame):
        nonlocal step_counter

        # Проверяем, что есть данные
        if len(gan.experience_buffer) < gan.batch_size:
            return visualizer.axes

        # Выполняем несколько шагов обучения за один кадр
        steps_per_frame = 5
        for _ in range(steps_per_frame):
            try:
                patterns_tensor = gan.prepare_training_data()
                if patterns_tensor is not None and patterns_tensor.size(0) >= gan.batch_size:
                    g_loss, d_loss = gan.train_step(patterns_tensor)
                    step_counter += 1

                    # Выводим прогресс каждые 5 шагов
                    if step_counter % 5 == 0:
                        print(f"  Шаг {step_counter}: G_loss={g_loss:.4f}, D_loss={d_loss:.4f}")
                        print(f"    [DEBUG] Всего сохранено G_loss: {len(gan.generator_losses)}")
            except Exception as e:
                print(f"Ошибка в шаге {frame}: {e}")
                return visualizer.axes

        # Генерируем и оцениваем паттерны каждые 3 кадра
        if frame % 3 == 0:
            try:
                test_patterns = gan.generate_batch(10)
                for pattern in test_patterns:
                    score = gan.discriminator.evaluate_pattern(pattern)
                    gan.pattern_repository.add_pattern(pattern, score)
            except Exception as e:
                print(f"Ошибка генерации паттернов: {e}")

        # Обновляем визуализацию
        return visualizer.update(frame)

    # Создаём анимацию
    try:
        anim = animation.FuncAnimation(
            visualizer.fig,
            update_plot,
            frames=None,
            interval=100,  # Обновление каждые 100 мс
            blit=False,
            cache_frame_data=False
        )

        # Показываем анимацию
        plt.show()

        # Сохраняем анимацию в GIF
        try:
            anim.save(visualizer.save_path, writer='pillow', fps=10)
            print(f"Анимация сохранена в {visualizer.save_path}")
        except Exception as e:
            print(f"Не удалось сохранить анимацию: {e}")

    except KeyboardInterrupt:
        print("\nОбучение прервано пользователем")
    except Exception as e:
        print(f"Ошибка при визуализации: {e}")

    return gan


if __name__ == "__main__":
    gan = train_gan_with_visualization()
    print("\nОбучение завершено!")

    # Выводим финальную статистику
    print("\nФинальная статистика:")
    print(f"  Всего шагов: {len(gan.generator_losses)}")
    if gan.generator_losses:
        print(f"  Средняя потеря G: {np.mean(gan.generator_losses):.4f}")
        print(f"  Средняя потеря D: {np.mean(gan.discriminator_losses):.4f}")
        print(f"  Min G: {min(gan.generator_losses):.4f}")
        print(f"  Max G: {max(gan.generator_losses):.4f}")
    print(f"  Паттернов в репозитории: {len(gan.pattern_repository.patterns)}")

