"""Compare saved ORCA policies on the same independently seeded starts."""

import argparse
import json
from pathlib import Path

import torch
from stable_baselines3 import PPO

from train_cube import evaluate


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, action="append", required=True)
    parser.add_argument("--episodes", type=int, default=40, help="Cases per varied test group")
    parser.add_argument("--seed", type=int, default=41_000, help="First test seed")
    parser.add_argument("--out", type=Path, help="Optional JSON report")
    args = parser.parse_args()
    if args.episodes < 1 or args.seed < 0:
        parser.error("episodes must be positive and seed must be nonnegative")
    for path in args.model:
        if not path.is_file():
            parser.error(f"model not found: {path}")
    if args.out and args.out.exists():
        parser.error(f"report already exists: {args.out}")

    torch.set_num_threads(1)
    groups = {
        "nominal": ("down", 0, 1, args.seed),
        "red_down_xy_2mm": ("down", 2, args.episodes, args.seed),
        "random_face_xy_5mm": ("random", 5, args.episodes, args.seed + args.episodes),
    }
    result = {"first_seed": args.seed, "cases_per_varied_group": args.episodes, "policies": []}
    for path in [None, *args.model]:
        policy = PPO.load(path, device="cpu") if path else None
        label = path.parent.name if path else "random_actions"
        print(f"Evaluating {label}", flush=True)
        metrics = {
            name: evaluate(policy, start, cases, seed_start=seed, xy_jitter_mm=jitter)
            for name, (start, jitter, cases, seed) in groups.items()
        }
        result["policies"].append({"name": label, "metrics": metrics})

    output = json.dumps(result, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8") as report:
            report.write(output)
    print(output, end="")


if __name__ == "__main__":
    main()
