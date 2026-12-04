#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Effetto "tubo": i video diventano le pareti di un cilindro in cui si cade.

Il rendering e' per-frame in numpy + OpenCV: ogni anello del tubo e' una
sezione video avvolta a 360 gradi, la camera scende lungo l'asse e gli anelli
si allargano verso i bordi dello schermo, mentre la nebbia mangia il fondo.
Non serve FFglitch: solo FFmpeg (decodifica/encoding) e numpy/OpenCV.
"""

from __future__ import annotations

import math
import random
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence


def log(msg: str) -> None:
    print(f"[vidOZapper] {msg}", flush=True)


def _write_all(stream, data: bytes) -> None:
    view = memoryview(data)
    while view:
        written = stream.write(view)
        if not written:
            raise RuntimeError("scrittura verso l'encoder interrotta")
        view = view[written:]


@dataclass
class TubeParams:
    width: int
    height: int
    fps: float
    duration: float
    speed: float = 0.5        # caduta, in raggi al secondo
    band: float = 1.4         # altezza di un anello, in raggi
    gap: float = 0.25         # spazio vuoto tra due anelli (frazione di band)
    fov: float = 75.0         # campo visivo verticale
    copies: int = 2           # quante copie del frame girano attorno al tubo
    spin: float = 4.0         # rollio continuo della camera, gradi/secondo
    tilt: float = 18.0        # quanto la camera alza/abbassa lo sguardo (gradi)
    turn: float = 25.0        # quanto la camera gira a destra/sinistra (gradi)
    roll_wobble: float = 6.0  # oscillazione del rollio (gradi)
    fog: float = 6.0          # distanza della nebbia, in raggi
    fog_power: float = 1.3
    static_distance: float = 6.0   # statico di fondo, in raggi (0 = spento)
    seed: int = 0
    direction: str = "forward"
    audio_window: float = 10.0     # sovrapposizione audio, secondi
    texture_width: int = 640
    crf: float = 18.0
    preset: str = "veryfast"
    audio_bitrate: str = "192k"
    verbose: bool = False

    @property
    def period(self) -> float:
        return self.band * (1.0 + max(0.0, self.gap))

    @property
    def depth_max(self) -> float:
        return max(2.0, self.fog * 1.5)


# ---------------------------------------------------------------------------
# Lettura dei frame dei sorgenti
# ---------------------------------------------------------------------------

class FrameReader:
    """Decodifica un sorgente in raw RGB della dimensione della texture."""

    def __init__(self, ffmpeg: Path, source: object, start: float,
                 tw: int, th: int, fps: float, seconds: float):
        self.ffmpeg = str(ffmpeg)
        self.source = str(source.path)
        self.start = max(0.0, float(start))
        self.tw = tw
        self.th = th
        self.fps = fps
        self.seconds = max(1.0, float(seconds))
        self.nbytes = tw * th * 3
        self._cw, self._ch = self._crop_size(source, tw, th)
        self.proc: Optional[subprocess.Popen] = None
        self._spawn()

    @staticmethod
    def _crop_size(source: object, tw: int, th: int) -> tuple[int, int]:
        sw = max(2, int(getattr(source, "width", tw)))
        sh = max(2, int(getattr(source, "height", th)))
        wanted = tw / float(th)
        cw, ch = sw, int(round(sw / wanted))
        if ch > sh:
            ch = sh
            cw = int(round(sh * wanted))
        cw = max(2, min(sw, cw))
        ch = max(2, min(sh, ch))
        if cw % 2:
            cw -= 1
        if ch % 2:
            ch -= 1
        return cw, ch

    def _spawn(self) -> None:
        vf = (
            f"crop={self._cw}:{self._ch}:"
            f"(iw-{self._cw})/2:(ih-{self._ch})/2,"
            f"scale={self.tw}:{self.th}:flags=bilinear,setsar=1"
        )
        cmd = [
            self.ffmpeg, "-hide_banner", "-loglevel", "error",
            "-ss", f"{self.start:.3f}", "-i", self.source,
            "-t", f"{self.seconds + 2.0:.3f}", "-an",
            "-vf", vf, "-r", f"{self.fps:g}",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1",
        ]
        self.proc = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        )

    def _read_exact(self, size: int) -> bytes:
        if self.proc is None or self.proc.stdout is None:
            return b""
        chunks: list[bytes] = []
        got = 0
        while got < size:
            chunk = self.proc.stdout.read(size - got)
            if not chunk:
                break
            chunks.append(chunk)
            got += len(chunk)
        return b"".join(chunks)

    def read(self):
        if self.proc is None or self.proc.stdout is None:
            return None
        data = self._read_exact(self.nbytes)
        if len(data) < self.nbytes:
            # clip finito prima del previsto: riparte dall'inizio
            self.close()
            self._spawn()
            data = self._read_exact(self.nbytes)
        if len(data) < self.nbytes:
            return None
        import numpy as np
        return np.frombuffer(data, dtype=np.uint8).reshape(
            self.th, self.tw, 3).copy()

    def close(self) -> None:
        if self.proc is not None:
            try:
                if self.proc.stdout:
                    self.proc.stdout.close()
            except OSError:
                pass
            try:
                self.proc.kill()
            except OSError:
                pass
            try:
                self.proc.wait(timeout=2)
            except Exception:
                pass
            self.proc = None


# ---------------------------------------------------------------------------
# Scelta dei canali per gli anelli
# ---------------------------------------------------------------------------

class RingResolver:
    """Sceglie sorgente e punto di partenza per ogni anello.

    Deterministico: lo stesso indice produce sempre lo stesso video, cosi'
    audio e video possono essere costruiti in passaggi separati.
    """

    def __init__(self, infos: Sequence[object], seed: int, min_clip: float):
        self.infos = list(infos)
        self.seed = int(seed)
        self.min_clip = max(2.0, float(min_clip))
        self.cache: dict[int, tuple[object, float]] = {}

    def _pick(self, i: int) -> tuple[object, float]:
        rng = random.Random((self.seed * 1000003 + i * 7919) & 0xFFFFFFFF)
        avoid = set()
        for j in range(max(0, i - 3), i):
            try:
                avoid.add(self.resolve(j)[0].path)
            except Exception:
                pass
        pool = [s for s in self.infos
                if s.path not in avoid and s.duration >= self.min_clip + 1.0]
        if not pool:
            pool = [s for s in self.infos if s.duration >= 4.0] or self.infos
        source = rng.choice(pool)
        span = max(0.0, source.duration - min(self.min_clip, source.duration) - 0.5)
        start = rng.uniform(0.0, span) if span > 0 else 0.0
        return source, start

    def resolve(self, i: int) -> tuple[object, float]:
        if i in self.cache:
            return self.cache[i]
        value = self._pick(i)
        self.cache[i] = value
        return value

    def window(self, first: int, last: int) -> list[tuple[int, object, float]]:
        out = []
        for i in range(first, last + 1):
            source, start = self.resolve(i)
            out.append((i, source, start))
        return out


# ---------------------------------------------------------------------------
# Geometria e rendering
# ---------------------------------------------------------------------------

def _prepare_grid(params: TubeParams):
    """Coordinate dei pixel in spazio camera (x a destra, y in alto)."""
    import numpy as np

    w, h = params.width, params.height
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    xs = (np.arange(w, dtype=np.float32) - cx)[None, :]
    ys = (cy - np.arange(h, dtype=np.float32))[:, None]
    focal = (h / 2.0) / math.tan(math.radians(params.fov) / 2.0)
    return xs, ys, focal


def _make_phases(seed: int) -> tuple[float, ...]:
    rng = random.Random((int(seed) * 2654435761) & 0xFFFFFFFF)
    return tuple(rng.uniform(0.0, 2.0 * math.pi) for _ in range(6))


def _camera_angles(params: TubeParams, t: float,
                   phases: Sequence[float]) -> tuple[float, float, float]:
    """Pitch, yaw e roll della camera, in radianti, lenti e deterministici."""
    p1, p2, p3, p4, p5, _ = phases
    # la camera guarda soprattutto in alto: oscilla attorno a un'inclinazione
    # positiva, non resta mai incollata al fondo del tunnel.
    tilt = params.tilt * (0.35 + 0.65 * (
        0.62 * math.sin(2.0 * math.pi * t / 19.0 + p1)
        + 0.38 * math.sin(2.0 * math.pi * t / 31.0 + p2)))
    turn = params.turn * (
        0.60 * math.sin(2.0 * math.pi * t / 23.0 + p3)
        + 0.40 * math.sin(2.0 * math.pi * t / 37.0 + p4))
    roll = (math.radians(params.spin) * t
            + math.radians(params.roll_wobble)
            * math.sin(2.0 * math.pi * t / 29.0 + p5))
    return math.radians(tilt), math.radians(turn), roll


def _camera_basis(pitch: float, yaw: float,
                  roll: float) -> tuple[tuple[float, float, float], ...]:
    """Basi right/up/forward nel mondo: roll, poi pitch, poi yaw."""
    cp, sp = math.cos(pitch), math.sin(pitch)
    cr, sr = math.cos(roll), math.sin(roll)
    cy, sy = math.cos(yaw), math.sin(yaw)

    rr = (cr, sr, 0.0)
    ur = (-sr, cr, 0.0)
    fr = (0.0, 0.0, 1.0)

    fp = (fr[0] * cp + ur[0] * sp,
          fr[1] * cp + ur[1] * sp,
          fr[2] * cp + ur[2] * sp)
    up = (-fr[0] * sp + ur[0] * cp,
          -fr[1] * sp + ur[1] * cp,
          -fr[2] * sp + ur[2] * cp)

    def ry(v):
        return (v[0] * cy + v[2] * sy, v[1], -v[0] * sy + v[2] * cy)

    return ry(rr), ry(up), ry(fp)


def _ray_maps(grid, basis):
    """Profondita' assiale e angolo sul cilindro per ogni pixel."""
    import numpy as np

    xs, ys, focal = grid
    r, u, f = basis
    ax = r[0] * xs + u[0] * ys + f[0] * focal
    ay = r[1] * xs + u[1] * ys + f[1] * focal
    az = r[2] * xs + u[2] * ys + f[2] * focal
    rad2 = ax * ax + ay * ay
    inv = 1.0 / np.sqrt(np.maximum(rad2, 1e-9))
    depth = inv * az
    angle = np.arctan2(ay, ax)
    return depth, angle


