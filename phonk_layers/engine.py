#!/usr/bin/env python3
"""
Unified Multi-Layer Phonk Music Recreation Engine (48 kHz Stereo, Pure NumPy DSP).

Synthesizes 5 independent, sample-aligned stems that sum cleanly into a mastered mix:
  1. 808_sub      - Pitched TR-808 sub-bass with glides, pitch-drop & soft/hard saturation
  2. cowbell_lead - Classic Memphis TR-808 cowbell melody + chord stabs + detune + ping-pong delay
  3. drums        - Punchy Phonk kick, layered snare/clap (+optional bitcrush), triplet hi-hat rolls, perc
  4. vocal_chop   - Formant-filtered rhythmic Memphis vocal chop texture (glottal excitation + F1/F2/F3)
  5. fx_glue      - Dark pad drone, VHS/vinyl crackle & flutter, risers/impacts, dark reverb & bus ducking
"""

from __future__ import annotations

import copy
import json
import math
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

SR = 48000
STEM_NAMES = ("808_sub", "cowbell_lead", "drums", "vocal_chop", "fx_glue")


# ---------------------------------------------------------------------------
# Pure NumPy Audio Primitives (Causal Biquad FFT, Delay, Dark FDN Reverb)
# ---------------------------------------------------------------------------

def midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def biquad_filter(
    signal: np.ndarray,
    filter_type: str,
    freq: float,
    sr: int = SR,
    q: float = 0.707,
    gain_db: float = 0.0,
) -> np.ndarray:
    """Exact causal biquad filter via zero-padded FFT frequency response."""
    n = signal.shape[0]
    if n == 0:
        return signal.copy()
    freq = float(np.clip(freq, 20.0, sr * 0.46))
    q = float(np.clip(q, 0.25, 16.0))
    w0 = 2.0 * math.pi * freq / sr
    cw, sw = math.cos(w0), math.sin(w0)
    alpha = sw / (2.0 * q)

    if filter_type == "lowpass":
        b0, b1, b2 = (1.0 - cw) * 0.5, 1.0 - cw, (1.0 - cw) * 0.5
        a0, a1, a2 = 1.0 + alpha, -2.0 * cw, 1.0 - alpha
    elif filter_type == "highpass":
        b0, b1, b2 = (1.0 + cw) * 0.5, -(1.0 + cw), (1.0 + cw) * 0.5
        a0, a1, a2 = 1.0 + alpha, -2.0 * cw, 1.0 - alpha
    elif filter_type == "bandpass":
        b0, b1, b2 = alpha, 0.0, -alpha
        a0, a1, a2 = 1.0 + alpha, -2.0 * cw, 1.0 - alpha
    elif filter_type == "peaking":
        a_amp = 10.0 ** (gain_db / 40.0)
        b0, b1, b2 = 1.0 + alpha * a_amp, -2.0 * cw, 1.0 - alpha * a_amp
        a0, a1, a2 = 1.0 + alpha / a_amp, -2.0 * cw, 1.0 - alpha / a_amp
    else:
        raise ValueError(f"Unsupported filter_type: {filter_type}")

    pad = min(max(4096, int(sr * 0.16)), 16384)
    n_fft = 1 << int(math.ceil(math.log2(n + pad)))
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)
    z1 = np.exp(-2j * np.pi * freqs / sr)
    z2 = z1 * z1
    h = (b0 + b1 * z1 + b2 * z2) / (a0 + a1 * z1 + a2 * z2)

    if signal.ndim == 1:
        spec = np.fft.rfft(signal.astype(np.float64), n=n_fft)
        return np.fft.irfft(spec * h, n=n_fft)[:n].astype(np.float32)
    spec = np.fft.rfft(signal.astype(np.float64), n=n_fft, axis=0)
    return np.fft.irfft(spec * h[:, None], n=n_fft, axis=0)[:n].astype(np.float32)


def mix_into(buf: np.ndarray, sample: np.ndarray, start_idx: int, gain: float = 1.0, pan: float = 0.0) -> None:
    n_total = buf.shape[0]
    if start_idx >= n_total or start_idx + sample.shape[0] <= 0:
        return
    src0 = max(0, -start_idx)
    dst0 = max(0, start_idx)
    length = min(sample.shape[0] - src0, n_total - dst0)
    if length <= 0:
        return
    seg = sample[src0 : src0 + length]
    if seg.ndim == 1:
        ang = (float(np.clip(pan, -1.0, 1.0)) + 1.0) * (math.pi * 0.25)
        buf[dst0 : dst0 + length, 0] += seg * (gain * math.cos(ang))
        buf[dst0 : dst0 + length, 1] += seg * (gain * math.sin(ang))
    else:
        buf[dst0 : dst0 + length] += seg * gain


def ping_pong_delay(stereo: np.ndarray, delay_s: float, feedback: float = 0.34, wet: float = 0.28, lp_hz: float = 3100.0, sr: int = SR) -> np.ndarray:
    d = max(1, int(round(delay_s * sr)))
    out = stereo.copy()
    tap = stereo.copy()
    g = wet
    for _ in range(4):
        if d >= stereo.shape[0]:
            break
        tap = biquad_filter(tap, "lowpass", lp_hz, sr, q=0.72)[:, ::-1]
        out[d:] += tap[:-d] * g
        tap = np.roll(tap, d, axis=0)
        tap[:d] = 0.0
        g *= feedback
    return out


def dark_reverb(stereo: np.ndarray, decay_s: float = 1.15, lp_hz: float = 2400.0, wet: float = 0.22, sr: int = SR) -> np.ndarray:
    """Fast FFT convolution with a synthesized dark stereo diffuse impulse response."""
    n = stereo.shape[0]
    ir_n = min(int(decay_s * 1.8 * sr), int(2.2 * sr))
    rng = np.random.default_rng(4049)
    t = np.arange(ir_n, dtype=np.float64) / sr
    env = np.exp(-t / max(0.15, decay_s * 0.42)) * np.minimum(1.0, t / 0.018)
    ir = rng.standard_normal((ir_n, 2)).astype(np.float32) * env[:, None].astype(np.float32)
    ir = biquad_filter(ir, "lowpass", lp_hz, sr, q=0.7)
    ir = biquad_filter(ir, "highpass", 140.0, sr, q=0.7)
    ir /= (np.sqrt(np.mean(ir ** 2)) * 22.0 + 1e-6)

    n_fft = 1 << int(math.ceil(math.log2(n + ir_n)))
    spec_s = np.fft.rfft(stereo.astype(np.float64), n=n_fft, axis=0)
    spec_ir = np.fft.rfft(ir.astype(np.float64), n=n_fft, axis=0)
    rev = np.fft.irfft(spec_s * spec_ir, n=n_fft, axis=0)[:n].astype(np.float32)
    return rev * wet


