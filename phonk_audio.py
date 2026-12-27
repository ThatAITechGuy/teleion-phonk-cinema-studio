#!/usr/bin/env python3
"""
Procedural Phonk Beat & Audio Engine (48 kHz Stereo 16-bit WAV + beat_grid.json).

Pure NumPy DSP synthesizer producing authentic Phonk productions:
- Pitchable TR-808 cowbell (dual detuned square oscillators ~1.4815x ratio +
  resonant bandpass filter + dual-stage snap/body decay + stereo slap delay)
- Distorted 808 sub-bass with transient pitch-drop, note-to-note glides,
  asymmetric saturation, sub preservation, and kick sidechain ducking
- Punchy Phonk kick (165 Hz -> 43 Hz sweep + transient click + saturation)
- Crunchy layered snare/clap + metallic trap hi-hat with 16th/32nd rolls
- Dark detuned synth drone + subtle VHS tape crackle
- Pre-drop tension riser + tape-stop breath + heavy beat-drop impact
- Frame-accurate 24-band FFT spectrum and stem energy extraction for video sync
"""

from __future__ import annotations

import json
import math
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

SAMPLE_RATE = 48000


# ---------------------------------------------------------------------------
# Pure NumPy Audio EQ Cookbook Biquad Filter (exact causal FFT convolution)
# ---------------------------------------------------------------------------

def _biquad_coeffs(
    filter_type: str,
    freq: float,
    sr: int = SAMPLE_RATE,
    q: float = 0.707,
    gain_db: float = 0.0,
) -> Tuple[float, float, float, float, float, float]:
    freq = float(np.clip(freq, 20.0, sr * 0.46))
    q = float(np.clip(q, 0.25, 12.0))
    w0 = 2.0 * math.pi * freq / sr
    cos_w0 = math.cos(w0)
    sin_w0 = math.sin(w0)
    alpha = sin_w0 / (2.0 * q)

    if filter_type == "lowpass":
        b0 = (1.0 - cos_w0) * 0.5
        b1 = 1.0 - cos_w0
        b2 = (1.0 - cos_w0) * 0.5
        a0 = 1.0 + alpha
        a1 = -2.0 * cos_w0
        a2 = 1.0 - alpha
    elif filter_type == "highpass":
        b0 = (1.0 + cos_w0) * 0.5
        b1 = -(1.0 + cos_w0)
        b2 = (1.0 + cos_w0) * 0.5
        a0 = 1.0 + alpha
        a1 = -2.0 * cos_w0
        a2 = 1.0 - alpha
    elif filter_type == "bandpass":
        b0 = alpha
        b1 = 0.0
        b2 = -alpha
        a0 = 1.0 + alpha
        a1 = -2.0 * cos_w0
        a2 = 1.0 - alpha
    elif filter_type == "peaking":
        a_amp = 10.0 ** (gain_db / 40.0)
        b0 = 1.0 + alpha * a_amp
        b1 = -2.0 * cos_w0
        b2 = 1.0 - alpha * a_amp
        a0 = 1.0 + alpha / a_amp
        a1 = -2.0 * cos_w0
        a2 = 1.0 - alpha / a_amp
    else:
        raise ValueError(f"Unsupported filter_type: {filter_type}")

    return b0, b1, b2, a0, a1, a2


def biquad_filter(
    signal: np.ndarray,
    filter_type: str,
    freq: float,
    sr: int = SAMPLE_RATE,
    q: float = 0.707,
    gain_db: float = 0.0,
) -> np.ndarray:
    """Apply an exact causal biquad filter via zero-padded frequency response."""
    n = signal.shape[0]
    if n == 0:
        return signal.copy()

    b0, b1, b2, a0, a1, a2 = _biquad_coeffs(filter_type, freq, sr, q, gain_db)
    pad = min(max(4096, int(sr * 0.2)), 16384)
    n_fft = 1 << int(math.ceil(math.log2(n + pad)))

    freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)
    z_inv = np.exp(-2j * np.pi * freqs / sr)
    z_inv2 = z_inv * z_inv
    h = (b0 + b1 * z_inv + b2 * z_inv2) / (a0 + a1 * z_inv + a2 * z_inv2)

    if signal.ndim == 1:
        spec = np.fft.rfft(signal.astype(np.float64), n=n_fft)
        out = np.fft.irfft(spec * h, n=n_fft)[:n]
        return out.astype(np.float32)

    spec = np.fft.rfft(signal.astype(np.float64), n=n_fft, axis=0)
    out = np.fft.irfft(spec * h[:, None], n=n_fft, axis=0)[:n]
    return out.astype(np.float32)


def midi_to_hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def _mix_into(buf: np.ndarray, sample: np.ndarray, start_idx: int, gain: float = 1.0, pan: float = 0.0) -> None:
    """Mix mono or stereo sample into stereo buffer buf (N, 2) with equal-power pan."""
    n_total = buf.shape[0]
    if start_idx >= n_total or start_idx + sample.shape[0] <= 0:
        return
    src_start = max(0, -start_idx)
    dst_start = max(0, start_idx)
    length = min(sample.shape[0] - src_start, n_total - dst_start)
    if length <= 0:
        return

    seg = sample[src_start : src_start + length]
    if seg.ndim == 1:
        angle = (np.clip(pan, -1.0, 1.0) + 1.0) * (math.pi * 0.25)
        gl = gain * math.cos(angle)
        gr = gain * math.sin(angle)
        buf[dst_start : dst_start + length, 0] += seg * gl
        buf[dst_start : dst_start + length, 1] += seg * gr
    else:
        buf[dst_start : dst_start + length] += seg * gain


def _stereo_ping_pong_delay(
    stereo: np.ndarray,
    delay_s: float,
    feedback: float = 0.30,
    wet: float = 0.26,
    lp_hz: float = 3400.0,
    sr: int = SAMPLE_RATE,
) -> np.ndarray:
    """Crisp stereo ping-pong slapback delay for cowbells and vocal stabs."""
    d_samples = max(1, int(round(delay_s * sr)))
    out = stereo.copy()
    tap = stereo.copy()
    gain = wet
    for i in range(4):
        shift = d_samples * (i + 1)
        if shift >= stereo.shape[0]:
            break
        tap = biquad_filter(tap, "lowpass", lp_hz, sr, q=0.7)
        # Swap L/R each tap for ping-pong stereo movement
        tap = tap[:, ::-1]
        out[shift:] += tap[:-shift] * gain
        gain *= feedback
    return out


# ---------------------------------------------------------------------------
# Instrument Synthesizers
# ---------------------------------------------------------------------------

