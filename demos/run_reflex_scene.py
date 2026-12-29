#!/usr/bin/env python3
# demos/run_reflex_scene.py
"""
[ru] Пространственная демонстрация подсистемы рефлексов.

Бот ходит по карте с объектами: бродит, находит еду и собирает её
(рефлекс ``rf-food-smell`` → grab), а наткнувшись на костёр — отходит на
безопасное расстояние (рефлексы ``rf-fire-avoid`` / ``rf-touch-heat`` →
retreat), не получая ожогов. Все действия бота комментируются в журнале.

Прогон — headless (без pygame): строится ``Universe``, ставится бот с геномом
по умолчанию, эпизод проходится пошагово. Каждый шаг рисуется как кадр
(ландшафт + объекты + путь и положение бота + панель состояния), из кадров
собираются GIF и MP4, пишутся журнал событий и HTML-галерея. Карта также
сохраняется как сценарий, чтобы её можно было открыть в pygame-интерфейсе
(``run_universe.py``).

[en] Spatial demonstration of the reflex subsystem: the bot roams the map,
finds food and collects it (reflex ``rf-food-smell`` -> grab), and when it meets
a campfire it steps back to a safe distance (reflexes ``rf-fire-avoid`` /
``rf-touch-heat`` -> retreat) without getting burned. Every action is logged.
Headless run; the map is also saved as a scenario for the pygame UI.

Usage:
    python3 demos/run_reflex_scene.py --open
"""

from __future__ import annotations

import argparse
import html
import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402
from PIL import Image  # noqa: E402

from agi_evolution.domain.entities.genome import BotGenome  # noqa: E402
from agi_evolution.environment import Universe, UniverseConfig  # noqa: E402
from agi_evolution.runtime.agent import Bot  # noqa: E402
from agi_evolution.runtime.embodiment import GridBody  # noqa: E402
from agi_evolution.applications.simulation.scenario_store import ScenarioStore  # noqa: E402

DEMO_TASK = "Собрать еду, обходя костры: блуждание, сбор еды, отход от огня"
SCENARIO_ID = "reflex_food_fire_demo"
SCENARIO_NAME = "Рефлексы: еда и костёр"
SEED = 7
STEPS = 45
MAP_W, MAP_H = 14, 12
BOT_START = (0, 0)
FIRES = ((2, 0), (-2, 4))
FOOD = ((0, 3), (3, -3), (-3, -3), (-4, 2))

LEVELS = ("reflex", "instinct", "emotion", "thinking", "consciousness")
LEVEL_TITLES = {
    "reflex": "РЕФЛЕКСЫ", "instinct": "ИНСТИНКТЫ", "emotion": "ЭМОЦИИ",
    "thinking": "МЫШЛЕНИЕ", "consciousness": "СОЗНАНИЕ",
}
# [ru] Человекочитаемые пояснения к правилам, которые видно в журнале.
RULE_NOTES = {
    "rf-food-smell": "рефлекс запаха: схватить еду",
    "rf-fire-avoid": "рефлекс жара: отойти от костра",
    "rf-touch-heat": "рефлекс ожога: отойти от источника жара",
    "rf-eat": "рефлекс голода: съесть единицу из запаса",
    "rf-loud-sound": "рефлекс громкого звука: отбежать",
    "in-explore": "инстинкт исследования: обойти карту",
    "in-food-detected": "инстинкт: подойти к еде",
}
ACTION_NOTES = {
    "grab": "собрал еду", "retreat": "отступил", "flee": "отбежал",
    "approach": "подошёл", "explore": "идёт исследовать", "eat": "съел еду",
    "wait": "ждёт",
}

TERRAIN_COLORS = {
    "plain": (119, 148, 92), "grass": (91, 146, 73), "forest": (45, 105, 63),
    "water": (53, 116, 169), "swamp": (81, 103, 79), "rock": (118, 118, 124),
    "sand": (193, 174, 117), "road": (151, 139, 120),
}
OBJECT_COLORS = {
    "food": (220, 210, 72), "fire": (239, 105, 42), "prey": (120, 198, 214),
    "predator": (206, 63, 70), "shelter": (176, 108, 74),
}
PALETTE = {
    "bg": (18, 22, 27), "panel": (28, 34, 42), "grid": (24, 29, 35),
    "text": (226, 232, 238), "muted": (142, 154, 166), "accent": (104, 220, 224),
    "gold": (245, 204, 84), "good": (140, 220, 140), "bad": (232, 110, 110),
    "bot": (104, 220, 224),
}

