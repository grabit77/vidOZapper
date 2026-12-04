"""Pannello web locale per lanciare vidOZapper.

Avvio:
    python web.py

Poi apri http://127.0.0.1:8765

Il pannello espone tutti i parametri della CLI con controlli numerici e
traduttori IT/EN. I video restano sul computer: il server ascolta solo su
localhost per impostazione predefinita.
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

X264_PRESETS = (
    "ultrafast", "superfast", "veryfast", "faster", "fast",
    "medium", "slow", "slower", "veryslow", "placebo",
)

AUDIO_BITRATES = ("96k", "128k", "192k", "256k", "320k")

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


def _bool(body: dict, key: str, default: bool = False) -> bool:
    if key not in body:
        return default
    value = body.get(key)
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "on", "yes", "si", "sì"}


def _num(body: dict, key: str, default: float,
         lo: float | None = None, hi: float | None = None,
         integer: bool = False) -> float:
    raw = body.get(key)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        value = float(str(raw).strip())
    except ValueError as exc:
        raise WebError("bad_value", key) from exc
    if not math.isfinite(value):
        raise WebError("bad_value", key)
    if integer:
        if value != int(value):
            raise WebError("bad_value", key)
        value = int(value)
    if lo is not None and value < lo:
        raise WebError("bad_value", key)
    if hi is not None and value > hi:
        raise WebError("bad_value", key)
    return value


def _opt_num(body: dict, key: str, lo: float | None = None,
             hi: float | None = None) -> float | None:
    raw = body.get(key)
    if raw is None or str(raw).strip() == "":
        return None
    return _num(body, key, 0.0, lo=lo, hi=hi)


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
    duration_min = _num(body, "duration_min", 2.0, lo=0.01, hi=600.0)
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
    if seed is not None:
        flag("seed", str(seed))

    if effect != "tube":
        min_sec = _num(body, "min_sec", 8.0, lo=0.1, hi=600.0)
        max_sec = _num(body, "max_sec", 16.0, lo=0.1, hi=600.0)
        if min_sec > max_sec:
            raise WebError("check_segments")
        flag("min-sec", f"{min_sec:g}")
        flag("max-sec", f"{max_sec:g}")
        if _bool(body, "exact_target", True):
            flag("exact-target")

        for min_key, max_key, min_cli, max_cli in (
            ("min_sec_inizio", "max_sec_inizio",
             "min-sec-inizio", "max-sec-inizio"),
            ("min_sec_fine", "max_sec_fine",
             "min-sec-fine", "max-sec-fine"),
        ):
            low = _opt_num(body, min_key, lo=0.1, hi=600.0)
            high = _opt_num(body, max_key, lo=0.1, hi=600.0)
            if low is not None and high is not None and low > high:
                raise WebError("check_ramp")
            if low is not None:
                flag(min_cli, f"{low:g}")
            if high is not None:
                flag(max_cli, f"{high:g}")

    if _bool(body, "unique_sources"):
        flag("unique-sources")

    black_gap = _num(body, "black_gap", 0.0, lo=0.0, hi=60.0)
    if black_gap > 0:
        flag("black-gap", f"{black_gap:g}")
    if _bool(body, "gap_static"):
        flag("gap-static")
    flag("gap-static-volume",
         f"{_num(body, 'gap_static_volume', 0.25, lo=0.0, hi=1.0):g}")

    width = int(_num(body, "width", 1280, lo=128, hi=7680, integer=True))
    height = int(_num(body, "height", 720, lo=128, hi=4320, integer=True))
    if width % 2 or height % 2:
        raise WebError("bad_resolution")
    flag("resolution", f"{width}x{height}")

    fps = int(_num(body, "fps", 25, integer=True))
    if fps not in (25, 30):
        raise WebError("bad_fps")
    flag("fps", str(fps))

    flag("crf", f"{_num(body, 'crf', 20.0, lo=0.0, hi=51.0):g}")
    flag("preset", _choice(body, "preset", X264_PRESETS, "veryfast",
                           error="bad_value"))
    flag("audio-bitrate", _choice(body, "audio_bitrate", AUDIO_BITRATES,
                                  "192k", error="bad_value"))

    if effect == "tube":
        tube_values = (
            ("tube_speed", "tube-speed", 0.5, 0.01, 10.0, False),
            ("tube_band", "tube-band", 1.4, 0.1, 10.0, False),
            ("tube_gap", "tube-gap", 0.25, 0.0, 5.0, False),
            ("tube_fov", "tube-fov", 75.0, 20.0, 150.0, False),
            ("tube_copies", "tube-copies", 2, 1, 8, True),
            ("tube_tilt", "tube-tilt", 18.0, 0.0, 30.0, False),
            ("tube_turn", "tube-turn", 25.0, 0.0, 60.0, False),
            ("tube_spin", "tube-spin", 4.0, -180.0, 180.0, False),
            ("tube_roll_wobble", "tube-roll-wobble", 6.0, 0.0, 45.0, False),
            ("tube_fog", "tube-fog", 6.0, 0.1, 60.0, False),
            ("tube_static", "tube-static", 6.0, 0.0, 30.0, False),
            ("tube_audio_window", "tube-audio-window", 10.0, 0.1, 120.0, False),
            ("tube_texture", "tube-texture", 640, 128, 3840, True),
        )
        for key, cli, default, low, high, whole in tube_values:
            value = _num(body, key, default, lo=low, hi=high, integer=whole)
            flag(cli, str(value) if whole else f"{value:g}")
    elif effect == "glitch":
        glitch_values = (
            ("radial", "radial", 9.0, 0.0, 128.0, False),
            ("drift", "drift", 2.5, 0.0, 64.0, False),
            ("glitch_mix", "glitch-mix", 1.0, 0.0, 1.0, False),
            ("center_x", "center-x", 0.5, 0.0, 1.0, False),
            ("center_y", "center-y", 0.5, 0.0, 1.0, False),
            ("carry", "carry", 0.2, 0.0, 2.0, False),
            ("drag", "drag", 0.45, 0.0, 0.98, False),
            ("drag_decay", "drag-decay", 0.82, 0.0, 1.0, False),
            ("power", "power", 1.0, 0.01, 8.0, False),
            ("wobble", "wobble", 0.0, 0.0, 1.0, False),
            ("wobble_speed", "wobble-speed", 0.05, 0.0, 1.0, False),
            ("max_mv", "max-mv", 48.0, 1.0, 512.0, False),
            ("reset_every", "reset-every", 0, 0, 1200, True),
        )
        for key, cli, default, low, high, whole in glitch_values:
            value = _num(body, key, default, lo=low, hi=high, integer=whole)
            flag(cli, str(value) if whole else f"{value:g}")
        flag("codec", _choice(body, "codec", ("mpeg4", "mpeg2video"),
                              "mpeg4", error="bad_value"))
        flag("qscale", str(int(_num(body, "qscale", 2, lo=1, hi=31,
                                   integer=True))))
        if _bool(body, "allow_p_intra"):
            flag("allow-p-intra")
    else:
        flag("crossfade", f"{_num(body, 'crossfade', 1.2, lo=0.0, hi=30.0):g}")
        flag("zoom", f"{_num(body, 'zoom', 1.5, lo=1.0, hi=8.0):g}")

    if not _bool(body, "audio", True):
        flag("no-audio")
    if _bool(body, "verbose"):
        flag("verbose")
    if _bool(body, "keep_temp"):
        flag("keep-temp")
    if _bool(body, "no_download"):
        flag("no-download")
    if _bool(body, "allow_keyframes"):
        flag("allow-keyframes")
    for key, cli in (
        ("ffglitch_dir", "ffglitch-dir"),
        ("ffmpeg", "ffmpeg"),
        ("ffprobe", "ffprobe"),
        ("temp_dir", "temp-dir"),
    ):
        value = _text(body, key)
        if value:
            flag(cli, value)
    if _bool(body, "preview"):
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
    page = page.replace("__DEFAULT_OUTPUT__", "vidOZapper.mp4")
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
        description="Pannello web locale per vidOZapper.")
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
