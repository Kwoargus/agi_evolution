#!/usr/bin/env python3
# demos/run_reflex_demo.py
"""
[ru] Демо подсистемы рефлексов: пороговые правила «стимул -> реакция».

Прогоняет реальный ``ReflexSkill`` по характерным стимулам (излучение, огонь,
хищник, касание стены, запах еды, конкуренция правил) и рисует покадровую
схему: текущий стимул с порогом, мгновенную реакцию, таблицу правил и панельЯ никак не могу
состояния пяти уровней психики. Результат — кадры, сводный лист, GIF,
HTML-галерея и JSON.

[en] Demonstration of the reflex subsystem: threshold rules "stimulus ->
reaction". Runs the real ``ReflexSkill`` over representative stimuli and renders
a per-beat schematic: the current stimulus with its threshold, the instant
reaction, the rule table and a five-level state panel. Output: frames, contact
sheet, GIF, HTML gallery and JSON summary.

Usage:
    python3 demos/run_reflex_demo.py --open
"""

from __future__ import annotations

import argparse
import html
import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402
from PIL import Image  # noqa: E402

from agi_evolution.cognition.reflexes.skill import ReflexSkill  # noqa: E402
from agi_evolution.domain.entities.genome import BotGenome  # noqa: E402
from agi_evolution.domain.values.action import Perception  # noqa: E402

DEMO_TASK = "Мгновенная реакция на пороговые стимулы — без анализа и планирования"

LEVELS = ("reflex", "instinct", "emotion", "thinking", "consciousness")
LEVEL_TITLES = {
    "reflex": "РЕФЛЕКСЫ", "instinct": "ИНСТИНКТЫ", "emotion": "ЭМОЦИИ",
    "thinking": "МЫШЛЕНИЕ", "consciousness": "СОЗНАНИЕ",
}

DEFAULT_OUT = ROOT / "png" / "reflex_demo"

PALETTE = {
    "bg": "#2a1410", "panel": "#3d1d17", "grid": "#7a3b2a", "text": "#ffeee6",
    "muted": "#d9a48f", "accent": "#ff8a4c", "good": "#8fe08a", "warn": "#ffcf6c",
    "gold": "#ffd166", "bar": "#ff9d5c", "idle": "#8a5b4a",
}

# [ru] Таблица правил «стимул -> реакция» (реальные правила скила).
REFLEX_RULES = [
    {"id": "rf-fire-flee", "signal_type": "fire_temperature", "signal_threshold": 0.60,
     "action": "flee", "priority": 1.7, "target_key": "threat_position"},
    {"id": "rf-radiation-avoid", "signal_type": "radiation_pain", "signal_threshold": 0.30,
     "action": "retreat", "priority": 1.6},
    {"id": "rf-predator-avoid", "signal_type": "threat", "signal_threshold": 0.50,
     "action": "avoid", "priority": 1.5, "target_key": "threat_position"},
    {"id": "rf-touch-turn", "signal_type": "touch", "expected": "wall",
     "action": "turn", "priority": 1.2},
    {"id": "rf-food-approach", "signal_type": "food_smell", "signal_threshold": 0.40,
     "action": "approach", "priority": 1.0},
]

# [ru] Сценарий: последовательность стимулов (в т.ч. конкуренция нескольких).
SCENARIO = [
    {"title": "Спокойствие", "signal": "radiation_pain", "value": 0.12,
     "note": "Слабый сигнал излучения ниже порога: рефлекс молчит."},
    {"title": "На пороге", "signal": "radiation_pain", "value": 0.30,
     "note": "Сигнал равен порогу — правило не срабатывает (условие строгое «>»)."},
    {"title": "Болевой импульс", "signal": "radiation_pain", "value": 0.55,
     "note": "Излучение превысило порог: мгновенное отступление, до анализа."},
    {"title": "Сильная боль", "signal": "radiation_pain", "value": 0.95,
     "note": "Чем выше сигнал над порогом, тем выше уверенность рефлекса."},
    {"title": "Огонь", "signal": "fire_temperature", "value": 0.75,
     "note": "Высокий приоритет: бегство от жара перебивает прочие рефлексы."},
    {"title": "Хищник", "signal": "threat", "value": 0.80,
     "note": "Угроза выше порога: уход от хищника (действие avoid)."},
    {"title": "Стена", "signal": "touch", "value": "wall",
     "note": "Строковый стимул: касание стены — поворот."},
    {"title": "Запах еды", "signal": "food_smell", "value": 0.65,
     "note": "Рефлекс подхода к еде (самый низкий приоритет)."},
    {"title": "Конкуренция правил", "multi": {"fire_temperature": 0.72, "radiation_pain": 0.45, "threat": 0.62},
     "note": "Несколько стимулов сразу: побеждает предложение с наибольшей оценкой."},
]

