#!/usr/bin/env python3
"""Composable Insert-Between-Layer Audio DAG Engine (Pure NumPy DSP).

Architecture:
  4 Independent Stems:  808_sub | melody_lead | drums | atmos_vocal
       |                   |           |         |           |
       +-> [Insertable FX Sublayer Chains per Stem (0..N nodes)]
       |
       +-> Active Stem Mix Bus (Mute / Solo / Gain)
       |
       +-> [Insertable Master FX Sublayer Chain (0..N nodes)]
       |
       +-> Soft Ceiling + Two-Pass FFmpeg EBU R128 Normalization (-14.0 LUFS, <= -1.0 dBTP)

12 Pluggable DSP FX Sublayers:
  1. tape_saturation       7. formant_chop_gate
  2. bitcrush_12bit        8. sub_harmonic_exciter
  3. wow_flutter_vhs       9. sidechain_duck
  4. half_time_warp       10. rain_vinyl_foley
  5. cavern_reverb        11. eq_tilt_dark
  6. chorus_drift         12. haas_stereo_wide
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import re
import subprocess
import wave
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

import numpy as np

SR = 48000
ROOT = Path(__file__).resolve().parent
STEM_NAMES = ("808_sub", "melody_lead", "drums", "atmos_vocal")
ALL_BUSES = STEM_NAMES + ("master",)


# ---------------------------------------------------------------------------
# Pure-NumPy DSP Primitives
# ---------------------------------------------------------------------------

def midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def ensure_stereo(sig: np.ndarray) -> np.ndarray:
    arr = np.asarray(sig, dtype=np.float32)
    if arr.ndim == 1:
        return np.stack([arr, arr], axis=1)
    if arr.ndim == 2 and arr.shape[1] == 2:
        return arr
    raise ValueError(f"Expected mono (N,) or stereo (N,2) audio array, got shape {arr.shape}")


def biquad_filter(
    sig: np.ndarray,
    ftype: str,
    freq: float,
    q: float = 0.707,
    gain_db: float = 0.0,
    sr: int = SR,
) -> np.ndarray:
    """Exact causal biquad filter evaluated via zero-padded FFT for fast NumPy DSP."""
    n = sig.shape[0]
    if n == 0:
        return sig.copy()
    freq = float(np.clip(freq, 22.0, sr * 0.46))
    q = float(np.clip(q, 0.25, 18.0))
    w0 = 2.0 * math.pi * freq / sr
    c, s = math.cos(w0), math.sin(w0)
    alpha = s / (2.0 * q)

    if ftype == "lowpass":
        b0, b1, b2 = (1.0 - c) * 0.5, 1.0 - c, (1.0 - c) * 0.5
        a0, a1, a2 = 1.0 + alpha, -2.0 * c, 1.0 - alpha
    elif ftype == "highpass":
        b0, b1, b2 = (1.0 + c) * 0.5, -(1.0 + c), (1.0 + c) * 0.5
        a0, a1, a2 = 1.0 + alpha, -2.0 * c, 1.0 - alpha
    elif ftype == "bandpass":
        b0, b1, b2 = alpha, 0.0, -alpha
        a0, a1, a2 = 1.0 + alpha, -2.0 * c, 1.0 - alpha
    elif ftype == "peaking":
        amp = 10.0 ** (gain_db / 40.0)
        b0, b1, b2 = 1.0 + alpha * amp, -2.0 * c, 1.0 - alpha * amp
        a0, a1, a2 = 1.0 + alpha / amp, -2.0 * c, 1.0 - alpha / amp
    elif ftype == "lowshelf":
        amp = 10.0 ** (gain_db / 40.0)
        sq = 2.0 * math.sqrt(amp) * alpha
        b0 = amp * ((amp + 1.0) - (amp - 1.0) * c + sq)
        b1 = 2.0 * amp * ((amp - 1.0) - (amp + 1.0) * c)
        b2 = amp * ((amp + 1.0) - (amp - 1.0) * c - sq)
        a0 = (amp + 1.0) + (amp - 1.0) * c + sq
        a1 = -2.0 * ((amp - 1.0) + (amp + 1.0) * c)
        a2 = (amp + 1.0) + (amp - 1.0) * c - sq
    elif ftype == "highshelf":
        amp = 10.0 ** (gain_db / 40.0)
        sq = 2.0 * math.sqrt(amp) * alpha
        b0 = amp * ((amp + 1.0) + (amp - 1.0) * c + sq)
        b1 = -2.0 * amp * ((amp - 1.0) + (amp + 1.0) * c)
        b2 = amp * ((amp + 1.0) + (amp - 1.0) * c - sq)
        a0 = (amp + 1.0) - (amp - 1.0) * c + sq
        a1 = 2.0 * ((amp - 1.0) - (amp + 1.0) * c)
        a2 = (amp + 1.0) - (amp - 1.0) * c - sq
    else:
        raise ValueError(f"Unsupported filter type: {ftype}")

    pad = min(max(2048, int(sr * 0.12)), 16384)
    n_fft = 1 << int(math.ceil(math.log2(n + pad)))
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)
    z1 = np.exp(-2j * np.pi * freqs / sr)
    z2 = z1 * z1
    h = (b0 + b1 * z1 + b2 * z2) / (a0 + a1 * z1 + a2 * z2)

    if sig.ndim == 1:
        out = np.fft.irfft(np.fft.rfft(sig.astype(np.float64), n=n_fft) * h, n=n_fft)[:n]
        return out.astype(np.float32)
    out = np.fft.irfft(np.fft.rfft(sig.astype(np.float64), n=n_fft, axis=0) * h[:, None], n=n_fft, axis=0)[:n]
    return out.astype(np.float32)


def mix_stereo(buf: np.ndarray, smp: np.ndarray, start: int, gain: float = 1.0, pan: float = 0.0) -> None:
    if start >= buf.shape[0] or smp.shape[0] == 0:
        return
    src_start = max(0, -start)
    dst_start = max(0, start)
    n = min(buf.shape[0] - dst_start, smp.shape[0] - src_start)
    if n <= 0:
        return
    seg = smp[src_start : src_start + n]
    if seg.ndim == 2:
        buf[dst_start : dst_start + n] += seg * gain
    else:
        angle = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * (math.pi * 0.25)
        buf[dst_start : dst_start + n, 0] += seg * (gain * math.cos(angle))
        buf[dst_start : dst_start + n, 1] += seg * (gain * math.sin(angle))


def stereo_delay(sig: np.ndarray, delay_s: float, feedback: float = 0.34, mix: float = 0.26, lpf_hz: float = 5200.0, sr: int = SR) -> np.ndarray:
    d_l = max(1, int(round(delay_s * sr)))
    d_r = max(1, int(round(delay_s * 1.038 * sr)))
    wet = np.zeros_like(sig)
    src = biquad_filter(sig, "lowpass", lpf_hz, q=0.75, sr=sr)
    g = 1.0
    for tap in range(1, 6):
        g *= feedback
        if g < 0.02:
            break
        off_l = d_l * tap
        off_r = d_r * tap
        if off_l < sig.shape[0]:
            wet[off_l:, 0] += src[: sig.shape[0] - off_l, tap % 2] * g
        if off_r < sig.shape[0]:
            wet[off_r:, 1] += src[: sig.shape[0] - off_r, (tap + 1) % 2] * g
    return (sig * (1.0 - mix * 0.35) + wet * mix).astype(np.float32)


def write_wav(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(stereo, -0.999, 0.999)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


# ---------------------------------------------------------------------------
# 12 Pluggable DSP FX Sublayers
# ---------------------------------------------------------------------------

def fx_tape_saturation(sig: np.ndarray, params: Dict[str, Any], sr: int, ctx: Dict[str, Any]) -> np.ndarray:
    drive = float(np.clip(params.get("drive", 2.0), 0.5, 8.0))
    asym = float(np.clip(params.get("asymmetry", 0.10), 0.0, 0.45))
    tone_hz = float(np.clip(params.get("tone_hz", 12500.0), 2500.0, 20000.0))
    mix = float(np.clip(params.get("mix", 0.75), 0.0, 1.0))

    norm = math.tanh(drive) + 1e-6
    sat = (np.tanh((sig + asym * 0.25) * drive) - math.tanh(asym * 0.25 * drive)) / norm
    # Add subtle 2nd harmonic warmth
    sat = sat + 0.06 * asym * (sat * sat - np.mean(sat * sat, axis=0, keepdims=True))
    sat = biquad_filter(sat.astype(np.float32), "lowpass", tone_hz, q=0.707, sr=sr)
    return (sig * (1.0 - mix) + sat * mix).astype(np.float32)


def fx_bitcrush_12bit(sig: np.ndarray, params: Dict[str, Any], sr: int, ctx: Dict[str, Any]) -> np.ndarray:
    bits = float(np.clip(params.get("bits", 12.0), 4.0, 16.0))
    downsample = int(np.clip(params.get("downsample", 2), 1, 16))
    mix = float(np.clip(params.get("mix", 0.8), 0.0, 1.0))

    n = sig.shape[0]
    crushed = sig.copy()
    if downsample > 1 and n > downsample:
        idx = (np.arange(n) // downsample) * downsample
        crushed = crushed[idx]
    levels = max(4.0, (2.0 ** (bits - 1.0)))
    crushed = np.round(crushed * levels) / levels
    return (sig * (1.0 - mix) + crushed * mix).astype(np.float32)


def fx_wow_flutter_vhs(sig: np.ndarray, params: Dict[str, Any], sr: int, ctx: Dict[str, Any]) -> np.ndarray:
    wow_hz = float(np.clip(params.get("wow_hz", 0.55), 0.1, 2.5))
    wow_ms = float(np.clip(params.get("wow_depth_ms", 3.2), 0.0, 14.0))
    flutter_hz = float(np.clip(params.get("flutter_hz", 6.8), 2.5, 16.0))
    flutter_ms = float(np.clip(params.get("flutter_depth_ms", 0.65), 0.0, 4.0))
    mix = float(np.clip(params.get("mix", 0.85), 0.0, 1.0))

    n = sig.shape[0]
    if n < 4:
        return sig.copy()
    t = np.arange(n, dtype=np.float64) / sr
    base_idx = np.arange(n, dtype=np.float64)
    mod_l = (
        (wow_ms * 0.001 * sr) * (0.5 + 0.5 * np.sin(2.0 * np.pi * wow_hz * t))
        + (flutter_ms * 0.001 * sr) * (0.5 + 0.5 * np.sin(2.0 * np.pi * flutter_hz * t + 0.4))
    )
    mod_r = (
        (wow_ms * 0.001 * sr) * (0.5 + 0.5 * np.sin(2.0 * np.pi * wow_hz * t + 0.85))
        + (flutter_ms * 0.001 * sr) * (0.5 + 0.5 * np.sin(2.0 * np.pi * flutter_hz * t + 1.9))
    )
    read_l = np.clip(base_idx - mod_l, 0.0, n - 1.0001)
    read_r = np.clip(base_idx - mod_r, 0.0, n - 1.0001)
    wet = np.empty_like(sig)
    wet[:, 0] = np.interp(read_l, base_idx, sig[:, 0]).astype(np.float32)
    wet[:, 1] = np.interp(read_r, base_idx, sig[:, 1]).astype(np.float32)
    # Mild VHS high-end soften
    wet = biquad_filter(wet, "lowpass", 10500.0, q=0.707, sr=sr)
    return (sig * (1.0 - mix) + wet * mix).astype(np.float32)


def fx_half_time_warp(sig: np.ndarray, params: Dict[str, Any], sr: int, ctx: Dict[str, Any]) -> np.ndarray:
    loop_beats = float(np.clip(params.get("loop_beats", 2.0), 0.5, 8.0))
    lpf_hz = float(np.clip(params.get("lpf_hz", 3600.0), 600.0, 16000.0))
    mix = float(np.clip(params.get("mix", 0.52), 0.0, 1.0))

    n = sig.shape[0]
    if n < 16:
        return sig.copy()
    beat_s = float(ctx.get("beat_s", 0.45))
    win = max(64, int(round(loop_beats * beat_s * sr)))
    wet = np.zeros_like(sig)
    fade_len = min(int(0.012 * sr), win // 6)

    for start in range(0, n, win):
        end = min(n, start + win)
        span = end - start
        if span < 8:
            continue
        # Half-speed playback of the first half of each musical window
        src_span = max(4, span // 2)
        src_x = np.linspace(0.0, src_span - 1.0, span, dtype=np.float64)
        base_x = np.arange(src_span, dtype=np.float64)
        seg = np.empty((span, 2), dtype=np.float32)
        seg[:, 0] = np.interp(src_x, base_x, sig[start : start + src_span, 0]).astype(np.float32)
        seg[:, 1] = np.interp(src_x, base_x, sig[start : start + src_span, 1]).astype(np.float32)
        if fade_len > 2 and span > fade_len * 2:
            ramp = np.linspace(0.0, 1.0, fade_len, dtype=np.float32)[:, None]
            seg[:fade_len] *= ramp
            seg[-fade_len:] *= ramp[::-1]
        wet[start:end] = seg

    wet = biquad_filter(wet, "lowpass", lpf_hz, q=0.75, sr=sr)
    return (sig * (1.0 - mix) + wet * mix).astype(np.float32)


def fx_cavern_reverb(sig: np.ndarray, params: Dict[str, Any], sr: int, ctx: Dict[str, Any]) -> np.ndarray:
    decay_s = float(np.clip(params.get("decay_s", 1.8), 0.25, 4.5))
    lpf_hz = float(np.clip(params.get("lpf_hz", 4800.0), 800.0, 14000.0))
    predelay_ms = float(np.clip(params.get("predelay_ms", 18.0), 0.0, 80.0))
    mix = float(np.clip(params.get("mix", 0.30), 0.0, 1.0))

    n = sig.shape[0]
    if n < 8:
        return sig.copy()
    ir_len = max(64, int(sr * min(3.2, decay_s * 1.35)))
    t = np.arange(ir_len, dtype=np.float32) / sr
    rng = np.random.default_rng(77123 + int(decay_s * 100))
    env = np.exp(-t * (4.8 / max(0.25, decay_s))) * (1.0 - np.exp(-t * 75.0))
    ir = np.stack([
        rng.standard_normal(ir_len).astype(np.float32) * env,
        rng.standard_normal(ir_len).astype(np.float32) * env,
    ], axis=1)
    # Early reflections + cavern predelay
    pd_i = int(round(predelay_ms * sr / 1000.0))
    for d_ms, amp, ch in [(11, 0.42, 0), (19, 0.36, 1), (31, 0.29, 0), (47, 0.24, 1), (71, 0.18, 0)]:
        idx = pd_i + int(d_ms * sr / 1000)
        if idx < ir_len:
            ir[idx, ch] += amp
    if pd_i > 0 and pd_i < ir_len:
        ir = np.vstack([np.zeros((pd_i, 2), dtype=np.float32), ir[:-pd_i]])
    ir = biquad_filter(ir, "lowpass", lpf_hz, q=0.707, sr=sr)
    ir = biquad_filter(ir, "highpass", 130.0, q=0.707, sr=sr)
    ir /= float(np.sqrt(np.sum(ir ** 2)) + 1e-6) * 0.58

    n_fft = 1 << int(math.ceil(math.log2(n + ir_len)))
    wet = np.zeros_like(sig)
    for ch in range(2):
        wet[:, ch] = np.fft.irfft(
            np.fft.rfft(sig[:, ch].astype(np.float64), n=n_fft)
            * np.fft.rfft(ir[:, ch].astype(np.float64), n=n_fft),
            n=n_fft,
        )[:n].astype(np.float32)
    return (sig * (1.0 - mix * 0.35) + wet * mix).astype(np.float32)


def fx_chorus_drift(sig: np.ndarray, params: Dict[str, Any], sr: int, ctx: Dict[str, Any]) -> np.ndarray:
    rate_hz = float(np.clip(params.get("rate_hz", 0.65), 0.08, 5.0))
    depth_ms = float(np.clip(params.get("depth_ms", 6.5), 0.5, 20.0))
    base_ms = float(np.clip(params.get("base_ms", 12.0), 3.0, 30.0))
    mix = float(np.clip(params.get("mix", 0.42), 0.0, 1.0))

    n = sig.shape[0]
    if n < 8:
        return sig.copy()
    t = np.arange(n, dtype=np.float64) / sr
    base_idx = np.arange(n, dtype=np.float64)
    d_l = (base_ms + depth_ms * np.sin(2.0 * np.pi * rate_hz * t)) * 0.001 * sr
    d_r = (base_ms + depth_ms * np.sin(2.0 * np.pi * rate_hz * t + math.pi * 0.67)) * 0.001 * sr
    idx_l = np.clip(base_idx - d_l, 0.0, n - 1.0001)
    idx_r = np.clip(base_idx - d_r, 0.0, n - 1.0001)
    wet = np.empty_like(sig)
    # Cross-blended stereo chorus
    wet[:, 0] = (0.75 * np.interp(idx_l, base_idx, sig[:, 0]) + 0.25 * np.interp(idx_r, base_idx, sig[:, 1])).astype(np.float32)
    wet[:, 1] = (0.75 * np.interp(idx_r, base_idx, sig[:, 1]) + 0.25 * np.interp(idx_l, base_idx, sig[:, 0])).astype(np.float32)
    return (sig * (1.0 - mix * 0.45) + wet * mix).astype(np.float32)


def fx_formant_chop_gate(sig: np.ndarray, params: Dict[str, Any], sr: int, ctx: Dict[str, Any]) -> np.ndarray:
    rate_div = float(np.clip(params.get("rate_div", 4.0), 1.0, 16.0))
    depth = float(np.clip(params.get("depth", 0.65), 0.0, 1.0))
    vowel = int(params.get("vowel", 0)) % 4
    mix = float(np.clip(params.get("mix", 0.65), 0.0, 1.0))

    n = sig.shape[0]
    if n < 8:
        return sig.copy()
    beat_s = float(ctx.get("beat_s", 0.45))
    gate_hz = rate_div / max(0.15, beat_s * 4.0)
    t = np.arange(n, dtype=np.float32) / sr
    # Smooth rhythmic gate pulse (avoids hard clicks)
    phase = (t * gate_hz) % 1.0
    gate = np.where(phase < 0.58, 1.0, 0.15).astype(np.float32)
    # Smooth 4ms transition edges
    k = max(3, int(0.004 * sr))
    if k < n:
        kernel = np.ones(k, dtype=np.float32) / k
        gate = np.convolve(gate, kernel, mode="same").astype(np.float32)
    env = (1.0 - depth) + depth * gate

    # Vowel formant resonant filter bank
    formants = [
        [(730.0, 0.9), (1120.0, 0.55)],
        [(540.0, 0.9), (860.0, 0.60)],
        [(340.0, 0.85), (900.0, 0.55)],
        [(520.0, 0.85), (1860.0, 0.55)],
    ][vowel]
    shaped = np.zeros_like(sig)
    for f_hz, w in formants:
        shaped += biquad_filter(sig, "bandpass", f_hz, q=2.8, sr=sr) * w
    wet = (shaped * 1.35 + sig * 0.35) * env[:, None]
    return (sig * (1.0 - mix) + wet * mix).astype(np.float32)


def fx_sub_harmonic_exciter(sig: np.ndarray, params: Dict[str, Any], sr: int, ctx: Dict[str, Any]) -> np.ndarray:
    sub_mix = float(np.clip(params.get("sub_mix", 0.32), 0.0, 1.0))
    air_mix = float(np.clip(params.get("air_mix", 0.20), 0.0, 1.0))
    sub_hz = float(np.clip(params.get("sub_hz", 95.0), 50.0, 150.0))

    n = sig.shape[0]
    if n < 16:
        return sig.copy()
    # Low-end octave synthesis via rectified envelope-tracked sub fundamental + soft lowpass
    mono_low = biquad_filter(0.5 * (sig[:, 0] + sig[:, 1]), "lowpass", sub_hz, q=0.8, sr=sr)
    # Generate warm sub-octave via half-frequency zero-crossing flip-flop smoothed with LPF
    signs = np.sign(mono_low)
    crossings = np.where(np.diff(signs) > 0)[0]
    flip = np.ones(n, dtype=np.float32)
    if len(crossings) > 1:
        for i in range(0, len(crossings) - 1, 2):
            flip[crossings[i] : crossings[i + 1]] = -1.0
    sub_gen = biquad_filter(np.abs(mono_low) * flip, "lowpass", min(85.0, sub_hz * 0.85), q=0.85, sr=sr)
    sub_gen = biquad_filter(sub_gen, "highpass", 28.0, q=0.707, sr=sr) * 1.45

    # Upper harmonic exciter (> 2.4 kHz soft-saturated sheen)
    highs = biquad_filter(sig, "highpass", 2400.0, q=0.75, sr=sr)
    air = (np.tanh(highs * 3.2) - highs * 0.45) * 0.55

    out = sig.copy()
    out[:, 0] += sub_gen * sub_mix + air[:, 0] * air_mix
    out[:, 1] += sub_gen * sub_mix + air[:, 1] * air_mix
    return out.astype(np.float32)


def fx_sidechain_duck(sig: np.ndarray, params: Dict[str, Any], sr: int, ctx: Dict[str, Any]) -> np.ndarray:
    depth = float(np.clip(params.get("depth", 0.55), 0.0, 0.95))
    release_ms = float(np.clip(params.get("release_ms", 140.0), 30.0, 420.0))
    rate_beats = float(np.clip(params.get("rate_beats", 1.0), 0.5, 4.0))

    n = sig.shape[0]
    if n < 8 or depth <= 0.001:
        return sig.copy()
    kick_positions = ctx.get("kick_positions") or []
    if not kick_positions:
        beat_s = float(ctx.get("beat_s", 0.45))
        step = max(1, int(round(beat_s * rate_beats * sr)))
        kick_positions = list(range(0, n, step))

    env = np.ones(n, dtype=np.float32)
    rel_s = release_ms / 1000.0
    n_rel = max(8, int(round(rel_s * sr)))
    t = np.arange(n_rel, dtype=np.float32) / sr
    duck_curve = 1.0 - depth * np.exp(-t / (rel_s * 0.36))
    atk_n = min(n_rel - 1, max(2, int(0.003 * sr)))
    duck_curve[:atk_n] = np.linspace(1.0, float(duck_curve[atk_n]), atk_n, dtype=np.float32)

    for pos in kick_positions:
        if 0 <= pos < n:
            end = min(n, pos + n_rel)
            span = end - pos
            env[pos:end] = np.minimum(env[pos:end], duck_curve[:span])
    return (sig * env[:, None]).astype(np.float32)


def fx_rain_vinyl_foley(sig: np.ndarray, params: Dict[str, Any], sr: int, ctx: Dict[str, Any]) -> np.ndarray:
    rain_level = float(np.clip(params.get("rain_level", 0.14), 0.0, 0.6))
    vinyl_level = float(np.clip(params.get("vinyl_level", 0.08), 0.0, 0.5))
    seed = int(params.get("seed", ctx.get("seed", 90210)))

    n = sig.shape[0]
    if n < 8:
        return sig.copy()
    rng = np.random.default_rng(seed + 419)
    out = sig.copy()
    if rain_level > 0.001:
        rain = rng.standard_normal((n, 2)).astype(np.float32)
        rain = biquad_filter(biquad_filter(rain, "highpass", 420.0, q=0.65, sr=sr), "lowpass", 5600.0, q=0.65, sr=sr)
        t = np.arange(n, dtype=np.float32) / sr
        swell = 0.80 + 0.20 * np.sin(2.0 * np.pi * 0.09 * t)
        out += rain * (rain_level * 0.14 * swell[:, None])
    if vinyl_level > 0.001:
        hiss = biquad_filter(
            biquad_filter(rng.standard_normal((n, 2)).astype(np.float32), "highpass", 1500.0, sr=sr),
            "lowpass", 7600.0, sr=sr,
        ) * (vinyl_level * 0.09)
        pops = np.zeros((n, 2), dtype=np.float32)
        n_pops = max(4, int(n / sr * 6.5))
        pop_pos = rng.integers(0, max(1, n - 16), size=n_pops)
        for p in pop_pos:
            ch = int(rng.integers(0, 2))
            amp = float(rng.uniform(0.18, 0.65)) * vinyl_level * (1.0 if rng.random() > 0.5 else -1.0)
            pops[p : p + 4, ch] += np.array([1.0, -0.5, 0.22, -0.08], dtype=np.float32) * amp
        out += hiss + pops
    return out.astype(np.float32)


def fx_eq_tilt_dark(sig: np.ndarray, params: Dict[str, Any], sr: int, ctx: Dict[str, Any]) -> np.ndarray:
    tilt_db = float(np.clip(params.get("tilt_db", -3.5), -10.0, 10.0))
    pivot_hz = float(np.clip(params.get("pivot_hz", 900.0), 250.0, 3200.0))
    lpf_hz = float(np.clip(params.get("lpf_hz", 14000.0), 1800.0, 20000.0))

    # Negative tilt_db = darker (boost lows, attenuate highs); positive = brighter
    out = biquad_filter(sig, "lowshelf", pivot_hz * 0.55, q=0.707, gain_db=-tilt_db * 0.65, sr=sr)
    out = biquad_filter(out, "highshelf", pivot_hz * 1.85, q=0.707, gain_db=tilt_db * 0.85, sr=sr)
    if lpf_hz < 19500.0:
        out = biquad_filter(out, "lowpass", lpf_hz, q=0.707, sr=sr)
    return out.astype(np.float32)


def fx_haas_stereo_wide(sig: np.ndarray, params: Dict[str, Any], sr: int, ctx: Dict[str, Any]) -> np.ndarray:
    delay_ms = float(np.clip(params.get("delay_ms", 9.0), 0.0, 24.0))
    width = float(np.clip(params.get("width", 1.35), 0.2, 2.2))
    mono_below_hz = float(np.clip(params.get("mono_below_hz", 125.0), 60.0, 260.0))

    n = sig.shape[0]
    if n < 8:
        return sig.copy()
    low = biquad_filter(sig, "lowpass", mono_below_hz, q=0.707, sr=sr)
    low_mono = 0.5 * (low[:, 0] + low[:, 1])
    high = sig - low

    # Haas micro-delay strictly on high band right channel (sub stays mono-locked!)
    d_smp = int(round(delay_ms * 0.001 * sr))
    if 0 < d_smp < n:
        r_delayed = np.zeros(n, dtype=np.float32)
        r_delayed[d_smp:] = high[:-d_smp, 1]
        high = np.stack([high[:, 0], 0.55 * high[:, 1] + 0.45 * r_delayed], axis=1)

    mid = 0.5 * (high[:, 0] + high[:, 1])
    side = 0.5 * (high[:, 0] - high[:, 1]) * width
    return np.stack([low_mono + mid + side, low_mono + mid - side], axis=1).astype(np.float32)


FX_CATALOG: Dict[str, Dict[str, Any]] = {
    "tape_saturation": {
        "label": "Tape Saturation",
        "category": "Analog / Drive",
        "fn": fx_tape_saturation,
        "defaults": {"drive": 2.0, "asymmetry": 0.12, "tone_hz": 12500.0, "mix": 0.75},
        "ranges": {"drive": [0.8, 6.0], "asymmetry": [0.0, 0.35], "tone_hz": [4500.0, 18000.0], "mix": [0.15, 1.0]},
    },
    "bitcrush_12bit": {
        "label": "12-Bit SP-1200 Crush",
        "category": "Lo-Fi / Glitch",
        "fn": fx_bitcrush_12bit,
        "defaults": {"bits": 11.0, "downsample": 2, "mix": 0.72},
        "ranges": {"bits": [5.0, 14.0], "downsample": [1, 8], "mix": [0.15, 1.0]},
    },
    "wow_flutter_vhs": {
        "label": "VHS Wow & Flutter",
        "category": "Tape / Mod",
        "fn": fx_wow_flutter_vhs,
        "defaults": {"wow_hz": 0.55, "wow_depth_ms": 3.0, "flutter_hz": 6.8, "flutter_depth_ms": 0.65, "mix": 0.80},
        "ranges": {"wow_hz": [0.2, 1.8], "wow_depth_ms": [0.5, 9.0], "flutter_hz": [3.5, 12.0], "flutter_depth_ms": [0.1, 2.2], "mix": [0.2, 1.0]},
    },
    "half_time_warp": {
        "label": "Half-Time Warp",
        "category": "Time / Pitch",
        "fn": fx_half_time_warp,
        "defaults": {"loop_beats": 2.0, "lpf_hz": 3600.0, "mix": 0.48},
        "ranges": {"loop_beats": [1.0, 4.0], "lpf_hz": [1200.0, 10000.0], "mix": [0.2, 0.85]},
    },
    "cavern_reverb": {
        "label": "Cavern Hall Reverb",
        "category": "Space",
        "fn": fx_cavern_reverb,
        "defaults": {"decay_s": 1.8, "lpf_hz": 4800.0, "predelay_ms": 18.0, "mix": 0.30},
        "ranges": {"decay_s": [0.4, 3.6], "lpf_hz": [1800.0, 11000.0], "predelay_ms": [0.0, 55.0], "mix": [0.1, 0.72]},
    },
    "chorus_drift": {
        "label": "BBD Chorus Drift",
        "category": "Modulation",
        "fn": fx_chorus_drift,
        "defaults": {"rate_hz": 0.65, "depth_ms": 6.0, "base_ms": 12.0, "mix": 0.42},
        "ranges": {"rate_hz": [0.15, 3.2], "depth_ms": [1.5, 14.0], "base_ms": [5.0, 22.0], "mix": [0.15, 0.85]},
    },
    "formant_chop_gate": {
        "label": "Formant Chop Gate",
        "category": "Rhythm / Filter",
        "fn": fx_formant_chop_gate,
        "defaults": {"rate_div": 4.0, "depth": 0.62, "vowel": 0, "mix": 0.58},
        "ranges": {"rate_div": [2.0, 12.0], "depth": [0.2, 0.92], "vowel": [0, 3], "mix": [0.2, 0.9]},
    },
    "sub_harmonic_exciter": {
        "label": "Sub-Harmonic Exciter",
        "category": "Bass / Air",
        "fn": fx_sub_harmonic_exciter,
        "defaults": {"sub_mix": 0.32, "air_mix": 0.18, "sub_hz": 95.0},
        "ranges": {"sub_mix": [0.05, 0.65], "air_mix": [0.0, 0.45], "sub_hz": [60.0, 130.0]},
    },
    "sidechain_duck": {
        "label": "Sidechain Pump Duck",
        "category": "Dynamics",
        "fn": fx_sidechain_duck,
        "defaults": {"depth": 0.55, "release_ms": 140.0, "rate_beats": 1.0},
        "ranges": {"depth": [0.15, 0.85], "release_ms": [60.0, 280.0], "rate_beats": [0.5, 2.0]},
    },
    "rain_vinyl_foley": {
        "label": "Rain & Vinyl Foley",
        "category": "Texture",
        "fn": fx_rain_vinyl_foley,
        "defaults": {"rain_level": 0.14, "vinyl_level": 0.08, "seed": 90210},
        "ranges": {"rain_level": [0.0, 0.40], "vinyl_level": [0.0, 0.30], "seed": [1, 999999]},
    },
    "eq_tilt_dark": {
        "label": "Dark Spectral Tilt EQ",
        "category": "Tone",
        "fn": fx_eq_tilt_dark,
        "defaults": {"tilt_db": -3.5, "pivot_hz": 900.0, "lpf_hz": 14000.0},
        "ranges": {"tilt_db": [-8.0, 6.0], "pivot_hz": [400.0, 2400.0], "lpf_hz": [3500.0, 19500.0]},
    },
    "haas_stereo_wide": {
        "label": "Haas Stereo Widener",
        "category": "Stereo",
        "fn": fx_haas_stereo_wide,
        "defaults": {"delay_ms": 8.5, "width": 1.32, "mono_below_hz": 125.0},
        "ranges": {"delay_ms": [0.0, 18.0], "width": [0.6, 1.85], "mono_below_hz": [85.0, 200.0]},
    },
}

FX_NAMES = tuple(FX_CATALOG.keys())


# ---------------------------------------------------------------------------
# Modular Graph Classes: AudioFXNode, StemChain, ComposableAudioDAG
# ---------------------------------------------------------------------------

@dataclass
class AudioFXNode:
    """Single pluggable DSP FX sublayer node insertable anywhere in the DAG."""
    fx_type: str
    params: Dict[str, Any] = field(default_factory=dict)
    enabled: bool = True
    node_id: Optional[str] = None

    def __post_init__(self) -> None:
        if self.fx_type not in FX_CATALOG:
            raise ValueError(f"Unknown FX type '{self.fx_type}'. Valid types: {FX_NAMES}")
        merged = copy.deepcopy(FX_CATALOG[self.fx_type]["defaults"])
        merged.update(self.params or {})
        self.params = merged

    def process(self, sig: np.ndarray, sr: int = SR, ctx: Optional[Dict[str, Any]] = None) -> np.ndarray:
        buf = ensure_stereo(sig)
        if not self.enabled:
            return buf.copy()
        fn: Callable = FX_CATALOG[self.fx_type]["fn"]
        out = fn(buf, self.params, sr, ctx or {})
        return np.nan_to_num(out, nan=0.0, posinf=0.99, neginf=-0.99).astype(np.float32)

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "type": self.fx_type,
            "enabled": bool(self.enabled),
            "params": copy.deepcopy(self.params),
        }
        if self.node_id:
            d["id"] = self.node_id
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioFXNode":
        return cls(
            fx_type=data["type"],
            params=copy.deepcopy(data.get("params", {})),
            enabled=bool(data.get("enabled", True)),
            node_id=data.get("id"),
        )


@dataclass
class StemChain:
    """Ordered FX sublayer chain for a single stem or master bus."""
    name: str
    gain: float = 1.0
    muted: bool = False
    solo: bool = False
    synth: Dict[str, Any] = field(default_factory=dict)
    fx_chain: List[AudioFXNode] = field(default_factory=list)

    def insert_fx_between(
        self,
        node: Union[AudioFXNode, str],
        params: Optional[Dict[str, Any]] = None,
        index: Optional[int] = None,
        enabled: bool = True,
    ) -> AudioFXNode:
        fx = node if isinstance(node, AudioFXNode) else AudioFXNode(node, params=params or {}, enabled=enabled)
        if index is None or index >= len(self.fx_chain):
            self.fx_chain.append(fx)
        else:
            idx = max(0, int(index))
            self.fx_chain.insert(idx, fx)
        return fx

    def reorder_fx(self, from_idx: int, to_idx: int) -> None:
        n = len(self.fx_chain)
        if not (0 <= from_idx < n) or not (0 <= to_idx < n):
            raise IndexError(f"Cannot reorder {from_idx} -> {to_idx} on chain of length {n}")
        item = self.fx_chain.pop(from_idx)
        self.fx_chain.insert(to_idx, item)

    def remove_fx(self, index: int) -> AudioFXNode:
        return self.fx_chain.pop(index)

    def process(self, sig: np.ndarray, sr: int = SR, ctx: Optional[Dict[str, Any]] = None) -> np.ndarray:
        buf = ensure_stereo(sig)
        if self.muted:
            return np.zeros_like(buf, dtype=np.float32)
        out = buf.copy()
        for node in self.fx_chain:
            out = node.process(out, sr=sr, ctx=ctx)
        return (out * float(self.gain)).astype(np.float32)

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "gain": round(float(self.gain), 4),
            "muted": bool(self.muted),
            "solo": bool(self.solo),
            "fx_chain": [n.to_dict() for n in self.fx_chain],
        }
        if self.synth:
            d["synth"] = copy.deepcopy(self.synth)
        return d

    @classmethod
    def from_dict(cls, name: str, data: Dict[str, Any]) -> "StemChain":
        return cls(
            name=name,
            gain=float(data.get("gain", 1.0)),
            muted=bool(data.get("muted", False)),
            solo=bool(data.get("solo", False)),
            synth=copy.deepcopy(data.get("synth", {})),
            fx_chain=[AudioFXNode.from_dict(x) for x in data.get("fx_chain", [])],
        )


# ---------------------------------------------------------------------------
# Procedural 4-Stem Multi-Genre Synthesizer (Supports All 24 Presets + Mutations)
# ---------------------------------------------------------------------------

BASS_PATTERNS: Dict[str, List[List[Tuple[float, int, float, float, bool]]]] = {
    "drift_glide": [
        [(0.0, 0, 1.5, 1.0, False), (1.75, 0, 1.0, 0.9, False), (2.75, 3, 1.0, 0.95, True), (3.75, 1, 0.5, 0.85, True)],
        [(0.0, 0, 1.5, 1.0, False), (1.5, 7, 0.75, 0.88, True), (2.25, 5, 0.75, 0.9, True), (3.0, 1, 1.0, 0.96, True)],
    ],
    "mandelao": [
        [(0.0, 0, 0.75, 1.0, False), (0.75, 0, 0.75, 0.96, False), (1.5, 1, 0.5, 0.92, True), (2.0, 0, 0.75, 1.0, False), (2.75, 3, 0.75, 0.95, True), (3.5, 1, 0.5, 0.9, True)],
        [(0.0, 0, 0.75, 1.0, False), (0.75, 0, 0.75, 0.94, False), (1.5, 5, 0.5, 0.95, True), (2.0, 3, 0.75, 0.95, True), (2.75, 1, 0.75, 0.96, True), (3.5, 0, 0.5, 0.9, False)],
    ],
    "memphis_dark": [
        [(0.0, 0, 1.75, 1.0, False), (2.0, 0, 1.0, 0.88, False), (3.0, 1, 0.9, 0.94, True)],
        [(0.0, 0, 1.5, 1.0, False), (1.5, 3, 1.0, 0.9, True), (2.5, 1, 1.4, 0.95, True)],
    ],
    "drill_slide": [
        [(0.0, 0, 1.25, 1.0, False), (1.5, 0, 0.75, 0.92, False), (2.25, 12, 0.5, 0.95, True), (2.75, 7, 0.75, 0.95, True), (3.5, 1, 0.5, 0.92, True)],
        [(0.0, 0, 1.25, 1.0, False), (1.5, 3, 0.75, 0.9, True), (2.5, 15, 0.5, 0.96, True), (3.0, 8, 0.5, 0.92, True), (3.5, 7, 0.5, 0.92, True)],
    ],
    "synthwave_16th": [
        [(i * 0.25, 0 if i < 12 else 3, 0.24, 0.92 if i % 4 == 0 else 0.74, False) for i in range(16)],
        [(i * 0.25, 8 if i < 8 else 10, 0.24, 0.92 if i % 4 == 0 else 0.74, False) for i in range(16)],
    ],
    "reese_hold": [
        [(0.0, 0, 3.85, 0.95, False)],
        [(0.0, 8, 3.85, 0.92, True)],
        [(0.0, 10, 3.85, 0.94, True)],
        [(0.0, 7, 2.0, 0.90, True), (2.0, 5, 1.85, 0.88, True)],
    ],
    "boombap_walk": [
        [(0.0, 0, 1.75, 0.86, False), (2.0, 7, 1.5, 0.78, True)],
        [(0.0, 9, 1.75, 0.84, True), (2.0, 5, 1.5, 0.76, True)],
        [(0.0, 5, 1.75, 0.86, True), (2.0, 2, 1.5, 0.78, True)],
        [(0.0, 7, 1.75, 0.85, True), (2.5, 11, 1.0, 0.74, True)],
    ],
    "acid_seq": [
        [(0.0, 0, 0.35, 1.0, False), (0.5, 0, 0.25, 0.85, False), (0.75, 12, 0.4, 0.95, True), (1.25, 3, 0.4, 0.9, True), (1.75, 0, 0.35, 0.88, False), (2.25, 7, 0.4, 0.95, True), (2.75, 10, 0.4, 0.92, True), (3.25, 1, 0.6, 0.94, True)],
        [(0.0, 0, 0.35, 1.0, False), (0.5, 12, 0.35, 0.92, True), (1.0, 7, 0.4, 0.9, True), (1.5, 5, 0.35, 0.88, True), (2.0, 3, 0.5, 0.95, True), (2.75, 0, 0.4, 0.9, False), (3.25, 10, 0.6, 0.92, True)],
    ],
    "dnb_roller": [
        [(0.0, 0, 1.5, 0.96, False), (1.5, 3, 1.0, 0.9, True), (2.5, 7, 1.4, 0.94, True)],
        [(0.0, 8, 1.5, 0.94, True), (1.5, 7, 1.0, 0.9, True), (2.5, 5, 1.4, 0.92, True)],
    ],
    "ambient_pedal": [
        [(0.0, 0, 3.9, 0.82, False)],
        [(0.0, 5, 3.9, 0.78, True)],
        [(0.0, 7, 3.9, 0.80, True)],
        [(0.0, 3, 3.9, 0.78, True)],
    ],
    "industrial_pulse": [
        [(0.0, 0, 0.6, 1.0, False), (0.5, 0, 0.45, 0.88, False), (1.0, 1, 0.6, 0.95, True), (2.0, 0, 0.6, 1.0, False), (2.75, 6, 0.65, 0.96, True), (3.5, 1, 0.45, 0.92, True)],
        [(0.0, 0, 0.6, 1.0, False), (1.0, 0, 0.6, 0.95, False), (2.0, 3, 0.7, 0.95, True), (3.0, 1, 0.9, 0.96, True)],
    ],
    "arcade_bounce": [
        [(0.0, 0, 0.45, 0.95, False), (0.5, 12, 0.4, 0.82, False), (1.0, 3, 0.45, 0.9, False), (1.5, 15, 0.4, 0.82, False), (2.0, 7, 0.45, 0.94, False), (2.5, 19, 0.4, 0.82, False), (3.0, 5, 0.45, 0.9, False), (3.5, 10, 0.4, 0.86, False)],
        [(0.0, 8, 0.45, 0.92, False), (0.5, 20, 0.4, 0.82, False), (1.0, 7, 0.45, 0.9, False), (1.5, 19, 0.4, 0.82, False), (2.0, 5, 0.45, 0.92, False), (2.5, 17, 0.4, 0.82, False), (3.0, 3, 0.45, 0.9, False), (3.5, 7, 0.4, 0.86, False)],
    ],
}

MELODY_MOTIFS: Dict[str, List[List[Tuple[float, int, float, float]]]] = {
    "drift_cowbell": [
        [(0.0, 0, 0.5, 1.0), (0.5, 0, 0.25, 0.8), (0.75, 3, 0.5, 0.95), (1.5, 5, 0.5, 0.92), (2.0, 7, 0.5, 1.0), (2.5, 5, 0.25, 0.85), (2.75, 3, 0.5, 0.94), (3.5, 1, 0.5, 0.96)],
        [(0.0, 0, 0.5, 1.0), (0.75, 7, 0.5, 0.96), (1.5, 8, 0.5, 0.92), (2.0, 7, 0.5, 1.0), (2.5, 5, 0.5, 0.9), (3.0, 3, 0.5, 0.92), (3.5, 1, 0.25, 0.88), (3.75, 0, 0.25, 0.85)],
    ],
    "brazilian_riff": [
        [(0.0, 0, 0.35, 1.0), (0.375, 0, 0.35, 0.9), (0.75, 1, 0.35, 0.98), (1.125, 0, 0.35, 0.86), (1.5, 3, 0.5, 1.0), (2.0, 0, 0.35, 0.95), (2.375, 1, 0.35, 0.92), (2.75, 5, 0.5, 1.0), (3.25, 3, 0.35, 0.94), (3.625, 1, 0.35, 0.96)],
        [(0.0, 7, 0.35, 1.0), (0.375, 5, 0.35, 0.9), (0.75, 3, 0.35, 0.96), (1.125, 1, 0.35, 0.9), (1.5, 0, 0.5, 1.0), (2.0, 7, 0.35, 0.96), (2.5, 8, 0.5, 1.0), (3.0, 7, 0.5, 0.95), (3.5, 1, 0.5, 0.98)],
    ],
    "memphis_eerie": [
        [(0.0, 0, 0.75, 0.9), (0.75, 1, 0.75, 0.85), (1.5, 6, 0.75, 0.92), (2.25, 5, 0.75, 0.88), (3.0, 3, 0.5, 0.86), (3.5, 1, 0.5, 0.9)],
        [(0.0, 7, 0.75, 0.92), (0.75, 6, 0.75, 0.86), (1.5, 3, 0.75, 0.9), (2.25, 1, 1.0, 0.88), (3.25, 0, 0.75, 0.92)],
    ],
    "synthwave_hero": [
        [(0.0, 12, 1.0, 0.92), (1.0, 10, 0.5, 0.85), (1.5, 7, 1.0, 0.9), (2.5, 10, 0.5, 0.86), (3.0, 12, 0.5, 0.94), (3.5, 15, 0.5, 0.96)],
        [(0.0, 14, 1.0, 0.92), (1.0, 12, 0.5, 0.86), (1.5, 10, 1.0, 0.9), (2.5, 7, 0.75, 0.88), (3.25, 5, 0.75, 0.85)],
    ],
    "orchestral_epic": [
        [(0.0, 0, 1.5, 0.94), (1.5, 3, 0.5, 0.86), (2.0, 7, 1.25, 1.0), (3.25, 8, 0.75, 0.92)],
        [(0.0, 7, 1.25, 0.95), (1.25, 5, 0.75, 0.88), (2.0, 3, 1.0, 0.92), (3.0, 2, 0.5, 0.86), (3.5, 0, 0.5, 0.9)],
    ],
    "chill_arp": [
        [(0.0, 12, 1.0, 0.85), (0.75, 10, 0.75, 0.74), (1.5, 7, 1.0, 0.82), (2.25, 5, 0.75, 0.76), (3.0, 3, 1.0, 0.80)],
        [(0.0, 14, 1.0, 0.88), (1.0, 12, 0.75, 0.78), (1.75, 10, 0.75, 0.82), (2.5, 7, 1.25, 0.86), (3.5, 5, 0.5, 0.72)],
    ],
    "lofi_jazz": [
        [(0.0, 4, 1.25, 0.78), (1.25, 7, 0.75, 0.72), (2.0, 11, 1.0, 0.82), (3.25, 9, 0.75, 0.70)],
        [(0.0, 9, 1.0, 0.76), (1.0, 7, 1.0, 0.74), (2.0, 4, 1.25, 0.80), (3.5, 2, 0.5, 0.68)],
    ],
    "cyber_arp16": [
        [(i * 0.25, [0, 3, 7, 12, 10, 7, 3, 1, 0, 7, 12, 15, 12, 7, 5, 3][i], 0.22, 0.92 if i % 4 == 0 else 0.72) for i in range(16)],
        [(i * 0.25, [0, 5, 8, 12, 15, 12, 8, 5, 3, 7, 10, 14, 10, 7, 3, 1][i], 0.22, 0.92 if i % 4 == 0 else 0.72) for i in range(16)],
    ],
    "vapor_dream": [
        [(0.0, 7, 1.5, 0.82), (1.5, 11, 1.25, 0.78), (2.75, 14, 1.25, 0.84)],
        [(0.0, 12, 1.5, 0.84), (1.5, 9, 1.25, 0.76), (2.75, 7, 1.25, 0.80)],
    ],
    "ambient_shimmer": [
        [(0.0, 12, 2.0, 0.74), (2.0, 15, 2.0, 0.72)],
        [(0.0, 19, 2.0, 0.76), (2.0, 14, 2.0, 0.70)],
    ],
}


def _synth_bass_stem(preset: Dict[str, Any], cfg: Dict[str, Any], total_samples: int, beat_s: float, rng: np.random.Generator) -> np.ndarray:
    root = int(preset["key_root_midi"])
    style = cfg.get("style", "distorted_808")
    drive = float(cfg.get("drive", 3.0))
    sub_gain = float(cfg.get("sub_gain", 0.9))
    mid_harm = float(cfg.get("mid_harmonics", 0.5))
    glide_s = float(cfg.get("glide_ms", 55.0)) / 1000.0
    pitch_drop_st = float(cfg.get("pitch_drop_st", 16.0))
    decay_s = float(cfg.get("decay_s", 0.7))
    pat_name = cfg.get("pattern_style", "drift_glide")
    bars_pat = BASS_PATTERNS.get(pat_name, BASS_PATTERNS["drift_glide"])

    bar_s = beat_s * 4.0
    n_bars = int(math.ceil(total_samples / (bar_s * SR))) + 1

    freq_env = np.full(total_samples, midi_to_hz(root), dtype=np.float64)
    amp_env = np.zeros(total_samples, dtype=np.float32)
    drop_env = np.zeros(total_samples, dtype=np.float64)

    prev_hz = midi_to_hz(root)
    for bar_idx in range(n_bars):
        pat = bars_pat[bar_idx % len(bars_pat)]
        for beat_off, semi, dur_beats, vel, glide in pat:
            start_i = int(round((bar_idx * bar_s + beat_off * beat_s) * SR))
            if start_i >= total_samples:
                continue
            dur_s = min(decay_s, max(0.08, dur_beats * beat_s * 1.12))
            n_note = min(total_samples - start_i, int(round(dur_s * SR)))
            if n_note <= 8:
                continue
            target_hz = midi_to_hz(root + semi)
            t = np.arange(n_note, dtype=np.float64) / SR
            if glide and glide_s > 0.002:
                f_seg = target_hz + (prev_hz - target_hz) * np.exp(-t / (max(0.005, glide_s) * 0.45))
            else:
                f_seg = np.full(n_note, target_hz, dtype=np.float64)
            freq_env[start_i : start_i + n_note] = f_seg
            if not glide:
                drop_env[start_i : start_i + n_note] = pitch_drop_st * np.exp(-t / 0.022)
            atk = np.minimum(1.0, t / 0.004)
            rel = np.exp(-t / max(0.14, dur_s * 0.85))
            tail_fade = np.ones(n_note, dtype=np.float64)
            fade_n = min(n_note, int(0.020 * SR))
            tail_fade[-fade_n:] = np.linspace(1.0, 0.0, fade_n)
            env = (atk * rel * tail_fade * vel).astype(np.float32)
            amp_env[start_i : start_i + n_note] = np.maximum(amp_env[start_i : start_i + n_note], env)
            prev_hz = target_hz

    inst_freq = freq_env * (2.0 ** (drop_env / 12.0))
    phase = np.cumsum(2.0 * np.pi * inst_freq / SR)

    if style in ("distorted_808", "brazilian_funk_808"):
        sub = np.sin(phase).astype(np.float32)
        extra_h = 0.28 if style == "brazilian_funk_808" else 0.16
        driven = np.tanh((sub * drive) + extra_h * np.sin(2.0 * phase) + 0.12 * np.sin(3.0 * phase)).astype(np.float32)
        hi_cut = 1350.0 if style == "brazilian_funk_808" else 920.0
        upper = biquad_filter(biquad_filter(driven, "highpass", 105.0, q=0.75), "lowpass", hi_cut, q=0.85)
        pure_sub = biquad_filter(sub, "lowpass", 118.0, q=0.8)
        mono = (pure_sub * sub_gain + upper * mid_harm) * amp_env
        grit = biquad_filter(upper * amp_env, "highpass", 180.0, q=0.7) * 0.18
        return np.stack([mono + grit, mono - grit], axis=1).astype(np.float32)

    if style in ("warm_reese_sub", "dnb_roller_sub"):
        p1 = np.cumsum(2.0 * np.pi * (inst_freq * 0.995) / SR)
        p2 = np.cumsum(2.0 * np.pi * (inst_freq * 1.005) / SR)
        saw1 = (2.0 * ((p1 / (2.0 * np.pi)) % 1.0) - 1.0).astype(np.float32)
        saw2 = (2.0 * ((p2 / (2.0 * np.pi)) % 1.0) - 1.0).astype(np.float32)
        sub = np.sin(phase).astype(np.float32)
        cut = 620.0 if style == "dnb_roller_sub" else 440.0
        rl = biquad_filter(np.tanh((saw1 + 0.65 * saw2) * drive), "lowpass", cut, q=1.0)
        rr = biquad_filter(np.tanh((saw2 + 0.65 * saw1) * drive), "lowpass", cut, q=1.0)
        return np.stack([(sub * sub_gain + rl * mid_harm) * amp_env, (sub * sub_gain + rr * mid_harm) * amp_env], axis=1).astype(np.float32)

    if style in ("synthwave_arp_bass", "acid_303_bass", "industrial_fm_bass"):
        saw = (2.0 * ((phase / (2.0 * np.pi)) % 1.0) - 1.0).astype(np.float32)
        sq = np.sign(np.sin(phase)).astype(np.float32)
        if style == "industrial_fm_bass":
            raw = np.sin(phase + 2.4 * np.sin(phase * 1.5)).astype(np.float32)
            filt = biquad_filter(np.tanh(raw * drive), "lowpass", 1400.0, q=1.4)
        elif style == "acid_303_bass":
            raw = 0.65 * saw + 0.35 * sq
            # Squelchy resonant bandpass + lowpass combo
            filt = biquad_filter(np.tanh(raw * drive), "lowpass", 920.0, q=3.8) + biquad_filter(raw, "bandpass", 760.0, q=4.5) * 0.55
        else:
            raw = 0.72 * saw + 0.28 * sq
            filt = biquad_filter(np.tanh(raw * drive), "lowpass", 1150.0, q=1.35)
        sub = np.sin(phase).astype(np.float32) * 0.55
        mono = (sub * sub_gain + filt * mid_harm) * amp_env
        return np.stack([mono, mono], axis=1).astype(np.float32)

    if style == "orchestral_contrabass":
        # Bowed low string/brass harmonic richness + deep clean sub
        bow = (np.sin(phase) + 0.52 * np.sin(2 * phase) + 0.32 * np.sin(3 * phase) + 0.18 * np.sin(4 * phase)).astype(np.float32)
        bow = biquad_filter(np.tanh(bow * drive * 0.65), "lowpass", 520.0, q=0.8)
        t_all = np.arange(total_samples, dtype=np.float32) / SR
        swell = 0.88 + 0.12 * np.sin(2.0 * np.pi * 0.35 * t_all)
        mono = bow * amp_env * sub_gain * swell
        return np.stack([mono, mono], axis=1).astype(np.float32)

    # electric_jazz_bass / deep_drone_sub fallback
    tone = (np.sin(phase) + 0.28 * np.sin(2.0 * phase) + 0.09 * np.sin(3.0 * phase)).astype(np.float32)
    tone = biquad_filter(np.tanh(tone * drive), "lowpass", 380.0, q=0.75) * amp_env * sub_gain
    return np.stack([tone, tone], axis=1).astype(np.float32)


def _synth_note(inst: str, hz: float, dur_s: float, cfg: Dict[str, Any], rng: np.random.Generator) -> np.ndarray:
    n = max(24, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float32) / SR
    fade = min(n, int(0.015 * SR))

    if inst in ("tr808_cowbell", "brazilian_cowbell_brass"):
        det = float(cfg.get("detune_ratio", 1.4815))
        bp_q = float(cfg.get("bandpass_q", 2.9))
        sq1 = np.sign(np.sin(2.0 * np.pi * hz * t))
        sq2 = np.sign(np.sin(2.0 * np.pi * hz * det * t))
        raw = (0.58 * sq1 + 0.42 * sq2).astype(np.float32)
        env = (0.52 * np.exp(-t / 0.028) + 0.48 * np.exp(-t / max(0.10, dur_s * 0.48))) * np.minimum(1.0, t / 0.0018)
        body = biquad_filter(raw * env, "bandpass", min(7500.0, hz * 1.42), q=bp_q)
        if inst == "brazilian_cowbell_brass":
            brass = (2.0 * ((hz * 0.5 * t) % 1.0) - 1.0).astype(np.float32) * np.exp(-t / max(0.14, dur_s * 0.6))
            body = body * 2.3 + biquad_filter(brass, "lowpass", 2600.0, q=1.1) * 0.55
        else:
            body = body * 2.4
        out = np.tanh(body * 1.38).astype(np.float32)
    elif inst == "synthwave_supersaw":
        acc = np.zeros(n, dtype=np.float32)
        for det_c in (-0.012, -0.005, 0.0, 0.005, 0.012):
            f = hz * (1.0 + det_c)
            acc += (2.0 * ((f * t) % 1.0) - 1.0).astype(np.float32)
        acc /= 5.0
        env = np.minimum(1.0, t / 0.018) * np.exp(-t / max(0.25, dur_s * 0.85))
        out = biquad_filter(np.tanh(acc * 1.55) * env, "lowpass", min(7500.0, hz * 5.2), q=1.1)
    elif inst == "orchestral_strings_brass":
        # Rich string ensemble vibrato + brass attack harmonics
        vib = 1.0 + 0.0045 * np.sin(2.0 * np.pi * 5.4 * t)
        ph = np.cumsum(2.0 * np.pi * hz * vib / SR)
        s1 = (2.0 * ((ph / (2.0 * np.pi)) % 1.0) - 1.0).astype(np.float32)
        s2 = (2.0 * (((ph * 1.004) / (2.0 * np.pi)) % 1.0) - 1.0).astype(np.float32)
        s3 = np.sin(ph * 0.5).astype(np.float32) * 0.45
        env = np.minimum(1.0, t / max(0.06, dur_s * 0.25)) * np.exp(-t / max(0.45, dur_s * 1.15))
        out = biquad_filter((0.45 * s1 + 0.45 * s2 + s3) * env, "lowpass", 3400.0, q=0.9)
    elif inst == "memphis_dark_bell":
        mod = 2.6 * np.exp(-t / 0.10) * np.sin(2.0 * np.pi * hz * 2.41 * t)
        car = np.sin(2.0 * np.pi * hz * t + mod) + 0.3 * np.sin(2.0 * np.pi * hz * 0.5 * t)
        env = np.exp(-t / max(0.22, dur_s * 0.65)) * np.minimum(1.0, t / 0.003)
        out = biquad_filter(np.tanh(car * env * 1.35), "lowpass", 3600.0, q=1.0)
    elif inst == "glass_bell_arp":
        mod = 1.9 * np.exp(-t / 0.14) * np.sin(2.0 * np.pi * hz * 3.005 * t)
        car = np.sin(2.0 * np.pi * hz * t + mod) + 0.26 * np.sin(2.0 * np.pi * hz * 2.0 * t) * np.exp(-t / 0.35)
        env = np.exp(-t / max(0.28, dur_s * 0.65)) * np.minimum(1.0, t / 0.004)
        out = (car * env * 0.75).astype(np.float32)
    elif inst == "rhodes_tine":
        drift = 1.0 + 0.0022 * np.sin(2.0 * np.pi * 1.7 * t + float(rng.uniform(0, 6.28)))
        ph = np.cumsum(2.0 * np.pi * hz * drift / SR)
        tine = 0.28 * np.sin(ph * 7.0) * np.exp(-t / 0.045)
        body = np.sin(ph) + 0.22 * np.sin(2.0 * ph) * np.exp(-t / 0.45) + 0.08 * np.sin(3.0 * ph) * np.exp(-t / 0.25)
        env = np.exp(-t / max(0.35, dur_s * 0.85)) * np.minimum(1.0, t / 0.006)
        out = np.tanh((body + tine) * env * 0.95).astype(np.float32)
    elif inst == "arcade_chiptune_lead":
        # 25% pulse wave + crisp fast arpeggio vibrato
        pulse = np.where(((hz * t) % 1.0) < 0.25, 0.75, -0.75).astype(np.float32)
        env = np.minimum(1.0, t / 0.002) * np.exp(-t / max(0.14, dur_s * 0.65))
        out = biquad_filter(pulse * env, "lowpass", 6800.0, q=0.8)
    elif inst == "acid_lead":
        saw = (2.0 * ((hz * t) % 1.0) - 1.0).astype(np.float32)
        env = np.minimum(1.0, t / 0.003) * np.exp(-t / max(0.16, dur_s * 0.55))
        out = np.tanh(biquad_filter(saw * env, "bandpass", min(4800.0, hz * 2.4), q=4.2) * 2.4).astype(np.float32)
    elif inst == "cyber_glitch_arp":
        fm = np.sin(2.0 * np.pi * hz * t + 3.2 * np.sin(2.0 * np.pi * hz * 2.0 * t) * np.exp(-t / 0.08))
        env = np.minimum(1.0, t / 0.002) * np.exp(-t / max(0.12, dur_s * 0.55))
        out = np.tanh(fm * env * 1.45).astype(np.float32)
    else:  # dreamwave_poly
        p1 = np.sin(2.0 * np.pi * hz * t)
        p2 = np.sin(2.0 * np.pi * hz * 1.004 * t)
        tri = (2.0 * np.abs(2.0 * ((hz * t) % 1.0) - 1.0) - 1.0).astype(np.float32)
        env = np.minimum(1.0, t / 0.04) * np.exp(-t / max(0.45, dur_s * 0.95))
        out = biquad_filter((0.4 * p1 + 0.35 * p2 + 0.35 * tri) * env, "lowpass", 3600.0, q=0.75)

    if fade > 1:
        out[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return out.astype(np.float32)


def _synth_melody_stem(preset: Dict[str, Any], cfg: Dict[str, Any], total_samples: int, beat_s: float, rng: np.random.Generator) -> np.ndarray:
    inst = cfg.get("instrument", "tr808_cowbell")
    root = int(preset["key_root_midi"]) + int(cfg.get("octave_shift", 24))
    motif_key = cfg.get("motif_style", "drift_cowbell")
    motifs = MELODY_MOTIFS.get(motif_key, MELODY_MOTIFS["drift_cowbell"])
    swing = float(preset.get("swing", 0.04))
    delay_mix = float(cfg.get("delay_mix", 0.25))
    delay_beats = float(cfg.get("delay_beats", 0.75))

    buf = np.zeros((total_samples, 2), dtype=np.float32)
    bar_s = beat_s * 4.0
    n_bars = int(math.ceil(total_samples / (bar_s * SR))) + 1

    for bar_idx in range(n_bars):
        motif = motifs[(bar_idx // 2) % len(motifs)]
        oct_var = 12 if (bar_idx % 8 in (6, 7) and inst in ("tr808_cowbell", "brazilian_cowbell_brass")) else 0
        for idx, (beat_off, semi, dur_beats, vel) in enumerate(motif):
            sw = (swing * beat_s * 0.5) if (int(round(beat_off * 4)) % 2 == 1) else 0.0
            start_i = int(round((bar_idx * bar_s + beat_off * beat_s + sw) * SR))
            if start_i >= total_samples:
                continue
            hz = midi_to_hz(root + semi + oct_var)
            dur_s = max(0.11, dur_beats * beat_s * 1.05)
            note = _synth_note(inst, hz, dur_s, cfg, rng)
            pan = float(0.28 * math.sin(idx * 1.15 + bar_idx * 0.5))
            mix_stereo(buf, note, start_i, gain=vel * 0.78, pan=pan)

    if delay_mix > 0.02:
        buf = stereo_delay(buf, delay_s=max(0.08, beat_s * delay_beats), feedback=0.34, mix=delay_mix)
    return buf.astype(np.float32)


def _synth_kick(kit: str) -> np.ndarray:
    dur = 0.34
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    if kit in ("memphis_trap", "brazilian_phonk_kit", "drill_kit"):
        f0 = 50.0 if kit == "brazilian_phonk_kit" else 46.0
        sweep = 185.0 if kit == "brazilian_phonk_kit" else 145.0
        drive = 2.5 if kit == "brazilian_phonk_kit" else 1.9
        f = f0 + sweep * np.exp(-t / 0.017)
        env = np.exp(-t / 0.11) * np.minimum(1.0, t / 0.0012)
        click = np.exp(-t / 0.003) * np.sin(2.0 * np.pi * 2600.0 * t) * 0.45
        return np.tanh((np.sin(np.cumsum(2.0 * np.pi * f / SR)) * env + click) * drive).astype(np.float32)
    if kit in ("synthwave_linn", "industrial_stomp"):
        f = 54.0 + 130.0 * np.exp(-t / 0.018)
        env = np.exp(-t / 0.125) * np.minimum(1.0, t / 0.0015)
        punch = np.exp(-t / 0.005) * np.sin(2.0 * np.pi * 1600.0 * t) * 0.38
        return np.tanh((np.sin(np.cumsum(2.0 * np.pi * f / SR)) * env + punch) * (2.3 if kit == "industrial_stomp" else 1.65)).astype(np.float32)
    if kit == "liquid_dnb":
        f = 58.0 + 140.0 * np.exp(-t / 0.014)
        env = np.exp(-t / 0.085) * np.minimum(1.0, t / 0.0012)
        return np.tanh(np.sin(np.cumsum(2.0 * np.pi * f / SR)) * env * 1.55).astype(np.float32)
    # dusty_boombap / liquid_halftime / ambient_minimal
    f = 48.0 + 86.0 * np.exp(-t / 0.025)
    env = np.exp(-t / 0.145) * np.minimum(1.0, t / 0.0022)
    return biquad_filter(np.tanh(np.sin(np.cumsum(2.0 * np.pi * f / SR)) * env * 1.3), "lowpass", 2800.0).astype(np.float32)


def _synth_snare(kit: str, rng: np.random.Generator) -> np.ndarray:
    dur = 0.42 if kit in ("synthwave_linn", "liquid_halftime") else 0.28
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    if kit == "synthwave_linn":
        # Big 80s gated snare
        body = np.sin(2.0 * np.pi * 185.0 * t) * np.exp(-t / 0.065)
        gate = np.where(t < 0.22, 1.0, np.exp(-(t - 0.22) / 0.02)).astype(np.float32)
        tail = biquad_filter(noise, "bandpass", 1900.0, q=0.65) * gate * 0.95
        return np.tanh((body * 0.85 + tail) * 1.45).astype(np.float32)
    if kit == "brazilian_phonk_kit":
        # Snappy mandelao clap + metallic woodblock perc
        c_env = np.exp(-t / 0.009) + 0.85 * np.exp(-np.maximum(0.0, t - 0.010) / 0.011) * (t >= 0.010)
        clap = biquad_filter(noise, "bandpass", 1650.0, q=1.1) * c_env
        snap = np.sin(2.0 * np.pi * (420.0 + 220.0 * np.exp(-t / 0.01)) * t) * np.exp(-t / 0.032)
        return np.tanh((clap * 1.35 + snap * 0.85) * 1.65).astype(np.float32)
    if kit == "liquid_dnb":
        body = np.sin(2.0 * np.pi * 235.0 * t) * np.exp(-t / 0.036)
        snap = biquad_filter(noise, "bandpass", 2600.0, q=0.85) * np.exp(-t / 0.065)
        return np.tanh((body * 0.8 + snap * 1.1) * 1.35).astype(np.float32)
    # Memphis trap / drill / boombap
    body = np.sin(2.0 * np.pi * (190.0 + 55.0 * np.exp(-t / 0.012)) * t) * np.exp(-t / 0.045)
    snap = biquad_filter(noise, "bandpass", 2100.0, q=0.88) * np.exp(-t / 0.075)
    air = biquad_filter(noise, "highpass", 4200.0, q=0.7) * np.exp(-t / 0.05)
    return np.tanh((body * 0.75 + snap * 1.1 + air * 0.5) * 1.35).astype(np.float32)


def _synth_hat(open_hat: bool, kit: str, rng: np.random.Generator) -> np.ndarray:
    dur = 0.28 if open_hat else 0.058
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    ratios = [205.3, 304.4, 369.6, 522.7, 540.0, 800.0]
    metal = sum(np.sign(np.sin(2.0 * np.pi * f * 9.6 * t)).astype(np.float32) for f in ratios) / len(ratios)
    noise = rng.standard_normal(n).astype(np.float32)
    hp = 5400.0 if kit == "dusty_boombap" else 6800.0
    src = biquad_filter(metal * 0.45 + noise * 0.55, "highpass", hp, q=0.85)
    decay = 0.10 if open_hat else 0.016
    env = np.exp(-t / decay) * np.minimum(1.0, t / 0.001)
    return (src * env * (0.72 if open_hat else 0.62)).astype(np.float32)


DRUM_KITS_STEPS: Dict[str, Dict[str, Any]] = {
    "memphis_trap": {"kick": [0, 6, 10, 14], "snare": [4, 12], "open": [7, 15], "hat_d": 0.92, "roll": 0.55},
    "brazilian_phonk_kit": {"kick": [0, 3, 6, 8, 11, 14], "snare": [4, 12], "open": [10, 15], "hat_d": 0.85, "roll": 0.35},
    "drill_kit": {"kick": [0, 9, 14], "snare": [6, 12], "open": [11], "hat_d": 0.78, "roll": 0.62},
    "synthwave_linn": {"kick": [0, 4, 8, 12], "snare": [4, 12], "open": [2, 6, 10, 14], "hat_d": 0.90, "roll": 0.10},
    "liquid_dnb": {"kick": [0, 10], "snare": [4, 12], "open": [6, 14], "hat_d": 0.95, "roll": 0.35},
    "dusty_boombap": {"kick": [0, 7, 10], "snare": [4, 12], "open": [14], "hat_d": 0.64, "roll": 0.08},
    "liquid_halftime": {"kick": [0, 10], "snare": [8], "open": [14], "hat_d": 0.58, "roll": 0.18},
    "industrial_stomp": {"kick": [0, 4, 8, 12, 14], "snare": [4, 12], "open": [6, 14], "hat_d": 0.75, "roll": 0.25},
    "ambient_minimal": {"kick": [0, 10], "snare": [8], "open": [], "hat_d": 0.25, "roll": 0.0},
    "cyber_break": {"kick": [0, 3, 10], "snare": [4, 12, 15], "open": [7, 14], "hat_d": 0.88, "roll": 0.45},
    "vapor_slow": {"kick": [0, 8, 10], "snare": [4, 12], "open": [14], "hat_d": 0.48, "roll": 0.05},
}


def _synth_drums_stem(preset: Dict[str, Any], cfg: Dict[str, Any], total_samples: int, beat_s: float, rng: np.random.Generator) -> Tuple[np.ndarray, List[int]]:
    kit = cfg.get("kit", "memphis_trap")
    spec = DRUM_KITS_STEPS.get(kit, DRUM_KITS_STEPS["memphis_trap"])
    swing = float(preset.get("swing", 0.04))
    kick_steps = set(cfg.get("kick_steps", spec["kick"]))
    snare_steps = set(cfg.get("snare_steps", spec["snare"]))
    open_steps = set(cfg.get("open_hat_steps", spec["open"]))
    hat_d = float(cfg.get("hat_density", spec["hat_d"]))
    roll_p = float(cfg.get("triplet_roll_prob", spec["roll"]))

    buf = np.zeros((total_samples, 2), dtype=np.float32)
    kick_s = _synth_kick(kit)
    snare_s = _synth_snare(kit, rng)
    ch_s = _synth_hat(False, kit, rng)
    oh_s = _synth_hat(True, kit, rng)

    step_s = beat_s * 0.25
    bar_s = beat_s * 4.0
    n_bars = int(math.ceil(total_samples / (bar_s * SR))) + 1
    kick_positions: List[int] = []

    for bar_idx in range(n_bars):
        for step in range(16):
            sw = (swing * step_s * 0.65) if (step % 2 == 1) else 0.0
            idx = int(round((bar_idx * bar_s + step * step_s + sw) * SR))
            if idx >= total_samples:
                continue
            if step in kick_steps:
                vel = 1.0 if step == 0 else float(rng.uniform(0.84, 0.96))
                mix_stereo(buf, kick_s, idx, gain=vel * 1.04, pan=0.0)
                kick_positions.append(idx)
            if step in snare_steps:
                mix_stereo(buf, snare_s, idx, gain=float(rng.uniform(0.88, 1.0)) * 0.90, pan=0.03)
            if step in open_steps:
                mix_stereo(buf, oh_s, idx, gain=0.56, pan=0.26)
            elif rng.random() < hat_d:
                if (step in (6, 11, 14, 15)) and (rng.random() < roll_p):
                    n_sub = 3 if step in (6, 14) else 4
                    for k in range(n_sub):
                        sub_i = idx + int(round((step_s / n_sub) * k * SR))
                        mix_stereo(buf, ch_s, sub_i, gain=0.45 + 0.13 * k, pan=-0.22 + 0.15 * k)
                else:
                    vel = (0.62 if step % 2 == 0 else 0.40) * float(rng.uniform(0.88, 1.06))
                    mix_stereo(buf, ch_s, idx, gain=vel, pan=-0.20 if step % 2 == 0 else 0.18)

    return buf.astype(np.float32), kick_positions


VOWEL_FORMANTS = [
    [(730.0, 1.0), (1090.0, 0.55), (2440.0, 0.25)],
    [(570.0, 1.0), (840.0, 0.60), (2410.0, 0.20)],
    [(300.0, 1.0), (870.0, 0.48), (2240.0, 0.18)],
    [(530.0, 1.0), (1840.0, 0.52), (2480.0, 0.22)],
]


def _synth_formant_chop(pitch_hz: float, dur_s: float, vowel_idx: int) -> np.ndarray:
    n = max(32, int(round(dur_s * SR)))
    t = np.arange(n, dtype=np.float32) / SR
    vib = 1.0 + 0.008 * np.sin(2.0 * np.pi * 5.2 * t)
    ph = np.cumsum(2.0 * np.pi * pitch_hz * vib / SR)
    glottal = (2.0 * ((ph / (2.0 * np.pi)) % 1.0) - 1.0).astype(np.float32)
    out = np.zeros(n, dtype=np.float32)
    for f_hz, amp in VOWEL_FORMANTS[vowel_idx % len(VOWEL_FORMANTS)]:
        out += biquad_filter(glottal, "bandpass", f_hz, q=5.5) * amp
    env = np.minimum(1.0, t / 0.012) * np.exp(-t / max(0.08, dur_s * 0.72))
    fade = min(n, int(0.015 * SR))
    env[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return np.tanh(out * env * 2.2).astype(np.float32)


def _synth_atmos_vocal_stem(preset: Dict[str, Any], cfg: Dict[str, Any], total_samples: int, beat_s: float, rng: np.random.Generator) -> np.ndarray:
    root = int(preset["key_root_midi"]) + 12
    chords = cfg.get("chord_progression", [[0, 3, 7], [1, 5, 8], [0, 3, 7], [10, 1, 5]])
    pad_gain = float(cfg.get("pad_gain", 0.42))
    vocal_chops = bool(cfg.get("vocal_formant_chops", True))
    vocal_gain = float(cfg.get("vocal_gain", 0.42))
    bell_gain = float(cfg.get("dark_bell_gain", 0.26))
    pad_lpf = float(cfg.get("pad_lpf_hz", 2100.0))

    buf = np.zeros((total_samples, 2), dtype=np.float32)
    bar_s = beat_s * 4.0
    n_bars = int(math.ceil(total_samples / (bar_s * SR))) + 1

    for bar_idx in range(n_bars):
        chord = chords[bar_idx % len(chords)]
        start_i = int(round(bar_idx * bar_s * SR))
        n_bar = min(total_samples - start_i, int(round(bar_s * 1.08 * SR)))
        if n_bar <= 32:
            continue
        t = np.arange(n_bar, dtype=np.float32) / SR
        atk = np.minimum(1.0, t / max(0.04, bar_s * 0.22))
        rel = np.minimum(1.0, np.maximum(0.0, (n_bar / SR - t) / max(0.05, bar_s * 0.24)))
        env = (atk * rel).astype(np.float32)
        pad_l = np.zeros(n_bar, dtype=np.float32)
        pad_r = np.zeros(n_bar, dtype=np.float32)
        for semi in chord:
            hz = midi_to_hz(root + semi)
            p_l = 2.0 * np.pi * (hz * 0.9965) * t
            p_r = 2.0 * np.pi * (hz * 1.0035) * t
            v_l = 0.62 * np.sin(p_l) + 0.38 * np.tanh(1.6 * np.sin(p_l) + 0.5 * np.sin(2.0 * p_l))
            v_r = 0.62 * np.sin(p_r) + 0.38 * np.tanh(1.6 * np.sin(p_r) + 0.5 * np.sin(2.0 * p_r))
            pad_l += v_l * (0.32 / max(1, len(chord)))
            pad_r += v_r * (0.32 / max(1, len(chord)))
        pad_seg = biquad_filter(np.stack([pad_l * env, pad_r * env], axis=1), "lowpass", pad_lpf, q=0.75)
        mix_stereo(buf, pad_seg, start_i, gain=pad_gain)

        if bell_gain > 0.01 and bar_idx % 2 == 0:
            bell = _synth_note("glass_bell_arp", midi_to_hz(root + chord[0] + 12), min(bar_s * 1.4, 2.2), {}, rng)
            mix_stereo(buf, bell, start_i, gain=bell_gain * 0.52, pan=-0.35 if bar_idx % 4 == 0 else 0.35)

    if vocal_chops and vocal_gain > 0.01:
        chop_pattern = [(0.5, 0, 0.32, 0), (1.0, 0, 0.25, 1), (1.5, 3, 0.35, 2), (2.5, 0, 0.28, 3), (3.0, 1, 0.36, 0), (3.5, 0, 0.24, 1)]
        for bar_idx in range(n_bars):
            if bar_idx % 2 == 1:
                for beat_off, semi, dur_b, vow in chop_pattern:
                    start_i = int(round((bar_idx * bar_s + beat_off * beat_s) * SR))
                    if start_i >= total_samples:
                        continue
                    hz = midi_to_hz(root - 12 + semi)
                    chop = _synth_formant_chop(hz, dur_b * beat_s, vow)
                    chop = biquad_filter(biquad_filter(chop, "highpass", 340.0, q=0.8), "lowpass", 3100.0, q=0.9)
                    mix_stereo(buf, chop, start_i, gain=vocal_gain * 0.56, pan=0.25 * math.sin(bar_idx + vow))

    return buf.astype(np.float32)


# ---------------------------------------------------------------------------
# ComposableAudioDAG
# ---------------------------------------------------------------------------

class ComposableAudioDAG:
    """True insert-between-layer composable DSP graph connecting 4 stems -> master bus."""

    def __init__(self, recipe: Dict[str, Any]) -> None:
        self.id: str = str(recipe.get("id", "custom_dag"))
        self.title: str = str(recipe.get("title", "Custom Composable DAG"))
        self.genre: str = str(recipe.get("genre", "hybrid"))
        self.mood: str = str(recipe.get("mood", "nocturnal"))
        self.bpm: float = float(recipe.get("bpm", 130.0))
        self.swing: float = float(recipe.get("swing", 0.04))
        self.key_root_midi: int = int(recipe.get("key_root_midi", 42))
        self.scale_intervals: List[int] = list(recipe.get("scale_intervals", [0, 2, 3, 5, 7, 8, 10]))
        self.lineage: Dict[str, Any] = copy.deepcopy(recipe.get("lineage", {}))

        stems_raw = recipe.get("stems", {})
        self.stems: Dict[str, StemChain] = {
            s: StemChain.from_dict(s, stems_raw.get(s, {}))
            for s in STEM_NAMES
        }
        master_raw = recipe.get("master", {})
        self.target_lufs: float = float(master_raw.get("target_lufs", -14.0))
        self.true_peak_db: float = float(master_raw.get("true_peak_db", -1.0))
        self.master: StemChain = StemChain.from_dict("master", master_raw)

    def _get_bus(self, bus_name: str) -> StemChain:
        if bus_name == "master":
            return self.master
        if bus_name in self.stems:
            return self.stems[bus_name]
        raise ValueError(f"Unknown bus '{bus_name}'. Valid buses: {ALL_BUSES}")

    def insert_fx_between(
        self,
        bus_name: str,
        node: Union[AudioFXNode, str],
        params: Optional[Dict[str, Any]] = None,
        index: Optional[int] = None,
        enabled: bool = True,
    ) -> AudioFXNode:
        """Insert a DSP FX sublayer between stem source/existing FX and the master bus."""
        return self._get_bus(bus_name).insert_fx_between(node, params=params, index=index, enabled=enabled)

    def reorder_fx(self, bus_name: str, from_idx: int, to_idx: int) -> None:
        self._get_bus(bus_name).reorder_fx(from_idx, to_idx)

    def remove_fx(self, bus_name: str, index: int) -> AudioFXNode:
        return self._get_bus(bus_name).remove_fx(index)

    def mute_stem(self, stem_name: str, muted: bool = True) -> None:
        if stem_name not in self.stems:
            raise ValueError(f"Unknown stem '{stem_name}'. Choose from {STEM_NAMES}")
        self.stems[stem_name].muted = bool(muted)

    def solo_stem(self, stem_name: str, solo: bool = True) -> None:
        if stem_name not in self.stems:
            raise ValueError(f"Unknown stem '{stem_name}'. Choose from {STEM_NAMES}")
        self.stems[stem_name].solo = bool(solo)

    def render_raw_stems(self, duration_s: float, seed: int = 20261227) -> Tuple[Dict[str, np.ndarray], List[int]]:
        rng = np.random.default_rng(seed)
        total_samples = max(64, int(round(duration_s * SR)))
        beat_s = 60.0 / max(40.0, self.bpm)
        preset_ctx = {
            "key_root_midi": self.key_root_midi,
            "swing": self.swing,
            "scale_intervals": self.scale_intervals,
        }
        bass = _synth_bass_stem(preset_ctx, self.stems["808_sub"].synth, total_samples, beat_s, rng)
        melody = _synth_melody_stem(preset_ctx, self.stems["melody_lead"].synth, total_samples, beat_s, rng)
        drums, kick_positions = _synth_drums_stem(preset_ctx, self.stems["drums"].synth, total_samples, beat_s, rng)
        atmos = _synth_atmos_vocal_stem(preset_ctx, self.stems["atmos_vocal"].synth, total_samples, beat_s, rng)
        return {
            "808_sub": bass,
            "melody_lead": melody,
            "drums": drums,
            "atmos_vocal": atmos,
        }, kick_positions

    def process_graph(
        self,
        raw_stems: Dict[str, np.ndarray],
        kick_positions: Optional[List[int]] = None,
        seed: int = 20261227,
    ) -> Tuple[np.ndarray, Dict[str, np.ndarray]]:
        """Evaluate all stem FX chains, mix active stems, and evaluate master FX chain."""
        beat_s = 60.0 / max(40.0, self.bpm)
        ctx = {"beat_s": beat_s, "kick_positions": kick_positions or [], "seed": seed}
        any_solo = any(ch.solo for ch in self.stems.values())

        first = ensure_stereo(next(iter(raw_stems.values())))
        n_samples = first.shape[0]
        processed_stems: Dict[str, np.ndarray] = {}
        mix = np.zeros((n_samples, 2), dtype=np.float32)

        for name in STEM_NAMES:
            chain = self.stems[name]
            src = ensure_stereo(raw_stems[name])
            if chain.muted or (any_solo and not chain.solo):
                proc = np.zeros_like(src, dtype=np.float32)
            else:
                proc = chain.process(src, sr=SR, ctx=ctx)
            processed_stems[name] = proc
            mix += proc

        # Master FX chain
        master_out = self.master.process(mix, sr=SR, ctx=ctx)
        # Clean subsonic HPF & smooth intro/outro fades
        master_out = biquad_filter(master_out, "highpass", 26.0, q=0.707, sr=SR)
        fi = min(n_samples, int(0.035 * SR))
        fo = min(n_samples, int(min(1.4, n_samples / SR * 0.12) * SR))
        if fi > 1:
            master_out[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
        if fo > 1:
            master_out[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]

        # Safe pre-normalization peak ceiling (-1.5 dBFS) prior to two-pass EBU R128
        peak = float(np.max(np.abs(master_out)) + 1e-9)
        if peak > 1e-6:
            master_out = master_out * (0.84 / peak)
        return master_out.astype(np.float32), processed_stems

    def render(self, duration_s: float = 24.0, seed: int = 20261227) -> Tuple[np.ndarray, Dict[str, np.ndarray], Dict[str, Any]]:
        raw_stems, kicks = self.render_raw_stems(duration_s=duration_s, seed=seed)
        master_audio, proc_stems = self.process_graph(raw_stems, kick_positions=kicks, seed=seed)
        info = {
            "id": self.id,
            "title": self.title,
            "genre": self.genre,
            "bpm": self.bpm,
            "duration_s": round(master_audio.shape[0] / SR, 3),
            "kick_count": len(kicks),
            "fx_node_counts": {b: len(self._get_bus(b).fx_chain) for b in ALL_BUSES},
            "seed": seed,
        }
        return master_audio, proc_stems, info

    def render_to_files(
        self,
        out_dir: Path,
        slug: Optional[str] = None,
        duration_s: float = 24.0,
        seed: int = 20261227,
        export_mp3: bool = True,
        export_stems: bool = False,
    ) -> Dict[str, Any]:
        master_pre, proc_stems, info = self.render(duration_s=duration_s, seed=seed)
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        name = slug or self.id
        raw_wav = out_dir / f"{name}_raw_tmp.wav"
        master_wav = out_dir / f"{name}.wav"
        write_wav(raw_wav, master_pre, sr=SR)
        lufs_report = loudness_normalize_ebur128(
            raw_wav, master_wav, target_lufs=self.target_lufs, true_peak=self.true_peak_db
        )
        raw_wav.unlink(missing_ok=True)

        master_mp3 = None
        if export_mp3:
            master_mp3 = out_dir / f"{name}.mp3"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(master_wav),
                    "-c:a", "libmp3lame", "-b:a", "192k",
                    "-metadata", f"title={self.title}",
                    "-metadata", "artist=Night Relay Composable Audio DAG",
                    str(master_mp3),
                ],
                check=True,
            )

        stem_files: Dict[str, str] = {}
        if export_stems:
            sdir = out_dir / f"{name}_stems"
            sdir.mkdir(exist_ok=True)
            for sname, sbuf in proc_stems.items():
                pk = float(np.max(np.abs(sbuf)) + 1e-9)
                sp = sdir / f"{sname}.wav"
                write_wav(sp, sbuf * min(1.0, 0.88 / pk), sr=SR)
                stem_files[sname] = str(sp)

        probe = json.loads(subprocess.check_output(
            ["ffprobe", "-v", "error", "-of", "json", "-show_format", "-show_streams", str(master_wav)]
        ))
        recipe_path = out_dir / f"{name}_recipe.json"
        recipe_path.write_text(self.to_json())

        report = {
            **info,
            "wav_path": str(master_wav),
            "wav_bytes": master_wav.stat().st_size,
            "mp3_path": str(master_mp3) if master_mp3 else None,
            "mp3_bytes": master_mp3.stat().st_size if master_mp3 else None,
            "recipe_path": str(recipe_path),
            "stems": stem_files,
            "ffprobe_duration_s": round(float(probe["format"]["duration"]), 3),
            "sample_rate": int(probe["streams"][0]["sample_rate"]),
            "channels": int(probe["streams"][0]["channels"]),
            "loudness": lufs_report,
        }
        return report

    def to_dict(self) -> Dict[str, Any]:
        master_d = self.master.to_dict()
        master_d["target_lufs"] = self.target_lufs
        master_d["true_peak_db"] = self.true_peak_db
        d: Dict[str, Any] = {
            "id": self.id,
            "title": self.title,
            "genre": self.genre,
            "mood": self.mood,
            "bpm": round(float(self.bpm), 2),
            "swing": round(float(self.swing), 4),
            "key_root_midi": int(self.key_root_midi),
            "scale_intervals": list(self.scale_intervals),
            "stems": {s: self.stems[s].to_dict() for s in STEM_NAMES},
            "master": master_d,
        }
        if self.lineage:
            d["lineage"] = copy.deepcopy(self.lineage)
        return d

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ComposableAudioDAG":
        return cls(data)

    @classmethod
    def from_json(cls, text: str) -> "ComposableAudioDAG":
        return cls.from_dict(json.loads(text))


# ---------------------------------------------------------------------------
# EBU R128 Two-Pass Loudness Normalization & Verification
# ---------------------------------------------------------------------------

def loudness_normalize_ebur128(
    in_wav: Path,
    out_wav: Path,
    target_lufs: float = -14.0,
    true_peak: float = -1.0,
) -> Dict[str, Any]:
    p1 = subprocess.run(
        [
            "ffmpeg", "-v", "info", "-nostdin", "-y", "-i", str(in_wav),
            "-af", f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=9:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if not m:
        raise RuntimeError(f"Failed to parse loudnorm pass-1 stats:\n{p1.stderr[-600:]}")
    stats = json.loads(m.group(0))

    af2 = (
        f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=9:linear=true:"
        f"measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}"
    )
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(in_wav),
            "-af", af2, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_wav),
        ],
        check=True,
    )
    chk = subprocess.run(
        ["ffmpeg", "-nostdin", "-i", str(out_wav), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    i_match = re.findall(r"I:\s*(-?[0-9.]+)\s*LUFS", chk.stderr)
    tp_match = re.findall(r"Peak:\s*(-?[0-9.]+)\s*dBFS", chk.stderr)
    return {
        "target_lufs": target_lufs,
        "target_true_peak_db": true_peak,
        "measured_pre_lufs": float(stats["input_i"]),
        "verified_post_lufs": float(i_match[-1]) if i_match else None,
        "verified_true_peak_dbtp": float(tp_match[-1]) if tp_match else None,
    }


# ---------------------------------------------------------------------------
# Seeded Genetic Mutation & Crossover Engine
# ---------------------------------------------------------------------------

def _perturb_fx_params(fx_type: str, params: Dict[str, Any], rng: np.random.Generator, intensity: float) -> Dict[str, Any]:
    out = copy.deepcopy(params)
    ranges = FX_CATALOG[fx_type]["ranges"]
    for k, (lo, hi) in ranges.items():
        if k not in out:
            continue
        if isinstance(lo, int) and isinstance(hi, int):
            span = max(1, int(round((hi - lo) * intensity)))
            val = int(out[k]) + int(rng.integers(-span, span + 1))
            out[k] = int(np.clip(val, lo, hi))
        else:
            delta = float(rng.uniform(-1.0, 1.0)) * (hi - lo) * intensity * 0.5
            out[k] = round(float(np.clip(float(out[k]) + delta, lo, hi)), 4)
    return out


def _random_fx_node(rng: np.random.Generator) -> Dict[str, Any]:
    fx_type = str(rng.choice(FX_NAMES))
    params = {}
    for k, (lo, hi) in FX_CATALOG[fx_type]["ranges"].items():
        if isinstance(lo, int) and isinstance(hi, int):
            params[k] = int(rng.integers(lo, hi + 1))
        else:
            params[k] = round(float(rng.uniform(lo, hi)), 4)
    return {"type": fx_type, "enabled": True, "params": params}


def mutate_preset(
    preset: Union[Dict[str, Any], ComposableAudioDAG],
    seed: int = 20261227,
    intensity: float = 0.35,
) -> Dict[str, Any]:
    """Deterministically mutate BPM, key, stem synths, and insertable FX sublayers."""
    base = preset.to_dict() if isinstance(preset, ComposableAudioDAG) else copy.deepcopy(preset)
    rng = np.random.default_rng(seed)
    intensity = float(np.clip(intensity, 0.05, 1.0))

    # 1. Mutate global tempo / pitch / swing
    base["bpm"] = round(float(np.clip(base["bpm"] + rng.uniform(-12.0, 12.0) * intensity, 68.0, 182.0)), 1)
    base["key_root_midi"] = int(np.clip(base["key_root_midi"] + int(rng.integers(-3, 4)), 34, 52))
    base["swing"] = round(float(np.clip(base.get("swing", 0.04) + rng.uniform(-0.04, 0.05) * intensity, 0.0, 0.22)), 4)

    # 2. Mutate per-stem synth gain & FX chains (parameter tweak, insert, or reorder)
    mutations_log: List[str] = []
    for bus in ALL_BUSES:
        target = base["master"] if bus == "master" else base["stems"][bus]
        if bus != "master":
            target["gain"] = round(float(np.clip(target.get("gain", 0.9) * float(rng.uniform(0.86, 1.14)), 0.35, 1.35)), 3)
        chain = target.setdefault("fx_chain", [])
        # Perturb existing FX params
        for node in chain:
            node["params"] = _perturb_fx_params(node["type"], node.get("params", {}), rng, intensity)
        # Probabilistic topology mutation: insert between, reorder, or prune
        roll = float(rng.random())
        if roll < 0.45 * intensity + 0.18 and len(chain) < 5:
            new_fx = _random_fx_node(rng)
            # Keep master clean from harsh bitcrush/formant unless high intensity
            if bus == "master" and new_fx["type"] in ("formant_chop_gate", "half_time_warp"):
                new_fx["type"] = "eq_tilt_dark"
                new_fx["params"] = copy.deepcopy(FX_CATALOG["eq_tilt_dark"]["defaults"])
            pos = int(rng.integers(0, len(chain) + 1))
            chain.insert(pos, new_fx)
            mutations_log.append(f"+{bus}[{pos}]:{new_fx['type']}")
        elif roll < 0.72 and len(chain) >= 2:
            i = int(rng.integers(0, len(chain)))
            j = (i + 1) % len(chain)
            chain[i], chain[j] = chain[j], chain[i]
            mutations_log.append(f"~{bus}:swap({i},{j})")

    base["id"] = f"{base['id']}_mut_{seed % 10000:04d}"
    base["title"] = f"{base['title']} (Mutated #{seed % 1000:03d})"
    base["lineage"] = {
        "op": "mutate",
        "parent": preset.id if isinstance(preset, ComposableAudioDAG) else preset.get("id"),
        "seed": seed,
        "intensity": intensity,
        "changes": mutations_log,
    }
    return base


def crossover_presets(
    preset_a: Union[Dict[str, Any], ComposableAudioDAG],
    preset_b: Union[Dict[str, Any], ComposableAudioDAG],
    seed: int = 20261227,
) -> Dict[str, Any]:
    """Deterministically breed two presets by combining stems, tempo/key, and splicing FX chains."""
    a = preset_a.to_dict() if isinstance(preset_a, ComposableAudioDAG) else copy.deepcopy(preset_a)
    b = preset_b.to_dict() if isinstance(preset_b, ComposableAudioDAG) else copy.deepcopy(preset_b)
    rng = np.random.default_rng(seed)

    alpha = float(rng.uniform(0.32, 0.68))
    bpm = round(a["bpm"] * alpha + b["bpm"] * (1.0 - alpha), 1)
    swing = round(a.get("swing", 0.04) * alpha + b.get("swing", 0.04) * (1.0 - alpha), 4)
    key_parent = a if rng.random() < 0.5 else b

    child_stems: Dict[str, Any] = {}
    stem_sources: Dict[str, str] = {}
    # Guarantee true hybrid: pick at least 1 stem from A and 1 from B
    picks = ["A", "B", "A" if rng.random() < 0.5 else "B", "B" if rng.random() < 0.5 else "A"]
    rng.shuffle(picks)
    for stem_name, src_code in zip(STEM_NAMES, picks):
        src = a["stems"][stem_name] if src_code == "A" else b["stems"][stem_name]
        other = b["stems"][stem_name] if src_code == "A" else a["stems"][stem_name]
        st = copy.deepcopy(src)
        # Splice FX sublayers: take primary stem's chain + borrow 1 FX sublayer from the other parent if available
        if other.get("fx_chain") and len(st.get("fx_chain", [])) < 4:
            borrowed = copy.deepcopy(other["fx_chain"][int(rng.integers(0, len(other["fx_chain"])))])
            if all(n["type"] != borrowed["type"] for n in st["fx_chain"]):
                ins_pos = int(rng.integers(0, len(st["fx_chain"]) + 1))
                st["fx_chain"].insert(ins_pos, borrowed)
        child_stems[stem_name] = st
        stem_sources[stem_name] = a["id"] if src_code == "A" else b["id"]

    # Master chain crossover (blend unique FX nodes from both parents, cap at 3)
    master_fx: List[Dict[str, Any]] = []
    seen = set()
    for node in (a["master"].get("fx_chain", [])[:2] + b["master"].get("fx_chain", [])[:2]):
        if node["type"] not in seen and len(master_fx) < 3:
            master_fx.append(copy.deepcopy(node))
            seen.add(node["type"])

    child = {
        "id": f"xover_{a['id'][:10]}_x_{b['id'][:10]}_{seed % 1000:03d}",
        "title": f"Genetic Fusion: {a['title'].split('—')[0].strip()} × {b['title'].split('—')[0].strip()}",
        "genre": "hybrid_genetic_fusion",
        "mood": f"{a.get('mood', 'dark')}_x_{b.get('mood', 'neon')}",
        "bpm": bpm,
        "swing": swing,
        "key_root_midi": int(key_parent["key_root_midi"]),
        "scale_intervals": list(key_parent["scale_intervals"]),
        "stems": child_stems,
        "master": {
            "gain": 1.0,
            "muted": False,
            "solo": False,
            "target_lufs": -14.0,
            "true_peak_db": -1.0,
            "fx_chain": master_fx,
        },
        "lineage": {
            "op": "crossover",
            "parent_a": a["id"],
            "parent_b": b["id"],
            "seed": seed,
            "stem_sources": stem_sources,
        },
    }
    return child


def load_presets_24(path: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    p = path or (ROOT / "presets_24.json")
    data = json.loads(p.read_text())
    return data["presets"] if "presets" in data else data


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser(description="Composable Insert-Between-Layer Audio DAG Engine")
    ap.add_argument("--preset", type=str, default="brazilian_phonk", help="Preset ID from presets_24.json")
    ap.add_argument("--crossover-with", type=str, default=None, help="Optional second preset ID to breed with")
    ap.add_argument("--mutate", action="store_true", help="Apply seeded genetic mutation")
    ap.add_argument("--duration", type=float, default=24.0)
    ap.add_argument("--seed", type=int, default=20261227)
    ap.add_argument("--out-dir", type=Path, default=ROOT / "renders" / "dag_proofs")
    ap.add_argument("--slug", type=str, default=None)
    ap.add_argument("--stems", action="store_true")
    args = ap.parse_args()

    presets = load_presets_24()
    if args.preset not in presets:
        raise SystemExit(f"Unknown preset '{args.preset}'. Available ({len(presets)}): {', '.join(presets.keys())}")
    recipe = presets[args.preset]
    if args.crossover_with:
        if args.crossover_with not in presets:
            raise SystemExit(f"Unknown crossover preset '{args.crossover_with}'")
        recipe = crossover_presets(recipe, presets[args.crossover_with], seed=args.seed)
    if args.mutate:
        recipe = mutate_preset(recipe, seed=args.seed)

    dag = ComposableAudioDAG.from_dict(recipe)
    report = dag.render_to_files(
        out_dir=args.out_dir,
        slug=args.slug or dag.id,
        duration_s=args.duration,
        seed=args.seed,
        export_mp3=True,
        export_stems=args.stems,
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
