"""Comfy Makers: Image Maker, Video Maker and Character Maker in one small web app.

Runs on plain Python 3.10+ (no extra packages) and drives a ComfyUI server through its API.
Start it with:  python makers.py      then open http://localhost:8790

Settings live in settings.json (made on first start): ComfyUI's address and folder, Blender's path, the port.
Jobs are kept in jobs/, results in output/<job id>/, uploaded pictures in inputs/.
One job runs at a time, so the graphics card never runs two big models at once.
"""

from __future__ import annotations

import json
import mimetypes
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOBS, OUT, INPUTS, RECIPES = HERE / "jobs", HERE / "output", HERE / "inputs", HERE / "recipes"
for d in (JOBS, OUT, INPUTS):
    d.mkdir(exist_ok=True)
SETTINGS_FILE = HERE / "settings.json"
DEFAULT_SETTINGS = {
    "comfy_url": "http://127.0.0.1:8188",
    "port": 8790,
    "blender": "",
    "free_memory_between_jobs": True,
}
LOCK = threading.Lock()
WAKE = threading.Event()
QUEUE_FILE = HERE / "queue.json"          # {"paused": bool}: the Queue tab's pause button
RESERVED_FILE = HERE / "card_reserved.txt"  # any other program can create this to hold the queue


def settings() -> dict:
    if not SETTINGS_FILE.exists():
        SETTINGS_FILE.write_text(json.dumps(DEFAULT_SETTINGS, indent=1), encoding="utf-8")
    s = dict(DEFAULT_SETTINGS)
    s.update(json.loads(SETTINGS_FILE.read_text(encoding="utf-8-sig")))
    return s