DEFAULT_OUT = ROOT / "png" / "reflex_scene"


def _color(rgb: Tuple[int, int, int]) -> Tuple[float, float, float]:
    return tuple(channel / 255.0 for channel in rgb)


def build_world(seed: int = SEED) -> Tuple[Universe, Bot]:
    config = UniverseConfig(
        width=MAP_W, height=MAP_H, seed=seed, mode="demo",
        scenario=SCENARIO_NAME, max_steps=STEPS, task=DEMO_TASK,
        success_criteria={},
    )
    universe = Universe(config)
    universe.execute("paint", terrain="forest", x0=-7, z0=2, x1=-4, z1=5)
    universe.execute("paint", terrain="water", x0=4, z0=-6, x1=6, z1=-4)
    universe.execute("set_terrain", x=0, z=0, terrain="road")
    for fx, fz in FIRES:
        # [ru] Треск приглушён ниже порога слухового рефлекса: сцена про жар.
        universe.add_fire(fx, fz, loudness=0.2)
    for fx, fz in FOOD:
        universe.add_food(fx, fz)
    bot = Bot(BotGenome.default(), GridBody(x=BOT_START[0], z=BOT_START[1], heading=0, seed=seed))
    universe.add_bot(bot)
    return universe, bot


def save_scenario(universe: Universe) -> Path:
    """[ru] Сохранить карту как сценарий, чтобы открыть её в pygame-интерфейсе."""
    definition = {
        "scenario_id": SCENARIO_ID,
        "name": SCENARIO_NAME,
        "mode": "demo",
        "task": DEMO_TASK,
        "max_steps": STEPS,
        "success_criteria": {"min_food_collected": len(FOOD), "min_health": 100.0},
        "landscape": universe.landscape.to_dict(),
        "objects": [obj.to_dict() for obj in universe.objects],
        "bot_start": {"x": float(BOT_START[0]), "z": float(BOT_START[1]), "heading": 0},
        "goal": None,
        "seed": SEED,
    }
    store = ScenarioStore()
    store.save(definition)
    return store.directory / f"{SCENARIO_ID}.json"


@dataclass
class Frame:
    step: int
    x: float
    z: float
    heading: Tuple[int, int]
    health: float
    food: int
    action: Optional[str]
    level: Optional[str]
    rule: Optional[str]
    objects: List[Dict[str, Any]] = field(default_factory=list)
    trail: List[Tuple[float, float]] = field(default_factory=list)
    log_tail: List[str] = field(default_factory=list)


def run_scene(universe: Universe, bot: Bot, steps: int = STEPS) -> List[Frame]:
    universe.execute("start")
    frames: List[Frame] = []
    trail: List[Tuple[float, float]] = [(bot.x, bot.z)]
    log_lines: List[str] = []

    def snapshot() -> Frame:
        decision = bot.last_decision
        action = getattr(getattr(decision, "action", None), "kind", None)
        level = getattr(decision, "source_level", None)
        rule = getattr(decision, "rule_id", None)
        objects = [
            {"kind": obj.kind, "x": obj.x, "z": obj.z, "active": bool(obj.active)}
            for obj in universe.objects
        ]
        note = RULE_NOTES.get(str(rule), ACTION_NOTES.get(str(action), str(action)))
        line = (
            f"[шаг {universe.step_index:>2}] ({round(bot.x):>2},{round(bot.z):>2}) "
            f"{LEVEL_TITLES.get(str(level), str(level)):9s} {rule or '-':16s} "
            f"{action or '-':9s} — {note} | еда={bot.food_collected} hp={round(bot.health)}"
        )
        log_lines.append(line)
        return Frame(
            step=universe.step_index, x=bot.x, z=bot.z,
            heading=tuple(bot.body.heading), health=float(bot.health),
            food=int(bot.food_collected), action=action, level=level, rule=rule,
            objects=objects, trail=list(trail), log_tail=list(log_lines[-8:]),
        )

    frames.append(snapshot())
    for _ in range(steps):
        if universe.finished:
            break
        universe.step()
        trail.append((bot.x, bot.z))
        frames.append(snapshot())
    return frames