def tape_flutter(stereo: np.ndarray, depth_ms: float = 1.4, rate_hz: float = 0.55, sr: int = SR) -> np.ndarray:
    """Subtle analog cassette wow & flutter via fractional-delay linear interpolation."""
    if depth_ms <= 0.02:
        return stereo
    n = stereo.shape[0]
    t = np.arange(n, dtype=np.float64) / sr
    mod_samp = (depth_ms * 1e-3 * sr) * (
        0.65 * np.sin(2.0 * math.pi * rate_hz * t)
        + 0.35 * np.sin(2.0 * math.pi * (rate_hz * 3.71) * t + 1.1)
    )
    idx = np.clip(np.arange(n, dtype=np.float64) - mod_samp, 0.0, n - 1.001)
    i0 = idx.astype(np.int64)
    frac = (idx - i0)[:, None]
    return ((1.0 - frac) * stereo[i0] + frac * stereo[i0 + 1]).astype(np.float32)


def compute_sidechain_env(kick_times: List[float], total_samples: int, sr: int, depth: float, release_s: float) -> np.ndarray:
    duck = np.zeros(total_samples, dtype=np.float32)
    rel_n = max(64, int(release_s * 4.5 * sr))
    t_rel = np.arange(rel_n, dtype=np.float32) / sr
    curve = np.exp(-t_rel / max(0.02, release_s))
    att_n = max(1, int(0.0025 * sr))
    curve[:att_n] *= np.linspace(0.2, 1.0, att_n, dtype=np.float32)
    for kt in kick_times:
        i0 = int(round(kt * sr))
        if i0 >= total_samples:
            continue
        length = min(rel_n, total_samples - i0)
        duck[i0 : i0 + length] = np.maximum(duck[i0 : i0 + length], curve[:length])
    return (1.0 - np.clip(depth, 0.0, 0.92) * duck).astype(np.float32)


# ---------------------------------------------------------------------------
# Stem 1: 808 Sub-Bass (Pitched Glide + Soft/Hard Asymmetric Saturation)
# ---------------------------------------------------------------------------

def render_stem_808(notes: List[Tuple[float, float, float, float, Optional[float]]], total_samples: int, cfg: Dict[str, Any], sr: int = SR) -> np.ndarray:
    mono = np.zeros(total_samples, dtype=np.float64)
    drive = float(cfg.get("bass_drive", 3.6))
    hard_clip = float(cfg.get("bass_hard_clip", 0.25))
    lp_hz = float(cfg.get("bass_lp", 740.0))
    glide_ms = float(cfg.get("bass_glide_ms", 42.0))

    for start_s, end_s, midi_note, vel, glide_from in notes:
        i0 = max(0, int(round(start_s * sr)))
        i1 = min(total_samples, int(round((end_s + 0.032) * sr)))
        if i1 <= i0:
            continue
        n = i1 - i0
        t = np.arange(n, dtype=np.float64) / sr
        f_target = midi_to_hz(midi_note)
        if glide_from is not None:
            f_start = midi_to_hz(glide_from)
            f_t = f_target + (f_start - f_target) * np.exp(-t / max(0.012, glide_ms * 1e-3))
        else:
            f_t = f_target * (1.0 + 1.32 * np.exp(-t / 0.021))
        phase = 2.0 * math.pi * np.cumsum(f_t) / sr
        sub = np.sin(phase)

        att = np.minimum(1.0, t / 0.0035)
        note_len = max(0.05, end_s - start_s)
        sus = np.exp(-t / max(0.55, note_len * 1.65))
        rel = np.ones_like(t)
        r0 = int(note_len * sr)
        if r0 < n:
            rel[r0:] = np.exp(-(np.arange(n - r0, dtype=np.float64) / sr) / 0.014)
        env = att * sus * rel * vel

        # Soft asymmetric tube overdrive + controllable hard clip grit
        asym = sub + 0.18 * (sub ** 2) - 0.09
        soft = np.tanh(drive * asym) / math.tanh(max(0.5, drive))
        hard = np.clip(asym * (drive * 0.72), -1.0, 1.0)
        sat_sig = (1.0 - hard_clip) * soft + hard_clip * hard
        mono[i0:i1] += (0.45 * sub + 0.65 * sat_sig) * env

    mono32 = mono.astype(np.float32)
    clean_sub = biquad_filter(mono32, "lowpass", 98.0, sr, q=0.707)
    fuzz = biquad_filter(mono32, "lowpass", lp_hz, sr, q=0.88)
    fuzz = biquad_filter(fuzz, "highpass", 30.0, sr, q=0.707)
    out = np.tanh((clean_sub * 0.62 + fuzz * 0.70) * 1.28) / math.tanh(1.28)
    return np.stack([out, out], axis=1).astype(np.float32)


# ---------------------------------------------------------------------------
# Stem 2: Classic Memphis 808 Cowbell Melody + Chords + Detune
# ---------------------------------------------------------------------------

def synth_cowbell_voice(midi_note: float, dur_s: float, vel: float, detune_ratio: float, detune_cents: float, brightness: float, grit: float, sr: int = SR) -> np.ndarray:
    total_s = max(0.14, dur_s + 0.14)
    n = int(total_s * sr)
    t = np.arange(n, dtype=np.float64) / sr
    f1 = midi_to_hz(midi_note) * (2.0 ** (detune_cents / 1200.0))
    f2 = f1 * detune_ratio
    sq1 = np.tanh(7.8 * np.sin(2.0 * math.pi * f1 * t))
    sq2 = np.tanh(7.8 * np.sin(2.0 * math.pi * f2 * t + 0.42))
    raw = 0.56 * sq1 + 0.44 * sq2

    att = np.minimum(1.0, t / 0.0011)
    snap = np.exp(-t / 0.016)
    body = np.exp(-t / max(0.08, dur_s * 0.72))
    gate = np.ones_like(t)
    g0 = int(dur_s * sr)
    if g0 < n:
        gate[g0:] = np.exp(-(np.arange(n - g0, dtype=np.float64) / sr) / 0.042)
    shaped = (raw * att * (0.50 * snap + 0.70 * body) * gate).astype(np.float32)

    bp_hz = float(np.clip(f1 * 1.25 * brightness, 350.0, 4800.0))
    body_f = biquad_filter(shaped, "bandpass", bp_hz, sr, q=2.45)
    bite_f = biquad_filter(shaped, "highpass", bp_hz * 1.72, sr, q=0.92)
    comb = body_f * 1.85 + bite_f * 0.35
    driven = np.tanh(comb * grit) / math.tanh(max(0.5, grit))
    return (driven * vel * 0.78).astype(np.float32)


