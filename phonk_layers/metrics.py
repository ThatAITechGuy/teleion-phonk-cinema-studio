#!/usr/bin/env python3
"""
Pure-NumPy Audio Setpoint Similarity Metrics for Phonk Recreation & Mutation.

Measures 5 orthogonal acoustic dimensions between a candidate mix and a target setpoint:
  1. Beat-grid alignment   (tempo-locked pulse energy & phase correlation)
  2. Onset envelope corr   (spectral-flux onset envelope Pearson correlation)
  3. Spectral centroid/tilt(brightness & dark-Phonk spectral slope matching)
  4. Band-energy & MFCC    (8 log-band energy profile + 13-coeff Mel-DCT MFCC cosine/L2)
  5. Dynamics & punch      (crest factor, RMS loudness, stereo correlation match)
"""

from __future__ import annotations

import math
from typing import Dict, Any

import numpy as np

SR = 48000


def _stft_mag(mono: np.ndarray, n_fft: int = 2048, hop: int = 512) -> np.ndarray:
    n = len(mono)
    if n < n_fft:
        mono = np.pad(mono, (0, n_fft - n))
    n_frames = 1 + (len(mono) - n_fft) // hop
    idx = np.arange(n_fft)[None, :] + (np.arange(n_frames) * hop)[:, None]
    frames = mono[idx] * np.hanning(n_fft)[None, :]
    return np.abs(np.fft.rfft(frames, axis=1)).astype(np.float64)