def synth_cowbell_note(
    midi_note: float,
    duration_s: float = 0.28,
    velocity: float = 1.0,
    sr: int = SAMPLE_RATE,
    detune_ratio: float = 1.4815,
    brightness: float = 1.0,
    grit: float = 1.85,
) -> np.ndarray:
    """Authentic pitched TR-808 Phonk cowbell (dual detuned squares + resonant BP)."""
    total_s = max(0.14, duration_s + 0.14)
    n = int(total_s * sr)
    t = np.arange(n, dtype=np.float64) / sr

    f1 = midi_to_hz(midi_note)
    f2 = f1 * detune_ratio

    # Band-softened square waves preserve 808 metallic harmonics cleanly at 48 kHz
    sq1 = np.tanh(7.5 * np.sin(2.0 * np.pi * f1 * t))
    sq2 = np.tanh(7.5 * np.sin(2.0 * np.pi * f2 * t + 0.42))
    raw = 0.56 * sq1 + 0.44 * sq2

    # Dual-stage 808 cowbell envelope: metallic snap + resonant singing tail
    attack = np.minimum(1.0, t / 0.0012)
    snap_env = np.exp(-t / 0.017)
    body_tau = max(0.085, duration_s * 0.72)
    body_env = np.exp(-t / body_tau)
    gate = np.ones_like(t)
    gate_idx = int(duration_s * sr)
    if gate_idx < n:
        rel_t = np.arange(n - gate_idx, dtype=np.float64) / sr
        gate[gate_idx:] = np.exp(-rel_t / 0.045)

    env = attack * (0.52 * snap_env + 0.68 * body_env) * gate
    shaped = (raw * env).astype(np.float32)

    # Resonant bandpass centered on the iconic cowbell formant + subtle top click
    bp_center = float(np.clip(f1 * 1.26 * brightness, 350.0, 4600.0))
    body_filt = biquad_filter(shaped, "bandpass", bp_center, sr, q=2.45)
    bite_filt = biquad_filter(shaped, "highpass", bp_center * 1.7, sr, q=0.9)
    combined = body_filt * 1.85 + bite_filt * 0.34

    # Warm analog drive
    driven = np.tanh(combined * grit) / math.tanh(grit)
    return (driven * velocity * 0.85).astype(np.float32)


def synth_kick(
    sr: int = SAMPLE_RATE,
    f_start: float = 165.0,
    f_end: float = 43.0,
    decay_s: float = 0.135,
    drive: float = 2.5,
    click_amt: float = 0.38,
    rng: Optional[np.random.Generator] = None,
) -> np.ndarray:
    """Punchy Phonk kick: rapid pitch drop + transient click + warm saturation."""
    if rng is None:
        rng = np.random.default_rng(42)
    dur_s = max(0.22, decay_s * 2.2)
    n = int(dur_s * sr)
    t = np.arange(n, dtype=np.float64) / sr

    # Rapid exponential frequency sweep
    f_t = f_end + (f_start - f_end) * np.exp(-t / 0.023)
    phase = 2.0 * np.pi * np.cumsum(f_t) / sr

    attack = np.minimum(1.0, t / 0.0008)
    body_env = attack * np.exp(-t / decay_s)
    # Tight fade at end to prevent clicks
    tail_fade = np.clip((dur_s - t) / 0.015, 0.0, 1.0)
    body = np.sin(phase) * body_env * tail_fade

    # Crisp transient knock
    noise = rng.standard_normal(n).astype(np.float32)
    click_noise = biquad_filter(noise, "bandpass", 2100.0, sr, q=1.4) * np.exp(-t / 0.0038)
    click_tone = np.sin(2.0 * np.pi * 1150.0 * t) * np.exp(-t / 0.0045)
    click = (click_noise * 0.75 + click_tone * 0.45) * click_amt

    mixed = body + click
    driven = np.tanh(mixed * drive) / math.tanh(drive)
    clean = biquad_filter(driven.astype(np.float32), "highpass", 28.0, sr, q=0.7)
    return (clean * 0.96).astype(np.float32)


def synth_snare(
    sr: int = SAMPLE_RATE,
    tone_hz: float = 215.0,
    decay_s: float = 0.145,
    crunch: float = 2.1,
    lofi_bits: Optional[int] = None,
    rng: Optional[np.random.Generator] = None,
) -> np.ndarray:
    """Crunchy Phonk snare/clap with staggered clap micro-bursts and tonal body."""
    if rng is None:
        rng = np.random.default_rng(101)
    dur_s = max(0.28, decay_s * 2.6)
    n = int(dur_s * sr)
    t = np.arange(n, dtype=np.float64) / sr

    # Punchy pitched snare shell body
    f_t = (tone_hz * 0.68) + (tone_hz * 0.55) * np.exp(-t / 0.018)
    phase = 2.0 * np.pi * np.cumsum(f_t) / sr
    body = np.sin(phase) * np.exp(-t / 0.052)

    # Crisp snare wires + staggered 3-tap clap transient
    noise = rng.standard_normal(n).astype(np.float32)
    snare_noise = biquad_filter(noise, "bandpass", 2400.0, sr, q=0.75) * np.exp(-t / decay_s)
    air_noise = biquad_filter(noise, "highpass", 4200.0, sr, q=0.8) * np.exp(-t / (decay_s * 0.75))

    clap_env = np.zeros_like(t)
    for offset_ms, amp in [(0.0, 0.7), (9.5, 0.85), (19.0, 1.0)]:
        dt = t - (offset_ms / 1000.0)
        mask = dt >= 0.0
        clap_env[mask] += amp * np.exp(-dt[mask] / 0.014)
    clap_layer = biquad_filter(noise, "bandpass", 1550.0, sr, q=1.1) * clap_env

    mixed = body * 0.65 + snare_noise * 0.85 + air_noise * 0.38 + clap_layer * 0.52
    driven = np.tanh(mixed * crunch) / math.tanh(crunch)

    if lofi_bits is not None and lofi_bits > 2:
        levels = float(2 ** (lofi_bits - 1))
        driven = np.round(driven * levels) / levels

    tail_fade = np.clip((dur_s - t) / 0.012, 0.0, 1.0)
    return (driven * tail_fade * 0.88).astype(np.float32)


def synth_hihat(
    open_hat: bool = False,
    sr: int = SAMPLE_RATE,
    rng: Optional[np.random.Generator] = None,
) -> np.ndarray:
    """Metallic 808/trap hi-hat with 6 inharmonic square partials + highpass noise."""
    if rng is None:
        rng = np.random.default_rng(202)
    dur_s = 0.28 if open_hat else 0.075
    decay_s = 0.145 if open_hat else 0.026
    n = int(dur_s * sr)
    t = np.arange(n, dtype=np.float64) / sr

    # Classic 6 metallic inharmonic partials scaled into upper treble
    freqs = (861.0, 1277.0, 1550.0, 2192.0, 2268.0, 3360.0)
    metal = np.zeros(n, dtype=np.float64)
    for idx, f in enumerate(freqs):
        metal += np.sign(np.sin(2.0 * np.pi * f * t + idx * 0.7))
    metal /= len(freqs)

    noise = rng.standard_normal(n)
    raw = (metal * 0.55 + noise * 0.45).astype(np.float32)
    hp = biquad_filter(raw, "highpass", 6600.0, sr, q=0.85)
    bp = biquad_filter(raw, "bandpass", 9800.0, sr, q=1.1)

    attack = np.minimum(1.0, t / 0.0006)
    env = attack * np.exp(-t / decay_s)
    tail_fade = np.clip((dur_s - t) / 0.008, 0.0, 1.0)
    return ((hp * 0.65 + bp * 0.55) * env * tail_fade * 0.72).astype(np.float32)


