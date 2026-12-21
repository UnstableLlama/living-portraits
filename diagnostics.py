"""Local, per-render diagnostics. Serialize only explicitly selected fields."""
import asyncio
import ctypes
import json
import math
import os
import platform
import shutil
import subprocess
import threading
import time
import uuid

MIB = 1024 ** 2
GPU_FIELDS = ("vram_total_mib", "vram_used_mib", "utilization_pct", "temperature_c", "power_w")
PHASE = {
    "UNETLoader": "model_loading", "CLIPLoader": "model_loading",
    "VAELoader": "model_loading", "ModelSamplingSD3": "model_setup",
    "LoadImage": "image_input", "Wan22ImageToVideoLatent": "image_encoding",
    "CLIPTextEncode": "text_encoding", "KSampler": "sampling",
    "VAEDecodeTiled": "decoding", "CreateVideo": "video_output", "SaveVideo": "video_output"
}


def number(value):
    try:
        v = float(value)
        return v if math.isfinite(v) else None
    except ValueError:
        return None


def read_gpus():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return []
    result = subprocess.run(
        [exe, "--query-gpu=index,name,driver_version,memory.total,memory.used,"
         "utilization.gpu,temperature.gpu,power.draw", "--format=csv,noheader,nounits"],
        capture_output=True, text=True, timeout=2, check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    devices = []
    for row in result.stdout.splitlines():
        parts = [s.strip() for s in row.split(",")]
        if len(parts) != 8 or not parts[0].isdigit():
            continue
        devices.append(dict(index=int(parts[0]), model=parts[1], driver=parts[2],
                            **dict(zip(GPU_FIELDS, map(number, parts[3:])))))
    return devices


class WindowsPaging:
    """English counter names also work on localized Windows installations."""
    def __init__(self):
        self.query = ctypes.c_void_p()
        self.counters = {}
        if os.name != "nt":
            return
        self.dll = ctypes.WinDLL("pdh")
        if self.dll.PdhOpenQueryW(None, 0, ctypes.byref(self.query)):
            return
        for name, key in (("Pages Input/sec", "pages_in_per_s"),
                          ("Pages Output/sec", "pages_out_per_s")):
            counter = ctypes.c_void_p()
            path = ctypes.c_wchar_p("\\Memory\\" + name)
            if not self.dll.PdhAddEnglishCounterW(self.query, path, 0, ctypes.byref(counter)):
                self.counters[key] = counter

    def collect(self, sample):
        if not self.counters or self.dll.PdhCollectQueryData(self.query):
            return

        class Value(ctypes.Structure):
            _fields_ = [("status", ctypes.c_uint32), ("value", ctypes.c_double)]

        for key, counter in self.counters.items():
            value = Value()
            code = self.dll.PdhGetFormattedCounterValue(counter, 0x200, None, ctypes.byref(value))
            if not code and value.status in (0, 1) and math.isfinite(value.value):
                sample[key] = round(value.value, 2)

    def close(self):
        if self.query:
            self.dll.PdhCloseQuery(self.query)


def sample_system(folder, paging):
    row = {}
    try:
        row["disk_free_mib"] = shutil.disk_usage(folder).free // MIB
    except OSError:
        pass
    try:
        import psutil
        ram = psutil.virtual_memory()
        row.update(ram_total_mib=ram.total // MIB,
                   ram_used_mib=(ram.total - ram.available) // MIB,
                   cpu_pct=psutil.cpu_percent())
        swap = psutil.swap_memory()
        row.update(swap_used_mib=swap.used // MIB, swap_total_mib=swap.total // MIB)
        if os.name != "nt":
            row.update(swap_in_bytes=swap.sin, swap_out_bytes=swap.sout)
    except (ImportError, OSError, RuntimeError, AttributeError):
        pass
    if paging:
        paging.collect(row)
    try:
        row["gpus"] = read_gpus()
    except (OSError, subprocess.SubprocessError, UnicodeError):
        row["gpus"] = []
    return row


def summary(rows):
    result = {"samples": len(rows), "gpu_peaks": {}}
    for row in rows:
        for key in ("ram_used_mib", "swap_used_mib", "pages_in_per_s", "pages_out_per_s"):
            if key in row:
                result["peak_" + key] = max(result.get("peak_" + key, 0), row[key])
        if "disk_free_mib" in row:
            result["minimum_disk_free_mib"] = min(result.get("minimum_disk_free_mib", math.inf),
                                                  row["disk_free_mib"])
        for gpu in row.get("gpus", []):
            peak = result["gpu_peaks"].setdefault(str(gpu["index"]), {})
            for key in GPU_FIELDS[1:]:
                if gpu.get(key) is not None:
                    peak[key] = max(peak.get(key, 0), gpu[key])
    for key in ("swap_in_bytes", "swap_out_bytes"):
        values = [r[key] for r in rows if key in r]
        if len(values) >= 2:
            result[key] = max(0, values[-1] - values[0])
    return result


class Report:
    def __init__(self, root, port):
        self.root, self.port = root, port
        self.uid = str(uuid.uuid4())
        self.start = time.monotonic()
        self.stop = threading.Event()
        self.connected = threading.Event()
        self.rows, self.events, self.steps = [], [], []
        self.nodes, self.settings = {}, {}
        self.threads = []
        self.phase = "preparing"

    def elapsed(self):
        return round(time.monotonic() - self.start, 3)

    def configure(self, graph, preset):
        self.nodes = {k: PHASE.get(v["class_type"], "other") for k, v in graph.items()}
        self.settings = {"preset": preset, "model": "Wan 2.2 TI2V 5B FP16"}
        for node in graph.values():
            for key in ("width", "height", "length", "steps", "cfg", "sampler_name",
                        "scheduler", "seed", "fps", "tile_size", "temporal_size", "denoise"):
                if key in node["inputs"]:
                    self.settings[key] = node["inputs"][key]
        for target in (self.sample, self.listen):
            thread = threading.Thread(target=target, daemon=True)
            thread.start()
            self.threads.append(thread)
        self.connected.wait(1.5)

    def sample(self):
        try:
            paging = WindowsPaging()
        except (AttributeError, OSError):
            paging = None
        try:
            while True:
                tick = time.monotonic()
                at, phase = self.elapsed(), self.phase
                row = sample_system(self.root, paging)
                self.rows.append(dict(at_s=at, phase=phase, **row))
                if self.stop.wait(max(0, tick + 1 - time.monotonic())):
                    break
        finally:
            if paging:
                paging.close()

    def event(self, kind, data):
        if data.get("prompt_id") != self.uid:
            return
        node = data.get("node")
        if kind == "executing":
            self.phase = self.nodes.get(str(node), "finished" if node is None else "other")
            self.events.append((self.elapsed(), self.phase))
        elif kind == "progress" and self.nodes.get(str(node)) == "sampling":
            value = data.get("value")
            if isinstance(value, int) and value > 0 and (not self.steps or value > self.steps[-1][0]):
                self.steps.append((value, self.elapsed()))

    async def watch(self):
        import aiohttp
        url = f"http://127.0.0.1:{self.port}/ws?clientId={self.uid}"
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None, sock_connect=1)) as session:
            async with session.ws_connect(url) as ws:
                self.connected.set()
                while not self.stop.is_set():
                    try:
                        msg = await ws.receive(timeout=.2)
                    except asyncio.TimeoutError:
                        continue
                    if msg.type == aiohttp.WSMsgType.TEXT:
                        payload = msg.json()
                        self.event(payload.get("type"), payload.get("data", {}))
                    elif msg.type != aiohttp.WSMsgType.BINARY:
                        return

    def listen(self):
        try:
            asyncio.run(self.watch())
        except Exception:
            # Rendering can continue even without timing events.
            pass
        finally:
            self.connected.set()

    def finish(self, outcome, category):
        total = self.elapsed()
        self.stop.set()
        for thread in self.threads:
            thread.join(timeout=2.5)
        durations, iterations = {}, []
        events = list(self.events)
        for (at, stage), (end, _) in zip(events, events[1:] + [(total, None)]):
            if stage != "finished":
                durations[stage] = round(durations.get(stage, 0) + end - at, 3)
        previous = next((at for at, stage in events if stage == "sampling"), None)
        for step, at in self.steps:
            if previous is not None:
                iterations.append({"step": step, "seconds": round(at - previous, 3)})
            previous = at
        rows = list(self.rows)
        return json.dumps(dict(schema=1, outcome=outcome, error_category=category,
                               os=platform.system(), settings=self.settings, total_seconds=total,
                               node_seconds=durations, sampling_intervals=iterations,
                               summary=summary(rows), samples=rows),
                          allow_nan=False, separators=(",", ":")).encode()
