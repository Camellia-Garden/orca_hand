"""Benchmark PPO on the official ORCA V2 right-hand cube task."""

import argparse
import json
import time
from functools import partial
from pathlib import Path

import mujoco
import numpy as np
import torch
from gymnasium import Wrapper
from gymnasium.wrappers import RescaleAction
from orca_sim import OrcaHandRightCubeOrientation
from stable_baselines3 import PPO
from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv


class GoalBonus(Wrapper):
    """Add a one-time training reward when the official goal ends a round."""

    def __init__(self, env, bonus: float):
        super().__init__(env)
        self.bonus = bonus

    def step(self, action):
        observation, reward, terminated, truncated, info = self.env.step(action)
        if terminated and info["is_success"] and not info["dropped"]:
            reward += self.bonus
        return observation, reward, terminated, truncated, info


def make_env(start: str = "down", xy_jitter_mm: float | None = None, goal_bonus: float = 0.0) -> Monitor:
    if xy_jitter_mm is None:
        xy_jitter_mm = 5.0 if start == "random" else 0.0
    env = OrcaHandRightCubeOrientation(
        version="v2",
        initial_red_face=start,
        cube_pos_xy_jitter=xy_jitter_mm / 1000.0,
    )
    normalized = RescaleAction(env, min_action=-1.0, max_action=1.0)
    return Monitor(GoalBonus(normalized, goal_bonus) if goal_bonus else normalized)


def evaluate(
    model: PPO | None, start: str, episodes: int, *, seed_start: int = 30_000, xy_jitter_mm: float | None = None
) -> dict:
    env = make_env(start, xy_jitter_mm)
    records = []
    try:
        for episode in range(episodes):
            seed = seed_start + episode
            observation, _ = env.reset(seed=seed)
            env.action_space.seed(seed)
            episode_return = 0.0
            best_angle = 180.0
            while True:
                if model is None:
                    action = env.action_space.sample()
                else:
                    action, _ = model.predict(observation, deterministic=True)
                observation, reward, terminated, truncated, info = env.step(action)
                episode_return += reward
                best_angle = min(best_angle, float(np.rad2deg(info["red_face_up_angle_rad"])))
                if terminated or truncated:
                    records.append({
                        "success": bool(info["is_success"] and not info["dropped"]),
                        "drop": bool(info["dropped"]),
                        "timeout": bool(truncated and not terminated),
                        "steps": int(info["elapsed_steps"]),
                        "return": episode_return,
                        "best_angle_deg": best_angle,
                    })
                    break
    finally:
        env.close()

    return {
        "episodes": episodes,
        "successes": sum(record["success"] for record in records),
        "drops": sum(record["drop"] for record in records),
        "timeouts": sum(record["timeout"] for record in records),
        "mean_steps": round(float(np.mean([record["steps"] for record in records])), 2),
        "mean_return": round(float(np.mean([record["return"] for record in records])), 3),
        "mean_best_angle_deg": round(float(np.mean([record["best_angle_deg"] for record in records])), 2),
    }


def evaluate_suite(model: PPO | None, episodes: int) -> dict:
    return {
        "nominal": evaluate(model, "down", 1),
        "randomized": evaluate(model, "random", episodes),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "runs" / "cube-ppo")
    parser.add_argument("--steps", type=int, default=200_000, help="New training steps for this run")
    parser.add_argument("--envs", type=int, default=2)
    parser.add_argument("--rollout", type=int, default=1024, help="Steps per environment per rollout")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--eval-episodes", type=int, default=32)
    parser.add_argument("--train-start", choices=("down", "random"), default="down")
    parser.add_argument("--xy-jitter-mm", type=float, help="Maximum initial offset along each XY axis")
    parser.add_argument("--goal-bonus", type=float, default=0.0, help="Optional training-only success bonus")
    parser.add_argument("--resume-from", type=Path, help="Path to a saved ORCA PPO model.zip")
    args = parser.parse_args()
    if min(args.steps, args.envs, args.rollout, args.eval_episodes) < 1:
        parser.error("steps, envs, rollout and eval-episodes must be positive")
    if args.rollout * args.envs % 64:
        parser.error("rollout times envs must be divisible by the PPO batch size (64)")
    xy_jitter_mm = args.xy_jitter_mm
    if xy_jitter_mm is None:
        xy_jitter_mm = 5.0 if args.train_start == "random" else 0.0
    if not np.isfinite(xy_jitter_mm) or xy_jitter_mm < 0:
        parser.error("xy-jitter-mm must be finite and nonnegative")
    if not np.isfinite(args.goal_bonus) or args.goal_bonus < 0:
        parser.error("goal-bonus must be finite and nonnegative")
    if args.resume_from and not args.resume_from.is_file():
        parser.error(f"model not found: {args.resume_from}")
    if args.out.exists():
        parser.error(f"output already exists: {args.out}; choose a new --out directory")
    args.out.mkdir(parents=True, exist_ok=False)

    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    factories = [partial(make_env, args.train_start, xy_jitter_mm, args.goal_bonus) for _ in range(args.envs)]
    env = DummyVecEnv(factories) if args.envs == 1 else SubprocVecEnv(factories, start_method="spawn")
    try:
        if args.resume_from:
            model = PPO.load(args.resume_from, env=env, n_steps=args.rollout, seed=args.seed, device="cpu")
        else:
            model = PPO("MlpPolicy", env, n_steps=args.rollout, seed=args.seed, device="cpu", verbose=0)
        starting_steps = model.num_timesteps
        randomized = evaluate_suite(None, args.eval_episodes)
        before = evaluate_suite(model, args.eval_episodes)
        print(json.dumps({"random_actions": randomized, "before_training": before}), flush=True)

        start_time = time.perf_counter()
        rollout_size = args.rollout * args.envs
        added_steps = 0
        while added_steps < args.steps:
            steps_left = args.steps - added_steps
            group_size = min(steps_left, 10 * rollout_size)
            model.learn(total_timesteps=group_size, reset_num_timesteps=False)
            added_steps = model.num_timesteps - starting_steps
            elapsed = time.perf_counter() - start_time
            print(f"{added_steps:,} new steps ({model.num_timesteps:,} total) | {elapsed:.1f} s | "
                  f"{added_steps / elapsed:.1f} steps/s", flush=True)
        model.save(args.out / "model.zip")
    finally:
        env.close()

    after = evaluate_suite(model, args.eval_episodes)
    result = {
        "scene": "OrcaHandRightCubeOrientation(version='v2')",
        "mujoco_version": mujoco.__version__,
        "torch_version": torch.__version__,
        "seed": args.seed,
        "device": "cpu",
        "envs": args.envs,
        "train_start": args.train_start,
        "xy_jitter_mm": xy_jitter_mm,
        "goal_bonus": args.goal_bonus,
        "resume_from": str(args.resume_from.resolve()) if args.resume_from else None,
        "starting_steps": starting_steps,
        "rollout_steps_per_env": args.rollout,
        "requested_steps": args.steps,
        "trained_steps": added_steps,
        "total_model_steps": model.num_timesteps,
        "training_seconds": round(elapsed, 3),
        "steps_per_second": round(added_steps / elapsed, 2),
        "random_actions": randomized,
        "before_training": before,
        "after_training": after,
    }
    (args.out / "metrics.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2), flush=True)


if __name__ == "__main__":
    main()