THREAT_POSITION = (7.0, 5.0)


def _numeric(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _threshold_for(signal: str) -> Optional[float]:
    for rule in REFLEX_RULES:
        if rule.get("signal_type") == signal:
            return rule.get("signal_threshold")
    return None


def _perception(step: Dict[str, Any]) -> Perception:
    signals: Dict[str, Any] = dict(step.get("multi") or {step["signal"]: step["value"]})
    signals["context"] = {"threat_position": THREAT_POSITION}
    return Perception(signals)


@dataclass
class ReflexBeat:
    """[ru] Один стимул и реакция на него."""
    index: int
    title: str
    note: str
    signal: str
    value: Any
    threshold: Optional[float]
    fired: bool
    rule_id: Optional[str]
    action: Optional[str]
    priority: Optional[float]
    confidence: Optional[float]
    latency: Optional[float]
    risk: Optional[float]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index, "title": self.title, "note": self.note,
            "signal": self.signal, "value": self.value, "threshold": self.threshold,
            "fired": self.fired, "rule_id": self.rule_id, "action": self.action,
            "priority": self.priority, "confidence": self.confidence,
            "latency": self.latency, "risk": self.risk,
        }


def run_demo() -> List[ReflexBeat]:
    genome = BotGenome.default()
    skill = ReflexSkill({"skill_id": "sk-reflex", "rules": REFLEX_RULES}, genome)
    beats: List[ReflexBeat] = []
    for index, step in enumerate(SCENARIO):
        perception = _perception(step)
        proposal = skill.propose(perception, mind=None)
        if proposal is not None:
            explanation = proposal.explanation
            beats.append(ReflexBeat(
                index=index, title=step["title"], note=step["note"],
                signal=str(explanation.get("signal")), value=explanation.get("value"),
                threshold=explanation.get("threshold"), fired=True,
                rule_id=proposal.rule_id, action=proposal.action.kind,
                priority=round(float(proposal.priority), 4),
                confidence=round(float(proposal.confidence), 4),
                latency=round(float(proposal.latency_ms), 3), risk=round(float(proposal.risk), 4),
            ))
        else:
            signal = step.get("signal") or next(iter(step.get("multi", {})), "?")
            beats.append(ReflexBeat(
                index=index, title=step["title"], note=step["note"],
                signal=signal, value=step.get("value"), threshold=_threshold_for(signal),
                fired=False, rule_id=None, action=None, priority=None, confidence=None,
                latency=None, risk=None,
            ))
    return beats


# ----------------------------------------------------------------- rendering
def _panel(ax) -> None:
    ax.set_facecolor(PALETTE["panel"])
    ax.set_xticks([]); ax.set_yticks([]); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    for spine in ax.spines.values():
        spine.set_color(PALETTE["grid"]); spine.set_linewidth(1.1)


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


def _bar(ax, y: float, value: float, color: str, x0: float = 0.36, width: float = 0.59) -> None:
    ax.plot([x0, x0 + width], [y, y], color=PALETTE["grid"], lw=4.0, solid_capstyle="round")
    ax.plot([x0, x0 + width * max(0.0, min(1.0, value))], [y, y], color=color, lw=4.0,
            solid_capstyle="round")