def read_json(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def write_json(p: Path, data) -> None:
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def models() -> list[dict]:
    return read_json(HERE / "models.json", {"models": []})["models"]


def model_by_id(mid: str) -> dict:
    for m in models():
        if m["id"] == mid:
            return m
    raise ValueError(f"Unknown model: {mid}")


# ---------------------------------------------------------------- ComfyUI client

def comfy(path: str, data: bytes | None = None, ctype: str = "application/json", timeout: int = 60) -> bytes:
    req = urllib.request.Request(settings()["comfy_url"].rstrip("/") + path, data=data, method="POST" if data is not None else "GET")
    if data is not None:
        req.add_header("Content-Type", ctype)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def comfy_up() -> bool:
    try:
        comfy("/system_stats", timeout=5)
        return True
    except Exception:
        return False


def comfy_files(folder: str) -> list[str]:
    """Files ComfyUI sees in one of its model folders (e.g. loras, diffusion_models)."""
    try:
        return json.loads(comfy(f"/models/{folder}", timeout=10))
    except Exception:
        return []


def upload(path: Path) -> str:
    boundary = uuid.uuid4().hex
    name = f"mk_{uuid.uuid4().hex[:8]}{path.suffix.lower()}"
    body = b"".join((
        f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode(),
        path.read_bytes(),
        f'\r\n--{boundary}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{boundary}--\r\n'.encode(),
    ))
    res = json.loads(comfy("/upload/image", body, f"multipart/form-data; boundary={boundary}"))
    return (res["subfolder"] + "/" + res["name"]) if res.get("subfolder") else res["name"]


def run_graph(graph: dict, job: dict, timeout: int = 6 * 3600) -> list[dict]:
    """Send one graph to ComfyUI, wait for it, return the files it saved."""
    graph = {k: v for k, v in graph.items() if not k.startswith("_")}
    res = json.loads(comfy("/prompt", json.dumps({"prompt": graph, "client_id": "comfy-makers"}).encode()))
    if res.get("node_errors"):
        raise RuntimeError("ComfyUI refused the recipe: " + json.dumps(res["node_errors"])[:600])
    pid = res["prompt_id"]
    job["_prompt_id"] = pid
    end = time.time() + timeout
    while time.time() < end:
        if job.get("_cancel"):
            comfy("/interrupt", b"{}")
            raise RuntimeError("Cancelled.")
        entry = json.loads(comfy(f"/history/{pid}")).get(pid)
        if entry and entry.get("status", {}).get("completed") or (entry and entry.get("status", {}).get("status_str") == "error"):
            if entry["status"].get("status_str") == "error":
                msgs = [m for m in entry["status"].get("messages", []) if m[0] == "execution_error"]
                raise RuntimeError("ComfyUI error: " + (msgs[0][1].get("exception_message", "") if msgs else "unknown"))
            files = []
            for out in entry.get("outputs", {}).values():
                for lst in out.values():
                    if isinstance(lst, list):
                        files += [f for f in lst if isinstance(f, dict) and f.get("filename") and f.get("type") == "output"]
            return files
        time.sleep(2)
    raise TimeoutError("ComfyUI took too long.")


def fetch(f: dict, dest: Path) -> Path:
    q = urllib.parse.urlencode({"filename": f["filename"], "subfolder": f.get("subfolder", ""), "type": f.get("type", "output")})
    dest.write_bytes(comfy(f"/view?{q}", timeout=600))
    return dest


def free_memory() -> None:
    try:
        comfy("/free", json.dumps({"unload_models": True, "free_memory": True}).encode())
    except Exception:
        pass


# ---------------------------------------------------------------- recipes

def recipe(name: str) -> dict:
    return json.loads((RECIPES / f"{name}.json").read_text(encoding="utf-8-sig"))


def add_loras(g: dict, model: dict, loras: list[dict]) -> None:
    """Put a LoraLoaderModelOnly after each model loader the LoRA targets and rewire everything that used the loader."""
    targets = model.get("lora_targets", {})
    tip = {}   # last node in each loader's chain
    for i, l in enumerate(loras):
        if not l.get("name"):
            continue
        groups = [t for t in targets if l.get("target", "all") in ("all", t)] or list(targets)
        for grp in groups:
            for loader in targets[grp]:
                nid = f"lora_{grp}_{i}_{loader}"
                current = tip.get(loader, loader)
                for node in g.values():
                    for k, v in node.get("inputs", {}).items():
                        if v == [current, 0]:
                            node["inputs"][k] = [nid, 0]
                g[nid] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": [current, 0], "lora_name": l["name"], "strength_model": float(l.get("strength", 1.0))}}
                tip[loader] = nid


def fill_common(g: dict, seed: int, steps=None, cfg=None, w=None, h=None) -> None:
    for node in g.values():
        inp = node.get("inputs", {})
        for k in ("seed", "noise_seed"):
            if k in inp:
                inp[k] = seed
        if steps and "steps" in inp:
            inp["steps"] = int(steps)
        if cfg is not None and cfg != "" and "cfg" in inp and node["class_type"] != "CFGOverride":
            inp["cfg"] = float(cfg)
        if w and isinstance(inp.get("width"), int):
            inp["width"], inp["height"] = int(w), int(h)


def image_size(p: Path) -> tuple[int, int]:
    b = p.read_bytes()
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", b[16:24])
    if b[:2] == b"\xff\xd8":
        i = 2
        while i < len(b):
            if b[i] != 0xFF:
                i += 1
                continue
            m = b[i + 1]
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", b[i + 5:i + 9])
                return w, h
            i += 2 + struct.unpack(">H", b[i + 2:i + 4])[0]
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        if b[12:16] == b"VP8X":
            return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
        if b[12:16] == b"VP8 ":
            w, h = struct.unpack("<HH", b[26:30])
            return w & 0x3FFF, h & 0x3FFF
    raise ValueError(f"Can't read the size of {p.name}; use PNG or JPG.")


# ---------------------------------------------------------------- job kinds

def job_dir(job: dict) -> Path:
    d = OUT / job["id"]
    d.mkdir(exist_ok=True)
    return d


def run_picture_items(job: dict, save) -> None:
    """Image Maker / Video Maker: one picture or clip per item (model x LoRA set x prompt x seed)."""
    m = model_by_id(job["model"])
    for item in job["items"]:
        if item["status"] in ("done", "failed"):
            continue
        if job.get("_cancel"):
            break
        item["status"] = "running"
        save()
        t0 = time.time()
        try:
            g = recipe(m["recipe"])
            prompt = job["prompts"][item["prompt"]]
            g["prompt"]["inputs"]["text"] = prompt
            if job.get("negative") and "negative" in g:
                g["negative"]["inputs"]["text"] = job["negative"]
            add_loras(g, m, job["sets"][item["set"]]["loras"])
            w, h = job.get("width"), job.get("height")
            fill_common(g, item["seed"], job.get("steps") or m.get("steps"), job.get("cfg", m.get("cfg")), w, h)
            if job.get("reference"):
                key = "start_image" if "start_image" in g else "ref_image"
                if key in g:
                    g[key]["inputs"]["image"] = upload(Path(job["reference"]))
            if m["kind"] == "video":
                fps, step = m.get("fps", 16), m.get("frame_step", 4)
                g["i2v"]["inputs"]["length"] = int(round(float(job.get("seconds", 5)) * fps / step)) * step + 1
                g["video"]["inputs"]["fps"] = fps
            files = run_graph(g, job)
            if not files:
                raise RuntimeError("ComfyUI saved nothing.")
            f = files[-1]
            dest = job_dir(job) / f"{item['n']:03d}_set{item['set'] + 1}_p{item['prompt'] + 1}_{item['seed']}{Path(f['filename']).suffix}"
            fetch(f, dest)
            item.update(status="done", file=dest.name, seconds=round(time.time() - t0))
        except Exception as e:
            item.update(status="failed", error=str(e)[:500], seconds=round(time.time() - t0))
            if "Cancelled" in str(e):
                break
        save()


TURNAROUND = ("Edit <ref_image_0>: a character turnaround sheet of exactly this character: three full-body views side by side in one row, "
              "evenly spaced, each the same height and scale: front view on the left, a true 90-degree side profile facing right in the middle, "
              "back view on the right. Same face, body, proportions, hairstyle and clothes as in <ref_image_0>. Relaxed A-pose, arms slightly away "
              "from the body, feet slightly apart, neutral expression. Plain white background, soft even studio light, no shadows, "
              "orthographic camera, no text, no labels. {extra}")
HEAD_TURNAROUND = ("Edit <ref_image_0>: a head turnaround sheet of exactly this character: three close-up views of the head and neck side by side "
                   "in one row, same size and height: front view on the left, a true 90-degree side profile facing right in the middle, back of "
                   "the head on the right. Same face, features, skin, hairstyle and hair colour as in <ref_image_0>. Neutral expression, mouth "
                   "closed, eyes open looking straight ahead. Plain white background, soft even studio light, orthographic camera, no text. {extra}")


def run_character(job: dict, save) -> None:
    """Character Maker: picture -> turnaround sheet -> head turnaround sheet -> 3D models (Pixal3D) -> optional Blender wrap."""
    steps = job["steps"]
    d = job_dir(job)
    edit = model_by_id(job.get("edit_model", "flux3_klein_edit"))

    def edit_picture(src: Path, text: str, name: str, w: int, h: int, seed: int) -> Path:
        g = recipe(edit["recipe"])
        g["prompt"]["inputs"]["text"] = text
        g["ref_image"]["inputs"]["image"] = upload(src)
        fill_common(g, seed, edit.get("steps"), edit.get("cfg"), w, h)
        files = run_graph(g, job)
        return fetch(files[-1], d / name)

    def make_3d(sheet: Path | None, views: dict | None, name: str) -> Path:
        g = recipe("pixal3d_multiview")
        if sheet:
            w, h = image_size(sheet)
            g["sheet"] = {"class_type": "LoadImage", "inputs": {"image": upload(sheet)}}
            for i, nid in enumerate(("338", "341", "342")):
                g[nid] = {"class_type": "ImageCrop", "inputs": {"image": ["sheet", 0], "width": w // 3, "height": h, "x": i * (w // 3), "y": 0}}
        else:
            for nid, key in (("338", "front"), ("341", "side"), ("342", "back")):
                g[nid]["inputs"]["image"] = upload(Path(views[key]))
        g["186"]["inputs"]["target_face_count"] = int(job.get("triangles", 100000))
        g["288"]["inputs"]["value"] = int(job.get("texture", 2048))
        fill_common(g, job.get("seed", 42))
        files = [f for f in run_graph(g, job) if f["filename"].lower().endswith((".glb", ".gltf", ".obj", ".fbx"))]
        if not files:
            raise RuntimeError("Pixal3D finished without a 3D file.")
        return fetch(files[-1], d / name)

    seed = int(job.get("seed", 424242))
    for st in steps:
        if st["status"] == "done" or job.get("_cancel"):
            continue
        st["status"] = "running"
        save()
        t0 = time.time()
        try:
            f = None
            if st["kind"] == "turnaround":
                f = edit_picture(Path(job["picture"]), TURNAROUND.format(extra=job.get("extra", "")), "01_turnaround.png", 1536, 864, seed)
                job["sheet"] = str(f)
            elif st["kind"] == "head_turnaround":
                f = edit_picture(Path(job["sheet"]), HEAD_TURNAROUND.format(extra=job.get("extra", "")), "02_head_turnaround.png", 1536, 640, seed)
                job["head_sheet"] = str(f)
            elif st["kind"] == "body_3d":
                f = make_3d(Path(job["sheet"]) if job.get("sheet") else None, job.get("views"), "03_body.glb")
                job["body_glb"] = str(f)
            elif st["kind"] == "head_3d":
                f = make_3d(Path(job["head_sheet"]), None, "04_head.glb")
                job["head_glb"] = str(f)
            elif st["kind"] == "wrap":
                free_memory()
                blender = settings().get("blender")
                if not blender or not Path(blender).exists():
                    raise RuntimeError("Set 'blender' in settings.json to blender.exe's full path, or wrap by hand (docs/WRAPPING.md).")
                f = d / "05_wrapped.glb"
                cmd = [blender, "-b", "--factory-startup", "-P", str(HERE / "tools" / "blender_wrap.py"), "--",
                       job["base_mesh"], job["body_glb"], str(f), str(job.get("height_m", 1.75))]
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=3 * 3600)
                (d / "05_wrap_log.txt").write_text(r.stdout[-20000:] + r.stderr[-5000:], encoding="utf-8")
                if r.returncode or not f.exists():
                    raise RuntimeError("Blender wrap failed; see 05_wrap_log.txt.")
            st.update(status="done", file=f.name if f else "", seconds=round(time.time() - t0))
        except Exception as e:
            st.update(status="failed", error=str(e)[:500], seconds=round(time.time() - t0))
            save()
            break
        save()


# ---------------------------------------------------------------- queue runner
# One queue for all three makers: one job on the graphics card at a time, in the order shown on
# the Queue tab. Pausing (or a card_reserved.txt file) stops new jobs from starting; a job that is
# already running finishes first.

def job_order(j: dict) -> float:
    if "order" in j:
        return float(j["order"])
    try:
        return time.mktime(time.strptime(j["created"], "%Y-%m-%d %H:%M:%S"))
    except (KeyError, ValueError):
        return 0.0


def waiting_jobs() -> list:
    """Queued and running jobs, the running one first, then in queue order."""
    jobs = [j for j in (read_json(p) for p in JOBS.glob("*.json")) if j and j.get("status") in ("queued", "running")]
    return sorted(jobs, key=lambda j: (j["status"] != "running", job_order(j)))


def hold_reason() -> str:
    if read_json(QUEUE_FILE, {}).get("paused"):
        return "Queue paused (press Resume on the Queue tab)."
    if RESERVED_FILE.exists():
        try:
            who = RESERVED_FILE.read_text(encoding="utf-8-sig").strip()[:200]
        except OSError:
            who = ""
        return "Graphics card reserved" + (f": {who}" if who else "") + " (delete card_reserved.txt to go on)."
    return ""


def load_job(jid: str) -> dict | None:
    return read_json(JOBS / f"{jid}.json")


def runner() -> None:
    while True:
        WAKE.wait(5)
        WAKE.clear()
        queued = waiting_jobs()
        if not queued:
            continue
        job = queued[0]
        hold = hold_reason() if job["status"] == "queued" else ""
        if hold:
            if job.get("message") != hold:
                with LOCK:   # re-read so a cancel or move made meanwhile isn't overwritten
                    on_disk = read_json(JOBS / f"{job['id']}.json")
                    if on_disk and on_disk.get("status") == "queued":
                        on_disk["message"] = hold
                        write_json(JOBS / f"{job['id']}.json", on_disk)
            continue
        if not comfy_up():
            job["message"] = "Waiting for ComfyUI at " + settings()["comfy_url"] + " (start it first)."
            write_json(JOBS / f"{job['id']}.json", job)
            time.sleep(10)
            continue
        job.update(status="running", message="Running.")
        path = JOBS / f"{job['id']}.json"

        def save():
            with LOCK:
                on_disk = read_json(path, {})
                if on_disk.get("cancel"):
                    job["_cancel"] = True
                write_json(path, {k: v for k, v in job.items() if not k.startswith("_")})

        save()
        try:
            (run_character if job["kind"] == "character" else run_picture_items)(job, save)
            parts = job.get("items") or job.get("steps")
            bad = [p for p in parts if p["status"] == "failed"]
            job.update(status="cancelled" if job.get("_cancel") else "done",
                       message=("Cancelled." if job.get("_cancel") else f"Done, {len(bad)} failed." if bad else "Done."))
        except Exception as e:
            job.update(status="failed", message=str(e)[:500])
            traceback.print_exc()
        save()
        if settings().get("free_memory_between_jobs"):
            free_memory()
        WAKE.set()


# ---------------------------------------------------------------- making jobs

def new_id() -> str:
    return time.strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:4]


def make_job(b: dict) -> dict:
    jid = new_id()
    base = {"id": jid, "name": (b.get("name") or "").strip()[:120], "created": time.strftime("%Y-%m-%d %H:%M:%S"), "status": "queued", "message": "In the queue.", "order": time.time()}
    if b["kind"] == "character":
        steps = []
        if b.get("picture"):
            steps.append({"kind": "turnaround"})
        if b.get("head") and (b.get("picture") or b.get("sheet")):
            steps.append({"kind": "head_turnaround"})
        if b.get("body3d", True):
            steps.append({"kind": "body_3d"})
        if b.get("head3d") and b.get("head"):
            steps.append({"kind": "head_3d"})
        if b.get("wrap") and b.get("base_mesh"):
            steps.append({"kind": "wrap"})
        for s in steps:
            s.update(status="queued", file="", error="", seconds=0)
        job = dict(base, kind="character", steps=steps, **{k: b[k] for k in ("picture", "sheet", "views", "extra", "triangles", "texture", "seed", "base_mesh", "height_m", "edit_model") if b.get(k)})
        if not steps:
            raise ValueError("Nothing to do: give a picture, a turnaround sheet, or three views.")
    else:
        m = model_by_id(b["model"])
        prompts = [p.strip() for p in re.split(r"\n\s*\n", b.get("prompts", "")) if p.strip()]
        if not prompts:
            raise ValueError("Write at least one prompt.")
        sets = b.get("sets") or [{"name": "no LoRA", "loras": []}]
        seeds = [int(s) for s in b.get("seeds", [])] or [random.randrange(1, 2**31) for _ in range(int(b.get("count", 1)))]
        if m["kind"] in ("edit", "video") and not b.get("reference"):
            raise ValueError("This model needs a picture to start from.")
        items = [{"n": n + 1, "prompt": p, "set": s, "seed": sd, "status": "queued", "file": "", "error": "", "seconds": 0}
                 for n, (p, s, sd) in enumerate((p, s, sd) for p in range(len(prompts)) for s in range(len(sets)) for sd in seeds)]
        job = dict(base, kind=m["kind"], model=m["id"], prompts=prompts, sets=sets, items=items,
                   **{k: b[k] for k in ("negative", "reference", "width", "height", "steps", "cfg", "seconds") if b.get(k) not in (None, "")})
    write_json(JOBS / f"{jid}.json", job)
    WAKE.set()
    return job


# ---------------------------------------------------------------- web server

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code: int, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def body(self) -> bytes:
        return self.rfile.read(int(self.headers.get("Content-Length", 0)))

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = dict(urllib.parse.parse_qsl(u.query))
        try:
            if u.path in ("/", "/index.html"):
                return self.send(200, (HERE / "web" / "index.html").read_bytes(), "text/html; charset=utf-8")
            if u.path == "/api/models":
                up = comfy_up()
                have = {}
                for m in models():
                    for f in m["files"]:
                        if f["folder"] not in have:
                            have[f["folder"]] = set(comfy_files(f["folder"])) if up else set()
                out = []
                for m in models():
                    missing = [f for f in m["files"] if f["name"] not in have[f["folder"]]]
                    out.append(dict(m, installed=up and not missing, missing=missing))
                return self.send(200, {"comfy": up, "models": out, "loras": sorted(comfy_files("loras")) if up else [], "settings": settings()})
            if u.path == "/api/jobs":
                jobs = sorted((j for j in (read_json(p) for p in JOBS.glob("*.json")) if j), key=lambda j: j["created"], reverse=True)
                return self.send(200, jobs)
            if u.path == "/api/queue":
                jobs = waiting_jobs()
                for j in jobs:
                    parts = j.get("items") or j.get("steps") or []
                    j.update(done=sum(p["status"] in ("done", "failed") for p in parts), total=len(parts))
                    j.pop("items", None), j.pop("steps", None), j.pop("prompts", None), j.pop("sets", None)
                return self.send(200, {"paused": bool(read_json(QUEUE_FILE, {}).get("paused")),
                                       "hold": hold_reason(), "comfy": comfy_up(), "jobs": jobs})
            if u.path == "/api/ratings":
                return self.send(200, read_json(OUT / Path(q["id"]).name / "ratings.json", {}))
            if u.path.startswith("/files/"):
                rel = Path(urllib.parse.unquote(u.path[len("/files/"):]))
                p = (HERE / rel).resolve()
                if not (p.is_relative_to(OUT.resolve()) or p.is_relative_to(INPUTS.resolve())) or not p.is_file():
                    return self.send(404, {"error": "not found"})
                return self.send(200, p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream")
            self.send(404, {"error": "not found"})
        except Exception as e:
            self.send(500, {"error": str(e)})

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        q = dict(urllib.parse.parse_qsl(u.query))
        try:
            if u.path == "/api/upload":
                name = re.sub(r"[^A-Za-z0-9._-]", "_", Path(q.get("name", "picture.png")).name)
                p = INPUTS / f"{time.strftime('%Y%m%d_%H%M%S')}_{name}"
                p.write_bytes(self.body())
                return self.send(200, {"path": str(p), "url": "/files/inputs/" + p.name})
            b = json.loads(self.body() or b"{}")
            if u.path == "/api/job":
                return self.send(200, make_job(b))
            if u.path == "/api/cancel":
                p = JOBS / f"{Path(b['id']).name}.json"
                with LOCK:
                    j = read_json(p)
                    if j:
                        if j["status"] == "queued":
                            j.update(status="cancelled", message="Cancelled.")
                        else:
                            j["cancel"] = True
                        write_json(p, j)
                return self.send(200, {"ok": True})
            if u.path == "/api/pause":
                with LOCK:
                    write_json(QUEUE_FILE, {"paused": bool(b.get("paused"))})
                WAKE.set()
                return self.send(200, {"ok": True})
            if u.path == "/api/move":
                # to: "up", "down", "top" or "bottom", among the jobs still waiting (the running one stays put)
                with LOCK:
                    q = [j for j in waiting_jobs() if j["status"] == "queued"]
                    i = next((n for n, j in enumerate(q) if j["id"] == Path(b["id"]).name), None)
                    if i is None:
                        return self.send(400, {"error": "That job isn't waiting in the queue."})
                    j = q.pop(i)
                    to = b.get("to", "up")
                    q.insert({"up": max(i - 1, 0), "down": i + 1, "top": 0}.get(to, len(q)), j)
                    base = time.time() - len(q) - 1e6   # keep the new order ahead of jobs queued later
                    for n, x in enumerate(q):
                        x["order"] = base + n
                        write_json(JOBS / f"{x['id']}.json", x)
                WAKE.set()
                return self.send(200, {"ok": True})
            if u.path == "/api/delete":
                jid = Path(b["id"]).name
                j = read_json(JOBS / f"{jid}.json")
                if j and j["status"] == "running":
                    return self.send(400, {"error": "Cancel it first."})
                (JOBS / f"{jid}.json").unlink(missing_ok=True)
                shutil.rmtree(OUT / jid, ignore_errors=True)
                return self.send(200, {"ok": True})
            if u.path == "/api/rate":
                p = OUT / Path(b["id"]).name / "ratings.json"
                with LOCK:
                    r = read_json(p, {})
                    r[Path(b["file"]).name] = {"stars": int(b.get("stars", 0)), "note": b.get("note", "")}
                    write_json(p, r)
                return self.send(200, {"ok": True})
            if u.path == "/api/use_output":
                src = (OUT / Path(b["id"]).name / Path(b["file"]).name)
                dst = INPUTS / f"{b['id']}_{src.name}"
                shutil.copyfile(src, dst)
                return self.send(200, {"path": str(dst), "url": "/files/inputs/" + dst.name})
            self.send(404, {"error": "not found"})
        except Exception as e:
            self.send(400, {"error": str(e)})


def main():
    s = settings()
    for j in (read_json(p) for p in JOBS.glob("*.json")):
        if j and j.get("status") == "running":   # app was closed mid-job: run the rest again
            j["status"] = "queued"
            for part in j.get("items") or j.get("steps") or []:
                if part["status"] == "running":
                    part["status"] = "queued"
            write_json(JOBS / f"{j['id']}.json", j)
    threading.Thread(target=runner, daemon=True).start()
    WAKE.set()
    url = f"http://localhost:{s['port']}"
    print(f"Comfy Makers is running: open {url} in your browser. ComfyUI: {s['comfy_url']} ({'found' if comfy_up() else 'NOT running yet'}). Close this window to stop.")
    if "--no-browser" not in sys.argv:
        try:
            import webbrowser
            webbrowser.open(url)
        except Exception:
            pass
    ThreadingHTTPServer(("127.0.0.1", int(s["port"])), Handler).serve_forever()


if __name__ == "__main__":
    main()