def _draw_ring(out, texture, params: TubeParams, z0: float, z1: float,
               z_abs, depth, angle, far_limit: float) -> None:
    import numpy as np
    import cv2

    mask = ((z_abs >= z0) & (z_abs < z1)
            & (depth > 0.0) & (depth <= far_limit))
    if not mask.any():
        return
    rows = np.flatnonzero(mask.any(axis=1))
    cols = np.flatnonzero(mask.any(axis=0))
    if rows.size == 0 or cols.size == 0:
        return
    y0, y1 = int(rows[0]), int(rows[-1]) + 1
    x0, x1 = int(cols[0]), int(cols[-1]) + 1
    m = mask[y0:y1, x0:x1]

    v = (z1 - z_abs[y0:y1, x0:x1]) / max(1e-6, params.band)
    np.clip(v, 0.0, 1.0, out=v)
    th = angle[y0:y1, x0:x1]

    copies = max(1, int(params.copies))
    x = th * (copies / (2.0 * math.pi))
    if copies >= 2:
        u = 1.0 - np.abs(np.mod(x, 2.0) - 1.0)
    else:
        u = np.mod(x, 1.0)

    tw, th_tex = texture.shape[1], texture.shape[0]
    mapx = (u * (tw - 1)).astype(np.float32, copy=False)
    mapy = (v * (th_tex - 1)).astype(np.float32, copy=False)
    sampled = cv2.remap(texture, mapx, mapy, cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_REFLECT)
    cv2.copyTo(sampled, m.view(np.uint8), out[y0:y1, x0:x1])


