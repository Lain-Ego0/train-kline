import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from train_kline.server import Dashboard, _mean_iteration_seconds


class IterationTimingTest(unittest.TestCase):
  def test_resume_uses_latest_pair_per_step_and_ignores_idle_time(self):
    series = {
      "Warmup/collection_time": [(1, 10, 99)],
      "Perf/collection_time": [(0, 20, 4), (1, 30, 8), (2, 9020, 7)],
      "Perf/collection time": [(1, 9000, 2)],
      "Perf/learning_time": [(0, 21, 1), (1, 32, 2), (1, 9001, 1)],
    }
    with tempfile.TemporaryDirectory() as tmp:
      root = Path(tmp)
      (root / "events.out.tfevents.test").touch()
      dashboard = Dashboard([root])
      with patch.object(dashboard.store, "read", return_value=series):
        summary = dashboard.meta(str(root))["summary"]
      self.assertEqual(summary["last_step"], 2)
      self.assertEqual(summary["mean_iteration_seconds"], 4.0)

  def test_empty_or_unpaired_data_has_no_estimate(self):
    self.assertIsNone(_mean_iteration_seconds({}))
    self.assertIsNone(_mean_iteration_seconds({
      "Perf/collection_time": [(1, 1, 5)],
      "Perf/learning_time": [(2, 2, 1)],
    }))

  def test_invalid_durations_are_excluded(self):
    self.assertEqual(_mean_iteration_seconds({
      "Perf/collection time": [(0, 1, 0), (1, 2, -1), (2, 3, math.inf), (3, 4, 1), (4, 5, 3)],
      "Perf/learning_time": [(0, 1, 0), (1, 2, 2), (2, 3, 1), (3, 4, math.nan), (4, 5, 0)],
    }), 3.0)


if __name__ == "__main__":
  unittest.main()