def synth_perc_rim(sr: int = SAMPLE_RATE, pitch_hz: float = 520.0) -> np.ndarray:
    """Syncopated Baile/Phonk metallic perc rim/tamborzao hit."""
    dur_s = 0.095
    n = int(dur_s * sr)
    t = np.arange(n, dtype=np.float64) / sr
    f_t = pitch_hz * 0.55 + pitch_hz * 0.85 * np.exp(-t / 0.010)
    phase = 2.0 * np.pi * np.cumsum(f_t) / sr
    sig = (np.sin(phase) + 0.45 * np.sin(2.73 * phase)) * np.exp(-t / 0.024)
    sig = np.tanh(sig * 2.2)
    return (sig * 0.75).astype(np.float32)


def render_808_bass(
    notes: List[Tuple[float, float, float, float, Optional[float]]],
    total_samples: int,
    sr: int = SAMPLE_RATE,
    drive: float = 3.4,
    lp_hz: float = 680.0,
) -> np.ndarray:
    """
    Synthesize distorted Phonk 808 sub-bass with pitch-drop transients & glides.
    notes: list of (start_s, end_s, midi_note, velocity, glide_from_midi)
    """
    mono = np.zeros(total_samples, dtype=np.float64)

    for start_s, end_s, midi_note, vel, glide_from in notes:
        i0 = max(0, int(round(start_s * sr)))
        i1 = min(total_samples, int(round((end_s + 0.03) * sr)))
        if i1 <= i0:
            continue
        n = i1 - i0
        t = np.arange(n, dtype=np.float64) / sr
        f_target = midi_to_hz(midi_note)

        if glide_from is not None:
            f_start = midi_to_hz(glide_from)
            glide_tau = 0.042
            f_t = f_target + (f_start - f_target) * np.exp(-t / glide_tau)
        else:
            # Punchy 808 transient pitch drop (+14 semitones -> root)
            f_t = f_target * (1.0 + 1.25 * np.exp(-t / 0.022))

        phase = 2.0 * np.pi * np.cumsum(f_t) / sr
        sub_sine = np.sin(phase)

        # Envelope with fast clean attack and tight release
        attack = np.minimum(1.0, t / 0.004)
        note_len = max(0.05, end_s - start_s)
        sustain_decay = np.exp(-t / max(0.55, note_len * 1.6))
        rel = np.ones_like(t)
        rel_start = int(note_len * sr)
        if rel_start < n:
            rel_t = np.arange(n - rel_start, dtype=np.float64) / sr
            rel[rel_start:] = np.exp(-rel_t / 0.014)

        env = attack * sustain_decay * rel * vel

        # Asymmetric tube/fuzz overdrive for gritty upper harmonics
        asym = sub_sine + 0.16 * (sub_sine ** 2) - 0.08
        driven = np.tanh(drive * asym) / math.tanh(drive)
        # Blend clean fundamental with aggressive saturation
        note_sig = (0.48 * sub_sine + 0.62 * driven) * env
        mono[i0:i1] += note_sig

    mono = mono.astype(np.float32)
    # Preserve clean sub weight while shaping distortion fuzz cleanly
    sub_clean = biquad_filter(mono, "lowpass", 105.0, sr, q=0.707)
    fuzz_mid = biquad_filter(mono, "lowpass", lp_hz, sr, q=0.85)
    fuzz_mid = biquad_filter(fuzz_mid, "highpass", 32.0, sr, q=0.707)
    out = sub_clean * 0.58 + fuzz_mid * 0.72
    out = np.tanh(out * 1.35) / math.tanh(1.35)
    return np.stack([out, out], axis=1).astype(np.float32)


def render_dark_drone(
    total_samples: int,
    root_midi: float,
    bpm: float,
    sr: int = SAMPLE_RATE,
    lp_hz: float = 620.0,
    level: float = 0.24,
) -> np.ndarray:
    """Dark stereo detuned Phonk pad drone (root + minor 3rd + 5th + sub)."""
    t = np.arange(total_samples, dtype=np.float64) / sr
    chord_midis = [root_midi - 12, root_midi, root_midi + 3, root_midi + 7]
    left = np.zeros(total_samples, dtype=np.float64)
    right = np.zeros(total_samples, dtype=np.float64)

    for idx, m in enumerate(chord_midis):
        f = midi_to_hz(m)
        det = 1.0 + (0.0045 * (1 if idx % 2 == 0 else -1))
        # Soft saw-like stack via 4 harmonics (fast and zero aliasing)
        vl = np.zeros(total_samples, dtype=np.float64)
        vr = np.zeros(total_samples, dtype=np.float64)
        for h in range(1, 5):
            amp = 1.0 / (h ** 1.15)
            vl += amp * np.sin(2.0 * np.pi * f * h * t + idx * 0.9)
            vr += amp * np.sin(2.0 * np.pi * (f * det) * h * t + idx * 1.7 + 0.5)
        w = 0.35 if idx == 0 else 0.25
        left += vl * w
        right += vr * w

    # Slow dark LFO breath locked to bars
    bar_hz = bpm / (60.0 * 8.0)
    lfo = 0.78 + 0.22 * np.sin(2.0 * np.pi * bar_hz * t)
    stereo = np.stack([left * lfo, right * lfo], axis=1).astype(np.float32)
    stereo = biquad_filter(stereo, "lowpass", lp_hz, sr, q=1.1)
    stereo = biquad_filter(stereo, "highpass", 65.0, sr, q=0.7)
    peak = float(np.max(np.abs(stereo)) + 1e-6)
    return (stereo / peak * level).astype(np.float32)


def render_vhs_texture(
    total_samples: int,
    sr: int = SAMPLE_RATE,
    level: float = 0.032,
    crackle_density: float = 0.00025,
    rng: Optional[np.random.Generator] = None,
) -> np.ndarray:
    """Subtle analog VHS tape hiss + occasional tiny dust crackle ticks."""
    if rng is None:
        rng = np.random.default_rng(777)
    hiss = rng.standard_normal((total_samples, 2)).astype(np.float32)
    hiss = biquad_filter(hiss, "bandpass", 3400.0, sr, q=0.55)
    hiss *= level

    # Sparse tiny crackle pops
    n_pops = max(4, int(total_samples * crackle_density))
    pop_pos = rng.integers(0, max(1, total_samples - 32), size=n_pops)
    pop_amps = rng.uniform(0.4, 1.4, size=n_pops) * rng.choice([-1.0, 1.0], size=n_pops)
    pop_ch = rng.integers(0, 2, size=n_pops)
    for p, a, c in zip(pop_pos, pop_amps, pop_ch):
        hiss[p : p + 4, c] += a * level * 4.2 * np.array([1.0, -0.5, 0.25, -0.1], dtype=np.float32)
    return hiss


