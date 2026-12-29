import json
import psycopg2
from psycopg2.extras import DictCursor
import re

DB_CONFIG = {
    "host": "localhost",
    "database": "postgres",
    "user": "postgres",
    "password": "postgres"
}

def is_uuid(value):
    """Проверяет, является ли строка UUID."""
    uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    return bool(re.match(uuid_pattern, value.lower()))

def main():
    # Загружаем датасет
    with open("training_data_inventions.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    # Собираем все ID узлов из датасета
    all_ids = set()
    for item in data:
        for node_id in item.get("combination", []):
            all_ids.add(node_id)

    # Отделяем валидные UUID от строк
    valid_ids = {uid for uid in all_ids if is_uuid(uid)}
    invalid_names = {uid for uid in all_ids if not is_uuid(uid)}

    print(f"✅ Валидных UUID: {len(valid_ids)}")
    print(f"❌ Невалидных строк (названий): {len(invalid_names)}")
    if invalid_names:
        print("Примеры невалидных строк:")
        for name in list(invalid_names)[:10]:
            print(f"  - {name}")

    # Подключаемся к БД и получаем словарь name → id для недостающих
    if invalid_names:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor(cursor_factory=DictCursor)
        # Получаем все узлы, чьи названия совпадают с невалидными строками
        cur.execute("SELECT id, name FROM agi_evolution.knowledge_nodes WHERE name = ANY(%s)", (list(invalid_names),))
        found = {row['name']: row['id'] for row in cur.fetchall()}
        cur.close()
        conn.close()

        # Строим словарь для замены
        replace_map = {}
        for name in invalid_names:
            if name in found:
                replace_map[name] = found[name]
            else:
                print(f"⚠️ Узел '{name}' не найден в БД. Оставляем как есть (или удаляем пример).")

        # Заменяем в датасете
        updated_data = []
        skipped = 0
        for item in data:
            new_combo = []
            for node_id in item.get("combination", []):
                if node_id in replace_map:
                    new_combo.append(replace_map[node_id])
                elif is_uuid(node_id):
                    new_combo.append(node_id)
                else:
                    # Если узел не найден и не является UUID – пропускаем пример
                    skipped += 1
                    break
            else:
                # Если все узлы валидны – сохраняем
                item['combination'] = new_combo
                updated_data.append(item)

        print(f"✅ Обновлено {len(updated_data)} примеров, пропущено {skipped} (из-за отсутствующих узлов).")

        # Сохраняем исправленный датасет
        with open("training_data_inventions_fixed.json", "w", encoding="utf-8") as f:
            json.dump(updated_data, f, ensure_ascii=False, indent=2)
        print("✅ Исправленный датасет сохранён в training_data_inventions_fixed.json")

        # Также выводим список отсутствующих узлов для добавления
        missing_names = [name for name in invalid_names if name not in found]
        if missing_names:
            print(f"\n❌ Узлы, отсутствующие в БД ({len(missing_names)} шт.):")
            for name in missing_names[:20]:
                print(f"  - {name}")
            print(f"Всего {len(missing_names)} узлов нужно добавить в БД.")

if __name__ == "__main__":
    main()