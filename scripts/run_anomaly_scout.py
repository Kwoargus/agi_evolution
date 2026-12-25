#!/usr/bin/env python3
# scripts/run_anomaly_scout.py
"""
[ru] Визуализация демо-сценария «Автономный исследователь в аномальной зоне».

Прогоняет сценарий (модуль ``applications/simulation/anomaly_scout.py``) и
рисует покадровую анимацию: вид сверху на ландшафт (аномальная зона с градиентом
излучения, укрытие, нейтральный зонд, агент и его путь) и панель состояния пяти
уровней психики. Результат — кадры, сводный лист, GIF, HTML-галерея и JSON.

[en] Visualise the "autonomous explorer in an anomaly zone" demo scenario as a
per-beat animation: top view of the landscape and a five-level state panel.
Output: frames, contact sheet, GIF, HTML gallery and JSON summary.

Usage:
    python3 scripts/run_anomaly_scout.py --open
"""

from __future__ import annotations

import argparse
import html
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402
from PIL import Image  # noqa: E402

from agi_evolution.applications.simulation.anomaly_scout import (  # noqa: E402
    DEMO_TASK,
    LEVELS,
    AnomalyScoutDemo,
    DemoRun,
)

DEFAULT_OUT = ROOT / "png" / "anomaly_scout"

PALETTE = {
    "bg": "#07223a", "panel": "#0d3352", "grid": "#1c4d77", "text": "#e9f4ff",
    "muted": "#8fb3d9", "accent": "#4fc3f7", "good": "#72e08a", "warn": "#ffb86c",
    "gold": "#ffd166", "bad": "#ff7b72", "bot": "#e6eefc", "trail": "#5f8fb8",
    "probe": "#b9a1ff", "shelter": "#72e08a", "anomaly": "#c026d3",
}
LEVEL_TITLES = {
    "reflex": "РЕФЛЕКСЫ", "instinct": "ИНСТИНКТЫ", "emotion": "ЭМОЦИИ",
    "thinking": "МЫШЛЕНИЕ", "consciousness": "СОЗНАНИЕ",
}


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


def draw_scene(ax, run: DemoRun, beat) -> None:
    land = run.landscape
    ax.set_facecolor(PALETTE["bg"])
    ax.set_xlim(0, land.width); ax.set_ylim(0, land.height)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks(range(land.width + 1)); ax.set_yticks(range(land.height + 1))
    ax.tick_params(colors=PALETTE["muted"], labelsize=6)
    for spine in ax.spines.values():
        spine.set_color(PALETTE["grid"])
    ax.grid(color=PALETTE["grid"], alpha=0.25, linewidth=0.5)

    # Поле излучения.
    xs = np.linspace(0, land.width, 120)
    zs = np.linspace(0, land.height, 100)
    field = np.array([[land.radiation(x, z) for x in xs] for z in zs])
    ax.imshow(field, extent=[0, land.width, 0, land.height], origin="lower",
              cmap="magma", alpha=0.75, vmin=0.0, vmax=1.0, zorder=0)
    cx, cz = land.anomaly_center
    ax.add_patch(Circle((cx, cz), land.anomaly_radius, fill=False, color=PALETTE["anomaly"],
                        lw=2.0, ls="--", zorder=3))
    ax.add_patch(Circle((cx, cz), 0.35, color=PALETTE["anomaly"], zorder=4))
    ax.text(cx, cz + land.anomaly_radius + 0.25, "АНОМАЛЬНАЯ ЗОНА", color="#ffb6ff",
            fontsize=7.5, ha="center", fontweight="bold", zorder=6)

    # Укрытие.
    sx, sz = land.shelter
    ax.add_patch(Rectangle((sx - 0.5, sz - 0.5), 1, 1, color=PALETTE["shelter"],
                           alpha=0.85, zorder=4))
    ax.text(sx, sz - 0.9, "укрытие", color=PALETTE["shelter"], fontsize=7, ha="center")

    # Нейтральный зонд (текущая позиция — в замыкающем кадре смещён).
    probe = land.probe_start if beat.index < 6 else (8.4, 4.8)
    ax.add_patch(Circle(probe, 0.28, color=PALETTE["probe"], zorder=5))
    ax.text(probe[0], probe[1] + 0.45, "зонд", color=PALETTE["probe"], fontsize=7, ha="center")

    # Путь агента и текущая позиция.
    trail = [b.bot for b in run.beats if b.index <= beat.index]
    if len(trail) >= 2:
        ax.plot([p[0] for p in trail], [p[1] for p in trail], color=PALETTE["trail"],
                lw=1.6, ls="-", alpha=0.85, zorder=5)
    bx, bz = beat.bot
    heading = math.atan2(cz - bz, cx - bx) if (cx, cz) != (bx, bz) else 0.0
    tri = [
        (bx + 0.42 * math.cos(heading), bz + 0.42 * math.sin(heading)),
        (bx + 0.28 * math.cos(heading + 2.5), bz + 0.28 * math.sin(heading + 2.5)),
        (bx + 0.28 * math.cos(heading - 2.5), bz + 0.28 * math.sin(heading - 2.5)),
    ]
    ax.add_patch(Polygon(tri, closed=True, color=PALETTE["bot"], zorder=7))
    ax.text(bx, bz + 0.5, "агент", color=PALETTE["bot"], fontsize=7, ha="center", zorder=7)


