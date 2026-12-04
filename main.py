#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
zapping_pozzo -- genera un video "zapping nel pozzo infinito" con FFglitch.

Pipeline (default, effetto glitch):
  1. sceglie N segmenti casuali dai video in --input-dir;
  2. li normalizza (stessa risoluzione / fps / pixel format);
  3. li concatena e li ricodifica in un unico GOP MPEG-4/MPEG-2
     (un solo I-frame iniziale, solo P-frame, motion vector forzati);
  4. applica scripts/zapping_pozzo.js con ffedit per deformare i motion
     vector forward in un flusso radiale dal punto di fuga;
  5. esporta un MP4 H.264 (libx264, yuv420p) con audio opzionale.

Con --effect morph la pipeline diventa: normalizzazione, dissolvenze
incrociate tra i segmenti (xfade) e zoom radiale continuo (zoompan), senza
FFglitch e senza datamosh.

Con --effect tube il video viene disegnato per-frame in Python: un cilindro
con i canali avvolti sulle pareti e la camera che cade lungo l'asse.

Uso tipico:
  python main.py --input-dir ./videos --min-sec 20 --max-sec 40 \
      --output zapping_pozzo.mp4

Solo standard library (Python 3.9+). FFglitch viene scaricato in
tools/ffglitch se non viene trovato nel PATH.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional, Sequence

# ---------------------------------------------------------------------------
# Costanti
# ---------------------------------------------------------------------------

FFGLITCH_VERSION = "0.10.2"
FFGLITCH_BASE = "https://ffglitch.org/pub/bin"

PROJECT_DIR = Path(__file__).resolve().parent
LOCAL_TOOLS = PROJECT_DIR / "tools" / "ffglitch"
SCRIPT_JS = PROJECT_DIR / "scripts" / "zapping_pozzo.js"

VIDEO_EXTS = {
    ".mp4", ".m4v", ".mkv", ".webm", ".mov", ".avi", ".ts", ".m2ts",
    ".mpg", ".mpeg", ".flv", ".wmv", ".ogv", ".3gp", ".vob",
}

X264_PRESETS = (
    "ultrafast", "superfast", "veryfast", "faster", "fast",
    "medium", "slow", "slower", "veryslow", "placebo",
)

# I nomi dei file sorgente possono contenere emoji: evita crash su console
# Windows con codifica cp1252 sostituendo i caratteri non rappresentabili.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(errors="replace")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass


# ---------------------------------------------------------------------------
# Log e comandi
# ---------------------------------------------------------------------------

def log(msg: str) -> None:
    print(f"[zapping] {msg}", flush=True)


def die(msg: str, code: int = 1) -> "None":
    print(f"[errore] {msg}", file=sys.stderr, flush=True)
    raise SystemExit(code)


