import base64
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from urllib import request, error

import app
import engine


class Tests(unittest.TestCase):
    def test_workflows(self):
        for preset in engine.PRESETS:
            for vertical in (True, False):
                nodes = engine.graph("sample.png", "slow smile", preset, vertical, "test")
                latent = nodes["6"]["inputs"]
                self.assertEqual(latent["width"] % 32, 0)
                self.assertEqual(latent["height"] % 32, 0)
                self.assertEqual(latent["height"] > latent["width"], vertical)
                self.assertEqual(latent["length"] % 4, 1)
                self.assertEqual(latent["start_image"], ["5", 0])
                self.assertEqual(nodes["12"]["class_type"], "SaveVideo")
                self.assertEqual(nodes["7"]["inputs"]["text"], "slow smile")
                for node in nodes.values():
                    for value in node["inputs"].values():
                        if isinstance(value, list):
                            self.assertIn(value[0], nodes)

    def test_bad_upload(self):
        with self.assertRaises(ValueError):
            app.validate(dict(prompt="hello", preset="preview", vertical=False, image="YWJj"))

    def test_cancel(self):
        stop = threading.Event()
        with tempfile.TemporaryDirectory() as d, patch.object(engine, "COMFY", Path(d)), patch.object(engine, "api") as api:
            api.return_value = {"prompt_id": "abc"}
            def progress(stage):
                if stage == "Rendering":
                    stop.set()
            self.assertIsNone(engine.render(b"img", "hello", "preview", True, progress, stop))
            api.assert_called_with("interrupt", {"prompt_id": "abc"})
            self.assertFalse(list(Path(d).rglob("*.png")))

    def test_oom(self):
        with tempfile.TemporaryDirectory() as d, patch.object(engine, "COMFY", Path(d)), patch.object(engine, "api") as api:
            api.side_effect = [{"prompt_id": "abc"}, {"abc": {"status": {"messages": "OutOfMemoryError"}}}]
            with self.assertRaisesRegex(RuntimeError, "Out of memory"):
                engine.render(b"img", "motion", "preview", True, lambda _: None, threading.Event())
            self.assertFalse(list(Path(d).rglob("*.png")))

    def test_controller(self):
        with tempfile.TemporaryDirectory() as d, patch.object(engine, "ROOT", Path(d)), patch.object(engine, "COMFY", Path(d)), patch.object(engine, "api") as api, patch.dict(app.STATE):
            (Path(d) / "Clips").mkdir()
            def fake(path, body=None):
                if path == "prompt":
                    graph = body["prompt"]
                    prefix = graph["12"]["inputs"]["filename_prefix"]
                    (Path(d) / "Clips" / (prefix+"_00001_.mp4")).write_bytes(b"mock")
                    return {"prompt_id": "abc"}
                self.assertEqual(path, "history/abc")
                return {"abc": {"status": {"status_str": "success"}}}
            api.side_effect = fake
            with app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler) as server:
                t = threading.Thread(target=server.serve_forever, daemon=True)
                t.start()
                root = "http://127.0.0.1:" + str(server.server_port)
                try:
                    with self.assertRaises(error.HTTPError) as deny:
                        request.urlopen(root + "/render", b"{}")
                    self.assertEqual(deny.exception.code, 403)
                    raw = b"\x89PNG\r\n\x1a\n" + bytes(8) + (256).to_bytes(4, "big") + (416).to_bytes(4, "big") + bytes(9)
                    payload = json.dumps(dict(prompt="smile", vertical=True, preset="preview",
                                              image=base64.b64encode(raw).decode())).encode()
                    req = request.Request(root + "/render", data=payload, headers={"X-Portrait":app.TOKEN})
                    with request.urlopen(req) as response:
                        self.assertEqual(response.status, 202)
                    for _ in range(100):
                        with request.urlopen(root+"/status") as res:
                            state = json.load(res)
                        if not state["busy"]:
                            break
                        time.sleep(.01)
                    self.assertEqual(state["stage"], "Complete")
                    self.assertTrue(state["report"])
                    with request.urlopen(root+"/report") as response:
                        report = response.read()
                    self.assertNotIn(b"smile", report)
                    self.assertNotIn(str(d).encode(), report)
                    self.assertEqual(json.loads(report)["outcome"], "Complete")
                    self.assertEqual(next(Path(d, "Diagnostics").glob("*.json")).read_bytes(), report)
                    with request.urlopen(root+"/clip/"+state["result"]) as response:
                        self.assertEqual(response.read(), b"mock")
                    self.assertFalse(list(Path(d).rglob("*.png")))
                finally:
                    server.shutdown()
                    t.join()


if __name__ == "__main__":
    unittest.main()
