"""Local runtime for the native ComfyUI Wan 2.2 5B graph."""
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time
from urllib import request, error

ROOT = Path(__file__).resolve().parent
COMFY = ROOT / "runtime" / "ComfyUI"
MODELS = json.loads((ROOT / "models.json").read_text())
PRESETS = {"preview": (416, 256, 49), "standard": (640, 352, 73), "quality": (832, 480, 121)}
PORT = 8197


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(4194304), b""):
            h.update(block)
    return h.hexdigest()


def install():
    base = COMFY / "models"
    base.mkdir(parents=True, exist_ok=True)
    for spec in MODELS:
        path = base / spec["path"]
        path.parent.mkdir(exist_ok=True)
        if path.exists():
            if digest(path) != spec["sha256"]:
                raise RuntimeError(f"Unexpected existing file. Move it aside and retry: {path}")
            continue
        tmp = path.with_suffix(".part")
        written = tmp.stat().st_size if tmp.exists() else 0
        if shutil.disk_usage(base).free < spec["size"] - written + 2_000_000_000:
            raise RuntimeError("Insufficient space. Free at least 21 GB and run setup again.")
        if written < spec["size"]:
            print("Downloading", path.name, flush=True)
            subprocess.run(["curl.exe" if os.name == "nt" else "curl", "-fL", "--retry", "4",
                            "--continue-at", "-", "-o", str(tmp), spec["url"]], check=True)
        if tmp.stat().st_size != spec["size"] or digest(tmp) != spec["sha256"]:
            raise RuntimeError(f"Failed verification. Remove {tmp} and retry.")
        tmp.replace(path)
        print("Verified", path.name, flush=True)


def graph(image, text, preset, vertical, job):
    w, h, length = PRESETS[preset]
    if vertical:
        w, h = h, w
    names = {s["path"].split("/")[0]: Path(s["path"]).name for s in MODELS}
    nodes = {}

    def node(kind, **inputs):
        key = str(len(nodes) + 1)
        nodes[key] = {"class_type": kind, "inputs": inputs}
        return [key, 0]

    net = node("UNETLoader", unet_name=names["diffusion_models"], weight_dtype="default")
    model = node("ModelSamplingSD3", model=net, shift=8.0)
    clip = node("CLIPLoader", clip_name=names["text_encoders"], type="wan", device="default")
    vae = node("VAELoader", vae_name=names["vae"])
    source = node("LoadImage", image=image)
    latent = node("Wan22ImageToVideoLatent", start_image=source, vae=vae,
                  width=w, height=h, length=length, batch_size=1)
    pos = node("CLIPTextEncode", clip=clip, text=text)
    neg = node("CLIPTextEncode", clip=clip, text="flicker, text, subtitles, watermarks, distorted face, distorted eyes, extra fingers, abrupt cuts, low quality")
    result = node("KSampler", model=model, positive=pos, negative=neg, latent_image=latent,
                  steps=20, cfg=5.0, sampler_name="uni_pc", scheduler="simple",
                  denoise=1.0, seed=secrets.randbits(48))
    frames = node("VAEDecodeTiled", samples=result, vae=vae, tile_size=256, overlap=32,
                  temporal_size=16, temporal_overlap=4)
    video = node("CreateVideo", images=frames, fps=24.0)
    node("SaveVideo", video=video, filename_prefix="Portrait-" + job, format="auto", codec="auto")
    return nodes


def api(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = request.Request(f"http://127.0.0.1:{PORT}/" + path, data=data,
                          headers={"Content-Type": "application/json"})
    try:
        with request.urlopen(req, timeout=20) as res:
            raw = res.read()
            return json.loads(raw) if raw else {}
    except error.HTTPError as e:
        raise RuntimeError("Engine rejected request: " + e.read().decode(errors="replace")[:600]) from e


def boot():
    import socket
    for spec in MODELS:
        p = COMFY / "models" / spec["path"]
        if not p.exists() or p.stat().st_size != spec["size"]:
            raise RuntimeError("Model missing or incomplete. Run Install again.")
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", PORT)) == 0:
            raise RuntimeError("Engine port in use. Close the previous session and try again.")
    out = ROOT / "Clips"
    out.mkdir(exist_ok=True)
    # Embedded Windows Python may omit the working folder from sys.path.
    entry = "import sys,runpy;sys.path.insert(0,'.');runpy.run_path('main.py',run_name='__main__')"
    args = [sys.executable, "-s", "-c", entry, "--listen", "127.0.0.1", "--port", str(PORT),
            "--disable-auto-launch", "--disable-all-custom-nodes", "--offline",
            "--disable-metadata", "--cache-none", "--disable-pinned-memory", "--lowvram",
            "--preview-method", "none", "--output-directory", str(out)]
    log = ROOT / "engine.log"
    with log.open("w", encoding="utf8") as f:
        proc = subprocess.Popen(args, cwd=COMFY, stdout=f, stderr=subprocess.STDOUT)
    try:
        for _ in range(240):
            if proc.poll() is not None:
                raise RuntimeError("Engine stopped. Check engine.log and your NVIDIA driver.")
            try:
                api("system_stats")
                return proc
            except (OSError, error.URLError):
                time.sleep(1)
        raise RuntimeError("Engine startup timed out. See engine.log.")
    except BaseException:
        proc.terminate()
        raise


def render(data, text, preset, vertical, update, cancelled, report=None):
    job = secrets.token_hex(8)
    source = COMFY / "input" / (job + ".png")
    source.parent.mkdir(exist_ok=True)
    source.write_bytes(data)
    try:
        update("Preparing portrait")
        workflow = graph(source.name, text, preset, vertical, job)
        if cancelled.is_set():
            return None
        body = {"prompt": workflow}
        if report is not None:
            try:
                report.configure(workflow, preset)
                body.update(client_id=report.uid, prompt_id=report.uid)
            except Exception:
                print("Some performance counters are unavailable.")
        pid = api("prompt", body)["prompt_id"]
        update("Rendering")
        for _ in range(7200):
            if cancelled.is_set():
                api("queue", {"delete": [pid]})
                api("interrupt", {"prompt_id": pid})
                return None
            entry = api("history/" + pid).get(pid)
            if entry:
                status = entry["status"]
                if status.get("status_str") != "success":
                    info = str(status.get("messages", "")).lower()
                    if "outofmemory" in info or "out of memory" in info or "alloc" in info:
                        raise RuntimeError("Out of memory. Close other apps and try Preview. A 4 GB GPU may still be too small.")
                    raise RuntimeError("Render failed. See engine.log for details.")
                matches = list((ROOT / "Clips").glob("Portrait-" + job + "*.mp4"))
                if len(matches) != 1 or not matches[0].stat().st_size:
                    raise RuntimeError("No playable output found. See engine.log.")
                return matches[0].name
            time.sleep(1)
        api("interrupt", {"prompt_id": pid})
        raise RuntimeError("Render exceeded two hours and was stopped.")
    finally:
        source.unlink(missing_ok=True)


if __name__ == "__main__":
    install()
