import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import app
import diagnostics as diag
import engine


class Reports(unittest.TestCase):
    def test_two_gpus_unavailable_power_and_peaks(self):
        output = ("0, NVIDIA RTX 3050 Ti Laptop GPU, 580.12, 4096, 3320, 89, 64, [N/A]\n"
                  "1, NVIDIA RTX 3090, 580.12, 24576, 11, 0, 39, 25.30\n")
        with patch("shutil.which", return_value="nvidia-smi"), patch("subprocess.run") as smi:
            smi.return_value.stdout = output
            devices = diag.read_gpus()
        self.assertIsNone(devices[0]["power_w"])
        result = diag.summary([dict(gpus=devices, ram_used_mib=1024, disk_free_mib=600),
                               dict(gpus=[], ram_used_mib=900, disk_free_mib=300)])
        self.assertEqual(result["gpu_peaks"]["0"]["vram_used_mib"], 3320)
        self.assertEqual(result["gpu_peaks"]["1"]["power_w"], 25.3)
        self.assertEqual(result["minimum_disk_free_mib"], 300)
        self.assertEqual(result["peak_ram_used_mib"], 1024)

    def test_timing_and_privacy(self):
        r = diag.Report(Path("."), 8197)
        graph = engine.graph("SENSITIVE.png", "SENSITIVE prompt", "preview", True, "SENSITIVE")
        with patch.object(r, "sample"), patch.object(r, "listen", r.connected.set):
            r.configure(graph, "preview")
        r.event("executing", {"node": "1", "prompt_id": "unrelated"})
        self.assertFalse(r.events)
        with patch.object(r, "elapsed", side_effect=[0, 2, 6, 9, 10, 11, 11.3]):
            for node, step in [("1", None), ("9", None), ("9", 1), ("9", 2), ("10", None), (None, None)]:
                r.event("executing" if step is None else "progress",
                        dict(node=node, value=step, prompt_id=r.uid, message="SENSITIVE"))
            data = r.finish("Complete", None)
        self.assertNotIn(b"SENSITIVE", data)
        report = json.loads(data)
        self.assertEqual(report["node_seconds"], dict(model_loading=2, sampling=8, decoding=1))
        self.assertEqual(report["sampling_intervals"][-1], {"step": 2, "seconds": 3})
        self.assertEqual(report["settings"]["width"], 256)

    def test_failure_and_cancel(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(engine, "ROOT", Path(temp)), \
                patch.object(engine, "COMFY", Path(temp)), patch.dict(app.STATE), \
                patch.object(app, "LATEST", None), patch.object(app, "CANCEL", diag.threading.Event()), \
                patch.object(app.traceback, "print_exc"), patch.object(engine, "api") as api, \
                patch.object(diag.Report, "listen", lambda r: r.connected.set()), \
                patch.object(diag, "read_gpus", return_value=[]):
            api.side_effect = [{"prompt_id": "abc"}, {"abc": {"status": {"messages": "OutOfMemoryError /Users/SENSITIVE"}}}]
            args = (b"SENSITIVE image", "SENSITIVE prompt", "preview", False)
            app.run(args)
            result = json.loads(app.LATEST)
            self.assertEqual(result["error_category"], "out_of_memory")
            self.assertEqual(result["outcome"], "Failed")
            self.assertNotIn(b"SENSITIVE", app.LATEST)
            self.assertTrue(result["samples"])
            app.CANCEL.set()
            app.run(args)
            self.assertEqual(json.loads(app.LATEST)["outcome"], "Cancelled")
            self.assertEqual(len(list(Path(temp, "Diagnostics").glob("*.json"))), 2)
            self.assertFalse(list(Path(temp).rglob("*.png")))

    def test_sensor_failure(self):
        with patch.object(diag, "read_gpus", side_effect=OSError("SENSITIVE")):
            row = diag.sample_system(Path("."), None)
            self.assertEqual(row["gpus"], [])
            self.assertNotIn("SENSITIVE", str(row))
            self.assertIn("disk_free_mib", row)
