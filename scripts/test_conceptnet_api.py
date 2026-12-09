# scripts/test_conceptnet_api.py (исправленный)
"""
Тест доступа к ConceptNet API (без использования пакета).
"""

import requests
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_conceptnet_api():
    """Тестирует доступность ConceptNet API."""
    print("=" * 60)
    print("ТЕСТ ДОСТУПА К CONCEPTNET API")
    print("=" * 60)

    API_BASE = "https://api.conceptnet.io"

    # 1. Проверяем базовый концепт
    print("\n1. Проверка концепта 'air'...")
    url = f"{API_BASE}/c/en/air"
    try:
        response = requests.get(url, timeout=10, headers={'Accept': 'application/json'})
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Концепт 'air' загружен")
            print(f"   Label: {data.get('label', 'N/A')}")
            print(f"   ID: {data.get('@id', 'N/A')}")
            print(f"   Type: {data.get('@type', 'N/A')}")

            # Выводим некоторые свойства
            if 'features' in data:
                print(f"   Features: {data['features'][:3]}")
        else:
            print(f"❌ Ошибка: {response.status_code}")
    except Exception as e:
        print(f"❌ Ошибка: {e}")

    # 2. Проверяем запрос отношений
    print("\n2. Проверка отношений для 'air'...")
    url = f"{API_BASE}/query?node=/c/en/air&limit=5"
    try:
        response = requests.get(url, timeout=10, headers={'Accept': 'application/json'})
        if response.status_code == 200:
            data = response.json()
            edges = data.get('edges', [])
            print(f"✅ Получено {len(edges)} отношений")
            for edge in edges[:3]:
                rel = edge.get('rel', {}).get('label', 'unknown')
                start = edge.get('start', {}).get('label', 'unknown')
                end = edge.get('end', {}).get('label', 'unknown')
                weight = edge.get('weight', 1.0)
                print(f"   {start} --{rel}--> {end} (weight: {weight})")
        else:
            print(f"❌ Ошибка: {response.status_code}")
    except Exception as e:
        print(f"❌ Ошибка: {e}")

    # 3. Проверяем поиск
    print("\n3. Поиск по запросу 'engineering'...")
    url = f"{API_BASE}/search?text=engineering&limit=5"
    try:
        response = requests.get(url, timeout=10, headers={'Accept': 'application/json'})
        if response.status_code == 200:
            data = response.json()
            results = data.get('results', [])
            print(f"✅ Найдено {len(results)} результатов")
            for result in results[:3]:
                label = result.get('@id', 'unknown')
                print(f"   {label}")
        else:
            print(f"❌ Ошибка: {response.status_code}")
    except Exception as e:
        print(f"❌ Ошибка: {e}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    test_conceptnet_api()