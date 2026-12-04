"""Pannello web locale per lanciare zapping_pozzo.

Avvio:
    python web.py

Poi apri http://127.0.0.1:8765

Il pannello traduce i controlli semplici nei parametri della CLI. I video
restano sul computer: il server ascolta solo su localhost per impostazione
predefinita.
"""

from __future__ import annotations

import argparse
import html
import json
import math
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "webui"
HOST = "127.0.0.1"
PORT = 8765

MEDIA_EXTS = {
    ".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v", ".ogv", ".ogg",
    ".mpg", ".mpeg", ".ts", ".flv", ".wmv",
}

PACES = {
    "slow": {"min": 18.0, "max": 30.0, "speed": 0.35},
    "normal": {"min": 8.0, "max": 16.0, "speed": 0.50},
    "fast": {"min": 3.0, "max": 7.0, "speed": 0.85},
}

QUALITY = {
    "draft": {"resolution": "854x480", "crf": 24, "preset": "ultrafast", "texture": 480},
    "normal": {"resolution": "1280x720", "crf": 20, "preset": "veryfast", "texture": 640},
    "high": {"resolution": "1920x1080", "crf": 17, "preset": "slow", "texture": 960},
}

MOTION = {
    "calm": (10.0, 14.0, 2.0, 3.0),
    "normal": (18.0, 25.0, 4.0, 6.0),
    "lively": (26.0, 38.0, 7.0, 10.0),
}

DEPTH = {
    "short": (3.5, 3.5),
    "normal": (6.0, 6.0),
    "deep": (9.0, 9.0),
}

GLITCH = {
    "light": (5.0, 1.5, 0.60, 0.15, 0.35),
    "normal": (9.0, 2.5, 1.00, 0.20, 0.45),
    "strong": (14.0, 4.0, 1.00, 0.25, 0.60),
}

ZOOM = {
    "soft": (1.20, 1.80),
    "normal": (1.50, 1.20),
    "strong": (2.20, 0.70),
}

_lock = threading.Lock()
_proc: subprocess.Popen[str] | None = None
_log: list[str] = []
_running = False
_exit: int | None = None


class WebError(ValueError):
    """Errore pensato per essere mostrato e tradotto dal pannello."""

    def __init__(self, key: str, detail: str = ""):
        self.key = key
        self.detail = detail
        super().__init__(key)


def _append(line: str) -> None:
    with _lock:
        _log.append(line)
        if len(_log) > 4000:
            del _log[:1000]


def _reader(proc: subprocess.Popen[str]) -> None:
    global _running, _exit, _proc
    assert proc.stdout is not None
    for line in proc.stdout:
        _append(line.rstrip("\n"))
    code = proc.wait()
    _append(f"[web] processo terminato (exit {code})")
    with _lock:
        _running = False
        _exit = code
        if _proc is proc:
            _proc = None


def _text(body: dict, key: str) -> str:
    return str(body.get(key) or "").strip()


def _choice(body: dict, key: str, allowed: tuple[str, ...], default: str,
            error: str | None = None) -> str:
    value = str(body.get(key) or default).strip().lower()
    if value not in allowed:
        raise WebError(error or f"bad_{key}", value)
    return value


def _number(body: dict, key: str, default: float) -> float:
    raw = body.get(key)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        value = float(str(raw).strip())
    except ValueError as exc:
        raise WebError("bad_duration" if key == "duration_min" else f"bad_{key}") from exc
    if not math.isfinite(value) or value <= 0:
        raise WebError("bad_duration" if key == "duration_min" else f"bad_{key}")
    return value


def _argv(body: dict) -> list[str]:
    def flag(name: str, *values: str) -> None:
        argv.append("--" + name)
        argv.extend(values)

    argv = [sys.executable, str(ROOT / "main.py")]

    input_dir = _text(body, "input_dir")
    if not input_dir:
        raise WebError("missing_input")
    if not Path(input_dir).expanduser().is_dir():
        raise WebError("input_missing", input_dir)

    output = _text(body, "output")
    if not output:
        raise WebError("missing_output")
    output_path = Path(output).expanduser()
    if output_path.exists() and output_path.is_dir():
        raise WebError("output_is_dir", output)
    if not output_path.parent.exists():
        raise WebError("output_parent_missing", str(output_path.parent))

    effect = _choice(body, "effect", ("glitch", "morph", "tube"),
                     "tube", error="bad_effect")
    duration_min = _number(body, "duration_min", 2.0)
    if duration_min > 600:
        raise WebError("bad_duration")
    pace = _choice(body, "pace", ("slow", "normal", "fast"), "normal",
                   error="bad_pace")
    quality = _choice(body, "quality", ("draft", "normal", "high"),
                      "normal", error="bad_quality")
    direction = _choice(body, "direction", ("forward", "backward"),
                        "forward", error="bad_direction")

    seed_raw = _text(body, "seed")
    seed: int | None = None
    if seed_raw:
        try:
            seed = int(seed_raw)
        except ValueError as exc:
            raise WebError("bad_seed", seed_raw) from exc

    flag("input-dir", input_dir)
    flag("output", output)
    flag("effect", effect)
    flag("target-sec", f"{duration_min * 60.0:.3f}")
    flag("direction", direction)

    pace_cfg = PACES[pace]
    if effect != "tube":
        flag("min-sec", f"{pace_cfg['min']:.1f}")
        flag("max-sec", f"{pace_cfg['max']:.1f}")
        flag("exact-target")

    if seed is not None:
        flag("seed", str(seed))

    quality_cfg = QUALITY[quality]
    flag("resolution", quality_cfg["resolution"])
    flag("crf", str(quality_cfg["crf"]))
    flag("preset", quality_cfg["preset"])

    if effect == "tube":
        motion = _choice(body, "motion", ("calm", "normal", "lively"),
                         "normal", error="bad_motion")
        depth = _choice(body, "depth", ("short", "normal", "deep"),
                        "normal", error="bad_depth")
        tilt, turn, spin, wobble = MOTION[motion]
        fog, static = DEPTH[depth]
        flag("tube-speed", f"{pace_cfg['speed']:.2f}")
        flag("tube-band", "1.4")
        flag("tube-gap", "0.25")
        flag("tube-fov", "75")
        flag("tube-copies", "2")
        flag("tube-tilt", f"{tilt:g}")
        flag("tube-turn", f"{turn:g}")
        flag("tube-spin", f"{spin:g}")
        flag("tube-roll-wobble", f"{wobble:g}")
        flag("tube-fog", f"{fog:g}")
        flag("tube-static", f"{static:g}")
        flag("tube-audio-window", "10")
        flag("tube-texture", str(quality_cfg["texture"]))
    elif effect == "glitch":
        strength = _choice(body, "strength", ("light", "normal", "strong"),
                           "normal", error="bad_strength")
        radial, drift, mix, carry, drag = GLITCH[strength]
        flag("radial", f"{radial:g}")
        flag("drift", f"{drift:g}")
        flag("glitch-mix", f"{mix:g}")
        flag("carry", f"{carry:g}")
        flag("drag", f"{drag:g}")
    else:
        zoom_amount = _choice(body, "zoom_amount", ("soft", "normal", "strong"),
                              "normal", error="bad_zoom")
        zoom, crossfade = ZOOM[zoom_amount]
        flag("crossfade", f"{crossfade:g}")
        flag("zoom", f"{zoom:g}")

    if not bool(body.get("audio", True)):
        flag("no-audio")
    if bool(body.get("preview", False)):
        flag("dry-run")
    return argv