def build_log(frames: Sequence[Frame]) -> str:
    header = [
        "# Журнал работы рефлексов (пространственная сцена)",
        f"# карта {MAP_W}x{MAP_H}, старт {BOT_START}, костры {list(FIRES)}, еда {list(FOOD)}",
        "",
    ]
    seen: List[str] = []
    for frame in frames[1:]:
        note = RULE_NOTES.get(str(frame.rule), ACTION_NOTES.get(str(frame.action), str(frame.action)))
        seen.append(
            f"[шаг {frame.step:>2}] ({round(frame.x):>2},{round(frame.z):>2}) "
            f"{LEVEL_TITLES.get(str(frame.level), str(frame.level)):9s} "
            f"{frame.rule or '-':16s} {frame.action or '-':9s} — {note} "
            f"| еда={frame.food} hp={round(frame.health)}"
        )
    return "\n".join(header + seen)


# ----------------------------------------------------------------- rendering
def _panel(ax) -> None:
    ax.set_facecolor(_color(PALETTE["panel"]))
    ax.set_xticks([]); ax.set_yticks([]); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    for spine in ax.spines.values():
        spine.set_color(_color(PALETTE["grid"]))


def _wrap(text: str, width: int = 46) -> str:
    words = str(text or "").split()
    lines, current = [], ""
    for word in words:
        if len(current) + len(word) + 1 <= width:
            current = f"{current} {word}".strip()
        else:
            lines.append(current); current = word
    if current:
        lines.append(current)
    return "\n".join(lines)


def _triangle(cx: float, cz: float, heading: Tuple[int, int], size: float = 0.45) -> List[Tuple[float, float]]:
    dx, dz = heading
    if dx == 0 and dz == 0:
        dx = 1
    length = (dx * dx + dz * dz) ** 0.5
    ux, uz = dx / length, dz / length
    px, pz = -uz, ux
    return [
        (cx + ux * size, cz + uz * size),
        (cx - ux * size * 0.6 + px * size * 0.6, cz - uz * size * 0.6 + pz * size * 0.6),
        (cx - ux * size * 0.6 - px * size * 0.6, cz - uz * size * 0.6 - pz * size * 0.6),
    ]


def draw_scene(ax, universe: Universe, frame: Frame) -> None:
    min_x, min_z, max_x, max_z = universe.landscape.bounds
    ax.set_facecolor(_color(PALETTE["bg"]))
    ax.set_xlim(min_x - 0.5, max_x + 0.5)
    ax.set_ylim(min_z - 0.5, max_z + 0.5)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks(range(min_x, max_x + 1)); ax.set_yticks(range(min_z, max_z + 1))
    ax.tick_params(colors=_color(PALETTE["muted"]), labelsize=6)
    for spine in ax.spines.values():
        spine.set_color(_color(PALETTE["grid"]))

    for x in range(min_x, max_x + 1):
        for z in range(min_z, max_z + 1):
            terrain = universe.terrain_at(x, z) or "plain"
            ax.add_patch(Rectangle((x - 0.5, z - 0.5), 1, 1,
                                   color=_color(TERRAIN_COLORS.get(terrain, (119, 148, 92))),
                                   ec=_color(PALETTE["grid"]), lw=0.4, zorder=0))

    for obj in frame.objects:
        if not obj["active"]:
            continue
        color = OBJECT_COLORS.get(obj["kind"], (200, 200, 200))
        if obj["kind"] == "fire":
            ax.add_patch(Circle((obj["x"], obj["z"]), 0.42, color=_color(color), zorder=3))
            ax.add_patch(Circle((obj["x"], obj["z"]), 0.62, color=_color(color), alpha=0.25, zorder=2))
        else:
            ax.add_patch(Circle((obj["x"], obj["z"]), 0.3, color=_color(color), zorder=3))

    if len(frame.trail) >= 2:
        ax.plot([p[0] for p in frame.trail], [p[1] for p in frame.trail],
                color=_color(PALETTE["bot"]), lw=1.4, alpha=0.55, zorder=4)
    ax.add_patch(Polygon(_triangle(frame.x, frame.z, frame.heading), closed=True,
                         color=_color(PALETTE["bot"]), zorder=6))
    ax.text(frame.x, frame.z + 0.55, "бот", color=_color(PALETTE["text"]), fontsize=7,
            ha="center", zorder=7)


