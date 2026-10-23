#!/usr/bin/env python3
"""
训练行情看板：把 TensorBoard 标量聚合成股票式 K 线，并通过本地 HTTP 服务展示。

用法：
    python3 server.py --workspace /home/zero/Zeroth-Origo --port 8791
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import time
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import kline
import runs
from tfevent import ScalarStore

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
GROUP_ORDER = ["Train", "Metrics/twist", "AMP", "Episode_Reward", "Episode_Termination", "Episode_Metrics", "Loss", "Perf", "Curriculum", "Policy"]


class Dashboard:
  def __init__(self, workspace: Path) -> None:
    self.workspace = workspace.resolve()
    self.store = ScalarStore()

  def runs(self) -> list[dict]:
    return runs.discover(self.workspace)

  def resolve(self, raw: str) -> Path:
    if not raw:
      raise ValueError("缺少 path 参数")
    path = Path(raw).expanduser()
    if not path.is_absolute():
      raise ValueError("path 必须是绝对路径")
    path = path.resolve()
    if path != self.workspace and not path.is_relative_to(self.workspace):
      raise ValueError("path 必须位于工作区内")
    if not path.is_dir() or not any(item.name.startswith("events.out.tfevents") for item in path.iterdir()):
      raise ValueError(f"目录中没有 tfevents：{path}")
    return path

  def meta(self, run_path: str) -> dict:
    directory = self.resolve(run_path)
    series = self.store.read(directory)
    tags = []
    for tag in sorted(series):
      points = series[tag]
      if not points:
        continue
      step, _, value = points[-1]
      prev = points[-2][2] if len(points) > 1 else None
      delta = value - prev if prev is not None else 0.0
      ratio = delta / abs(prev) if prev not in (None, 0) else 0.0
      tags.append({
        "tag": tag,
        "group": _group(tag),
        "name": tag.split("/", 1)[1] if "/" in tag else tag,
        "latest": value,
        "prev": prev,
        "delta": delta,
        "ratio": ratio,
        "step": step,
        "points": len(points),
      })
    groups = []
    for tag in tags:
      if tag["group"] not in groups:
        groups.append(tag["group"])
    groups.sort(key=lambda name: GROUP_ORDER.index(name) if name in GROUP_ORDER else len(GROUP_ORDER))
    steps = [points for tag, points in series.items() if points and not tag.endswith("/time")]
    first = min((points[0][0] for points in steps), default=0)
    last = max((points[-1][0] for points in steps), default=0)
    first_wall = min((points[0][1] for points in series.values() if points), default=0.0)
    last_wall = max((points[-1][1] for points in series.values() if points), default=0.0)
    files = [path for path in directory.iterdir() if path.name.startswith("events.out.tfevents")]
    relative = directory.relative_to(self.workspace)
    return {
      "run": {
        "path": str(directory),
        "relative": str(relative),
        "name": directory.name,
        "task": directory.parent.name,
        "backend": relative.parts[0].replace("origo-rl-", "") if relative.parts else "",
      },
      "params": runs.read_params(directory),
      "tags": tags,
      "groups": groups,
      "summary": {
        "first_step": first,
        "last_step": last,
        "first_wall": first_wall,
        "last_wall": last_wall,
        "tag_count": len(tags),
        "points": sum(len(points) for points in series.values()),
        "files": len(files),
      },
      "live": time.time() - last_wall < 180 if last_wall else False,
      "served_at": time.time(),
    }

  def series(self, run_path: str, tag: str, bucket: int, mode: str) -> dict:
    directory = self.resolve(run_path)
    series = self.store.read(directory)
    points = series.get(tag)
    if points is None:
      raise ValueError(f"指标不存在：{tag}")
    payload = kline.build(points, bucket, mode)
    payload["tag"] = tag
    return payload


def _group(tag: str) -> str:
  parts = tag.split("/")
  if len(parts) >= 3 and parts[0] in {"Metrics", "Episode"}:
    return f"{parts[0]}/{parts[1]}"
  return parts[0]


class Handler(BaseHTTPRequestHandler):
  dashboard: Dashboard
  server_version = "TrainKline/1.0"

  def log_message(self, fmt: str, *args) -> None:
    print(f"[http] {self.address_string()} {fmt % args}")

  def do_GET(self) -> None:
    parsed = urlparse(self.path)
    try:
      if parsed.path.startswith("/api/"):
        self._api(parsed.path, parse_qs(parsed.query))
      elif parsed.path == "/" or parsed.path == "/index.html":
        self._file(STATIC / "index.html", "text/html; charset=utf-8")
      elif parsed.path.startswith("/static/"):
        self._static(parsed.path)
      else:
        self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)
    except ValueError as error:
      self._json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
    except (BrokenPipeError, ConnectionResetError):
      pass
    except Exception as error:  # 兜底：把异常返回给前端，避免连接悬挂
      self._json({"error": f"{type(error).__name__}: {error}"}, HTTPStatus.INTERNAL_SERVER_ERROR)

  def _api(self, path: str, query: dict[str, list[str]]) -> None:
    if path == "/api/runs":
      self._json({"runs": self.dashboard.runs(), "workspace": str(self.dashboard.workspace)})
      return
    if path == "/api/run":
      self._json(self.dashboard.meta(_arg(query, "path")))
      return
    if path == "/api/series":
      bucket = int(_arg(query, "bucket", "0"))
      mode = _arg(query, "mode", "candle")
      if bucket > 100000:
        raise ValueError("bucket 过大")
      self._json(self.dashboard.series(_arg(query, "path"), _arg(query, "tag"), bucket, mode))
      return
    self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)

  def _static(self, path: str) -> None:
    relative = path[len("/static/"):]
    target = (STATIC / relative).resolve()
    if not target.is_relative_to(STATIC) or not target.is_file():
      self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)
      return
    content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
    if target.suffix in {".js", ".css", ".html"}:
      content_type += "; charset=utf-8"
    self._file(target, content_type)

  def _file(self, target: Path, content_type: str) -> None:
    data = target.read_bytes()
    self.send_response(HTTPStatus.OK)
    self.send_header("Content-Type", content_type)
    self.send_header("Content-Length", str(len(data)))
    self.send_header("Cache-Control", "no-store")
    self.end_headers()
    self.wfile.write(data)

  def _json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    self.send_response(status)
    self.send_header("Content-Type", "application/json; charset=utf-8")
    self.send_header("Content-Length", str(len(data)))
    self.send_header("Cache-Control", "no-store")
    self.end_headers()
    self.wfile.write(data)


def _arg(query: dict[str, list[str]], key: str, default: str = "") -> str:
  values = query.get(key)
  if not values:
    if default:
      return default
    raise ValueError(f"缺少参数：{key}")
  return values[0]


def main() -> int:
  parser = argparse.ArgumentParser(description="训练行情 K 线看板")
  parser.add_argument("--workspace", type=Path, default=Path("/home/zero/Zeroth-Origo"))
  parser.add_argument("--host", default="127.0.0.1")
  parser.add_argument("--port", type=int, default=8791)
  parser.add_argument("--run", default="", help="默认训练目录（绝对路径或工作区相对路径）")
  parser.add_argument("--no-open", action="store_true")
  args = parser.parse_args()

  workspace = args.workspace.expanduser().resolve()
  if not workspace.is_dir():
    raise SystemExit(f"workspace 不存在：{workspace}")

  dashboard = Dashboard(workspace)
  available = dashboard.runs()
  if not available:
    raise SystemExit(f"未在 {workspace} 找到 tfevents 训练记录")

  requested = args.run
  if requested:
    candidate = Path(requested).expanduser()
    candidate = candidate.resolve() if candidate.is_absolute() else (workspace / candidate).resolve()
    for item in available:
      if Path(item["path"]) == candidate:
        available = [item] + [run for run in available if run is not item]
        break

  url = f"http://{args.host}:{args.port}/?run={available[0]['path']}"
  Handler.dashboard = dashboard
  server = ThreadingHTTPServer((args.host, args.port), Handler)
  server.daemon_threads = True
  print(f"[server] workspace={workspace}")
  print(f"[server] runs={len(available)}")
  print(f"[server] listening={url}")
  if not args.no_open:
    webbrowser.open(url)
  try:
    server.serve_forever()
  except KeyboardInterrupt:
    print("[server] stopped")
  finally:
    server.server_close()
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
