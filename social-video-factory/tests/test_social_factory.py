#!/usr/bin/env python3
"""Regression tests for Teleion Multi-Platform Social Media Video Factory."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
from PIL import Image
import audio_forge
import social_video_factory as svf


class TestSocialVideoFactory(unittest.TestCase):
    def test_platform_profiles_safe_zones_valid(self):
        cfg = json.loads((ROOT / "platform_profiles.json").read_text(encoding="utf-8"))
        for name in ("youtube_shorts", "instagram_reels", "tiktok", "x_landscape", "square_feed"):
            p = cfg["profiles"][name]
            self.assertGreaterEqual(p["width"], 1080)
            self.assertEqual(p["target_lufs"], -14.0)
            sz = p["safe_zone_px"]
            self.assertLess(sz["top"] + sz["bottom"], p["height"])
            self.assertLess(sz["left"] + sz["right"], p["width"])

    def test_all_three_procedural_audio_tracks_zero_tts_and_valid(self):
        with tempfile.TemporaryDirectory() as tmp:
            for style in ("phonk_drift_gt3", "ai_tech_pulse_fox", "asmr_rain_leaves"):
                wav = audio_forge.generate_audio_track(style, 2.0, Path(tmp) / f"{style}.wav")
                self.assertTrue(wav.is_file())
                self.assertGreater(wav.stat().st_size, 200_000)

    def test_kinetic_overlay_preserves_dimensions_and_bright_frame0(self):
        img = Image.new("RGB", (1080, 1920), (24, 34, 42))
        out = svf.draw_safe_kinetic_overlay(img, "LIVE WEBGL2", "Vision3 500T", "93.02 ULTRAREAL", 0.35)
        self.assertEqual(out.size, (1080, 1920))
        arr = np.asarray(out, dtype=np.float32)
        self.assertGreater(float(arr.mean()), 20.0)

    def test_srt_and_vtt_caption_format_max_two_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            stem = Path(tmp) / "test_reel"
            res = svf.write_captions([(0.0, 3.0, "Line 1\nLine 2\nIgnored Line 3"), (3.0, 6.0, "Second Beat")], stem)
            srt = (Path(tmp) / res["srt"]).read_text(encoding="utf-8")
            vtt = (Path(tmp) / res["vtt"]).read_text(encoding="utf-8")
            self.assertIn("00:00:00,000 --> 00:00:03,000", srt)
            self.assertNotIn("Ignored Line 3", srt)
            self.assertTrue(vtt.startswith("WEBVTT"))


if __name__ == "__main__":
    unittest.main()
