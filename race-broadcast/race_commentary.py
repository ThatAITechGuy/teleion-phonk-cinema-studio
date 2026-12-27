#!/usr/bin/env python3
"""
Synthesize a synced 45-second stereo Motorsport Race Broadcast Audio Master (Zero-TTS Architecture):
  1) Procedural cross-plane NASCAR V8 + high-rev Ferrari V12 engine bed with upshifts,
     downshift crackles, Doppler pass-bys, tire scrub & stadium crowd roar (pure NumPy)
  2) Default `diegetic` mode (ZERO robotic voice synthesis):
     Broadcast telemetry chyrons + procedural tension/chyron transition cues + <= 2-line SRT captions
  3) Optional `human-wav` mode (`--human-wav <recorded_voice.wav>`):
     Mixes a real recorded human commentary WAV with broadcast EQ, true-peak limiting,
     and smooth ~6 dB sidechain engine ducking
  4) Outputs:
     - race_broadcast_audio.m4a (45.0s, 48 kHz stereo AAC, +faststart)
     - commentary_script.json (timed broadcast chyrons synced to Open.html HUD ticker)
     - race_broadcast_captions.en.srt (broadcast <= 2-line, <= 42 chars/line, <= 150 WPM captions)
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Sequence

import numpy as np

ROOT = Path(__file__).resolve().parent
SR = 48000
DURATION = 45.0
N_SAMPLES = int(SR * DURATION)

# Broadcast telemetry chyron cues: strictly <= 2 lines, <= 42 chars/line, <= 150 WPM, Frame-0 immediate stakes
BROADCAST_CHYRON_CUES: list[tuple[float, float, str, str, str]] = [
    (
        0.4, 5.4, "LEAD",
        "GREEN FLAG · NIGHT RELAY GP",
        "Ferrari #51 battles Cup #24 off line.",
    ),
    (
        7.6, 13.2, "LEAD",
        "31° HIGH BANKING · DRAFT BATTLE",
        "Pier Guidi #51 dives low on Byron #24.",
    ),
    (
        15.8, 21.4, "ANALYST",
        "TELEMETRY · 204 MPH SLIPSTREAM",
        "Carbon rotors glow white-hot into apex.",
    ),
    (
        23.6, 29.2, "LEAD",
        "THREE-WIDE · APEX OVERTAKE",
        "Kubica #83 splits Elliott and Logano.",
    ),
    (
        31.2, 36.6, "ANALYST",
        "SECTOR 2 PURPLE · 0.08s GAP",
        "Aero downforce meets raw V8 torque.",
    ),
    (
        37.6, 43.6, "LEAD",
        "FINAL SPRINT · CHECKERED STRIPE",
        "Bumper to diffuser across the line.",
    ),
]


def _fmt_srt_time(seconds: float) -> str:
    ms = int(round(max(0.0, seconds) * 1000.0))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def export_chyron_srt(srt_path: Path, cues: Sequence[tuple[float, float, str, str, str]] = BROADCAST_CHYRON_CUES) -> None:
    """Write broadcast-compliant <= 2-line SRT captions (<= 42 chars/line, <= 150 WPM)."""
    blocks: list[str] = []
    for idx, (t0, t1, _speaker, line1, line2) in enumerate(cues, start=1):
        l1 = line1.strip()[:42]
        l2 = line2.strip()[:42]
        blocks.append(f"{idx}\n{_fmt_srt_time(t0)} --> {_fmt_srt_time(t1)}\n{l1}\n{l2}\n")
    srt_path.write_text("\n".join(blocks), encoding="utf-8")


def load_wav_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        nch = w.getnchannels()
        sw = w.getsampwidth()
        sr = w.getframerate()
        raw = w.readframes(w.getnframes())
    assert sw == 2 and sr == SR, f"Unexpected wav format: sr={sr}, sw={sw}"
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if nch > 1:
        data = data.reshape(-1, nch).mean(axis=1)
    return data


def load_human_commentary_wav(human_wav: Path, tmpdir: Path) -> np.ndarray:
    """Ingest and broadcast-EQ a real recorded human commentary WAV (highpass 130 Hz, presence lift, limiter)."""
    if not human_wav.is_file():
        raise FileNotFoundError(f"Human commentary WAV not found: {human_wav}")
    processed_wav = tmpdir / "human_commentary_48k.wav"
    subprocess.run(
        [
            "ffmpeg", "-nostdin", "-y", "-v", "error", "-threads", "2",
            "-i", str(human_wav),
            "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
            "-af", (
                "highpass=f=130,"
                "equalizer=f=2800:t=q:w=1.4:g=3.2,"
                "acompressor=threshold=-18dB:ratio=3.5:attack=8:release=140,"
                "alimiter=limit=0.89"
            ),
            str(processed_wav),
        ],
        check=True,
    )
    return load_wav_mono(processed_wav)


def synth_engine_and_crowd_bed() -> np.ndarray:
    """Pure NumPy stereo engine & crowd soundscape (NASCAR V8 + Ferrari V12 + Doppler + Crowd)."""
    t = np.arange(N_SAMPLES, dtype=np.float64) / SR
    rng = np.random.default_rng(2026)

    # Dynamic race RPM profile across straightaways, upshifts, and corner braking zones
    lap_phase = (t % 11.25) / 11.25  # 4 action cycles in 45s
    braking = np.clip((lap_phase - 0.70) / 0.14, 0.0, 1.0) * np.clip((0.92 - lap_phase) / 0.10, 0.0, 1.0)
    gear_sweep = (lap_phase * 5.0) % 1.0
    v8_rpm = 5600.0 + 2800.0 * (0.45 + 0.55 * gear_sweep) - 2400.0 * braking
    v12_rpm = 6400.0 + 2750.0 * (0.42 + 0.58 * ((lap_phase * 6.0 + 0.25) % 1.0)) - 2200.0 * braking

    # Cross-plane NASCAR V8 fundamental + rich sub-rumble harmonics (mono-safe sub-bass)
    v8_f = (v8_rpm / 60.0) * 2.0
    v8_ph = 2.0 * math.pi * np.cumsum(v8_f) / SR
    v8 = (
        0.48 * np.sin(v8_ph * 0.5)
        + 0.42 * np.sin(v8_ph)
        + 0.34 * np.sin(v8_ph * 1.5 + 0.4)
        + 0.28 * np.sin(v8_ph * 2.0)
        + 0.18 * np.sin(v8_ph * 3.0)
        + 0.12 * np.sin(v8_ph * 4.0)
    )
    v8 = np.tanh(v8 * 1.65) * 0.42

    # High-rev Ferrari V12 wail (screaming harmonic brilliance)
    v12_f = (v12_rpm / 60.0) * 6.0
    v12_ph = 2.0 * math.pi * np.cumsum(v12_f) / SR
    v12 = (
        0.35 * np.sin(v12_ph * 0.5)
        + 0.52 * np.sin(v12_ph)
        + 0.36 * np.sin(v12_ph * 2.0)
        + 0.22 * np.sin(v12_ph * 3.0)
        + 0.10 * np.sin(v12_ph * 4.0)
    )
    v12 = np.tanh(v12 * 1.35) * 0.34

    # Trackside Doppler pack pass-by swells every ~7.5 seconds
    pass_l = np.zeros(N_SAMPLES, dtype=np.float64)
    pass_r = np.zeros(N_SAMPLES, dtype=np.float64)
    for pt in [3.5, 11.0, 18.8, 26.2, 34.0, 41.2]:
        dt_p = t - pt
        env = np.exp(-0.5 * (dt_p / 0.58) ** 2)
        pan = 0.5 + 0.48 * np.tanh(dt_p * 2.4)
        doppler = 1.0 - 0.16 * np.tanh(dt_p * 3.0)
        p_ph = 2.0 * math.pi * np.cumsum(420.0 * doppler) / SR
        whoosh = (np.sin(p_ph) * 0.55 + np.sin(p_ph * 2.0) * 0.35 + rng.normal(0, 0.22, N_SAMPLES)) * env * 0.32
        pass_l += whoosh * (1.0 - pan)
        pass_r += whoosh * pan

    # Filtered pink-ish stadium crowd & track air bed
    white = rng.normal(0.0, 1.0, N_SAMPLES)
    freqs = np.fft.rfftfreq(N_SAMPLES, 1.0 / SR)
    spec = np.fft.rfft(white)
    crowd_filt = (1.0 / np.maximum(freqs, 40.0) ** 0.55) * np.exp(-((freqs - 950.0) / 1400.0) ** 2)
    crowd = np.fft.irfft(spec * crowd_filt, n=N_SAMPLES)
    crowd = crowd / (np.max(np.abs(crowd)) + 1e-9) * (0.14 + 0.08 * np.sin(2.0 * math.pi * t / 15.0) ** 2)

    # Stereo placement: V8 slightly left-center, V12 slightly right-center, Doppler sweeping wide
    left = v8 * 0.64 + v12 * 0.44 + pass_l + crowd
    right = v8 * 0.48 + v12 * 0.66 + pass_r + crowd * 0.95
    return np.stack([left, right], axis=1).astype(np.float32)


def synth_broadcast_tension_cues(
    cues: Sequence[tuple[float, float, str, str, str]] = BROADCAST_CHYRON_CUES,
) -> np.ndarray:
    """Synthesize crisp broadcast telemetry chyron stings & final-sprint harmonic tension bed (zero TTS)."""
    t = np.arange(N_SAMPLES, dtype=np.float64) / SR
    left = np.zeros(N_SAMPLES, dtype=np.float64)
    right = np.zeros(N_SAMPLES, dtype=np.float64)

    # Immediate Frame-0 green-flag telemetry pulse (0.04s) + crisp chyron arrival chimes
    hit_times = [0.04] + [c[0] for c in cues]
    for idx, ht in enumerate(hit_times):
        s0 = max(0, int(ht * SR))
        dur_s = 0.42 if idx == 0 else 0.32
        s1 = min(N_SAMPLES, s0 + int(dur_s * SR))
        if s1 <= s0:
            continue
        lt = np.arange(s1 - s0, dtype=np.float64) / SR
        env = np.exp(-lt * 13.0) * np.minimum(1.0, lt / 0.008)
        base_hz = 523.25 if idx % 2 == 0 else 659.25  # C5 / E5 clean broadcast chime
        chime = (
            0.55 * np.sin(2.0 * math.pi * base_hz * lt)
            + 0.30 * np.sin(2.0 * math.pi * (base_hz * 1.5) * lt)
            + 0.25 * np.sin(2.0 * math.pi * (95.0 * np.exp(-lt * 6.0)) * lt)
        ) * env * (0.20 if idx == 0 else 0.13)
        pan_l = 0.56 if idx % 2 == 0 else 0.44
        left[s0:s1] += chime * pan_l
        right[s0:s1] += chime * (1.0 - pan_l)

    # Subtle pulsing broadcast tension sub-pulse & final-sprint riser (36.5s..44.5s)
    bpm = 136.0
    beat_phase = (t * (bpm / 60.0)) % 1.0
    pulse_env = np.exp(-beat_phase * 9.5) * (0.06 + 0.07 * np.clip((t - 22.0) / 20.0, 0.0, 1.0))
    pulse = np.sin(2.0 * math.pi * 68.0 * t) * pulse_env

    riser_env = np.clip((t - 36.5) / 6.5, 0.0, 1.0) * np.clip((44.6 - t) / 0.8, 0.0, 1.0)
    riser_f = 130.81 * (1.0 + 0.5 * np.clip((t - 36.5) / 7.5, 0.0, 1.0))
    riser_ph = 2.0 * math.pi * np.cumsum(riser_f) / SR
    riser = (0.5 * np.sin(riser_ph) + 0.35 * np.sin(riser_ph * 2.0)) * riser_env * 0.10

    left += pulse + riser * 0.96
    right += pulse + riser * 1.04
    return np.stack([left, right], axis=1).astype(np.float32)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(
        description="Build 45s zero-TTS motorsport broadcast audio master, telemetry chyrons JSON, and <= 2-line SRT."
    )
    ap.add_argument(
        "--audio-mode",
        choices=("diegetic", "human-wav"),
        default="diegetic",
        help="Default `diegetic`: engines + crowd + procedural broadcast tension cues (zero TTS). Use `human-wav` with --human-wav.",
    )
    ap.add_argument(
        "--human-wav",
        "--narration-wav",
        dest="human_wav",
        type=Path,
        default=None,
        help="Optional real recorded human commentary WAV file (enables human-wav mix with sidechain engine ducking).",
    )
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT,
        help="Output directory for M4A, commentary_script.json, and SRT captions (default: script directory).",
    )
    return ap.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    audio_mode = "human-wav" if args.human_wav is not None else args.audio_mode
    if audio_mode == "human-wav" and args.human_wav is None:
        raise SystemExit("Error: --human-wav <recorded_voice.wav> is required when --audio-mode human-wav.")

    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    bed = synth_engine_and_crowd_bed()
    tension_cues = synth_broadcast_tension_cues(BROADCAST_CHYRON_CUES)

    if audio_mode == "human-wav" and args.human_wav is not None:
        voice_track = np.zeros(N_SAMPLES, dtype=np.float32)
        with tempfile.TemporaryDirectory(prefix="race_human_vo_") as td:
            clip = load_human_commentary_wav(args.human_wav.resolve(), Path(td))
            n_copy = min(N_SAMPLES, len(clip))
            voice_track[:n_copy] = clip[:n_copy]

        # Smooth ~6 dB broadcast sidechain ducking under real human commentary
        win = max(1, int(SR * 0.14))
        kernel = np.ones(win, dtype=np.float32) / win
        smooth_env = np.convolve(np.abs(voice_track), kernel, mode="same")
        duck = 1.0 - 0.52 * np.clip(smooth_env * 8.0, 0.0, 1.0)

        mix = np.empty_like(bed)
        mix[:, 0] = bed[:, 0] * duck * 0.68 + tension_cues[:, 0] * duck * 0.70 + voice_track * 0.94
        mix[:, 1] = bed[:, 1] * duck * 0.68 + tension_cues[:, 1] * duck * 0.70 + voice_track * 0.94
    else:
        mix = bed * 0.84 + tension_cues * 0.88

    # Gentle broadcast limiter (<= -1.0 dBTP ceiling) + immediate Frame-0 audio entry (0.25s ramp from 0.28 gain)
    mix = np.tanh(mix * 1.10) * 0.88
    in_n = int(SR * 0.25)
    out_n = int(SR * 0.80)
    mix[:in_n] *= np.linspace(0.28, 1.0, in_n, dtype=np.float32)[:, None]
    mix[-out_n:] *= np.linspace(1.0, 0.0, out_n, dtype=np.float32)[:, None]

    wav_tmp = out_dir / "race_broadcast_audio.tmp.wav"
    out_m4a = out_dir / "race_broadcast_audio.m4a"
    pcm = (np.clip(mix, -0.891, 0.891) * 32767.0).astype(np.int16)
    with wave.open(str(wav_tmp), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    subprocess.run(
        [
            "ffmpeg", "-nostdin", "-y", "-v", "error", "-threads", "2",
            "-i", str(wav_tmp),
            "-c:a", "aac", "-b:a", "160k", "-ar", str(SR),
            "-movflags", "+faststart",
            str(out_m4a),
        ],
        check=True,
    )
    wav_tmp.unlink(missing_ok=True)

    srt_path = out_dir / "race_broadcast_captions.en.srt"
    export_chyron_srt(srt_path, BROADCAST_CHYRON_CUES)

    cues_meta = [
        {
            "t": t0,
            "end": t1,
            "speaker": speaker,
            "chyron": line1,
            "lines": [line1, line2],
            "text": f"{line1} — {line2}",
        }
        for t0, t1, speaker, line1, line2 in BROADCAST_CHYRON_CUES
    ]

    script_json = out_dir / "commentary_script.json"
    script_json.write_text(
        json.dumps(
            {
                "duration_seconds": DURATION,
                "sample_rate": SR,
                "audio_mode": audio_mode,
                "audio_file": out_m4a.name,
                "captions_srt": srt_path.name,
                "cues": cues_meta,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    print(
        f"OK: generated {out_m4a.name} ({out_m4a.stat().st_size:,} bytes) + "
        f"{script_json.name} + {srt_path.name} ({len(cues_meta)} broadcast chyrons, mode={audio_mode})"
    )


if __name__ == "__main__":
    main()
