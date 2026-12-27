#!/usr/bin/env python3
"""Spectral, tempo, drum-density & sub-bass envelope analyzer for reference tracks.

Extracts a structured profile JSON from any local WAV/MP3/M4A/MP4 audio track so
`phonk_layers.py --mirror <profile.json>` can mirror its groove, BPM, bass drive,
drum density, and tonal brightness. Pure NumPy + FFmpeg (no external DSP deps).
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
from pathlib import Path
from typing import Any, Dict

import numpy as np

SR = 48000


def decode_audio(path: Path, max_seconds: float = 90.0) -> np.ndarray:
    """Decode input audio/video to stereo float32 PCM at 48 kHz via FFmpeg."""
    cmd = [
        "ffmpeg", "-v", "error", "-nostdin",
        "-i", str(path),
        "-t", f"{max_seconds:.3f}",
        "-vn", "-ac", "2", "-ar", str(SR),
        "-f", "f32le", "pipe:1",
    ]
    raw = subprocess.check_output(cmd)
    arr = np.frombuffer(raw, dtype=np.float32)
    if arr.size < SR * 2:
        raise RuntimeError(f"Audio too short or empty: {path}")
    return arr.reshape(-1, 2)


def analyze_track(path: Path, max_seconds: float = 90.0) -> Dict[str, Any]:
    stereo = decode_audio(path, max_seconds=max_seconds)
    mono = 0.5 * (stereo[:, 0] + stereo[:, 1])
    duration_s = float(mono.shape[0] / SR)

    # STFT framing (hop = 512 samples -> 93.75 fps)
    n_fft = 2048
    hop = 512
    n_frames = max(1, (mono.shape[0] - n_fft) // hop)
    win = np.hanning(n_fft).astype(np.float32)
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / SR)

    sub_mask = (freqs >= 30.0) & (freqs <= 120.0)
    kick_mask = (freqs >= 45.0) & (freqs <= 150.0)
    mid_mask = (freqs >= 250.0) & (freqs <= 2500.0)
    hat_mask = (freqs >= 4500.0) & (freqs <= 14000.0)

    mag_prev = None
    onset_flux = np.zeros(n_frames, dtype=np.float64)
    kick_flux = np.zeros(n_frames, dtype=np.float64)
    hat_flux = np.zeros(n_frames, dtype=np.float64)
    sub_env = np.zeros(n_frames, dtype=np.float64)
    mid_env = np.zeros(n_frames, dtype=np.float64)
    centroids = np.zeros(n_frames, dtype=np.float64)

    for i in range(n_frames):
        seg = mono[i * hop : i * hop + n_fft] * win
        mag = np.abs(np.fft.rfft(seg))
        sub_env[i] = float(np.sqrt(np.mean(mag[sub_mask] ** 2) + 1e-12))
        mid_env[i] = float(np.sqrt(np.mean(mag[mid_mask] ** 2) + 1e-12))
        mag_sum = float(np.sum(mag) + 1e-12)
        centroids[i] = float(np.sum(freqs * mag) / mag_sum)
        if mag_prev is not None:
            diff = np.maximum(0.0, mag - mag_prev)
            onset_flux[i] = float(np.sum(diff))
            kick_flux[i] = float(np.sum(diff[kick_mask]))
            hat_flux[i] = float(np.sum(diff[hat_mask]))
        mag_prev = mag

    # Autocorrelation tempo estimation (search 68..166 BPM)
    fps = SR / hop
    flux_norm = onset_flux - np.mean(onset_flux)
    ac = np.correlate(flux_norm, flux_norm, mode="full")[n_frames - 1 :]
    min_lag = max(1, int(round(fps * 60.0 / 166.0)))
    max_lag = min(len(ac) - 1, int(round(fps * 60.0 / 68.0)))
    lags = np.arange(min_lag, max_lag + 1)
    # Slight perceptual weighting favoring common phonk/chillstep/lofi tempos
    bpms = 60.0 * fps / lags
    scores = ac[lags].copy()
    best_idx = int(np.argmax(scores))
    est_bpm = float(round(bpms[best_idx], 2))

    # Peak picking for kick & hat drum density (hits per bar)
    def count_hits(curve: np.ndarray, thresh_sigma: float = 1.15, min_gap_frames: int = 8) -> float:
        thr = float(np.mean(curve) + thresh_sigma * np.std(curve))
        peaks = 0
        last = -min_gap_frames
        for idx in range(1, len(curve) - 1):
            if idx - last >= min_gap_frames and curve[idx] > thr and curve[idx] >= curve[idx - 1] and curve[idx] >= curve[idx + 1]:
                peaks += 1
                last = idx
        bars = max(1.0, (duration_s * est_bpm / 60.0) / 4.0)
        return float(peaks / bars)

    kicks_per_bar = count_hits(kick_flux, 1.1, max(6, int(fps * 0.10)))
    hats_per_bar = count_hits(hat_flux, 0.9, max(3, int(fps * 0.045)))

    # Resolve classic autocorrelation half-time octave ambiguity on high-energy phonk/trap
    if est_bpm < 92.0 and kicks_per_bar > 6.0 and hats_per_bar > 8.0:
        est_bpm = round(est_bpm * 2.0, 2)
        kicks_per_bar *= 0.5
        hats_per_bar *= 0.5

    # Downsample sub-bass envelope curve to 4 Hz for portable JSON
    step_4hz = max(1, int(round(fps / 4.0)))
    bass_curve = sub_env[::step_4hz]
    bass_peak = float(np.max(bass_curve) + 1e-9)
    bass_curve_norm = [round(float(x / bass_peak), 4) for x in bass_curve[:240]]

    # Global loudness / crest / stereo width
    rms = float(np.sqrt(np.mean(mono ** 2) + 1e-12))
    peak = float(np.max(np.abs(mono)) + 1e-12)
    crest_db = float(20.0 * math.log10(peak / rms))
    mid_sig = 0.5 * (stereo[:, 0] + stereo[:, 1])
    side_sig = 0.5 * (stereo[:, 0] - stereo[:, 1])
    stereo_width_ratio = float(np.sqrt(np.mean(side_sig ** 2) + 1e-12) / (np.sqrt(np.mean(mid_sig ** 2)) + 1e-12))

    sub_to_mid_ratio = float(np.mean(sub_env) / (np.mean(mid_env) + 1e-9))
    avg_centroid_hz = float(np.mean(centroids))

    # Map measured reference features to actionable synthesis adjustments
    recommended_genre = (
        "rain_lofi" if est_bpm < 102.0 and avg_centroid_hz < 1900.0
        else "night_chillstep" if kicks_per_bar < 3.0 and stereo_width_ratio > 0.35
        else "drift_phonk"
    )
    return {
        "source_file": str(path),
        "analyzed_seconds": round(duration_s, 3),
        "estimated_bpm": est_bpm,
        "recommended_preset": recommended_genre,
        "drum_density": {
            "kicks_per_bar": round(kicks_per_bar, 2),
            "hats_per_bar": round(hats_per_bar, 2),
            "hat_density_norm": round(float(np.clip(hats_per_bar / 16.0, 0.25, 1.0)), 3),
        },
        "spectral_metrics": {
            "centroid_hz": round(avg_centroid_hz, 1),
            "sub_to_mid_ratio": round(sub_to_mid_ratio, 3),
            "crest_factor_db": round(crest_db, 2),
            "stereo_side_ratio": round(stereo_width_ratio, 3),
        },
        "mirror_overrides": {
            "bpm": est_bpm,
            "bass_drive_scale": round(float(np.clip(0.8 + 0.22 * sub_to_mid_ratio, 0.85, 1.45)), 3),
            "hat_density": round(float(np.clip(hats_per_bar / 16.0, 0.35, 0.98)), 3),
            "lpf_hz": round(float(np.clip(avg_centroid_hz * 5.2, 8500.0, 17500.0)), 1),
            "stereo_width": round(float(np.clip(1.0 + stereo_width_ratio * 0.9, 1.05, 1.55)), 3),
        },
        "bass_envelope_4hz": bass_curve_norm,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Analyze reference track tempo, drum density & sub-bass curve.")
    ap.add_argument("audio_path", type=Path)
    ap.add_argument("-o", "--output", type=Path, default=None)
    ap.add_argument("--max-seconds", type=float, default=90.0)
    args = ap.parse_args()
    profile = analyze_track(args.audio_path, max_seconds=args.max_seconds)
    text = json.dumps(profile, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text)
        print(f"Wrote reference profile: {args.output}")
    else:
        print(text)


if __name__ == "__main__":
    main()
