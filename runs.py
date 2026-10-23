"""
训练任务发现与配置快照读取。
"""

from __future__ import annotations

import re
import time
from pathlib import Path

REPOSITORIES = ("origo-rl-mjlab", "origo-rl-isaaclab")
LIVE_WINDOW = 180.0


def _event_files(directory: Path) -> list[Path]:
  if not directory.is_dir():
    return []
  return [path for path in directory.iterdir() if path.is_file() and path.name.startswith("events.out.tfevents")]


def discover(workspace: Path) -> list[dict]:
  runs = []
  for repository in REPOSITORIES:
    root = workspace / repository / "logs/rsl_rl"
    if not root.is_dir():
      continue
    for events in root.glob("*/*"):
      files = _event_files(events)
      if not files:
        continue
      relative = events.relative_to(root)
      task = relative.parts[0] if relative.parts else repository
      modified = max(path.stat().st_mtime for path in files)
      runs.append({
        "path": str(events),
        "relative": str(events.relative_to(workspace)),
        "backend": repository.replace("origo-rl-", ""),
        "task": task,
        "name": events.name,
        "size": sum(path.stat().st_size for path in files),
        "files": len(files),
        "modified": modified,
        "live": time.time() - modified < LIVE_WINDOW,
      })
  runs.sort(key=lambda item: item["modified"], reverse=True)
  return runs


def read_params(run_directory: Path) -> dict:
  values: dict[str, float | int | str] = {}
  agent = run_directory / "params/agent.yaml"
  env = run_directory / "params/env.yaml"
  if agent.is_file():
    text = agent.read_text(encoding="utf-8", errors="replace")
    for key in ("max_iterations", "save_interval", "seed", "experiment_name"):
      match = re.search(rf"^{key}:\s*(.+)$", text, re.MULTILINE)
      if match:
        values[key] = _coerce(match.group(1).strip())
  if env.is_file():
    text = env.read_text(encoding="utf-8", errors="replace")
    match = re.search(r"num_envs:\s*(\d+)", text)
    if match:
      values["num_envs"] = int(match.group(1))
    match = re.search(r"^max_episode_length_s:\s*([\d.]+)", text, re.MULTILINE)
    if match:
      values["max_episode_length_s"] = float(match.group(1))
  return values


def _coerce(raw: str) -> float | int | str:
  raw = raw.strip("'\"")
  try:
    return int(raw)
  except ValueError:
    pass
  try:
    return float(raw)
  except ValueError:
    return raw
