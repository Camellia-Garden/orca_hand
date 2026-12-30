"""Open the official ORCA V2 cube scene, optionally playing a saved PPO model."""

import argparse
import time
from pathlib import Path

import numpy as np
import torch
from mujoco import viewer
from stable_baselines3 import PPO

from train_cube import make_env


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, help="Path to a saved ORCA PPO model.zip")
    parser.add_argument("--start", choices=("down", "random"), default="down")
    parser.add_argument("--seed", type=int, default=30_000)
    parser.add_argument("--episodes", type=int, default=0, help="Stop after this many episodes; 0 loops")
    args = parser.parse_args()
    if args.model and not args.model.is_file():
        parser.error(f"model not found: {args.model}")
    if args.episodes < 0 or (args.episodes and not args.model):
        parser.error("--episodes must be nonnegative and requires --model")

    torch.set_num_threads(1)
    model = PPO.load(args.model, device="cpu") if args.model else None
    env = make_env(args.start)
    scene = env.unwrapped
    step_seconds = scene.model.opt.timestep * scene.frame_skip
    observation, _ = env.reset(seed=args.seed)
    completed = 0
    reset_at = None
    try:
        with viewer.launch_passive(scene.model, scene.data) as window:
            with window.lock():
                window.cam.lookat[:] = [0.13, -0.015, 0.18]
                window.cam.distance = 0.41
                window.cam.azimuth = 140
                window.cam.elevation = -37
            print("ORCA V2 viewer is open. Close it or press Ctrl+C in the terminal to exit.", flush=True)
            while window.is_running():
                tick = time.monotonic()
                if reset_at is not None and tick >= reset_at:
                    if args.episodes and completed >= args.episodes:
                        break
                    observation, _ = env.reset(seed=args.seed)
                    reset_at = None
                if model is not None and reset_at is None:
                    action, _ = model.predict(observation, deterministic=True)
                    observation, _, terminated, truncated, info = env.step(action)
                    if terminated or truncated:
                        completed += 1
                        angle = np.rad2deg(info["red_face_up_angle_rad"])
                        print(f"Episode {completed} | Success: {info['is_success'] and not info['dropped']} | "
                              f"Dropped: {info['dropped']} | Steps: {info['elapsed_steps']} | "
                              f"Final angle: {angle:.1f} deg", flush=True)
                        reset_at = time.monotonic() + 1.5
                window.sync()
                time.sleep(max(0, step_seconds - (time.monotonic() - tick)))
    except KeyboardInterrupt:
        pass
    finally:
        env.close()


if __name__ == "__main__":
    main()