def _fog_map(params: TubeParams, depth):
    import numpy as np

    d = np.maximum(depth, 0.0)
    fog = 1.0 / (1.0 + (d / max(0.1, params.fog)) ** params.fog_power)
    return np.clip(fog * 255.0, 0, 255).astype(np.uint8)


def _static_alpha(params: TubeParams, grid, basis, depth):
    """Macchia di statico sul fondo, ancorata al punto di fuga del tubo."""
    import numpy as np

    xs, ys, focal = grid
    h, w = params.height, params.width
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    r, u, f = basis

    # proiezione della direzione dell'asse (+z) sullo schermo
    if f[2] > 1e-3:
        px = cx + focal * r[2] / f[2]
        py = cy - focal * u[2] / f[2]
    else:
        px, py = cx, cy

    radius = 0.20 * h * min(1.6, max(
        0.55, params.static_distance / 6.0))
    px = float(np.clip(px, radius * 0.55, w - 1.0 - radius * 0.55))
    py = float(np.clip(py, radius * 0.55, h - 1.0 - radius * 0.55))

    yy = np.arange(h, dtype=np.float32)[:, None] - py
    xx = np.arange(w, dtype=np.float32)[None, :] - px
    rr = np.sqrt(xx * xx + yy * yy)
    t = np.clip(1.0 - rr / radius, 0.0, 1.0)
    alpha = t * t * (3.0 - 2.0 * t)

    # resta sul fondo: sui muri vicini si attenua, ma non sparisce mai
    gate = np.clip((depth - 0.35 * params.static_distance)
                   / max(0.1, 0.65 * params.static_distance), 0.0, 1.0)
    gate = gate * gate * (3.0 - 2.0 * gate)
    alpha *= 0.30 + 0.70 * gate
    alpha[depth <= 0.0] = 0.0
    return alpha


