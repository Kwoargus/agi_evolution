import re
import json
import ollama
import time

def contains_chinese(text):
    """Проверяет наличие китайских символов в тексте."""
    return bool(re.search(r'[\u4e00-\u9fff]', text))

def translate_text(text):
    """Переводит текст с китайского на русский через Ollama."""
    if not contains_chinese(text):
        return text  # не переводим, если нет китайских символов
    prompt = f"Переведи следующий текст с китайского на русский язык (только перевод, без пояснений):\n{text}"
    try:
        response = ollama.chat(
            model='qwen2.5:7b',
            messages=[{'role': 'user', 'content': prompt}],
            options={'temperature': 0.1}
        )
        translated = response['message']['content'].strip()
        # Если ответ содержит лишние пояснения, можно обрезать, но обычно модель даёт только перевод
        return translated
    except Exception as e:
        print(f"Ошибка перевода '{text}': {e}")
        return text  # оставляем оригинал

def translate_properties_in_sql(input_file, output_file):
    with open(input_file, 'r', encoding='utf-8') as f:
        sql_content = f.read()

    # Разбиваем на отдельные INSERT-запросы
    # Предполагается, что каждый INSERT заканчивается точкой с запятой
    # и начинается с 'INSERT INTO'
    pattern = re.compile(r"(INSERT INTO agi_evolution\.knowledge_nodes.*?;)", re.DOTALL)
    inserts = pattern.findall(sql_content)

    translated_inserts = []
    total = len(inserts)
    for idx, insert_stmt in enumerate(inserts, 1):
        # Извлекаем строку VALUES
        # Находим часть после VALUES (включая скобки)
        values_match = re.search(r"VALUES\s*\((.*)\)\s*;", insert_stmt, re.DOTALL)
        if not values_match:
            translated_inserts.append(insert_stmt)
            continue

        values_str = values_match.group(1)

        # Нам нужно найти поле properties (третий? на самом деле в таблице order: id, name, node_type, properties, description, ...
        # Но проще: найти JSON внутри кавычек после 'properties' – но поле properties находится на 4-й позиции.
        # Однако у нас структура VALUES: ... '{}', ...
        # Мы можем разбить на части по запятым, но это рискованно из-за вложенных кавычек.
        # Лучше использовать регулярку для поиска properties = '...'::jsonb (или просто '{}')
        # В текущем SQL: ... , '{"properties": ...}'::jsonb, ...
        props_match = re.search(r",\s*'(\{.*?\})'\s*::jsonb,", values_str, re.DOTALL)
        if not props_match:
            translated_inserts.append(insert_stmt)
            continue

        props_json_str = props_match.group(1)
        try:
            props_dict = json.loads(props_json_str)
        except json.JSONDecodeError:
            translated_inserts.append(insert_stmt)
            continue

        # Проверяем наличие ключа "properties" (список)
        if 'properties' not in props_dict:
            translated_inserts.append(insert_stmt)
            continue

        props_list = props_dict['properties']
        translated_props = []
        for prop in props_list:
            if contains_chinese(prop):
                translated = translate_text(prop)
                print(f"Перевод: '{prop}' → '{translated}'")
                translated_props.append(translated)
                time.sleep(0.3)  # пауза, чтобы не перегружать модель
            else:
                translated_props.append(prop)

        # Обновляем словарь
        props_dict['properties'] = translated_props
        new_props_json = json.dumps(props_dict, ensure_ascii=False)

        # Заменяем в строке VALUES старый JSON на новый
        new_values_str = values_str.replace(props_match.group(1), new_props_json)
        new_insert = insert_stmt.replace(values_str, new_values_str)
        translated_inserts.append(new_insert)

        print(f"Обработано {idx}/{total}")

    # Собираем итоговый SQL
    output_sql = "\n".join(translated_inserts)
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(output_sql)

    print(f"✅ Готово! Переведённый SQL сохранён в {output_file}")

if __name__ == "__main__":
    translate_properties_in_sql("insert_missing_nodes.sql", "insert_missing_nodes_translated.sql")