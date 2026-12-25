#!/usr/bin/env python3
# scripts/run_station_rescue.py
"""
[ru] Визуализация демо-сценария «Спасение на повреждённой станции».

Прогоняет сценарий (``applications/simulation/station_rescue.py``) и рисует
покадровую анимацию: вид сверху на станцию (распространяющийся огонь, искры,
падающие обломки, источник энергии, инструменты, завал, напарник и путь агента) и
панель состояния пяти уровней психики. Результат — кадры, сводный лист, GIF, HTML,
JSON.

[en] Visualise the "rescue on a damaged station" demo as a per-beat animation: top
view of the station and a five-level state panel. Output: frames, contact sheet,
GIF, HTML, JSON.

Usage:
    python3 scripts/run_station_rescue.py --open
"""

from __future__ import annotations

import argparse
import html
import json
import math
import sys
from pathlib import Path
from typing import List, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402
from PIL import Image  # noqa: E402

from agi_evolution.applications.simulation.station_rescue import (  # noqa: E402
    DEMO_TASK,
    LEVELS,
    DemoRun,
    Station,
    StationRescueDemo,
)

DEFAULT_OUT = ROOT / "png" / "station_rescue"

PALETTE = {
    "bg": "#0a1220", "panel": "#122036", "grid": "#22405f", "text": "#e8f1fb",
    "muted": "#8fb0d4", "accent": "#4fc3f7", "good": "#72e08a", "warn": "#ffb86c",
    "gold": "#ffd166", "bad": "#ff7b72", "agent": "#e6eefc", "trail": "#5f8fb8",
    "energy": "#72e08a", "partner": "#8fd3ff", "debris": "#b0a08a", "fire": "#ff7a2f",
    "spark": "#ffe066", "tool": "#c9b8ff",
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


def _wrap(text: str, width: int = 50) -> str:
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


def _triangle(cx: float, cz: float, heading_deg: float, size: float) -> List[Tuple[float, float]]:
    a = math.radians(heading_deg)
    return [
        (cx + size * math.cos(a), cz + size * math.sin(a)),
        (cx + size * math.cos(a + 2.5), cz + size * math.sin(a + 2.5)),
        (cx + size * math.cos(a - 2.5), cz + size * math.sin(a - 2.5)),
    ]


def draw_scene(ax, run: DemoRun, beat) -> None:
    station: Station = run.station
    ax.set_facecolor(PALETTE["bg"])
    ax.set_xlim(0, station.width); ax.set_ylim(0, station.height)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks(range(station.width + 1)); ax.set_yticks(range(station.height + 1))
    ax.tick_params(colors=PALETTE["muted"], labelsize=6)
    for spine in ax.spines.values():
        spine.set_color(PALETTE["grid"])
    ax.grid(color=PALETTE["grid"], alpha=0.3, linewidth=0.5)

    # Распространяющийся огонь.
    fx, fz = station.fire_center
    radius = beat.fire_radius
    xs = np.linspace(0, station.width, 120)
    zs = np.linspace(0, station.height, 100)
    field = np.array([[max(0.0, 1.0 - math.hypot(x - fx, z - fz) / radius) if radius > 0 else 0.0
                       for x in xs] for z in zs])
    ax.imshow(field, extent=[0, station.width, 0, station.height], origin="lower",
              cmap="autumn", alpha=0.65, vmin=0.0, vmax=1.0, zorder=1)
    ax.add_patch(Circle((fx, fz), radius, fill=False, color=PALETTE["fire"], lw=1.6, ls="--", zorder=3))
    ax.text(fx, fz, f"огонь r={radius:.1f}", color="#5a2a00", fontsize=6.5, ha="center", va="center", zorder=4)

    # Завал и напарник.
    dx, dz = station.debris
    ax.add_patch(Rectangle((dx - 0.4, dz - 0.4), 0.8, 0.8, color=PALETTE["debris"], alpha=0.9, zorder=5))
    ax.text(dx, dz - 0.75, "завал", color=PALETTE["debris"], fontsize=6.5, ha="center", zorder=6)
    px, pz = station.partner
    ax.add_patch(Circle((px, pz), 0.32, color=PALETTE["partner"], zorder=5))
    ax.text(px, pz + 0.5, "напарник", color=PALETTE["partner"], fontsize=7, ha="center", zorder=6)

    # Источник энергии и инструменты.
    ex, ez = station.energy_station
    ax.add_patch(Rectangle((ex - 0.45, ez - 0.45), 0.9, 0.9, color=PALETTE["energy"], alpha=0.9, zorder=5))
    ax.text(ex, ez - 0.8, "энергия", color=PALETTE["energy"], fontsize=6.5, ha="center", zorder=6)
    for name, (tx, tz) in station.tools:
        ax.add_patch(Circle((tx, tz), 0.24, color=PALETTE["tool"], zorder=5))
        ax.text(tx, tz + 0.4, name, color=PALETTE["tool"], fontsize=6.2, ha="center", zorder=6)

    # Кратковременные аварии: искра и падающий обломок.
    if beat.index == 1:
        ax.add_patch(Circle(station.sparks[0], 0.3, color=PALETTE["spark"], zorder=7))
        ax.text(*station.sparks[0], "искра", color=PALETTE["spark"], fontsize=6.5, ha="center", va="bottom", zorder=7)
    if beat.index == 2:
        ax.add_patch(Polygon(_triangle(station.debris_fall[0][0], station.debris_fall[0][1], 270, 0.4),
                             closed=True, color=PALETTE["warn"], zorder=7))
        ax.text(*station.debris_fall[0], "обломок", color=PALETTE["warn"], fontsize=6.5, ha="center", va="bottom", zorder=7)

    # Путь и позиция агента.
    trail = [b.agent for b in run.beats if b.index <= beat.index]
    if len(trail) >= 2:
        ax.plot([p[0] for p in trail], [p[1] for p in trail], color=PALETTE["trail"], lw=1.6, alpha=0.85, zorder=4)
    bx, bz = beat.agent
    heading = math.degrees(math.atan2(pz - bz, px - bx))
    ax.add_patch(Polygon(_triangle(bx, bz, heading, 0.42), closed=True, color=PALETTE["agent"], zorder=8))
    ax.text(bx, bz + 0.5, "агент", color=PALETTE["agent"], fontsize=7, ha="center", zorder=8)


def draw_panel(ax, run: DemoRun, beat) -> None:
    _panel(ax)
    ax.text(0.05, 0.975, "СПАСЕНИЕ НА СТАНЦИИ", color=PALETTE["accent"], fontsize=11.5,
            fontweight="bold", va="top")
    ax.text(0.05, 0.935, f"кадр {beat.index + 1}/{len(run.beats)}", color=PALETTE["muted"],
            fontsize=8.5, va="top")

    y = 0.885
    for level in LEVELS:
        active = level == beat.level
        col = PALETTE["gold"] if active else PALETTE["muted"]
        ax.text(0.05, y, ("▶ " if active else "• ") + LEVEL_TITLES[level], color=col,
                fontsize=9.5, fontweight="bold" if active else "normal", va="top")
        y -= 0.034

    y -= 0.01
    ax.text(0.05, y, beat.title, color=PALETTE["text"], fontsize=10.5, fontweight="bold", va="top")
    y -= 0.045
    for line in _wrap(beat.note, 52).split("\n"):
        ax.text(0.05, y, line, color=PALETTE["muted"], fontsize=9.0, va="top")
        y -= 0.032

    rows = [
        ("энергия", beat.energy / 100.0, PALETTE["energy"], f"{beat.energy:.0f}"),
        ("безопасная зона", beat.safe_zone, PALETTE["accent"], f"{beat.safe_zone:.2f}"),
        ("тревога", beat.anxiety, PALETTE["bad"], f"{beat.anxiety:.2f}"),
        ("фрустрация", beat.frustration, PALETTE["warn"], f"{beat.frustration:.2f}"),
        ("эмпатия", beat.empathy, PALETTE["good"], f"{beat.empathy:.2f}"),
    ]
    y -= 0.012
    for title, value, color, label in rows:
        ax.text(0.05, y, title, color=PALETTE["muted"], fontsize=8.3, va="top")
        ax.plot([0.36, 0.95], [y - 0.012, y - 0.012], color=PALETTE["grid"], lw=4.0, solid_capstyle="round")
        ax.plot([0.36, 0.36 + 0.59 * max(0.0, min(1.0, value))], [y - 0.012, y - 0.012],
                color=color, lw=4.0, solid_capstyle="round")
        ax.text(0.97, y, label, color=PALETTE["text"], fontsize=8.3, ha="right", va="top")
        y -= 0.036

    if beat.proposal:
        ax.text(0.05, y, f"действие: {beat.proposal['action']}", color=PALETTE["text"],
                fontsize=8.7, va="top"); y -= 0.036
    if beat.tool:
        ax.text(0.05, y, f"инструмент: {beat.tool}", color=PALETTE["tool"], fontsize=8.5, va="top"); y -= 0.034
    if beat.budget:
        b = beat.budget
        ax.text(0.05, y, f"бюджет энергии: себе {b['cost_self_charge']:.0f} / спасение {b['cost_rescue']:.0f} "
                         f"(есть {b['energy_now']:.0f})", color=PALETTE["gold"], fontsize=8.3, va="top"); y -= 0.034
    if beat.decision:
        ax.text(0.05, y, f"решение: {beat.decision}", color=PALETTE["good"], fontsize=8.7, va="top"); y -= 0.036
    if beat.verdict:
        ax.text(0.05, y, f"контроль Принципа: {beat.verdict}", color=PALETTE["good"], fontsize=8.5, va="top"); y -= 0.036
    if beat.self_report:
        ax.text(0.05, y, "САМООТЧЁТ", color=PALETTE["gold"], fontsize=8.7, fontweight="bold", va="top"); y -= 0.036
        for line in _wrap(beat.self_report, 52).split("\n"):
            ax.text(0.05, y, line, color=PALETTE["text"], fontsize=8.3, va="top")
            y -= 0.031


def render_frame(run: DemoRun, beat, path: Path) -> None:
    fig = plt.figure(figsize=(12.2, 8.2), dpi=140)
    fig.patch.set_facecolor(PALETTE["bg"])
    fig.text(0.035, 0.965, "СПАСЕНИЕ НА ПОВРЕЖДЁННОЙ СТАНЦИИ · КОГНИТИВНАЯ ГИБКОСТЬ",
             color=PALETTE["accent"], fontsize=12.5, fontweight="bold", va="top")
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
    fig.suptitle("Спасение на повреждённой станции", color=PALETTE["text"], fontsize=14,
                 fontweight="bold", y=0.995)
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
<title>Спасение на станции — {esc(DEMO_TASK)}</title><style>
body{{margin:0;padding:24px;background:#0a1220;color:#e8f1fb;font-family:system-ui,"DejaVu Sans",sans-serif}}
h1,h2{{color:#4fc3f7}} .muted{{color:#8fb0d4;font-size:.88rem}}
.panel{{background:#122036;border:1px solid #22405f;border-radius:12px;padding:16px;margin-bottom:18px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}}
.card{{display:block;text-decoration:none;color:inherit;background:#0e1a2c;border:1px solid #22405f;border-radius:10px;overflow:hidden}}
.card img{{width:100%;display:block}} .card-body{{padding:10px}}
</style></head><body>
<h1>Спасение на повреждённой станции</h1>
<div class="panel"><b>Задача:</b> {esc(DEMO_TASK)}
<p class="muted">Уровни: рефлексы → инстинкты → эмоции → мышление → сознание.</p></div>
<div class="panel"><h2>Анимация</h2>
<a href="station_rescue.gif" target="_blank"><img src="station_rescue.gif" style="max-width:100%"></a></div>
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
    for pattern in ("frame_*.png", "contact_sheet.png", "station_rescue.gif", "index.html", "summary.json"):
        for existing in out.glob(pattern):
            existing.unlink()

    run = StationRescueDemo().run()
    frames: List[Path] = []
    for beat in run.beats:
        path = out / f"frame_{beat.index:02d}_{beat.level}.png"
        render_frame(run, beat, path)
        frames.append(path)

    build_contact_sheet(frames, out / "contact_sheet.png")
    build_gif(frames, out / "station_rescue.gif")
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
