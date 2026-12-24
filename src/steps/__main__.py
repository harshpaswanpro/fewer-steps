"""Compare the four plans and write reports/, assets/ and web/data.json."""
import json
from pathlib import Path

import matplotlib
import yaml

from .model import PLANS, compare

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
C = yaml.safe_load((ROOT / "config.yml").read_text())
TRIP, POOL = (1, 3, 6, 9, 12), (12, 30, 60)


def main():
    base = compare(C)
    grid = {k: {w: compare({**C, "per_trip": k, "pool": w}, 2) if (k, w) != (C["per_trip"], C["pool"]) else base for w in POOL} for k in TRIP}
    shift = compare({**C, "festive_mix": [0.1, 8], "after_mix": [0.2, 4]}, 2)
    slow = compare({**C, "look_back": 7}, 2)
    (ROOT / "reports/results.json").write_text(json.dumps({"base": base, "by_trip_and_waiting_orders": grid, "wild_sales_swings": shift, "seven_day_look_back": slow}, indent=1))
    small = {k: {w: {p: [round(r[p]["all"]["metres"], 2), round(r[p]["all"]["per_hour"], 2)] for p in PLANS} for w, r in g.items()} for k, g in grid.items()}
    (ROOT / "web/data.json").write_text(json.dumps({"config": C, "table": small}))
    fig, ax = plt.subplots(figsize=(8, 3.6), dpi=150)
    for p, col, name in (("room", "#8a8f98", "Products wherever there was room"), ("nightly", "#c9731b", "Best sellers in front, moved every night"), ("once", "#2f6fb0", "Best sellers in front, set once"), ("group", "#1d7a5a", "Set once, similar orders together")):
        ax.plot(TRIP, [grid[k][60][p]["all"]["per_hour"] for k in TRIP], color=col, lw=2.4, marker="o", ms=4, label=name)
    ax.set(ylim=(0, None), xticks=TRIP, xlabel="Orders collected in one trip", ylabel="Orders per person per hour")
    ax.legend(frameon=False, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(ROOT / "assets/trips.png")
    for t, x in (("base", base), ("wild", shift), ("look 7", slow)):
        print(t, {p: {k: round(v, 1) for k, v in x[p]["all"].items()} | {"festive_people": round(x[p]["festive"]["people"], 2)} for p in PLANS})
    print({k: {w: {p: round(v[p]["all"]["per_hour"], 1) for p in PLANS} for w, v in g.items()} for k, g in grid.items()})


if __name__ == "__main__":
    main()