def draw_panel(ax, frame: Frame, total: int) -> None:
    _panel(ax)
    ax.text(0.05, 0.975, "ПОДСИСТЕМА: РЕФЛЕКСЫ", color=_color(PALETTE["accent"]),
            fontsize=11.5, fontweight="bold", va="top")
    ax.text(0.05, 0.938, f"шаг {frame.step}/{total}", color=_color(PALETTE["muted"]),
            fontsize=8.5, va="top")

    y = 0.895
    for level in LEVELS:
        active = level == frame.level
        ax.text(0.05, y, ("▶ " if active else "• ") + LEVEL_TITLES[level],
                color=_color(PALETTE["gold"]) if active else _color(PALETTE["muted"]),
                fontsize=9.5, fontweight="bold" if active else "normal", va="top")
        y -= 0.034

    # Текущее решение.
    y -= 0.01
    action = frame.action or "—"
    ax.text(0.05, y, f"действие: {action}", color=_color(PALETTE["text"]),
            fontsize=10.0, fontweight="bold", va="top")
    y -= 0.036
    rule = frame.rule or "—"
    ax.text(0.05, y, f"правило: {rule}", color=_color(PALETTE["accent"]), fontsize=8.8, va="top")
    y -= 0.03
    note = RULE_NOTES.get(str(frame.rule), ACTION_NOTES.get(str(action), str(action)))
    for line in _wrap(note, 46).split("\n"):
        ax.text(0.05, y, line, color=_color(PALETTE["muted"]), fontsize=8.4, va="top")
        y -= 0.03

    # Состояние.
    y -= 0.015
    ax.text(0.05, y, "СОСТОЯНИЕ", color=_color(PALETTE["accent"]), fontsize=9.0,
            fontweight="bold", va="top")
    y -= 0.038
    rows = [
        ("здоровье", frame.health / 100.0, PALETTE["good"]),
        ("еда собрана", min(1.0, frame.food / max(1, len(FOOD))), PALETTE["gold"]),
    ]
    for title, value, color in rows:
        ax.text(0.05, y, title, color=_color(PALETTE["muted"]), fontsize=8.5, va="top")
        ax.plot([0.42, 0.95], [y - 0.012, y - 0.012], color=_color(PALETTE["grid"]), lw=4.0,
                solid_capstyle="round")
        ax.plot([0.42, 0.42 + 0.53 * max(0.0, min(1.0, value))], [y - 0.012, y - 0.012],
                color=_color(color), lw=4.0, solid_capstyle="round")
        ax.text(0.97, y, f"{value:.2f}", color=_color(PALETTE["text"]), fontsize=8.5,
                ha="right", va="top")
        y -= 0.038
    ax.text(0.05, y, "еда:", color=_color(PALETTE["muted"]), fontsize=8.5, va="top")
    ax.text(0.42, y, f"{frame.food} из {len(FOOD)}", color=_color(PALETTE["text"]),
            fontsize=8.5, va="top")
    y -= 0.028
    ax.text(0.05, y, "здоровье:", color=_color(PALETTE["muted"]), fontsize=8.5, va="top")
    ax.text(0.42, y, f"{round(frame.health)}", color=_color(PALETTE["text"]), fontsize=8.5, va="top")

    # Журнал (хвост).
    y -= 0.04
    ax.text(0.05, y, "ЖУРНАЛ СОБЫТИЙ", color=_color(PALETTE["accent"]), fontsize=9.0,
            fontweight="bold", va="top")
    y -= 0.036
    for line in frame.log_tail[-6:]:
        ax.text(0.05, y, line, color=_color(PALETTE["muted"]), fontsize=6.6, va="top",
                family="monospace")
        y -= 0.03


