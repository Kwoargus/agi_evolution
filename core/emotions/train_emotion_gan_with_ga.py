# core/emotions/train_emotion_gan_with_ga.py
import json
import numpy as np
import psycopg2
from psycopg2.extras import RealDictCursor
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
import random
import copy
import time

# ---------- Конфигурация ----------
DB_CONFIG = {
    'host': 'localhost',
    'database': 'postgres',
    'user': 'postgres',
    'password': 'postgres'
}

DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
EMBEDDING_DIM = 384  # Размерность эмбеддингов
NOISE_DIM = 64
BATCH_SIZE = 32
NUM_EPOCHS = 100
POPULATION_SIZE = 10
GENERATIONS = 5

# ---------- Загрузка данных ----------
def load_embeddings_from_db():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Загружаем эмбеддинги событий
    cur.execute("SELECT id, embedding FROM agi_evolution.trigger_event WHERE embedding IS NOT NULL")
    rows = cur.fetchall()
    event_embeddings = {}
    for row in rows:
        emb = row['embedding']
        if isinstance(emb, list):
            event_embeddings[row['id']] = np.array(emb)
        else:
            # Если вдруг строка, попробуем распарсить
            try:
                event_embeddings[row['id']] = np.array(json.loads(emb))
            except:
                continue

    # Загружаем эмбеддинги эмоций
    cur.execute("SELECT id, embedding FROM agi_evolution.emotion_respons WHERE embedding IS NOT NULL")
    rows = cur.fetchall()
    emotion_embeddings = {}
    for row in rows:
        emb = row['embedding']
        if isinstance(emb, list):
            emotion_embeddings[row['id']] = np.array(emb)
        else:
            try:
                emotion_embeddings[row['id']] = np.array(json.loads(emb))
            except:
                continue

    # Загружаем связи
    cur.execute("""
        SELECT l.event_id, l.emotion_id 
        FROM agi_evolution.event_emotion_link l
        WHERE l.event_id IN (SELECT id FROM agi_evolution.trigger_event WHERE embedding IS NOT NULL)
          AND l.emotion_id IN (SELECT id FROM agi_evolution.emotion_respons WHERE embedding IS NOT NULL)
    """)
    links = cur.fetchall()

    cur.close()
    conn.close()

    event_list = []
    emotion_list = []
    for link in links:
        e_emb = event_embeddings.get(link['event_id'])
        em_emb = emotion_embeddings.get(link['emotion_id'])
        if e_emb is not None and em_emb is not None:
            event_list.append(e_emb)
            emotion_list.append(em_emb)

    return np.array(event_list), np.array(emotion_list)

# ---------- Архитектуры ----------
class Discriminator(nn.Module):
    def __init__(self, input_dim=EMBEDDING_DIM * 2):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(input_dim, 256),
            nn.LeakyReLU(0.2),
            nn.Dropout(0.3),
            nn.Linear(256, 128),
            nn.LeakyReLU(0.2),
            nn.Linear(128, 64),
            nn.LeakyReLU(0.2),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )

    def forward(self, event_emb, emotion_emb):
        x = torch.cat([event_emb, emotion_emb], dim=1)
        return self.net(x)

