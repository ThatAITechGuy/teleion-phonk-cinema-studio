#!/usr/bin/env python3
"""Unit tests for Teleion Phonk Studio audio synthesis, presets, and video rendering."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from phonk_audio import AUDIO_PRESETS, SAMPLE_RATE, generate_phonk_audio
from phonk_engine import render_phonk_video
from render_phonk import list_presets, load_preset, probe_media


class TestPhonkAudio(unittest.TestCase):
    def test_all_audio_presets_valid_signal_and_grid(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            for name in sorted(AUDIO_PRESETS):
                wav_path = tmp_dir / f"{name}.wav"
                grid_path = tmp_dir / f"{name}_grid.json"
                dur = 3.0
                fps = 20.0
                grid = generate_phonk_audio(
                    preset_name=name,
                    wav_path=wav_path,
                    beat_grid_path=grid_path,
                    duration_override=dur,
                    fps=fps,
                )
                self.assertTrue(wav_path.exists())
                self.assertTrue(grid_path.exists())

                # Validate WAV format & signal safety
                with wave.open(str(wav_path), "rb") as wf:
                    self.assertEqual(wf.getnchannels(), 2)
                    self.assertEqual(wf.getsampwidth(), 2)
                    self.assertEqual(wf.getframerate(), SAMPLE_RATE)
                    n_frames = wf.getnframes()
                    self.assertEqual(n_frames, int(round(dur * SAMPLE_RATE)))
                    raw = np.frombuffer(wf.readframes(n_frames), dtype="<i2").astype(np.float32) / 32767.0

                self.assertFalse(np.isnan(raw).any(), f"NaN found in {name}")
                self.assertFalse(np.isinf(raw).any(), f"Inf found in {name}")
                peak = float(np.max(np.abs(raw)))
                rms = float(np.sqrt(np.mean(raw ** 2)))
                self.assertLessEqual(peak, 1.0, f"Peak exceeded 1.0 in {name}")
                self.assertGreater(peak, 0.3, f"Signal too quiet in {name}")
                self.assertGreater(rms, 0.05, f"RMS too low (near silent) in {name}")

                # Validate beat_grid.json structure
                loaded = json.loads(grid_path.read_text(encoding="utf-8"))
                expected_frames = int(round(dur * fps))
                self.assertEqual(loaded["num_frames"], expected_frames)
                self.assertEqual(len(loaded["frames"]), expected_frames)
                for frame in loaded["frames"]:
                    self.assertEqual(len(frame["spectrum"]), 24)
                    for key in ("kick_energy", "cowbell_energy", "snare_energy", "bass_energy", "rms", "drop_impact"):
                        self.assertGreaterEqual(frame[key], 0.0)
                        self.assertLessEqual(frame[key], 1.0)


class TestPhonkPresets(unittest.TestCase):
    def test_four_presets_load_and_match_audio(self) -> None:
        presets = list_presets()
        self.assertGreaterEqual(len(presets), 4)
        for p in presets:
            data = load_preset(p)
            self.assertIn(data["audio_preset"], AUDIO_PRESETS)
            self.assertEqual(len(data["resolution"]), 2)
            self.assertGreater(len(data["cards"]), 0)
            self.assertGreater(float(data["bpm"]), 80.0)
            self.assertGreater(float(data["duration_s"]), 5.0)


class TestPhonkVideoRender(unittest.TestCase):
    def test_fast_synthetic_render_and_ffprobe_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            preset = load_preset(PROJECT_ROOT / "presets" / "01_midnight_drift.json")
            preset["resolution"] = [360, 640]
            preset["fps"] = 15
            preset["duration_s"] = 2.0

            wav_path = tmp_dir / "test.wav"
            grid_path = tmp_dir / "test_grid.json"
            mp4_path = tmp_dir / "test.mp4"
            sheet_path = tmp_dir / "test_contact_sheet.png"
            poster_path = tmp_dir / "test_poster.png"

            grid = generate_phonk_audio(
                preset_name=preset["audio_preset"],
                wav_path=wav_path,
                beat_grid_path=grid_path,
                duration_override=2.0,
                bpm_override=float(preset["bpm"]),
                fps=15.0,
            )

            info = render_phonk_video(
                preset=preset,
                beat_grid=grid,
                wav_path=wav_path,
                out_mp4=mp4_path,
                project_root=PROJECT_ROOT,
                use_assets=False,
                crf=24,
                ffmpeg_preset="ultrafast",
                contact_sheet_path=sheet_path,
                poster_path=poster_path,
            )

            self.assertFalse(info["used_asset"])
            self.assertTrue(mp4_path.exists() and mp4_path.stat().st_size > 10_000)
            self.assertTrue(sheet_path.exists() and sheet_path.stat().st_size > 5_000)
            self.assertTrue(poster_path.exists() and poster_path.stat().st_size > 5_000)

            probe = probe_media(mp4_path)
            self.assertEqual(probe["width"], 360)
            self.assertEqual(probe["height"], 640)
            self.assertEqual(probe["video_codec"], "h264")
            self.assertEqual(probe["audio_codec"], "aac")
            self.assertEqual(probe["audio_sample_rate"], 48000)
            self.assertEqual(probe["audio_channels"], 2)
            self.assertIsNotNone(probe["mean_volume_db"])
            self.assertGreater(probe["mean_volume_db"], -35.0)
            self.assertGreater(probe["duration_s"], 1.8)


if __name__ == "__main__":
    unittest.main(verbosity=2)
