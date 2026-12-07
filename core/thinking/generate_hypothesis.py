# core/thinking/generate_hypothesis.py
import torch
import numpy as np
import psycopg2
from psycopg2.extras import DictCursor
from sentence_transformers import SentenceTransformer
from training_thinking_gan import Generator, Discriminator
import json
from typing import List, Dict, Tuple, Optional, Set
from collections import defaultdict

# ============================================================
# Конфигурация
# ============================================================
DB_CONFIG = {
    "host": "localhost",
    "database": "postgres",
    "user": "postgres",
    "password": "postgres"
}

EMBEDDING_MODEL = 'all-MiniLM-L6-v2'
TASK = "Разработать устройство для управляемого перемещения человека по воздуху."

# ============================================================
# Класс графа знаний
# ============================================================
class KnowledgeGraph:
    def __init__(self):
        self.node_embeddings: Dict[str, np.ndarray] = {}
        self.node_names: Dict[str, str] = {}
        self.edges: Dict[Tuple[str, str], Dict] = {}
        self.edge_index: Dict[str, Set[str]] = defaultdict(set)

    def load_from_db(self, embedder):
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor(cursor_factory=DictCursor)

        cur.execute("SELECT id, name, description FROM agi_evolution.knowledge_nodes")
        for row in cur.fetchall():
            node_id = row['id']
            self.node_names[node_id] = row['name']
            text = f"{row['name']}: {row['description']}" if row['description'] else row['name']
            emb = embedder.encode(text)
            emb = emb / (np.linalg.norm(emb) + 1e-8)
            self.node_embeddings[node_id] = emb

        cur.execute("""
            SELECT source_id, target_id, edge_type, description, properties
            FROM agi_evolution.knowledge_edges
        """)
        for row in cur.fetchall():
            src = row['source_id']
            tgt = row['target_id']
            self.edges[(src, tgt)] = {
                'type': row['edge_type'],
                'description': row['description'] or '',
                'properties': row['properties'] or {}
            }
            self.edges[(tgt, src)] = self.edges[(src, tgt)]
            self.edge_index[src].add(tgt)
            self.edge_index[tgt].add(src)

        cur.close()
        conn.close()
        print(f"✅ Загружено {len(self.node_embeddings)} узлов, {len(self.edges)//2} рёбер.")

    def get_node_embedding(self, node_id: str) -> Optional[np.ndarray]:
        return self.node_embeddings.get(node_id)

    def get_node_name(self, node_id: str) -> Optional[str]:
        return self.node_names.get(node_id)

    def get_edge_between(self, n1: str, n2: str) -> Optional[Dict]:
        return self.edges.get((n1, n2))

    def get_neighbors(self, node_id: str) -> Set[str]:
        return self.edge_index.get(node_id, set())

    def get_edge_embedding(self, n1: str, n2: str, embedder) -> Optional[np.ndarray]:
        edge = self.get_edge_between(n1, n2)
        if not edge:
            return None
        text = f"{edge['type']}: {edge['description']} {json.dumps(edge['properties'], ensure_ascii=False)}"
        emb = embedder.encode(text)
        return emb / (np.linalg.norm(emb) + 1e-8)

# ============================================================
# Основные функции
# ============================================================
def cosine_sim(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-8)

def evaluate_combination(node_ids: List[str], task_embedding: np.ndarray, kg: KnowledgeGraph, embedder) -> float:
    if len(node_ids) < 2:
        return 0.0

    node_sims = []
    for nid in node_ids:
        emb = kg.get_node_embedding(nid)
        if emb is not None:
            node_sims.append(cosine_sim(task_embedding, emb))
    node_sim = np.mean(node_sims) if node_sims else 0.0

    edge_sims = []
    edge_types = []
    for i in range(len(node_ids)):
        for j in range(i+1, len(node_ids)):
            n1, n2 = node_ids[i], node_ids[j]
            edge_emb = kg.get_edge_embedding(n1, n2, embedder)
            if edge_emb is not None:
                edge_sims.append(cosine_sim(task_embedding, edge_emb))
                edge = kg.get_edge_between(n1, n2)
                edge_types.append(edge['type'] if edge else 'unknown')
    edge_sim = np.mean(edge_sims) if edge_sims else 0.0
    edge_density = len(edge_sims) / (len(node_ids) * (len(node_ids)-1) / 2)
    type_diversity = len(set(edge_types)) / max(1, len(edge_types))

    score = (0.3 * node_sim +
             0.4 * edge_sim +
             0.2 * edge_density +
             0.1 * type_diversity)
    return score

