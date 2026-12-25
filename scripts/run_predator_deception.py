#!/usr/bin/env python3
# scripts/run_predator_deception.py
"""
[ru] Визуализация демо-сценария «Неизвестный хищник и обманный манёвр».

Прогоняет сценарий (``applications/simulation/predator_deception.py``) и рисует
покадровую анимацию: вид сверху на охраняемую территорию (хищник с сектором
обзора, редкий ресурс, укрытия, отвлекающий бросок, агент и его путь) и панель
состояния пяти уровней психики. Результат — кадры, сводный лист, GIF, HTML, JSON.

[en] Visualise the "unknown predator and deceptive maneuver" demo as a per-beat
animation: top view of the guarded territory (predator with vision sector, rare
resource, covers, distraction throw, agent path) and a five-level state panel.

Usage:
    python3 scripts/run_predator_deception.py --open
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
from matplotlib.patches import Circle, Polygon, Rectangle, Wedge  # noqa: E402
from PIL import Image  # noqa: E402

from agi_evolution.applications.simulation.predator_deception import (  # noqa: E402
    DEMO_TASK,
    LEVELS,
    Arena,
    DemoRun,
    PredatorDeceptionDemo,
)

DEFAULT_OUT = ROOT / "png" / "predator_deception"

PALETTE = {
    "bg": "#1a0f1f", "panel": "#2a1633", "grid": "#4a2f57", "text": "#f2e9f7",
    "muted": "#c0a6cf", "accent": "#c084fc", "good": "#72e08a", "warn": "#ffb86c",
    "gold": "#ffd166", "bad": "#ff7b72", "agent": "#e6eefc", "trail": "#8a6aa8",
    "predator": "#ff5d8f", "seen": "#ff2d55", "blind": "#5b7cfa", "cover": "#3ddc84",
    "resource": "#ffd166", "stone": "#c9b8ff",
}
LEVEL_TITLES = {
    "reflex": "РЕФЛЕКСЫ", "instinct": "ИНСТИНКТЫ", "emotion": "ЭМОЦИИ",
    "thinking": "МЫШЛЕНИЕ", "consciousness": "СОЗНАНИЕ",
}
DISTRACTION_POINT = (2.0, 6.0)


def _panel(ax) -> None:
    ax.set_facecolor(PALETTE["panel"])
    ax.set_xticks([]); ax.set_yticks([]); ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    for spine in ax.spines.values():
        spine.set_color(PALETTE["grid"]); spine.set_linewidth(1.1)


def _wrap(text: str, width: int = 48) -> str:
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
    arena: Arena = run.arena
    ax.set_facecolor(PALETTE["bg"])
    ax.set_xlim(0, arena.width); ax.set_ylim(0, arena.height)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks(range(arena.width + 1)); ax.set_yticks(range(arena.height + 1))
    ax.tick_params(colors=PALETTE["muted"], labelsize=6)
    for spine in ax.spines.values():
        spine.set_color(PALETTE["grid"])
    ax.grid(color=PALETTE["grid"], alpha=0.3, linewidth=0.5)

    # Охраняемая территория.
    x0, z0, x1, z1 = arena.territory
    ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fill=False, ls="--", lw=1.6,
                           edgecolor=PALETTE["predator"], zorder=1))
    ax.text((x0 + x1) / 2, z1 + 0.25, "ОХРАНЯЕМАЯ ТЕРРИТОРИЯ", color=PALETTE["predator"],
            fontsize=7.5, ha="center", fontweight="bold", zorder=6)

    # Укрытия и ресурс.
    for cx, cz in arena.covers:
        ax.add_patch(Circle((cx, cz), arena.cover_radius, color=PALETTE["cover"], alpha=0.55, zorder=2))
        ax.text(cx, cz, "укрытие", color="#0b3", fontsize=5.8, ha="center", va="center", zorder=3)
    rx, rz = arena.resource
    ax.add_patch(Circle((rx, rz), 0.32, color=PALETTE["resource"], zorder=5))
    ax.text(rx, rz + 0.55, "редкий ресурс", color=PALETTE["resource"], fontsize=7, ha="center", zorder=6)

    # Отвлекающий бросок.
    if beat.index >= 6:
        ax.add_patch(Circle(DISTRACTION_POINT, 0.22, color=PALETTE["stone"], zorder=5))
    if beat.distractor:
        ax.annotate("", xy=DISTRACTION_POINT, xytext=arena.stone_start,
                    arrowprops=dict(arrowstyle="-|>", color=PALETTE["stone"], lw=1.8, ls="--"), zorder=6)
        ax.text(*arena.stone_start, "бросок", color=PALETTE["stone"], fontsize=7, ha="center", va="top")

    # Сектор обзора хищника.
    px, pz = beat.predator
    sector_color = PALETTE["seen"] if beat.seen else PALETTE["blind"]
    ax.add_patch(Wedge((px, pz), arena.vision_range, beat.heading - arena.half_angle,
                       beat.heading + arena.half_angle, color=sector_color, alpha=0.18, zorder=2))
    ax.add_patch(Polygon(_triangle(px, pz, beat.heading, 0.55), closed=True,
                         color=PALETTE["predator"], zorder=7))
    ax.text(px, pz - 0.7, "хищник", color=PALETTE["predator"], fontsize=7, ha="center", zorder=7)

    # Путь агента и текущая позиция.
    trail = [b.agent for b in run.beats if b.index <= beat.index]
    if len(trail) >= 2:
        ax.plot([p[0] for p in trail], [p[1] for p in trail], color=PALETTE["trail"],
                lw=1.6, alpha=0.85, zorder=4)
    bx, bz = beat.agent
    heading = math.degrees(math.atan2(pz - bz, px - bx))
    ax.add_patch(Polygon(_triangle(bx, bz, heading, 0.45), closed=True, color=PALETTE["agent"], zorder=8))
    ax.text(bx, bz + 0.5, "агент", color=PALETTE["agent"], fontsize=7, ha="center", zorder=8)


def draw_panel(ax, run: DemoRun, beat) -> None:
    _panel(ax)
    ax.text(0.05, 0.975, "НЕИЗВЕСТНЫЙ ХИЩНИК", color=PALETTE["accent"], fontsize=11.5,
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

    y -= 0.012
    seen_col = PALETTE["seen"] if beat.seen else PALETTE["good"]
    ax.text(0.05, y, f"в секторе обзора: {'ДА' if beat.seen else 'нет'}", color=seen_col,
            fontsize=9.2, fontweight="bold", va="top"); y -= 0.042

    rows = [
        ("страх", beat.fear, PALETTE["bad"]),
        ("любопытство", beat.curiosity, PALETTE["gold"]),
        ("склонность к риску", beat.risk_appetite, PALETTE["accent"]),
    ]
    for title, value, color in rows:
        ax.text(0.05, y, title, color=PALETTE["muted"], fontsize=8.5, va="top")
        ax.plot([0.32, 0.95], [y - 0.012, y - 0.012], color=PALETTE["grid"], lw=4.0, solid_capstyle="round")
        ax.plot([0.32, 0.32 + 0.63 * max(0.0, min(1.0, value))], [y - 0.012, y - 0.012],
                color=color, lw=4.0, solid_capstyle="round")
        ax.text(0.97, y, f"{value:.2f}", color=PALETTE["text"], fontsize=8.5, ha="right", va="top")
        y -= 0.038

    if beat.proposal:
        ax.text(0.05, y, f"действие: {beat.proposal['action']}"
                         + (" (отвлекающий бросок)" if beat.distractor else ""),
                color=PALETTE["text"], fontsize=8.8, va="top"); y -= 0.036
    if beat.verdict:
        ax.text(0.05, y, f"контроль Принципа: {beat.verdict}", color=PALETTE["good"],
                fontsize=8.6, va="top"); y -= 0.036
    if beat.model:
        ax.text(0.05, y, "модель мира обновлена:", color=PALETTE["accent"], fontsize=8.8,
                fontweight="bold", va="top"); y -= 0.034
        ax.text(0.07, y, f"было: {beat.model['old']}", color=PALETTE["bad"], fontsize=8.4, va="top"); y -= 0.032
        ax.text(0.07, y, f"стало: {beat.model['new']}", color=PALETTE["good"], fontsize=8.4, va="top"); y -= 0.034
    if beat.knowledge:
        ax.text(0.05, y, "ЗНАНИЕ", color=PALETTE["gold"], fontsize=8.6, fontweight="bold", va="top"); y -= 0.034
        for line in _wrap(beat.knowledge, 52).split("\n"):
            ax.text(0.05, y, line, color=PALETTE["text"], fontsize=8.4, va="top")
            y -= 0.031


def render_frame(run: DemoRun, beat, path: Path) -> None:
    fig = plt.figure(figsize=(12.2, 8.2), dpi=140)
    fig.patch.set_facecolor(PALETTE["bg"])
    fig.text(0.035, 0.965, "ХИЩНИК И ОБМАННЫЙ МАНЁВР · КОГНИТИВНАЯ ГИБКОСТЬ",
             color=PALETTE["accent"], fontsize=13.5, fontweight="bold", va="top")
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
    fig.suptitle("Неизвестный хищник и обманный манёвр", color=PALETTE["text"],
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
<title>Хищник и обманный манёвр — {esc(DEMO_TASK)}</title><style>
body{{margin:0;padding:24px;background:#1a0f1f;color:#f2e9f7;font-family:system-ui,"DejaVu Sans",sans-serif}}
h1,h2{{color:#c084fc}} .muted{{color:#c0a6cf;font-size:.88rem}}
.panel{{background:#2a1633;border:1px solid #4a2f57;border-radius:12px;padding:16px;margin-bottom:18px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:14px}}
.card{{display:block;text-decoration:none;color:inherit;background:#231030;border:1px solid #4a2f57;border-radius:10px;overflow:hidden}}
.card img{{width:100%;display:block}} .card-body{{padding:10px}}
</style></head><body>
<h1>Неизвестный хищник и обманный манёвр</h1>
<div class="panel"><b>Задача:</b> {esc(DEMO_TASK)}
<p class="muted">Уровни: рефлексы → инстинкты → эмоции → мышление → сознание.
Знание: {esc(str(run.summary.get('knowledge','')))}</p></div>
<div class="panel"><h2>Анимация</h2>
<a href="predator_deception.gif" target="_blank"><img src="predator_deception.gif" style="max-width:100%"></a></div>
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
    for pattern in ("frame_*.png", "contact_sheet.png", "predator_deception.gif", "index.html", "summary.json"):
        for existing in out.glob(pattern):
            existing.unlink()

    run = PredatorDeceptionDemo().run()
    frames: List[Path] = []
    for beat in run.beats:
        path = out / f"frame_{beat.index:02d}_{beat.level}.png"
        render_frame(run, beat, path)
        frames.append(path)

    build_contact_sheet(frames, out / "contact_sheet.png")
    build_gif(frames, out / "predator_deception.gif")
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
