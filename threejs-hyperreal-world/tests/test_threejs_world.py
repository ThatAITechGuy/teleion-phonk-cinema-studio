#!/usr/bin/env python3
"""Unit & Compliance Test Suite for Teleion Hyperreal 3D World.

Verifies:
  1. 100% offline vendored Three.js r185 runtime & zero external CDN URLs.
  2. Real scanned CC0 Poly Haven 1K HDRIs, 9 PBR texture sets, and 2 glTF scans.
  3. Strict repository budget (<= 22 MiB total, every individual file <= 1.95 MiB).
  4. Cinema optical craft invariants (ACESFilmicToneMapping, PMREMGenerator,
     RGBELoader, PCFSoftShadowMap, zero flatShading/wireframe antipatterns,
     zero machine-local home paths).
  5. Captured 1280x720 Headless Chrome QA PNGs & PASS_ULTRAREAL qa_report.json.
"""

from __future__ import annotations

import json
import re
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read_png_dimensions(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise AssertionError(f"Invalid PNG signature in {path.name}")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


class TestThreeJSHyperrealWorld(unittest.TestCase):
    def test_vendored_threejs_offline_stack(self) -> None:
        required_vendor = [
            "vendor/LICENSE",
            "vendor/three.core.min.js",
            "vendor/three.module.min.js",
            "vendor/OrbitControls.js",
            "vendor/addons/loaders/RGBELoader.js",
            "vendor/addons/loaders/GLTFLoader.js",
            "vendor/addons/exporters/GLTFExporter.js",
            "vendor/addons/geometries/RoundedBoxGeometry.js",
            "vendor/addons/utils/BufferGeometryUtils.js",
        ]
        for rel in required_vendor:
            p = ROOT / rel
            self.assertTrue(p.is_file(), f"Missing vendored file: {rel}")
            self.assertGreater(p.stat().st_size, 500, f"Vendored file unexpectedly tiny: {rel}")

        # Verify zero external CDN URLs in Open.html and js/
        cdn_re = re.compile(r"https?://(?:cdn\.|unpkg\.|esm\.sh|cdnjs|fonts\.googleapis)", re.IGNORECASE)
        for src in [ROOT / "Open.html", *(ROOT / "js").glob("*.js")]:
            text = src.read_text(encoding="utf-8")
            self.assertIsNone(cdn_re.search(text), f"External CDN URL found in {src.name}")

    def test_cc0_hdris_textures_and_models_present(self) -> None:
        required_hdris = [
            "hdri/monbachtal_riverbank_1k.hdr",
            "hdri/metro_noord_1k.hdr",
            "hdri/modern_buildings_night_1k.hdr",
        ]
        for rel in required_hdris:
            p = ROOT / rel
            self.assertTrue(p.is_file(), f"Missing HDRI: {rel}")
            self.assertGreater(p.stat().st_size, 500_000, f"HDRI too small: {rel}")

        required_textures = [
            "textures/mossy_rock_diff_1k.jpg",
            "textures/mossy_rock_nor_gl_1k.jpg",
            "textures/mossy_rock_rough_1k.jpg",
            "textures/mossy_rock_disp_1k.jpg",
            "textures/ganges_river_pebbles_diff_1k.jpg",
            "textures/ganges_river_pebbles_nor_gl_1k.jpg",
            "textures/ganges_river_pebbles_rough_1k.jpg",
            "textures/ganges_river_pebbles_disp_1k.jpg",
            "textures/asphalt_02_diff_1k.jpg",
            "textures/asphalt_02_nor_gl_1k.jpg",
            "textures/asphalt_02_rough_1k.jpg",
            "textures/forest_ground_04_diff_1k.jpg",
            "textures/forest_ground_04_nor_gl_1k.jpg",
            "textures/forest_ground_04_rough_1k.jpg",
            "textures/bark_willow_diff_1k.jpg",
            "textures/bark_willow_nor_gl_1k.jpg",
            "textures/garage_floor_diff_1k.jpg",
            "textures/garage_floor_nor_gl_1k.jpg",
            "textures/garage_floor_rough_1k.jpg",
            "textures/concrete_wall_009_diff_1k.jpg",
            "textures/concrete_wall_009_nor_gl_1k.jpg",
            "textures/concrete_wall_009_rough_1k.jpg",
            "textures/metal_plate_diff_1k.jpg",
            "textures/metal_plate_nor_gl_1k.jpg",
            "textures/metal_plate_rough_1k.jpg",
            "textures/fern_02_diff_1k.jpg",
            "textures/fern_02_nor_gl_1k.jpg",
            "textures/fern_02_arm_1k.jpg",
            "textures/fern_02_alpha_1k.jpg",
        ]
        for rel in required_textures:
            p = ROOT / rel
            self.assertTrue(p.is_file(), f"Missing 1K PBR texture: {rel}")
            self.assertGreater(p.stat().st_size, 15_000, f"Texture unexpectedly small: {rel}")

        for rel in (
            "models/fern_02/fern_02_1k.gltf",
            "models/fern_02/fern_02.bin",
            "models/rock_moss_set_01/rock_moss_set_01_1k.gltf",
            "models/rock_moss_set_01/rock_moss_set_01.bin",
            "ATTRIBUTION_CC0.md",
            "README.md",
        ):
            self.assertTrue((ROOT / rel).is_file(), f"Missing required asset/doc: {rel}")

    def test_size_budget_and_single_file_cap(self) -> None:
        max_total = int(22.0 * 1024 * 1024)
        max_single = int(1.95 * 1024 * 1024)
        files = [p for p in ROOT.rglob("*") if p.is_file() and "__pycache__" not in p.parts]
        total = 0
        for p in files:
            sz = p.stat().st_size
            total += sz
            self.assertLessEqual(
                sz,
                max_single,
                f"File exceeds 1.95 MiB cap: {p.relative_to(ROOT)} ({sz / (1024*1024):.2f} MiB)",
            )
        self.assertLessEqual(
            total,
            max_total,
            f"Repo exceeds 22 MiB budget: {total / (1024*1024):.2f} MiB",
        )

    def test_optical_invariants_and_zero_antipatterns_or_home_leaks(self) -> None:
        main_js = (ROOT / "js" / "main.js").read_text(encoding="utf-8")
        assets_js = (ROOT / "js" / "assets.js").read_text(encoding="utf-8")
        w1_js = (ROOT / "js" / "world1_macro.js").read_text(encoding="utf-8")
        w2_js = (ROOT / "js" / "world2_fernwater.js").read_text(encoding="utf-8")
        w3_js = (ROOT / "js" / "world3_forza.js").read_text(encoding="utf-8")

        self.assertIn("ACESFilmicToneMapping", main_js)
        self.assertIn("PCFSoftShadowMap", main_js)
        self.assertIn("RGBELoader", assets_js)
        self.assertIn("PMREMGenerator", assets_js)
        self.assertIn("GLTFLoader", assets_js)
        self.assertIn("GLTFExporter", w1_js)
        self.assertIn("LineSegments", w1_js)
        self.assertIn("voronoiCaustic", w1_js)
        self.assertIn("RiggedMBTTank", w2_js)
        self.assertIn("ArticulatedRedFox", w2_js)
        self.assertIn("GT3EnduranceSupercar", w3_js)
        self.assertIn("ActiveDRSWing", w3_js)

        home_re = re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+/")
        banned_re = re.compile(r"\b(?:flatShading|wireframe)\s*[:=]\s*true\b")

        text_exts = {".html", ".js", ".py", ".md", ".json"}
        for p in ROOT.rglob("*"):
            if not p.is_file() or "vendor" in p.parts or "__pycache__" in p.parts:
                continue
            if p.suffix.lower() not in text_exts:
                continue
            txt = p.read_text(encoding="utf-8", errors="replace")
            self.assertIsNone(home_re.search(txt), f"Machine-local home path leaked in {p.relative_to(ROOT)}")
            if p.suffix.lower() in {".html", ".js"}:
                self.assertIsNone(banned_re.search(txt), f"Low-poly/wireframe antipattern in {p.relative_to(ROOT)}")

    def test_chrome_qa_pngs_and_ultrareal_report(self) -> None:
        report_path = ROOT / "qa" / "qa_report.json"
        self.assertTrue(report_path.is_file(), "Missing qa/qa_report.json")
        report = json.loads(report_path.read_text(encoding="utf-8"))

        self.assertEqual(report["overall_status"], "PASS")
        self.assertEqual(report["chrome_visual_qa"]["status"], "PASS")
        self.assertEqual(len(report["chrome_visual_qa"]["console_errors"]), 0)
        self.assertEqual(len(report["chrome_visual_qa"]["exceptions"]), 0)
        self.assertEqual(report["antipattern_gate"]["block_count"], 0)
        self.assertEqual(report["antipattern_gate"]["warn_count"], 0)
        self.assertEqual(report["sanitizer"]["status"], "PASS")
        self.assertTrue(report["photorealism"]["all_ultrareal"])

        for fname in ("world1_macro.png", "world2_fernwater.png", "world3_forza.png"):
            img = ROOT / "qa" / fname
            self.assertTrue(img.is_file(), f"Missing QA capture: qa/{fname}")
            w, h = read_png_dimensions(img)
            self.assertEqual((w, h), (1280, 720), f"Unexpected dimensions for {fname}: {(w, h)}")
            entry = report["photorealism"]["worlds"][fname]
            self.assertEqual(entry["verdict"], "PASS_ULTRAREAL")
            self.assertGreaterEqual(entry["photoreal_score"], 82.0)


if __name__ == "__main__":
    unittest.main()