def draw_scene(ax, beat: ReflexBeat) -> None:
    ax.set_facecolor(PALETTE["bg"])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.set_xticks([]); ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color(PALETTE["grid"])

    ax.text(0.02, 0.97, "РЕФЛЕКС: стимул → реакция", color=PALETTE["accent"], fontsize=12.5,
            fontweight="bold", va="top")
    ax.text(0.02, 0.925, _wrap(DEMO_TASK, 60), color=PALETTE["muted"], fontsize=8.6, va="top")

    # Стимул.
    ax.add_patch(FancyBboxPatch((0.03, 0.70), 0.40, 0.14,
                                boxstyle="round,pad=0.012,rounding_size=0.03",
                                fc=PALETTE["panel"], ec=PALETTE["grid"]))
    ax.text(0.05, 0.805, f"СИГНАЛ: {beat.signal}", color=PALETTE["text"], fontsize=10.5,
            fontweight="bold", va="center")
    value_text = beat.value if beat.value is not None else "—"
    ax.text(0.05, 0.745, f"значение: {value_text}", color=PALETTE["accent"], fontsize=9.0, va="center")

    # Шкала «значение vs порог».
    numeric_value = _numeric(beat.value)
    if numeric_value is not None and isinstance(beat.threshold, (int, float)):
        x0, y0, w = 0.03, 0.605, 0.40
        ax.add_patch(Rectangle((x0, y0), w, 0.035, fc=PALETTE["idle"], ec=PALETTE["grid"]))
        color = PALETTE["bar"] if beat.fired else PALETTE["idle"]
        ax.add_patch(Rectangle((x0, y0), w * max(0.0, min(1.0, numeric_value)), 0.035,
                               fc=color, ec="none"))
        tx = x0 + w * max(0.0, min(1.0, float(beat.threshold)))
        ax.plot([tx, tx], [y0 - 0.018, y0 + 0.052], color=PALETTE["warn"], lw=2.0)
        ax.text(tx, y0 - 0.035, f"порог {beat.threshold}", color=PALETTE["warn"], fontsize=7.6,
                ha="center", va="top")
        ax.text(x0 + w, y0 - 0.035, f"{numeric_value:.2f}", color=PALETTE["text"], fontsize=7.6,
                ha="right", va="top")
    else:
        ax.text(0.04, 0.615, "строковый стимул — числового порога нет", color=PALETTE["muted"],
                fontsize=8.2, va="center")

    # Стрелка к реакции.
    ax.add_patch(FancyArrowPatch((0.23, 0.555), (0.23, 0.44), arrowstyle="-|>",
                                 mutation_scale=16,
                                 color=PALETTE["accent"] if beat.fired else PALETTE["idle"], lw=2.2))

    # Реакция.
    rcolor = PALETTE["good"] if beat.fired else PALETTE["idle"]
    ax.add_patch(FancyBboxPatch((0.03, 0.27), 0.40, 0.14,
                                boxstyle="round,pad=0.012,rounding_size=0.03",
                                fc=PALETTE["panel"], ec=rcolor))
    reaction = beat.action or "реакции нет"
    ax.text(0.23, 0.355, f"РЕАКЦИЯ: {reaction}", color=rcolor, fontsize=11.0, fontweight="bold",
            ha="center", va="center")
    if beat.fired:
        ax.text(0.23, 0.302,
                f"приоритет {beat.priority} · уверенность {beat.confidence} · задержка {beat.latency} мс",
                color=PALETTE["muted"], fontsize=7.4, ha="center", va="center")
    else:
        ax.text(0.23, 0.302, "ни одно правило не превысило порог", color=PALETTE["muted"],
                fontsize=7.8, ha="center", va="center")

    # Таблица правил.
    ax.text(0.50, 0.86, "ТАБЛИЦА ПРАВИЛ", color=PALETTE["accent"], fontsize=10.0,
            fontweight="bold", va="top")
    y = 0.80
    for rule in REFLEX_RULES:
        active = rule["id"] == beat.rule_id
        threshold = rule.get("signal_threshold")
        if threshold is not None:
            spec = f"{rule['signal_type']} > {threshold}"
        else:
            spec = f"{rule['signal_type']} == {rule.get('expected')}"
        ax.text(0.50, y, ("▶ " if active else "• ") + rule["id"],
                color=PALETTE["gold"] if active else PALETTE["muted"], fontsize=8.4,
                fontweight="bold" if active else "normal", va="top")
        ax.text(0.52, y - 0.030, f"{spec} → {rule['action']} (p={rule['priority']})",
                color=PALETTE["text"] if active else PALETTE["muted"], fontsize=7.4, va="top")
        y -= 0.074
    ax.text(0.50, y - 0.005, "контекст: threat_position из восприятия",
            color=PALETTE["muted"], fontsize=7.2, va="top")


