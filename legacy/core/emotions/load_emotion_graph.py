#core/emotions/load_emotion_graph.py
import json
import uuid
import psycopg2
from psycopg2.extras import Json
from typing import List, Dict

DB_CONFIG = {
    'host': 'localhost',
    'database': 'postgres',
    'user': 'postgres',
    'password': 'postgres'
}

def load_events(conn, events_data: List[Dict]):
    cur = conn.cursor()
    event_ids = {}
    for ev in events_data:
        ev_id = str(uuid.uuid4())
        props_json = json.dumps(ev.get('properties', {}), ensure_ascii=False)
        metadata_json = json.dumps({'source': 'manual'}, ensure_ascii=False)
        cur.execute("""
            INSERT INTO agi_evolution.trigger_event (id, type, description, properties, metadata)
            VALUES (%s, %s, %s, %s, %s)
        """, (ev_id, ev['type'], ev['description'], props_json, metadata_json))
        event_ids[ev['description']] = ev_id
    cur.close()
    conn.commit()
    return event_ids

def load_emotions(conn, emotions_data: List[Dict]):
    cur = conn.cursor()
    emotion_ids = {}
    for em in emotions_data:
        em_id = str(uuid.uuid4())
        key = f"{em['type']}:{em['description']}"
        props_json = json.dumps(em.get('properties', {}), ensure_ascii=False)
        metadata_json = json.dumps({'source': 'manual'}, ensure_ascii=False)
        cur.execute("""
            INSERT INTO agi_evolution.emotion_respons (id, type, description, properties, metadata)
            VALUES (%s, %s, %s, %s, %s)
        """, (em_id, em['type'], em['description'], props_json, metadata_json))
        emotion_ids[key] = em_id
    cur.close()
    conn.commit()
    return emotion_ids

def load_links(conn, links_data: List[Dict], event_ids: Dict, emotion_ids: Dict):
    cur = conn.cursor()
    # Создаём словарь {type: id} из emotion_ids
    type_to_id = {}
    for key, eid in emotion_ids.items():
        parts = key.split(':', 1)
        if len(parts) == 2:
            em_type = parts[0]
            if em_type not in type_to_id:
                type_to_id[em_type] = eid

    print("🔍 Доступные типы эмоций в БД:")
    for t, eid in type_to_id.items():
        print(f"  {t} -> {eid}")

    print("🔍 Доступные события в БД:")
    for desc, eid in event_ids.items():
        print(f"  {desc} -> {eid}")

    for link in links_data:
        event_desc = link.get('event')
        emotion_type = link.get('emotion')
        if not event_desc or not emotion_type:
            print("⚠️ Пропущена связь с пустым полем")
            continue
        if event_desc not in event_ids:
            print(f"⚠️ Событие '{event_desc}' не найдено")
            continue
        emotion_id = type_to_id.get(emotion_type)
        if not emotion_id:
            print(f"⚠️ Эмоция типа '{emotion_type}' не найдена")
            continue
        probability = link.get('probability', 0.9)
        intensity = link.get('intensity_factor', 1.0)
        metadata_json = json.dumps({'source': 'manual'}, ensure_ascii=False)
        cur.execute("""
            INSERT INTO agi_evolution.event_emotion_link (event_id, emotion_id, link_type, probability, intensity_factor, metadata)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (event_ids[event_desc], emotion_id, 'event_emotion', probability, intensity, metadata_json))
        print(f"✅ Связь: {event_desc} → {emotion_type}")
    cur.close()
    conn.commit()
    print("✅ Связи загружены.")

def main():
    with open('training_data_invention_trigger_events.json', 'r', encoding='utf-8') as f:
        events = json.load(f)
    with open('training_data_invention_emotions.json', 'r', encoding='utf-8') as f:
        emotions = json.load(f)
    with open('training_data_invention_bigraph_links_my.json', 'r', encoding='utf-8') as f:
        links = json.load(f)

    conn = psycopg2.connect(**DB_CONFIG)
    try:
        event_ids = load_events(conn, events)
        emotion_ids = load_emotions(conn, emotions)
        load_links(conn, links, event_ids, emotion_ids)
        print(f"✅ Загружено {len(event_ids)} событий, {len(emotion_ids)} эмоций, {len(links)} связей.")
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == '__main__':
    main()
