# core/thinking/run_experiments.py
import json
import csv
import time
import subprocess
import sys

# Пример списка задач (можно загрузить из файла tasks.json)
DEFAULT_TASKS = [
    "Разработать устройство для управляемого перемещения человека по воздуху.",
    "Создать устройство для наблюдения за микро объектами.",
    "Создать устройство для преобразования энергии ветра во вращение жерновов."
]

def run_experiment(task):
    """Запускает generate_hypothesis_with_edges.py для одной задачи и возвращает результат."""
    cmd = [sys.executable, "generate_hypothesis_with_edges.py", task]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        # Парсим вывод: ищем строки с гипотезой и оценкой
        lines = result.stdout.splitlines()
        hypothesis = []
        score = None
        for i, line in enumerate(lines):
            if "ГИПОТЕЗА" in line:
                # Следующие строки содержат узлы
                for j in range(i+1, len(lines)):
                    if lines[j].strip().startswith("-"):
                        hypothesis.append(lines[j].strip())
                    else:
                        break
            if "Оценка дискриминатора" in line:
                score = float(line.split(":")[-1].strip())
        return {
            "task": task,
            "hypothesis": " | ".join(hypothesis),
            "score": score,
            "time": None,  # можно добавить парсинг времени
            "full_output": result.stdout
        }
    except Exception as e:
        return {
            "task": task,
            "hypothesis": "",
            "score": None,
            "error": str(e)
        }

def main():
    # Загружаем задачи (можно из файла)
    try:
        with open("tasks.json", "r", encoding="utf-8") as f:
            tasks = json.load(f)
    except:
        tasks = DEFAULT_TASKS

    results = []
    for task in tasks:
        print(f"Запуск для: {task}")
        res = run_experiment(task)
        results.append(res)
        time.sleep(1)  # пауза

    # Сохраняем в CSV
    with open("experiment_results.csv", "w", newline='', encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["task", "hypothesis", "score", "error"])
        writer.writeheader()
        for res in results:
            writer.writerow({
                "task": res.get("task", ""),
                "hypothesis": res.get("hypothesis", ""),
                "score": res.get("score", ""),
                "error": res.get("error", "")
            })

    print("✅ Результаты сохранены в experiment_results.csv")

if __name__ == "__main__":
    main()