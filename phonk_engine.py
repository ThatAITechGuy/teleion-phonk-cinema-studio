#!/usr/bin/env python3
"""
Beat-Reactive Phonk Video Renderer (streams raw RGB24 directly to FFmpeg stdin).

Zero intermediate PNG frames written to disk. Supports 9:16 (1080x1920) and
16:9 (1920x1080) at 30 fps (or custom resolutions/fps), driven frame-accurately
by beat_grid.json produced by phonk_audio.py.
"""

from __future__ import annotations

import json
import math
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

FFMPEG_BIN = "/opt/homebrew/bin/ffmpeg"

FONT_AVENIR_COND = "/System/Library/Fonts/Avenir Next Condensed.ttc"
FONT_HELVETICA = "/System/Library/Fonts/HelveticaNeue.ttc"
FONT_MENLO = "/System/Library/Fonts/Menlo.ttc"


# ---------------------------------------------------------------------------
# Color & Font Helpers
# ---------------------------------------------------------------------------

def hex_to_rgb(color: str) -> Tuple[int, int, int]:
    c = color.strip().lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def lerp_rgb(c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    u = float(np.clip(t, 0.0, 1.0))
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * u)),
        int(round(c1[1] + (c2[1] - c1[1]) * u)),
        int(round(c1[2] + (c2[2] - c1[2]) * u)),
    )


def load_font(path: str, size: int, index: int = 0) -> ImageFont.FreeTypeFont:
    size = max(10, int(size))
    try:
        return ImageFont.truetype(path, size=size, index=index)
    except Exception:
        try:
            return ImageFont.truetype(FONT_HELVETICA, size=size, index=1)
        except Exception:
            return ImageFont.load_default()


# ---------------------------------------------------------------------------
# Procedural Dark-Neon Geometric Fallback Art (--no-assets)
# ---------------------------------------------------------------------------

def generate_procedural_art(
    width: int,
    height: int,
    primary: Tuple[int, int, int],
    secondary: Tuple[int, int, int],
    bg_tint: Tuple[int, int, int],
    seed: int = 42,
) -> Image.Image:
    """Sleek dark-neon synth/phonk geometric key art when --no-assets is used."""
    rng = np.random.default_rng(seed)

    # Vertical deep gradient sky -> horizon neon glow -> dark asphalt floor
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, width, dtype=np.float32)[None, :]
    horizon_y = 0.56

    arr = np.zeros((height, width, 3), dtype=np.float32)
    base_top = np.array(bg_tint, dtype=np.float32) * 0.85
    base_mid = np.array(primary, dtype=np.float32) * 0.28 + np.array(bg_tint, dtype=np.float32) * 0.7
    base_bot = np.array(bg_tint, dtype=np.float32) * 0.55

    sky_mask = (y <= horizon_y).astype(np.float32)
    t_sky = np.clip(y / horizon_y, 0.0, 1.0)
    t_floor = np.clip((y - horizon_y) / (1.0 - horizon_y), 0.0, 1.0)

    sky_col = base_top[None, None, :] * (1.0 - t_sky[:, :, None] ** 1.6) + base_mid[None, None, :] * (t_sky[:, :, None] ** 1.6)
    floor_col = base_mid[None, None, :] * ((1.0 - t_floor[:, :, None]) ** 2.2) + base_bot[None, None, :] * (1.0 - (1.0 - t_floor[:, :, None]) ** 2.2)
    arr = sky_col * sky_mask[:, :, None] + floor_col * (1.0 - sky_mask[:, :, None])
    arr = np.broadcast_to(arr, (height, width, 3)).copy()

    # Radial neon core glow behind central emblem
    cx_n = 0.0
    cy_n = horizon_y - 0.06
    dx = x - cx_n
    dy = (y - cy_n) * (height / max(1.0, float(width)))
    dist = np.sqrt(dx * dx + dy * dy)
    glow = np.exp(-dist * 2.8)[:, :, None]
    arr += glow * np.array(primary, dtype=np.float32)[None, None, :] * 0.65
    halo = np.exp(-np.abs(dist - 0.34) * 14.0)[:, :, None]
    arr += halo * np.array(secondary, dtype=np.float32)[None, None, :] * 0.45

    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(img, "RGBA")

    # Star/spark speckles in upper sky
    n_stars = 140
    sx = rng.integers(0, width, size=n_stars)
    sy = rng.integers(0, int(height * horizon_y), size=n_stars)
    for px, py in zip(sx, sy):
        r = int(rng.integers(1, 3))
        alpha = int(rng.integers(70, 190))
        draw.ellipse([px - r, py - r, px + r, py + r], fill=(240, 245, 255, alpha))

    # Perspective neon highway grid on lower half
    hy_px = int(height * horizon_y)
    vx = width // 2
    # Horizontal perspective lines
    for i in range(1, 18):
        u = (i / 17.0) ** 2.15
        yy = int(hy_px + u * (height - hy_px))
        alpha = int(75 + 145 * u)
        draw.line([(0, yy), (width, yy)], fill=(*secondary, alpha), width=max(1, int(width * 0.0022)))

    # Converging radial perspective lines
    for k in range(-12, 13):
        bx = int(vx + k * width * 0.16)
        draw.line([(vx, hy_px), (bx, height)], fill=(*primary, 150), width=max(1, int(width * 0.0022)))

    # Glowing horizon neon line
    draw.line([(0, hy_px), (width, hy_px)], fill=(*secondary, 235), width=max(2, int(height * 0.003)))

    # Geometric Chrome/Neon Phonk Octagon Core in hero focal center
    cx = width // 2
    cy = int(height * (horizon_y - 0.07))
    rad = int(min(width, height) * 0.25)
    for ring_idx, (scale, col, lw) in enumerate([
        (1.18, (*secondary, 110), 4),
        (1.00, (*primary, 230), 7),
        (0.76, (255, 255, 255, 190), 4),
        (0.50, (*secondary, 220), 5),
    ]):
        pts = []
        r_now = rad * scale
        for v in range(8):
            ang = math.radians(v * 45.0 + 22.5 + ring_idx * 11.25)
            pts.append((cx + r_now * math.cos(ang), cy + r_now * math.sin(ang)))
        pts.append(pts[0])
        draw.line(pts, fill=col, width=max(2, int(lw * width / 1080.0)))

    # Cut horizontal cyber stripes across core
    for s in range(-4, 5):
        sy_line = cy + int(s * rad * 0.21)
        half_w = int(rad * 0.92 * math.sqrt(max(0.05, 1.0 - (s / 5.2) ** 2)))
        draw.line(
            [(cx - half_w, sy_line), (cx + half_w, sy_line)],
            fill=(*bg_tint, 185),
            width=max(2, int(height * 0.0045)),
        )

    # Diagonal framing corner shards
    draw.polygon([(0, int(height * 0.14)), (int(width * 0.16), 0), (int(width * 0.24), 0), (0, int(height * 0.23))], fill=(*primary, 65))
    draw.polygon([(width, int(height * 0.16)), (int(width * 0.84), 0), (int(width * 0.76), 0), (width, int(height * 0.25))], fill=(*secondary, 55))

    return img


