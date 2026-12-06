#!/usr/bin/env python3
"""Automated visual QC & contact-sheet generator for code-driven motion videos.

Produces:
  1. Timestamped overview contact sheet (--out)
  2. Transition seam 3-frame burst strip: cut-1f | cut | cut+1f (--seams)
  3. Machine-computed QC gates (JSON stdout):
     - G0: valid decode, dimensions, fps, duration, audio peak clipping
     - G2: flat/blank frame runs (>3 consecutive low-variance frames; 2-3f opaque dips pass)
     - G3: end-card hold duration (0.6-1.4s PASS; >1.4s WARN)
     - FREEZE: 3-tier mid-video freeze detection (0.6-1.5s NOTE breathing, >1.5s WARN,
               >3.0s or >10% mid-frozen ratio FAIL) + frozen_ratio_pct
     - STAGNANT: catches >=4s pseudo-static PPT slides on the caption-cropped visual stage
                 (1s step MAE < 1.2/255) that fool freezedetect via flipping captions or tiny crawl
     - POPS: distinguishes INTRA_SHOT_POP (1f flash within one scene) vs
             1F_DIRTY_DIP (1f dark/bright flash at a cut instead of >=2-3f solid dip),
             with zero false positives on compliant 2-3f opaque dips.

Requires: ffmpeg, ffprobe, python3 (+ optional Pillow for crisp timestamp labels & seams).
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run_cmd(cmd: list[str], binary: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=not binary, check=False)


def parse_fraction(val: str) -> float:
    if not val or val == "0/0":
        return 0.0
    if "/" in val:
        num, den = val.split("/", 1)
        den_f = float(den)
        return float(num) / den_f if den_f else 0.0
    return float(val)


def fmt_time(sec: float) -> str:
    mins = int(sec // 60)
    rem = sec - mins * 60
    return f"{mins:02d}:{rem:05.2f}"


def probe_video(video_path: Path) -> dict:
    proc = run_cmd([
        "ffprobe", "-v", "error",
        "-show_format", "-show_streams",
        "-of", "json", str(video_path),
    ])
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {proc.stderr.strip()}")
    data = json.loads(proc.stdout)
    v_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    if not v_stream:
        raise RuntimeError("No video stream found.")

    fps = parse_fraction(v_stream.get("avg_frame_rate") or v_stream.get("r_frame_rate") or "0")
    duration = float(v_stream.get("duration") or data.get("format", {}).get("duration") or 0.0)
    info = {
        "path": str(video_path),
        "width": int(v_stream.get("width", 0)),
        "height": int(v_stream.get("height", 0)),
        "fps": round(fps, 3),
        "duration_sec": round(duration, 3),
        "total_frames": int(round(duration * fps)) if fps > 0 else int(v_stream.get("nb_frames") or 0),
        "video_codec": v_stream.get("codec_name", "unknown"),
        "pix_fmt": v_stream.get("pix_fmt", "unknown"),
        "has_audio": a_stream is not None,
        "audio_codec": a_stream.get("codec_name") if a_stream else None,
        "audio_max_volume_db": None,
        "audio_clipping_risk": False,
    }

    if a_stream is not None:
        vol_proc = run_cmd([
            "ffmpeg", "-v", "info", "-i", str(video_path),
            "-af", "volumedetect", "-vn", "-f", "null", "-",
        ])
        m = re.search(r"max_volume:\s*([-\d.]+)\s*dB", vol_proc.stderr)
        if m:
            max_db = float(m.group(1))
            info["audio_max_volume_db"] = max_db
            info["audio_clipping_risk"] = max_db >= -0.1
    return info


def detect_freezes(
    video_path: Path,
    duration: float,
    min_sec: float = 0.6,
    noise: float = 0.003,
    crop_bottom: float = 0.0,
) -> dict:
    vf_parts = []
    if crop_bottom > 0.0:
        keep_ratio = max(0.3, min(0.99, 1.0 - crop_bottom))
        vf_parts.append(f"crop=iw:trunc(ih*{keep_ratio:.4f}/2)*2:0:0")
    vf_parts.append(f"freezedetect=n={noise}:d={min_sec}")
    proc = run_cmd([
        "ffmpeg", "-v", "info", "-i", str(video_path),
        "-vf", ",".join(vf_parts),
        "-an", "-f", "null", "-",
    ])
    starts = [float(x) for x in re.findall(r"freeze_start:\s*([\d.]+)", proc.stderr)]
    ends = [float(x) for x in re.findall(r"freeze_end:\s*([\d.]+)", proc.stderr)]
    durs = [float(x) for x in re.findall(r"freeze_duration:\s*([\d.]+)", proc.stderr)]

    stretches = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else duration
        d = durs[i] if i < len(durs) else max(0.0, e - s)
        is_tail = (duration - e) <= 0.15
        stretches.append({
            "start_sec": round(s, 3),
            "end_sec": round(e, 3),
            "duration_sec": round(d, 3),
            "is_tail_hold": is_tail,
        })

    non_tail = [x for x in stretches if not x["is_tail_hold"]]
    breathing_holds = [x for x in non_tail if 0.6 <= x["duration_sec"] <= 1.5]
    mid_stalls = [x for x in non_tail if x["duration_sec"] > 1.5]
    severe_stalls = [x for x in non_tail if x["duration_sec"] > 3.0]

    tail = next((x for x in reversed(stretches) if x["is_tail_hold"]), None)
    end_hold_sec = tail["duration_sec"] if tail else 0.0
    mid_frozen_sec = round(sum(x["duration_sec"] for x in non_tail), 3)
    total_frozen_sec = round(sum(x["duration_sec"] for x in stretches), 3)
    denom = max(duration, 0.001)
    return {
        "stretches": stretches,
        "breathing_holds_0_6_to_1_5s": breathing_holds,
        "mid_stalls_over_1_5s": mid_stalls,
        "severe_stalls_over_3_0s": severe_stalls,
        "mid_frozen_sec": mid_frozen_sec,
        "mid_frozen_ratio_pct": round(mid_frozen_sec / denom * 100.0, 2),
        "total_frozen_sec": total_frozen_sec,
        "total_frozen_ratio_pct": round(total_frozen_sec / denom * 100.0, 2),
        "end_hold_sec": end_hold_sec,
    }


def scan_frames_fast(video_path: Path, fps: float, max_cuts: int, crop_bottom: float = 0.0, stagnant_mae: float = 1.2, stagnant_min_sec: int = 4) -> dict:
    """Single-pass low-res scan over EVERY frame for flat/blank runs, cuts, pops, and stagnant stage slides."""
    w, h = 80, 45
    frame_bytes = w * h * 3
    proc = run_cmd([
        "ffmpeg", "-v", "error", "-i", str(video_path),
        "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ], binary=True)
    if proc.returncode != 0 or not proc.stdout:
        return {
            "scanned_frames": 0,
            "median_motion_mae": 0.0,
            "flat_runs_over_3f": [],
            "stagnant_stage_runs": [],
            "cut_frames": [],
            "pop_frames": [],
        }

    raw = proc.stdout
    n_frames = len(raw) // frame_bytes
    if n_frames == 0:
        return {
            "scanned_frames": 0,
            "median_motion_mae": 0.0,
            "flat_runs_over_3f": [],
            "stagnant_stage_runs": [],
            "cut_frames": [],
            "pop_frames": [],
        }

    # Subsample every 3rd pixel for fast pure-Python per-frame stats (~400 samples/frame)
    frames_small: list[bytes] = []
    flat_flags: list[bool] = []
    lumas: list[float] = []
    for i in range(n_frames):
        chunk = raw[i * frame_bytes : (i + 1) * frame_bytes]
        sub = chunk[::9]
        frames_small.append(sub)
        mean = sum(sub) / len(sub)
        lumas.append(mean)
        if max(sub) - min(sub) <= 6:
            flat_flags.append(True)
        else:
            var = sum((b - mean) ** 2 for b in sub) / len(sub)
            flat_flags.append(math.sqrt(var) < 2.5)

    # Stagnant visual-stage detector (1-second steps over caption-cropped top region):
    # Catches >=4s PPT dead slides masked by flipping bottom captions or microscopic slow zoom.
    keep_rows = max(1, int(round(h * max(0.3, min(1.0, 1.0 - crop_bottom)))))
    keep_bytes = keep_rows * w * 3
    step_f = max(1, int(round(fps))) if fps > 0 else 30
    sec_frames = [
        raw[f_i * frame_bytes : f_i * frame_bytes + keep_bytes : 3]
        for f_i in range(0, n_frames, step_f)
    ]
    sec_maes = [
        sum(abs(a - b) for a, b in zip(sec_frames[k], sec_frames[k + 1])) / max(len(sec_frames[k]), 1)
        for k in range(len(sec_frames) - 1)
    ]
    stagnant_runs = []
    s_start = None
    for k, m in enumerate(sec_maes + [999.0]):
        if m < stagnant_mae and s_start is None:
            s_start = k
        elif m >= stagnant_mae and s_start is not None:
            dur_s = k - s_start
            if dur_s >= stagnant_min_sec:
                avg_m = round(sum(sec_maes[s_start:k]) / dur_s, 3)
                stagnant_runs.append({
                    "start_sec": s_start,
                    "end_sec": k,
                    "duration_sec": dur_s,
                    "avg_1s_mae": avg_m,
                })
            s_start = None

    # Flat/blank consecutive runs > 3 frames (G2); 2-3f opaque dips pass G2 intentionally
    flat_runs = []
    run_start = None
    for i, is_flat in enumerate(flat_flags + [False]):
        if is_flat and run_start is None:
            run_start = i
        elif not is_flat and run_start is not None:
            length = i - run_start
            if length > 3:
                flat_runs.append({
                    "start_frame": run_start,
                    "end_frame": i - 1,
                    "length_frames": length,
                    "start_sec": round(run_start / max(fps, 1.0), 3),
                })
            run_start = None

    def mae(a: bytes, b: bytes) -> float:
        return sum(abs(x - y) for x, y in zip(a, b)) / len(a)

    diffs = [mae(frames_small[i - 1], frames_small[i]) for i in range(1, n_frames)]
    sorted_diffs = sorted(diffs)
    median_motion = round(sorted_diffs[len(sorted_diffs) // 2], 3) if sorted_diffs else 0.0

    # Scene cut detector (local maxima above dynamic threshold, min 6 frames apart)
    cut_thresh = max(18.0, median_motion * 3.8)
    raw_cuts = []
    for i in range(1, n_frames):
        d = diffs[i - 1]
        if d >= cut_thresh:
            prev_d = diffs[i - 2] if i >= 2 else 0.0
            next_d = diffs[i] if i < len(diffs) else 0.0
            if d >= prev_d and d >= next_d:
                raw_cuts.append((i, d))

    selected_cuts: list[tuple[int, float]] = []
    for f_idx, score in sorted(raw_cuts, key=lambda x: -x[1]):
        if all(abs(f_idx - existing) >= 6 for existing, _ in selected_cuts):
            selected_cuts.append((f_idx, score))
        if len(selected_cuts) >= max_cuts:
            break
    selected_cuts.sort(key=lambda x: x[0])

    # Smart 1-frame pop / dirty-dip detector:
    # - Compliant 2-3f opaque dips have near-zero diff between adjacent dip frames, so neither triggers.
    # - INTRA_SHOT_POP: frame i jumps strongly vs i-1 AND i+1 while i-1 and i+1 are the same shot.
    # - 1F_DIRTY_DIP: frame i is a 1-frame dark/bright spike sandwiched between two DIFFERENT scenes.
    pop_frames = []
    for i in range(1, n_frames - 1):
        d_prev = diffs[i - 1]
        d_next = diffs[i]
        if d_prev <= 22.0 or d_next <= 22.0:
            continue
        # If either neighbor is also flat/solid, this is part of a multi-frame opaque dip, not a 1f pop
        if flat_flags[i] and (flat_flags[i - 1] or flat_flags[i + 1]):
            continue
        d_skip = mae(frames_small[i - 1], frames_small[i + 1])
        if d_skip < min(d_prev, d_next) * 0.45:
            pop_frames.append({
                "frame": i,
                "time_sec": round(i / max(fps, 1.0), 3),
                "kind": "INTRA_SHOT_POP",
                "jump": round(min(d_prev, d_next), 1),
            })
        else:
            dl_prev = lumas[i - 1] - lumas[i]
            dl_next = lumas[i + 1] - lumas[i]
            if (dl_prev >= 35.0 and dl_next >= 35.0) or (dl_prev <= -35.0 and dl_next <= -35.0):
                pop_frames.append({
                    "frame": i,
                    "time_sec": round(i / max(fps, 1.0), 3),
                    "kind": "1F_DIRTY_DIP",
                    "luma_delta": round(min(abs(dl_prev), abs(dl_next)), 1),
                })

    return {
        "scanned_frames": n_frames,
        "median_motion_mae": median_motion,
        "flat_runs_over_3f": flat_runs,
        "stagnant_stage_runs": stagnant_runs,
        "pop_frames": pop_frames[:24],
        "cut_frames": [
            {"frame": f, "time_sec": round(f / max(fps, 1.0), 3), "score": round(s, 1)}
            for f, s in selected_cuts
        ],
    }


def extract_frame_pil(video_path: Path, ts: float, tile_w: int, tile_h: int, tmp_dir: Path, name: str):
    from PIL import Image
    out_file = tmp_dir / f"{name}.png"
    proc = run_cmd([
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{max(0.0, ts):.4f}", "-i", str(video_path),
        "-frames:v", "1", "-vf", f"scale={tile_w}:{tile_h}",
        str(out_file),
    ])
    if proc.returncode != 0 or not out_file.exists():
        return None
    return Image.open(out_file).convert("RGB")


def stamp_label(draw, x: int, y: int, label: str, accent=(255, 232, 102)) -> None:
    bbox = draw.textbbox((0, 0), label)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.rectangle([x + 4, y + 4, x + 12 + tw, y + 10 + th], fill=(0, 0, 0))
    draw.text((x + 8, y + 6), label, fill=accent)


SAFE_GUIDES = {
    "douyin": {
        "desc": "Douyin / WeChat Channels 9:16 (top=14%, right=82% [buttons y>=43%], bottom=78%)",
        "top": 0.14,
        "bottom": 0.78,
        "right": 0.82,
        "right_btn_start": 0.43,
        "left": 0.0,
    },
    "shorts": {
        "desc": "YouTube Shorts / Reels 9:16 (top=12%, right=84% [buttons y>=45%], bottom=80%)",
        "top": 0.12,
        "bottom": 0.80,
        "right": 0.84,
        "right_btn_start": 0.45,
        "left": 0.0,
    },
    "16x9": {
        "desc": "16:9 title-safe 5% margin + bottom 16% subtitle band (top=5%, bottom=84%, left=5%, right=95%)",
        "top": 0.05,
        "bottom": 0.84,
        "right": 0.95,
        "right_btn_start": 0.05,
        "left": 0.05,
    },
}


def _draw_dashed_line(draw, x0: int, y0: int, x1: int, y1: int, color, dash: int = 5, gap: int = 4) -> None:
    if x0 == x1:
        y = y0
        while y < y1:
            draw.line([(x0, y), (x0, min(y + dash, y1))], fill=color, width=1)
            y += dash + gap
    else:
        x = x0
        while x < x1:
            draw.line([(x, y0), (min(x + dash, x1), y0)], fill=color, width=1)
            x += dash + gap


def apply_safe_guide(tile, guide_name: str):
    """Overlay pixel-exact translucent red exclusion bands and dashed boundary lines onto a tile."""
    spec = SAFE_GUIDES.get(guide_name)
    if not spec:
        return tile
    from PIL import Image, ImageDraw

    w, h = tile.size
    base = tile.convert("RGBA")
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    wash = (235, 50, 50, 26)
    wash_btn = (235, 50, 50, 40)
    line_col = (255, 68, 68, 210)
    line_soft = (255, 110, 110, 145)

    y_top = int(round(h * spec["top"]))
    y_bot = int(round(h * spec["bottom"]))
    x_right = int(round(w * spec["right"]))
    y_btn = int(round(h * spec["right_btn_start"]))
    x_left = int(round(w * spec["left"]))

    if y_top > 0:
        draw.rectangle([0, 0, w - 1, y_top], fill=wash)
        _draw_dashed_line(draw, 0, y_top, w - 1, y_top, line_col)
    if y_bot < h:
        draw.rectangle([0, y_bot, w - 1, h - 1], fill=wash)
        _draw_dashed_line(draw, 0, y_bot, w - 1, y_bot, line_col)
    if x_left > 0:
        draw.rectangle([0, y_top, x_left, y_bot], fill=wash)
        _draw_dashed_line(draw, x_left, y_top, x_left, y_bot, line_col)
    if x_right < w:
        # Lighter wash in upper right, slightly deeper wash on lower-right platform button rail
        if y_btn > y_top:
            draw.rectangle([x_right, y_top, w - 1, y_btn], fill=(235, 50, 50, 14))
            _draw_dashed_line(draw, x_right, y_top, x_right, y_btn, line_soft)
        draw.rectangle([x_right, max(y_top, y_btn), w - 1, y_bot], fill=wash_btn)
        _draw_dashed_line(draw, x_right, max(y_top, y_btn), x_right, y_bot, line_col)

    return Image.alpha_composite(base, overlay).convert("RGB")


def build_contact_sheet(
    video_path: Path,
    out_path: Path,
    info: dict,
    start: float,
    duration: float | None,
    fps: float | None,
    count: int,
    cols: int,
    tile_width: int,
    safe_guide: str = "none",
) -> dict:
    total_dur = info["duration_sec"]
    seg_start = max(0.0, min(start, total_dur))
    seg_dur = total_dur - seg_start if duration is None else min(duration, max(0.0, total_dur - seg_start))
    if seg_dur <= 0:
        raise RuntimeError("Selected time range has zero duration.")

    frame_step = 1.0 / max(info["fps"], 1.0) if info["fps"] > 0 else 0.05
    if fps is not None and fps > 0:
        n_frames = max(1, min(64, int(math.floor(seg_dur * fps)) + 1))
        timestamps = [
            min(seg_start + seg_dur - frame_step * 1.2, seg_start + i / fps)
            for i in range(n_frames)
            if seg_start + i / fps <= seg_start + seg_dur + 1e-6
        ]
    else:
        n_frames = max(1, min(64, count))
        if n_frames == 1:
            timestamps = [seg_start + seg_dur * 0.5]
        else:
            end_pad = min(max(frame_step * 1.5, 0.06), seg_dur * 0.05)
            span = max(0.0, seg_dur - end_pad)
            timestamps = [seg_start + span * i / (n_frames - 1) for i in range(n_frames)]

    aspect = info["height"] / max(info["width"], 1)
    tile_h = max(1, int(round(tile_width * aspect)))
    out_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        from PIL import Image, ImageDraw
    except ImportError:
        rows = math.ceil(len(timestamps) / cols)
        sample_fps = len(timestamps) / max(seg_dur, 0.01)
        vf = f"fps={sample_fps:.4f},scale={tile_width}:{tile_h},tile={cols}x{rows}:padding=4:color=black"
        proc = run_cmd([
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{seg_start:.3f}", "-t", f"{seg_dur:.3f}",
            "-i", str(video_path), "-vf", vf, "-frames:v", "1", str(out_path),
        ])
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg tile failed: {proc.stderr.strip()}")
        return {"frames": len(timestamps), "grid": f"{cols}x{rows}", "labeled": False}

    rows = math.ceil(len(timestamps) / cols)
    pad = 4
    canvas_w = cols * tile_width + (cols + 1) * pad
    canvas_h = rows * tile_h + (rows + 1) * pad
    sheet = Image.new("RGB", (canvas_w, canvas_h), (16, 16, 18))
    draw = ImageDraw.Draw(sheet)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        def _grab(item: tuple[int, float]):
            idx, ts = item
            return idx, ts, extract_frame_pil(video_path, ts, tile_width, tile_h, tmp_dir, f"f_{idx:03d}")

        extracted = 0
        with ThreadPoolExecutor(max_workers=6) as pool:
            for idx, ts, tile in pool.map(_grab, enumerate(timestamps)):
                if tile is None:
                    continue
                if safe_guide != "none":
                    tile = apply_safe_guide(tile, safe_guide)
                r, c = divmod(idx, cols)
                x = pad + c * (tile_width + pad)
                y = pad + r * (tile_h + pad)
                sheet.paste(tile, (x, y))
                frame_num = int(round(ts * info["fps"])) if info["fps"] > 0 else idx
                stamp_label(draw, x, y, f"{fmt_time(ts)} | f{frame_num}")
                extracted += 1

    sheet.save(out_path, quality=90)
    return {
        "frames": extracted,
        "grid": f"{cols}x{rows}",
        "labeled": True,
        "safe_guide": SAFE_GUIDES[safe_guide]["desc"] if safe_guide in SAFE_GUIDES else None,
        "size": f"{canvas_w}x{canvas_h}",
    }


def build_seam_bursts(
    video_path: Path,
    seams_path: Path,
    info: dict,
    cut_frames: list[dict],
    max_seams: int,
    tile_width: int = 320,
    safe_guide: str = "none",
) -> dict:
    """Build 3-frame burst rows (cut-1f | cut | cut+1f) for top detected scene seams."""
    if not cut_frames or info["fps"] <= 0:
        return {"generated": False, "reason": "no cuts detected"}
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return {"generated": False, "reason": "Pillow not installed"}

    chosen = cut_frames[:max_seams]
    fps = info["fps"]
    # Bound longest tile side so 9:16 vertical seams stay compact instead of 13k+ px tall
    aspect = info["height"] / max(info["width"], 1)
    if aspect > 1.0:
        tile_h = tile_width
        tile_w = max(1, int(round(tile_h / aspect)))
    else:
        tile_w = tile_width
        tile_h = max(1, int(round(tile_w * aspect)))
    pad = 4
    cols = 3
    rows = len(chosen)
    canvas_w = cols * tile_w + (cols + 1) * pad
    canvas_h = rows * tile_h + (rows + 1) * pad
    sheet = Image.new("RGB", (canvas_w, canvas_h), (16, 16, 18))
    draw = ImageDraw.Draw(sheet)
    seams_path.parent.mkdir(parents=True, exist_ok=True)

    offsets = [(-1, "CUT-1f", (180, 220, 255)), (0, "CUT", (255, 110, 110)), (1, "CUT+1f", (140, 255, 170))]
    tasks = []
    for row_idx, cut in enumerate(chosen):
        cf = cut["frame"]
        for col_idx, (delta, tag, color) in enumerate(offsets):
            target_f = max(0, min(info["total_frames"] - 1, cf + delta))
            tasks.append((row_idx, col_idx, target_f, target_f / fps, tag, color))

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        def _grab_seam(item):
            row_idx, col_idx, target_f, ts, tag, color = item
            tile = extract_frame_pil(video_path, ts, tile_w, tile_h, tmp_dir, f"s_{row_idx}_{col_idx}")
            return row_idx, col_idx, target_f, ts, tag, color, tile

        with ThreadPoolExecutor(max_workers=6) as pool:
            for row_idx, col_idx, target_f, ts, tag, color, tile in pool.map(_grab_seam, tasks):
                if tile is None:
                    continue
                if safe_guide != "none":
                    tile = apply_safe_guide(tile, safe_guide)
                x = pad + col_idx * (tile_w + pad)
                y = pad + row_idx * (tile_h + pad)
                sheet.paste(tile, (x, y))
                stamp_label(draw, x, y, f"#{row_idx+1} {tag} | {fmt_time(ts)} f{target_f}", accent=color)

    sheet.save(seams_path, quality=90)
    return {"generated": True, "out": str(seams_path.resolve()), "seams": len(chosen), "size": f"{canvas_w}x{canvas_h}"}


def main() -> int:
    parser = argparse.ArgumentParser(description="Render timestamped QC contact sheet, transition seam bursts, and machine gates.")
    parser.add_argument("video", type=Path, help="Path to MP4/MOV video file")
    parser.add_argument("--out", type=Path, default=Path("qc/contact-sheet.jpg"), help="Overview contact sheet path")
    parser.add_argument("--seams", type=Path, default=None, help="Optional 3-frame transition burst sheet path (e.g. qc/seams.jpg)")
    parser.add_argument("--start", type=float, default=0.0, help="Start time in seconds")
    parser.add_argument("--duration", type=float, default=None, help="Segment duration in seconds (default: full)")
    parser.add_argument("--fps", type=float, default=None, help="Fixed sampling fps (overrides --count)")
    parser.add_argument("--count", type=int, default=16, help="Total evenly spaced frames when --fps is omitted")
    parser.add_argument("--cols", type=int, default=4, help="Grid columns (default: 4)")
    parser.add_argument("--tile-width", type=int, default=360, help="Width per tile in px (default: 360)")
    parser.add_argument("--max-cuts", type=int, default=None, help="Max detected cuts (default: adaptive by duration, 12..60)")
    parser.add_argument("--max-seams", type=int, default=None, help="Max cut rows in --seams sheet (default: 12 for <=90s, 24 for longer)")
    parser.add_argument("--hold-warn", type=float, default=1.4, help="Max ideal end hold sec before G3 warning (default: 1.4)")
    parser.add_argument("--freeze-noise", type=float, default=0.003, help="ffmpeg freezedetect noise tolerance (default: 0.003)")
    parser.add_argument(
        "--crop-caption-bottom",
        type=float,
        default=0.0,
        help="Fraction of bottom height to crop ONLY during FREEZE/STAGNANT detection (e.g. 0.28 for 9:16 captions, 0.16 for 16:9)",
    )
    parser.add_argument(
        "--safe-guide",
        choices=["none", "douyin", "shorts", "16x9"],
        default="none",
        help="Draw pixel-exact dashed red platform safe-zone guides on contact-sheet tiles (douyin: x=82%%/y=14%%/y=78%%)",
    )
    args = parser.parse_args()

    if not (0.0 <= args.crop_caption_bottom <= 0.6):
        print("Error: --crop-caption-bottom must be between 0.0 and 0.6.", file=sys.stderr)
        return 1

    if not args.video.exists():
        print(f"Error: file not found: {args.video}", file=sys.stderr)
        return 1
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("Error: ffmpeg and ffprobe must be installed in PATH.", file=sys.stderr)
        return 1

    info = probe_video(args.video)
    adaptive_max_cuts = args.max_cuts if args.max_cuts is not None else max(12, min(60, int(info["duration_sec"] / 8.0) + 8))
    adaptive_max_seams = args.max_seams if args.max_seams is not None else (12 if info["duration_sec"] <= 90 else 24)

    with ThreadPoolExecutor(max_workers=3) as pool:
        f_sheet = pool.submit(
            build_contact_sheet,
            args.video, args.out, info,
            start=args.start, duration=args.duration,
            fps=args.fps, count=args.count,
            cols=args.cols, tile_width=args.tile_width,
            safe_guide=args.safe_guide,
        )
        f_freeze = pool.submit(
            detect_freezes,
            args.video,
            info["duration_sec"],
            noise=args.freeze_noise,
            crop_bottom=args.crop_caption_bottom,
        )
        f_scan = pool.submit(
            scan_frames_fast,
            args.video,
            info["fps"],
            max_cuts=adaptive_max_cuts,
            crop_bottom=args.crop_caption_bottom,
        )
        sheet_meta = f_sheet.result()
        freezes = f_freeze.result()
        scan = f_scan.result()

    seams_meta = None
    if args.seams is not None:
        seams_meta = build_seam_bursts(
            args.video, args.seams, info, scan["cut_frames"],
            max_seams=adaptive_max_seams, tile_width=min(args.tile_width, 320),
            safe_guide=args.safe_guide,
        )

    end_hold = freezes["end_hold_sec"]
    if end_hold > args.hold_warn:
        g3_status = "WARN_END_HOLD_TOO_LONG"
    elif end_hold < 0.6:
        g3_status = "NOTE_ENDS_MID_MOTION_OR_SHORT_HOLD"
    else:
        g3_status = "PASS"

    if freezes["severe_stalls_over_3_0s"] or freezes["mid_frozen_ratio_pct"] > 10.0:
        freeze_status = "FAIL_EXCESSIVE_FREEZE"
    elif freezes["mid_stalls_over_1_5s"]:
        freeze_status = "WARN_MID_STALLS_OVER_1_5S"
    elif freezes["breathing_holds_0_6_to_1_5s"]:
        freeze_status = "NOTE_BREATHING_HOLDS_0_6_TO_1_5S"
    else:
        freeze_status = "PASS"

    stagnant_runs = scan["stagnant_stage_runs"]
    if any(r["duration_sec"] >= 8 for r in stagnant_runs):
        stagnant_status = "FAIL_STAGNANT_STAGE_OVER_8S"
    elif stagnant_runs:
        stagnant_status = "WARN_STAGNANT_STAGE_4_TO_8S"
    else:
        stagnant_status = "PASS"

    gates = {
        "G0_render_and_audio": "FAIL_AUDIO_CLIPPING" if info["audio_clipping_risk"] else "PASS",
        "G2_no_flat_blank_runs": "FAIL" if scan["flat_runs_over_3f"] else "PASS",
        "G3_end_hold_0_6_to_1_4s": g3_status,
        "FREEZE_mid_video": freeze_status,
        "STAGNANT_stage_over_4s": stagnant_status,
        "POPS_no_1f_flashes": "WARN" if scan["pop_frames"] else "PASS",
    }

    report = {
        "gates": gates,
        "video": info,
        "contact_sheet": {"out": str(args.out.resolve()), **sheet_meta},
        "seams_sheet": seams_meta,
        "motion_metrics": {
            "median_motion_mae": scan["median_motion_mae"],
            "freeze_crop_caption_bottom": args.crop_caption_bottom,
            "end_hold_sec": end_hold,
            "mid_frozen_sec": freezes["mid_frozen_sec"],
            "mid_frozen_ratio_pct": freezes["mid_frozen_ratio_pct"],
            "total_frozen_sec": freezes["total_frozen_sec"],
            "total_frozen_ratio_pct": freezes["total_frozen_ratio_pct"],
            "breathing_holds_0_6_to_1_5s": freezes["breathing_holds_0_6_to_1_5s"],
            "mid_stalls_over_1_5s": freezes["mid_stalls_over_1_5s"],
            "stagnant_stage_runs_over_4s": stagnant_runs,
            "flat_runs_over_3f": scan["flat_runs_over_3f"],
            "pop_frames": scan["pop_frames"],
            "detected_cuts_count": len(scan["cut_frames"]),
            "detected_cuts": scan["cut_frames"],
        },
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