# ---------------------------------------------------------------------------
# Stem 3: Drums (Kick, Layered Snare/Clap, Triplet Hi-Hat Rolls, Perc)
# ---------------------------------------------------------------------------

def synth_kick(cfg: Dict[str, Any], rng: np.random.Generator, sr: int = SR) -> np.ndarray:
    decay_s = float(cfg.get("kick_decay", 0.135))
    drive = float(cfg.get("kick_drive", 2.6))
    dur_s = max(0.22, decay_s * 2.2)
    n = int(dur_s * sr)
    t = np.arange(n, dtype=np.float64) / sr
    f_t = 42.0 + 126.0 * np.exp(-t / 0.022)
    ph = 2.0 * math.pi * np.cumsum(f_t) / sr
    body = np.sin(ph) * np.minimum(1.0, t / 0.0008) * np.exp(-t / decay_s) * np.clip((dur_s - t) / 0.015, 0.0, 1.0)
    noise = rng.standard_normal(n).astype(np.float32)
    click = biquad_filter(noise, "bandpass", 2200.0, sr, q=1.4) * np.exp(-t / 0.0036) * 0.36
    click += np.sin(2.0 * math.pi * 1120.0 * t) * np.exp(-t / 0.0042) * 0.16
    driven = np.tanh((body + click) * drive) / math.tanh(max(0.5, drive))
    return (biquad_filter(driven.astype(np.float32), "highpass", 28.0, sr, q=0.7) * 0.96).astype(np.float32)


def synth_snare(cfg: Dict[str, Any], rng: np.random.Generator, sr: int = SR) -> np.ndarray:
    tone_hz = float(cfg.get("snare_tone_hz", 215.0))
    decay_s = float(cfg.get("snare_decay", 0.145))
    crunch = float(cfg.get("snare_crunch", 2.15))
    lofi_bits = cfg.get("snare_lofi_bits")
    dur_s = max(0.26, decay_s * 2.5)
    n = int(dur_s * sr)
    t = np.arange(n, dtype=np.float64) / sr
    f_t = tone_hz * 0.68 + tone_hz * 0.55 * np.exp(-t / 0.018)
    body = np.sin(2.0 * math.pi * np.cumsum(f_t) / sr) * np.exp(-t / 0.05)
    noise = rng.standard_normal(n).astype(np.float32)
    wires = biquad_filter(noise, "bandpass", 2500.0, sr, q=0.76) * np.exp(-t / decay_s)
    air = biquad_filter(noise, "highpass", 4400.0, sr, q=0.8) * np.exp(-t / (decay_s * 0.72))
    clap_env = np.zeros_like(t)
    for off_ms, amp in [(0.0, 0.72), (9.5, 0.85), (19.0, 1.0)]:
        dt = t - off_ms * 1e-3
        m = dt >= 0.0
        clap_env[m] += amp * np.exp(-dt[m] / 0.013)
    clap = biquad_filter(noise, "bandpass", 1600.0, sr, q=1.15) * clap_env
    mixed = body * 0.62 + wires * 0.85 + air * 0.36 + clap * 0.55
    driven = np.tanh(mixed * crunch) / math.tanh(max(0.5, crunch))
    if lofi_bits is not None and int(lofi_bits) > 2:
        lv = float(2 ** (int(lofi_bits) - 1))
        driven = np.round(driven * lv) / lv
    return (driven * np.clip((dur_s - t) / 0.012, 0.0, 1.0) * 0.88).astype(np.float32)


def synth_hihat(open_hat: bool, rng: np.random.Generator, sr: int = SR) -> np.ndarray:
    dur_s = 0.27 if open_hat else 0.068
    decay_s = 0.14 if open_hat else 0.024
    n = int(dur_s * sr)
    t = np.arange(n, dtype=np.float64) / sr
    metal = np.zeros(n, dtype=np.float64)
    for idx, f in enumerate((861.0, 1277.0, 1550.0, 2192.0, 2268.0, 3360.0)):
        metal += np.sign(np.sin(2.0 * math.pi * f * t + idx * 0.7))
    raw = (metal / 6.0 * 0.55 + rng.standard_normal(n) * 0.45).astype(np.float32)
    hp = biquad_filter(raw, "highpass", 6800.0, sr, q=0.85)
    bp = biquad_filter(raw, "bandpass", 10200.0, sr, q=1.1)
    env = np.minimum(1.0, t / 0.0005) * np.exp(-t / decay_s) * np.clip((dur_s - t) / 0.008, 0.0, 1.0)
    return ((hp * 0.65 + bp * 0.55) * env * 0.68).astype(np.float32)


def synth_perc_rim(pitch_hz: float = 520.0, sr: int = SR) -> np.ndarray:
    dur_s = 0.092
    n = int(dur_s * sr)
    t = np.arange(n, dtype=np.float64) / sr
    f_t = pitch_hz * 0.55 + pitch_hz * 0.85 * np.exp(-t / 0.010)
    ph = 2.0 * math.pi * np.cumsum(f_t) / sr
    sig = np.tanh((np.sin(ph) + 0.45 * np.sin(2.73 * ph)) * np.exp(-t / 0.024) * 2.2)
    return (sig * 0.72).astype(np.float32)


# ---------------------------------------------------------------------------
# Stem 4: Formant-Filtered Rhythmic Memphis Vocal Chop Texture
# ---------------------------------------------------------------------------

VOWEL_FORMANTS = {
    "ah": (710.0, 1180.0, 2550.0),
    "uh": (560.0, 1080.0, 2380.0),
    "eh": (530.0, 1780.0, 2490.0),
    "oh": (450.0, 860.0, 2420.0),
    "oo": (340.0, 790.0, 2260.0),
}