class Generator(nn.Module):
    def __init__(self, noise_dim=NOISE_DIM, hidden_dim=256):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(EMBEDDING_DIM + noise_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.Linear(hidden_dim // 2, EMBEDDING_DIM),
            nn.Tanh()
        )

    def forward(self, event_emb, noise):
        x = torch.cat([event_emb, noise], dim=1)
        return self.net(x)

# ---------- Генетический алгоритм ----------
def create_genome():
    return {
        'hidden_dim': random.choice([128, 256, 512, 768]),
        'learning_rate': random.choice([0.0001, 0.0005, 0.001, 0.005]),
        'batch_size': random.choice([16, 32, 64])
    }

def mutate_genome(genome, mutation_rate=0.2):
    new_genome = genome.copy()
    if random.random() < mutation_rate:
        new_genome['hidden_dim'] = random.choice([128, 256, 512, 768])
    if random.random() < mutation_rate:
        new_genome['learning_rate'] = random.choice([0.0001, 0.0005, 0.001, 0.005])
    if random.random() < mutation_rate:
        new_genome['batch_size'] = random.choice([16, 32, 64])
    return new_genome

def crossover_genomes(g1, g2):
    child = {}
    for key in g1:
        child[key] = g1[key] if random.random() < 0.5 else g2[key]
    return child

def evaluate_genome(genome, train_loader, val_loader, epochs=20):
    hidden_dim = genome['hidden_dim']
    lr = genome['learning_rate']
    bs = genome['batch_size']

    generator = Generator(hidden_dim=hidden_dim).to(DEVICE)
    discriminator = Discriminator().to(DEVICE)
    g_optim = optim.Adam(generator.parameters(), lr=lr)
    d_optim = optim.Adam(discriminator.parameters(), lr=lr)
    criterion = nn.BCELoss()

    for epoch in range(epochs):
        for real_event, real_emotion in train_loader:
            real_event = real_event.to(DEVICE)
            real_emotion = real_emotion.to(DEVICE)
            batch_size = real_event.size(0)

            d_optim.zero_grad()
            pred_real = discriminator(real_event, real_emotion)
            d_loss_real = criterion(pred_real, torch.ones_like(pred_real))

            noise = torch.randn(batch_size, NOISE_DIM).to(DEVICE)
            fake_emotion = generator(real_event, noise)
            pred_fake = discriminator(real_event, fake_emotion.detach())
            d_loss_fake = criterion(pred_fake, torch.zeros_like(pred_fake))

            d_loss = d_loss_real + d_loss_fake
            d_loss.backward()
            d_optim.step()

            g_optim.zero_grad()
            noise = torch.randn(batch_size, NOISE_DIM).to(DEVICE)
            fake_emotion = generator(real_event, noise)
            pred_fake = discriminator(real_event, fake_emotion)
            g_loss = criterion(pred_fake, torch.ones_like(pred_fake))
            g_loss.backward()
            g_optim.step()

    # Валидация
    val_losses = []
    with torch.no_grad():
        for real_event, real_emotion in val_loader:
            real_event = real_event.to(DEVICE)
            real_emotion = real_emotion.to(DEVICE)
            batch_size = real_event.size(0)

            pred_real = discriminator(real_event, real_emotion)
            d_loss_real = criterion(pred_real, torch.ones_like(pred_real))

            noise = torch.randn(batch_size, NOISE_DIM).to(DEVICE)
            fake_emotion = generator(real_event, noise)
            pred_fake = discriminator(real_event, fake_emotion)
            d_loss_fake = criterion(pred_fake, torch.zeros_like(pred_fake))

            val_loss = (d_loss_real + d_loss_fake).item()
            val_losses.append(val_loss)

    avg_val_loss = np.mean(val_losses)
    return -avg_val_loss  # Чем меньше потеря, тем лучше

def genetic_algorithm(train_loader, val_loader):
    population = [create_genome() for _ in range(POPULATION_SIZE)]
    best_genome = None
    best_fitness = -float('inf')

    for gen in range(GENERATIONS):
        print(f"\n--- Поколение GA {gen+1}/{GENERATIONS} ---")
        fitnesses = []
        for idx, genome in enumerate(population):
            print(f"  Оценка генома {idx+1}/{len(population)}: {genome}")
            fitness = evaluate_genome(genome, train_loader, val_loader, epochs=15)
            fitnesses.append(fitness)
            print(f"    Фитнес: {fitness:.4f}")

        for genome, fit in zip(population, fitnesses):
            if fit > best_fitness:
                best_fitness = fit
                best_genome = genome

        sorted_pop = sorted(zip(population, fitnesses), key=lambda x: x[1], reverse=True)
        elite_count = max(1, int(POPULATION_SIZE * 0.2))
        new_population = [genome for genome, _ in sorted_pop[:elite_count]]

        while len(new_population) < POPULATION_SIZE:
            parent1 = random.choice(new_population)
            parent2 = random.choice(new_population)
            child = crossover_genomes(parent1, parent2)
            child = mutate_genome(child)
            new_population.append(child)

        population = new_population
        print(f"  Лучший геном в поколении: {best_genome}, фитнес: {best_fitness:.4f}")

    return best_genome

# ---------- Основной цикл ----------
def main():
    # 1. Загрузка данных
    event_embs, emotion_embs = load_embeddings_from_db()
    print(f"Загружено {len(event_embs)} пар событие-эмоция.")

    if len(event_embs) == 0:
        print("Нет данных для обучения.")
        return

    # 2. Разделение на train/val
    split_idx = int(0.8 * len(event_embs))
    train_event = torch.FloatTensor(event_embs[:split_idx])
    train_emotion = torch.FloatTensor(emotion_embs[:split_idx])
    val_event = torch.FloatTensor(event_embs[split_idx:])
    val_emotion = torch.FloatTensor(emotion_embs[split_idx:])

    train_dataset = TensorDataset(train_event, train_emotion)
    val_dataset = TensorDataset(val_event, val_emotion)

    # 3. Генетический алгоритм
    print("\n--- Запуск генетического алгоритма для оптимизации генератора ---")
    best_genome = genetic_algorithm(
        DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True),
        DataLoader(val_dataset, batch_size=BATCH_SIZE, shuffle=True)
    )
    print(f"\nЛучшие гиперпараметры: {best_genome}")

    # 4. Обучение финальной модели
    hidden_dim = best_genome['hidden_dim']
    lr = best_genome['learning_rate']
    bs = best_genome['batch_size']

    generator = Generator(hidden_dim=hidden_dim).to(DEVICE)
    discriminator = Discriminator().to(DEVICE)
    g_optim = optim.Adam(generator.parameters(), lr=lr)
    d_optim = optim.Adam(discriminator.parameters(), lr=lr)
    criterion = nn.BCELoss()

    final_loader = DataLoader(train_dataset, batch_size=bs, shuffle=True)

    # --- Обучение финальной модели GAN ---
    print("\n--- Обучение финальной модели GAN ---")

    generator = Generator(hidden_dim=512).to(DEVICE)  # Увеличили hidden_dim до 512
    discriminator = Discriminator().to(DEVICE)

    # Learning rate дискриминатора в 2 раза меньше
    g_lr = 0.0005
    d_lr = 0.0002
    g_optim = optim.Adam(generator.parameters(), lr=g_lr, betas=(0.5, 0.999))
    d_optim = optim.Adam(discriminator.parameters(), lr=d_lr, betas=(0.5, 0.999))
    criterion = nn.BCELoss()

    # Label smoothing
    real_label = 0.9
    fake_label = 0.1

    final_loader = DataLoader(train_dataset, batch_size=bs, shuffle=True)

    for epoch in range(NUM_EPOCHS):
        for real_event, real_emotion in final_loader:
            real_event = real_event.to(DEVICE)
            real_emotion = real_emotion.to(DEVICE)
            batch_size = real_event.size(0)

            # Добавляем небольшой шум к эмбеддингам событий
            noise_level = 0.05
            real_event_noisy = real_event + torch.randn_like(real_event) * noise_level

            # --- Обучение дискриминатора ---
            d_optim.zero_grad()
            # Реальные пары
            pred_real = discriminator(real_event_noisy, real_emotion)
            d_loss_real = criterion(pred_real, torch.full_like(pred_real, real_label))

            # Фейковые пары (генератор)
            noise = torch.randn(batch_size, NOISE_DIM).to(DEVICE)
            fake_emotion = generator(real_event_noisy, noise)
            pred_fake = discriminator(real_event_noisy, fake_emotion.detach())
            d_loss_fake = criterion(pred_fake, torch.full_like(pred_fake, fake_label))

            d_loss = d_loss_real + d_loss_fake
            d_loss.backward()
            d_optim.step()

            # --- Обучение генератора (2 шага на каждый шаг дискриминатора) ---
            for _ in range(2):
                g_optim.zero_grad()
                noise = torch.randn(batch_size, NOISE_DIM).to(DEVICE)
                fake_emotion = generator(real_event, noise)
                pred_fake = discriminator(real_event, fake_emotion)
                g_loss = criterion(pred_fake, torch.full_like(pred_fake, real_label))
                g_loss.backward()
                g_optim.step()

        if (epoch + 1) % 10 == 0:
            print(f"Epoch {epoch + 1}/{NUM_EPOCHS}, D_loss: {d_loss.item():.4f}, G_loss: {g_loss.item():.4f}")

    # Сохранение моделей
    torch.save(generator.state_dict(), "emotion_generator_best.pth")
    torch.save(discriminator.state_dict(), "emotion_discriminator_best.pth")
    print("✅ Модели сохранены.")




if __name__ == '__main__':
    main()