def _draw_static(out, params: TubeParams, alpha, fi: int) -> None:
    """Rumore TV sul fondo del tunnel, sempre lontano e mai raggiunto."""
    import numpy as np

    mask = alpha > 0.0
    if not mask.any():
        return
    rows = np.flatnonzero(mask.any(axis=1))
    cols = np.flatnonzero(mask.any(axis=0))
    if rows.size == 0 or cols.size == 0:
        return
    y0, y1 = int(rows[0]), int(rows[-1]) + 1
    x0, x1 = int(cols[0]), int(cols[-1]) + 1
    a = alpha[y0:y1, x0:x1].astype(np.float32)[..., None]

    rng = np.random.default_rng(
        (int(params.seed) * 1000003 + fi * 7919) & 0xFFFFFFFF)
    noise = rng.integers(0, 256, (y1 - y0, x1 - x0),
                         dtype=np.uint8).astype(np.float32)
    yy = np.arange(y0, y1, dtype=np.int32)[:, None]
    noise *= (0.86 + 0.14 * ((yy + fi) % 2)).astype(np.float32)
    # una banda chiara che scorre lentamente, come una TV fuori sintonia
    band = 0.10 * np.cos((yy - fi * 1.7) * (2.0 * math.pi / 37.0))
    noise += band.astype(np.float32) * 80.0
    tint = np.array([0.90, 0.97, 1.0], dtype=np.float32)
    static = np.clip(noise[..., None] * tint, 0, 255)

    base = out[y0:y1, x0:x1].astype(np.float32)
    out[y0:y1, x0:x1] = np.clip(
        base * (1.0 - a) + static * a, 0, 255).astype(np.uint8)


def far_limit(params: TubeParams) -> float:
    """Distanza massima disegnata: oltre c'e' lo statico (o la nebbia)."""
    if params.static_distance > 0:
        return params.static_distance + max(
            0.35, 0.25 * params.static_distance)
    return params.depth_max


