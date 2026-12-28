#!/usr/bin/env python3
"""Broadcast-Grade Procedural Stereo Audio Engine for Social Media Videos (ZERO Robotic TTS).

Synthesizes 3 cinema-mastered stereo 48 kHz soundtracks with mono-safe sub-bass (< 120 Hz)
and immediate Frame-0 (0.04-0.08s) acoustic transients:
  1. `phonk_drift_gt3`    — 130 BPM Drift Phonk (808 sub-bass, Memphis minor cowbell hook, trap hats, GT3 wet rain)
  2. `ai_tech_pulse_fox`  — Modern rhythmic tech/documentary pulse + woodland breeze + crisp UI data ticks
  3. `asmr_rain_leaves`   — Lush stereo canopy rain + Minnaert broadleaf water-droplet plinks + mountain creek
"""

from __future__ import annotations

import math
import wave
from pathlib import Path
from typing import Tuple

import numpy as np


def _write_stereo_wav(path: Path, L: np.ndarray, R: np.ndarray, sr: int = 48000) -> Path:
    n = len(L)
    fi = min(int(0.03 * sr), n)
    fo = min(int(0.65 * sr), n)
    L[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    R[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    L[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
    R[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
    peak = max(float(np.max(np.abs(L))), float(np.max(np.abs(R))), 1e-6)
    scale = 0.80 / peak
    stereo = np.stack([L * scale, R * scale], axis=1)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return path


def synth_phonk_drift_gt3(duration_sec: float, sr: int = 48000, seed: int = 808) -> Tuple[np.ndarray, np.ndarray]:
    """130 BPM Drift Phonk + Wet-Asphalt GT3 Supercar engine & rain shimmer (mono-safe 808 sub)."""
    n = int(sr * duration_sec)
    rng = np.random.default_rng(seed)
    L = np.zeros(n, dtype=np.float32)
    R = np.zeros(n, dtype=np.float32)
    bpm = 130.0
    step_s = 60.0 / bpm / 4.0  # 16th-note grid

    # 1. Atmospheric rain tire-hiss stereo bed
    wL = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(11, dtype=np.float32) / 11.0, mode="same")
    wR = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(11, dtype=np.float32) / 11.0, mode="same")
    L += wL * 0.065
    R += wR * 0.065

    # 2. Flat-six GT3 engine harmonic sweep (glides cleanly through 2 upshifts!)
    t = np.arange(n, dtype=np.float32) / sr
    rpm_curve = np.where(t < 5.0, 150.0 + 26.0 * t, np.where(t < 10.0, 190.0 + 30.0 * (t - 5.0), 220.0 + 28.0 * (t - 10.0)))
    phase_eng = np.cumsum(2.0 * np.pi * rpm_curve / sr)
    eng = (0.35 * np.sin(phase_eng) + 0.25 * np.sin(1.5 * phase_eng) + 0.16 * np.sin(3.0 * phase_eng)) * 0.11
    L += eng.astype(np.float32)
    R += eng.astype(np.float32)

    # 3. 16th-note Drift Phonk drum & iconic Memphis minor 808 cowbell melody
    # E Phrygian / minor cowbell motif (Hz)
    cowbell_pat = [
        659.25, 0, 783.99, 0, 659.25, 0, 622.25, 659.25,
        0, 523.25, 0, 587.33, 659.25, 0, 493.88, 0,
    ]
    kick_steps = {0, 3, 6, 8, 10, 14}
    snare_steps = {4, 12}

    total_steps = int(duration_sec / step_s)
    for st in range(total_steps):
        idx = int(st * step_s * sr)
        m = st % 16
        # Frame-0 punchy 808 sub-kick (mono-safe < 120 Hz -> identical L & R!)
        if m in kick_steps:
            klen = min(int(0.28 * sr), n - idx)
            if klen > 32:
                tk = np.arange(klen, dtype=np.float32) / sr
                f_k = 46.0 + 115.0 * np.exp(-tk * 32.0)
                ph_k = np.cumsum(2.0 * np.pi * f_k / sr)
                kick = np.tanh(np.sin(ph_k) * 2.2) * np.exp(-tk * 7.5) * 0.52
                L[idx : idx + klen] += kick
                R[idx : idx + klen] += kick

        # Crisp Memphis snare/clap
        if m in snare_steps:
            slen = min(int(0.14 * sr), n - idx)
            if slen > 32:
                ts = np.arange(slen, dtype=np.float32) / sr
                sn = (rng.standard_normal(slen).astype(np.float32) * 0.65 + np.sin(2 * np.pi * 195 * ts) * 0.35) * np.exp(-ts * 24.0) * 0.36
                L[idx : idx + slen] += sn * 0.96
                R[idx : idx + slen] += sn * 1.04

        # Tight 16th trap hi-hats (alternating stereo width)
        hlen = min(int(0.045 * sr), n - idx)
        if hlen > 16:
            th = np.arange(hlen, dtype=np.float32) / sr
            raw_h = rng.standard_normal(hlen).astype(np.float32)
            hp = raw_h - np.convolve(raw_h, np.ones(4, dtype=np.float32) / 4.0, mode="same")
            hat = hp * np.exp(-th * (48.0 if m % 2 == 0 else 75.0)) * (0.15 if m % 2 == 0 else 0.09)
            pan = 0.38 if (m % 4 < 2) else 0.62
            L[idx : idx + hlen] += hat * (1.0 - pan) * 1.4
            R[idx : idx + hlen] += hat * pan * 1.4

        # Iconic metallic 808 Phonk cowbell hook (dual inharmonic square/FM oscillators)
        freq = cowbell_pat[m]
        if freq > 0:
            clen = min(int(0.20 * sr), n - idx)
            if clen > 32:
                tc = np.arange(clen, dtype=np.float32) / sr
                # 808 cowbell ratio 1.0 : 1.483 band-shaped metallic ring
                cb = (np.tanh(np.sin(2 * np.pi * freq * tc) * 2.5) + 0.75 * np.tanh(np.sin(2 * np.pi * (freq * 1.483) * tc) * 2.2))
                cb *= np.exp(-tc * 15.0) * (1.0 - np.exp(-tc * 600.0)) * 0.24
                pan_c = 0.42 + 0.16 * math.sin(st * 0.5)
                L[idx : idx + clen] += cb * (1.0 - pan_c) * 1.4
                R[idx : idx + clen] += cb * pan_c * 1.4

    return L, R


def synth_ai_tech_pulse_fox(duration_sec: float, sr: int = 48000, seed: int = 4242) -> Tuple[np.ndarray, np.ndarray]:
    """Modern documentary pulse + warm woodland breeze + crisp UI metric-reveal clicks (mono-safe low end)."""
    n = int(sr * duration_sec)
    rng = np.random.default_rng(seed)
    t = np.arange(n, dtype=np.float32) / sr
    L = np.zeros(n, dtype=np.float32)
    R = np.zeros(n, dtype=np.float32)

    # 1. Soft woodland breeze stereo bed
    bL = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(45, dtype=np.float32) / 45.0, mode="same")
    bR = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(45, dtype=np.float32) / 45.0, mode="same")
    env_b = 0.65 + 0.35 * np.sin(2 * np.pi * 0.14 * t)
    L += bL * env_b * 0.18
    R += bR * env_b * 0.18

    # 2. Warm analog documentary chord pad (D minor 9 -> F major 7 -> G add9 -> A minor)
    chords = [
        (73.42, [220.0, 261.63, 329.63, 392.0]),
        (87.31, [220.0, 261.63, 329.63, 440.0]),
        (98.00, [246.94, 293.66, 392.0, 440.0]),
        (110.0, [220.0, 261.63, 329.63, 493.88]),
    ]
    seg_s = duration_sec / len(chords)
    for ci, (bass_f, notes) in enumerate(chords):
        i0 = int(ci * seg_s * sr)
        i1 = min(n, int((ci + 1) * seg_s * sr))
        tt = np.arange(i1 - i0, dtype=np.float32) / sr
        fade = np.sin(np.pi * np.clip(tt / max(seg_s, 0.1), 0.0, 1.0)) ** 0.45
        # Mono-safe bass pulse (< 120 Hz)
        bass = np.sin(2 * np.pi * bass_f * tt) * (0.65 + 0.35 * np.sin(2 * np.pi * 2.0 * tt)) * fade * 0.24
        L[i0:i1] += bass
        R[i0:i1] += bass
        for ni, nf in enumerate(notes):
            pan = 0.25 + 0.50 * (ni / max(1, len(notes) - 1))
            pad = np.sin(2 * np.pi * nf * tt + ni) * fade * 0.08
            L[i0:i1] += pad * (1.0 - pan) * 1.35
            R[i0:i1] += pad * pan * 1.35

    # 3. Crisp rhythmic documentary pulse + Frame-0 transient at t=0.05s + scene-cut metric ticks
    pulse_times = [0.05] + [i * 0.5 for i in range(1, int(duration_sec * 2))]
    for pi, pt in enumerate(pulse_times):
        idx = int(pt * sr)
        plen = min(int(0.08 * sr), n - idx)
        if plen < 16:
            continue
        tp = np.arange(plen, dtype=np.float32) / sr
        if pi % 2 == 0:
            # Warm low wood/sub pulse
            sig = np.sin(2 * np.pi * (95.0 + 60.0 * np.exp(-tp * 45.0)) * tp) * np.exp(-tp * 26.0) * 0.30
            L[idx : idx + plen] += sig
            R[idx : idx + plen] += sig
        else:
            # Subtle crystalline tech tick
            sig = np.sin(2 * np.pi * 1320.0 * tp) * np.exp(-tp * 65.0) * 0.12
            L[idx : idx + plen] += sig * 0.7
            R[idx : idx + plen] += sig * 1.2

    return L, R