def generate_hypothesis(task_text: str, generator, kg: KnowledgeGraph, embedder,
                        num_candidates: int = 30, top_k: int = 10) -> Tuple[List[str], float]:
    device = next(generator.parameters()).device
    task_emb = embedder.encode(task_text)
    task_emb = task_emb / (np.linalg.norm(task_emb) + 1e-8)
    task_emb_t = torch.FloatTensor(task_emb).unsqueeze(0).to(device)

    # --- Вычисляем релевантность каждого узла через его рёбра ---
    node_edge_relevance = {}
    for nid in kg.node_embeddings:
        edge_sims = []
        for neighbor in kg.get_neighbors(nid):
            edge_emb = kg.get_edge_embedding(nid, neighbor, embedder)
            if edge_emb is not None:
                edge_sims.append(cosine_sim(task_emb, edge_emb))
        node_edge_relevance[nid] = np.mean(edge_sims) if edge_sims else 0.0

    all_node_ids = list(kg.node_embeddings.keys())
    all_node_embs = np.array([kg.node_embeddings[nid] for nid in all_node_ids])
    relevance_values = np.array([node_edge_relevance[nid] for nid in all_node_ids])

    best_score = -1.0
    best_combo = None

    for _ in range(num_candidates):
        noise = torch.randn(1, 64).to(device)
        with torch.no_grad():
            combo_emb = generator(task_emb_t, noise).cpu().numpy()[0]
            combo_emb = combo_emb / (np.linalg.norm(combo_emb) + 1e-8)

        # Сходство узлов с combo_emb
        node_sim = np.dot(all_node_embs, combo_emb)
        # Взвешенная сумма: 60% сходство узлов, 40% релевантность рёбер
        combined_score = 0.6 * node_sim + 0.4 * relevance_values
        top_indices = np.argsort(combined_score)[-top_k:][::-1]
        candidate_ids = [all_node_ids[i] for i in top_indices]

        score = evaluate_combination(candidate_ids, task_emb, kg, embedder)
        if score > best_score:
            best_score = score
            best_combo = candidate_ids

    return best_combo, best_score

# ============================================================
# Основной скрипт
# ============================================================
def main():
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

    generator = Generator().to(device)
    generator.load_state_dict(torch.load("generator.pth", map_location=device))
    generator.eval()
    print("✅ Генератор загружен.")

    discriminator = Discriminator().to(device)
    discriminator.load_state_dict(torch.load("discriminator.pth", map_location=device))
    discriminator.eval()

    embedder = SentenceTransformer(EMBEDDING_MODEL)
    print("✅ Модель эмбеддингов загружена.")

    kg = KnowledgeGraph()
    kg.load_from_db(embedder)

    hypothesis_ids, score = generate_hypothesis(TASK, generator, kg, embedder,
                                                num_candidates=50, top_k=12)

    if not hypothesis_ids:
        print("❌ Не удалось сгенерировать гипотезу.")
        return

    print("\n🧠 ГИПОТЕЗА (комбинация узлов):")
    for nid in hypothesis_ids:
        name = kg.get_node_name(nid)
        print(f"  - {name} ({nid[:8]}...)")

    print(f"\n📊 Оценка (с учётом рёбер): {score:.3f}")

    # Старая оценка дискриминатора
    combo_emb = np.mean([kg.get_node_embedding(nid) for nid in hypothesis_ids if nid in kg.node_embeddings], axis=0)
    combo_emb = combo_emb / (np.linalg.norm(combo_emb) + 1e-8)
    task_emb = embedder.encode(TASK)
    task_emb = task_emb / (np.linalg.norm(task_emb) + 1e-8)
    combo_emb_t = torch.FloatTensor(combo_emb).unsqueeze(0).to(device)
    task_emb_t = torch.FloatTensor(task_emb).unsqueeze(0).to(device)
    with torch.no_grad():
        disc_score = discriminator(task_emb_t, combo_emb_t).item()
    print(f"📊 Оценка дискриминатора (старая): {disc_score:.3f}")

if __name__ == "__main__":
    main()