def draw_panel(ax, beat: ReflexBeat, total: int) -> None:
    _panel(ax)
    ax.text(0.05, 0.975, "ПОДСИСТЕМА: РЕФЛЕКСЫ", color=PALETTE["accent"], fontsize=11.5,
            fontweight="bold", va="top")
    ax.text(0.05, 0.935, f"кадр {beat.index + 1}/{total}", color=PALETTE["muted"],
            fontsize=8.5, va="top")

    y = 0.885
    for level in LEVELS:
        active = level == "reflex"
        ax.text(0.05, y, ("▶ " if active else "• ") + LEVEL_TITLES[level],
                color=PALETTE["gold"] if active else PALETTE["muted"], fontsize=9.5,
                fontweight="bold" if active else "normal", va="top")
        y -= 0.036

    y -= 0.01
    ax.text(0.05, y, beat.title, color=PALETTE["text"], fontsize=10.5, fontweight="bold", va="top")
    y -= 0.045
    for line in _wrap(beat.note, 52).split("\n"):
        ax.text(0.05, y, line, color=PALETTE["muted"], fontsize=9.0, va="top")
        y -= 0.032

    y -= 0.02
    ax.text(0.05, y, "СОСТОЯНИЕ", color=PALETTE["accent"], fontsize=9.0, fontweight="bold", va="top")
    y -= 0.04
    rows = [
        ("сигнал", _numeric(beat.value) or 0.0, PALETTE["bar"]),
        ("порог", float(beat.threshold) if isinstance(beat.threshold, (int, float)) else 0.0,
         PALETTE["warn"]),
        ("уверенность", beat.confidence or 0.0, PALETTE["good"]),
        ("приоритет", (beat.priority or 0.0) / 2.0, PALETTE["gold"]),
    ]
    for title, value, color in rows:
        ax.text(0.05, y, title, color=PALETTE["muted"], fontsize=8.5, va="top")
        _bar(ax, y - 0.012, value, color)
        ax.text(0.97, y, f"{value:.2f}", color=PALETTE["text"], fontsize=8.5, ha="right", va="top")
        y -= 0.038

    y -= 0.02
    if beat.fired:
        ax.text(0.05, y, f"правило: {beat.rule_id}", color=PALETTE["text"], fontsize=8.8, va="top")
        y -= 0.034
        ax.text(0.05, y, f"действие: {beat.action} · задержка {beat.latency} мс · риск {beat.risk}",
                color=PALETTE["muted"], fontsize=8.4, va="top")
    else:
        ax.text(0.05, y, "сработавших правил нет", color=PALETTE["muted"], fontsize=8.8, va="top")


