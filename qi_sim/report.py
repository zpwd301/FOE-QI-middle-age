import csv
import json
import os
from typing import Dict

from .state import SimState


def write_reports(state: SimState, outdir: str) -> None:
    os.makedirs(outdir, exist_ok=True)
    _write_summary(state, os.path.join(outdir, "summary.json"))
    _write_timeline(state, os.path.join(outdir, "timeline.csv"))


def _write_summary(state: SimState, path: str) -> None:
    summary = {
        "ap_total": state.ap_total,
        "checkpoints": state.checkpoint_results,
        "final_resources": {
            "coins": state.resources.coins,
            "supplies": state.resources.supplies,
            "alloy": state.resources.alloy,
            "cannons": state.resources.cannons,
            "goods": dict(state.resources.goods),
        },
        "expansions": state.expansion_count,
        "buildings_completed": state.building_counts(state.hour),
        "errors": list(state.errors),
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)


def _write_timeline(state: SimState, path: str) -> None:
    if not state.history:
        return
    goods_keys = sorted(state.history[0]["goods"].keys())
    fieldnames = [
        "hour",
        "coins",
        "supplies",
        "alloy",
        "cannons",
        *[f"goods_{k}" for k in goods_keys],
        "builds",
        "ap_total",
        "ap_rate",
        "euphoria_ratio",
        "euphoria_modifier",
        "pop_demand",
        "pop_used",
        "expansions",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in state.history:
            out: Dict[str, object] = {
                "hour": row["hour"],
                "coins": row["coins"],
                "supplies": row["supplies"],
                "alloy": row["alloy"],
                "cannons": row["cannons"],
                "builds": "|".join(row.get("builds", [])),
                "ap_total": row["ap_total"],
                "ap_rate": row["ap_rate"],
                "euphoria_ratio": row["euphoria_ratio"],
                "euphoria_modifier": row["euphoria_modifier"],
                "pop_demand": row["pop_demand"],
                "pop_used": row["pop_used"],
                "expansions": row["expansions"],
            }
            for k in goods_keys:
                out[f"goods_{k}"] = row["goods"].get(k, 0)
            writer.writerow(out)
