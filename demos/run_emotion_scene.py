#!/usr/bin/env python3
# demos/run_emotion_scene.py
"""
[ru] Пространственная демонстрация подсистемы эмоций.

Бот ходит по карте с объектами. События среды (встреча с хищником, костёр,
еда, раненый соплеменник, звук, незнакомый объект) оцениваются эмоциональным
скилом ``EmotionSkill``: он назначает эмоцию (ярлык, интенсивность,
валентность, возбуждение) и **смещает приоритеты** действий бота. Текущая
эмоция и её влияние комментируются на каждом шаге.

Оценка идёт по таблице правил генома; в этом сценарии таблица расширена
ключами, соответствующими событиям пространства (по умолчанию таблица
настроена на текстовые описания). Прогон headless; карта сохраняется как
сценарий для pygame-интерфейса.

[en] Spatial demonstration of the emotion subsystem: the bot roams a map, the
environmental events are appraised by the real ``EmotionSkill`` (label,
intensity, valence, arousal) and the emotion modulates the bot's action
priorities. The current emotion and its effect are logged every step. Headless;
the map is saved as a scenario for the pygame UI.

Usage:
    python3 demos/run_emotion_scene.py --open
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

from agi_evolution.cognition.emotions.skill import (  # noqa: E402
    DEFAULT_APPRAISAL_RULES,
    EmotionSkill,
)
from agi_evolution.domain.entities.genome import BotGenome  # noqa: E402
from agi_evolution.environment import Universe, UniverseConfig  # noqa: E402
from agi_evolution.runtime.agent import Bot  # noqa: E402
from agi_evolution.runtime.embodiment import GridBody  # noqa: E402
from agi_evolution.applications.simulation.scenario_store import ScenarioStore  # noqa: E402

DEMO_TASK = "События среды → эмоции → смещение приоритетов поведения"
SCENARIO_ID = "emotion_scene_demo"
SCENARIO_NAME = "Эмоции: события и оценки"
SEED = 5
STEPS = 45
MAP_W, MAP_H = 16, 12
BOT_START = (0, 0)
FOOD = ((4, -3), (-4, -3), (3, 3), (-3, 4))
FIRES = ((0, 5),)
PREDATORS = ((6, 4),)
KINSMEN = ((2, 0), (-2, 0), (0, 2))

LEVELS = ("reflex", "instinct", "emotion", "thinking", "consciousness")
LEVEL_TITLES = {
    "reflex": "РЕФЛЕКСЫ", "instinct": "ИНСТИНКТЫ", "emotion": "ЭМОЦИИ",
    "thinking": "МЫШЛЕНИЕ", "consciousness": "СОЗНАНИЕ",
}
EMOTION_RU = {
    "fear": "СТРАХ", "joy": "РАДОСТЬ", "жалость": "ЖАЛОСТЬ", "surprise": "УДИВЛЕНИЕ",
    "anger": "ГНЕВ", "trust": "ДОВЕРИЕ", "empathy": "СОЧУВСТВИЕ", "интерес": "ИНТЕРЕС",
}
# [ru] Дополнительные правила оценки: сопоставляют события пространства
#      (тексты event_description) эмоциям. Событие среды — данные генома.
SPATIAL_APPRAISAL_RULES = [
    {"emotion": "joy", "keywords": ["едой", "еда"], "intensity": 0.7, "valence": 0.8,
     "arousal": 0.6, "boost": ["grab", "approach", "explore"]},
    {"emotion": "surprise", "keywords": ["слышен звук"], "intensity": 0.5, "valence": 0.0,
     "arousal": 0.7, "boost": ["investigate", "explore"]},
    {"emotion": "интерес", "keywords": ["рядом объект"], "intensity": 0.6, "valence": 0.5,
     "arousal": 0.6, "boost": ["investigate", "explore", "approach"]},
]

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
    "bg": (22, 16, 32), "panel": (39, 27, 63), "grid": (74, 54, 112),
    "text": (242, 236, 255), "muted": (182, 163, 222), "accent": (177, 140, 255),
    "gold": (255, 209, 102), "good": (140, 224, 140), "bad": (255, 123, 114),
    "bot": (104, 220, 224), "kin": (150, 190, 255), "injured": (255, 123, 114),
}

DEFAULT_OUT = ROOT / "png" / "emotion_scene"


def _color(rgb: Tuple[int, int, float]) -> Tuple[float, float, float]:
    return tuple(min(1.0, max(0.0, c / 255.0)) for c in rgb)


def build_genome() -> BotGenome:
    genome = BotGenome.default()
    # [ru] Пространственные правила идут первыми: событие пространства (текст
    #      event_description) должно выбирать эмоцию раньше общих текстовых правил.
    rules = SPATIAL_APPRAISAL_RULES + list(DEFAULT_APPRAISAL_RULES)
    for spec in genome.skills:
        if spec.get("kind") == "emotion":
            spec.setdefault("hyperparams", {})["rules"] = rules
    return genome


def build_world(seed: int = SEED) -> Tuple[Universe, Bot]:
    config = UniverseConfig(
        width=MAP_W, height=MAP_H, seed=seed, mode="demo",
        scenario=SCENARIO_NAME, max_steps=STEPS, task=DEMO_TASK, success_criteria={},
    )
    universe = Universe(config)
    universe.execute("paint", terrain="forest", x0=-8, z0=2, x1=-5, z1=5)
    universe.execute("paint", terrain="water", x0=5, z0=-6, x1=7, z1=-4)
    universe.execute("set_terrain", x=0, z=0, terrain="road")
    for fx, fz in FIRES:
        universe.add_fire(fx, fz, loudness=0.2)
    for fx, fz in FOOD:
        universe.add_food(fx, fz)
    for px, pz in PREDATORS:
        universe.add_predator(px, pz)
    bot = Bot(build_genome(), GridBody(x=BOT_START[0], z=BOT_START[1], heading=0, seed=seed))
    universe.add_bot(bot)
    for index, (kx, kz) in enumerate(KINSMEN):
        kin = Bot.spawn_kin(seed=100 + index, health=15.0)
        universe.add_kin(kin, x=kx, z=kz)
    return universe, bot


def save_scenario(universe: Universe) -> Path:
    definition = {
        "scenario_id": SCENARIO_ID,
        "name": SCENARIO_NAME,
        "mode": "demo",
        "task": DEMO_TASK,
        "max_steps": STEPS,
        "success_criteria": {},
        "landscape": universe.landscape.to_dict(),
        "objects": [obj.to_dict() for obj in universe.objects],
        "bot_start": {"x": float(BOT_START[0]), "z": float(BOT_START[1]), "heading": 0},
        "goal": None,
        "seed": SEED,
        "kinsmen": [{"x": float(x), "z": float(z), "heading": 0, "health": 15.0,
                     "food_reserve": 0, "seed": 100 + i}
                    for i, (x, z) in enumerate(KINSMEN)],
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
    event: str
    emotion: Optional[str]
    intensity: float
    valence: float
    arousal: float
    boosts: List[Dict[str, Any]] = field(default_factory=list)
    action: Optional[str] = None
    level: Optional[str] = None
    rule: Optional[str] = None
    objects: List[Dict[str, Any]] = field(default_factory=list)
    kinsmen: List[Dict[str, Any]] = field(default_factory=list)
    trail: List[Tuple[float, float]] = field(default_factory=list)
    log_tail: List[str] = field(default_factory=list)


def _emotion_of(bot: Bot) -> Tuple[Optional[str], float, float, float]:
    for skill in getattr(bot.mind, "skills", {}).values():
        if getattr(skill, "kind", "") == "emotion" and getattr(skill, "current", None):
            cur = skill.current
            return (str(cur.emotion), float(cur.intensity), float(cur.valence), float(cur.arousal))
    return None, 0.0, 0.0, 0.0


def _boost_table(bot: Bot) -> List[Dict[str, Any]]:
    best: Dict[str, Dict[str, Any]] = {}
    for proposal in getattr(bot.mind, "last_proposals", []) or []:
        factor = float(proposal.explanation.get("emotion_factor", 1.0) or 1.0)
        kind = proposal.action.kind
        entry = best.get(kind)
        if entry is None or proposal.priority > entry["priority"]:
            best[kind] = {"kind": kind, "factor": round(factor, 3),
                          "priority": round(float(proposal.priority), 3),
                          "level": proposal.level}
    table = list(best.values())
    table.sort(key=lambda item: (item["factor"] > 1.0, item["priority"]), reverse=True)
    return table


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
        perception = getattr(bot.mind, "last_perception", None) or {}
        event = str(perception.get("event_description", "")) if perception else ""
        emotion, intensity, valence, arousal = _emotion_of(bot)
        boosts = _boost_table(bot)
        objects = [{"kind": o.kind, "x": o.x, "z": o.z, "active": bool(o.active)}
                   for o in universe.objects]
        kinsmen = [{"x": float(b.x), "z": float(b.z),
                    "health": float(getattr(b, "health", 0.0) or 0.0)}
                   for b in universe.bots if b is not bot]
        label = EMOTION_RU.get(str(emotion), str(emotion or "—"))
        boosted = ", ".join(f"{i['kind']}×{i['factor']:.2f}" for i in boosts if i["factor"] > 1.0) or "—"
        line = (
            f"[шаг {universe.step_index:>2}] ({round(bot.x):>2},{round(bot.z):>2}) "
            f"«{event}» → {label} ({intensity:.2f}) усилила: {boosted} "
            f"| действие {action or '-':9s} ({LEVEL_TITLES.get(str(level), str(level))} {rule or '-'})"
        )
        log_lines.append(line)
        return Frame(
            step=universe.step_index, x=bot.x, z=bot.z, heading=tuple(bot.body.heading),
            health=float(bot.health), food=int(bot.food_collected), event=event,
            emotion=emotion, intensity=intensity, valence=valence, arousal=arousal,
            boosts=boosts[:6], action=action, level=level, rule=rule,
            objects=objects, kinsmen=kinsmen, trail=list(trail), log_tail=list(log_lines[-6:]),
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
        "# Журнал работы эмоций (пространственная сцена)",
        f"# карта {MAP_W}x{MAP_H}, старт {BOT_START}; еда {list(FOOD)}; костёр {list(FIRES)}; "
        f"хищник {list(PREDATORS)}; раненые соплеменники {list(KINSMEN)}",
        "",
    ]
    seen: List[str] = []
    for frame in frames[1:]:
        label = EMOTION_RU.get(str(frame.emotion), str(frame.emotion or "—"))
        boosted = ", ".join(f"{i['kind']}×{i['factor']:.2f}" for i in frame.boosts if i["factor"] > 1.0) or "—"
        seen.append(
            f"[шаг {frame.step:>2}] ({round(frame.x):>2},{round(frame.z):>2}) "
            f"«{frame.event}» → {label} "
            f"(инт {frame.intensity:.2f}, вал {frame.valence:+.2f}, возб {frame.arousal:.2f}) "
            f"усилила: {boosted} | действие {frame.action or '-'} "
            f"({LEVEL_TITLES.get(str(frame.level), str(frame.level))} {frame.rule or '-'})"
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


def _bar(ax, y: float, value: float, color, x0: float = 0.42, width: float = 0.53) -> None:
    ax.plot([x0, x0 + width], [y, y], color=_color(PALETTE["grid"]), lw=4.0, solid_capstyle="round")
    ax.plot([x0, x0 + width * max(0.0, min(1.0, value))], [y, y], color=_color(color), lw=4.0,
            solid_capstyle="round")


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
        elif obj["kind"] == "predator":
            ax.add_patch(Rectangle((obj["x"] - 0.35, obj["z"] - 0.35), 0.7, 0.7,
                                   color=_color(color), zorder=3))
        else:
            ax.add_patch(Circle((obj["x"], obj["z"]), 0.3, color=_color(color), zorder=3))
    for kin in frame.kinsmen:
        injured = kin["health"] < 30.0
        color = PALETTE["injured"] if injured else PALETTE["kin"]
        ax.add_patch(Circle((kin["x"], kin["z"]), 0.28, color=_color(color), zorder=4))
        ax.add_patch(Circle((kin["x"], kin["z"]), 0.42, color=_color(color),
                            fill=False, lw=1.2, alpha=0.6, zorder=4))
    if len(frame.trail) >= 2:
        ax.plot([p[0] for p in frame.trail], [p[1] for p in frame.trail],
                color=_color(PALETTE["bot"]), lw=1.4, alpha=0.55, zorder=5)
    ax.add_patch(Polygon(_triangle(frame.x, frame.z, frame.heading), closed=True,
                         color=_color(PALETTE["bot"]), zorder=6))
    ax.text(frame.x, frame.z + 0.55, "бот", color=_color(PALETTE["text"]), fontsize=7,
            ha="center", zorder=7)


def draw_panel(ax, frame: Frame, total: int) -> None:
    _panel(ax)
    ax.text(0.05, 0.975, "ПОДСИСТЕМА: ЭМОЦИИ", color=_color(PALETTE["accent"]),
            fontsize=11.5, fontweight="bold", va="top")
    ax.text(0.05, 0.938, f"шаг {frame.step}/{total}", color=_color(PALETTE["muted"]),
            fontsize=8.5, va="top")
    y = 0.895
    for level in LEVELS:
        active = level == "emotion"
        ax.text(0.05, y, ("▶ " if active else "• ") + LEVEL_TITLES[level],
                color=_color(PALETTE["gold"]) if active else _color(PALETTE["muted"]),
                fontsize=9.5, fontweight="bold" if active else "normal", va="top")
        y -= 0.032

    # Карточка эмоции.
    y -= 0.012
    label = EMOTION_RU.get(str(frame.emotion), str(frame.emotion or "—"))
    ax.text(0.05, y, f"ЭМОЦИЯ: {label}", color=_color(PALETTE["gold"]), fontsize=12.0,
            fontweight="bold", va="top")
    y -= 0.038
    for line in _wrap(f"событие: «{frame.event}»", 50).split("\n"):
        ax.text(0.05, y, line, color=_color(PALETTE["muted"]), fontsize=8.0, va="top")
        y -= 0.028
    y -= 0.008
    for title, value, color in (
        ("интенсивность", frame.intensity, PALETTE["accent"]),
        ("возбуждение", frame.arousal, PALETTE["gold"]),
    ):
        ax.text(0.05, y, title, color=_color(PALETTE["muted"]), fontsize=8.2, va="top")
        _bar(ax, y - 0.012, value, color, x0=0.42, width=0.53)
        ax.text(0.97, y, f"{value:.2f}", color=_color(PALETTE["text"]), fontsize=8.2,
                ha="right", va="top")
        y -= 0.034
    ax.text(0.05, y, "валентность", color=_color(PALETTE["muted"]), fontsize=8.2, va="top")
    _bar(ax, y - 0.012, (frame.valence + 1.0) / 2.0,
         PALETTE["good"] if frame.valence >= 0 else PALETTE["bad"], x0=0.42, width=0.53)
    ax.text(0.97, y, f"{frame.valence:+.2f}", color=_color(PALETTE["text"]), fontsize=8.2,
            ha="right", va="top")
    y -= 0.044

    boosted = [i for i in frame.boosts if i["factor"] > 1.0]
    names = ", ".join(i["kind"] for i in boosted) or "—"
    ax.text(0.05, y, f"усилила действия: {names}", color=_color(PALETTE["text"]),
            fontsize=8.4, va="top")
    y -= 0.032
    ax.text(0.05, y, f"решение: {frame.action or '—'} "
                     f"({LEVEL_TITLES.get(str(frame.level), str(frame.level))} {frame.rule or '—'})",
            color=_color(PALETTE["accent"]), fontsize=8.4, va="top")
    y -= 0.038

    # Смещение приоритетов.
    ax.text(0.05, y, "СМЕЩЕНИЕ ПРИОРИТЕТОВ", color=_color(PALETTE["accent"]), fontsize=8.8,
            fontweight="bold", va="top")
    y -= 0.03
    scale = max([i["priority"] for i in frame.boosts] + [1.0])
    for item in frame.boosts[:5]:
        active = item["factor"] > 1.0
        ax.text(0.05, y, f"{item['kind']}", color=_color(PALETTE["gold"]) if active else _color(PALETTE["muted"]),
                fontsize=7.6, va="top")
        _bar(ax, y - 0.008, item["priority"] / scale, PALETTE["accent"] if active else PALETTE["muted"],
             x0=0.42, width=0.42)
        ax.text(0.97, y, f"×{item['factor']:.2f}", color=_color(PALETTE["text"]), fontsize=7.2,
                ha="right", va="top")
        y -= 0.028

    y -= 0.014
    ax.text(0.05, y, "ЖУРНАЛ", color=_color(PALETTE["accent"]), fontsize=8.8, fontweight="bold", va="top")
    y -= 0.03
    for line in frame.log_tail[-4:]:
        ax.text(0.05, y, line, color=_color(PALETTE["muted"]), fontsize=6.2, va="top", family="monospace")
        y -= 0.026


def render_frame(universe: Universe, frame: Frame, total: int, path: Path) -> None:
    fig = plt.figure(figsize=(13.0, 8.0), dpi=140)
    fig.patch.set_facecolor(_color(PALETTE["bg"]))
    fig.text(0.035, 0.965, "ЭМОЦИИ НА КАРТЕ: СОБЫТИЯ И ОЦЕНКИ", color=_color(PALETTE["accent"]),
             fontsize=14, fontweight="bold", va="top")
    fig.text(0.035, 0.928, DEMO_TASK, color=_color(PALETTE["text"]), fontsize=10, va="top")
    scene = fig.add_axes([0.045, 0.055, 0.56, 0.83])
    panel = fig.add_axes([0.625, 0.055, 0.345, 0.83])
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
    fig.suptitle("Эмоции: события, оценка и смещение приоритетов", color=_color(PALETTE["text"]),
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
        f'<div class="card-body"><b>Шаг {f.step}</b> · {esc(EMOTION_RU.get(str(f.emotion), str(f.emotion or "—")))}'
        f'<div class="muted">{esc(f.event)} → {esc(f.action or "—")}</div></div></a>'
        for p, f in zip(paths, frames)
    )
    gallery = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<title>Эмоции на карте — {esc(DEMO_TASK)}</title><style>
body{{margin:0;padding:24px;background:#160f20;color:#f2ecff;font-family:system-ui,"DejaVu Sans",sans-serif}}
h1,h2{{color:#b18cff}} .muted{{color:#b6a3de;font-size:.88rem}}
.panel{{background:#271b3f;border:1px solid #4a3670;border-radius:12px;padding:16px;margin-bottom:18px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:14px}}
.card{{display:block;text-decoration:none;color:inherit;background:#1c1330;border:1px solid #4a3670;border-radius:10px;overflow:hidden}}
.card img{{width:100%;display:block}} .card-body{{padding:10px}}
</style></head><body>
<h1>Эмоции на карте: события и оценки</h1>
<div class="panel"><b>Задача:</b> {esc(DEMO_TASK)}
<p class="muted">Бот ходит по карте; события оцениваются эмоциональным скилом и
смещают приоритеты действий. Карта сохранена как сценарий «{esc(SCENARIO_NAME)}» —
её можно открыть в run_universe.py.</p></div>
<div class="panel"><h2>Анимация</h2>
<a href="emotion_scene.gif" target="_blank"><img src="emotion_scene.gif" style="max-width:100%"></a></div>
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
    for pattern in ("frame_*.png", "contact_sheet.png", "emotion_scene.gif", "index.html", "summary.json", "events.log"):
        for existing in out.glob(pattern):
            existing.unlink()

    paths: List[Path] = []
    for frame in frames:
        path = out / f"frame_{frame.step:02d}.png"
        render_frame(universe, frame, frames[-1].step, path)
        paths.append(path)

    build_contact_sheet(paths, out / "contact_sheet.png")
    build_gif(paths, out / "emotion_scene.gif")
    mp4_path = None if args.no_mp4 else build_mp4(paths, out / "emotion_scene.mp4")

    log_text = build_log(frames)
    log_path = out / "events.log"
    log_path.write_text(log_text + "\n", encoding="utf-8")

    metrics = universe.metrics()
    summary = {
        "task": DEMO_TASK, "seed": args.seed,
        "scenario_id": None if args.no_save else SCENARIO_ID, "frames": len(frames),
        "emotions": sorted({f.emotion for f in frames if f.emotion}),
        "events": sorted({f.event for f in frames if f.event}),
        "food_collected": metrics["food_collected"], "greetings": metrics["greetings"],
        "health": metrics["total_health"], "log": log_text.splitlines(),
        "steps": [
            {"step": f.step, "x": round(f.x), "z": round(f.z), "event": f.event,
             "emotion": f.emotion, "intensity": round(f.intensity, 3),
             "valence": round(f.valence, 3), "arousal": round(f.arousal, 3),
             "boosted": [i["kind"] for i in f.boosts if i["factor"] > 1.0],
             "action": f.action, "level": f.level, "rule": f.rule,
             "food": f.food, "health": round(f.health)}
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
    print("Эмоции на карте: демонстрация готова.")
    print(f"  кадров         : {len(frames)}")
    print(f"  эмоции в сцене : {', '.join(EMOTION_RU.get(e, e) for e in summary['emotions'])}")
    print(f"  события        : {', '.join(summary['events'])}")
    print(f"  HTML-галерея   : {gallery}")
    print(f"  GIF-анимация   : {out / 'emotion_scene.gif'}")
    print(f"  MP4-видео      : {mp4_path if mp4_path else '— (ffmpeg недоступен)'}")
    print(f"  журнал событий : {log_path}")
    if scenario_path:
        print(f"  сценарий (GUI) : {scenario_path}")
    if not args.open_viewer:
        print("\nСмотрите видео/галерею, либо повторите запуск с флагом --open")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
