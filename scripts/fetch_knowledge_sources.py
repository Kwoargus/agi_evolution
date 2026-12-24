#!/usr/bin/env python3
"""
[ru] Загрузка открытых текстов-источников для графа знаний.

Скачивает статьи Википедии (plain-text через API) по темам, нужным для
изобретения способа движения парусной лодки против ветра, и сохраняет их в
``Docs/knowledge_sources/<тема>/`` с шапкой-атрибуцией (источник, лицензия
CC BY-SA 4.0, дата). Тексты предназначены для извлечения узлов и рёбер
графа знаний (GraphRAG).

[en] Download open source texts (Wikipedia plain-text via API) grouped by
topic into ``Docs/knowledge_sources/`` with an attribution header. Output is
meant for GraphRAG node/edge extraction.

Usage:
    python scripts/fetch_knowledge_sources.py [--output Docs/knowledge_sources]
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]

USER_AGENT = (
    "agi_evolution_knowledge_sources/1.0 "
    "(research knowledge-graph ingestion; contact: recettivo@gmail.com)"
)
LICENSE = "CC BY-SA 4.0 (Wikipedia)"


@dataclass(frozen=True)
class Source:
    lang: str
    title: str
    topic: str
    slug: str
    role: str


# [ru] Роли: sailing — парусники и движение под ветром; hydro — гидродинамика
#     (обтекание жидкостью); aero — газ/аэродинамика; mechanics — силы и
#     равнодействующая. slug — имя файла.
SOURCES: Tuple[Source, ...] = (
    # ---------------------------------------------------------- sailing (ru)
    Source("ru", "Парусное судно", "sailing", "parusnoe_sudno", "судно под парусом"),
    Source("ru", "Парус", "sailing", "parus", "парус как движитель"),
    Source("ru", "Курс относительно ветра", "sailing", "kurs_otnositelno_vetra", "курсы: фордевинд/бейдевинд/галфвинд"),
    Source("ru", "Лавировка", "sailing", "lavirovka", "движение против ветра зигзагом"),
    Source("ru", "Оверштаг", "sailing", "overshtag", "поворот против ветра"),
    Source("ru", "Вымпельный ветер", "sailing", "vympelny_veter", "скорость и угол вымпельного ветра"),
    Source("ru", "Истинный ветер", "sailing", "istinny_veter", "истинный ветер"),
    Source("ru", "Яхта", "sailing", "yahta", "парусная яхта"),
    Source("ru", "Киль", "sailing", "kil", "киль: гидродинамический профиль"),
    Source("ru", "Шверт", "sailing", "shvert", "шверт: боковое сопротивление"),
    Source("ru", "Руль", "sailing", "rul", "руль и управление"),
    Source("ru", "Стаксель", "sailing", "staksel", "передний парус"),
    Source("ru", "Гик", "sailing", "gik", "гик и рангоут"),
    # ---------------------------------------------------------- sailing (en)
    Source("en", "Forces on sails", "sailing", "forces_on_sails_en", "силы, действующие на парус"),
    Source("en", "Point of sail", "sailing", "point_of_sail_en", "курсы относительно ветра"),
    Source("en", "Sailing faster than the wind", "sailing", "sailing_faster_than_wind_en", "быстрее ветра"),
    Source("en", "Apparent wind", "sailing", "apparent_wind_en", "вымпельный ветер"),
    Source("en", "Tacking (sailing)", "sailing", "tacking_en", "лавировка"),
    Source("en", "Sail", "sailing", "sail_en", "парус"),
    Source("en", "Keel", "sailing", "keel_en", "киль"),
    Source("en", "Centerboard", "sailing", "centerboard_en", "шверт"),
    # ------------------------------------------------------ hydrodynamics: ru
    Source("ru", "Гидродинамика", "hydrodynamics", "gidrodinamika", "наука о движении жидкости"),
    Source("ru", "Лобовое сопротивление", "hydrodynamics", "lobovoe_soprotivlenie", "сила сопротивления среды"),
    Source("ru", "Пограничный слой", "hydrodynamics", "pogranichny_sloy", "пограничный слой"),
    Source("ru", "Закон Архимеда", "hydrodynamics", "zakon_arhimeda", "выталкивающая сила"),
    Source("ru", "Закон Стокса", "hydrodynamics", "zakon_stoksa", "сопротивление при малых Re"),
    Source("ru", "Число Рейнольдса", "hydrodynamics", "chislo_reyboldsa", "режим обтекания"),
    Source("ru", "Вязкость", "hydrodynamics", "vyazkost", "вязкость жидкости"),
    Source("ru", "Уравнение Навье — Стокса", "hydrodynamics", "uravnenie_navie_stoksa", "уравнения движения жидкости"),
    # ------------------------------------------------------ hydrodynamics: en
    Source("en", "Drag (physics)", "hydrodynamics", "drag_en", "сила сопротивления, формы тел"),
    Source("en", "Drag coefficient", "hydrodynamics", "drag_coefficient_en", "коэффициент сопротивления форм"),
    Source("en", "Potential flow", "hydrodynamics", "potential_flow_en", "потенциальное обтекание"),
    Source("en", "Boundary layer", "hydrodynamics", "boundary_layer_en", "пограничный слой"),
    Source("en", "Hydrodynamics", "hydrodynamics", "hydrodynamics_en", "гидродинамика (en)"),
    # ----------------------------------------------------- aerodynamics: ru
    Source("ru", "Аэродинамика", "aerodynamics", "aerodinamika", "наука об обтекании газом"),
    Source("ru", "Подъёмная сила", "aerodynamics", "podyomnaya_sila", "подъёмная сила крыла"),
    Source("ru", "Аэродинамический профиль", "aerodynamics", "aerodinamicheskiy_profil", "профиль крыла"),
    Source("ru", "Угол атаки", "aerodynamics", "ugol_ataki", "угол атаки"),
    Source("ru", "Закон Бернулли", "aerodynamics", "zakon_bernulli", "связь давления и скорости"),
    Source("ru", "Эффект Магнуса", "aerodynamics", "effekt_magnusa", "вращающийся цилиндр"),
    # ----------------------------------------------------- aerodynamics: en
    Source("en", "Lift (force)", "aerodynamics", "lift_en", "подъёмная сила"),
    Source("en", "Airfoil", "aerodynamics", "airfoil_en", "крыловой профиль"),
    Source("en", "Angle of attack", "aerodynamics", "angle_of_attack_en", "угол атаки"),
    Source("en", "Induced drag", "aerodynamics", "induced_drag_en", "индуктивное сопротивление"),
    Source("en", "Kutta–Joukowski theorem", "aerodynamics", "kutta_joukowski_en", "циркуляция и сила"),
    Source("en", "Bernoulli's principle", "aerodynamics", "bernoulli_en", "уравнение Бернулли"),
    # -------------------------------------------------------- mechanics (ru)
    Source("ru", "Сила", "mechanics", "sila", "сила"),
    Source("ru", "Евклидов вектор", "mechanics", "vektor", "векторы, сложение"),
    Source("ru", "Законы Ньютона", "mechanics", "zakony_nyutona", "законы Ньютона"),
    Source("ru", "Сложение векторов", "mechanics", "slozhenie_vektorov", "сложение векторов, равнодействующая"),
    Source("ru", "Статика", "mechanics", "statika", "равновесие сил"),
    Source("ru", "Момент силы", "mechanics", "moment_sily", "момент силы"),
    # -------------------------------------------------------- mechanics (en)
    Source("en", "Net force", "mechanics", "net_force_en", "равнодействующая сила"),
    Source("en", "Euclidean vector", "mechanics", "vector_en", "векторная алгебра"),
    Source("en", "Parallelogram of force", "mechanics", "parallelogram_of_force_en", "параллелограмм сил"),
    Source("en", "Newton's laws of motion", "mechanics", "newtons_laws_en", "законы Ньютона"),
    Source("en", "Free body diagram", "mechanics", "free_body_diagram_en", "схема сил на тело"),
)

TOPIC_TITLES: Dict[str, str] = {
    "sailing": "Парусные лодки и движение под действием ветра",
    "hydrodynamics": "Гидродинамика: обтекание тела жидкостью и силы",
    "aerodynamics": "Обтекание тела потоком газа и аэродинамические силы",
    "mechanics": "Силы на твёрдое тело и вектор равнодействующей",
}


MIRROR_BASES: Dict[Tuple[str, str], str] = {
    ("wikipedia", "ru"): "https://ru.wikipedia.org/w/api.php",
    ("wikipedia", "en"): "https://en.wikipedia.org/w/api.php",
    # [ru] РУВИКИ — российская вики-энциклопедия; доступна там, где Википедия
    #     блокируется по TLS. Ходит только для русского языка.
    ("ruwiki", "ru"): "https://ru.ruwiki.ru/api.php",
}


def api_base_for(mirror: str, lang: str, override: str = "") -> Optional[str]:
    if override:
        return override.format(lang=lang)
    if (mirror, lang) in MIRROR_BASES:
        return MIRROR_BASES[(mirror, lang)]
    if mirror == "wikipedia":
        return f"https://{lang}.wikipedia.org/w/api.php"
    return None


def fetch_extract(
    api_base: str,
    title: str,
    *,
    timeout: int = 40,
    retries: int = 3,
) -> Optional[Dict[str, str]]:
    """Return ``{"title", "extract", "url"}`` or ``None`` when the page is absent.

    Network errors are retried with exponential backoff; the last error is raised.
    """
    params = {
        "action": "query",
        "format": "json",
        "prop": "extracts",
        "explaintext": "1",
        "redirects": "1",
        "titles": title,
    }
    url = api_base + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    last_error: Optional[BaseException] = None
    for attempt in range(max(1, int(retries))):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = json.load(response)
            break
        except Exception as exc:  # noqa: BLE001 - network dependent
            last_error = exc
            if attempt + 1 >= max(1, int(retries)):
                raise
            time.sleep(min(10.0, 1.5 * (2 ** attempt)))
    else:  # pragma: no cover - defensive
        raise last_error if last_error else RuntimeError("unreachable")
    pages = data.get("query", {}).get("pages", {})
    for page in pages.values():
        if "missing" in page:
            return None
        extract = page.get("extract") or ""
        resolved = page.get("title") or title
        site_root = api_base.rsplit("/api.php", 1)[0]
        page_url = site_root + "/wiki/" + resolved.replace(" ", "_")
        return {"title": resolved, "extract": extract, "url": page_url}
    return None


def build_document(source: Source, fetched: Dict[str, str], retrieved: str) -> str:
    return (
        "<!--\n"
        f" Источник: {fetched['url']}\n"
        f" Лицензия: {LICENSE}\n"
        f" Язык: {source.lang}\n"
        f" Тема: {source.topic} ({TOPIC_TITLES.get(source.topic, source.topic)})\n"
        f" Роль в задаче: {source.role}\n"
        f" Получено: {retrieved}\n"
        " Назначение: исходный текст для извлечения узлов и рёбер графа знаний (GraphRAG).\n"
        "-->\n\n"
        f"# {fetched['title']}\n\n"
        f"{fetched['extract'].strip()}\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        default=str(ROOT / "Docs" / "knowledge_sources"),
        help="Каталог назначения",
    )
    parser.add_argument(
        "--only",
        default="",
        help="Загрузить только указанные темы (через запятую)",
    )
    parser.add_argument("--delay", type=float, default=0.2)
    parser.add_argument(
        "--mirror",
        default="auto",
        choices=("auto", "wikipedia", "ruwiki"),
        help="Источник: auto — Википедия, при недоступности РУВИКИ (ru)",
    )
    parser.add_argument(
        "--api-base",
        default="",
        help="Явный MediaWiki API, например https://ru.ruwiki.ru/api.php ({lang})",
    )
    parser.add_argument("--timeout", type=int, default=40, help="Таймаут запроса, с")
    parser.add_argument("--retries", type=int, default=3, help="Повторов на запрос")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Перекачать существующие файлы (по умолчанию они пропускаются)",
    )
    args = parser.parse_args()

    output = Path(args.output)
    retrieved = date.today().isoformat()
    wanted = {item.strip() for item in args.only.split(",") if item.strip()}
    sources = [
        source for source in SOURCES if not wanted or source.topic in wanted
    ]

    def bases_for(lang: str) -> List[Tuple[str, str]]:
        """Ordered (mirror, api_base) candidates for a language."""
        order = []
        if args.api_base:
            base = api_base_for("", lang, args.api_base)
            if base:
                order.append(("custom", base))
        if args.mirror in ("auto", "wikipedia"):
            base = api_base_for("wikipedia", lang)
            if base:
                order.append(("wikipedia", base))
        if args.mirror in ("auto", "ruwiki"):
            base = api_base_for("ruwiki", lang)
            if base:
                order.append(("ruwiki", base))
        return order

    report: List[Dict[str, object]] = []
    errors = 0
    for source in sources:
        directory = output / source.topic
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{source.slug}.md"
        if path.exists() and not args.force:
            report.append({
                "topic": source.topic,
                "title": source.title,
                "file": str(path.relative_to(output)),
                "language": source.lang,
                "status": "skipped (exists)",
            })
            print(f"[skip] {source.topic:14} {source.title} (уже сохранено)")
            continue
        fetched: Optional[Dict[str, str]] = None
        last_error = ""
        for mirror, base in bases_for(source.lang):
            try:
                fetched = fetch_extract(
                    base,
                    source.title,
                    timeout=args.timeout,
                    retries=args.retries,
                )
                break
            except Exception as exc:  # noqa: BLE001 - network dependent
                last_error = f"{mirror}: {type(exc).__name__}: {exc}"
                print(
                    f"[warn] {source.lang}:{source.title} via {mirror} -> {exc}",
                    file=sys.stderr,
                )
        if fetched is None:
            errors += 1
            report.append({
                "topic": source.topic,
                "title": source.title,
                "status": (
                    "missing or too short"
                    if last_error == ""
                    else f"error: {last_error}"
                ),
            })
            if last_error:
                print(f"[err ] {source.lang}:{source.title} -> {last_error}", file=sys.stderr)
            else:
                print(f"[miss] {source.lang}:{source.title}", file=sys.stderr)
            continue
        if len(fetched["extract"].strip()) < 200:
            report.append({
                "topic": source.topic,
                "title": source.title,
                "status": "missing or too short",
            })
            print(f"[miss] {source.lang}:{source.title}", file=sys.stderr)
            continue
        path.write_text(build_document(source, fetched, retrieved), encoding="utf-8")
        report.append({
            "topic": source.topic,
            "title": fetched["title"],
            "file": str(path.relative_to(output)),
            "language": source.lang,
            "chars": len(fetched["extract"]),
            "status": "ok",
        })
        print(f"[ok  ] {source.topic:14} {fetched['title']} ({len(fetched['extract'])} chars)")
        time.sleep(max(0.0, float(args.delay)))

    (output / "fetch_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    write_readme(output, report, retrieved)
    ok = sum(1 for item in report if item["status"] == "ok")
    skipped = sum(1 for item in report if item["status"] == "skipped (exists)")
    print(f"\nГотово: загружено {ok}, пропущено {skipped}, ошибок {errors} из {len(sources)}")
    if errors and not ok and not skipped:
        print(
            "Сеть недоступна. Если Википедия блокируется, попробуйте:\n"
            "  HTTPS_PROXY=socks5h://127.0.0.1:1080 python scripts/fetch_knowledge_sources.py\n"
            "  python scripts/fetch_knowledge_sources.py --mirror ruwiki",
            file=sys.stderr,
        )
    return 0 if (ok or skipped) else 1


def write_readme(output: Path, report: List[Dict[str, object]], retrieved: str) -> None:
    lines = [
        "# Тексты-источники для графа знаний (парусная лодка против ветра)",
        "",
        f"Загружено: {retrieved}. Источник — Википедия, лицензия "
        f"{LICENSE}. Тексты получены через официальный API (plain-text) и "
        "предназначены для извлечения узлов и рёбер графа знаний (GraphRAG).",
        "",
        "Задача, под которую собран корпус: изобретение способа движения "
        "парусной лодки против ветра (курсом под углом к ветру).",
        "",
        "## Как пересобрать",
        "",
        "```bash",
        "python scripts/fetch_knowledge_sources.py",
        "python scripts/fetch_knowledge_sources.py --only sailing,mechanics",
        "```",
        "",
        "## Разделы",
        "",
    ]
    for topic, title in TOPIC_TITLES.items():
        items = [item for item in report if item["topic"] == topic and item["status"] == "ok"]
        if not items:
            continue
        lines.append(f"### {title} (`{topic}/`)")
        lines.append("")
        for item in items:
            lines.append(
                f"- [{item['title']}]({item['file']}) — "
                f"{item.get('language', '')}, {item.get('chars', 0)} символов"
            )
        lines.append("")
    lines.append("## Пропущенные статьи")
    lines.append("")
    missed = [item for item in report if item["status"] != "ok"]
    if missed:
        for item in missed:
            lines.append(f"- {item['title']} ({item['topic']}): {item['status']}")
    else:
        lines.append("- нет")
    lines.append("")
    (output / "README.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
