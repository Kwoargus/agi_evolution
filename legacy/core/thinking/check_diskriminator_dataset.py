import json
import psycopg2
from psycopg2.extras import DictCursor

DB_CONFIG = {
    "host": "localhost",
    "database": "postgres",
    "user": "postgres",
    "password": "postgres"
}

def diagnose_dataset():
    with open('training_data_inventions_with_edges.json', 'r') as f:
        data = json.load(f)
    print(f"Всего примеров: {len(data)}")

    # Проверим первые несколько
    for i, item in enumerate(data[:5]):
        print(f"Пример {i}:")
        print(f"  task: {item['task'][:50]}...")
        print(f"  combination: {item['combination']}")
        print(f"  edge_features: {item.get('edge_features', 'нет')}")

    # Проверим, сколько примеров имеют пустую комбинацию
    empty = [item for item in data if not item.get('combination')]
    print(f"Пустых комбинаций: {len(empty)}")

    # Проверим, все ли ID в комбинациях существуют в БД
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    all_ids = set()
    for item in data:
        for node_id in item['combination']:
            all_ids.add(node_id)
    print(f"Всего уникальных ID в датасете: {len(all_ids)}")
    # Проверим существование в БД
    placeholders = ','.join(['%s'] * len(all_ids))
    cur.execute(f"SELECT id FROM agi_evolution.knowledge_nodes WHERE id IN ({placeholders})", tuple(all_ids))
    existing = set(row[0] for row in cur.fetchall())
    missing = all_ids - existing
    print(f"Отсутствует в БД: {len(missing)} узлов.")
    if missing:
        print("Примеры отсутствующих ID:", list(missing)[:5])
    cur.close()
    conn.close()

if __name__ == "__main__":
    diagnose_dataset()