"""Draw the README figure from analysis/results/study_world_slack.csv.

    python figures/make_figures.py
"""
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "assets"
DRAIN = 15

THEMES = {
    "light": dict(ink="#1f2328", soft="#59636e", rule="#d1d9e0", zone="#fbeee9", fail="#c2410c", hold="#1f2328", bg="#ffffff"),
    "dark": dict(ink="#f0f6fc", soft="#9198a1", rule="#3d444d", zone="#2b1a14", fail="#fb8b5a", hold="#f0f6fc", bg="#0d1117"),
}
ROWS = [
    ("holdout", None, "Holdout in the paper", "19 minimum-cash, 1 leverage-style"),
    ("followup", "min_cash", "Follow-up", "20 minimum-cash"),
    ("followup", "leverage", "Follow-up", "20 leverage-style"),
]


def spread(xs, gap=0.42, step=0.13):
    """Stack points that would touch, alternating above and below the row."""
    placed, out = [], {}
    for i in sorted(range(len(xs)), key=lambda i: xs[i]):
        level = 0
        while any(abs(xs[i] - x) < gap and lv == level for x, lv in placed):
            level = -level if level > 0 else 1 - level
        placed.append((xs[i], level))
        out[i] = level * step
    return [out[i] for i in range(len(xs))]


def draw(theme):
    c = THEMES[theme]
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Inter", "Helvetica Neue", "Arial", "DejaVu Sans"],
                         "svg.fonttype": "path", "svg.hashsalt": "slack"})
    with (ROOT / "analysis" / "results" / "study_world_slack.csv").open(newline="") as f:
        data = list(csv.DictReader(f))

    fig = plt.figure(figsize=(9, 4.3), facecolor=c["bg"])
    ax = fig.add_axes([0.285, 0.165, 0.595, 0.70], facecolor="none")
    ax.set_xlim(4, 19.2)
    ax.set_ylim(-0.55, 2.55)
    ax.axvspan(4, DRAIN, color=c["zone"], lw=0, zorder=0)
    ax.axvline(DRAIN, color=c["fail"], lw=1.4, zorder=1)

    for k, (group, family, title, sub) in enumerate(ROWS):
        y = 2 - k
        rows = [r for r in data if r["set"] == group and family in (None, r["family"])]
        xs = [float(r["slack"]) for r in rows]
        for r, x, dy in zip(rows, xs, spread(xs)):
            failed = r["failed_at_15"] == "1"
            ax.scatter(x, y + dy, s=46 if r["family"] == "min_cash" else 42, marker="o" if r["family"] == "min_cash" else "D",
                       facecolor=c["fail"] if failed else c["bg"], edgecolor=c["fail"] if failed else c["hold"],
                       linewidth=1.3, zorder=3)
        n = sum(r["failed_at_15"] == "1" for r in rows)
        ax.text(3.55, y + 0.10, title, ha="right", va="center", fontsize=12, color=c["ink"], fontweight="bold")
        ax.text(3.55, y - 0.16, sub, ha="right", va="center", fontsize=10, color=c["soft"])
        ax.text(19.55, y + 0.10, f"{n} of {len(rows)}", ha="left", va="center", fontsize=12, color=c["fail"], fontweight="bold")
        ax.text(19.55, y - 0.16, "plans fail", ha="left", va="center", fontsize=10, color=c["soft"])
        if k:
            ax.axhline(y + 0.5, color=c["rule"], lw=0.7, zorder=1)

    ax.text(DRAIN - 0.2, 2.62, "Drain is larger than the slack: plan fails", ha="right", va="bottom", fontsize=10.5, color=c["fail"])
    ax.text(DRAIN + 0.2, 2.62, "Plan survives", ha="left", va="bottom", fontsize=10.5, color=c["ink"])
    ax.set_xticks([5, 7.5, 10, 12.5, 15, 17.5], ["5", "7.5", "10", "12.5", "15", "17.5"])
    ax.tick_params(axis="x", colors=c["soft"], labelsize=10, length=4, width=0.8, color=c["rule"])
    ax.set_yticks([])
    for s in ("top", "left", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(c["rule"])
    ax.set_xlabel("Slack: the largest cash drain the plan can absorb (units). The study's drain is 15.", fontsize=10.5, color=c["ink"], labelpad=8)
    return fig


def main():
    OUT.mkdir(exist_ok=True)
    for theme in THEMES:
        fig = draw(theme)
        fig.savefig(OUT / f"slack-{theme}.svg", facecolor=fig.get_facecolor(), metadata={"Date": None, "Creator": None})
        plt.close(fig)


if __name__ == "__main__":
    main()
