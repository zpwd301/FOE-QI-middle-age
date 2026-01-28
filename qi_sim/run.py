import argparse

from .data import HORIZON_HOURS
from .engine import Engine
from .report import write_reports
from .strategy import GreedyStrategy, ScriptedStrategy
from .strategy.base import Strategy


def main() -> None:
    parser = argparse.ArgumentParser(description="Quantum Incursion simulation")
    parser.add_argument("--strategy", default="noop", choices=["noop", "scripted", "greedy"], help="strategy to run")
    parser.add_argument("--script", help="path to scripted JSON actions")
    parser.add_argument("--hours", type=int, default=HORIZON_HOURS, help="simulation horizon in hours")
    parser.add_argument("--outdir", help="write summary.json and timeline.csv to this directory")
    args = parser.parse_args()

    if args.strategy == "scripted":
        if not args.script:
            parser.error("--script is required for scripted strategy")
        strategy = ScriptedStrategy(args.script)
    elif args.strategy == "greedy":
        strategy = GreedyStrategy(horizon_hours=args.hours)
    else:
        strategy = Strategy()

    engine = Engine(strategy=strategy, horizon_hours=args.hours)
    state = engine.run()

    print(f"AP total: {state.ap_total:.2f}")
    print(f"Checkpoints: {state.checkpoint_results}")
    if state.errors:
        print(f"Errors: {len(state.errors)}")

    if args.outdir:
        write_reports(state, args.outdir)


if __name__ == "__main__":
    main()