def _has_media(path: Path) -> bool:
    try:
        return any(
            item.is_file() and item.suffix.lower() in MEDIA_EXTS
            for item in path.iterdir()
        )
    except OSError:
        return False


def _default_input() -> str:
    for label, path in (
        ("./videos", ROOT / "videos"),
        ("./in", ROOT / "in"),
        ("..", ROOT.parent),
    ):
        if path.is_dir() and _has_media(path):
            return label
    return "./videos"


def _render_index() -> bytes:
    page = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    page = page.replace("__DEFAULT_INPUT__", html.escape(_default_input()))
    page = page.replace("__DEFAULT_OUTPUT__", "zapping_pozzo.mp4")
    return page.encode("utf-8")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: object) -> None:
        return

    def _json(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _asset(self, name: str, content_type: str) -> None:
        try:
            raw = _render_index() if name == "index.html" else (WEB_DIR / name).read_bytes()
        except OSError:
            self._json(500, {"error": "start_failed", "detail": f"asset mancante: {name}"})
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/":
            self._asset("index.html", "text/html; charset=utf-8")
            return
        if path == "/style.css":
            self._asset("style.css", "text/css; charset=utf-8")
            return
        if path == "/app.js":
            self._asset("app.js", "text/javascript; charset=utf-8")
            return
        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if path == "/status":
            query = urlparse(self.path).query
            start = 0
            for part in query.split("&"):
                if part.startswith("from="):
                    try:
                        start = int(part[5:])
                    except ValueError:
                        start = 0
            with _lock:
                lines = _log[start:]
                nxt = len(_log)
                running = _running
                code = _exit
            self._json(200, {
                "lines": lines,
                "next": nxt,
                "running": running,
                "exit": code,
            })
            return
        self._json(404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        global _proc, _running, _exit, _log
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        if path == "/stop":
            with _lock:
                proc = _proc
            if proc is not None and proc.poll() is None:
                proc.terminate()
                _append("[web] interruzione richiesta")
            self._json(200, {"ok": True})
            return
        if path != "/start":
            self._json(404, {"error": "not_found"})
            return
        try:
            body = json.loads(raw.decode("utf-8"))
            if not isinstance(body, dict):
                raise WebError("start_failed")
            argv = _argv(body)
        except (json.JSONDecodeError, WebError, ValueError) as exc:
            if isinstance(exc, WebError):
                self._json(400, {"error": exc.key, "detail": exc.detail})
            else:
                self._json(400, {"error": "start_failed", "detail": str(exc)})
            return
        with _lock:
            if _running:
                self._json(409, {"error": "already_running"})
                return
            _log = ["[web] " + " ".join(argv)]
            _exit = None
            _running = True
        try:
            proc = subprocess.Popen(
                argv,
                cwd=str(ROOT),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
        except OSError as exc:
            with _lock:
                _running = False
                _proc = None
                _exit = 1
            self._json(500, {"error": "start_failed", "detail": str(exc)})
            return
        with _lock:
            _proc = proc
        threading.Thread(target=_reader, args=(proc,), daemon=True).start()
        self._json(200, {"ok": True})


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pannello web locale per zapping_pozzo.")
    parser.add_argument("--host", default=HOST,
                        help=f"indirizzo di ascolto (default: {HOST})")
    parser.add_argument("--port", type=int, default=PORT,
                        help=f"porta di ascolto (default: {PORT})")
    args = parser.parse_args()

    try:
        server = ThreadingHTTPServer((args.host, args.port), Handler)
    except OSError as exc:
        print(f"impossibile avviare il server su {args.host}:{args.port}: {exc}")
        raise SystemExit(1) from exc

    shown = "127.0.0.1" if args.host in ("0.0.0.0", "::") else args.host
    print(f"apri http://{shown}:{args.port}", flush=True)
    if args.host not in ("127.0.0.1", "localhost", "::1"):
        print("attenzione: il pannello e' raggiungibile anche dalla rete locale",
              flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