def render_riser_and_impact(
    total_samples: int,
    drop_times_s: List[float],
    beat_s: float,
    sr: int = SAMPLE_RATE,
    rng: Optional[np.random.Generator] = None,
) -> np.ndarray:
    """Pre-drop tension risers (with 0.35-beat breath) + massive beat-drop sub/crash impacts."""
    if rng is None:
        rng = np.random.default_rng(909)
    fx = np.zeros((total_samples, 2), dtype=np.float32)

    for idx, drop_s in enumerate(drop_times_s):
        riser_len = beat_s * (3.65 if idx == 0 else 1.75)
        r_start_s = max(0.0, drop_s - beat_s * (4.0 if idx == 0 else 2.0))
        r_start = int(r_start_s * sr)
        r_n = int(riser_len * sr)
        if r_n > 64 and r_start + r_n < total_samples:
            t = np.arange(r_n, dtype=np.float64) / sr
            u = t / max(1e-6, riser_len)  # 0 -> 1

            # Crossfaded rising filtered noise sweep (low -> mid -> bright air)
            noise = rng.standard_normal((r_n, 2)).astype(np.float32)
            n_lo = biquad_filter(noise, "bandpass", 550.0, sr, q=1.8)
            n_mid = biquad_filter(noise, "bandpass", 1800.0, sr, q=1.8)
            n_hi = biquad_filter(noise, "highpass", 4200.0, sr, q=1.2)
            w_lo = np.clip(1.0 - 2.0 * u, 0.0, 1.0)
            w_mid = np.clip(1.0 - np.abs(2.0 * u - 1.0), 0.0, 1.0)
            w_hi = np.clip(2.0 * u - 1.0, 0.0, 1.0)
            sweep_noise = (n_lo * w_lo[:, None] + n_mid * w_mid[:, None] + n_hi * w_hi[:, None]) * (u[:, None] ** 1.6)

            # Rising detuned siren/tension synth
            f_sweep = 110.0 * (2.0 ** (2.6 * (u ** 1.45)))
            ph_l = 2.0 * np.pi * np.cumsum(f_sweep) / sr
            ph_r = 2.0 * np.pi * np.cumsum(f_sweep * 1.008) / sr
            siren = np.stack([np.tanh(2.5 * np.sin(ph_l)), np.tanh(2.5 * np.sin(ph_r))], axis=1)
            siren *= (u[:, None] ** 2.0) * 0.24

            # Sharp cut right before drop for massive contrast
            cut_env = np.clip((1.0 - u) / 0.03, 0.0, 1.0)[:, None]
            riser = (sweep_noise * 0.55 + siren) * cut_env
            fx[r_start : r_start + r_n] += riser.astype(np.float32)

        # Heavy drop impact boom + wide stereo crash
        d_idx = int(drop_s * sr)
        imp_len = int(1.35 * sr)
        if d_idx < total_samples:
            t_i = np.arange(imp_len, dtype=np.float64) / sr
            f_boom = 30.0 + 95.0 * np.exp(-t_i / 0.14)
            ph_boom = 2.0 * np.pi * np.cumsum(f_boom) / sr
            boom = np.tanh(2.2 * np.sin(ph_boom)) * np.exp(-t_i / 0.42) * np.minimum(1.0, t_i / 0.002)

            crash_raw = rng.standard_normal((imp_len, 2)).astype(np.float32)
            crash = biquad_filter(crash_raw, "highpass", 2800.0, sr, q=0.7) * np.exp(-t_i / 0.55)[:, None]
            impact = np.stack([boom, boom], axis=1).astype(np.float32) * 0.62 + crash * 0.34
            _mix_into(fx, impact, d_idx, gain=1.0 if idx == 0 else 0.85)

    return fx


# ---------------------------------------------------------------------------
# Musical Presets (4 Authentic Phonk Styles)
# ---------------------------------------------------------------------------

