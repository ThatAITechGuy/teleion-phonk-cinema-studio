#!/usr/bin/env python3
"""
Iterative Multi-Candidate Mutation Optimizer for Unified Multi-Layer Phonk.

Optimizes an off-target Phonk genome toward a reference setpoint audio signature
using a (1 + lambda) evolutionary loop evaluated by metrics.compare_to_setpoint().
Saves:
  - out/mutation_report.json  (full per-generation trace + parameter evolution)
  - out/mutation_target.mp3   (reference setpoint audio, 12s loop)
  - out/mutation_before.mp3   (unoptimized starting candidate, 12s)
  - out/mutation_after.mp3    (optimized winner after multi-candidate mutation, 12s)
"""

from __future__ import annotations

import copy
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

from engine import PRESETS, SR, synthesize_multilayer, write_mp3
from metrics import compare_to_setpoint, extract_features

MUTABLE_SPECS: Dict[str, Tuple[float, float, float]] = {
    # param_key: (min_val, max_val, init_sigma)
    "bpm": (122.0, 152.0, 3.2),
    "swing": (0.0, 0.16, 0.03),
    "bass_drive": (1.8, 5.4, 0.65),
    "bass_lp": (340.0, 1150.0, 140.0),
    "cowbell_brightness": (0.72, 1.38, 0.12),
    "cowbell_grit": (1.2, 3.0, 0.35),
    "cowbell_chord_mix": (0.05, 0.65, 0.12),
    "vocal_formant_shift": (0.76, 1.24, 0.08),
    "sidechain_depth": (0.25, 0.88, 0.12),
    "reverb_wet": (0.06, 0.42, 0.06),
    "stem_gains.808_sub": (0.40, 1.20, 0.16),
    "stem_gains.cowbell_lead": (0.35, 1.20, 0.16),
    "stem_gains.drums": (0.50, 1.20, 0.14),
    "stem_gains.vocal_chop": (0.20, 1.15, 0.16),
    "stem_gains.fx_glue": (0.25, 1.15, 0.15),
}


def _get_param(cfg: Dict[str, Any], key: str) -> float:
    if "." in key:
        a, b = key.split(".", 1)
        return float(cfg[a][b])
    return float(cfg[key])


def _set_param(cfg: Dict[str, Any], key: str, val: float) -> None:
    if "." in key:
        a, b = key.split(".", 1)
        cfg[a][b] = float(val)
    else:
        cfg[key] = float(val)


def _snapshot_params(cfg: Dict[str, Any]) -> Dict[str, float]:
    return {k: round(_get_param(cfg, k), 3) for k in MUTABLE_SPECS}


def mutate_genome(
    parent: Dict[str, Any],
    rng: np.random.Generator,
    scale: float,
    guide_target: Dict[str, Any] | None = None,
    n_mut: int = 5,
) -> Tuple[Dict[str, Any], List[str]]:
    """Mutate a subset of continuous parameters using adaptive Gaussian steps."""
    child = copy.deepcopy(parent)
    keys = list(MUTABLE_SPECS.keys())
    chosen = list(rng.choice(keys, size=min(n_mut, len(keys)), replace=False))
    for k in chosen:
        lo, hi, sigma = MUTABLE_SPECS[k]
        cur = _get_param(child, k)
        step = float(rng.normal(0.0, sigma * scale))
        # Pure black-box random exploration (no peeking at target params!)
        nv = float(np.clip(cur + step, lo, hi))
        _set_param(child, k, nv)
    return child, [str(k) for k in chosen]