def synth_asmr_rain_leaves(duration_sec: float, sr: int = 48000, seed: int = 2026) -> Tuple[np.ndarray, np.ndarray]:
    """Lush stereo canopy rain + crystal broadleaf droplet plinks + flowing Fernwater brook."""
    n = int(sr * duration_sec)
    rng = np.random.default_rng(seed)
    t = np.arange(n, dtype=np.float32) / sr

    def pink(s_off: int) -> np.ndarray:
        r = np.random.default_rng(seed + s_off)
        w = r.standard_normal(n).astype(np.float32)
        return (
            0.25 * np.convolve(w, np.ones(5, dtype=np.float32) / 5.0, mode="same")
            + 0.42 * np.convolve(w, np.ones(23, dtype=np.float32) / 23.0, mode="same")
            + 0.55 * np.convolve(w, np.ones(91, dtype=np.float32) / 91.0, mode="same")
        )

    rain_L = pink(1)
    rain_R = pink(2)
    brook = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(55, dtype=np.float32) / 55.0, mode="same") * 0.45
    L = rain_L * (0.34 + 0.08 * np.sin(2 * np.pi * 0.12 * t)) + brook * 0.75
    R = rain_R * (0.34 + 0.08 * np.sin(2 * np.pi * 0.14 * t + 0.9)) + np.roll(brook, 120) * 0.75

    # Crisp broadleaf droplet impacts (anchored at t=0.06s for instant Frame-0 audio!)
    drops = rng.uniform(0.06, max(0.3, duration_sec - 0.12), size=int(duration_sec * 8.0))
    drops[0] = 0.06
    for dt in drops:
        idx = int(dt * sr)
        dlen = min(int(0.06 * sr), n - idx)
        if dlen < 24:
            continue
        td = np.arange(dlen, dtype=np.float32) / sr
        f0 = float(rng.uniform(720.0, 2350.0))
        chirp = f0 * (1.0 + 0.38 * (td / 0.06))
        sig = np.sin(2.0 * np.pi * chirp * td) * np.exp(-td * float(rng.uniform(55.0, 110.0))) * float(rng.uniform(0.06, 0.16))
        pan = float(rng.uniform(0.15, 0.85))
        L[idx : idx + dlen] += sig * (1.0 - pan) * 1.4
        R[idx : idx + dlen] += sig * pan * 1.4

    return L, R


def generate_audio_track(style: str, duration_sec: float, out_wav: Path, sr: int = 48000) -> Path:
    if style == "phonk_drift_gt3":
        L, R = synth_phonk_drift_gt3(duration_sec, sr=sr)
    elif style == "ai_tech_pulse_fox":
        L, R = synth_ai_tech_pulse_fox(duration_sec, sr=sr)
    elif style == "asmr_rain_leaves":
        L, R = synth_asmr_rain_leaves(duration_sec, sr=sr)
    else:
        raise ValueError(f"Unknown audio style: {style}")
    return _write_stereo_wav(out_wav, L, R, sr=sr)
