#!/usr/bin/env python3
"""Comprehensive Unit Test Suite for ComposableAudioDAG & 24-Preset Catalog."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from composable_audio_dag import (  # noqa: E402
    ALL_BUSES,
    FX_CATALOG,
    FX_NAMES,
    SR,
    STEM_NAMES,
    AudioFXNode,
    ComposableAudioDAG,
    StemChain,
    crossover_presets,
    load_presets_24,
    mutate_preset,
)

EXPECTED_24_PRESETS = {
    "drift_phonk",
    "brazilian_phonk",
    "memphis_1994_tape",
    "cyber_glitch_phonk",
    "ambient_rain_phonk",
    "orchestral_phonk",
    "phonk_cowbell_drill",
    "night_chillstep",
    "rain_lofi",
    "synthwave_outrun",
    "darkwave_tunnel",
    "vaporwave_mall",
    "liquid_dnb_night",
    "acid_drift",
    "cyberpunk_chase",
    "deep_subzero_ambient",
    "tokyo_highway_midnight",
    "vhs_dreamwave",
    "industrial_bass",
    "lofi_creek_jazz",
    "cosmic_orbital",
    "desert_dusk",
    "neon_rain_arcade",
    "hybrid_genetic_fusion",
}

EXPECTED_12_FX = {
    "tape_saturation",
    "bitcrush_12bit",
    "wow_flutter_vhs",
    "half_time_warp",
    "cavern_reverb",
    "chorus_drift",
    "formant_chop_gate",
    "sub_harmonic_exciter",
    "sidechain_duck",
    "rain_vinyl_foley",
    "eq_tilt_dark",
    "haas_stereo_wide",
}


def _make_test_signal(duration_s: float = 1.0) -> np.ndarray:
    n = int(SR * duration_s)
    t = np.arange(n, dtype=np.float32) / SR
    # Rich multi-band stereo test signal: sub 65Hz + mid 330Hz + crisp 2400Hz pulse
    env = np.exp(-((t * 4.0) % 1.0) * 3.5).astype(np.float32)
    left = (0.35 * np.sin(2 * np.pi * 65.0 * t) + 0.25 * np.sin(2 * np.pi * 330.0 * t) + 0.15 * np.sin(2 * np.pi * 2400.0 * t)) * env
    right = (0.35 * np.sin(2 * np.pi * 65.0 * t) + 0.22 * np.sin(2 * np.pi * 440.0 * t) + 0.15 * np.sin(2 * np.pi * 3100.0 * t)) * env
    return np.stack([left, right], axis=1).astype(np.float32)


class TestComposableAudioDAG(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.presets = load_presets_24()
        cls.test_sig = _make_test_signal(1.0)

    def test_01_all_12_fx_registered(self) -> None:
        self.assertEqual(set(FX_NAMES), EXPECTED_12_FX)
        self.assertEqual(len(FX_CATALOG), 12)

    def test_02_every_fx_node_processes_and_bypasses_cleanly(self) -> None:
        ctx = {"beat_s": 0.45, "kick_positions": [0, 21600], "seed": 42}
        for fx_type in FX_NAMES:
            with self.subTest(fx=fx_type):
                node = AudioFXNode(fx_type)
                out1 = node.process(self.test_sig, sr=SR, ctx=ctx)
                out2 = node.process(self.test_sig, sr=SR, ctx=ctx)
                self.assertEqual(out1.shape, self.test_sig.shape)
                self.assertTrue(np.all(np.isfinite(out1)), f"Non-finite values from {fx_type}")
                # Must audibly transform signal
                diff_rms = float(np.sqrt(np.mean((out1 - self.test_sig) ** 2)))
                self.assertGreater(diff_rms, 1e-4, f"FX '{fx_type}' had negligible effect (diff_rms={diff_rms})")
                # Deterministic repeat
                np.testing.assert_allclose(out1, out2, atol=1e-6)
                # Bypass must match dry input exactly
                node.enabled = False
                bypassed = node.process(self.test_sig, sr=SR, ctx=ctx)
                np.testing.assert_allclose(bypassed, self.test_sig, atol=1e-7)

    def test_03_insert_fx_between_and_ordering_matters(self) -> None:
        dag_a = ComposableAudioDAG.from_dict(self.presets["drift_phonk"])
        dag_a.stems["melody_lead"].fx_chain.clear()
        dag_a.master.fx_chain.clear()

        # Insert between stem and master: [bitcrush] -> [reverb]
        dag_a.insert_fx_between("melody_lead", "bitcrush_12bit", {"bits": 6.0, "downsample": 4, "mix": 0.9}, index=0)
        dag_a.insert_fx_between("melody_lead", "cavern_reverb", {"decay_s": 1.6, "mix": 0.65}, index=1)
        # Insert middle node between bitcrush and reverb -> index 1
        dag_a.insert_fx_between("melody_lead", AudioFXNode("eq_tilt_dark", {"tilt_db": -5.0, "lpf_hz": 5000.0}), index=1)
        self.assertEqual([n.fx_type for n in dag_a.stems["melody_lead"].fx_chain], ["bitcrush_12bit", "eq_tilt_dark", "cavern_reverb"])

        raw_stems, kicks = dag_a.render_raw_stems(duration_s=1.2, seed=1234)
        out_before, stems_before = dag_a.process_graph(raw_stems, kick_positions=kicks, seed=1234)

        # Reorder: move bitcrush AFTER cavern_reverb (crushing reverb tail sounds radically different!)
        dag_a.reorder_fx("melody_lead", 0, 2)
        self.assertEqual([n.fx_type for n in dag_a.stems["melody_lead"].fx_chain], ["eq_tilt_dark", "cavern_reverb", "bitcrush_12bit"])
        out_after, stems_after = dag_a.process_graph(raw_stems, kick_positions=kicks, seed=1234)

        mel_diff = float(np.sqrt(np.mean((stems_before["melody_lead"] - stems_after["melody_lead"]) ** 2)))
        self.assertGreater(mel_diff, 1e-3, f"Reordering FX must measurably change audio (mel_diff={mel_diff})")
        self.assertFalse(np.allclose(out_before, out_after, atol=1e-4))

        # Test remove_fx
        removed = dag_a.remove_fx("melody_lead", 1)
        self.assertEqual(removed.fx_type, "cavern_reverb")
        self.assertEqual(len(dag_a.stems["melody_lead"].fx_chain), 2)

    def test_04_mute_and_solo_stems(self) -> None:
        dag = ComposableAudioDAG.from_dict(self.presets["brazilian_phonk"])
        dag.master.fx_chain.clear()
        raw_stems, kicks = dag.render_raw_stems(duration_s=1.0, seed=77)

        # Mute 808_sub
        dag.mute_stem("808_sub", True)
        _, proc = dag.process_graph(raw_stems, kick_positions=kicks, seed=77)
        self.assertEqual(float(np.max(np.abs(proc["808_sub"]))), 0.0)
        self.assertGreater(float(np.max(np.abs(proc["drums"]))), 0.01)

        # Unmute 808_sub & solo melody_lead
        dag.mute_stem("808_sub", False)
        dag.solo_stem("melody_lead", True)
        _, proc_solo = dag.process_graph(raw_stems, kick_positions=kicks, seed=77)
        self.assertGreater(float(np.max(np.abs(proc_solo["melody_lead"]))), 0.01)
        for other in ("808_sub", "drums", "atmos_vocal"):
            self.assertEqual(float(np.max(np.abs(proc_solo[other]))), 0.0)

    def test_05_seeded_mutation_determinism_and_divergence(self) -> None:
        base = self.presets["synthwave_outrun"]
        m1 = mutate_preset(base, seed=2026, intensity=0.45)
        m2 = mutate_preset(base, seed=2026, intensity=0.45)
        m3 = mutate_preset(base, seed=9999, intensity=0.45)

        self.assertEqual(json.dumps(m1, sort_keys=True), json.dumps(m2, sort_keys=True))
        self.assertNotEqual(json.dumps(m1, sort_keys=True), json.dumps(m3, sort_keys=True))
        self.assertEqual(m1["lineage"]["op"], "mutate")
        self.assertEqual(m1["lineage"]["parent"], "synthwave_outrun")

        # Mutated recipe renders cleanly
        dag = ComposableAudioDAG.from_dict(m1)
        audio, _, _ = dag.render(duration_s=1.5, seed=2026)
        self.assertTrue(np.all(np.isfinite(audio)))
        self.assertGreater(float(np.sqrt(np.mean(audio ** 2))), 0.01)

    def test_06_seeded_crossover_preserves_both_parents(self) -> None:
        pa = self.presets["drift_phonk"]
        pb = self.presets["orchestral_phonk"]
        c1 = crossover_presets(pa, pb, seed=20261227)
        c2 = crossover_presets(pa, pb, seed=20261227)

        self.assertEqual(json.dumps(c1, sort_keys=True), json.dumps(c2, sort_keys=True))
        sources = set(c1["lineage"]["stem_sources"].values())
        self.assertIn("drift_phonk", sources)
        self.assertIn("orchestral_phonk", sources)

        dag = ComposableAudioDAG.from_dict(c1)
        audio, _, _ = dag.render(duration_s=1.5, seed=20261227)
        self.assertTrue(np.all(np.isfinite(audio)))
        self.assertGreater(float(np.sqrt(np.mean(audio ** 2))), 0.01)

    def test_07_json_recipe_roundtrip_bit_identical(self) -> None:
        dag1 = ComposableAudioDAG.from_dict(self.presets["memphis_1994_tape"])
        dag1.insert_fx_between("drums", "chorus_drift", {"rate_hz": 0.9, "mix": 0.3}, index=1)
        dag1.mute_stem("atmos_vocal", True)
        serialized = dag1.to_json()
        dag2 = ComposableAudioDAG.from_json(serialized)

        self.assertEqual(dag1.to_dict(), dag2.to_dict())
        a1, _, _ = dag1.render(duration_s=1.2, seed=555)
        a2, _, _ = dag2.render(duration_s=1.2, seed=555)
        np.testing.assert_array_equal(a1, a2)

    def test_08_all_24_presets_schema_and_smoke_render(self) -> None:
        self.assertEqual(len(self.presets), 24)
        self.assertEqual(set(self.presets.keys()), EXPECTED_24_PRESETS)

        used_fx = set()
        for pid, recipe in self.presets.items():
            with self.subTest(preset=pid):
                self.assertEqual(recipe["id"], pid)
                self.assertGreaterEqual(float(recipe["bpm"]), 65.0)
                self.assertLessEqual(float(recipe["bpm"]), 185.0)
                self.assertEqual(set(recipe["stems"].keys()), set(STEM_NAMES))
                self.assertEqual(float(recipe["master"]["target_lufs"]), -14.0)
                self.assertLessEqual(float(recipe["master"]["true_peak_db"]), -1.0)
                for bus in ALL_BUSES:
                    chain = recipe["master"]["fx_chain"] if bus == "master" else recipe["stems"][bus]["fx_chain"]
                    for node in chain:
                        self.assertIn(node["type"], EXPECTED_12_FX)
                        used_fx.add(node["type"])

                # Fast 1.0s audio smoke render proving zero crashes/NaNs across all 24 presets
                dag = ComposableAudioDAG.from_dict(recipe)
                audio, _, info = dag.render(duration_s=1.0, seed=2026)
                self.assertEqual(audio.shape, (SR, 2))
                self.assertTrue(np.all(np.isfinite(audio)))
                self.assertGreater(float(np.sqrt(np.mean(audio ** 2))), 0.005, f"Silent render on {pid}")

        # Verify all 12 FX nodes are utilized across the 24-preset catalog
        self.assertEqual(used_fx, EXPECTED_12_FX)


if __name__ == "__main__":
    unittest.main(verbosity=2)