def render_tube(params: TubeParams, infos: Sequence[object], ffmpeg: Path,
                output: Path, audio: Optional[Path],
                work: Path) -> None:
    import numpy as np
    import cv2

    if params.duration <= 0:
        raise ValueError("la modalita' tube richiede una durata positiva")
    output.parent.mkdir(parents=True, exist_ok=True)

    far = far_limit(params)
    lifetime = (far + params.band + 2.0 * params.period) / max(
        0.05, params.speed) + 6.0
    resolver = RingResolver(infos, params.seed, min_clip=lifetime)
    grid = _prepare_grid(params)
    phases = _make_phases(params.seed)

    # dimensione texture: mantiene i pixel quadrati sulla parete
    wall_aspect = (2.0 * math.pi / max(1, params.copies)) / max(0.1, params.band)
    tw = max(64, int(params.texture_width))
    th = max(2, int(round(tw / max(0.2, wall_aspect))))

    nframes = max(1, int(round(params.duration * params.fps)))
    total_z = params.speed * params.duration

    cmd: list[object] = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{params.width}x{params.height}",
        "-r", f"{params.fps:g}", "-i", "pipe:0",
    ]
    if audio is not None:
        cmd += ["-i", str(audio)]
    cmd += ["-map", "0:v:0"]
    if audio is not None:
        cmd += ["-map", "1:a:0", "-c:a", "aac",
                "-b:a", params.audio_bitrate, "-shortest"]
    else:
        cmd += ["-an"]
    cmd += [
        "-c:v", "libx264", "-preset", params.preset, "-crf", str(params.crf),
        "-pix_fmt", "yuv420p", "-t", f"{params.duration:.3f}",
        "-movflags", "+faststart", str(output),
    ]

    log(f"rendering tubo: {nframes} frame, {params.width}x{params.height} "
        f"@ {params.fps:g}fps")
    log(f"  caduta {params.speed}R/s, anello {params.band}R, "
        f"nebbia {params.fog}R, rollio {params.spin:g} deg/s")
    log(f"  camera: tilt +/-{params.tilt:g}deg, turn +/-{params.turn:g}deg, "
        f"statico a {params.static_distance:g}R")

    err_path = work / "tube_encode.log"
    err_file = open(err_path, "wb")
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                           stderr=err_file)

    rings: dict[int, tuple[FrameReader, object]] = {}
    bg = np.array([8, 10, 16], dtype=np.uint8)
    out = np.zeros((params.height, params.width, 3), dtype=np.uint8)
    try:
        for fi in range(nframes):
            t = fi / params.fps
            if params.direction == "backward":
                cam_z = max(0.0, total_z - params.speed * t)
            else:
                cam_z = params.speed * t

            pitch, yaw, roll = _camera_angles(params, t, phases)
            basis = _camera_basis(pitch, yaw, roll)
            depth, angle = _ray_maps(grid, basis)
            z_abs = cam_z + depth

            first = max(0, int(math.floor(cam_z / params.period)) - 1)
            last = int(math.floor((cam_z + far) / params.period)) + 1

            for i in range(first, last + 1):
                if i not in rings:
                    source, start = resolver.resolve(i)
                    reader = FrameReader(
                        ffmpeg, source, start, tw, th, params.fps, lifetime)
                    rings[i] = (reader, source)

            for i in list(rings):
                if i < first - 1 or i > last + 1:
                    rings.pop(i)[0].close()

            frames: dict[int, object] = {}
            for i in sorted(rings):
                frame = rings[i][0].read()
                if frame is not None:
                    frames[i] = frame

            out[:] = bg
            for i in sorted(frames):
                z0 = i * params.period
                _draw_ring(out, frames[i], params, z0, z0 + params.band,
                           z_abs, depth, angle, far)

            fog = _fog_map(params, depth).astype(np.float32) * (1.0 / 255.0)
            out[...] = np.clip(
                out.astype(np.float32) * fog[..., None], 0, 255).astype(np.uint8)

            if params.static_distance > 0:
                alpha = _static_alpha(params, grid, basis, depth)
                _draw_static(out, params, alpha, fi)

            try:
                _write_all(enc.stdin, out.tobytes())  # type: ignore[arg-type]
            except (BrokenPipeError, OSError):
                raise RuntimeError("encoder FFmpeg interrotto durante il render")

            if fi % max(1, int(params.fps * 10)) == 0 and fi:
                log(f"  {t:6.1f}s / {params.duration:.1f}s")
    finally:
        for reader, _ in rings.values():
            reader.close()
        if enc.stdin is not None:
            try:
                enc.stdin.close()
            except OSError:
                pass
        enc.wait()
        err_file.close()

    if enc.returncode != 0:
        tail = ""
        try:
            tail = err_path.read_text(encoding="utf-8", errors="replace")[-1200:]
        except OSError:
            pass
        raise RuntimeError(f"encoder FFmpeg fallito (exit {enc.returncode}):\n{tail}")
    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError(f"export fallito: {output} non esiste o e' vuoto")