def synth_vocal_chop_syllable(
    f0_hz: float,
    dur_s: float,
    vowel: str,
    formant_shift: float,
    grit: float,
    rng: np.random.Generator,
    sr: int = SR,
) -> np.ndarray:
    """Procedural Memphis screwed vocal chop via rich glottal source + 3 parallel formant filters."""
    n = max(256, int(round(dur_s * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    # Slight downward pitch bend + subtle vocal vibrato (authentic chopped-and-screwed feel)
    f_inst = f0_hz * (1.0 + 0.055 * np.exp(-t / 0.045) - 0.04 * (t / max(0.08, dur_s))) * (1.0 + 0.008 * np.sin(2.0 * math.pi * 5.6 * t))
    ph = 2.0 * math.pi * np.cumsum(f_inst) / sr

    # Band-limited glottal pulse train (rich saw/Rosenberg harmonic rolloff up to 14 harmonics)
    glottal = np.zeros(n, dtype=np.float64)
    for h in range(1, 15):
        amp = 1.0 / (h ** 0.88)
        glottal += amp * np.sin(h * ph + 0.15 * h)
    # Consonant breath onset ("ch" / "h" burst)
    breath = biquad_filter(rng.standard_normal(n).astype(np.float32), "bandpass", 2800.0, sr, q=1.2)
    src = (glottal * 0.24 + breath * (0.28 * np.exp(-t / 0.022) + 0.05)).astype(np.float32)

    f1, f2, f3 = VOWEL_FORMANTS.get(vowel, VOWEL_FORMANTS["uh"])
    s = float(np.clip(formant_shift, 0.72, 1.35))
    v1 = biquad_filter(src, "bandpass", f1 * s, sr, q=5.8) * 1.35
    v2 = biquad_filter(src, "bandpass", f2 * s, sr, q=7.2) * 0.95
    v3 = biquad_filter(src, "bandpass", f3 * s, sr, q=8.5) * 0.42
    vox = v1 + v2 + v3

    # Lo-fi Memphis cassette/telephone band-limiting + peak normalization + warm overdrive
    vox = biquad_filter(vox, "highpass", 310.0, sr, q=0.8)
    vox = biquad_filter(vox, "lowpass", 2950.0, sr, q=0.9)
    vox = vox / (float(np.max(np.abs(vox))) + 1e-6)
    vox = np.tanh(vox * grit) / math.tanh(max(0.5, grit))

    # Tight rhythmic sampler chop envelope
    att = np.minimum(1.0, t / 0.009)
    rel = np.clip((dur_s - t) / 0.018, 0.0, 1.0)
    return (vox * att * rel * 0.88).astype(np.float32)


# ---------------------------------------------------------------------------
# Stem 5: FX & Glue (Dark Pad Drone, VHS/Vinyl Texture, Risers/Impacts)
# ---------------------------------------------------------------------------

def render_dark_drone(total_samples: int, root_midi: float, bpm: float, lp_hz: float, level: float, sr: int = SR) -> np.ndarray:
    t = np.arange(total_samples, dtype=np.float64) / sr
    chord = [root_midi - 12, root_midi, root_midi + 3, root_midi + 7]
    left = np.zeros(total_samples, dtype=np.float64)
    right = np.zeros(total_samples, dtype=np.float64)
    for idx, m in enumerate(chord):
        f = midi_to_hz(m)
        det = 1.0 + (0.0046 if idx % 2 == 0 else -0.0046)
        vl = sum((1.0 / (h ** 1.15)) * np.sin(2.0 * math.pi * f * h * t + idx * 0.9) for h in range(1, 5))
        vr = sum((1.0 / (h ** 1.15)) * np.sin(2.0 * math.pi * f * det * h * t + idx * 1.7 + 0.5) for h in range(1, 5))
        w = 0.34 if idx == 0 else 0.24
        left += vl * w
        right += vr * w
    lfo = 0.78 + 0.22 * np.sin(2.0 * math.pi * (bpm / 480.0) * t)
    st = np.stack([left * lfo, right * lfo], axis=1).astype(np.float32)
    st = biquad_filter(biquad_filter(st, "lowpass", lp_hz, sr, q=1.05), "highpass", 65.0, sr, q=0.7)
    return (st / (float(np.max(np.abs(st))) + 1e-6) * level).astype(np.float32)


def render_vhs_texture(total_samples: int, level: float, crackle: float, rng: np.random.Generator, sr: int = SR) -> np.ndarray:
    hiss = biquad_filter(rng.standard_normal((total_samples, 2)).astype(np.float32), "bandpass", 3300.0, sr, q=0.55) * level
    n_pops = max(4, int(total_samples * crackle))
    pos = rng.integers(0, max(1, total_samples - 16), size=n_pops)
    amps = rng.uniform(0.4, 1.5, size=n_pops) * rng.choice([-1.0, 1.0], size=n_pops)
    ch = rng.integers(0, 2, size=n_pops)
    spike = np.array([1.0, -0.5, 0.25, -0.1], dtype=np.float32)
    for p, a, c in zip(pos, amps, ch):
        hiss[p : p + 4, c] += a * level * 4.5 * spike
    return hiss


def render_risers_and_impacts(total_samples: int, drop_times: List[float], beat_s: float, rng: np.random.Generator, sr: int = SR) -> np.ndarray:
    fx = np.zeros((total_samples, 2), dtype=np.float32)
    for idx, drop_s in enumerate(drop_times):
        r_len = beat_s * (3.6 if idx == 0 else 1.75)
        r0 = int(max(0.0, drop_s - beat_s * (4.0 if idx == 0 else 2.0)) * sr)
        rn = int(r_len * sr)
        if rn > 64 and r0 + rn < total_samples:
            t = np.arange(rn, dtype=np.float64) / sr
            u = t / max(1e-6, r_len)
            noise = rng.standard_normal((rn, 2)).astype(np.float32)
            sweep = (
                biquad_filter(noise, "bandpass", 600.0, sr, q=1.7) * np.clip(1.0 - 2.0 * u, 0.0, 1.0)[:, None]
                + biquad_filter(noise, "bandpass", 1900.0, sr, q=1.7) * np.clip(1.0 - np.abs(2.0 * u - 1.0), 0.0, 1.0)[:, None]
                + biquad_filter(noise, "highpass", 4200.0, sr, q=1.2) * np.clip(2.0 * u - 1.0, 0.0, 1.0)[:, None]
            ) * (u[:, None] ** 1.6)
            f_sw = 115.0 * (2.0 ** (2.5 * (u ** 1.45)))
            pl = 2.0 * math.pi * np.cumsum(f_sw) / sr
            pr = 2.0 * math.pi * np.cumsum(f_sw * 1.008) / sr
            siren = np.stack([np.tanh(2.4 * np.sin(pl)), np.tanh(2.4 * np.sin(pr))], axis=1) * (u[:, None] ** 2.0) * 0.20
            cut = np.clip((1.0 - u) / 0.03, 0.0, 1.0)[:, None]
            fx[r0 : r0 + rn] += ((sweep * 0.48 + siren) * cut).astype(np.float32)

        d0 = int(drop_s * sr)
        imp_n = int(1.25 * sr)
        if d0 < total_samples:
            ti = np.arange(imp_n, dtype=np.float64) / sr
            fb = 30.0 + 95.0 * np.exp(-ti / 0.14)
            boom = np.tanh(2.2 * np.sin(2.0 * math.pi * np.cumsum(fb) / sr)) * np.exp(-ti / 0.40) * np.minimum(1.0, ti / 0.002)
            crash = biquad_filter(rng.standard_normal((imp_n, 2)).astype(np.float32), "highpass", 2800.0, sr, q=0.7) * np.exp(-ti / 0.52)[:, None]
            mix_into(fx, np.stack([boom, boom], axis=1).astype(np.float32) * 0.54 + crash * 0.30, d0, gain=0.95 if idx == 0 else 0.8)
    return fx


# ---------------------------------------------------------------------------
# 3 Contrasting 30-Second Phonk Presets
# ---------------------------------------------------------------------------

PRESETS: Dict[str, Dict[str, Any]] = {
    "drift_tokyo": {
        "name": "Drift Tokyo Midnight",
        "style": "DRIFT PHONK • 144 BPM • F PHRYGIAN",
        "bpm": 144.0,
        "duration_s": 30.0,
        "root_midi": 53,
        "swing": 0.02,
        "drop_bars": [2, 10],
        # 808 Sub
        "bass_drive": 3.9,
        "bass_hard_clip": 0.28,
        "bass_lp": 780.0,
        "bass_glide_ms": 38.0,
        "bass_pattern": [
            (0, 3.0, 29, 1.00, None),
            (3, 3.0, 29, 0.92, None),
            (6, 4.0, 30, 0.98, 29),
            (10, 2.0, 32, 0.94, None),
            (12, 4.0, 29, 1.00, 36),
        ],
        # Cowbell
        "cowbell_ratio": 1.4815,
        "cowbell_detune_cents": 12.0,
        "cowbell_brightness": 1.12,
        "cowbell_grit": 2.15,
        "cowbell_chord_mix": 0.34,
        "cowbell_delay_wet": 0.26,
        "cowbell_riff_a": [
            (0, 77, 1.4, 1.00), (2, 77, 1.0, 0.88), (3, 78, 1.0, 0.96),
            (4, 77, 1.4, 1.00), (6, 75, 1.0, 0.88), (7, 72, 1.0, 0.92),
            (8, 77, 1.4, 1.00), (10, 80, 1.0, 0.96), (11, 78, 1.0, 0.90),
            (12, 77, 1.4, 1.00), (14, 75, 1.0, 0.90), (15, 73, 1.0, 0.88),
        ],
        "cowbell_riff_b": [
            (0, 84, 1.2, 1.00), (1.5, 84, 0.8, 0.84), (3, 82, 1.2, 0.95),
            (4, 80, 1.2, 0.98), (6, 78, 1.2, 0.92), (7, 77, 1.0, 0.96),
            (8, 84, 1.0, 1.00), (10, 82, 1.0, 0.94), (11, 80, 1.0, 0.92),
            (12, 78, 1.0, 0.96), (13, 77, 1.0, 0.92), (14, 75, 1.5, 0.95),
        ],
        # Drums
        "kick_steps": [0, 3, 6, 10, 12],
        "snare_steps": [4, 12],
        "perc_steps": [14],
        "triplet_hat_rolls": [(6, 6), (14, 6)],
        "kick_decay": 0.13,
        "kick_drive": 2.7,
        "snare_tone_hz": 225.0,
        "snare_decay": 0.135,
        "snare_crunch": 2.2,
        "snare_lofi_bits": None,
        # Vocal chop
        "vocal_base_hz": 138.0,
        "vocal_formant_shift": 0.92,
        "vocal_grit": 2.1,
        "vocal_pattern": [
            (0, 1.5, "uh", 0), (2, 1.0, "ah", 0), (6, 1.2, "eh", 3),
            (8, 1.5, "uh", 0), (11, 1.0, "oh", 1), (14, 1.4, "ah", -2),
        ],
        # FX & Glue
        "drone_lp": 660.0,
        "drone_level": 0.20,
        "vhs_level": 0.022,
        "vhs_crackle": 0.00018,
        "flutter_ms": 0.9,
        "reverb_wet": 0.20,
        "sidechain_depth": 0.72,
        "sidechain_release": 0.105,
        "stem_gains": {
            "808_sub": 0.94,
            "cowbell_lead": 0.88,
            "drums": 1.00,
            "vocal_chop": 0.62,
            "fx_glue": 0.72,
        },
    },
    "memphis_dark": {
        "name": "Memphis VHS Underground",
        "style": "MEMPHIS DARK PHONK • 124 BPM • C PHRYGIAN",
        "bpm": 124.0,
        "duration_s": 30.0,
        "root_midi": 48,
        "swing": 0.15,
        "drop_bars": [2, 8],
        "bass_drive": 3.4,
        "bass_hard_clip": 0.18,
        "bass_lp": 520.0,
        "bass_glide_ms": 58.0,
        "bass_pattern": [
            (0, 5.0, 24, 1.00, None),
            (5, 2.0, 24, 0.90, None),
            (7, 3.0, 27, 0.96, 24),
            (10, 4.0, 25, 0.98, None),
            (14, 2.0, 31, 0.92, 25),
        ],
        "cowbell_ratio": 1.472,
        "cowbell_detune_cents": 19.0,
        "cowbell_brightness": 0.82,
        "cowbell_grit": 2.45,
        "cowbell_chord_mix": 0.56,
        "cowbell_delay_wet": 0.34,
        "cowbell_riff_a": [
            (0, 72, 2.0, 1.00), (3, 75, 1.5, 0.90), (6, 73, 1.5, 0.96),
            (8, 72, 1.5, 0.92), (10, 70, 1.5, 0.88), (12, 67, 2.0, 0.96),
            (14, 70, 1.5, 0.85),
        ],
        "cowbell_riff_b": [
            (0, 79, 1.5, 0.98), (2, 75, 1.5, 0.90), (4, 73, 2.0, 0.96),
            (7, 72, 1.5, 0.92), (10, 75, 1.5, 0.95), (12, 73, 1.5, 0.92),
            (14, 72, 2.0, 1.00),
        ],
        "kick_steps": [0, 5, 7, 10, 14],
        "snare_steps": [4, 12],
        "perc_steps": [6, 15],
        "triplet_hat_rolls": [(5, 6), (13, 6)],
        "kick_decay": 0.155,
        "kick_drive": 2.35,
        "snare_tone_hz": 192.0,
        "snare_decay": 0.165,
        "snare_crunch": 2.45,
        "snare_lofi_bits": 8,
        "vocal_base_hz": 112.0,
        "vocal_formant_shift": 0.82,
        "vocal_grit": 2.65,
        "vocal_pattern": [
            (0, 2.0, "oo", 0), (3, 1.5, "uh", 0), (5, 1.5, "oh", 1),
            (8, 2.0, "uh", 0), (10, 1.5, "ah", 3), (13, 2.0, "oo", -2),
        ],
        "drone_lp": 450.0,
        "drone_level": 0.28,
        "vhs_level": 0.048,
        "vhs_crackle": 0.00052,
        "flutter_ms": 2.2,
        "reverb_wet": 0.30,
        "sidechain_depth": 0.65,
        "sidechain_release": 0.125,
        "stem_gains": {
            "808_sub": 0.90,
            "cowbell_lead": 0.78,
            "drums": 0.95,
            "vocal_chop": 0.88,
            "fx_glue": 0.92,
        },
    },
    "brazilian_funk_hybrid": {
        "name": "Brazilian Phonk Hybrid",
        "style": "BRAZILIAN FUNK × PHONK • 132 BPM • D PHRYGIAN",
        "bpm": 132.0,
        "duration_s": 30.0,
        "root_midi": 50,
        "swing": 0.045,
        "drop_bars": [2, 9],
        "bass_drive": 4.6,
        "bass_hard_clip": 0.44,
        "bass_lp": 960.0,
        "bass_glide_ms": 28.0,
        "bass_pattern": [
            (0, 3.0, 26, 1.00, None),
            (3, 3.0, 26, 0.96, 38),
            (6, 2.0, 27, 0.96, None),
            (8, 3.0, 26, 1.00, None),
            (11, 3.0, 29, 0.98, 26),
            (14, 2.0, 27, 0.95, 31),
        ],
        "cowbell_ratio": 1.495,
        "cowbell_detune_cents": 8.0,
        "cowbell_brightness": 1.24,
        "cowbell_grit": 2.55,
        "cowbell_chord_mix": 0.25,
        "cowbell_delay_wet": 0.24,
        "cowbell_riff_a": [
            (0, 74, 1.4, 1.00), (3, 74, 1.2, 0.96), (6, 75, 1.2, 0.98),
            (8, 74, 1.0, 0.92), (10, 77, 1.5, 1.00), (12, 75, 1.2, 0.96),
            (14, 74, 1.0, 0.90), (15, 72, 1.0, 0.94),
        ],
        "cowbell_riff_b": [
            (0, 81, 1.2, 1.00), (3, 79, 1.2, 0.95), (6, 77, 1.2, 0.96),
            (8, 75, 1.0, 0.94), (9, 75, 1.0, 0.88), (11, 74, 1.5, 1.00),
            (13, 75, 1.0, 0.94), (14, 77, 1.5, 0.98),
        ],
        "kick_steps": [0, 3, 6, 8, 11, 14],
        "snare_steps": [4, 12],
        "perc_steps": [2, 6, 10, 14, 15],
        "triplet_hat_rolls": [(10, 6), (15, 3)],
        "kick_decay": 0.12,
        "kick_drive": 3.0,
        "snare_tone_hz": 248.0,
        "snare_decay": 0.125,
        "snare_crunch": 2.3,
        "snare_lofi_bits": 10,
        "vocal_base_hz": 164.0,
        "vocal_formant_shift": 1.08,
        "vocal_grit": 2.35,
        "vocal_pattern": [
            (0, 1.2, "ah", 0), (3, 1.0, "eh", 3), (6, 1.0, "ah", 1),
            (8, 1.2, "oh", 0), (11, 1.2, "ah", 5), (14, 1.0, "eh", 1),
        ],
        "drone_lp": 740.0,
        "drone_level": 0.17,
        "vhs_level": 0.016,
        "vhs_crackle": 0.00010,
        "flutter_ms": 0.55,
        "reverb_wet": 0.18,
        "sidechain_depth": 0.78,
        "sidechain_release": 0.095,
        "stem_gains": {
            "808_sub": 1.00,
            "cowbell_lead": 0.92,
            "drums": 1.02,
            "vocal_chop": 0.76,
            "fx_glue": 0.66,
        },
    },
}


# ---------------------------------------------------------------------------
# Full 5-Stem Renderer
# ---------------------------------------------------------------------------

def _step_time(bar: int, step: float, beat_s: float, swing: float) -> float:
    step_s = beat_s * 0.25
    base = (bar * 16.0 + step) * step_s
    if 0.85 <= (step % 2.0) <= 1.15:
        base += swing * step_s
    return base


def synthesize_multilayer(
    config: Dict[str, Any],
    duration_override: Optional[float] = None,
    seed: int = 1337,
    sr: int = SR,
) -> Dict[str, Any]:
    """
    Synthesize all 5 independent stereo stems + mastered stereo mix.
    Returns dict with keys: 'stems' (dict of 5 float32 arrays (N,2)), 'master' (N,2), 'meta'.
    """
    cfg = copy.deepcopy(config)
    bpm = float(cfg["bpm"])
    duration_s = float(duration_override if duration_override is not None else cfg.get("duration_s", 30.0))
    total_samples = int(round(duration_s * sr))
    beat_s = 60.0 / bpm
    step_s = beat_s * 0.25
    bar_s = beat_s * 4.0
    total_bars = int(math.ceil(duration_s / bar_s))
    swing = float(cfg.get("swing", 0.02))
    drop_bars = list(cfg.get("drop_bars", [2, 8]))
    rng = np.random.default_rng(seed)

    kick_snd = synth_kick(cfg, rng, sr)
    snare_snd = synth_snare(cfg, rng, sr)
    hat_closed = synth_hihat(False, rng, sr)
    hat_open = synth_hihat(True, rng, sr)
    perc_rim = synth_perc_rim(540.0, sr)

    stem_drums = np.zeros((total_samples, 2), dtype=np.float32)
    stem_cowbell = np.zeros((total_samples, 2), dtype=np.float32)
    stem_vocal = np.zeros((total_samples, 2), dtype=np.float32)

    bass_notes: List[Tuple[float, float, float, float, Optional[float]]] = []
    kick_times: List[float] = []
    drop_times = [b * bar_s for b in drop_bars if b * bar_s < duration_s - 1.5]

    for bar in range(total_bars):
        d1 = drop_bars[0]
        d2 = drop_bars[1] if len(drop_bars) > 1 else max(d1 + 4, total_bars - 2)
        if bar < d1 - 1:
            sec = "intro"
        elif bar == d1 - 1:
            sec = "build"
        elif bar == d1 or bar == d2:
            sec = "drop"
        elif bar >= total_bars - 1 and total_bars >= 8:
            sec = "outro"
        elif bar >= d2:
            sec = "climax"
        else:
            sec = "groove"

        # 1. Drums (Kick, Snare/Clap, 16th/Triplet Hi-Hat Rolls, Perc)
        if sec not in ("intro", "outro"):
            for ks in cfg["kick_steps"]:
                if sec == "build" and ks >= 12:
                    continue
                t_k = _step_time(bar, ks, beat_s, swing)
                if t_k < duration_s:
                    kick_times.append(t_k)
                    mix_into(stem_drums, kick_snd, int(round(t_k * sr)), gain=0.96 if ks == 0 else 0.86)
            for ss in cfg["snare_steps"]:
                if sec == "build" and ss > 12:
                    continue
                t_s = _step_time(bar, ss, beat_s, swing)
                if t_s < duration_s:
                    mix_into(stem_drums, snare_snd, int(round(t_s * sr)), gain=0.84, pan=0.05)
            # Triplet hi-hat rolls & 8th-note groove
            roll_map = dict(cfg.get("triplet_hat_rolls", []))
            for step in range(16):
                if sec == "build" and step >= 14:
                    continue
                if step in roll_map:
                    n_sub = int(roll_map[step])  # e.g. 6 = sextuplet/triplet roll over 2 steps!
                    span_steps = 2.0 if n_sub >= 5 else 1.0
                    for r in range(n_sub):
                        tr = _step_time(bar, step + r * (span_steps / n_sub), beat_s, 0.0)
                        if tr < duration_s:
                            vel = 0.34 + 0.34 * (r / max(1, n_sub - 1))
                            mix_into(stem_drums, hat_closed, int(round(tr * sr)), gain=vel, pan=0.28 * math.sin(r * 1.4))
                elif step % 2 == 0:
                    th = _step_time(bar, step, beat_s, swing)
                    if th < duration_s:
                        is_open = (step in (6, 14)) and sec in ("drop", "climax")
                        mix_into(stem_drums, hat_open if is_open else hat_closed, int(round(th * sr)), gain=0.40 if is_open else 0.32, pan=-0.16 if step % 4 == 0 else 0.16)
            for ps in cfg.get("perc_steps", []):
                tp = _step_time(bar, ps, beat_s, swing)
                if tp < duration_s:
                    mix_into(stem_drums, perc_rim, int(round(tp * sr)), gain=0.48, pan=-0.24 if ps % 2 else 0.24)
        elif sec == "intro":
            # Filtered sparse intro hi-hat pulse
            for step in (0, 4, 8, 12):
                th = _step_time(bar, step, beat_s, swing)
                if th < duration_s:
                    mix_into(stem_drums, hat_closed, int(round(th * sr)), gain=0.26, pan=0.1)

        # 2. 808 Sub-Bass schedule
        if sec in ("drop", "groove", "climax"):
            for st_s, dur_st, midi_n, vel, glide_from in cfg["bass_pattern"]:
                t0 = _step_time(bar, st_s, beat_s, swing)
                t1 = t0 + dur_st * step_s
                if t0 < duration_s:
                    octave_bump = 12 if (sec == "climax" and bar % 2 == 1 and st_s >= 12) else 0
                    bass_notes.append((t0, min(duration_s, t1), midi_n + octave_bump, vel, glide_from))

        # 3. Cowbell Lead + Chords + Detune
        riff = cfg["cowbell_riff_b"] if (sec == "climax" or (bar % 4 == 3)) else cfg["cowbell_riff_a"]
        chord_mix = float(cfg.get("cowbell_chord_mix", 0.35))
        det_ratio = float(cfg.get("cowbell_ratio", 1.4815))
        det_cents = float(cfg.get("cowbell_detune_cents", 12.0))
        bright = float(cfg.get("cowbell_brightness", 1.08))
        grit = float(cfg.get("cowbell_grit", 2.1))
        for idx_n, (st_n, midi_n, dur_st, vel) in enumerate(riff):
            if sec == "intro" and idx_n % 2 == 1:
                continue
            t_n = _step_time(bar, st_n, beat_s, swing)
            if t_n >= duration_s:
                continue
            d_s = max(0.08, dur_st * step_s)
            v_scale = 0.65 if sec in ("intro", "outro") else 1.0
            cb_l = synth_cowbell_voice(midi_n, d_s, vel * v_scale, det_ratio, -det_cents * 0.5, bright, grit, sr)
            cb_r = synth_cowbell_voice(midi_n, d_s, vel * v_scale, det_ratio, +det_cents * 0.5, bright, grit, sr)
            idx0 = int(round(t_n * sr))
            mix_into(stem_cowbell, cb_l, idx0, gain=0.58, pan=-0.22)
            mix_into(stem_cowbell, cb_r, idx0, gain=0.58, pan=+0.22)
            # Dark minor 3rd / 5th chord stab layer on strong beats
            if chord_mix > 0.05 and idx_n % 3 == 0 and sec in ("drop", "groove", "climax"):
                for semi, pan_c in [(-5, -0.45), (-9, 0.45)]:
                    ch_v = synth_cowbell_voice(midi_n + semi, d_s * 1.15, vel * chord_mix, det_ratio, det_cents * 0.7, bright * 0.88, grit * 0.9, sr)
                    mix_into(stem_cowbell, ch_v, idx0, gain=0.55, pan=pan_c)

        # 4. Vocal Chop Rhythmic Texture
        if sec in ("build", "drop", "groove", "climax"):
            base_hz = float(cfg.get("vocal_base_hz", 132.0))
            f_shift = float(cfg.get("vocal_formant_shift", 0.92))
            v_grit = float(cfg.get("vocal_grit", 2.2))
            for v_idx, (st_v, dur_st, vowel, semi_off) in enumerate(cfg["vocal_pattern"]):
                if sec == "build" and v_idx % 2 == 1:
                    continue
                t_v = _step_time(bar, st_v, beat_s, swing)
                if t_v >= duration_s:
                    continue
                f0 = base_hz * (2.0 ** (semi_off / 12.0))
                syl = synth_vocal_chop_syllable(f0, max(0.08, dur_st * step_s), vowel, f_shift, v_grit, rng, sr)
                pan_v = -0.32 if v_idx % 2 == 0 else 0.32
                mix_into(stem_vocal, syl, int(round(t_v * sr)), gain=0.82, pan=pan_v)

    # Render 808 stem
    stem_808 = render_stem_808(bass_notes, total_samples, cfg, sr)

    # Stereo slap delay on cowbell & vocal chops
    stem_cowbell = ping_pong_delay(stem_cowbell, beat_s * 0.75, feedback=0.30, wet=float(cfg.get("cowbell_delay_wet", 0.25)), lp_hz=3200.0, sr=sr)
    stem_vocal = ping_pong_delay(stem_vocal, beat_s * 0.50, feedback=0.35, wet=0.30, lp_hz=2300.0, sr=sr)

    # 5. FX & Glue stem (Dark Drone + VHS Crackle + Risers/Impacts + Dark Reverb Send)
    drone = render_dark_drone(total_samples, float(cfg["root_midi"]), bpm, float(cfg.get("drone_lp", 620.0)), float(cfg.get("drone_level", 0.22)), sr)
    vhs = render_vhs_texture(total_samples, float(cfg.get("vhs_level", 0.025)), float(cfg.get("vhs_crackle", 0.0002)), rng, sr)
    risers = render_risers_and_impacts(total_samples, drop_times, beat_s, rng, sr)
    rev_send = dark_reverb(stem_cowbell * 0.45 + stem_vocal * 0.55 + stem_drums * 0.16, decay_s=1.2, lp_hz=2200.0, wet=float(cfg.get("reverb_wet", 0.22)), sr=sr)
    stem_fx = drone + vhs + risers + rev_send

    # Sidechain ducking bus applied to 808 + melodic/fx stems
    sc = compute_sidechain_env(kick_times, total_samples, sr, float(cfg.get("sidechain_depth", 0.72)), float(cfg.get("sidechain_release", 0.105)))
    stem_808 = stem_808 * (0.28 + 0.72 * sc[:, None])
    stem_cowbell = stem_cowbell * (0.68 + 0.32 * sc[:, None])
    stem_vocal = stem_vocal * (0.58 + 0.42 * sc[:, None])
    stem_fx = stem_fx * (0.42 + 0.58 * sc[:, None])

    # Subtle tape flutter on melodic + glue stems
    fl_ms = float(cfg.get("flutter_ms", 1.0))
    if fl_ms > 0.05:
        stem_cowbell = tape_flutter(stem_cowbell, fl_ms * 0.75, 0.58, sr)
        stem_vocal = tape_flutter(stem_vocal, fl_ms, 0.46, sr)
        stem_fx = tape_flutter(stem_fx, fl_ms * 1.15, 0.39, sr)

    gains = cfg.get("stem_gains", {})
    stems = {
        "808_sub": (stem_808 * float(gains.get("808_sub", 0.94))).astype(np.float32),
        "cowbell_lead": (stem_cowbell * float(gains.get("cowbell_lead", 0.88))).astype(np.float32),
        "drums": (stem_drums * float(gains.get("drums", 1.0))).astype(np.float32),
        "vocal_chop": (stem_vocal * float(gains.get("vocal_chop", 0.70))).astype(np.float32),
        "fx_glue": (stem_fx * float(gains.get("fx_glue", 0.75))).astype(np.float32),
    }

    # Short clean fades on all stems so loops/previews never click
    fade_in = np.minimum(1.0, np.arange(total_samples, dtype=np.float32) / (0.04 * sr))[:, None]
    fade_out = np.clip((total_samples - np.arange(total_samples, dtype=np.float32)) / (0.65 * sr), 0.0, 1.0)[:, None]
    env_io = fade_in * fade_out
    for k in stems:
        stems[k] = (stems[k] * env_io).astype(np.float32)

    # Master bus sum + warm soft-knee limiter
    raw_sum = sum(stems.values())
    # Normalize headroom consistently so stems sum cleanly in browser mixer too
    scale = 0.88 / max(0.85, float(np.percentile(np.abs(raw_sum), 99.6)))
    for k in stems:
        stems[k] = np.tanh(stems[k] * scale * 1.06) * 0.92
    master = np.tanh(sum(stems.values()) * 1.18) * 0.94

    return {
        "stems": stems,
        "master": master.astype(np.float32),
        "meta": {
            "name": cfg.get("name", "Custom Phonk"),
            "style": cfg.get("style", "PHONK"),
            "bpm": bpm,
            "duration_s": duration_s,
            "sr": sr,
            "kick_count": len(kick_times),
            "drop_times": [round(x, 3) for x in drop_times],
        },
    }


def write_wav(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(stereo, -1.0, 1.0)
    int16 = (pcm * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(int16.tobytes())


def write_mp3(path: Path, stereo: np.ndarray, bitrate: str = "128k", sr: int = SR) -> int:
    """Encode stereo float32 directly to MP3 via FFmpeg stdin pipe (zero temp WAV!)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(stereo, -1.0, 1.0).astype("<f4")
    cmd = [
        "ffmpeg", "-nostdin", "-loglevel", "error", "-y",
        "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", "pipe:0",
        "-c:a", "libmp3lame", "-b:a", bitrate, "-ar", str(sr),
        str(path),
    ]
    proc = subprocess.run(cmd, input=pcm.tobytes(), check=True)
    return path.stat().st_size


def render_all_presets(out_dir: Path, duration_s: float = 30.0) -> Dict[str, Any]:
    """Render all 3 contrasting 30s variations + 5 per-stem MP3s each."""
    out_dir.mkdir(parents=True, exist_ok=True)
    stems_dir = out_dir / "stems"
    stems_dir.mkdir(parents=True, exist_ok=True)
    manifest: Dict[str, Any] = {"tracks": {}}

    for idx, (key, cfg) in enumerate(PRESETS.items()):
        res = synthesize_multilayer(cfg, duration_override=duration_s, seed=1337 + idx * 101)
        mix_path = out_dir / f"{key}.mp3"
        mix_bytes = write_mp3(mix_path, res["master"], bitrate="160k")
        stem_info = {}
        for sname in STEM_NAMES:
            sp = stems_dir / f"{key}_{sname}.mp3"
            sb = write_mp3(sp, res["stems"][sname], bitrate="96k")
            rms = float(np.sqrt(np.mean(res["stems"][sname] ** 2)))
            stem_info[sname] = {
                "file": f"out/stems/{sp.name}",
                "bytes": sb,
                "rms_db": round(20.0 * math.log10(rms + 1e-6), 2),
            }
        manifest["tracks"][key] = {
            **res["meta"],
            "file": f"out/{mix_path.name}",
            "bytes": mix_bytes,
            "stems": stem_info,
        }
        print(f"Rendered {key}: mix={mix_bytes/1024:.1f} KB, 5 stems ready", flush=True)
    return manifest


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    man = render_all_presets(base / "out", duration_s=30.0)
    (base / "out" / "tracks_manifest.json").write_text(json.dumps(man, indent=2))