def render_frame(beat: ReflexBeat, total: int, path: Path) -> None:
    fig = plt.figure(figsize=(12.2, 8.2), dpi=140)
    fig.patch.set_facecolor(PALETTE["bg"])
    fig.text(0.035, 0.965, "РЕФЛЕКСЫ · ПОРОГОВАЯ РЕАКЦИЯ", color=PALETTE["accent"],
             fontsize=14, fontweight="bold", va="top")
    fig.text(0.035, 0.925, DEMO_TASK, color=PALETTE["text"], fontsize=10.5, va="top")
    scene = fig.add_axes([0.045, 0.075, 0.55, 0.80])
    panel = fig.add_axes([0.615, 0.075, 0.355, 0.80])
    draw_scene(scene, beat)
    draw_panel(panel, beat, total)
    fig.savefig(path, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def build_contact_sheet(paths: Sequence[Path], output: Path) -> None:
    if not paths:
        return
    cols = 3
    rows = (len(paths) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 5.0, rows * 3.5), dpi=90)
    fig.patch.set_facecolor(PALETTE["bg"])
    flat = list(axes.flat) if hasattr(axes, "flat") else [axes]
    for ax in flat:
        ax.set_axis_off()
    for ax, path in zip(flat, paths):
        with Image.open(path) as image:
            ax.imshow(image.convert("RGB"))
        ax.set_axis_off()
    fig.suptitle("Демонстрация подсистемы рефлексов", color=PALETTE["text"],
                 fontsize=14, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0.02, 1, 0.975])
    fig.savefig(output, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def build_gif(paths: Sequence[Path], output: Path, size=(1400, 950)) -> None:
    images = []
    for path in paths:
        with Image.open(path) as image:
            rgb = image.convert("RGB")
            rgb.thumbnail(size, Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", size, PALETTE["bg"])
            canvas.paste(rgb, ((size[0] - rgb.width) // 2, (size[1] - rgb.height) // 2))
            images.append(canvas.convert("P", palette=Image.Palette.ADAPTIVE))
    durations = [1600] * len(images)
    durations[-1] = 4200
    images[0].save(output, save_all=True, append_images=images[1:], duration=durations,
                   loop=0, optimize=False)


def build_html(beats: Sequence[ReflexBeat], frames: Sequence[Path], output: Path) -> Path:
    esc = html.escape
    cards = "".join(
        f'<a class="card" href="{esc(p.name)}" target="_blank"><img src="{esc(p.name)}">'
        f'<div class="card-body"><b>Кадр {i + 1}</b> · {"реакция" if b.fired else "покой"}'
        f'<div class="muted">{esc(b.title)} — {esc(b.signal)}</div></div></a>'
        for i, (p, b) in enumerate(zip(frames, beats))
    )
    gallery = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<title>Рефлексы — {esc(DEMO_TASK)}</title><style>
body{{margin:0;padding:24px;background:#2a1410;color:#ffeee6;font-family:system-ui,"DejaVu Sans",sans-serif}}
h1,h2{{color:#ff8a4c}} .muted{{color:#d9a48f;font-size:.88rem}}
.panel{{background:#3d1d17;border:1px solid #7a3b2a;border-radius:12px;padding:16px;margin-bottom:18px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}}
.card{{display:block;text-decoration:none;color:inherit;background:#341813;border:1px solid #7a3b2a;border-radius:10px;overflow:hidden}}
.card img{{width:100%;display:block}} .card-body{{padding:10px}}
</style></head><body>
<h1>Демонстрация подсистемы рефлексов</h1>
<div class="panel"><b>Задача:</b> {esc(DEMO_TASK)}
<p class="muted">Уровни: рефлексы → инстинкты → эмоции → мышление → сознание.
Правил: {len(REFLEX_RULES)}.</p></div>
<div class="panel"><h2>Анимация</h2>
<a href="reflex_demo.gif" target="_blank"><img src="reflex_demo.gif" style="max-width:100%"></a></div>
<div class="panel"><h2>Кадры</h2><div class="grid">{cards}</div></div>
</body></html>"""
    path = output / "index.html"
    path.write_text(gallery, encoding="utf-8")
    return path


def build_log(beats: Sequence[ReflexBeat]) -> str:
    """[ru] Журнал работы рефлексов по кадрам (для отслеживания событий)."""
    lines = ["# Журнал работы рефлексов (по кадрам)", ""]
    for beat in beats:
        if beat.fired:
            if beat.threshold is None:
                condition = f"{beat.signal}={beat.value} (строковый стимул)"
            else:
                condition = f"{beat.signal}={beat.value} > порог {beat.threshold}"
            lines.append(
                f"[кадр {beat.index:02d}] {condition} "
                f"→ {beat.rule_id} → действие {beat.action} "
                f"(приоритет {beat.priority}, уверенность {beat.confidence}, задержка {beat.latency} мс)"
            )
        else:
            threshold = beat.threshold if beat.threshold is not None else "—"
            lines.append(
                f"[кадр {beat.index:02d}] {beat.signal}={beat.value} ≤ порог {threshold} "
                f"→ реакции нет"
            )
    return "\n".join(lines)


def build_mp4(paths: Sequence[Path], output: Path,
              durations: Optional[Sequence[float]] = None) -> Optional[Path]:
    """[ru] Собрать MP4 из кадров через ffmpeg (если он доступен)."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not paths:
        return None
    if durations is None:
        durations = [1.6] * len(paths)
        durations = list(durations)
        durations[-1] = 4.0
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
        result = subprocess.run(cmd, capture_output=True)
        if result.returncode != 0 or not output.exists():
            return None
    return output


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT))
    parser.add_argument("--open", "--show", dest="open_viewer", action="store_true")
    parser.add_argument("--no-mp4", action="store_true", help="Не собирать MP4 (нужен ffmpeg).")
    args = parser.parse_args(argv)

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for pattern in ("frame_*.png", "contact_sheet.png", "reflex_demo.gif", "index.html", "summary.json"):
        for existing in out.glob(pattern):
            existing.unlink()

    beats = run_demo()
    frames: List[Path] = []
    for beat in beats:
        path = out / f"frame_{beat.index:02d}_{'fire' if beat.fired else 'idle'}.png"
        render_frame(beat, len(beats), path)
        frames.append(path)

    build_contact_sheet(frames, out / "contact_sheet.png")
    gif_path = out / "reflex_demo.gif"
    build_gif(frames, gif_path)
    mp4_path = None if args.no_mp4 else build_mp4(frames, out / "reflex_demo.mp4")

    log_text = build_log(beats)
    log_path = out / "events.log"
    log_path.write_text(log_text + "\n", encoding="utf-8")

    summary = {
        "task": DEMO_TASK,
        "rules": REFLEX_RULES,
        "beats": [beat.to_dict() for beat in beats],
        "fired": sum(1 for beat in beats if beat.fired),
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2),
                                      encoding="utf-8")
    gallery = build_html(beats, frames, out)
    if args.open_viewer:
        import webbrowser
        webbrowser.open(gallery.resolve().as_uri())

    print(log_text)
    print()
    print("Рефлексы: демонстрация готова.")
    print(f"  кадров         : {len(frames)} (сработало правил: {summary['fired']})")
    print(f"  HTML-галерея   : {gallery}")
    print(f"  GIF-анимация   : {gif_path}")
    print(f"  MP4-видео      : {mp4_path if mp4_path else '— (ffmpeg недоступен)'}")
    print(f"  журнал событий : {log_path}")
    print(f"  кадры и сводка : {out}")
    if not args.open_viewer:
        print("\nСмотрите HTML-галерею/GIF, либо повторите запуск с флагом --open")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