# ---------------------------------------------------------------------------
# Audio
# ---------------------------------------------------------------------------

def _read_wav(path: Path):
    import numpy as np

    with wave.open(str(path), "rb") as wf:
        channels = wf.getnchannels()
        width = wf.getsampwidth()
        rate = wf.getframerate()
        data = wf.readframes(wf.getnframes())
    if width != 2 or rate != 48000:
        raise RuntimeError(f"audio inatteso in {path.name}")
    samples = np.frombuffer(data, dtype=np.int16)
    if channels >= 2:
        samples = samples.reshape(-1, channels)[:, :2]
    else:
        samples = samples[:, None].repeat(2, axis=1)
    return samples.astype(np.float32) / 32768.0


def _extract_audio(ffmpeg: Path, source: object, offset: float,
                   seconds: float, wav: Path) -> None:
    common = [str(ffmpeg), "-hide_banner", "-loglevel", "error", "-y"]
    if getattr(source, "has_audio", False):
        cmd = common + [
            "-ss", f"{max(0.0, offset):.3f}", "-i", str(source.path),
            "-t", f"{max(0.05, seconds):.3f}", "-vn",
            "-af", "aresample=48000:async=1:first_pts=0,apad,"
                   "aformat=sample_fmts=s16:channel_layouts=stereo",
            "-c:a", "pcm_s16le", str(wav),
        ]
    else:
        cmd = common + [
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-t", f"{max(0.05, seconds):.3f}",
            "-c:a", "pcm_s16le", str(wav),
        ]
    proc = subprocess.run(cmd, stdout=subprocess.DEVNULL,
                          stderr=subprocess.PIPE)
    if proc.returncode != 0:
        raise RuntimeError(
            "audio del tubo: ffmpeg ha fallito su "
            f"{source.path.name} "
            f"({proc.stderr.decode('utf-8', 'replace')[-400:]})")


def _ring_audio(ffmpeg: Path, source: object, start: float, offset: float,
                seconds: float, work: Path, tag: str):
    import numpy as np

    if not getattr(source, "has_audio", False):
        return None
    remain = max(0.0, seconds)
    off = max(0.0, offset)
    duration = max(0.5, float(getattr(source, "duration", 0.0)))
    parts = []
    guard = 0
    while remain > 0.02 and guard < 6:
        if off >= duration - 0.05:
            off = max(0.0, min(start, duration - 0.1))
        take = min(remain, max(0.05, duration - off))
        wav = work / f"tube_aud_{tag}_{len(parts)}.wav"
        _extract_audio(ffmpeg, source, off, take, wav)
        parts.append(_read_wav(wav))
        off += take
        remain -= take
        guard += 1
    if not parts:
        return None
    audio = np.concatenate(parts, axis=0)
    need = int(round(seconds * 48000))
    if len(audio) < need:
        audio = np.pad(audio, ((0, need - len(audio)), (0, 0)))
    return audio[:need]