def run(cmd: Sequence[object], *, cwd: Optional[Path] = None,
        verbose: bool = False, combine_output: bool = True) -> str:
    """Esegue un comando. Restituisce stdout (+stderr se combine_output)."""
    argv = [str(c) for c in cmd]
    if verbose:
        log("$ " + format_cmd(argv))
    proc = subprocess.run(
        argv,
        cwd=str(cwd) if cwd else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT if combine_output else subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    out = (proc.stdout or "").strip()
    err = "" if combine_output else (proc.stderr or "").strip()
    if proc.returncode != 0:
        combined = "\n".join(part for part in (out, err) if part)
        if combined:
            tail = "\n".join(combined.splitlines()[-40:])
            log("output del comando:\n" + tail)
        raise RuntimeError(
            f"comando fallito (exit {proc.returncode}): {argv[0]}"
        )
    return out


def format_cmd(cmd: Sequence[object]) -> str:
    parts = []
    for c in cmd:
        s = str(c)
        parts.append(f'"{s}"' if (" " in s or "\t" in s) else s)
    return " ".join(parts)


def human_size(num_bytes: int) -> str:
    value = float(num_bytes)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if value < 1024.0 or unit == "GiB":
            return f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{num_bytes} B"


# ---------------------------------------------------------------------------
# Ricerca / download dipendenze
# ---------------------------------------------------------------------------

def _exe_names(name: str) -> list[str]:
    if os.name == "nt":
        return [name + ".exe", name]
    return [name]


def find_tool(name: str, *, explicit: Optional[Path] = None,
              search_dirs: Iterable[Path] = (),
              env_names: Iterable[str] = ()) -> Optional[Path]:
    """Cerca un eseguibile: path esplicito, variabili d'ambiente, cartelle, PATH."""
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    for env in env_names:
        value = os.environ.get(env)
        if value:
            candidates.append(Path(value).expanduser())
    for folder in search_dirs:
        folder = Path(folder)
        for exe in _exe_names(name):
            candidates.append(folder / exe)

    for cand in candidates:
        if cand.is_dir():
            for exe in _exe_names(name):
                inner = cand / exe
                if inner.is_file():
                    return inner.resolve()
        elif cand.is_file():
            return cand.resolve()

    found = shutil.which(name)
    if found:
        return Path(found).resolve()
    return None


def find_in_tree(root: Path, name: str) -> Optional[Path]:
    wanted = set(_exe_names(name))
    for path in root.rglob("*"):
        if path.is_file() and path.name in wanted:
            return path
    return None


def download_file(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(
        url, headers={"User-Agent": f"zapping-pozzo/{FFGLITCH_VERSION}"}
    )
    log(f"scarico {url}")
    with urllib.request.urlopen(req, timeout=120) as response, \
            open(dest, "wb") as handle:
        shutil.copyfileobj(response, handle)
    log(f"scaricati {human_size(dest.stat().st_size)} in {dest}")


def extract_archive(archive: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    if zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(dest)
        return

    # .7z (Linux arm64): prima py7zr, poi 7-Zip di sistema.
    try:
        import py7zr  # type: ignore
    except ImportError:
        py7zr = None
    if py7zr is not None:
        with py7zr.SevenZipFile(archive) as zf:  # type: ignore[attr-defined]
            zf.extractall(dest)
        return

    seven = (shutil.which("7z") or shutil.which("7za")
             or shutil.which("7zr"))
    if not seven:
        die(
            "archivio .7z non supportato: installa 'py7zr' (pip install py7zr) "
            "oppure 7-Zip e riprova."
        )
    run([seven, "x", "-y", f"-o{dest}", str(archive)])


def ffglitch_asset() -> tuple[str, str]:
    """Restituisce (url, estensione) per la piattaforma corrente."""
    system = platform.system().lower()
    machine = platform.machine().lower()

    if machine in ("amd64", "x86_64", "x64"):
        arch = "x86_64"
    elif machine in ("arm64", "aarch64"):
        arch = "aarch64"
    else:
        die(f"architettura non supportata: {platform.machine()}")

    v = FFGLITCH_VERSION
    if system == "windows":
        if arch != "x86_64":
            die("FFglitch per Windows e' distribuito solo per x86_64.")
        return (f"{FFGLITCH_BASE}/win64/ffglitch-{v}-windows-x86_64.zip",
                "zip")
    if system == "darwin":
        if arch == "x86_64":
            return (f"{FFGLITCH_BASE}/mac64/ffglitch-{v}-macos-x86_64.zip",
                    "zip")
        return (f"{FFGLITCH_BASE}/macos-aarch64/"
                f"ffglitch-{v}-macos-aarch64.zip", "zip")
    if system == "linux":
        if arch == "x86_64":
            return (f"{FFGLITCH_BASE}/linux64/"
                    f"ffglitch-{v}-linux-x86_64.zip", "zip")
        return (f"{FFGLITCH_BASE}/linux-aarch64/"
                f"ffglitch-{v}-linux-aarch64.7z", "7z")

    die(f"sistema operativo non supportato: {platform.system()}")


def ensure_ffglitch(args: argparse.Namespace) -> tuple[Path, Path]:
    search: list[Path] = []
    if args.ffglitch_dir:
        custom = Path(args.ffglitch_dir).expanduser()
        if not custom.exists():
            die(f"--ffglitch-dir non esiste: {custom}")
        search.append(custom)
    search.append(LOCAL_TOOLS)

    ffedit = find_tool("ffedit", search_dirs=search)
    ffgac = find_tool("ffgac", search_dirs=search)
    if ffedit and ffgac:
        log(f"FFglitch: {ffedit.parent}")
        return ffedit, ffgac

    if args.dry_run:
        log("FFglitch non trovato (dry-run: salto il download)")
        return ffedit or Path("ffedit"), ffgac or Path("ffgac")

    if args.no_download:
        die(
            "ffedit/ffgac non trovati. Installa FFglitch e mettilo nel PATH, "
            f"oppure copialo in {LOCAL_TOOLS}, oppure usa --ffglitch-dir. "
            "Scarica da https://ffglitch.org/download/"
        )

    url, kind = ffglitch_asset()
    LOCAL_TOOLS.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ffglitch_dl_") as tmp:
        tmp_path = Path(tmp)
        archive = tmp_path / f"ffglitch.{kind}"
        download_file(url, archive)
        log(f"estraggo in {LOCAL_TOOLS}")
        extract_archive(archive, tmp_path / "pkg")

        copied = False
        for name in ("ffedit", "ffgac", "fflive", "qjs"):
            src = find_in_tree(tmp_path / "pkg", name)
            if not src:
                continue
            dst = LOCAL_TOOLS / src.name
            shutil.copy2(src, dst)
            if os.name != "nt":
                dst.chmod(dst.stat().st_mode | 0o755)
            copied = True
        if not copied:
            die("nessun eseguibile trovato nell'archivio FFglitch scaricato.")

    ffedit = find_tool("ffedit", search_dirs=[LOCAL_TOOLS])
    ffgac = find_tool("ffgac", search_dirs=[LOCAL_TOOLS])
    if not ffedit or not ffgac:
        die(
            "installazione FFglitch incompleta: ffedit/ffgac non trovati. "
            f"Controlla manualmente {LOCAL_TOOLS}."
        )
    return ffedit, ffgac


def ensure_ffmpeg(args: argparse.Namespace) -> tuple[Path, Path]:
    if args.ffmpeg and not Path(args.ffmpeg).expanduser().exists():
        die(f"--ffmpeg non esiste: {args.ffmpeg}")
    if args.ffprobe and not Path(args.ffprobe).expanduser().exists():
        die(f"--ffprobe non esiste: {args.ffprobe}")

    ffmpeg = find_tool(
        "ffmpeg",
        explicit=args.ffmpeg,
        search_dirs=[LOCAL_TOOLS],
        env_names=("FFMPEG",),
    )
    ffprobe = find_tool(
        "ffprobe",
        explicit=args.ffprobe,
        search_dirs=[LOCAL_TOOLS],
        env_names=("FFPROBE",),
    )

    if ffprobe is None and ffmpeg is not None:
        sibling = ffmpeg.with_name("ffprobe.exe" if os.name == "nt"
                                   else "ffprobe")
        if sibling.is_file():
            ffprobe = sibling

    if ffmpeg is None or ffprobe is None:
        missing = []
        if ffmpeg is None:
            missing.append("ffmpeg")
        if ffprobe is None:
            missing.append("ffprobe")
        die(
            f"mancano {', '.join(missing)}. Serve una build FFmpeg con libx264. "
            "Installa FFmpeg e mettilo nel PATH, oppure usa --ffmpeg/--ffprobe. "
            "Windows: https://www.gyan.dev/ffmpeg/builds/  |  "
            "macOS: brew install ffmpeg  |  Linux: apt install ffmpeg"
        )

    if not args.dry_run:
        encoders = run([ffmpeg, "-hide_banner", "-encoders"])
        if "libx264" not in encoders:
            die(
                "il tuo FFmpeg non include libx264, necessario per l'export "
                "finale. Usa una build 'full' oppure installa libx264."
            )

    log(f"FFmpeg: {ffmpeg}")
    return ffmpeg, ffprobe


# ---------------------------------------------------------------------------
# Analisi dei sorgenti
# ---------------------------------------------------------------------------

@dataclass
class MediaInfo:
    path: Path
    duration: float
    width: int
    height: int
    fps: float
    has_audio: bool


@dataclass
class Segment:
    source: MediaInfo
    start: float
    frames: int
    fps: float

    @property
    def duration(self) -> float:
        return self.frames / self.fps


def parse_rate(value: object) -> float:
    try:
        text = str(value)
        if "/" in text:
            num, den = text.split("/", 1)
            num_f = float(num)
            den_f = float(den)
            return num_f / den_f if den_f else 0.0
        return float(text)
    except (TypeError, ValueError, ZeroDivisionError):
        return 0.0


def probe_media(path: Path, ffprobe: Path) -> Optional[MediaInfo]:
    out = run([
        ffprobe, "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(path),
    ], combine_output=False)
    data = json.loads(out)
    streams = data.get("streams") or []
    video = next(
        (s for s in streams if s.get("codec_type") == "video"), None
    )
    if not video:
        return None

    has_audio = any(s.get("codec_type") == "audio" for s in streams)
    fmt = data.get("format") or {}
    duration = 0.0
    for candidate in (fmt.get("duration"), video.get("duration")):
        try:
            duration = float(candidate)
        except (TypeError, ValueError):
            duration = 0.0
        if duration > 0:
            break

    fps = parse_rate(video.get("avg_frame_rate")
                     or video.get("r_frame_rate"))
    width = int(video.get("width") or 0)
    height = int(video.get("height") or 0)
    if duration <= 0 or width <= 0 or height <= 0:
        return None

    return MediaInfo(path, duration, width, height, fps, has_audio)


def scan_inputs(input_dir: Path, ffprobe: Path,
                exclude: Optional[Path]) -> list[MediaInfo]:
    if not input_dir.is_dir():
        die(f"--input-dir non e' una cartella valida: {input_dir}")

    files = sorted(
        p for p in input_dir.iterdir()
        if p.is_file() and p.suffix.lower() in VIDEO_EXTS
    )
    if not files:
        die(f"nessun video trovato in {input_dir} "
            f"(estensioni: {', '.join(sorted(VIDEO_EXTS))})")

    log(f"trovati {len(files)} file video in {input_dir}")
    infos: list[MediaInfo] = []
    for path in files:
        if exclude and path.resolve() == exclude:
            continue
        try:
            info = probe_media(path, ffprobe)
        except Exception as exc:  # file rotto / codec non leggibile
            log(f"  salto {path.name}: {exc}")
            continue
        if info is None or info.duration < 0.5:
            log(f"  salto {path.name}: durata/stream non validi")
            continue
        infos.append(info)
        audio = "si" if info.has_audio else "no"
        log(f"  {path.name}: {info.width}x{info.height} "
            f"{info.fps:.2f}fps {info.duration:.1f}s audio={audio}")

    if not infos:
        die("nessun video sorgente valido da usare.")
    return infos


# ---------------------------------------------------------------------------
# Pianificazione dei segmenti
# ---------------------------------------------------------------------------

def plan_segments(infos: list[MediaInfo],
                  args: argparse.Namespace) -> list[Segment]:
    rng = random.Random(args.seed) if args.seed is not None else random.Random()
    fps = float(args.fps)

    eff_min_start = (
        args.min_sec_inizio if args.min_sec_inizio is not None else args.min_sec
    )
    eff_max_start = (
        args.max_sec_inizio if args.max_sec_inizio is not None else args.max_sec
    )
    eff_min_end = (
        args.min_sec_fine if args.min_sec_fine is not None else eff_min_start
    )
    eff_max_end = (
        args.max_sec_fine if args.max_sec_fine is not None else eff_max_start
    )
    if eff_min_start > eff_max_start:
        eff_min_start, eff_max_start = eff_max_start, eff_min_start
    if eff_min_end > eff_max_end:
        eff_min_end, eff_max_end = eff_max_end, eff_min_end

    min_floor = min(eff_min_start, eff_min_end)
    usable = [i for i in infos if i.duration >= min_floor]
    if not usable:
        usable = [i for i in infos if i.duration >= 0.5]
        log("nessun video raggiunge la durata minima: uso segmenti piu' corti")
        if not usable:
            die("i video sono troppo corti per essere usati.")

    target_frames = (
        int(round(args.target_sec * fps))
        if args.target_sec and args.target_sec > 0 else None
    )

    segments: list[Segment] = []
    total_frames = 0
    previous_source: Optional[Path] = None
    used_sources: set[Path] = set()
    attempts = 0

    while True:
        if target_frames is not None:
            if total_frames >= target_frames:
                break
        elif segments:
            break

        if args.unique_sources:
            # usa ogni sorgente una volta prima di ricominciare il giro
            pool = [i for i in usable if i.path not in used_sources]
            if not pool:
                used_sources.clear()
                pool = ([i for i in usable if i.path != previous_source]
                        or usable)
        else:
            # evita di ripetere subito la stessa sorgente, se possibile
            pool = [i for i in usable if i.path != previous_source] or usable
        source = rng.choice(pool)
        used_sources.add(source.path)

        if target_frames is not None and target_frames > 0:
            progress = min(1.0, max(0.0, total_frames / target_frames))
        else:
            progress = 0.0
        cur_min = eff_min_start + (eff_min_end - eff_min_start) * progress
        cur_max = eff_max_start + (eff_max_end - eff_max_start) * progress
        if cur_max < cur_min:
            cur_max = cur_min

        lo = min(cur_min, source.duration)
        hi = min(cur_max, source.duration)
        if hi < lo:
            hi = lo
        wanted = int(round(rng.uniform(lo, hi) * fps))

        max_frames = max(1, int(math.floor(source.duration * fps)) - 1)
        frames = max(1, min(wanted, max_frames))

        start_max = max(0.0, source.duration - frames / fps)
        start = rng.uniform(0.0, start_max)

        segments.append(Segment(source, start, frames, fps))
        previous_source = source.path
        total_frames += frames
        attempts += 1
        if attempts > 10000:
            log("limite di pianificazione raggiunto, mi fermo qui")
            break

    if args.exact_target and target_frames is not None:
        # Ritaglia l'ultimo segmento per rispettare esattamente --target-sec.
        total_frames = sum(seg.frames for seg in segments)
        while segments and total_frames > target_frames:
            excess = total_frames - target_frames
            last = segments[-1]
            if last.frames > excess:
                last.frames -= excess
                total_frames -= excess
            else:
                total_frames -= last.frames
                segments.pop()

    # Morph: la dissolvenza tra due segmenti "mangia" --crossfade secondi.
    # Allunghiamo ogni segmento (tranne l'ultimo) di altrettanto materiale,
    # cosi' la durata finale resta quella pianificata.
    if args.effect == "morph" and len(segments) > 1 and args.crossfade > 0:
        before_frames = sum(seg.frames for seg in segments)
        base_min = min(seg.duration for seg in segments)
        cf = min(args.crossfade, base_min / 3.0)
        args.crossfade = max(0.0, cf)
        extra = int(round(args.crossfade * fps))
        if extra > 0:
            # allinea la dissolvenza al numero intero di frame
            args.crossfade = extra / fps
            for seg in segments[:-1]:
                room_sec = seg.source.duration - seg.start
                room_frames = int(math.floor(room_sec * fps + 1e-6))
                add = min(extra, max(0, room_frames - seg.frames))
                if add > 0:
                    seg.frames += add

            # Se qualche sorgente non aveva abbastanza materiale, la
            # dissolvenza accorcerebbe il video: recuperiamo i frame mancanti
            # dalle ultime sorgenti che hanno ancora spazio.
            lost = (len(segments) - 1) * extra
            recovered = sum(seg.frames for seg in segments) - before_frames
            deficit = lost - recovered
            for seg in reversed(segments):
                if deficit <= 0:
                    break
                room_sec = seg.source.duration - seg.start
                room_frames = int(math.floor(room_sec * fps + 1e-6))
                add = min(deficit, max(0, room_frames - seg.frames))
                if add > 0:
                    seg.frames += add
                    deficit -= add

            if recovered <= 0 and deficit > 0:
                # nessun margine per la dissolvenza: torniamo ai tagli netti
                args.crossfade = 0.0

    if args.black_gap > 0 and len(segments) > 1:
        gap_frames = max(1, int(round(args.black_gap * fps)))
        args.black_gap = gap_frames / fps
        if args.exact_target and target_frames is not None:
            # Tieni conto dei frame di nero inseriti tra i segmenti
            while len(segments) > 1:
                total_with_gaps = (
                    sum(s.frames for s in segments)
                    + (len(segments) - 1) * gap_frames
                )
                if total_with_gaps <= target_frames:
                    break
                excess = total_with_gaps - target_frames
                last = segments[-1]
                if last.frames > excess:
                    last.frames -= excess
                else:
                    segments.pop()

    return segments


def planned_output_duration(segments: list[Segment],
                            args: argparse.Namespace) -> float:
    total = sum(s.frames for s in segments) / args.fps
    if len(segments) > 1 and args.black_gap > 0:
        total += (len(segments) - 1) * args.black_gap
    if (args.effect == "morph" and len(segments) > 1
            and args.crossfade > 0):
        total -= (len(segments) - 1) * args.crossfade
    return total


def print_plan(segments: list[Segment], args: argparse.Namespace) -> None:
    total = planned_output_duration(segments, args)
    log(f"piano: {len(segments)} segmenti, {total:.1f}s a {args.fps}fps "
        f"({args.width}x{args.height}) effetto={args.effect}")
    for idx, seg in enumerate(segments, 1):
        name = seg.source.path.name
        if len(name) > 64:
            name = name[:61] + "..."
        log(f"  {idx:02d}. {name:<64} "
            f"start={seg.start:7.2f}s dur={seg.duration:6.2f}s")

    counts = Counter(s.source.path.name for s in segments)
    repeated = {k: v for k, v in counts.items() if v > 1}
    if repeated:
        log(f"nota: sorgenti ripetute {len(repeated)} volte "
            "(necessario per raggiungere --target-sec)")


# ---------------------------------------------------------------------------
# Costruzione comandi
# ---------------------------------------------------------------------------

def build_normalize_cmd(seg: Segment, idx: int, work: Path,
                        args: argparse.Namespace, ffmpeg: Path) -> list[object]:
    out = work / f"seg_{idx:03d}.mp4"
    vf = (
        f"scale={args.width}:{args.height}:"
        f"force_original_aspect_ratio=decrease,"
        f"pad={args.width}:{args.height}:(ow-iw)/2:(oh-ih)/2:color=black,"
        f"setsar=1,fps={args.fps},format=yuv420p"
    )
    # morph: niente glitch, quindi catena di ricodifiche piu' pulita.
    if args.effect == "morph":
        preset, crf = "veryfast", "14"
    else:
        preset, crf = "ultrafast", "18"
    return [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-ss", f"{seg.start:.3f}",
        "-i", str(seg.source.path),
        "-t", f"{seg.duration + 1.0:.3f}",
        "-vf", vf,
        "-frames:v", str(seg.frames),
        "-an",
        "-c:v", "libx264", "-preset", preset, "-crf", crf,
        "-pix_fmt", "yuv420p",
        str(out),
    ]


def build_black_gap_video_cmd(gap_frames: int, work: Path,
                              args: argparse.Namespace,
                              ffmpeg: Path) -> list[object]:
    out = work / "black_gap.mp4"
    preset, crf = ("veryfast", "14") if args.effect == "morph" else ("ultrafast", "18")
    if args.gap_static:
        # Neve TV in bianco e nero con contrasto deciso
        lavfi_src = (
            f"nullsrc=s={args.width}x{args.height}:r={args.fps},"
            "geq=random(1)*255:128:128,format=yuv420p"
        )
    else:
        lavfi_src = f"color=c=black:s={args.width}x{args.height}:r={args.fps}"
    return [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi",
        "-i", lavfi_src,
        "-frames:v", str(gap_frames),
        "-an",
        "-c:v", "libx264", "-preset", preset, "-crf", crf,
        "-pix_fmt", "yuv420p",
        str(out),
    ]


def build_black_gap_audio_cmd(gap_dur: float, work: Path,
                              args: argparse.Namespace,
                              ffmpeg: Path) -> list[object]:
    out = work / "black_gap.wav"
    if args.gap_static:
        vol = max(0.0, min(1.0, args.gap_static_volume))
        # Rumore bianco filtrato passa-banda per simulare lo statico TV
        return [
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", f"anoisesrc=r=48000:c=white:a={vol:.3f}",
            "-t", f"{gap_dur:.4f}",
            "-af", "highpass=f=400,lowpass=f=6500,pan=stereo|c0=c0|c1=c0",
            "-c:a", "pcm_s16le",
            str(out),
        ]
    return [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-t", f"{gap_dur:.4f}",
        "-c:a", "pcm_s16le",
        str(out),
    ]


def build_audio_cmd(seg: Segment, idx: int, work: Path,
                    args: argparse.Namespace, ffmpeg: Path) -> list[object]:
    out = work / f"aud_{idx:03d}.wav"
    common = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
    duration = f"{seg.duration:.4f}"
    if seg.source.has_audio:
        return common + [
            "-ss", f"{seg.start:.3f}",
            "-i", str(seg.source.path),
            "-t", duration, "-vn",
            "-af", "aresample=48000:async=1:first_pts=0,apad,"
                   "aformat=sample_fmts=s16:channel_layouts=stereo",
            "-c:a", "pcm_s16le", str(out),
        ]
    return common + [
        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
        "-t", duration, "-c:a", "pcm_s16le", str(out),
    ]


def write_concat_list(paths: Sequence[Path], list_file: Path) -> None:
    lines = []
    for path in paths:
        name = path.name.replace("'", "'\\''")
        lines.append(f"file '{name}'")
    list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_encode_cmd(args: argparse.Namespace,
                     ffgac: Path) -> list[object]:
    mpv_flags = "+forcemv"
    if args.codec == "mpeg4" and not args.allow_p_intra:
        mpv_flags += "+nopimb"

    cmd: list[object] = [
        ffgac, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", "video_list.txt",
        "-an",
        "-c:v", args.codec,
        "-qscale:v", str(args.qscale),
        "-mpv_flags", mpv_flags,
    ]
    if args.codec == "mpeg4":
        cmd += ["-fcode", "6"]
    cmd += [
        "-g", "max", "-sc_threshold", "max", "-bf", "0",
        "-f", "avi", "intermediate.avi",
    ]
    return cmd


def _center01(value: float) -> float:
    value = float(value)
    if value > 1.0:  # accetta anche 0..100 come percentuale
        value /= 100.0
    return min(max(value, 0.0), 1.0)


def build_js_params(args: argparse.Namespace) -> dict[str, int]:
    """ffedit 0.10.x accetta solo interi in -sp: si passano valori scalati."""
    return {
        "radial_x100": int(round(args.radial * 100)),
        "drift_x100": int(round(args.drift * 100)),
        "mix_x100": int(round(args.glitch_mix * 100)),
        "direction": 1 if args.direction == "forward" else -1,
        "center_x_pct": int(round(_center01(args.center_x) * 100)),
        "center_y_pct": int(round(_center01(args.center_y) * 100)),
        "carry_x100": int(round(args.carry * 100)),
        "drag_x100": int(round(args.drag * 100)),
        "drag_decay_x100": int(round(args.drag_decay * 100)),
        "power_x100": int(round(args.power * 100)),
        "wobble_x100": int(round(args.wobble * 100)),
        "wobble_speed_x1000": int(round(args.wobble_speed * 1000)),
        "max_mv": int(round(args.max_mv)),
        "reset_every": int(round(args.reset_every)),
    }


def build_glitch_cmd(args: argparse.Namespace, ffedit: Path) -> list[object]:
    params = json.dumps(build_js_params(args), separators=(",", ":"))
    return [
        ffedit, "-hide_banner", "-y",
        "-i", "intermediate.avi",
        "-o", "glitched.avi",
        "-s", str(SCRIPT_JS),
        "-sp", params,
    ]


def build_export_cmd(args: argparse.Namespace, ffmpeg: Path, work: Path,
                     audio: Optional[Path]) -> list[object]:
    cmd: list[object] = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(work / "glitched.avi"),
    ]
    if audio is not None:
        cmd += ["-i", str(audio)]

    cmd += ["-map", "0:v:0"]
    if audio is not None:
        cmd += [
            "-map", "1:a:0",
            "-c:a", "aac", "-b:a", args.audio_bitrate,
            "-shortest",
        ]
    else:
        cmd += ["-an"]

    cmd += [
        "-c:v", "libx264",
        "-preset", args.preset,
        "-crf", str(args.crf),
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(args.output),
    ]
    return cmd


# ---------------------------------------------------------------------------
# Passi di rendering
# ---------------------------------------------------------------------------

def count_frames(path: Path, ffprobe: Path) -> int:
    out = run([
        ffprobe, "-v", "error", "-select_streams", "v:0",
        "-count_frames", "-show_entries", "stream=nb_read_frames",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ], combine_output=False)
    try:
        return int(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return -1


def picture_types(path: Path, ffprobe: Path) -> list[str]:
    out = run([
        ffprobe, "-v", "error", "-select_streams", "v:0",
        "-show_entries", "frame=pict_type", "-of", "csv=p=0", str(path),
    ], combine_output=False)
    return [line.strip().strip(",") for line in out.splitlines()
            if line.strip()]


def normalize_segments(segments: list[Segment], work: Path,
                       args: argparse.Namespace, ffmpeg: Path,
                       ffprobe: Path) -> list[Path]:
    outputs: list[Path] = []
    for idx, seg in enumerate(segments):
        out = work / f"seg_{idx:03d}.mp4"
        log(f"[{idx + 1}/{len(segments)}] normalizzo "
            f"{seg.source.path.name} @ {seg.start:.1f}s "
            f"({seg.duration:.1f}s)")
        run(build_normalize_cmd(seg, idx, work, args, ffmpeg),
            verbose=args.verbose)

        actual = count_frames(out, ffprobe)
        if actual > 0 and actual != seg.frames:
            log(f"  frame effettivi {actual} (attesi {seg.frames}): riallineo")
            seg.frames = actual
        outputs.append(out)

    if args.black_gap > 0 and len(outputs) > 1:
        gap_frames = max(1, int(round(args.black_gap * args.fps)))
        kind = "statico TV" if args.gap_static else "nero"
        log(f"genero stacco {kind} di {gap_frames / args.fps:.3f}s ({gap_frames} frame)...")
        run(build_black_gap_video_cmd(gap_frames, work, args, ffmpeg),
            verbose=args.verbose)
        gap_vid = work / "black_gap.mp4"
        interleaved: list[Path] = []
        for idx, vid in enumerate(outputs):
            interleaved.append(vid)
            if idx < len(outputs) - 1:
                interleaved.append(gap_vid)
        return interleaved

    return outputs


def build_audio_segments(segments: list[Segment], work: Path,
                         args: argparse.Namespace,
                         ffmpeg: Path) -> list[Path]:
    parts: list[Path] = []
    for idx, seg in enumerate(segments):
        out = work / f"aud_{idx:03d}.wav"
        run(build_audio_cmd(seg, idx, work, args, ffmpeg),
            verbose=args.verbose)
        parts.append(out)

    if args.black_gap > 0 and len(parts) > 1:
        gap_frames = max(1, int(round(args.black_gap * args.fps)))
        gap_dur = gap_frames / args.fps
        run(build_black_gap_audio_cmd(gap_dur, work, args, ffmpeg),
            verbose=args.verbose)
        gap_aud = work / "black_gap.wav"
        interleaved_aud: list[Path] = []
        for idx, aud in enumerate(parts):
            interleaved_aud.append(aud)
            if idx < len(parts) - 1:
                interleaved_aud.append(gap_aud)
        return interleaved_aud

    return parts


def build_audio_track(segments: list[Segment], work: Path,
                      args: argparse.Namespace, ffmpeg: Path) -> Path:
    parts = build_audio_segments(segments, work, args, ffmpeg)

    list_file = work / "audio_list.txt"
    write_concat_list(parts, list_file)
    audio = work / "audio.wav"
    run([
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", "audio_list.txt",
        "-c:a", "pcm_s16le", str(audio),
    ], cwd=work, verbose=args.verbose)
    return audio


def encode_continuous_gop(video_parts: Sequence[Path], work: Path,
                          args: argparse.Namespace, ffgac: Path,
                          ffprobe: Path) -> Path:
    write_concat_list(video_parts, work / "video_list.txt")
    log("ricodifico tutto in un unico GOP MPEG (1 solo I-frame)...")
    run(build_encode_cmd(args, ffgac), cwd=work, verbose=args.verbose)

    intermediate = work / "intermediate.avi"
    types = picture_types(intermediate, ffprobe)
    i_count = types.count("I")
    p_count = types.count("P")
    b_count = types.count("B")
    log(f"  frame: {len(types)} (I={i_count} P={p_count} B={b_count})")

    if i_count > 1:
        message = (
            f"trovati {i_count} I-frame: il flusso non e' continuo. "
            "I tagli di scena hanno generato keyframe."
        )
        if args.allow_keyframes:
            log("ATTENZIONE: " + message)
        else:
            die(message + " Usa --allow-keyframes per accettarlo comunque.")
    if b_count > 0:
        log("ATTENZIONE: trovati B-frame, il flusso dovrebbe essere solo P.")

    return intermediate


def glitch_video(work: Path, args: argparse.Namespace,
                 ffedit: Path) -> Path:
    log("applico i motion vector radiali con ffedit...")
    run(build_glitch_cmd(args, ffedit), cwd=work, verbose=args.verbose)
    glitched = work / "glitched.avi"
    if not glitched.is_file() or glitched.stat().st_size == 0:
        die("ffedit non ha prodotto glitched.avi.")
    return glitched


def build_morph_cmd(args: argparse.Namespace, ffmpeg: Path,
                    video_parts: Sequence[Path],
                    audio_parts: Sequence[Path],
                    segments: Sequence[Segment],
                    filter_script: Optional[Path] = None,
                    relative_inputs: bool = False) -> list[object]:
    """Comando unico: dissolvenze tra i canali + zoom radiale continuo.

    Nessun motion vector, nessun datamosh: solo xfade e zoompan. Il risultato
    e' un morphing morbido con effetto caduta nel pozzo.
    """
    n = len(video_parts)
    if args.black_gap > 0 and len(segments) > 1:
        gap_dur = max(1, int(round(args.black_gap * args.fps))) / args.fps
        lengths = []
        for idx, seg in enumerate(segments):
            lengths.append(seg.duration)
            if idx < len(segments) - 1:
                lengths.append(gap_dur)
    else:
        lengths = [seg.duration for seg in segments]
    cf = 0.0
    if n > 1 and args.crossfade > 0:
        cf = min(args.crossfade, min(lengths) / 3.0)

    total = sum(lengths) - (n - 1) * cf
    target = (args.target_sec
              if args.target_sec and args.target_sec > 0 else None)
    exact = bool(args.exact_target and target)
    pad = max(0.0, target - total) if exact and target else 0.0

    def src(path: Path) -> str:
        # Nomi corti: su Windows CreateProcess rifiuta comandi oltre 32767
        # caratteri (WinError 206) quando i segmenti sono centinaia.
        return path.name if relative_inputs else str(path)

    cmd: list[object] = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
    for video in video_parts:
        cmd += ["-i", src(video)]
    for audio in audio_parts:
        cmd += ["-i", src(audio)]

    parts: list[str] = []
    for i in range(n):
        parts.append(
            f"[{i}:v]setsar=1,fps={args.fps},format=yuv420p[v{i}];")

    if cf > 0:
        prev = "v0"
        for k in range(n - 1):
            offset = sum(lengths[:k + 1]) - (k + 1) * cf
            out = "vx" if k == n - 2 else f"xc{k}"
            parts.append(
                f"[{prev}][v{k + 1}]xfade=transition=fade:"
                f"duration={cf:.6f}:offset={offset:.6f}[{out}];")
            prev = out
        last = prev
    elif n > 1:
        parts.append("".join(f"[v{i}]" for i in range(n))
                     + f"concat=n={n}:v=1:a=0[vx];")
        last = "vx"
    else:
        last = "v0"

    # Zoom continuo, lineare nel tempo: 1 -> --zoom (forward) oppure
    # --zoom -> 1 (backward). Il denominatore usa la timeline finale.
    timeline = target if exact and target else total
    total_frames = max(2, int(round(max(timeline, 0.001) * args.fps)))
    zmax = max(1.0, args.zoom)
    denom = total_frames - 1
    if args.direction == "backward":
        zexpr = f"{zmax:.6f}-({zmax:.6f}-1)*in/{denom}"
    else:
        zexpr = f"1+({zmax:.6f}-1)*in/{denom}"

    cx = _center01(args.center_x)
    cy = _center01(args.center_y)
    wx = wy = ""
    if args.wobble > 0:
        amp = args.wobble * 0.08
        speed = args.wobble_speed
        wx = f"+{amp:.6f}*iw*sin(2*PI*{speed:.6f}*in)"
        wy = f"+{amp:.6f}*ih*cos(2*PI*{speed:.6f}*in)"

    xexpr = f"max(0,min(iw-iw/zoom,{cx:.6f}*iw-(iw/zoom)/2{wx}))"
    yexpr = f"max(0,min(ih-ih/zoom,{cy:.6f}*ih-(ih/zoom)/2{wy}))"

    parts.append(
        f"[{last}]zoompan=z='{zexpr}':x='{xexpr}':y='{yexpr}':"
        f"d=1:s={args.width}x{args.height}:fps={args.fps}[vz];")
    vlabel = "vz"
    if pad > 0.02:
        parts.append(
            f"[vz]tpad=stop_mode=clone:stop_duration={pad:.3f}[vpad];")
        vlabel = "vpad"

    alabel: Optional[str] = None
    if audio_parts:
        if n == 1:
            alabel = f"{n}:a"
        elif cf > 0:
            prev_a = f"{n}:a"
            for k in range(n - 1):
                out = "ax" if k == n - 2 else f"ac{k}"
                parts.append(
                    f"[{prev_a}][{n + k + 1}:a]acrossfade="
                    f"d={cf:.6f}:c1=tri:c2=tri[{out}];")
                prev_a = out
            alabel = prev_a
        else:
            parts.append(
                "".join(f"[{n + i}:a]" for i in range(n))
                + f"concat=n={n}:v=0:a=1[ax];")
            alabel = "ax"
        if pad > 0.02:
            parts.append(
                f"[{alabel}]apad=pad_dur={pad:.3f}[aout];")
            alabel = "aout"

    graph = "".join(parts)
    if filter_script is not None:
        filter_script.write_text(graph, encoding="utf-8")
        cmd += ["-filter_complex_script", src(filter_script)]
    else:
        cmd += ["-filter_complex", graph]
    cmd += ["-map", f"[{vlabel}]"]
    if alabel is not None:
        cmd += [
            "-map", f"[{alabel}]",
            "-c:a", "aac", "-b:a", args.audio_bitrate,
            "-shortest",
        ]
    else:
        cmd += ["-an"]

    cmd += [
        "-c:v", "libx264",
        "-preset", args.preset,
        "-crf", str(args.crf),
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
    ]
    if exact and target:
        cmd += ["-t", f"{target:.3f}"]
    output = args.output.resolve() if relative_inputs else args.output
    cmd += [str(output)]
    return cmd


def export_morph(work: Path, video_parts: Sequence[Path],
                 audio_parts: Sequence[Path], segments: Sequence[Segment],
                 args: argparse.Namespace, ffmpeg: Path) -> None:
    log("assemblo il morphing (dissolvenze + zoom radiale)...")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    run(build_morph_cmd(args, ffmpeg, video_parts, audio_parts, segments,
                        filter_script=work / "morph_filter.txt",
                        relative_inputs=True),
        cwd=work, verbose=args.verbose)
    if not args.output.is_file() or args.output.stat().st_size == 0:
        die(f"export fallito: {args.output} non esiste o e' vuoto.")


def export_final(work: Path, audio: Optional[Path],
                 args: argparse.Namespace, ffmpeg: Path) -> None:
    log("export finale H.264/yuv420p...")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    run(build_export_cmd(args, ffmpeg, work, audio), verbose=args.verbose)
    if not args.output.is_file() or args.output.stat().st_size == 0:
        die(f"export fallito: {args.output} non esiste o e' vuoto.")


def print_output_summary(output: Path, ffprobe: Path) -> None:
    try:
        out = run([
            ffprobe, "-v", "error", "-print_format", "json",
            "-show_format", "-show_streams", str(output),
        ], combine_output=False)
        data = json.loads(out)
        fmt = data.get("format") or {}
        streams = data.get("streams") or []
        video = next((s for s in streams
                      if s.get("codec_type") == "video"), {})
        audio = next((s for s in streams
                      if s.get("codec_type") == "audio"), None)
        duration = float(fmt.get("duration") or 0)
        size = output.stat().st_size
        log("-" * 60)
        log(f"output: {output}")
        log(f"  durata: {duration:.2f}s  dimensione: {human_size(size)}")
        log(f"  video: {video.get('codec_name')} "
            f"{video.get('width')}x{video.get('height')} "
            f"{video.get('pix_fmt')}")
        if audio:
            log(f"  audio: {audio.get('codec_name')} "
                f"{audio.get('channels')}ch "
                f"{audio.get('sample_rate')}Hz")
        else:
            log("  audio: nessuno")
        log("-" * 60)
    except Exception as exc:
        log(f"impossibile leggere il riepilogo finale: {exc}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="zapping_pozzo",
        description=(
            "Genera un video 'zapping nel pozzo infinito': segmenti casuali "
            "concatenati. Con --effect glitch usa un unico flusso P-frame e "
            "motion vector radiali (FFglitch); con --effect morph usa "
            "dissolvenze e zoom continuo; con --effect tube i canali sono le "
            "pareti di un cilindro in cui la camera cade."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument("--version", action="version",
                        version=f"zapping_pozzo (FFglitch {FFGLITCH_VERSION})")
    parser.add_argument("--input-dir", type=Path, required=True,
                        help="cartella contenente i video sorgente")
    parser.add_argument("--output", type=Path,
                        default=Path("zapping_pozzo.mp4"),
                        help="file MP4 di output")

    g = parser.add_argument_group("selezione dei segmenti")
    g.add_argument("--min-sec", type=float, default=20.0,
                   help="durata minima di un segmento")
    g.add_argument("--max-sec", type=float, default=40.0,
                   help="durata massima di un segmento")
    g.add_argument("--min-sec-inizio", type=float, default=None,
                   help="durata minima iniziale (se impostata, scala "
                        "progressivamente verso --min-sec-fine)")
    g.add_argument("--max-sec-inizio", type=float, default=None,
                   help="durata massima iniziale (se impostata, scala "
                        "progressivamente verso --max-sec-fine)")
    g.add_argument("--min-sec-fine", type=float, default=None,
                   help="durata minima finale a fine video")
    g.add_argument("--max-sec-fine", type=float, default=None,
                   help="durata massima finale a fine video")
    g.add_argument("--target-sec", type=float, default=180.0,
                   help="durata totale desiderata (0 = un solo segmento)")
    g.add_argument("--exact-target", action="store_true",
                   help="ritaglia l'ultimo segmento per centrare "
                        "esattamente --target-sec")
    g.add_argument("--unique-sources", action="store_true",
                   help="usa tutte le sorgenti una volta prima di ripeterle")
    g.add_argument("--seed", type=int, default=None,
                   help="seme random per una selezione ripetibile")

    g = parser.add_argument_group("formato")
    g.add_argument("--resolution", default="1280x720",
                   help="risoluzione output WxH (lati pari)")
    g.add_argument("--fps", type=int, default=25, choices=(25, 30),
                   help="frame rate di output")

    g = parser.add_argument_group("effetto")
    g.add_argument("--effect", choices=("glitch", "morph", "tube"),
                   default="glitch",
                   help="glitch = datamosh con motion vector e FFglitch; "
                        "morph = caduta morbida (dissolvenze + zoom); "
                        "tube = tubo circolare con i video sulle pareti")
    g.add_argument("--crossfade", type=float, default=1.2,
                   help="durata della dissolvenza tra un canale e l'altro "
                        "(solo --effect morph; 0 = taglio netto)")
    g.add_argument("--black-gap", type=float, default=0.0,
                   help="secondi di schermo nero (o statico TV con --gap-static) "
                        "tra un canale e l'altro (0 = nessuno stacco)")
    g.add_argument("--gap-static", action="store_true",
                   help="usa neve e rumore statico TV invece del nero "
                        "durante --black-gap")
    g.add_argument("--gap-static-volume", type=float, default=0.25,
                   help="volume del rumore statico TV (0.0..1.0, default 0.25)")
    g.add_argument("--zoom", type=float, default=1.5,
                   help="zoom massimo della caduta nel pozzo "
                        "(solo --effect morph; 1 = nessuno zoom)")

    g = parser.add_argument_group("tubo (solo --effect tube)")
    g.add_argument("--tube-speed", type=float, default=0.5,
                   help="velocita' di caduta, in raggi del tubo al secondo")
    g.add_argument("--tube-band", type=float, default=1.4,
                   help="altezza di ogni anello video, in raggi del tubo")
    g.add_argument("--tube-gap", type=float, default=0.25,
                   help="spazio vuoto tra un anello e il successivo "
                        "(frazione di --tube-band)")
    g.add_argument("--tube-fov", type=float, default=75.0,
                   help="campo visivo verticale in gradi")
    g.add_argument("--tube-copies", type=int, default=2,
                   help="quante copie del frame girano attorno al tubo "
                        "(2 = specchiate, senza cuciture)")
    g.add_argument("--tube-tilt", type=float, default=18.0,
                   help="quanto la camera alza/abbassa lo sguardo, in gradi "
                        "(0 = sempre dritta)")
    g.add_argument("--tube-turn", type=float, default=25.0,
                   help="quanto la camera gira a destra/sinistra, in gradi")
    g.add_argument("--tube-spin", type=float, default=4.0,
                   help="rollio continuo della camera (gradi/secondo)")
    g.add_argument("--tube-roll-wobble", type=float, default=6.0,
                   help="oscillazione lenta del rollio, in gradi")
    g.add_argument("--tube-fog", type=float, default=6.0,
                   help="distanza della nebbia, in raggi del tubo")
    g.add_argument("--tube-static", type=float, default=6.0,
                   help="distanza dello statico in fondo al tunnel, in raggi "
                        "(0 = nessuno statico)")
    g.add_argument("--tube-audio-window", type=float, default=10.0,
                   help="finestra di sovrapposizione dell'audio, in secondi")
    g.add_argument("--tube-texture", type=int, default=640,
                   help="larghezza della texture video usata sugli anelli")

    g = parser.add_argument_group("pozzo / motion vector")
    g.add_argument("--radial", type=float, default=9.0,
                   help="spinta radiale in pixel/frame (velocita' dello zoom)")
    g.add_argument("--drift", type=float, default=2.5,
                   help="spinta uniforme in avanti (riempie il centro)")
    g.add_argument("--glitch-mix", type=float, default=1.0,
                   help="percentuale di effetto glitch sui MV: "
                        "0 = originali intatti, 1 = effetto pieno")
    g.add_argument("--direction", choices=("forward", "backward"),
                   default="forward",
                   help="forward = cadere nel pozzo, backward = risalire")
    g.add_argument("--center-x", type=float, default=0.5,
                   help="punto di fuga X (0..1 oppure 0..100 percentuale)")
    g.add_argument("--center-y", type=float, default=0.5,
                   help="punto di fuga Y (0..1 oppure 0..100 percentuale)")
    g.add_argument("--carry", type=float, default=0.20,
                   help="quanto tenere i motion vector originali (0..2)")
    g.add_argument("--drag", type=float, default=0.45,
                   help="scia temporale dei motion vector (0..0.98)")
    g.add_argument("--drag-decay", type=float, default=0.82,
                   help="decadimento della scia frame dopo frame (0..1)")
    g.add_argument("--power", type=float, default=1.0,
                   help="curva di profondita' (>1 concentra la spinta ai bordi)")
    g.add_argument("--wobble", type=float, default=0.0,
                   help="oscillazione del punto di fuga (0..1)")
    g.add_argument("--wobble-speed", type=float, default=0.05,
                   help="velocita' dell'oscillazione (radianti/frame)")
    g.add_argument("--max-mv", type=float, default=48.0,
                   help="clamp di sicurezza dei motion vector in pixel")
    g.add_argument("--reset-every", type=int, default=0,
                   help="azzera la scia ogni N frame (0 = mai)")

    g = parser.add_argument_group("codec e qualita'")
    g.add_argument("--codec", choices=("mpeg4", "mpeg2video"),
                   default="mpeg4",
                   help="codec dello stream intermedio con motion vector")
    g.add_argument("--qscale", type=int, default=2,
                   help="qualita' dello stream intermedio (1=migliore, 31=peggiore)")
    g.add_argument("--allow-p-intra", action="store_true",
                   help="consenti macroblocchi intra nei P-frame "
                        "(scena nuova piu' leggibile, meno datamosh)")
    g.add_argument("--crf", type=float, default=18.0,
                   help="CRF dell'export finale H.264")
    g.add_argument("--preset", default="veryfast", choices=X264_PRESETS,
                   help="preset x264 dell'export finale")
    g.add_argument("--audio-bitrate", default="192k",
                   help="bitrate AAC dell'audio finale")
    g.add_argument("--no-audio", action="store_true",
                   help="non includere l'audio")

    g = parser.add_argument_group("dipendenze e debug")
    g.add_argument("--ffglitch-dir", type=Path, default=None,
                   help="cartella con ffedit/ffgac (salta il download)")
    g.add_argument("--ffmpeg", type=Path, default=None,
                   help="percorso esplicito di ffmpeg")
    g.add_argument("--ffprobe", type=Path, default=None,
                   help="percorso esplicito di ffprobe")
    g.add_argument("--no-download", action="store_true",
                   help="non scaricare FFglitch se manca")
    g.add_argument("--keep-temp", action="store_true",
                   help="conserva i file temporanei")
    g.add_argument("--temp-dir", type=Path, default=None,
                   help="cartella base per i file temporanei")
    g.add_argument("--allow-keyframes", action="store_true",
                   help="accetta piu' I-frame nello stream intermedio")
    g.add_argument("--dry-run", action="store_true",
                   help="mostra piano e comandi senza renderizzare")
    g.add_argument("--verbose", "-v", action="store_true",
                   help="stampa i comandi eseguiti")
    return parser


def validate_args(parser: argparse.ArgumentParser,
                  args: argparse.Namespace) -> None:
    if args.min_sec <= 0:
        parser.error("--min-sec deve essere > 0")
    if args.max_sec <= 0:
        parser.error("--max-sec deve essere > 0")
    if args.min_sec > args.max_sec:
        parser.error("--min-sec non puo' superare --max-sec")
    for opt_name, opt_val in (
        ("--min-sec-inizio", args.min_sec_inizio),
        ("--max-sec-inizio", args.max_sec_inizio),
        ("--min-sec-fine", args.min_sec_fine),
        ("--max-sec-fine", args.max_sec_fine),
    ):
        if opt_val is not None and opt_val <= 0:
            parser.error(f"{opt_name} deve essere > 0")
    if (args.min_sec_inizio is not None and args.max_sec_inizio is not None
            and args.min_sec_inizio > args.max_sec_inizio):
        parser.error("--min-sec-inizio non puo' superare --max-sec-inizio")
    if (args.min_sec_fine is not None and args.max_sec_fine is not None
            and args.min_sec_fine > args.max_sec_fine):
        parser.error("--min-sec-fine non puo' superare --max-sec-fine")
    if args.target_sec < 0:
        parser.error("--target-sec non puo' essere negativo")

    match = re.fullmatch(r"(\d+)[xX](\d+)", str(args.resolution).strip())
    if not match:
        parser.error("--resolution deve essere nella forma WxH, es. 1280x720")
    args.width, args.height = int(match.group(1)), int(match.group(2))
    if args.width % 2 or args.height % 2:
        parser.error("larghezza e altezza devono essere pari (yuv420p)")

    if not (0.0 <= args.center_x <= 100.0):
        parser.error("--center-x deve essere tra 0 e 1 (o 0 e 100)")
    if not (0.0 <= args.center_y <= 100.0):
        parser.error("--center-y deve essere tra 0 e 1 (o 0 e 100)")
    if args.radial < 0 or args.drift < 0:
        parser.error("--radial e --drift devono essere >= 0")
    if not (0.0 <= args.glitch_mix <= 1.0):
        parser.error("--glitch-mix deve essere tra 0 e 1")
    if args.crossfade < 0:
        parser.error("--crossfade non puo' essere negativo")
    if args.black_gap < 0:
        parser.error("--black-gap non puo' essere negativo")
    if not (0.0 <= args.gap_static_volume <= 1.0):
        parser.error("--gap-static-volume deve essere tra 0 e 1")
    if args.zoom < 1.0:
        parser.error("--zoom deve essere >= 1")
    if args.effect == "tube":
        if args.target_sec <= 0:
            parser.error("--effect tube richiede --target-sec > 0")
        if args.tube_speed <= 0:
            parser.error("--tube-speed deve essere > 0")
        if args.tube_band <= 0:
            parser.error("--tube-band deve essere > 0")
        if args.tube_gap < 0:
            parser.error("--tube-gap non puo' essere negativo")
        if not (20.0 <= args.tube_fov <= 150.0):
            parser.error("--tube-fov deve essere tra 20 e 150")
        if not (1 <= args.tube_copies <= 8):
            parser.error("--tube-copies deve essere tra 1 e 8")
        if not (0.0 <= args.tube_tilt <= 30.0):
            parser.error("--tube-tilt deve essere tra 0 e 30 gradi")
        if not (0.0 <= args.tube_turn <= 60.0):
            parser.error("--tube-turn deve essere tra 0 e 60 gradi")
        if not (0.0 <= args.tube_roll_wobble <= 45.0):
            parser.error("--tube-roll-wobble deve essere tra 0 e 45 gradi")
        if args.tube_fog <= 0:
            parser.error("--tube-fog deve essere > 0")
        if not (0.0 <= args.tube_static <= 30.0):
            parser.error("--tube-static deve essere tra 0 e 30 raggi")
        if args.tube_audio_window <= 0:
            parser.error("--tube-audio-window deve essere > 0")
        if args.tube_texture < 128:
            parser.error("--tube-texture deve essere almeno 128")
    if not (0.0 <= args.drag <= 0.98):
        parser.error("--drag deve essere tra 0 e 0.98")
    if not (0.0 <= args.drag_decay <= 1.0):
        parser.error("--drag-decay deve essere tra 0 e 1")
    if not (0.0 <= args.carry <= 2.0):
        parser.error("--carry deve essere tra 0 e 2")
    if args.power <= 0:
        parser.error("--power deve essere > 0")
    if not (0.0 <= args.wobble <= 1.0):
        parser.error("--wobble deve essere tra 0 e 1")
    if not (1 <= args.qscale <= 31):
        parser.error("--qscale deve essere tra 1 e 31")
    if args.max_mv <= 0:
        parser.error("--max-mv deve essere > 0")


def dry_run_report(segments: list[Segment], args: argparse.Namespace,
                   ffmpeg: Path, ffedit: Optional[Path], ffgac: Optional[Path],
                   work: Path) -> None:
    log("DRY RUN: nessun file verra' renderizzato")
    print()
    log("comandi di normalizzazione:")
    for idx, seg in enumerate(segments):
        print("  " + format_cmd(
            build_normalize_cmd(seg, idx, work, args, ffmpeg)))
    print()

    if args.effect == "morph":
        video_parts = []
        for i in range(len(segments)):
            video_parts.append(work / f"seg_{i:03d}.mp4")
            if args.black_gap > 0 and i < len(segments) - 1:
                video_parts.append(work / "black_gap.mp4")
        has_audio = (not args.no_audio
                     and any(seg.source.has_audio for seg in segments))
        audio_parts = []
        if has_audio:
            for i in range(len(segments)):
                audio_parts.append(work / f"aud_{i:03d}.wav")
                if args.black_gap > 0 and i < len(segments) - 1:
                    audio_parts.append(work / "black_gap.wav")
        log("comando morph (dissolvenze + zoom):")
        print("  " + format_cmd(
            build_morph_cmd(args, ffmpeg, video_parts, audio_parts,
                            segments)))
        print()
        return

    assert ffedit is not None and ffgac is not None
    log("comando di encoding continuo (cwd = cartella temporanea):")
    print("  " + format_cmd(build_encode_cmd(args, ffgac)))
    print()
    log("comando ffedit:")
    print("  " + format_cmd(build_glitch_cmd(args, ffedit)))
    print()
    log("comando di export finale:")
    print("  " + format_cmd(
        build_export_cmd(args, ffmpeg, work, None if args.no_audio
                         else work / "audio.wav")))
    print()


def run_tube_mode(args: argparse.Namespace, infos: list[MediaInfo],
                  ffmpeg: Path, ffprobe: Path, started: float) -> int:
    """Modalita' tubo: nessun piano a segmenti, il rendering e' per-frame."""
    if args.target_sec <= 0:
        die("--effect tube richiede --target-sec > 0")
    try:
        import numpy  # noqa: F401
        import cv2    # noqa: F401
    except ImportError as exc:
        die("--effect tube richiede numpy e opencv-python "
            f"(pip install numpy opencv-python): {exc}")
    import tube as tube_mod

    params = tube_mod.TubeParams(
        width=args.width,
        height=args.height,
        fps=float(args.fps),
        duration=float(args.target_sec),
        speed=args.tube_speed,
        band=args.tube_band,
        gap=args.tube_gap,
        fov=args.tube_fov,
        copies=args.tube_copies,
        spin=args.tube_spin,
        tilt=args.tube_tilt,
        turn=args.tube_turn,
        roll_wobble=args.tube_roll_wobble,
        fog=args.tube_fog,
        static_distance=args.tube_static,
        seed=args.seed if args.seed is not None else 0,
        direction=args.direction,
        audio_window=args.tube_audio_window,
        texture_width=args.tube_texture,
        crf=args.crf,
        preset=args.preset,
        audio_bitrate=args.audio_bitrate,
        verbose=args.verbose,
    )

    if args.dry_run:
        tube_mod.tube_dry_report(params, infos, ffmpeg, args.output)
        return 0

    if args.temp_dir:
        base = Path(args.temp_dir).expanduser()
        base.mkdir(parents=True, exist_ok=True)
        work = Path(tempfile.mkdtemp(prefix="zapping_pozzo_", dir=str(base)))
    else:
        work = Path(tempfile.mkdtemp(prefix="zapping_pozzo_"))
    log(f"cartella temporanea: {work}")

    success = False
    try:
        audio: Optional[Path] = None
        if args.no_audio:
            log("audio disattivato (--no-audio)")
        elif any(info.has_audio for info in infos):
            log("costruisco l'audio del tubo...")
            audio = tube_mod.build_tube_audio(
                params, infos, ffmpeg, work, work / "tube_audio.wav")
        else:
            log("nessuna sorgente ha audio: export senza audio")

        tube_mod.render_tube(params, infos, ffmpeg, args.output, audio, work)
        print_output_summary(args.output, ffprobe)
        success = True
    except KeyboardInterrupt:
        log("interrotto dall'utente")
        return 130
    except RuntimeError as exc:
        log(f"ERRORE: {exc}")
        return 1
    finally:
        if args.keep_temp:
            log(f"file temporanei conservati in: {work}")
        elif not success:
            log(f"file temporanei per il debug: {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)

    log(f"fatto in {time.time() - started:.1f}s")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    validate_args(parser, args)
    started = time.time()

    log(f"zapping_pozzo -- FFglitch {FFGLITCH_VERSION}")
    log(f"python {platform.python_version()} su {platform.platform()}")

    input_dir = args.input_dir.expanduser().resolve()
    args.output = args.output.expanduser()
    if not args.output.is_absolute():
        args.output = (Path.cwd() / args.output).resolve()

    if args.effect == "glitch":
        ffedit, ffgac = ensure_ffglitch(args)
    else:
        ffedit = ffgac = None
        log(f"effetto {args.effect}: FFglitch non necessario")
    ffmpeg, ffprobe = ensure_ffmpeg(args)

    infos = scan_inputs(input_dir, ffprobe, args.output)
    if args.effect == "tube":
        return run_tube_mode(args, infos, ffmpeg, ffprobe, started)
    segments = plan_segments(infos, args)
    print_plan(segments, args)

    if args.dry_run:
        dry_run_report(
            segments, args, ffmpeg, ffedit, ffgac,
            work=Path("<temp>"),
        )
        return 0

    if args.effect == "glitch" and not SCRIPT_JS.is_file():
        die(f"script FFglitch mancante: {SCRIPT_JS}")

    if args.temp_dir:
        base = Path(args.temp_dir).expanduser()
        base.mkdir(parents=True, exist_ok=True)
        work = Path(tempfile.mkdtemp(prefix="zapping_pozzo_", dir=str(base)))
    else:
        work = Path(tempfile.mkdtemp(prefix="zapping_pozzo_"))
    log(f"cartella temporanea: {work}")

    success = False
    try:
        video_parts = normalize_segments(
            segments, work, args, ffmpeg, ffprobe)

        if args.effect == "morph":
            audio_parts: list[Path] = []
            has_any_audio = any(seg.source.has_audio for seg in segments)
            if args.no_audio:
                log("audio disattivato (--no-audio)")
            elif not has_any_audio:
                log("nessun segmento ha una traccia audio: export senza audio")
            else:
                log("costruisco l'audio dei segmenti...")
                audio_parts = build_audio_segments(
                    segments, work, args, ffmpeg)
            export_morph(work, video_parts, audio_parts, segments,
                         args, ffmpeg)
        else:
            audio_path: Optional[Path] = None
            has_any_audio = any(seg.source.has_audio for seg in segments)
            if args.no_audio:
                log("audio disattivato (--no-audio)")
            elif not has_any_audio:
                log("nessun segmento ha una traccia audio: export senza audio")
            else:
                log("costruisco la traccia audio dai segmenti...")
                audio_path = build_audio_track(
                    segments, work, args, ffmpeg)

            encode_continuous_gop(
                video_parts, work, args, ffgac, ffprobe)

            glitch_video(work, args, ffedit)
            export_final(work, audio_path, args, ffmpeg)

        print_output_summary(args.output, ffprobe)
        success = True
    except KeyboardInterrupt:
        log("interrotto dall'utente")
        return 130
    except RuntimeError as exc:
        log(f"ERRORE: {exc}")
        return 1
    finally:
        if args.keep_temp:
            log(f"file temporanei conservati in: {work}")
        elif not success:
            # in caso di errore conserviamo i file per il debug
            log(f"file temporanei per il debug: {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)

    elapsed = time.time() - started
    log(f"fatto in {elapsed:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