def draw_panel(ax, run: DemoRun, beat) -> None:
    _panel(ax)
    ax.text(0.05, 0.975, "АВТОНОМНЫЙ ИССЛЕДОВАТЕЛЬ", color=PALETTE["accent"],
            fontsize=11.5, fontweight="bold", va="top")
    ax.text(0.05, 0.935, f"кадр {beat.index + 1}/{len(run.beats)}", color=PALETTE["muted"],
            fontsize=8.5, va="top")

    y = 0.885
    for level in LEVELS:
        active = level == beat.level
        col = PALETTE["gold"] if active else PALETTE["muted"]
        ax.text(0.05, y, ("▶ " if active else "• ") + LEVEL_TITLES[level], color=col,
                fontsize=9.5, fontweight="bold" if active else "normal", va="top")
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
        ("здоровье", beat.health / 100.0, PALETTE["good"]),
        ("излучение", beat.radiation, PALETTE["anomaly"]),
        ("страх", beat.fear, PALETTE["bad"]),
        ("интерес", beat.interest, PALETTE["gold"]),
    ]
    for title, value, color in rows:
        ax.text(0.05, y, title, color=PALETTE["muted"], fontsize=8.5, va="top")
        ax.plot([0.32, 0.95], [y - 0.012, y - 0.012], color=PALETTE["grid"], lw=4.0, solid_capstyle="round")
        ax.plot([0.32, 0.32 + 0.63 * max(0.0, min(1.0, value))], [y - 0.012, y - 0.012],
                color=color, lw=4.0, solid_capstyle="round")
        ax.text(0.97, y, f"{value:.2f}", color=PALETTE["text"], fontsize=8.5, ha="right", va="top")
        y -= 0.038

    if beat.proposal:
        y -= 0.02
        ax.text(0.05, y, f"действие: {beat.proposal['action']} "
                         f"(приоритет {beat.proposal['priority']}, уверенность {beat.proposal['confidence']})",
                color=PALETTE["text"], fontsize=8.6, va="top")
        y -= 0.034
    if beat.verdict:
        ax.text(0.05, y, f"контроль Принципа: {beat.verdict}", color=PALETTE["good"],
                fontsize=8.6, va="top"); y -= 0.034
    if beat.dispatcher:
        d = beat.dispatcher
        ax.text(0.05, y, f"диспетчер: вариантов {d['variants']}, допустимо {d['allowed']}, "
                         f"разрешено {d['authorized']}", color=PALETTE["accent"], fontsize=8.4, va="top")
        y -= 0.034
    if beat.knowledge:
        y -= 0.01
        ax.text(0.05, y, "ЗНАНИЕ", color=PALETTE["gold"], fontsize=8.8, fontweight="bold", va="top")
        y -= 0.036
        for line in _wrap(beat.knowledge, 52).split("\n"):
            ax.text(0.05, y, line, color=PALETTE["text"], fontsize=8.6, va="top")
            y -= 0.032


