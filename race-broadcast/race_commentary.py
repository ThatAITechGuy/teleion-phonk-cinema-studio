#!/usr/bin/env python3
"""
Synthesize a synced 45-second stereo Motorsport Race Broadcast Audio Master:
  1) Procedural cross-plane NASCAR V8 + high-rev Ferrari V12 engine bed with upshifts,
     downshift crackles, Doppler pass-bys, tire scrub & stadium crowd roar (pure NumPy)
  2) Multi-voice play-by-play broadcast commentary via macOS `say` (Daniel UK lead +
     Karen AU / Fred US pit analyst) with broadcast compression, radio EQ & engine ducking
  3) Outputs:
     - race_broadcast_audio.m4a (45.0s, 48 kHz stereo AAC)
     - commentary_script.json (timed captions synced to Open.html HUD ticker)
"""
from __future__ import annotations

import json
import math
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
SR = 48000
DURATION = 45.0
N_SAMPLES = int(SR * DURATION)

COMMENTARY_CUES = [
    (0.6,  "Daniel (English (UK))", 198, "LEAD",
     "Welcome to Night Relay Motorsport! Green flag waves as NASCAR Cup stock cars and Ferrari prototypes thunder side by side off the line!"),
    (8.0,  "Daniel (English (UK))", 204, "LEAD",
     "Pier Guidi in the Rosso Corsa fifty-one Ferrari dives low while William Byron in the twenty-four Cup car carries tremendous momentum on the high thirty-one degree banking!"),
    (16.2, "Karen", 196, "ANALYST",
     "Look at that telemetry — over two hundred miles per hour in the slipstream draft, carbon ceramic rotors glowing white hot into the apex braking zone!"),
    (23.8, "Daniel (English (UK))", 206, "LEAD",
     "Three wide through the corner! Robert Kubica in the Giallo eighty-three Ferrari threads the needle past Chase Elliott and Joey Logano!"),
    (31.5, "Karen", 196, "ANALYST",
     "Sector two goes purple! Both classes trading tenths as twin-turbo aero downforce collides with raw American V8 torque!"),
    (37.6, "Daniel (English (UK))", 202, "LEAD",
     "Charging toward the checkered stripe — nose to tail, bumper to diffuser — what a sensational multi-class broadcast thriller!"),
]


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


def synth_voice_clip(voice: str, rate: int, text: str, tmpdir: Path, idx: int) -> np.ndarray:
    aiff = tmpdir / f"cue_{idx}.aiff"
    wav = tmpdir / f"cue_{idx}.wav"
    cmd = ["say", "-v", voice, "-r", str(rate), "-o", str(aiff), text]
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0:
        # Fallback to system default voice if named voice unavailable
        subprocess.run(["say", "-r", str(rate), "-o", str(aiff), text], check=True)
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-threads", "2", "-i", str(aiff),
         "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
         "-af", "highpass=f=120,lowpass=f=7600,acompressor=threshold=-16dB:ratio=3.5:attack=5:release=60,volume=1.35",
         str(wav)],
        check=True,
    )
    return load_wav_mono(wav)


def synth_engine_and_crowd_bed() -> np.ndarray:
    """Pure NumPy stereo engine & crowd soundscape (NASCAR V8 + Ferrari V12 + Doppler + Crowd)."""
    t = np.arange(N_SAMPLES, dtype=np.float64) / SR
    rng = np.random.default_rng(2026)

    # Dynamic race RPM profile across straightaways, upshifts, and corner braking zones
    lap_phase = (t % 11.25) / 11.25  # 4 action cycles in 45s
    # Sawtooth-like gear upshift sweeps + braking dip around phase 0.72..0.88
    braking = np.clip((lap_phase - 0.70) / 0.14, 0.0, 1.0) * np.clip((0.92 - lap_phase) / 0.10, 0.0, 1.0)
    gear_sweep = (lap_phase * 5.0) % 1.0
    v8_rpm = (5600.0 + 2800.0 * (0.45 + 0.55 * gear_sweep) - 2400.0 * braking)
    v12_rpm = (6400.0 + 2750.0 * (0.42 + 0.58 * ((lap_phase * 6.0 + 0.25) % 1.0)) - 2200.0 * braking)

    # Cross-plane NASCAR V8 fundamental (4 firing impulses per rev -> rpm/60 * 4) + rich sub-rumble harmonics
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

    # High-rev Ferrari V12 wail (6 firing impulses per rev -> screaming harmonic brilliance)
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
        pan = 0.5 + 0.48 * np.tanh(dt_p * 2.4)  # pans left -> right as car streaks past!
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


def main():
    bed = synth_engine_and_crowd_bed()
    voice_track = np.zeros(N_SAMPLES, dtype=np.float32)
    cues_meta = []

    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)
        for idx, (start_t, voice, rate, speaker, text) in enumerate(COMMENTARY_CUES):
            clip = synth_voice_clip(voice, rate, text, tmpdir, idx)
            s0 = int(start_t * SR)
            s1 = min(N_SAMPLES, s0 + len(clip))
            if s1 > s0:
                voice_track[s0:s1] += clip[: s1 - s0]
            cues_meta.append({
                "t": start_t,
                "end": round(start_t + len(clip) / SR, 2),
                "speaker": speaker,
                "voice": voice,
                "text": text,
            })

    # Smooth broadcast sidechain ducking: drop engine bed by ~6 dB whenever commentator speaks
    win = int(SR * 0.14)
    voice_env = np.abs(voice_track)
    kernel = np.ones(win, dtype=np.float32) / win
    smooth_env = np.convolve(voice_env, kernel, mode="same")
    duck = 1.0 - 0.52 * np.clip(smooth_env * 8.0, 0.0, 1.0)

    mix = np.empty_like(bed)
    mix[:, 0] = bed[:, 0] * duck * 0.68 + voice_track * 0.96
    mix[:, 1] = bed[:, 1] * duck * 0.68 + voice_track * 0.96

    # Gentle broadcast limiter / soft-clipper + 0.4s fade in/out
    mix = np.tanh(mix * 1.12) * 0.90
    fade = int(SR * 0.4)
    ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]
    mix[:fade] *= ramp
    mix[-fade:] *= ramp[::-1]

    wav_tmp = ROOT / "race_broadcast_audio.tmp.wav"
    out_m4a = ROOT / "race_broadcast_audio.m4a"
    pcm = np.clip(mix * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(wav_tmp), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-threads", "2", "-i", str(wav_tmp),
         "-c:a", "aac", "-b:a", "160k", "-ar", str(SR), "-movflags", "+faststart", str(out_m4a)],
        check=True,
    )
    wav_tmp.unlink(missing_ok=True)

    script_json = ROOT / "commentary_script.json"
    script_json.write_text(json.dumps({
        "duration_seconds": DURATION,
        "sample_rate": SR,
        "audio_file": out_m4a.name,
        "cues": cues_meta,
    }, indent=2))
    print(f"OK: generated {out_m4a} ({out_m4a.stat().st_size:,} bytes) + {script_json.name} ({len(cues_meta)} cues)")


if __name__ == "__main__":
    main()