def build_tube_audio(params: TubeParams, infos: Sequence[object],
                     ffmpeg: Path, work: Path, out_wav: Path) -> Optional[Path]:
    """Mixa l'audio degli anelli visibili: 3-4 voci che si sovrappongono."""
    import numpy as np

    if params.duration <= 0:
        return None
    rate = 48000
    window = max(1.0, params.audio_window)
    speed = max(0.05, float(params.speed))
    period = params.period
    band = params.band
    total_z = speed * params.duration
    far = far_limit(params)
    lead = far + 2.0 * period
    lifetime = (far + band + 2.0 * period) / speed + 6.0
    resolver = RingResolver(infos, params.seed, min_clip=lifetime)

    events: list[tuple[int, float]] = []
    if params.direction == "backward":
        i_hi = int(math.ceil((total_z + band / 2.0 + window) / period)) + 2
        for i in range(0, i_hi + 1):
            tc = (total_z - (i * period + band / 2.0)) / speed
            events.append((i, tc))
    else:
        i_hi = int(math.ceil(
            (speed * params.duration + band / 2.0 + window) / period)) + 2
        for i in range(0, i_hi + 1):
            tc = (i * period + band / 2.0) / speed
            events.append((i, tc))

    nsamp = max(1, int(round(params.duration * rate)))
    mix = np.zeros((nsamp, 2), dtype=np.float32)
    used = 0
    for i, tc in events:
        t0 = max(0.0, tc - window / 2.0)
        t1 = min(params.duration, tc + window / 2.0)
        if t1 - t0 < 0.05:
            continue
        source, start = resolver.resolve(i)
        if not getattr(source, "has_audio", False):
            continue
        if params.direction == "backward":
            t_spawn = max(0.0, (total_z - (i + 2) * period) / speed)
        else:
            t_spawn = max(0.0, (i * period - lead) / speed)
        offset = max(0.0, start + (t0 - t_spawn))
        audio = _ring_audio(ffmpeg, source, start, offset, t1 - t0,
                            work, f"{i:03d}")
        if audio is None:
            continue
        s0 = int(round(t0 * rate))
        n = min(len(audio), nsamp - s0)
        if n <= 0:
            continue
        times = t0 + np.arange(n, dtype=np.float32) / rate
        weight = 0.5 * (1.0 + np.cos(
            2.0 * math.pi * (times - tc) / window))
        np.clip(weight, 0.0, 1.0, out=weight)
        mix[s0:s0 + n] += audio[:n] * weight[:, None]
        used += 1

    if used == 0:
        return None
    fade = min(int(0.25 * rate), nsamp // 2)
    if fade > 0:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]
        mix[:fade] *= ramp
        mix[-fade:] *= ramp[::-1]
    peak = float(np.max(np.abs(mix)))
    if peak > 0.95:
        mix *= 0.95 / peak
    data = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(data.tobytes())
    log(f"audio del tubo: {used} anelli mixati insieme")
    return out_wav


def tube_dry_report(params: TubeParams, infos: Sequence[object],
                    ffmpeg: Path, output: Path) -> None:
    far = far_limit(params)
    lifetime = (far + params.band + 2.0 * params.period) / max(
        0.05, params.speed) + 6.0
    resolver = RingResolver(infos, params.seed, min_clip=lifetime)
    log("DRY RUN: nessun file verra' renderizzato")
    log(f"tubo: {params.duration:.1f}s, {params.width}x{params.height} "
        f"@ {params.fps:g}fps, caduta {params.speed}R/s")
    log(f"camera: tilt +/-{params.tilt:g}deg, turn +/-{params.turn:g}deg, "
        f"rollio {params.spin:g}deg/s")
    if params.static_distance > 0:
        log(f"statico di fondo a {params.static_distance:g}R "
            f"(mai raggiunto), visibile fino a {far:g}R")
    log(f"audio: mix di anelli con finestra {params.audio_window:g}s")
    total = int(math.ceil((params.speed * params.duration + far) /
                          params.period)) + 2
    log("primi anelli del tubo (indice, canale, inizio):")
    for i, source, start in resolver.window(0, min(total, 12)):
        name = source.path.name
        if len(name) > 56:
            name = name[:53] + "..."
        log(f"  {i:03d}. {name:<56} start={start:7.2f}s")
    log(f"  ... fino all'indice {total} circa")
    log(f"comando di encoding finale: {ffmpeg} ... {output}")