def _mel_filterbank(n_fft: int, sr: int, n_mels: int = 26, fmin: float = 35.0, fmax: float = 16000.0) -> np.ndarray:
    def hz_to_mel(f): return 2595.0 * np.log10(1.0 + f / 700.0)
    def mel_to_hz(m): return 700.0 * (10.0 ** (m / 2595.0) - 1.0)
    mels = np.linspace(hz_to_mel(fmin), hz_to_mel(fmax), n_mels + 2)
    hz = mel_to_hz(mels)
    bins = np.floor((n_fft + 1) * hz / sr).astype(int)
    fb = np.zeros((n_mels, n_fft // 2 + 1), dtype=np.float64)
    for i in range(n_mels):
        l, c, r = bins[i], bins[i + 1], bins[i + 2]
        if c > l:
            fb[i, l:c] = (np.arange(l, c) - l) / max(1, c - l)
        if r > c:
            fb[i, c:r] = (r - np.arange(c, r)) / max(1, r - c)
    return fb


def _dct_ii(x: np.ndarray, n_coeffs: int = 13) -> np.ndarray:
    m = x.shape[-1]
    k = np.arange(n_coeffs)[:, None]
    n = np.arange(m)[None, :]
    basis = np.cos(math.pi / m * (n + 0.5) * k)
    return x @ basis.T


def extract_features(stereo: np.ndarray, bpm: float, sr: int = SR) -> Dict[str, Any]:
    mono = np.mean(stereo, axis=1).astype(np.float64) if stereo.ndim == 2 else stereo.astype(np.float64)
    n_fft, hop = 2048, 512
    mag = _stft_mag(mono, n_fft=n_fft, hop=hop)
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)
    frame_rate = sr / hop

    # 1. Half-wave rectified spectral flux onset envelope
    diff = np.maximum(0.0, np.diff(mag, axis=0, prepend=mag[:1]))
    onset = np.sum(diff, axis=1)
    onset = onset / (np.max(onset) + 1e-9)

    # Beat-grid pulse alignment at 16th-note & quarter-note grid for nominal BPM
    t_frames = np.arange(len(onset)) / frame_rate
    beat_hz = bpm / 60.0
    # Soft Gaussian pulse train on beat & 16th grid
    grid_quarter = np.exp(-0.5 * ((np.sin(math.pi * beat_hz * t_frames)) / 0.14) ** 2)
    grid_16th = np.exp(-0.5 * ((np.sin(math.pi * beat_hz * 4.0 * t_frames)) / 0.18) ** 2)
    grid = 0.65 * grid_quarter + 0.35 * grid_16th
    # Measure energy concentration on beat grid
    beat_align = float(np.dot(onset, grid) / (np.linalg.norm(onset) * np.linalg.norm(grid) + 1e-9))

    # 2. Spectral centroid (Hz) & spectral tilt (dB/octave across 80..12000 Hz)
    mag_sum = np.sum(mag, axis=1) + 1e-9
    centroid_frames = np.sum(mag * freqs[None, :], axis=1) / mag_sum
    mean_spec = np.mean(mag, axis=0) + 1e-9
    mask = (freqs >= 80.0) & (freqs <= 12000.0)
    log_f = np.log2(freqs[mask])
    db_s = 20.0 * np.log10(mean_spec[mask])
    slope, _ = np.polyfit(log_f, db_s, 1)

    # 3. 8-band logarithmic energy distribution (normalized)
    edges = [30, 75, 160, 380, 900, 2200, 5000, 10000, 18000]
    power = mean_spec ** 2
    bands = []
    for a, b in zip(edges[:-1], edges[1:]):
        bm = (freqs >= a) & (freqs < b)
        bands.append(float(np.sum(power[bm])))
    bands_arr = np.array(bands, dtype=np.float64)
    bands_arr = bands_arr / (np.sum(bands_arr) + 1e-12)

    # 4. 13-coefficient MFCC mean + std
    fb = _mel_filterbank(n_fft, sr, n_mels=26)
    mel_e = np.log(np.maximum(1e-8, (mag ** 2) @ fb.T))
    mfcc = _dct_ii(mel_e, n_coeffs=13)
    mfcc_mean = np.mean(mfcc, axis=0)
    mfcc_std = np.std(mfcc, axis=0)

    # 5. Dynamics & stereo width
    rms = float(np.sqrt(np.mean(mono ** 2)) + 1e-9)
    peak = float(np.percentile(np.abs(mono), 99.5) + 1e-9)
    crest_db = 20.0 * math.log10(peak / rms)
    if stereo.ndim == 2:
        mid = 0.5 * (stereo[:, 0] + stereo[:, 1])
        side = 0.5 * (stereo[:, 0] - stereo[:, 1])
        stereo_width = float(np.sqrt(np.mean(side ** 2)) / (np.sqrt(np.mean(mid ** 2)) + 1e-9))
    else:
        stereo_width = 0.0

    return {
        "onset": onset,
        "beat_align": beat_align,
        "centroid_hz": float(np.mean(centroid_frames)),
        "centroid_std": float(np.std(centroid_frames)),
        "spectral_tilt": float(slope),
        "band_energy": bands_arr,
        "mfcc_mean": mfcc_mean,
        "mfcc_std": mfcc_std,
        "rms_db": float(20.0 * math.log10(rms)),
        "crest_db": float(crest_db),
        "stereo_width": stereo_width,
    }


def _cosine_sim(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


def compare_to_setpoint(cand_feat: Dict[str, Any], ref_feat: Dict[str, Any]) -> Dict[str, float]:
    """Compute [0..100] composite setpoint similarity score and per-metric sub-scores."""
    # 1. Beat-grid alignment similarity (0..100)
    beat_diff = abs(cand_feat["beat_align"] - ref_feat["beat_align"])
    beat_grid_score = 100.0 * math.exp(-beat_diff * 4.5) * min(1.0, cand_feat["beat_align"] / max(0.25, ref_feat["beat_align"] * 0.85))

    # 2. Onset envelope correlation (align lengths)
    o1, o2 = cand_feat["onset"], ref_feat["onset"]
    m = min(len(o1), len(o2))
    a, b = o1[:m] - np.mean(o1[:m]), o2[:m] - np.mean(o2[:m])
    corr = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))
    # Also compute lag-tolerant max correlation within +/- 4 frames (~40ms) for groove lock
    best_corr = corr
    for lag in (-3, -2, -1, 1, 2, 3):
        if lag > 0:
            c = _cosine_sim(a[lag:], b[:-lag])
        else:
            c = _cosine_sim(a[:lag], b[-lag:])
        if c > best_corr:
            best_corr = c
    onset_corr_score = float(np.clip((0.65 * corr + 0.35 * best_corr + 0.1) / 1.1, 0.0, 1.0) * 100.0)

    # 3. Spectral centroid & tilt similarity
    c_err = abs(cand_feat["centroid_hz"] - ref_feat["centroid_hz"]) / max(200.0, ref_feat["centroid_hz"])
    tilt_err = abs(cand_feat["spectral_tilt"] - ref_feat["spectral_tilt"]) / 4.5
    spectral_score = 100.0 * (0.55 * math.exp(-c_err * 2.4) + 0.45 * math.exp(-tilt_err * 1.4))

    # 4. 8-band energy & 13-coeff MFCC distance
    band_l1 = float(np.sum(np.abs(cand_feat["band_energy"] - ref_feat["band_energy"])))
    band_score = 100.0 * math.exp(-band_l1 * 2.2)
    mfcc_dist = float(np.linalg.norm(cand_feat["mfcc_mean"][1:] - ref_feat["mfcc_mean"][1:]) / (np.linalg.norm(ref_feat["mfcc_mean"][1:]) + 1e-6))
    mfcc_cos = max(0.0, _cosine_sim(cand_feat["mfcc_mean"][1:], ref_feat["mfcc_mean"][1:]))
    mfcc_score = 100.0 * (0.55 * math.exp(-mfcc_dist * 1.9) + 0.45 * mfcc_cos)
    mfcc_band_score = 0.50 * band_score + 0.50 * mfcc_score

    # 5. Dynamics & stereo width match
    crest_err = abs(cand_feat["crest_db"] - ref_feat["crest_db"]) / 5.0
    width_err = abs(cand_feat["stereo_width"] - ref_feat["stereo_width"]) / 0.35
    dynamics_score = 100.0 * (0.60 * math.exp(-crest_err * 1.5) + 0.40 * math.exp(-width_err * 1.4))

    total = (
        0.22 * beat_grid_score
        + 0.24 * onset_corr_score
        + 0.20 * spectral_score
        + 0.24 * mfcc_band_score
        + 0.10 * dynamics_score
    )
    return {
        "total": round(float(total), 2),
        "beat_grid": round(float(beat_grid_score), 2),
        "onset_corr": round(float(onset_corr_score), 2),
        "spectral": round(float(spectral_score), 2),
        "mfcc_band": round(float(mfcc_band_score), 2),
        "dynamics": round(float(dynamics_score), 2),
        "centroid_hz": round(cand_feat["centroid_hz"], 1),
        "tilt_db_oct": round(cand_feat["spectral_tilt"], 2),
        "crest_db": round(cand_feat["crest_db"], 2),
    }
