"""Show one ORCA policy prediction using simulation observations only."""

import argparse
from pathlib import Path

import mujoco
import numpy as np
import torch
from stable_baselines3 import PPO

from train_cube import make_env


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--start", choices=("down", "random"), default="down")
    parser.add_argument("--seed", type=int, default=30_000)
    parser.add_argument("--show-input", action="store_true", help="Print the simulation policy input values")
    args = parser.parse_args()
    if not args.model.is_file():
        parser.error(f"model not found: {args.model}")

    torch.set_num_threads(1)
    model = PPO.load(args.model, device="cpu")
    env = make_env(args.start)
    try:
        observation, info = env.reset(seed=args.seed)
        simulation = env.unwrapped.model
        action, _ = model.predict(observation, deterministic=True)
        targets = env.get_wrapper_attr("action")(action)
        print(f"Observation: {observation.size} values, including qpos={simulation.nq}, qvel={simulation.nv}")
        if args.show_input:
            position_end = simulation.nq
            velocity_end = position_end + simulation.nv
            for label, values in (
                ("qpos", observation[:position_end]),
                ("qvel", observation[position_end:velocity_end]),
                ("red face normal and alignment", observation[velocity_end:]),
            ):
                print(f"{label}: {np.array2string(values, precision=4, separator=', ')}")
        print(f"Red face to up: {np.rad2deg(info['red_face_up_angle_rad']):.1f} deg")
        print("Target outputs in simulator order (no hardware output):")
        for index, (normalized, radians) in enumerate(zip(action, targets, strict=True)):
            actuator = mujoco.mj_id2name(simulation, mujoco.mjtObj.mjOBJ_ACTUATOR, index)
            print(f"{index:2d} {actuator:25s}  normalized={normalized:+.3f}  sim_target={np.rad2deg(radians):+.1f} deg")
    finally:
        env.close()


if __name__ == "__main__":
    main()