AUDIO_PRESETS: Dict[str, Dict[str, Any]] = {
    "drift_tokyo": {
        "name": "Drift Tokyo Midnight",
        "style": "DRIFT PHONK",
        "bpm": 142.0,
        "duration_s": 16.0,
        "root_midi": 53,  # F3 (808 at F1=29, Cowbell in F4/F5 = 65..82)
        "drop_bars": [3, 7],
        "swing": 0.02,
        "cowbell_ratio": 1.4815,
        "cowbell_brightness": 1.08,
        "cowbell_grit": 2.1,
        "bass_drive": 3.8,
        "bass_lp": 760.0,
        "drone_lp": 650.0,
        "vhs_level": 0.024,
        "vhs_crackle": 0.00018,
        "snare_lofi_bits": None,
        # 16-step (1-bar) aggressive Japanese Drift Phonk F-Phrygian cowbell motifs (step, midi, dur_steps, vel)
        "cowbell_riff_a": [
            (0, 77, 1.5, 1.00), (2, 77, 1.0, 0.88), (3, 78, 1.0, 0.95),
            (4, 77, 1.5, 1.00), (6, 75, 1.0, 0.86), (7, 72, 1.0, 0.92),
            (8, 77, 1.5, 1.00), (10, 80, 1.0, 0.96), (11, 78, 1.0, 0.90),
            (12, 77, 1.5, 1.00), (14, 75, 1.0, 0.90), (15, 73, 1.0, 0.88),
        ],
        "cowbell_riff_b": [
            (0, 84, 1.2, 1.00), (1.5, 84, 0.8, 0.82), (3, 82, 1.2, 0.95),
            (4, 80, 1.2, 0.98), (6, 78, 1.2, 0.92), (7, 77, 1.0, 0.96),
            (8, 84, 1.0, 1.00), (10, 82, 1.0, 0.94), (11, 80, 1.0, 0.92),
            (12, 78, 1.0, 0.96), (13, 77, 1.0, 0.92), (14, 75, 1.5, 0.95),
        ],
        "kick_steps": [0, 3, 6, 10, 12],
        "snare_steps": [4, 12],
        "bass_pattern": [
            (0, 3.0, 29, 1.00, None),   # F1
            (3, 3.0, 29, 0.92, None),
            (6, 4.0, 30, 0.98, 29),     # F#1 Phrygian tension glide
            (10, 2.0, 32, 0.95, None),  # G#1
            (12, 4.0, 29, 1.00, 36),    # Octave drop back to F1
        ],
        "hat_rolls": [(7, 4), (14, 4)],
        "perc_steps": [],
    },
    "brazilian_chrome": {
        "name": "Brazilian Chrome Bounce",
        "style": "BRAZILIAN PHONK",
        "bpm": 130.0,
        "duration_s": 16.0,
        "root_midi": 50,  # D3 (808 at D1=26, Cowbell in D5=74..)
        "drop_bars": [3, 7],
        "swing": 0.04,
        "cowbell_ratio": 1.495,
        "cowbell_brightness": 1.18,
        "cowbell_grit": 2.4,
        "bass_drive": 4.4,
        "bass_lp": 940.0,
        "drone_lp": 720.0,
        "vhs_level": 0.018,
        "vhs_crackle": 0.00012,
        "snare_lofi_bits": None,
        # Syncopated Brazilian Baile/Phonk hook in D Phrygian
        "cowbell_riff_a": [
            (0, 74, 1.5, 1.00), (3, 74, 1.2, 0.95), (6, 75, 1.2, 0.98),
            (8, 74, 1.0, 0.92), (10, 77, 1.5, 1.00), (12, 75, 1.2, 0.96),
            (14, 74, 1.0, 0.90), (15, 72, 1.0, 0.94),
        ],
        "cowbell_riff_b": [
            (0, 81, 1.2, 1.00), (3, 79, 1.2, 0.95), (6, 77, 1.2, 0.96),
            (8, 75, 1.0, 0.94), (9, 75, 1.0, 0.88), (11, 74, 1.5, 1.00),
            (13, 75, 1.0, 0.94), (14, 77, 1.5, 0.98),
        ],
        # Iconic Brazilian funk tamborzao syncopated kick bounce!
        "kick_steps": [0, 3, 6, 8, 11, 14],
        "snare_steps": [4, 12],
        "perc_steps": [2, 6, 10, 14, 15],
        "bass_pattern": [
            (0, 3.0, 26, 1.00, None),   # D1
            (3, 3.0, 26, 0.95, 38),     # Octave slam
            (6, 2.0, 27, 0.96, None),   # Eb1 Phrygian bounce
            (8, 3.0, 26, 1.00, None),
            (11, 3.0, 29, 0.98, 26),    # Glide up to F1
            (14, 2.0, 27, 0.95, 31),    # Slide down to Eb1
        ],
        "hat_rolls": [(11, 4), (15, 2)],
    },
    "memphis_night": {
        "name": "Memphis VHS Night",
        "style": "MEMPHIS VHS PHONK",
        "bpm": 126.0,
        "duration_s": 16.0,
        "root_midi": 48,  # C3 (808 at C1=24, Cowbell in C5=72..)
        "drop_bars": [3, 6],
        "swing": 0.14,  # Authentic gritty Memphis swing!
        "cowbell_ratio": 1.472,
        "cowbell_brightness": 0.86,
        "cowbell_grit": 2.35,
        "bass_drive": 3.5,
        "bass_lp": 540.0,
        "drone_lp": 480.0,
        "vhs_level": 0.052,
        "vhs_crackle": 0.00055,
        "snare_lofi_bits": 8,  # Crunchy 8-bit tape/sampler snare grit
        # Haunting dark Memphis C-minor / Phrygian cowbell
        "cowbell_riff_a": [
            (0, 72, 2.0, 1.00), (3, 75, 1.5, 0.90), (6, 73, 1.5, 0.95),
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
        "bass_pattern": [
            (0, 5.0, 24, 1.00, None),   # C1 deep sub
            (5, 2.0, 24, 0.90, None),
            (7, 3.0, 27, 0.96, 24),     # Eb1 slide
            (10, 4.0, 25, 0.98, None),  # Db1 eerie Phrygian
            (14, 2.0, 31, 0.92, 25),    # G1 turnaround
        ],
        "hat_rolls": [(6, 4), (13, 6)],
    },
    "velocity_learnings": {
        "name": "Cyber Velocity Learnings",
        "style": "CYBER VELOCITY PHONK",
        "bpm": 148.0,
        "duration_s": 18.0,
        "root_midi": 52,  # E3 (808 at E1=28, Cowbell in E5=76..)
        "drop_bars": [2, 6],
        "swing": 0.01,
        "cowbell_ratio": 1.485,
        "cowbell_brightness": 1.15,
        "cowbell_grit": 2.0,
        "bass_drive": 4.1,
        "bass_lp": 840.0,
        "drone_lp": 780.0,
        "vhs_level": 0.020,
        "vhs_crackle": 0.00014,
        "snare_lofi_bits": None,
        # High-energy 148 BPM cyber-phonk E-minor / Phrygian arpeggiated cowbell
        "cowbell_riff_a": [
            (0, 76, 1.0, 1.00), (2, 79, 1.0, 0.92), (3, 83, 1.0, 0.96),
            (4, 76, 1.0, 0.98), (6, 81, 1.0, 0.92), (7, 79, 1.0, 0.94),
            (8, 76, 1.0, 1.00), (10, 77, 1.0, 0.96), (11, 79, 1.0, 0.92),
            (12, 83, 1.2, 1.00), (14, 81, 1.0, 0.94), (15, 79, 1.0, 0.92),
        ],
        "cowbell_riff_b": [
            (0, 88, 1.0, 1.00), (2, 86, 1.0, 0.92), (3, 83, 1.0, 0.96),
            (4, 81, 1.0, 0.94), (6, 79, 1.0, 0.94), (7, 77, 1.0, 0.96),
            (8, 76, 1.0, 1.00), (9, 79, 0.8, 0.86), (10, 83, 1.0, 0.96),
            (12, 88, 1.2, 1.00), (14, 83, 1.0, 0.95), (15, 81, 1.0, 0.90),
        ],
        "kick_steps": [0, 2, 6, 8, 10, 14],
        "snare_steps": [4, 12],
        "perc_steps": [3, 11],
        "bass_pattern": [
            (0, 2.0, 28, 1.00, None),   # E1
            (2, 4.0, 28, 0.95, 40),     # Octave punch
            (6, 2.0, 31, 0.96, None),   # G1
            (8, 2.0, 29, 0.98, 31),     # F1 cyber Phrygian
            (10, 4.0, 28, 1.00, None),
            (14, 2.0, 35, 0.96, 28),    # B1 glide up
        ],
        "hat_rolls": [(7, 4), (11, 4), (15, 4)],
    },
}


# ---------------------------------------------------------------------------
# Full Track Sequencer + Beat Grid Analyzer
# ---------------------------------------------------------------------------

def _step_time(bar: int, step: float, beat_s: float, swing: float) -> float:
    """Convert (bar, 16th-step) to seconds with optional 16th-note swing."""
    step_s = beat_s * 0.25
    base = (bar * 16.0 + step) * step_s
    # Apply swing to odd 16th subdivisions
    frac = step % 2.0
    if 0.85 <= frac <= 1.15:
        base += swing * step_s
    return base


def _section_for_bar(bar: int, total_bars: int, drop_bars: List[int]) -> str:
    d1 = drop_bars[0]
    d2 = drop_bars[1] if len(drop_bars) > 1 else max(d1 + 3, total_bars - 2)
    if bar < d1 - 1:
        return "intro"
    if bar == d1 - 1:
        return "build"
    if bar == d1:
        return "drop"
    if bar < d2:
        return "groove"
    if bar >= total_bars - 1 and total_bars >= 8:
        return "outro"
    return "climax"


def _compute_sidechain_env(kick_times_s: List[float], total_samples: int, sr: int, depth: float, release_s: float) -> np.ndarray:
    """Exponential kick sidechain ducking multiplier in [1 - depth, 1.0]."""
    duck = np.zeros(total_samples, dtype=np.float32)
    rel_n = int(release_s * 4.5 * sr)
    t_rel = np.arange(rel_n, dtype=np.float32) / sr
    curve = np.exp(-t_rel / release_s)
    # 2ms fast downward ramp
    att_n = max(1, int(0.002 * sr))
    curve[:att_n] *= np.linspace(0.2, 1.0, att_n, dtype=np.float32)

    for kt in kick_times_s:
        i0 = int(round(kt * sr))
        if i0 >= total_samples:
            continue
        length = min(rel_n, total_samples - i0)
        duck[i0 : i0 + length] = np.maximum(duck[i0 : i0 + length], curve[:length])

    return (1.0 - depth * duck).astype(np.float32)


def _extract_stem_envelope(stem: np.ndarray, num_frames: int, fps: float, sr: int, attack: float = 0.82, release: float = 0.35) -> List[float]:
    """Compute frame-aligned normalized RMS stem envelope [0, 1] with smooth ballistics."""
    mono = np.mean(stem, axis=1) if stem.ndim == 2 else stem
    n_total = mono.shape[0]
    win = max(256, int(round(sr / fps)))
    raw = np.zeros(num_frames, dtype=np.float64)
    for f in range(num_frames):
        i0 = int(round((f / fps) * sr))
        i1 = min(n_total, i0 + win)
        if i1 > i0:
            seg = mono[i0:i1]
            # Mix RMS and peak so short punchy transients read crisply
            rms = float(np.sqrt(np.mean(seg * seg)))
            pk = float(np.max(np.abs(seg)))
            raw[f] = 0.55 * rms + 0.45 * pk

    scale = float(np.percentile(raw, 99.0)) if num_frames > 10 else float(np.max(raw))
    scale = max(scale, 1e-5)
    norm = np.clip(raw / scale, 0.0, 1.0)

    out: List[float] = []
    val = 0.0
    for x in norm:
        if x > val:
            val = val + (x - val) * attack
        else:
            val = val + (x - val) * release
        out.append(round(float(np.clip(val, 0.0, 1.0)), 4))
    return out


def _extract_fft_spectrum(master: np.ndarray, num_frames: int, fps: float, sr: int, n_bands: int = 24) -> List[List[float]]:
    """Compute 24 log-spaced real FFT bands [0, 1] per video frame."""
    mono = np.mean(master, axis=1).astype(np.float64)
    n_total = mono.shape[0]
    fft_size = 2048
    window = np.hanning(fft_size)
    freqs = np.fft.rfftfreq(fft_size, d=1.0 / sr)

    edges = np.geomspace(38.0, 14800.0, n_bands + 1)
    band_slices: List[Tuple[int, int]] = []
    for b in range(n_bands):
        lo = int(np.searchsorted(freqs, edges[b]))
        hi = int(np.searchsorted(freqs, edges[b + 1]))
        if hi <= lo:
            hi = min(len(freqs), lo + 1)
        band_slices.append((lo, hi))

    # Gentle high-frequency visual tilt so snares/hats/cowbells animate evenly alongside 808 sub
    tilt_db = np.linspace(-3.5, 9.5, n_bands)

    raw = np.zeros((num_frames, n_bands), dtype=np.float64)
    for f in range(num_frames):
        center = int(round((f / fps) * sr))
        i0 = center - fft_size // 2
        i1 = i0 + fft_size
        chunk = np.zeros(fft_size, dtype=np.float64)
        s0 = max(0, i0)
        s1 = min(n_total, i1)
        if s1 > s0:
            chunk[s0 - i0 : s1 - i0] = mono[s0:s1]
        mag = np.abs(np.fft.rfft(chunk * window)) / (fft_size * 0.25)
        for b, (lo, hi) in enumerate(band_slices):
            val = float(np.sqrt(np.mean(mag[lo:hi] ** 2))) if hi > lo else 0.0
            db = 20.0 * math.log10(val + 1e-6) + tilt_db[b]
            # Map [-54 dB .. -8 dB] -> [0 .. 1]
            raw[f, b] = np.clip((db + 54.0) / 46.0, 0.0, 1.0)

    # Smooth ballistics across frames
    smoothed = np.zeros_like(raw)
    prev = np.zeros(n_bands, dtype=np.float64)
    for f in range(num_frames):
        cur = raw[f]
        up = cur > prev
        prev = np.where(up, prev + (cur - prev) * 0.78, prev + (cur - prev) * 0.34)
        smoothed[f] = prev

    return [[round(float(v), 4) for v in row] for row in smoothed]


def generate_phonk_audio(
    preset_name: str,
    wav_path: Path,
    beat_grid_path: Optional[Path] = None,
    duration_override: Optional[float] = None,
    bpm_override: Optional[float] = None,
    fps: float = 30.0,
    seed: int = 1337,
    sr: int = SAMPLE_RATE,
) -> Dict[str, Any]:
    """
    Synthesize a complete stereo Phonk beat WAV and frame-locked beat_grid.json.
    Returns the beat_grid dictionary.
    """
    if preset_name not in AUDIO_PRESETS:
        raise KeyError(f"Unknown audio preset '{preset_name}'. Choose from: {sorted(AUDIO_PRESETS)}")

    cfg = AUDIO_PRESETS[preset_name]
    bpm = float(bpm_override if bpm_override is not None else cfg["bpm"])
    duration_s = float(duration_override if duration_override is not None else cfg["duration_s"])
    beat_s = 60.0 / bpm
    bar_s = beat_s * 4.0
    total_samples = int(round(duration_s * sr))
    total_bars = max(1, int(math.ceil(duration_s / bar_s)))
    swing = float(cfg["swing"])
    drop_bars: List[int] = list(cfg["drop_bars"])
    # Ensure at least one drop falls within short custom durations (e.g. unit tests)
    if drop_bars[0] * bar_s >= duration_s * 0.85:
        drop_bars = [max(1, total_bars // 2)] if total_bars >= 2 else [0]
    drop_times_s = [round(b * bar_s, 4) for b in drop_bars if b * bar_s < duration_s - 0.35]

    rng = np.random.default_rng(seed)

    # Pre-synthesize core drum one-shots
    kick_sample = synth_kick(sr=sr, rng=rng)
    snare_sample = synth_snare(sr=sr, lofi_bits=cfg["snare_lofi_bits"], rng=rng)
    hat_closed = synth_hihat(open_hat=False, sr=sr, rng=rng)
    hat_open = synth_hihat(open_hat=True, sr=sr, rng=rng)
    perc_sample = synth_perc_rim(sr=sr)

    # Individual stereo stems for clean mixing AND exact visual stem sync
    kick_stem = np.zeros((total_samples, 2), dtype=np.float32)
    snare_stem = np.zeros((total_samples, 2), dtype=np.float32)
    hat_stem = np.zeros((total_samples, 2), dtype=np.float32)
    cowbell_stem = np.zeros((total_samples, 2), dtype=np.float32)

    kick_times_s: List[float] = []
    bass_notes: List[Tuple[float, float, float, float, Optional[float]]] = []
    cowbell_cache: Dict[Tuple[float, float], np.ndarray] = {}

    def get_cowbell(midi: float, dur_s: float) -> np.ndarray:
        key = (round(midi, 2), round(dur_s, 3))
        if key not in cowbell_cache:
            cowbell_cache[key] = synth_cowbell_note(
                midi_note=midi,
                duration_s=dur_s,
                velocity=1.0,
                sr=sr,
                detune_ratio=float(cfg["cowbell_ratio"]),
                brightness=float(cfg["cowbell_brightness"]),
                grit=float(cfg["cowbell_grit"]),
            )
        return cowbell_cache[key]

    # Sequence bar-by-bar with authentic Phonk arrangement
    for bar in range(total_bars):
        sec = _section_for_bar(bar, total_bars, drop_bars)
        is_pre_drop_bar = (bar + 1) in drop_bars and (bar + 1) * bar_s < duration_s - 0.35

        # ---- Cowbell melodic hook ----
        use_riff_b = sec in ("climax",) or (sec == "groove" and (bar - drop_bars[0]) % 2 == 1)
        riff = cfg["cowbell_riff_b"] if use_riff_b else cfg["cowbell_riff_a"]
        cb_gain = 0.72 if sec in ("intro", "build") else (1.02 if sec in ("drop", "climax") else 0.94)

        for step, midi, dur_steps, vel in riff:
            if is_pre_drop_bar and step >= 14.0:
                continue  # Tape-stop breath before drop!
            t_s = _step_time(bar, step, beat_s, swing)
            if t_s >= duration_s - 0.08:
                continue
            dur_s = dur_steps * beat_s * 0.25
            note_sig = get_cowbell(midi, dur_s)
            pan = 0.14 * math.sin(step * 0.75 + bar)
            _mix_into(cowbell_stem, note_sig, int(round(t_s * sr)), gain=vel * cb_gain, pan=pan)

        # ---- Kick & 808 Bass ----
        if sec in ("drop", "groove", "climax", "outro"):
            for step in cfg["kick_steps"]:
                if is_pre_drop_bar and step >= 12:
                    continue
                t_s = _step_time(bar, step, beat_s, swing)
                if t_s >= duration_s - 0.1:
                    continue
                k_vel = 1.05 if (step == 0 and sec in ("drop", "climax")) else 0.95
                _mix_into(kick_stem, kick_sample, int(round(t_s * sr)), gain=k_vel, pan=0.0)
                kick_times_s.append(t_s)

            for step, dur_steps, midi_b, vel_b, glide_from in cfg["bass_pattern"]:
                if is_pre_drop_bar and step >= 12:
                    continue
                t_s = _step_time(bar, step, beat_s, swing)
                e_s = min(duration_s - 0.04, t_s + dur_steps * beat_s * 0.25)
                if t_s >= duration_s - 0.12:
                    continue
                # Slight octave jump variation on climax bar for extra hype
                m_use = midi_b + (12 if (sec == "climax" and step >= 12 and bar % 2 == 1) else 0)
                bass_notes.append((t_s, e_s, float(m_use), vel_b, float(glide_from) if glide_from is not None else None))
        elif sec == "intro" and bar == 0:
            # Subtle filtered heartbeat kick on beat 1 of intro
            t_s = _step_time(bar, 0, beat_s, 0.0)
            _mix_into(kick_stem, kick_sample, int(round(t_s * sr)), gain=0.58, pan=0.0)
            kick_times_s.append(t_s)

        # ---- Snare / Clap + Pre-drop Snare Roll ----
        if sec == "build":
            # Accelerating snare build: 8ths -> 16ths -> 32nds before breath!
            build_steps = [0, 2, 4, 6, 8, 9, 10, 11, 12, 12.5, 13, 13.5, 14]
            for idx_s, step in enumerate(build_steps):
                t_s = _step_time(bar, step, beat_s, 0.0)
                if t_s >= duration_s - 0.08:
                    continue
                ramp = 0.35 + 0.65 * (idx_s / max(1, len(build_steps) - 1))
                _mix_into(snare_stem, snare_sample, int(round(t_s * sr)), gain=ramp * 0.92, pan=0.0)
        elif sec != "intro":
            for step in cfg["snare_steps"]:
                if is_pre_drop_bar and step >= 12:
                    continue
                t_s = _step_time(bar, step, beat_s, swing)
                if t_s >= duration_s - 0.08:
                    continue
                _mix_into(snare_stem, snare_sample, int(round(t_s * sr)), gain=0.95, pan=0.0)

        # ---- Syncopated Perc Rim (Baile / Memphis bounce) ----
        if sec in ("drop", "groove", "climax") and cfg["perc_steps"]:
            for step in cfg["perc_steps"]:
                t_s = _step_time(bar, step, beat_s, swing)
                if t_s >= duration_s - 0.08:
                    continue
                _mix_into(snare_stem, perc_sample, int(round(t_s * sr)), gain=0.45, pan=0.22 if step % 4 == 0 else -0.22)

        # ---- Rapid 16th & 32nd Trap Hi-Hat Rolls ----
        hat_level = 0.42 if sec == "intro" else (0.55 if sec == "build" else 0.66)
        roll_map = dict(cfg["hat_rolls"])
        for step in range(16):
            if is_pre_drop_bar and step >= 14:
                continue
            if step in roll_map and sec not in ("intro",):
                sub_hits = roll_map[step]
                for sub in range(sub_hits):
                    st = step + (sub / float(sub_hits))
                    t_s = _step_time(bar, st, beat_s, 0.0)
                    if t_s >= duration_s - 0.05:
                        continue
                    vel = (0.52 + 0.48 * (sub / max(1, sub_hits - 1))) * hat_level
                    pan = -0.35 + 0.70 * (sub / max(1, sub_hits - 1))
                    _mix_into(hat_stem, hat_closed, int(round(t_s * sr)), gain=vel, pan=pan)
            else:
                # 8th hats in intro, full 16th driving hats on drops/grooves
                if sec == "intro" and step % 2 == 1:
                    continue
                t_s = _step_time(bar, step, beat_s, swing)
                if t_s >= duration_s - 0.05:
                    continue
                is_open = (step in (6, 14)) and sec in ("drop", "climax")
                samp = hat_open if is_open else hat_closed
                accent = 1.0 if step % 4 == 0 else (0.82 if step % 2 == 0 else 0.58)
                pan = 0.18 if step % 2 == 0 else -0.18
                _mix_into(hat_stem, samp, int(round(t_s * sr)), gain=accent * hat_level, pan=pan)

    # ---- Synthesize continuous stems ----
    bass_stem = render_808_bass(
        notes=bass_notes,
        total_samples=total_samples,
        sr=sr,
        drive=float(cfg["bass_drive"]),
        lp_hz=float(cfg["bass_lp"]),
    )
    drone_stem = render_dark_drone(
        total_samples=total_samples,
        root_midi=float(cfg["root_midi"]),
        bpm=bpm,
        sr=sr,
        lp_hz=float(cfg["drone_lp"]),
        level=0.22,
    )
    vhs_stem = render_vhs_texture(
        total_samples=total_samples,
        sr=sr,
        level=float(cfg["vhs_level"]),
        crackle_density=float(cfg["vhs_crackle"]),
        rng=rng,
    )
    fx_stem = render_riser_and_impact(
        total_samples=total_samples,
        drop_times_s=drop_times_s,
        beat_s=beat_s,
        sr=sr,
        rng=rng,
    )

    # Stereo ping-pong slapback on cowbell for wide stadium Phonk depth
    cowbell_wet = _stereo_ping_pong_delay(cowbell_stem, delay_s=beat_s * 0.75, feedback=0.28, wet=0.24, lp_hz=3100.0, sr=sr)
    # Lo-fi warm filter on intro bars of cowbell so the drop opens wide!
    if drop_times_s:
        d1_idx = min(total_samples, int(drop_times_s[0] * sr))
        if d1_idx > 2048:
            cowbell_intro_lp = biquad_filter(cowbell_wet[:d1_idx], "lowpass", 1550.0, sr, q=0.9)
            cowbell_wet[:d1_idx] = cowbell_intro_lp * 0.75 + cowbell_wet[:d1_idx] * 0.25

    # Sidechain ducking from kicks
    sc_bass = _compute_sidechain_env(kick_times_s, total_samples, sr, depth=0.72, release_s=0.115)
    sc_drone = _compute_sidechain_env(kick_times_s, total_samples, sr, depth=0.55, release_s=0.155)
    bass_ducked = bass_stem * sc_bass[:, None]
    drone_ducked = drone_stem * sc_drone[:, None]

    # Sum master bus with Phonk loudness balance
    master = (
        kick_stem * 0.96
        + bass_ducked * 0.92
        + cowbell_wet * 0.78
        + snare_stem * 0.76
        + hat_stem * 0.56
        + drone_ducked * 0.72
        + vhs_stem
        + fx_stem * 0.88
    )

    # Remove any tiny DC offset + gentle master highpass at 26 Hz
    master -= np.mean(master, axis=0, keepdims=True)
    master = biquad_filter(master, "highpass", 26.0, sr, q=0.707)

    # Subtle high-shelf / presence peaking boost for modern crispness
    master = biquad_filter(master, "peaking", 2800.0, sr, q=0.9, gain_db=2.2)

    # Clean fade-in (10ms) and smooth outro fade-out (220ms)
    fade_in_n = min(total_samples, int(0.010 * sr))
    fade_out_n = min(total_samples, int(0.220 * sr))
    if fade_in_n > 1:
        master[:fade_in_n] *= np.linspace(0.0, 1.0, fade_in_n, dtype=np.float32)[:, None]
    if fade_out_n > 1:
        master[-fade_out_n:] *= np.linspace(1.0, 0.0, fade_out_n, dtype=np.float32)[:, None]

    # Analog tape/bus glue saturation + brickwall safety normalization (peak <= 0.94)
    master = np.tanh(master * 1.48) / math.tanh(1.48)
    peak = float(np.max(np.abs(master)))
    if peak > 1e-6:
        master = master * (0.94 / peak)
    master = np.clip(master, -0.99, 0.99).astype(np.float32)

    # Write 48 kHz 16-bit Stereo PCM WAV
    wav_path = Path(wav_path)
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    pcm16 = np.round(master * 32767.0).astype("<i2")
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())

    # ---- Frame-accurate Beat Grid + 24-band FFT Spectrum ----
    num_frames = max(1, int(round(duration_s * fps)))
    spectra = _extract_fft_spectrum(master, num_frames, fps, sr, n_bands=24)
    kick_env = _extract_stem_envelope(kick_stem, num_frames, fps, sr, attack=0.90, release=0.40)
    cowbell_env = _extract_stem_envelope(cowbell_stem, num_frames, fps, sr, attack=0.85, release=0.35)
    snare_env = _extract_stem_envelope(snare_stem, num_frames, fps, sr, attack=0.90, release=0.38)
    bass_env = _extract_stem_envelope(bass_ducked, num_frames, fps, sr, attack=0.75, release=0.28)
    rms_env = _extract_stem_envelope(master, num_frames, fps, sr, attack=0.70, release=0.25)

    frames_data: List[Dict[str, Any]] = []
    for f in range(num_frames):
        t_s = f / fps
        beat_pos = t_s / beat_s
        bar_idx = int(beat_pos // 4.0)
        phase_in_beat = beat_pos - math.floor(beat_pos)
        sec = _section_for_bar(bar_idx, total_bars, drop_bars)

        # Drop impact impulse decaying over ~0.75s
        drop_imp = 0.0
        for dt_drop in drop_times_s:
            delta = t_s - dt_drop
            if -0.02 <= delta < 0.85:
                val = 1.0 if delta <= 0.02 else math.exp(-delta / 0.21)
                if val > drop_imp:
                    drop_imp = val

        frames_data.append(
            {
                "frame": f,
                "time": round(t_s, 4),
                "beat": round(beat_pos, 4),
                "bar": bar_idx,
                "phase_in_beat": round(phase_in_beat, 4),
                "section": sec,
                "kick_energy": kick_env[f],
                "cowbell_energy": cowbell_env[f],
                "snare_energy": snare_env[f],
                "bass_energy": bass_env[f],
                "rms": rms_env[f],
                "drop_impact": round(drop_imp, 4),
                "spectrum": spectra[f],
            }
        )

    master_rms = float(np.sqrt(np.mean(master.astype(np.float64) ** 2)))
    rms_db = round(20.0 * math.log10(master_rms + 1e-9), 2)
    peak_db = round(20.0 * math.log10(float(np.max(np.abs(master))) + 1e-9), 2)

    beat_grid: Dict[str, Any] = {
        "preset": preset_name,
        "name": cfg["name"],
        "style": cfg["style"],
        "bpm": bpm,
        "duration_s": duration_s,
        "fps": fps,
        "sample_rate": sr,
        "num_frames": num_frames,
        "drop_times_s": drop_times_s,
        "audio_stats": {
            "rms_db": rms_db,
            "peak_db": peak_db,
            "peak_linear": round(float(np.max(np.abs(master))), 5),
        },
        "frames": frames_data,
    }

    if beat_grid_path is not None:
        beat_grid_path = Path(beat_grid_path)
        beat_grid_path.parent.mkdir(parents=True, exist_ok=True)
        beat_grid_path.write_text(json.dumps(beat_grid, separators=(",", ":")), encoding="utf-8")

    return beat_grid


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Generate procedural Phonk beat WAV + beat_grid.json")
    parser.add_argument("--preset", choices=sorted(AUDIO_PRESETS), default="drift_tokyo")
    parser.add_argument("--out-wav", type=Path, required=True)
    parser.add_argument("--out-grid", type=Path, default=None)
    parser.add_argument("--duration", type=float, default=None)
    parser.add_argument("--bpm", type=float, default=None)
    parser.add_argument("--fps", type=float, default=30.0)
    args = parser.parse_args()

    grid = generate_phonk_audio(
        preset_name=args.preset,
        wav_path=args.out_wav,
        beat_grid_path=args.out_grid,
        duration_override=args.duration,
        bpm_override=args.bpm,
        fps=args.fps,
    )
    print(
        f"Synthesized {args.preset} -> {args.out_wav} "
        f"({grid['duration_s']}s @ {grid['bpm']} BPM, RMS {grid['audio_stats']['rms_db']} dBFS, "
        f"peak {grid['audio_stats']['peak_db']} dBFS, drops={grid['drop_times_s']})"
    )
