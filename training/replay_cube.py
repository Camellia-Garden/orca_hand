"""Export a simulated before/after replay using a saved cube PPO run."""

import argparse
import json
from pathlib import Path

import mujoco
import numpy as np
import torch
from PIL import Image, ImageDraw, ImageFont
from stable_baselines3 import PPO

from train_cube import make_env


def replay(model: PPO, start: str, seed: int, label: str) -> tuple[list[Image.Image], int]:
    env = make_env(start)
    scene = env.unwrapped
    observation, info = env.reset(seed=seed)
    camera = mujoco.MjvCamera()
    camera.lookat[:] = [0.13, -0.015, 0.18]
    camera.distance = 0.41
    camera.azimuth = 140
    camera.elevation = -37
    frames = []
    step_seconds = scene.model.opt.timestep * scene.frame_skip
    stride = max(1, round(0.05 / step_seconds))
    font = ImageFont.load_default(size=14)
    terminated = truncated = False
    try:
        with mujoco.Renderer(scene.model, height=320, width=400) as renderer:
            while True:
                renderer.update_scene(scene.data, camera=camera)
                frame = Image.fromarray(renderer.render())
                draw = ImageDraw.Draw(frame)
                draw.rectangle((0, 0, frame.width, 40), fill=(21, 26, 33))
                angle = np.rad2deg(info["red_face_up_angle_rad"])
                if info["dropped"]:
                    status = "Dropped"
                elif info["is_success"]:
                    status = "Goal reached"
                elif truncated:
                    status = "Time limit"
                else:
                    status = f"Step {info['elapsed_steps']}"
                draw.text((10, 2), label, fill="white", font=font)
                draw.text((10, 20), f"{status}   |   Angle to up: {angle:.1f} deg", fill="white", font=font)
                frames.append(frame)

                if terminated or truncated:
                    break
                for _ in range(stride):
                    action, _ = model.predict(observation, deterministic=True)
                    observation, _, terminated, truncated, info = env.step(action)
                    if terminated or truncated:
                        break
    finally:
        env.close()
    duration = round(1000 * stride * step_seconds)
    return frames, duration


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--start", choices=("down", "random"), default="down")
    parser.add_argument("--seed", type=int, default=30_000, help="Environment reset seed")
    args = parser.parse_args()

    torch.set_num_threads(1)
    settings = json.loads((args.run / "metrics.json").read_text(encoding="utf-8"))
    env = make_env(settings["train_start"])
    try:
        if settings.get("resume_from"):
            initial = PPO.load(settings["resume_from"], device="cpu")
        else:
            initial = PPO("MlpPolicy", env, seed=settings["seed"], device="cpu")
        trained = PPO.load(args.run / "model.zip", device="cpu")
    finally:
        env.close()
    left, duration = replay(initial, args.start, args.seed, "Before PPO")
    right, _ = replay(trained, args.start, args.seed, "After PPO")

    comparison = []
    for index in range(max(len(left), len(right))):
        canvas = Image.new("RGB", (800, 320))
        canvas.paste(left[min(index, len(left) - 1)], (0, 0))
        canvas.paste(right[min(index, len(right) - 1)], (400, 0))
        comparison.append(canvas)
    durations = [duration] * (len(comparison) - 1) + [1200]
    output = args.run / f"replay-{args.start}-{args.seed}.gif"
    comparison[0].save(output, save_all=True, append_images=comparison[1:], duration=durations, loop=0)
    print(output)


if __name__ == "__main__":
    main()