def load_cover_art(
    asset_path: Optional[Path],
    target_w: int,
    target_h: int,
    primary: Tuple[int, int, int],
    secondary: Tuple[int, int, int],
    bg_tint: Tuple[int, int, int],
    contrast: float = 1.12,
    saturation: float = 1.15,
    use_assets: bool = True,
    seed: int = 42,
) -> Image.Image:
    """Load and cover-scale key art to padded canvas, or generate procedural fallback."""
    if use_assets and asset_path is not None and asset_path.exists():
        raw = Image.open(asset_path).convert("RGB")
        sw, sh = raw.size
        scale = max(target_w / float(sw), target_h / float(sh))
        nw = max(target_w, int(round(sw * scale)))
        nh = max(target_h, int(round(sh * scale)))
        resized = raw.resize((nw, nh), Image.Resampling.LANCZOS)
        left = (nw - target_w) // 2
        top = (nh - target_h) // 2
        img = resized.crop((left, top, left + target_w, top + target_h))
    else:
        img = generate_procedural_art(target_w, target_h, primary, secondary, bg_tint, seed=seed)

    if abs(contrast - 1.0) > 1e-3:
        img = ImageEnhance.Contrast(img).enhance(contrast)
    if abs(saturation - 1.0) > 1e-3:
        img = ImageEnhance.Color(img).enhance(saturation)
    return img


# ---------------------------------------------------------------------------
# Precomputed Masks, Grain & Kinetic Typography Sprites
# ---------------------------------------------------------------------------

def build_vignette_scrim_scanline_mask(
    width: int,
    height: int,
    scanline_alpha: float = 0.13,
) -> np.ndarray:
    """
    Precompute combined vignette + top/bottom readability scrim + CRT scanlines
    as a uint16 fixed-point multiplier in [0..256] shaped (H, W, 1).
    """
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, width, dtype=np.float32)[None, :]

    # Cinematic elliptical vignette (keeps center crisp and bright)
    yn = (y - 0.48) * 1.95
    rad2 = (x * 0.92) ** 2 + (yn * 0.88) ** 2
    vignette = np.clip(1.06 - 0.34 * (rad2 ** 1.35), 0.52, 1.0)

    # Top gradient scrim (y=0..0.28) for clean telemetry + kinetic titles
    top_t = np.clip(1.0 - y / 0.28, 0.0, 1.0)
    top_scrim = 1.0 - 0.46 * (top_t ** 1.65)

    # Bottom gradient scrim (y=0.73..1.0) for neon FFT visualizer + timeline
    bot_t = np.clip((y - 0.72) / 0.28, 0.0, 1.0)
    bot_scrim = 1.0 - 0.66 * (bot_t ** 1.35)

    mask = vignette * top_scrim * bot_scrim

    # Subtle CRT scanlines every 3 rows (proportional on low-res preview)
    step = 3 if height >= 900 else 2
    scan = np.ones((height, 1), dtype=np.float32)
    scan[::step, 0] = 1.0 - float(np.clip(scanline_alpha, 0.0, 0.35))
    mask *= scan

    mask_q = np.clip(np.round(mask * 256.0), 0, 256).astype(np.uint16)
    return mask_q[:, :, None]


def build_grain_bank(width: int, height: int, amount: float, seed: int = 99, count: int = 6) -> List[np.ndarray]:
    """Precompute a bank of zero-mean signed int16 film-grain frames for O(1) playback."""
    if amount <= 0.1:
        return []
    rng = np.random.default_rng(seed)
    bank: List[np.ndarray] = []
    # Half-res grain upscaled by 2x via repeat looks organic like 35mm/VHS texture and is fast
    gh = (height + 1) // 2
    gw = (width + 1) // 2
    for _ in range(count):
        g = rng.normal(0.0, amount, size=(gh, gw)).astype(np.int16)
        g = np.clip(g, -36, 36)
        g_full = np.repeat(np.repeat(g, 2, axis=0), 2, axis=1)[:height, :width]
        bank.append(g_full[:, :, None])
    return bank


def _fit_font_to_width(
    draw: ImageDraw.ImageDraw,
    text: str,
    font_path: str,
    font_index: int,
    start_size: int,
    max_width: int,
    stroke_width: int,
    min_size: int = 22,
) -> ImageFont.FreeTypeFont:
    size = start_size
    while size > min_size:
        font = load_font(font_path, size, index=font_index)
        bbox = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
        if (bbox[2] - bbox[0]) <= max_width:
            return font
        size = max(min_size, int(size * 0.91))
    return load_font(font_path, min_size, index=font_index)