def render_frame(universe: Universe, frame: Frame, total: int, path: Path) -> None:
    fig = plt.figure(figsize=(12.6, 8.0), dpi=140)
    fig.patch.set_facecolor(_color(PALETTE["bg"]))
    fig.text(0.035, 0.965, "РЕФЛЕКСЫ НА КАРТЕ: ЕДА И КОСТЁР", color=_color(PALETTE["accent"]),
             fontsize=14, fontweight="bold", va="top")
    fig.text(0.035, 0.928, DEMO_TASK, color=_color(PALETTE["text"]), fontsize=10, va="top")
    scene = fig.add_axes([0.045, 0.055, 0.60, 0.83])
    panel = fig.add_axes([0.665, 0.055, 0.305, 0.83])
    draw_scene(scene, universe, frame)
    draw_panel(panel, frame, total)
    fig.savefig(path, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def build_contact_sheet(paths: Sequence[Path], output: Path) -> None:
    if not paths:
        return
    cols = 3
    rows = (len(paths) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 5.0, rows * 3.2), dpi=90)
    fig.patch.set_facecolor(_color(PALETTE["bg"]))
    flat = list(axes.flat) if hasattr(axes, "flat") else [axes]
    for ax in flat:
        ax.set_axis_off()
    for ax, path in zip(flat, paths):
        with Image.open(path) as image:
            ax.imshow(image.convert("RGB"))
        ax.set_axis_off()
    fig.suptitle("Рефлексы: блуждание, сбор еды, отход от огня", color=_color(PALETTE["text"]),
                 fontsize=14, fontweight="bold", y=0.997)
    fig.tight_layout(rect=[0, 0.02, 1, 0.975])
    fig.savefig(output, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def build_gif(paths: Sequence[Path], output: Path, size=(1400, 900)) -> None:
    images = []
    for path in paths:
        with Image.open(path) as image:
            rgb = image.convert("RGB")
            rgb.thumbnail(size, Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", size, PALETTE["bg"])
            canvas.paste(rgb, ((size[0] - rgb.width) // 2, (size[1] - rgb.height) // 2))
            images.append(canvas.convert("P", palette=Image.Palette.ADAPTIVE))
    durations = [900] * len(images)
    durations[-1] = 3500
    images[0].save(output, save_all=True, append_images=images[1:], duration=durations,
                   loop=0, optimize=False)


def build_mp4(paths: Sequence[Path], output: Path,
              durations: Optional[Sequence[float]] = None) -> Optional[Path]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not paths:
        return None
    if durations is None:
        durations = [0.9] * len(paths)
        durations = list(durations)
        durations[-1] = 3.5
    with tempfile.TemporaryDirectory() as tmp:
        list_file = Path(tmp) / "frames.txt"
        rows: List[str] = []
        for path, duration in zip(paths, durations):
            rows.append(f"file '{path.resolve()}'")
            rows.append(f"duration {duration}")
        rows.append(f"file '{paths[-1].resolve()}'")
        list_file.write_text("\n".join(rows) + "\n", encoding="utf-8")
        cmd = [
            ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
            "-vf", "fps=25,scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p",
            "-c:v", "libx264", "-movflags", "+faststart", str(output),
        ]
        if subprocess.run(cmd, capture_output=True).returncode != 0 or not output.exists():
            return None
    return output


def build_html(frames: Sequence[Frame], paths: Sequence[Path], output: Path) -> Path:
    esc = html.escape
    cards = "".join(
        f'<a class="card" href="{esc(p.name)}" target="_blank"><img src="{esc(p.name)}">'
        f'<div class="card-body"><b>Шаг {f.step}</b> · {esc(LEVEL_TITLES.get(str(f.level), str(f.level)))}'
        f'<div class="muted">{esc(f.action or "—")} — {esc(RULE_NOTES.get(str(f.rule), ""))}</div></div></a>'
        for p, f in zip(paths, frames)
    )
    gallery = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<title>Рефлексы на карте — {esc(DEMO_TASK)}</title><style>
body{{margin:0;padding:24px;background:#12161b;color:#e2e8ee;font-family:system-ui,"DejaVu Sans",sans-serif}}
h1,h2{{color:#68dce0}} .muted{{color:#8e9aa6;font-size:.88rem}}
.panel{{background:#1c222a;border:1px solid #2b323b;border-radius:12px;padding:16px;margin-bottom:18px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px}}
.card{{display:block;text-decoration:none;color:inherit;background:#161b21;border:1px solid #2b323b;border-radius:10px;overflow:hidden}}
.card img{{width:100%;display:block}} .card-body{{padding:10px}}
</style></head><body>
<h1>Рефлексы на карте: еда и костёр</h1>
<div class="panel"><b>Задача:</b> {esc(DEMO_TASK)}
<p class="muted">Бот бродит (инстинкт исследования), собирает еду (рефлекс запаха)
и отходит от костров (рефлекс жара). Карта сохранена как сценарий
«{esc(SCENARIO_NAME)}» — её можно открыть в run_universe.py.</p></div>
<div class="panel"><h2>Анимация</h2>
<a href="reflex_scene.gif" target="_blank"><img src="reflex_scene.gif" style="max-width:100%"></a></div>
<div class="panel"><h2>Кадры</h2><div class="grid">{cards}</div></div>
</body></html>"""
    path = output / "index.html"
    path.write_text(gallery, encoding="utf-8")
    return path


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT))
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--steps", type=int, default=STEPS)
    parser.add_argument("--open", "--show", dest="open_viewer", action="store_true")
    parser.add_argument("--no-mp4", action="store_true", help="Не собирать MP4 (нужен ffmpeg).")
    parser.add_argument("--no-save", action="store_true", help="Не сохранять карту как сценарий.")
    args = parser.parse_args(argv)

    universe, bot = build_world(args.seed)
    scenario_path = None if args.no_save else save_scenario(universe)
    frames = run_scene(universe, bot, args.steps)

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for pattern in ("frame_*.png", "contact_sheet.png", "reflex_scene.gif", "index.html", "summary.json", "events.log"):
        for existing in out.glob(pattern):
            existing.unlink()

    paths: List[Path] = []
    for frame in frames:
        path = out / f"frame_{frame.step:02d}.png"
        render_frame(universe, frame, frames[-1].step, path)
        paths.append(path)

    build_contact_sheet(paths, out / "contact_sheet.png")
    build_gif(paths, out / "reflex_scene.gif")
    mp4_path = None if args.no_mp4 else build_mp4(paths, out / "reflex_scene.mp4")

    log_text = build_log(frames)
    log_path = out / "events.log"
    log_path.write_text(log_text + "\n", encoding="utf-8")

    metrics = universe.metrics()
    summary = {
        "task": DEMO_TASK, "seed": args.seed,
        "scenario_id": None if args.no_save else SCENARIO_ID,
        "frames": len(frames),
        "food_collected": metrics["food_collected"],
        "fire_damage_taken": metrics["fire_damage_taken"],
        "health": metrics["total_health"],
        "explored_percent": metrics["explored_percent"],
        "log": log_text.splitlines(),
        "steps": [
            {"step": f.step, "x": round(f.x), "z": round(f.z), "action": f.action,
             "level": f.level, "rule": f.rule, "food": f.food, "health": round(f.health)}
            for f in frames
        ],
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2),
                                      encoding="utf-8")
    gallery = build_html(frames, paths, out)
    if args.open_viewer:
        import webbrowser
        webbrowser.open(gallery.resolve().as_uri())

    print(log_text)
    print()
    print("Рефлексы на карте: демонстрация готова.")
    print(f"  кадров         : {len(frames)}")
    print(f"  еда собрана    : {metrics['food_collected']} из {len(FOOD)}")
    print(f"  ожогов         : {metrics['fire_damage_taken']}")
    print(f"  HTML-галерея   : {gallery}")
    print(f"  GIF-анимация   : {out / 'reflex_scene.gif'}")
    print(f"  MP4-видео      : {mp4_path if mp4_path else '— (ffmpeg недоступен)'}")
    print(f"  журнал событий : {log_path}")
    if scenario_path:
        print(f"  сценарий (GUI) : {scenario_path}")
    if not args.open_viewer:
        print("\nСмотрите видео/галерею, либо повторите запуск с флагом --open")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