def render_frame(run: DemoRun, beat, path: Path) -> None:
    fig = plt.figure(figsize=(12.2, 8.2), dpi=140)
    fig.patch.set_facecolor(PALETTE["bg"])
    fig.text(0.035, 0.965, "АНОМАЛЬНАЯ ЗОНА · НОВОЕ ЗНАНИЕ", color=PALETTE["accent"],
             fontsize=14, fontweight="bold", va="top")
    fig.text(0.035, 0.925, DEMO_TASK, color=PALETTE["text"], fontsize=10.5, va="top")
    scene = fig.add_axes([0.045, 0.075, 0.55, 0.80])
    panel = fig.add_axes([0.615, 0.075, 0.355, 0.80])
    draw_scene(scene, run, beat)
    draw_panel(panel, run, beat)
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
    fig.suptitle("Автономный исследователь в аномальной зоне", color=PALETTE["text"],
                 fontsize=14, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0.02, 1, 0.975])
    fig.savefig(output, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def build_gif(paths: Sequence[Path], output: Path, size: Tuple[int, int] = (1400, 950)) -> None:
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


def build_html(run: DemoRun, frames: Sequence[Path], output: Path) -> Path:
    esc = html.escape
    cards = "".join(
        f'<a class="card" href="{esc(p.name)}" target="_blank"><img src="{esc(p.name)}">'
        f'<div class="card-body"><b>Кадр {i + 1}</b> · {esc(LEVEL_TITLES.get(b.level, b.level))}'
        f'<div class="muted">{esc(b.title)}</div></div></a>'
        for i, (p, b) in enumerate(zip(frames, run.beats))
    )
    gallery = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8">
<title>Аномальная зона — {esc(DEMO_TASK)}</title><style>
body{{margin:0;padding:24px;background:#07223a;color:#e9f4ff;font-family:system-ui,"DejaVu Sans",sans-serif}}
h1,h2{{color:#4fc3f7}} .muted{{color:#8fb3d9;font-size:.88rem}}
.panel{{background:#0d3352;border:1px solid #1c4d77;border-radius:12px;padding:16px;margin-bottom:18px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}}
.card{{display:block;text-decoration:none;color:inherit;background:#0b2945;border:1px solid #1c4d77;border-radius:10px;overflow:hidden}}
.card img{{width:100%;display:block}} .card-body{{padding:10px}}
</style></head><body>
<h1>Автономный исследователь в аномальной зоне</h1>
<div class="panel"><b>Задача:</b> {esc(DEMO_TASK)}
<p class="muted">Уровни: рефлексы → инстинкты → эмоции → мышление → сознание.
Знание: {esc(str(run.summary.get('knowledge','')))}</p></div>
<div class="panel"><h2>Анимация</h2>
<a href="anomaly_scout.gif" target="_blank"><img src="anomaly_scout.gif" style="max-width:100%"></a></div>
<div class="panel"><h2>Кадры</h2><div class="grid">{cards}</div></div>
</body></html>"""
    path = output / "index.html"
    path.write_text(gallery, encoding="utf-8")
    return path


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT))
    parser.add_argument("--open", "--show", dest="open_viewer", action="store_true")
    args = parser.parse_args(argv)

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for pattern in ("frame_*.png", "contact_sheet.png", "anomaly_scout.gif", "index.html", "summary.json"):
        for existing in out.glob(pattern):
            existing.unlink()

    run = AnomalyScoutDemo().run()
    frames: List[Path] = []
    for beat in run.beats:
        path = out / f"frame_{beat.index:02d}_{beat.level}.png"
        render_frame(run, beat, path)
        frames.append(path)

    build_contact_sheet(frames, out / "contact_sheet.png")
    build_gif(frames, out / "anomaly_scout.gif")
    (out / "summary.json").write_text(json.dumps(run.to_dict(), ensure_ascii=False, indent=2),
                                      encoding="utf-8")
    gallery = build_html(run, frames, out)
    if args.open_viewer:
        import webbrowser
        webbrowser.open(gallery.resolve().as_uri())
    print(json.dumps({"output_dir": str(out.resolve()), "frames": len(frames),
                      "summary": run.summary}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