def prerender_card_sprite(
    title: str,
    subtitle: str,
    badge: str,
    frame_w: int,
    frame_h: int,
    primary: Tuple[int, int, int],
    secondary: Tuple[int, int, int],
    highlight: Tuple[int, int, int],
) -> Image.Image:
    """
    Pre-render a crisp kinetic typography card (badge + glowing outlined title +
    accent rule + subtitle) as a tight RGBA sprite so per-frame animation costs <2ms.
    """
    is_portrait = frame_h >= frame_w
    scale_ref = frame_w / 1080.0 if is_portrait else (frame_h / 1080.0)
    safe_w = int(frame_w * (0.86 if is_portrait else 0.76))

    # Allocate generous sprite canvas then tight-crop at the end
    pad_x = int(48 * scale_ref)
    canvas_w = safe_w + pad_x * 2
    canvas_h = int(420 * scale_ref)
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    dummy_draw = ImageDraw.Draw(canvas)

    title_up = title.strip().upper()
    sub_up = subtitle.strip().upper()
    badge_up = badge.strip().upper()

    title_stroke = max(3, int(round(7 * scale_ref)))
    sub_stroke = max(2, int(round(4 * scale_ref)))

    title_font = _fit_font_to_width(
        dummy_draw,
        title_up,
        FONT_AVENIR_COND,
        8,  # Heavy
        start_size=int(round(126 * scale_ref)),
        max_width=safe_w,
        stroke_width=title_stroke,
        min_size=max(24, int(round(44 * scale_ref))),
    )
    sub_font = _fit_font_to_width(
        dummy_draw,
        sub_up,
        FONT_AVENIR_COND,
        0,  # Bold
        start_size=int(round(42 * scale_ref)),
        max_width=int(safe_w * 0.94),
        stroke_width=sub_stroke,
        min_size=max(16, int(round(22 * scale_ref))),
    )
    badge_font = load_font(FONT_MENLO, max(12, int(round(22 * scale_ref))), index=1)

    cx = canvas_w // 2
    cursor_y = int(28 * scale_ref)

    # 1. Crisp neon badge pill
    if badge_up:
        bb = dummy_draw.textbbox((0, 0), badge_up, font=badge_font)
        bw = bb[2] - bb[0]
        bh = bb[3] - bb[1]
        pill_px = int(18 * scale_ref)
        pill_py = int(8 * scale_ref)
        x0 = cx - bw // 2 - pill_px
        x1 = cx + bw // 2 + pill_px
        y0 = cursor_y
        y1 = cursor_y + bh + pill_py * 2
        radius = max(4, int(7 * scale_ref))

        pill_layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pill_layer)
        pd.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=(10, 10, 18, 210), outline=(*primary, 245), width=max(2, int(2.5 * scale_ref)))
        pd.text((cx - bw // 2 - bb[0], y0 + pill_py - bb[1]), badge_up, font=badge_font, fill=(*primary, 255))
        canvas = Image.alpha_composite(canvas, pill_layer)
        cursor_y = y1 + int(16 * scale_ref)

    # 2. Main title with soft neon glow halo + dark drop shadow + thick stroke + bright fill
    tb = dummy_draw.textbbox((0, 0), title_up, font=title_font, stroke_width=title_stroke)
    tw = tb[2] - tb[0]
    th = tb[3] - tb[1]
    tx = cx - tw // 2 - tb[0]
    ty = cursor_y - tb[1]

    glow_layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    gd.text((tx, ty), title_up, font=title_font, fill=(*primary, 235), stroke_width=title_stroke + max(2, int(5 * scale_ref)), stroke_fill=(*primary, 210))
    glow_blur = glow_layer.filter(ImageFilter.GaussianBlur(radius=max(4.0, 13.0 * scale_ref)))
    canvas = Image.alpha_composite(canvas, glow_blur)

    text_layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    td = ImageDraw.Draw(text_layer)
    # Hard offset shadow for razor-sharp readability over busy neon art
    sh_off = max(2, int(round(6 * scale_ref)))
    td.text((tx + sh_off, ty + sh_off), title_up, font=title_font, fill=(5, 4, 12, 230), stroke_width=title_stroke, stroke_fill=(5, 4, 12, 230))
    # Subtle secondary chromatic edge left-offset
    ch_off = max(1, int(round(3 * scale_ref)))
    td.text((tx - ch_off, ty), title_up, font=title_font, fill=(*secondary, 155))
    # Main crisp title
    td.text((tx, ty), title_up, font=title_font, fill=(*highlight, 255), stroke_width=title_stroke, stroke_fill=(8, 6, 16, 255))
    canvas = Image.alpha_composite(canvas, text_layer)
    cursor_y += th + int(14 * scale_ref)

    # 3. Sleek neon divider rule
    rule_w = min(int(safe_w * 0.56), max(int(tw * 0.72), int(220 * scale_ref)))
    rule_h = max(2, int(round(4 * scale_ref)))
    rule_layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rule_layer)
    rd.rectangle([cx - rule_w // 2, cursor_y, cx + rule_w // 2, cursor_y + rule_h], fill=(*secondary, 240))
    # Bright center core highlight
    rd.rectangle([cx - rule_w // 5, cursor_y, cx + rule_w // 5, cursor_y + rule_h], fill=(255, 255, 255, 255))
    canvas = Image.alpha_composite(canvas, rule_layer)
    cursor_y += rule_h + int(14 * scale_ref)

    # 4. Crisp subtitle
    if sub_up:
        sb = dummy_draw.textbbox((0, 0), sub_up, font=sub_font, stroke_width=sub_stroke)
        sw = sb[2] - sb[0]
        sx = cx - sw // 2 - sb[0]
        sy = cursor_y - sb[1]

        sub_layer = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sub_layer)
        sub_fill = lerp_rgb(highlight, secondary, 0.35)
        sd.text((sx, sy), sub_up, font=sub_font, fill=(*sub_fill, 248), stroke_width=sub_stroke, stroke_fill=(6, 6, 14, 245))
        canvas = Image.alpha_composite(canvas, sub_layer)

    bbox = canvas.getbbox()
    if bbox is None:
        return canvas
    pad = max(6, int(10 * scale_ref))
    crop_box = (
        max(0, bbox[0] - pad),
        max(0, bbox[1] - pad),
        min(canvas_w, bbox[2] + pad),
        min(canvas_h, bbox[3] + pad),
    )
    return canvas.crop(crop_box)


# ---------------------------------------------------------------------------
# Per-Frame Vectorized FX & Overlays
# ---------------------------------------------------------------------------

def apply_chroma_aberration(arr: np.ndarray, shift_x: int, shift_y: int = 0) -> np.ndarray:
    """Fast pure-NumPy RGB chromatic aberration split (shifts R right, B left)."""
    if shift_x <= 0 and shift_y <= 0:
        return arr
    out = arr.copy()
    h, w, _ = arr.shape
    sx = min(shift_x, w // 6)
    sy = min(shift_y, h // 12)
    if sx > 0:
        out[:, sx:, 0] = arr[:, :-sx, 0]
        out[:, :-sx, 2] = arr[:, sx:, 2]
    if sy > 0:
        out[sy:, :, 0] = out[:-sy, :, 0]
        out[:-sy, :, 2] = out[sy:, :, 2]
    return out


def apply_vhs_glitch_slices(
    arr: np.ndarray,
    snare_energy: float,
    drop_impact: float,
    glitch_intensity: float,
    frame_idx: int,
    primary: Tuple[int, int, int],
    secondary: Tuple[int, int, int],
) -> np.ndarray:
    """Horizontal VHS tape glitch slice displacement synced to snares & drops."""
    strength = max(snare_energy * 1.15, drop_impact * 1.25) * glitch_intensity
    # Occasional subtle VHS tracking twitch on high-glitch presets (Memphis VHS)
    if strength < 0.28:
        if glitch_intensity >= 1.2 and (frame_idx % 19 == 0):
            strength = 0.34
        else:
            return arr

    h, w, _ = arr.shape
    rng = np.random.default_rng(frame_idx * 7919 + 31)
    n_slices = min(11, max(3, int(3 + strength * 6.0)))
    max_shift = max(8, int(w * 0.055 * min(1.5, strength)))

    for idx in range(n_slices):
        sh = int(rng.integers(max(4, h // 220), max(10, h // 48)))
        y0 = int(rng.integers(0, max(1, h - sh)))
        dx = int(rng.integers(-max_shift, max_shift + 1))
        if dx == 0:
            continue
        arr[y0 : y0 + sh] = np.roll(arr[y0 : y0 + sh], dx, axis=1)
        # Subtle neon VHS tracking flash on thin slices
        if idx < 2 and sh <= max(16, h // 90):
            tint = np.array(primary if idx == 0 else secondary, dtype=np.uint16)
            arr[y0 : y0 + sh] = np.clip((arr[y0 : y0 + sh].astype(np.uint16) * 3 + tint) >> 2, 0, 255).astype(np.uint8)
    return arr


def draw_speedlines_and_shockwave(
    img: Image.Image,
    frame_data: Dict[str, Any],
    drop_times_s: List[float],
    primary: Tuple[int, int, int],
    secondary: Tuple[int, int, int],
    speedlines_strength: float,
    frame_idx: int,
) -> Image.Image:
    """Draw outer-edge diagonal speedlines on high-energy bars + expanding drop shockwaves."""
    w, h = img.size
    kick = float(frame_data["kick_energy"])
    rms = float(frame_data["rms"])
    drop_imp = float(frame_data["drop_impact"])
    sec = str(frame_data["section"])
    t_s = float(frame_data["time"])

    want_speed = speedlines_strength > 0.05 and (
        sec in ("drop", "climax") or kick > 0.44 or rms > 0.62 or drop_imp > 0.1
    )
    want_ring = drop_imp > 0.03

    if not want_speed and not want_ring:
        return img

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    scale_ref = min(w, h) / 1080.0

    # Diagonal outer-frame speedlines (keeps focal center clean!)
    if want_speed:
        energy = float(np.clip((0.45 * kick + 0.35 * rms + 0.65 * drop_imp) * speedlines_strength, 0.0, 1.3))
        rng = np.random.default_rng(frame_idx * 104729 + 17)
        n_lines = int(12 + 24 * min(1.0, energy))
        cx, cy = w * 0.5, h * 0.52
        diag = math.hypot(w, h) * 0.58
        for i in range(n_lines):
            ang = float(rng.uniform(0.0, 2.0 * math.pi))
            r_inner = diag * float(rng.uniform(0.56, 0.78))
            r_outer = diag * float(rng.uniform(0.95, 1.15))
            x0 = cx + r_inner * math.cos(ang)
            y0 = cy + r_inner * math.sin(ang)
            x1 = cx + r_outer * math.cos(ang)
            y1 = cy + r_outer * math.sin(ang)
            col = primary if (i % 3 == 0) else (secondary if i % 3 == 1 else (255, 255, 255))
            alpha = int(np.clip(55 + 145 * energy * float(rng.uniform(0.5, 1.0)), 30, 215))
            lw = max(1, int(round(rng.uniform(1.5, 4.2) * scale_ref)))
            draw.line([(x0, y0), (x1, y1)], fill=(*col, alpha), width=lw)

    # Expanding radial neon shockwave rings on beat drops
    if want_ring:
        cx, cy = w * 0.5, h * 0.52
        for dt_drop in drop_times_s:
            dt = t_s - dt_drop
            if 0.0 <= dt < 0.78:
                u = dt / 0.78
                fade = max(0.0, (1.0 - u) ** 1.25)
                r1 = (0.06 + 0.92 * (u ** 0.65)) * max(w, h) * 0.58
                r2 = r1 * 0.78
                lw1 = max(2, int(round((14.0 * fade + 2.0) * scale_ref)))
                lw2 = max(1, int(round((7.0 * fade + 1.0) * scale_ref)))
                draw.ellipse([cx - r1, cy - r1, cx + r1, cy + r1], outline=(*primary, int(235 * fade)), width=lw1)
                draw.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], outline=(*secondary, int(195 * fade)), width=lw2)
                if u < 0.22:
                    r3 = r1 * 0.45
                    draw.ellipse([cx - r3, cy - r3, cx + r3, cy + r3], outline=(255, 255, 255, int(220 * (1.0 - u / 0.22))), width=max(2, int(5 * scale_ref)))

    out = img.copy()
    out.paste(overlay, (0, 0), overlay)
    return out


def draw_mirrored_visualizer(
    img: Image.Image,
    spectrum: List[float],
    peak_caps: np.ndarray,
    primary: Tuple[int, int, int],
    secondary: Tuple[int, int, int],
    highlight: Tuple[int, int, int],
    kick_energy: float,
) -> Tuple[Image.Image, np.ndarray]:
    """
    24-band mirrored FFT neon audio visualizer in the lower safe band.
    Mirrored symmetrically left/right (48 crisp bars) with downward reflection
    and peak-hold caps. Rendered in a tight strip for high speed.
    """
    w, h = img.size
    is_portrait = h >= w
    n_bands = len(spectrum)
    if n_bands == 0:
        return img, peak_caps

    spec = np.clip(np.asarray(spectrum, dtype=np.float32), 0.0, 1.0)
    # Peak-hold caps rise immediately and fall smoothly
    if peak_caps.shape[0] != n_bands:
        peak_caps = spec.copy()
    else:
        peak_caps = np.maximum(spec, np.maximum(0.0, peak_caps - 0.022))

    # Layout in clean lower band (never overlapping hero center or bottom bar)
    y_base = int(h * (0.870 if is_portrait else 0.855))
    max_up = int(h * (0.094 if is_portrait else 0.135))
    max_down = int(h * (0.028 if is_portrait else 0.036))

    strip_top = max(0, y_base - max_up - 22)
    strip_bot = min(h, y_base + max_down + 18)
    strip_h = strip_bot - strip_top
    base_local = y_base - strip_top

    x_margin = int(w * (0.072 if is_portrait else 0.12))
    total_span = w - 2 * x_margin
    n_total_bars = n_bands * 2
    slot_w = total_span / float(n_total_bars)
    bar_w = max(2, int(round(slot_w * 0.66)))
    half_cx = w * 0.5

    bars_layer = Image.new("RGBA", (w, strip_h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bars_layer)

    # Crisp neon horizon baseline
    line_alpha = int(165 + 75 * min(1.0, kick_energy))
    bd.rectangle(
        [x_margin, base_local - 1, w - x_margin, base_local + 1],
        fill=(*secondary, line_alpha),
    )

    cap_h = max(2, int(round(3.5 * (w / 1080.0))))
    corner_r = max(1, bar_w // 3)

    for b in range(n_bands):
        val = float(spec[b])
        cap_v = float(peak_caps[b])
        u = b / max(1.0, float(n_bands - 1))
        col = lerp_rgb(primary, secondary, u)
        # Boost hot bars toward crisp highlight
        if val > 0.72:
            col = lerp_rgb(col, highlight, (val - 0.72) * 1.4)

        up_h = max(3, int(round((val ** 1.08) * max_up)))
        down_h = max(2, int(round((val ** 1.15) * max_down)))
        cap_y = base_local - max(up_h + 4, int(round((cap_v ** 1.08) * max_up)) + 4)

        # Symmetrical left & right bar positions (bass bands in center -> highs at edges)
        offset = (b + 0.5) * slot_w
        for sign in (-1.0, 1.0):
            bx_center = half_cx + sign * offset
            x0 = int(round(bx_center - bar_w * 0.5))
            x1 = x0 + bar_w

            # Upward primary neon bar
            bd.rounded_rectangle(
                [x0, base_local - up_h, x1, base_local - 2],
                radius=corner_r,
                fill=(*col, 242),
            )
            # Subtle inner white core on high-energy bars
            if up_h > 14 and val > 0.45 and bar_w >= 6:
                bd.rectangle(
                    [x0 + bar_w // 3, base_local - up_h + 3, x1 - bar_w // 3, base_local - 3],
                    fill=(255, 255, 255, int(130 * val)),
                )

            # Downward reflection bar
            bd.rectangle(
                [x0, base_local + 3, x1, base_local + 3 + down_h],
                fill=(*col, 92),
            )

            # Floating peak-hold cap
            if cap_v > 0.08:
                bd.rectangle(
                    [x0, max(2, cap_y - cap_h), x1, max(2 + cap_h, cap_y)],
                    fill=(*highlight, 235),
                )

    # Fast soft neon bloom behind the sharp bars (only on compact strip_h!)
    glow = bars_layer.filter(ImageFilter.GaussianBlur(radius=max(3.0, 7.0 * (w / 1080.0))))
    combined = Image.alpha_composite(glow, bars_layer)

    out = img.copy()
    out.paste(combined, (0, strip_top), combined)
    return out, peak_caps


def draw_telemetry_chrome(
    img: Image.Image,
    preset: Dict[str, Any],
    frame_data: Dict[str, Any],
    drop_times_s: List[float],
    primary: Tuple[int, int, int],
    secondary: Tuple[int, int, int],
    highlight: Tuple[int, int, int],
) -> Image.Image:
    """Subtle top studio telemetry header + bottom neon timeline progress bar."""
    w, h = img.size
    is_portrait = h >= w
    scale_ref = (w / 1080.0) if is_portrait else (h / 1080.0)
    margin_x = int(w * (0.072 if is_portrait else 0.055))

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_meta = load_font(FONT_MENLO, max(11, int(round(20 * scale_ref))), index=1)
    font_small = load_font(FONT_MENLO, max(10, int(round(18 * scale_ref))), index=0)

    bpm = int(round(float(preset["bpm"])))
    style_lbl = str(preset.get("style_label", "PHONK")).upper()
    title_lbl = str(preset.get("title", "PHONK REEL")).upper()
    t_s = float(frame_data["time"])
    dur_s = float(preset["duration_s"])
    progress = float(np.clip(t_s / max(0.01, dur_s), 0.0, 1.0))
    kick = float(frame_data["kick_energy"])
    phase = float(frame_data["phase_in_beat"])
    sec = str(frame_data["section"]).upper()

    # ---- TOP TELEMETRY BAR ----
    top_y = int(h * (0.036 if is_portrait else 0.042))
    # Beat-synced LED pulse indicator
    pulse = max(kick, max(0.0, 1.0 - phase * 3.5))
    dot_r = max(4, int(round((5.5 + 3.0 * pulse) * scale_ref)))
    dot_cx = margin_x + dot_r
    dot_cy = top_y + int(11 * scale_ref)
    draw.ellipse([dot_cx - dot_r - 3, dot_cy - dot_r - 3, dot_cx + dot_r + 3, dot_cy + dot_r + 3], fill=(*primary, int(110 * pulse)))
    draw.ellipse([dot_cx - dot_r, dot_cy - dot_r, dot_cx + dot_r, dot_cy + dot_r], fill=(*primary, 255))

    left_txt = f"{bpm} BPM // {style_lbl}"
    right_txt = "TELEION PHONK STUDIO"
    draw.text((dot_cx + dot_r + int(12 * scale_ref), top_y), left_txt, font=font_meta, fill=(*highlight, 230))
    rb = draw.textbbox((0, 0), right_txt, font=font_small)
    rw = rb[2] - rb[0]
    draw.text((w - margin_x - rw, top_y + int(2 * scale_ref)), right_txt, font=font_small, fill=(*secondary, 215))

    # Thin sleek top hairline
    line_y = top_y + int(34 * scale_ref)
    draw.rectangle([margin_x, line_y, w - margin_x, line_y + max(1, int(2 * scale_ref))], fill=(255, 255, 255, 45))
    accent_w = int((w - 2 * margin_x) * (0.14 + 0.14 * pulse))
    draw.rectangle([margin_x, line_y, margin_x + accent_w, line_y + max(2, int(2.5 * scale_ref))], fill=(*primary, 225))

    # ---- BOTTOM TIMELINE PROGRESS BAR ----
    bar_y = int(h * (0.930 if is_portrait else 0.922))
    bar_h = max(3, int(round(6 * scale_ref)))
    track_w = w - 2 * margin_x

    # Background track
    draw.rounded_rectangle([margin_x, bar_y, w - margin_x, bar_y + bar_h], radius=bar_h // 2, fill=(255, 255, 255, 55))

    # Drop marker ticks on timeline
    for dt_drop in drop_times_s:
        du = float(np.clip(dt_drop / max(0.01, dur_s), 0.0, 1.0))
        dx = margin_x + int(round(du * track_w))
        draw.rectangle([dx - 1, bar_y - int(5 * scale_ref), dx + 1, bar_y + bar_h + int(5 * scale_ref)], fill=(*secondary, 210))

    # Filled neon progress
    fill_x = margin_x + max(bar_h, int(round(progress * track_w)))
    draw.rounded_rectangle([margin_x, bar_y, fill_x, bar_y + bar_h], radius=bar_h // 2, fill=(*primary, 245))
    # Bright glowing playhead tip
    tip_r = max(4, int(round(6 * scale_ref)))
    draw.ellipse([fill_x - tip_r, bar_y + bar_h // 2 - tip_r, fill_x + tip_r, bar_y + bar_h // 2 + tip_r], fill=(255, 255, 255, 255))

    # Bottom caption row
    cap_y = bar_y + bar_h + int(12 * scale_ref)
    bot_left = f"[{sec}] // {title_lbl}"
    bot_right = f"{t_s:05.2f}s / {dur_s:05.2f}s"
    draw.text((margin_x, cap_y), bot_left, font=font_small, fill=(*highlight, 220))
    brb = draw.textbbox((0, 0), bot_right, font=font_small)
    brw = brb[2] - brb[0]
    draw.text((w - margin_x - brw, cap_y), bot_right, font=font_small, fill=(*secondary, 225))

    out = img.copy()
    out.paste(overlay, (0, 0), overlay)
    return out


def composite_active_card(
    img: Image.Image,
    cards_compiled: List[Dict[str, Any]],
    frame_data: Dict[str, Any],
    frame_idx: int,
) -> Image.Image:
    """Composite beat-synced kinetic typography sprite cleanly in the safe upper zone."""
    t_s = float(frame_data["time"])
    beat = float(frame_data["beat"])
    kick = float(frame_data["kick_energy"])
    cowbell = float(frame_data["cowbell_energy"])
    snare = float(frame_data["snare_energy"])
    drop_imp = float(frame_data["drop_impact"])

    active = None
    for c in cards_compiled:
        if c["start_s"] <= t_s <= c["end_s"]:
            active = c
            break
    if active is None:
        return img

    w, h = img.size
    is_portrait = h >= w
    sprite: Image.Image = active["sprite"]

    # Crisp entrance punch & clean exit fade
    dt_in = t_s - active["start_s"]
    dt_out = active["end_s"] - t_s
    alpha = 1.0
    enter_scale = 1.0
    if dt_in < 0.14:
        u = dt_in / 0.14
        alpha = min(1.0, u * 1.4)
        # Elastic slam from 1.24 -> 1.0
        enter_scale = 1.0 + 0.24 * ((1.0 - u) ** 2.2)
    if dt_out < 0.10:
        alpha = min(alpha, max(0.0, dt_out / 0.10))

    if alpha <= 0.02:
        return img

    # Beat-synced pop scale (bounded so text NEVER touches side margins)
    beat_pop = 1.0 + 0.055 * kick + 0.035 * cowbell + 0.075 * drop_imp
    scale = min(1.16, enter_scale * beat_pop)

    sw, sh = sprite.size
    nw = max(1, int(round(sw * scale)))
    nh = max(1, int(round(sh * scale)))
    # Clamp scaled width strictly inside 92% of frame width so zero clipping can occur
    max_allowed_w = int(w * 0.92)
    if nw > max_allowed_w:
        clamp_ratio = max_allowed_w / float(nw)
        nw = max_allowed_w
        nh = max(1, int(round(nh * clamp_ratio)))

    scaled = sprite.resize((nw, nh), Image.Resampling.BILINEAR)
    if alpha < 0.99:
        r, g, b, a = scaled.split()
        a = a.point(lambda p: int(p * alpha))
        scaled = Image.merge("RGBA", (r, g, b, a))

    # Placement cleanly in upper dark headroom (below top telemetry, above hero focal center)
    zone = active.get("zone", "upper")
    if zone == "lower_mid":
        cy = int(h * (0.68 if is_portrait else 0.62))
    else:
        cy = int(h * (0.172 if is_portrait else 0.220))

    # Subtle micro-glitch horizontal jitter on loud snare hits
    jitter_x = 0
    if snare > 0.58:
        jitter_x = int(round((1 if frame_idx % 2 == 0 else -1) * 8.0 * snare * (w / 1080.0)))

    top_safe = int(h * 0.082)
    px = (w - nw) // 2 + jitter_x
    py = max(top_safe, cy - nh // 2)

    out = img.copy()
    out.paste(scaled, (px, py), scaled)
    return out


# ---------------------------------------------------------------------------
# Contact Sheet (2x3) & Poster Thumbnail Generators
# ---------------------------------------------------------------------------

def save_contact_sheet(
    captured: List[Tuple[int, Dict[str, Any], Image.Image]],
    preset: Dict[str, Any],
    out_path: Path,
    primary: Tuple[int, int, int],
    secondary: Tuple[int, int, int],
) -> None:
    """Assemble 6 captured frames into a crisp 2x3 (3 cols x 2 rows) contact sheet PNG."""
    if not captured:
        return

    src_w, src_h = captured[0][2].size
    is_portrait = src_h >= src_w
    tile_w = 380 if is_portrait else 520
    tile_h = int(round(tile_w * (src_h / float(src_w))))

    cols, rows = 3, 2
    gutter = 18
    header_h = 74
    label_h = 30
    sheet_w = cols * tile_w + (cols + 1) * gutter
    sheet_h = header_h + rows * (tile_h + label_h) + (rows + 1) * gutter

    sheet = Image.new("RGB", (sheet_w, sheet_h), (12, 12, 18))
    draw = ImageDraw.Draw(sheet)

    title_font = load_font(FONT_AVENIR_COND, 34, index=8)
    meta_font = load_font(FONT_MENLO, 16, index=1)
    lbl_font = load_font(FONT_MENLO, 15, index=1)

    # Top banner
    draw.rectangle([0, 0, sheet_w, header_h], fill=(18, 18, 28))
    draw.rectangle([0, header_h - 3, sheet_w, header_h], fill=primary)
    hdr_left = f"{preset['title'].upper()}  //  {preset['style_label'].upper()}"
    hdr_right = f"{int(round(preset['bpm']))} BPM  |  {src_w}x{src_h} @ {preset['fps']}FPS  |  2x3 QA SHEET"
    rb = draw.textbbox((0, 0), hdr_right, font=meta_font)
    rw = rb[2] - rb[0]
    max_left_w = max(200, sheet_w - rw - gutter * 3)
    title_font = _fit_font_to_width(draw, hdr_left, FONT_AVENIR_COND, 8, 34, max_left_w, stroke_width=0, min_size=18)
    lb = draw.textbbox((0, 0), hdr_left, font=title_font)
    lh = lb[3] - lb[1]
    draw.text((gutter, (header_h - lh) // 2 - lb[1] - 2), hdr_left, font=title_font, fill=(250, 250, 255))
    draw.text((sheet_w - gutter - rw, 28), hdr_right, font=meta_font, fill=secondary)

    for idx, (f_idx, fdata, fimg) in enumerate(captured[:6]):
        r = idx // cols
        c = idx % cols
        x0 = gutter + c * (tile_w + gutter)
        y0 = header_h + gutter + r * (tile_h + label_h + gutter)

        # Panel caption bar
        draw.rectangle([x0, y0, x0 + tile_w, y0 + label_h], fill=(24, 24, 36))
        sec = str(fdata["section"]).upper()
        t_s = float(fdata["time"])
        lbl = f"#{idx + 1}  {t_s:05.2f}s  [{sec}]  K:{fdata['kick_energy']:.2f}"
        draw.text((x0 + 10, y0 + 6), lbl, font=lbl_font, fill=(235, 240, 250))

        thumb = fimg.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x0, y0 + label_h))
        draw.rectangle([x0, y0, x0 + tile_w, y0 + label_h + tile_h], outline=(60, 62, 82), width=1)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG", optimize=True)


def save_poster_thumbnail(frame_img: Image.Image, out_path: Path) -> None:
    """Save crisp poster thumbnail PNG (max 720px short edge to keep disk footprint lean)."""
    w, h = frame_img.size
    short_edge = min(w, h)
    if short_edge > 720:
        ratio = 720.0 / float(short_edge)
        img_out = frame_img.resize((int(round(w * ratio)), int(round(h * ratio))), Image.Resampling.LANCZOS)
    else:
        img_out = frame_img
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img_out.save(out_path, format="PNG", optimize=True)


# ---------------------------------------------------------------------------
# Main Streaming Render Pipeline
# ---------------------------------------------------------------------------

def render_phonk_video(
    preset: Dict[str, Any],
    beat_grid: Dict[str, Any],
    wav_path: Path,
    out_mp4: Path,
    project_root: Path,
    use_assets: bool = True,
    crf: int = 23,
    maxrate_kbps: int = 9500,
    ffmpeg_preset: str = "medium",
    contact_sheet_path: Optional[Path] = None,
    poster_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Render a beat-synced Phonk MP4 by streaming raw RGB24 directly to FFmpeg stdin.
    Also emits a 2x3 contact sheet PNG and poster thumbnail PNG if paths are given.
    """
    t0 = time.perf_counter()
    width, height = int(preset["resolution"][0]), int(preset["resolution"][1])
    fps = float(beat_grid["fps"])
    bpm = float(beat_grid["bpm"])
    beat_s = 60.0 / bpm
    frames_meta: List[Dict[str, Any]] = beat_grid["frames"]
    num_frames = len(frames_meta)
    drop_times_s: List[float] = list(beat_grid.get("drop_times_s", []))

    pal = preset.get("palette", {})
    primary = hex_to_rgb(pal.get("primary", "#FF1E56"))
    secondary = hex_to_rgb(pal.get("secondary", "#00F0FF"))
    highlight = hex_to_rgb(pal.get("highlight", "#FFFFFF"))
    bg_tint = hex_to_rgb(pal.get("bg_tint", "#0D0614"))

    fx = preset.get("fx", {})
    punch_zoom = float(fx.get("punch_zoom", 0.085))
    kb_zoom = float(fx.get("ken_burns_zoom", 0.08))
    shake_px = float(fx.get("shake_px", 16.0)) * (min(width, height) / 1080.0)
    chroma_px = float(fx.get("chroma_split_px", 20.0)) * (width / 1080.0)
    glitch_int = float(fx.get("glitch_intensity", 1.0))
    scan_alpha = float(fx.get("scanline_alpha", 0.13))
    grain_amt = float(fx.get("grain_amount", 9.0))
    speed_str = float(fx.get("speedlines_strength", 1.0))
    contrast = float(fx.get("contrast", 1.12))
    saturation = float(fx.get("saturation", 1.16))
    seed = int(preset.get("seed", 1337))

    # Padded source canvas (1.24x) for smooth zoom/Ken Burns/shake without border artifacts
    pad_scale = 1.24
    src_w = int(round(width * pad_scale))
    src_h = int(round(height * pad_scale))
    asset_rel = preset.get("asset")
    asset_path = (project_root / asset_rel) if asset_rel else None
    used_asset = bool(use_assets and asset_path is not None and asset_path.exists())

    base_img = load_cover_art(
        asset_path=asset_path,
        target_w=src_w,
        target_h=src_h,
        primary=primary,
        secondary=secondary,
        bg_tint=bg_tint,
        contrast=contrast,
        saturation=saturation,
        use_assets=use_assets,
        seed=seed,
    )

    # Precompute static vignette+scrim+scanline LUT and film grain bank
    vig_mask_u16 = build_vignette_scrim_scanline_mask(width, height, scanline_alpha=scan_alpha)
    grain_bank = build_grain_bank(width, height, amount=grain_amt, seed=seed + 55, count=6)

    # Compile kinetic typography cards once
    cards_compiled: List[Dict[str, Any]] = []
    for card in preset.get("cards", []):
        if "start_s" in card and "end_s" in card:
            s_s = float(card["start_s"])
            e_s = float(card["end_s"])
        else:
            s_s = float(card.get("start_beat", 0.0)) * beat_s
            e_s = float(card.get("end_beat", 4.0)) * beat_s
        sprite = prerender_card_sprite(
            title=str(card.get("title", "")),
            subtitle=str(card.get("subtitle", "")),
            badge=str(card.get("badge", "")),
            frame_w=width,
            frame_h=height,
            primary=primary,
            secondary=secondary,
            highlight=highlight,
        )
        cards_compiled.append(
            {
                "start_s": s_s,
                "end_s": e_s,
                "zone": card.get("zone", "upper"),
                "sprite": sprite,
            }
        )

    # Choose 6 diverse, peak-impact frames for 2x3 contact sheet (never landing in fade gaps!)
    def _snap_away_from_fade(idx: int) -> int:
        t_cand = idx / fps
        for c in cards_compiled:
            if c["start_s"] - 0.12 <= t_cand < c["start_s"] + 0.22:
                return min(num_frames - 1, int(round((c["start_s"] + 0.28) * fps)))
            if c["end_s"] - 0.16 < t_cand <= c["end_s"] + 0.12:
                return max(0, int(round((c["end_s"] - 0.28) * fps)))
        return idx

    if len(cards_compiled) >= 6:
        # Spread across distinct cards (e.g. Intro, Learning 01..04, Outro) with drops highlighted
        pick_card_idxs = [0, 2, 3, 4, 5, len(cards_compiled) - 1]
        sample_indices = []
        for ci in pick_card_idxs:
            c = cards_compiled[ci]
            # Prefer a drop inside this card if present, else 38% into card
            t_pick = c["start_s"] + min(0.65, (c["end_s"] - c["start_s"]) * 0.40)
            for dt_drop in drop_times_s:
                if c["start_s"] - 0.05 <= dt_drop <= c["end_s"] - 0.25:
                    t_pick = dt_drop + 0.16
                    break
            sample_indices.append(min(num_frames - 1, max(0, int(round(t_pick * fps)))))
    else:
        sample_fracs = [0.08, 0.25, 0.36, 0.58, 0.75, 0.90]
        sample_indices = [min(num_frames - 1, max(0, int(round(fr * (num_frames - 1))))) for fr in sample_fracs]
        if drop_times_s:
            d1_idx = min(num_frames - 1, max(0, int(round((drop_times_s[0] + 0.16) * fps))))
            sample_indices[2] = d1_idx
        if len(drop_times_s) > 1:
            d2_idx = min(num_frames - 1, max(0, int(round((drop_times_s[1] + 0.16) * fps))))
            sample_indices[4] = d2_idx
        sample_indices = [_snap_away_from_fade(i) for i in sample_indices]

    sample_set = sorted(set(sample_indices))
    while len(sample_set) < min(6, num_frames):
        for cand in range(num_frames):
            if cand not in sample_set:
                sample_set.append(cand)
                break
        sample_set.sort()
    sample_targets = set(sample_set[:6])

    # Poster picks right on Drop 1 peak + visible card (or 55% frame)
    poster_idx = sample_set[min(2, len(sample_set) - 1)]

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        FFMPEG_BIN,
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{width}x{height}",
        "-r",
        f"{fps:.6f}",
        "-i",
        "pipe:0",
        "-i",
        str(wav_path),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-preset",
        ffmpeg_preset,
        "-crf",
        str(crf),
        "-maxrate",
        f"{maxrate_kbps}k",
        "-bufsize",
        f"{maxrate_kbps * 2}k",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-shortest",
        str(out_mp4),
    ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    peak_caps = np.zeros(24, dtype=np.float32)
    captured_frames: List[Tuple[int, Dict[str, Any], Image.Image]] = []
    poster_frame: Optional[Image.Image] = None
    shake_rng = np.random.default_rng(seed + 404)
    primary_f = np.array(primary, dtype=np.float32)
    highlight_f = np.array(highlight, dtype=np.float32)

    try:
        for f_idx, fdata in enumerate(frames_meta):
            prog = f_idx / max(1.0, float(num_frames - 1))
            kick = float(fdata["kick_energy"])
            snare = float(fdata["snare_energy"])
            bass = float(fdata["bass_energy"])
            drop_imp = float(fdata["drop_impact"])

            # 1. Beat-synced punch-zoom + Ken Burns camera drift + kick shake
            zoom = 1.0 + kb_zoom * prog + punch_zoom * (0.72 * kick + 0.35 * drop_imp + 0.16 * bass)
            # Total available scale inside padded src canvas is pad_scale (1.24)
            eff_scale = min(pad_scale - 0.02, zoom)
            inv_s = pad_scale / eff_scale  # maps output pixels -> src canvas coords
            # Actually: we want crop window of size (src_w / zoom, src_h / zoom) mapped to (width, height):
            # When zoom=1.0, crop_w = width * 1.08 (showing ~87% of padded 1.24x source -> 8% pan margin).
            # When zoom=1.18, crop_w shrinks -> zooms in cleanly!
            base_crop_factor = 1.12 / eff_scale
            crop_w = width * base_crop_factor
            crop_h = height * base_crop_factor
            inv_step_x = crop_w / float(width)
            inv_step_y = crop_h / float(height)

            # Smooth sinusoidal Ken Burns pan inside safe margin
            max_pan_x = max(0.0, (src_w - crop_w) * 0.42)
            max_pan_y = max(0.0, (src_h - crop_h) * 0.42)
            pan_x = math.sin(prog * math.pi * 1.8) * max_pan_x * 0.55
            pan_y = math.cos(prog * math.pi * 1.4) * max_pan_y * 0.45

            # Kick & drop micro-shake
            sh_amp = shake_px * (kick ** 1.45 + 1.15 * drop_imp)
            if sh_amp > 0.4:
                pan_x += float(shake_rng.uniform(-sh_amp, sh_amp))
                pan_y += float(shake_rng.uniform(-sh_amp, sh_amp))

            ox = float(np.clip((src_w - crop_w) * 0.5 + pan_x, 0.0, max(0.0, src_w - crop_w)))
            oy = float(np.clip((src_h - crop_h) * 0.5 + pan_y, 0.0, max(0.0, src_h - crop_h)))

            warped = base_img.transform(
                (width, height),
                Image.Transform.AFFINE,
                (inv_step_x, 0.0, ox, 0.0, inv_step_y, oy),
                resample=Image.Resampling.BILINEAR,
            )

            arr = np.asarray(warped, dtype=np.uint8)

            # 2. RGB Chromatic Aberration split on kicks, 808s, and drops
            cx_shift = int(round(chroma_px * (0.08 + 0.62 * kick + 0.30 * bass + 0.90 * drop_imp)))
            cy_shift = int(round(4.0 * drop_imp * (height / 1920.0))) if drop_imp > 0.32 else 0
            if cx_shift >= 2:
                arr = apply_chroma_aberration(arr, cx_shift, cy_shift)
            else:
                arr = arr.copy()

            # 3. Snare horizontal VHS glitch slice displacement
            arr = apply_vhs_glitch_slices(arr, snare, drop_imp, glitch_int, f_idx, primary, secondary)

            # 4. Drop impact flash (controlled neon highlight burst)
            if drop_imp > 0.04:
                flash_a = float(np.clip((drop_imp ** 1.6) * 0.32, 0.0, 0.32))
                flash_col = (0.55 * highlight_f + 0.45 * primary_f) * flash_a
                arr = np.clip(arr.astype(np.float32) * (1.0 - flash_a * 0.35) + flash_col[None, None, :], 0, 255).astype(np.uint8)

            # 5. Vignette + readability scrim + CRT scanlines + film grain (vectorized fixed-point)
            shaded = (arr.astype(np.uint16) * vig_mask_u16) >> 8
            if grain_bank:
                shaded = np.clip(shaded.astype(np.int16) + grain_bank[f_idx % len(grain_bank)], 0, 255).astype(np.uint8)
            else:
                shaded = shaded.astype(np.uint8)

            frame_img = Image.fromarray(shaded, mode="RGB")

            # 6. Speedlines + Drop shockwaves
            frame_img = draw_speedlines_and_shockwave(
                frame_img, fdata, drop_times_s, primary, secondary, speed_str, f_idx
            )

            # 7. 24-band mirrored FFT neon visualizer
            frame_img, peak_caps = draw_mirrored_visualizer(
                frame_img, fdata["spectrum"], peak_caps, primary, secondary, highlight, kick
            )

            # 8. Kinetic typography card
            frame_img = composite_active_card(frame_img, cards_compiled, fdata, f_idx)

            # 9. Top/bottom telemetry chrome
            frame_img = draw_telemetry_chrome(
                frame_img, preset, fdata, drop_times_s, primary, secondary, highlight
            )

            # Stream raw RGB24 bytes directly to FFmpeg stdin
            proc.stdin.write(frame_img.tobytes())

            # Capture selected contact-sheet / poster frames in memory
            if f_idx in sample_targets:
                captured_frames.append((f_idx, fdata, frame_img.copy()))
            if f_idx == poster_idx:
                poster_frame = frame_img.copy()

        proc.stdin.close()
        stderr_bytes = proc.stderr.read() if proc.stderr else b""
        if proc.stderr:
            proc.stderr.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg exited with code {ret}: {stderr_bytes.decode('utf-8', errors='replace')}")
    except Exception:
        try:
            proc.kill()
            if proc.stderr:
                proc.stderr.close()
        except Exception:
            pass
        raise

    if contact_sheet_path is not None and captured_frames:
        save_contact_sheet(captured_frames, preset, contact_sheet_path, primary, secondary)

    if poster_path is not None and poster_frame is not None:
        save_poster_thumbnail(poster_frame, poster_path)

    elapsed_s = round(time.perf_counter() - t0, 2)
    return {
        "out_mp4": str(out_mp4),
        "frames": num_frames,
        "resolution": [width, height],
        "fps": fps,
        "used_asset": used_asset,
        "render_seconds": elapsed_s,
        "avg_fps_speed": round(num_frames / max(0.01, elapsed_s), 2),
        "contact_sheet": str(contact_sheet_path) if contact_sheet_path else None,
        "poster": str(poster_path) if poster_path else None,
    }
