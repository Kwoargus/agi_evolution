# core/thinking/test_diskrim_dataset.py
import json
import psycopg2
from psycopg2.extras import DictCursor

DB_CONFIG = {
    "host": "localhost",
    "database": "postgres",
    "user": "postgres",
    "password": "postgres"
}

def check_dataset():
    try:
        with open('training_data_inventions_with_edges.json', 'r') as f:
            data = json.load(f)
        print(f"✅ Загружено {len(data)} примеров.")
    except FileNotFoundError:
        print("❌ Файл training_data_inventions_with_edges.json не найден. Запустите prepare_dataset_with_edges.py.")
        return

    # Проверяем, что все ID существуют в БД
    all_ids = set()
    for item in data:
        for nid in item['combination']:
            all_ids.add(nid)

    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=DictCursor)
    placeholders = ','.join(['%s'] * len(all_ids))
    cur.execute(f"SELECT id FROM agi_evolution.knowledge_nodes WHERE id IN ({placeholders})", tuple(all_ids))
    existing_ids = {row['id'] for row in cur.fetchall()}
    missing = all_ids - existing_ids
    if missing:
        print(f"⚠️ Найдено {len(missing)} ID, отсутствующих в БД. Примеры: {list(missing)[:5]}")
    else:
        print("✅ Все ID валидны.")

    # Проверяем наличие edge_features
    has_edge = all('edge_features' in item for item in data)
    if has_edge:
        print("✅ Все примеры содержат edge_features.")
    else:
        print("❌ Некоторые примеры не содержат edge_features.")

    cur.close()
    conn.close()

if __name__ == "__main__":
    check_dataset()