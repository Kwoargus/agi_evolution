#!/usr/bin/env python3
# demos/run_emotion_demo.py
"""
[ru] Демо подсистемы эмоций: функциональная оценка события (Appraisal) и
модуляция приоритетов чужих предложений.

Прогоняет реальный ``EmotionSkill`` по характерным событиям (страх, радость,
жалость, удивление, гнев, доверие) и рисует покадровую схему: событие →
эмоциональная оценка (ярлык, интенсивность, валентность, возбуждение) →
смещение приоритетов набора кандидатных действий, плюс панель состояния пяти
уровней психики. Результат — кадры, сводный лист, GIF, HTML и JSON.

[en] Demonstration of the emotion subsystem: functional event appraisal and
modulation of other proposals' priorities. Runs the real ``EmotionSkill`` over
representative events and renders a per-beat schematic: event -> appraisal
(label, intensity, valence, arousal) -> priority shifts of a candidate action
set, plus a five-level state panel. Output: frames, contact sheet, GIF, HTML,
JSON.

Usage:
    python3 demos/run_emotion_demo.py --open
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
from typing import Any, Dict, List, Optional, Sequence

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
from PIL import Image  # noqa: E402

from agi_evolution.cognition.emotions.skill import EmotionSkill  # noqa: E402
from agi_evolution.domain.entities.genome import BotGenome  # noqa: E402
from agi_evolution.domain.values.action import Action, Perception, Proposal  # noqa: E402

DEMO_TASK = "Оценка события и смещение приоритетов поведения под эмоцией"

LEVELS = ("reflex", "instinct", "emotion", "thinking", "consciousness")
LEVEL_TITLES = {
    "reflex": "РЕФЛЕКСЫ", "instinct": "ИНСТИНКТЫ", "emotion": "ЭМОЦИИ",
    "thinking": "МЫШЛЕНИЕ", "consciousness": "СОЗНАНИЕ",
}
EN2RU = {"fear": "страх", "joy": "радость", "anger": "гнев", "surprise": "удивление",
         "trust": "доверие", "empathy": "сочувствие", "жалость": "жалость"}

DEFAULT_OUT = ROOT / "png" / "emotion_demo"

PALETTE = {
    "bg": "#1a1030", "panel": "#271846", "grid": "#4a3670", "text": "#f2ecff",
    "muted": "#b6a3de", "accent": "#b18cff", "good": "#8fe08a", "warn": "#ffcf6c",
    "gold": "#ffd166", "bad": "#ff7b72", "bar": "#b18cff", "base": "#6f5aa0",
}

# [ru] Кандидатные действия, чьи приоритеты смещает эмоция.
CANDIDATE_KINDS = ["flee", "hide", "approach", "investigate", "explore",
                   "share_food", "attack", "vocalize"]

# [ru] События: текст для оценки (ключевые слова из правил скила) и, для страха,
#      дополнительный сигнал угрозы.
EVENTS = [
    {"title": "Угроза", "event": "хищник рядом", "threat": 0.7,
     "note": "Хищник → страх: усиливаются бегство и уход в укрытие."},
    {"title": "Награда", "event": "радостная находка", "note": "Успех/еда → радость: подход, сближение, вокализация."},
    {"title": "Раненый сородич", "event": "соплеменник ранен", "note": "Чужое страдание → жалость: поделиться едой, подойти."},
    {"title": "Неизвестное", "event": "неизвестный объект", "note": "Новизна → удивление: исследование и обследование."},
    {"title": "Препятствие", "event": "стена блокирует путь", "note": "Помеха → гнев: атака и силовое продавливание."},
    {"title": "Союзник", "event": "соплеменник друг", "note": "Близкий сородич → доверие: сближение и вокализация."},
]


def _base_proposals() -> List[Proposal]:
    return [
        Proposal(skill_id="demo-base", level="instinct", action=Action(kind=kind),
                 priority=1.0, confidence=0.6, latency_ms=1.0, risk=0.1)
        for kind in CANDIDATE_KINDS
    ]


@dataclass
class EmotionBeat:
    """[ru] Одно событие, его оценка и смещение приоритетов."""
    index: int
    title: str
    note: str
    event: str
    emotion: Optional[str]
    intensity: float
    valence: float
    arousal: float
    cause: str
    expressive_action: Optional[str]
    expressive_intensity: Optional[float]
    modulation: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index, "title": self.title, "note": self.note, "event": self.event,
            "emotion": self.emotion, "intensity": round(self.intensity, 4),
            "valence": round(self.valence, 4), "arousal": round(self.arousal, 4),
            "cause": self.cause, "expressive_action": self.expressive_action,
            "expressive_intensity": self.expressive_intensity, "modulation": self.modulation,
        }


def run_demo() -> List[EmotionBeat]:
    genome = BotGenome.default()
    skill = EmotionSkill({"skill_id": "sk-emotion"}, genome)
    beats: List[EmotionBeat] = []
    for index, item in enumerate(EVENTS):
        perception = Perception({"event_description": item["event"], "context": {}})
        if "threat" in item:
            perception["threat"] = item["threat"]

        appraisal = skill.appraise(perception)
        proposal = skill.propose(perception, mind=None)
        modulated = skill.modulate(_base_proposals(), perception, None)

        modulation = []
        for kind, boosted in zip(CANDIDATE_KINDS, modulated):
            factor = float(boosted.explanation.get("emotion_factor", 1.0))
            modulation.append({"kind": kind, "base": 1.0,
                               "boosted": round(float(boosted.priority), 4),
                               "factor": round(factor, 4)})

        beats.append(EmotionBeat(
            index=index, title=item["title"], note=item["note"], event=item["event"],
            emotion=(appraisal.emotion if appraisal else None),
            intensity=(appraisal.intensity if appraisal else 0.0),
            valence=(appraisal.valence if appraisal else 0.0),
            arousal=(appraisal.arousal if appraisal else 0.0),
            cause=(appraisal.cause if appraisal else ""),
            expressive_action=(proposal.action.kind if proposal else None),
            expressive_intensity=(round(float(proposal.confidence), 4) if proposal else None),
            modulation=modulation,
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


def _signed_bar(ax, y: float, value: float, color: str, x0: float = 0.30, width: float = 0.24) -> None:
    center = x0 + width / 2.0
    ax.plot([x0, x0 + width], [y, y], color=PALETTE["grid"], lw=4.0, solid_capstyle="round")
    half = (width / 2.0) * max(-1.0, min(1.0, value))
    ax.plot([center, center + half], [y, y], color=color, lw=4.0, solid_capstyle="round")


def draw_scene(ax, beat: EmotionBeat) -> None:
    ax.set_facecolor(PALETTE["bg"])
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.set_xticks([]); ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_color(PALETTE["grid"])

    ax.text(0.02, 0.97, "ЭМОЦИИ: событие → оценка → приоритеты", color=PALETTE["accent"],
            fontsize=12.5, fontweight="bold", va="top")
    ax.text(0.02, 0.925, _wrap(DEMO_TASK, 60), color=PALETTE["muted"], fontsize=8.6, va="top")

    # Событие.
    ax.add_patch(FancyBboxPatch((0.03, 0.755), 0.42, 0.11,
                                boxstyle="round,pad=0.012,rounding_size=0.03",
                                fc=PALETTE["panel"], ec=PALETTE["grid"]))
    ax.text(0.05, 0.845, "СОБЫТИЕ", color=PALETTE["muted"], fontsize=8.2, va="center")
    ax.text(0.05, 0.795, f"«{beat.event}»", color=PALETTE["text"], fontsize=10.0,
            fontweight="bold", va="center")

    ax.add_patch(FancyArrowPatch((0.24, 0.745), (0.24, 0.665), arrowstyle="-|>", mutation_scale=16,
                                 color=PALETTE["accent"], lw=2.2))

    # Оценка.
    label = EN2RU.get(str(beat.emotion), str(beat.emotion or "—"))
    ax.add_patch(FancyBboxPatch((0.03, 0.36), 0.42, 0.29,
                                boxstyle="round,pad=0.012,rounding_size=0.03",
                                fc=PALETTE["panel"], ec=PALETTE["gold"]))
    ax.text(0.05, 0.615, f"ЭМОЦИЯ: {label}", color=PALETTE["gold"], fontsize=12.0,
            fontweight="bold", va="center")
    rows = [
        ("интенсивность", max(0.0, min(1.0, beat.intensity)), PALETTE["bar"], _bar),
        ("возбуждение", max(0.0, min(1.0, beat.arousal)), PALETTE["warn"], _bar),
    ]
    y = 0.545
    for title, value, color, drawer in rows:
        ax.text(0.05, y, title, color=PALETTE["muted"], fontsize=8.4, va="center")
        drawer(ax, y, value, color, x0=0.30, width=0.24)
        ax.text(0.60, y, f"{value:.2f}", color=PALETTE["text"], fontsize=8.4, va="center")
        y -= 0.052
    ax.text(0.05, y, "валентность", color=PALETTE["muted"], fontsize=8.4, va="center")
    _signed_bar(ax, y, beat.valence, PALETTE["good"] if beat.valence >= 0 else PALETTE["bad"],
                x0=0.30, width=0.24)
    ax.text(0.60, y, f"{beat.valence:+.2f}", color=PALETTE["text"], fontsize=8.4, va="center")
    y -= 0.05
    ax.text(0.05, y, f"причина: {_wrap(beat.cause, 40)}", color=PALETTE["muted"],
            fontsize=7.2, va="top")

    # Модуляция приоритетов.
    ax.text(0.50, 0.86, "СМЕЩЕНИЕ ПРИОРИТЕТОВ", color=PALETTE["accent"], fontsize=10.0,
            fontweight="bold", va="top")
    ax.text(0.50, 0.828, "тонкая — до эмоции, яркая — после", color=PALETTE["muted"],
            fontsize=7.2, va="top")
    y = 0.775
    scale = 2.0  # максимум приоритета = 1.0 * (1 + 1.0)
    for item in beat.modulation:
        factor = float(item["factor"])
        active = factor > 1.0
        ax.text(0.50, y, item["kind"], color=PALETTE["gold"] if active else PALETTE["muted"],
                fontsize=8.0, va="center")
        x0, w = 0.66, 0.30
        ax.plot([x0, x0 + w * item["base"] / scale], [y + 0.011, y + 0.011],
                color=PALETTE["base"], lw=3.0, solid_capstyle="round")
        ax.plot([x0, x0 + w * item["boosted"] / scale], [y - 0.011, y - 0.011],
                color=PALETTE["accent"] if active else PALETTE["base"], lw=3.0, solid_capstyle="round")
        if active:
            ax.text(0.97, y, f"×{factor:.2f}", color=PALETTE["text"], fontsize=7.0, ha="right",
                    va="center")
        y -= 0.086


def draw_panel(ax, beat: EmotionBeat, total: int) -> None:
    _panel(ax)
    ax.text(0.05, 0.975, "ПОДСИСТЕМА: ЭМОЦИИ", color=PALETTE["accent"], fontsize=11.5,
            fontweight="bold", va="top")
    ax.text(0.05, 0.935, f"кадр {beat.index + 1}/{total}", color=PALETTE["muted"],
            fontsize=8.5, va="top")

    y = 0.885
    for level in LEVELS:
        active = level == "emotion"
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
    ax.text(0.05, y, "ОЦЕНКА (Appraisal)", color=PALETTE["accent"], fontsize=9.0,
            fontweight="bold", va="top")
    y -= 0.04
    label = EN2RU.get(str(beat.emotion), str(beat.emotion or "—"))
    ax.text(0.05, y, f"эмоция: {label}", color=PALETTE["text"], fontsize=8.8, va="top")
    y -= 0.034
    rows = [
        ("интенсивность", max(0.0, min(1.0, beat.intensity)), PALETTE["bar"]),
        ("возбуждение", max(0.0, min(1.0, beat.arousal)), PALETTE["warn"]),
    ]
    for title, value, color in rows:
        ax.text(0.05, y, title, color=PALETTE["muted"], fontsize=8.5, va="top")
        _bar(ax, y - 0.012, value, color)
        ax.text(0.97, y, f"{value:.2f}", color=PALETTE["text"], fontsize=8.5, ha="right", va="top")
        y -= 0.038
    ax.text(0.05, y, "валентность", color=PALETTE["muted"], fontsize=8.5, va="top")
    _bar(ax, y - 0.012, (beat.valence + 1.0) / 2.0,
         PALETTE["good"] if beat.valence >= 0 else PALETTE["bad"])
    ax.text(0.97, y, f"{beat.valence:+.2f}", color=PALETTE["text"], fontsize=8.5, ha="right",
            va="top")
    y -= 0.05

    if beat.expressive_action:
        ax.text(0.05, y, f"выразительное действие: {beat.expressive_action} "
                         f"(уверенность {beat.expressive_intensity})",
                color=PALETTE["text"], fontsize=8.4, va="top")
        y -= 0.034
    boosted = [item["kind"] for item in beat.modulation if item["factor"] > 1.0]
    ax.text(0.05, y, f"усилены: {', '.join(boosted) if boosted else '—'}",
            color=PALETTE["muted"], fontsize=8.4, va="top")


def render_frame(beat: EmotionBeat, total: int, path: Path) -> None:
    fig = plt.figure(figsize=(12.2, 8.2), dpi=140)
    fig.patch.set_facecolor(PALETTE["bg"])
    fig.text(0.035, 0.965, "ЭМОЦИИ · ОЦЕНКА И МОДУЛЯЦИЯ", color=PALETTE["accent"],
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
    fig.suptitle("Демонстрация подсистемы эмоций", color=PALETTE["text"],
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


def build_html(beats: Sequence[EmotionBeat], frames: Sequence[Path], output: Path) -> Path:
    esc = html.escape
    cards = "".join(
        f'<a class="card" href="{esc(p.name)}" target="_blank"><img src="{esc(p.name)}">'
        f'<div class="card-body"><b>Кадр {i + 1}</b> · {esc(EN2RU.get(str(b.emotion), str(b.emotion or "—")))}'
        f'<div class="muted">{esc(b.title)} — «{esc(b.event)}»</div></div></a>'
        for i, (p, b) in enumerate(zip(frames, beats))
    )
    gallery = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<title>Эмоции — {esc(DEMO_TASK)}</title><style>
body{{margin:0;padding:24px;background:#1a1030;color:#f2ecff;font-family:system-ui,"DejaVu Sans",sans-serif}}
h1,h2{{color:#b18cff}} .muted{{color:#b6a3de;font-size:.88rem}}
.panel{{background:#271846;border:1px solid #4a3670;border-radius:12px;padding:16px;margin-bottom:18px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}}
.card{{display:block;text-decoration:none;color:inherit;background:#221540;border:1px solid #4a3670;border-radius:10px;overflow:hidden}}
.card img{{width:100%;display:block}} .card-body{{padding:10px}}
</style></head><body>
<h1>Демонстрация подсистемы эмоций</h1>
<div class="panel"><b>Задача:</b> {esc(DEMO_TASK)}
<p class="muted">Уровни: рефлексы → инстинкты → эмоции → мышление → сознание.
Кандидатных действий: {len(CANDIDATE_KINDS)}.</p></div>
<div class="panel"><h2>Анимация</h2>
<a href="emotion_demo.gif" target="_blank"><img src="emotion_demo.gif" style="max-width:100%"></a></div>
<div class="panel"><h2>Кадры</h2><div class="grid">{cards}</div></div>
</body></html>"""
    path = output / "index.html"
    path.write_text(gallery, encoding="utf-8")
    return path


