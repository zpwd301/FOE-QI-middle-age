import argparse
import itertools
import json
import random
from typing import Any, Dict, List

from .data import HORIZON_HOURS
from .engine import Engine
from .strategy.greedy import GreedyStrategy


def run_once(params: Dict[str, Any], hours: int) -> Dict[str, Any]:
    strategy = GreedyStrategy(horizon_hours=hours, **params)
    engine = Engine(strategy=strategy, horizon_hours=hours)
    state = engine.run()
    checkpoints_ok = all(state.checkpoint_results.values())
    return {
        "ap_total": state.ap_total,
        "checkpoints": dict(state.checkpoint_results),
        "errors": list(state.errors),
        "params": dict(params),
        "checkpoints_ok": checkpoints_ok,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Greedy strategy tuner")
    parser.add_argument("--hours", type=int, default=HORIZON_HOURS)
    parser.add_argument("--out", default="out_greedy_tuning.json")
    parser.add_argument("--random-samples", type=int, default=80, help="number of random samples to test")
    parser.add_argument("--seed", type=int, default=42, help="random seed")
    args = parser.parse_args()

    grid = {
        "reserve_window_hours": [6, 12, 18, 24, 36],
        "signpost_buffer_hours": [6, 12, 18, 24, 36],
        "tile_soft_cap": [12, 16, 20, 24, 28],
        "target_euphoria_ratio": [0.8, 0.9, 1.0, 1.1, 1.2],
        "supply_ratio_target": [0.4, 0.5, 0.6, 0.7, 0.8],
        "max_instant_builds_per_hour": [4, 6, 8],
    }

    keys = list(grid.keys())
    rng = random.Random(args.seed)
    results: List[Dict[str, Any]] = []
    for _ in range(args.random_samples):
        params = {k: rng.choice(grid[k]) for k in keys}
        results.append(run_once(params, args.hours))

    results.sort(key=lambda r: (r["checkpoints_ok"], r["ap_total"]), reverse=True)
    top = results[:10]

    payload = {
        "grid": grid,
        "top": top,
        "total_runs": len(results),
    }

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    best = next((r for r in results if r["checkpoints_ok"]), None)
    if best:
        print(f"Best AP: {best['ap_total']:.2f} params={best['params']}")
    else:
        print("No checkpoint-passing runs found.")


if __name__ == "__main__":
    main()