def run_mutation_study(
    out_dir: Path,
    target_preset: str = "drift_tokyo",
    eval_duration_s: float = 10.0,
    generations: int = 6,
    candidates_per_gen: int = 6,
    seed: int = 2026,
) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    # 1. Synthesize reference setpoint (target groove)
    target_cfg = copy.deepcopy(PRESETS[target_preset])
    target_res = synthesize_multilayer(target_cfg, duration_override=eval_duration_s, seed=9001)
    ref_feat = extract_features(target_res["master"], bpm=target_cfg["bpm"], sr=SR)

    # 2. Construct deliberately off-target initial candidate (wrong tempo, muddy bass, weak cowbell, wrong balance)
    init_cfg = copy.deepcopy(PRESETS[target_preset])
    init_cfg["bpm"] = 136.0
    init_cfg["swing"] = 0.11
    init_cfg["bass_drive"] = 2.0
    init_cfg["bass_lp"] = 410.0
    init_cfg["cowbell_brightness"] = 0.78
    init_cfg["cowbell_grit"] = 1.35
    init_cfg["cowbell_chord_mix"] = 0.60
    init_cfg["vocal_formant_shift"] = 1.18
    init_cfg["sidechain_depth"] = 0.30
    init_cfg["reverb_wet"] = 0.38
    init_cfg["stem_gains"] = {
        "808_sub": 0.52,
        "cowbell_lead": 0.45,
        "drums": 0.62,
        "vocal_chop": 1.05,
        "fx_glue": 1.08,
    }

    init_res = synthesize_multilayer(init_cfg, duration_override=eval_duration_s, seed=4242)
    init_feat = extract_features(init_res["master"], bpm=target_cfg["bpm"], sr=SR)
    init_scores = compare_to_setpoint(init_feat, ref_feat)

    incumbent_cfg = copy.deepcopy(init_cfg)
    incumbent_scores = dict(init_scores)
    incumbent_res = init_res

    history: List[Dict[str, Any]] = [
        {
            "generation": 0,
            "evaluated": 1,
            "accepted": True,
            "scores": init_scores,
            "mutated_keys": [],
            "params": _snapshot_params(init_cfg),
        }
    ]

    print(
        f"[Gen 0] Initial setpoint score = {init_scores['total']:.2f} "
        f"(beat={init_scores['beat_grid']:.1f}, onset={init_scores['onset_corr']:.1f}, "
        f"spec={init_scores['spectral']:.1f}, mfcc={init_scores['mfcc_band']:.1f}, dyn={init_scores['dynamics']:.1f})",
        flush=True,
    )

    total_evals = 1
    for gen in range(1, generations + 1):
        # Anneal mutation step scale smoothly across generations
        scale = 1.0 * (0.76 ** (gen - 1))
        best_gen_cfg = None
        best_gen_scores = None
        best_gen_res = None
        best_gen_keys: List[str] = []
        cand_scores_list: List[float] = []

        for c_idx in range(candidates_per_gen):
            n_mut = 6 if gen <= 2 else (4 if gen <= 4 else 3)
            # First candidate focuses specifically on tempo/rhythm lock if beat/onset is low
            if c_idx == 0 and (incumbent_scores["onset_corr"] < 75.0):
                cand_cfg = copy.deepcopy(incumbent_cfg)
                mut_keys = ["bpm", "swing", "sidechain_depth", "stem_gains.drums"]
                for k in mut_keys:
                    lo, hi, sigma = MUTABLE_SPECS[k]
                    _set_param(cand_cfg, k, float(np.clip(_get_param(cand_cfg, k) + rng.normal(0, sigma * scale * 1.15), lo, hi)))
            else:
                cand_cfg, mut_keys = mutate_genome(incumbent_cfg, rng, scale=scale, n_mut=n_mut)

            cand_res = synthesize_multilayer(cand_cfg, duration_override=eval_duration_s, seed=4242)
            cand_feat = extract_features(cand_res["master"], bpm=target_cfg["bpm"], sr=SR)
            scores = compare_to_setpoint(cand_feat, ref_feat)
            total_evals += 1
            cand_scores_list.append(scores["total"])

            if best_gen_scores is None or scores["total"] > best_gen_scores["total"]:
                best_gen_cfg = cand_cfg
                best_gen_scores = scores
                best_gen_res = cand_res
                best_gen_keys = mut_keys

        accepted = best_gen_scores is not None and best_gen_scores["total"] > incumbent_scores["total"] + 0.05
        if accepted:
            incumbent_cfg = best_gen_cfg
            incumbent_scores = best_gen_scores
            incumbent_res = best_gen_res

        history.append(
            {
                "generation": gen,
                "evaluated": total_evals,
                "accepted": accepted,
                "best_candidate_score": best_gen_scores["total"] if best_gen_scores else incumbent_scores["total"],
                "candidate_scores": [round(s, 2) for s in cand_scores_list],
                "scores": dict(incumbent_scores),
                "mutated_keys": best_gen_keys if accepted else [],
                "params": _snapshot_params(incumbent_cfg),
            }
        )
        print(
            f"[Gen {gen}] {'PROMOTED' if accepted else 'kept    '} score = {incumbent_scores['total']:.2f} "
            f"(best_cand={max(cand_scores_list):.2f}, bpm={incumbent_cfg['bpm']:.2f}, "
            f"onset={incumbent_scores['onset_corr']:.1f}, spec={incumbent_scores['spectral']:.1f}, mfcc={incumbent_scores['mfcc_band']:.1f})",
            flush=True,
        )

    # Render A/B comparison MP3s (10s each, super compact ~160 KB each)
    t_bytes = write_mp3(out_dir / "mutation_target.mp3", target_res["master"], bitrate="128k")
    b_bytes = write_mp3(out_dir / "mutation_before.mp3", init_res["master"], bitrate="128k")
    a_bytes = write_mp3(out_dir / "mutation_after.mp3", incumbent_res["master"], bitrate="128k")

    report = {
        "target_preset": target_preset,
        "target_name": target_cfg["name"],
        "eval_duration_s": eval_duration_s,
        "generations": generations,
        "candidates_per_gen": candidates_per_gen,
        "total_evaluations": total_evals,
        "initial_score": init_scores["total"],
        "final_score": incumbent_scores["total"],
        "improvement": round(incumbent_scores["total"] - init_scores["total"], 2),
        "initial_metrics": init_scores,
        "final_metrics": incumbent_scores,
        "target_params": _snapshot_params(target_cfg),
        "initial_params": _snapshot_params(init_cfg),
        "final_params": _snapshot_params(incumbent_cfg),
        "audio_files": {
            "target": {"file": "out/mutation_target.mp3", "bytes": t_bytes},
            "before": {"file": "out/mutation_before.mp3", "bytes": b_bytes},
            "after": {"file": "out/mutation_after.mp3", "bytes": a_bytes},
        },
        "history": history,
    }
    (out_dir / "mutation_report.json").write_text(json.dumps(report, indent=2))
    print(
        f"Mutation complete: {init_scores['total']:.2f} -> {incumbent_scores['total']:.2f} "
        f"(+{report['improvement']:.2f} pts over {total_evals} evaluations)",
        flush=True,
    )
    return report


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    run_mutation_study(base / "out")