def build_log(beats: Sequence[EmotionBeat]) -> str:
    """[ru] Журнал работы эмоций по кадрам (для отслеживания событий)."""
    lines = ["# Журнал работы эмоций (по кадрам)", ""]
    for beat in beats:
        label = EN2RU.get(str(beat.emotion), str(beat.emotion or "—"))
        boosted = ", ".join(
            f"{item['kind']}×{item['factor']:.2f}"
            for item in beat.modulation if item["factor"] > 1.0
        ) or "—"
        expressive = beat.expressive_action or "нет"
        lines.append(
            f"[кадр {beat.index:02d}] «{beat.event}» → эмоция {label} "
            f"(интенсивность {beat.intensity:.2f}, валентность {beat.valence:+.2f}, "
            f"возбуждение {beat.arousal:.2f}); выразительное действие: {expressive}; "
            f"усилены приоритеты: {boosted}"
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
    for pattern in ("frame_*.png", "contact_sheet.png", "emotion_demo.gif", "index.html", "summary.json"):
        for existing in out.glob(pattern):
            existing.unlink()

    beats = run_demo()
    frames: List[Path] = []
    for beat in beats:
        path = out / f"frame_{beat.index:02d}_{str(beat.emotion or 'none')}.png"
        render_frame(beat, len(beats), path)
        frames.append(path)

    build_contact_sheet(frames, out / "contact_sheet.png")
    gif_path = out / "emotion_demo.gif"
    build_gif(frames, gif_path)
    mp4_path = None if args.no_mp4 else build_mp4(frames, out / "emotion_demo.mp4")

    log_text = build_log(beats)
    log_path = out / "events.log"
    log_path.write_text(log_text + "\n", encoding="utf-8")

    summary = {
        "task": DEMO_TASK,
        "candidates": CANDIDATE_KINDS,
        "beats": [beat.to_dict() for beat in beats],
    }
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2),
                                      encoding="utf-8")
    gallery = build_html(beats, frames, out)
    if args.open_viewer:
        import webbrowser
        webbrowser.open(gallery.resolve().as_uri())

    print(log_text)
    print()
    print("Эмоции: демонстрация готова.")
    print(f"  кадров         : {len(frames)}")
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
