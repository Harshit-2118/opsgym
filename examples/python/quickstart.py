import json

import gymnasium as gym

import opsgym  # also registers the OpsGym/* Gymnasium IDs

# 1. Plain API: generate a task, then score answers against the exact optimum.
task = opsgym.generate("jobshop", seed=7, difficulty="easy")
print(task.id)
print(task.prompt.splitlines()[0])

greedy = opsgym.get_family("jobshop").heuristic(task.instance)
score = opsgym.verify(task, "My schedule:\n```json\n" + json.dumps(greedy) + "\n```")
print(f"greedy: feasible={score.feasible} makespan={score.objective} "
      f"optimum={score.reference_objective} gap={score.gap:.3f} reward={score.reward:.3f}")

broken = {"start_times": [[0, 0, 0], [0, 0, 0], [0, 0, 0]]}
score = opsgym.verify(task, broken)
print(f"broken: feasible={score.feasible} reward={score.reward}")
print(f"        {score.violations[0]}")

# 2. Gymnasium: one step per episode; the action is the model's answer text.
env = gym.make("OpsGym/Knapsack-Easy-v0")
obs, info = env.reset(seed=0)
answer = json.dumps(opsgym.get_family("knapsack").heuristic(info["instance"]))
obs, reward, terminated, truncated, info = env.step(answer)
print(f"env: {info['task_id']} reward={reward:.3f} terminated={terminated}")
