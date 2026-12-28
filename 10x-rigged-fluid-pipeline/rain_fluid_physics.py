#!/usr/bin/env python3
"""Teleion Physical Rain, Droplet Adhesion, Splash Crown & Coupled Shallow-Water Wake Engine (D05).

Computes physically grounded rain and fluid-surface interactions shared across BOTH:
  - Blender 5.3.1 Cycles Metal GPU (3D droplet beads, splash crowns, creek displacement & normal maps)
  - Three.js r185 WebGL2 Studio (real-time shallow-water wake normal/foam maps & sliding meniscus droplets)

Physical equations modeled:
  1. Atlas-Ulbrich raindrop terminal velocity: v_t(d) = 9.65 - 10.3 * exp(-0.6 * d_mm)  [m/s]
  2. Impact Weber number: We = (rho * v^2 * d) / sigma  (sigma=0.0728 N/m; splash crown when We > 80)
  3. Contact-angle hysteresis droplet pinning on curved clearcoat/glass panels:
     F_pin = pi * d * sigma * (cos(theta_r) - cos(theta_a)); droplet slides when m*g*sin(alpha) > F_pin
  4. 2D Shallow-Water Wave PDE with rigid-body tire wake coupling & raindrop impact sources:
     d^2h/dt^2 = c^2 * Laplacian(h) - gamma * dh/dt + S_rain + S_tire_wake

Run via: `uv run --with numpy --with pillow python3 rain_fluid_physics.py --motion-json output/learned_rig_motion.json --out-dir output`
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent

RHO_WATER = 998.2       # kg/m^3 at 20C
SIGMA_WATER = 0.0728    # N/m surface tension
GRAVITY = 9.80665       # m/s^2


def raindrop_terminal_velocity(diameter_mm: float) -> float:
    """Atlas-Ulbrich empirical terminal fall velocity (m/s) for raindrop diameter in mm."""
    return max(0.4, 9.65 - 10.3 * math.exp(-0.6 * max(0.1, diameter_mm)))


def impact_weber_number(diameter_mm: float, impact_speed_mps: float) -> float:
    d_m = diameter_mm * 1e-3
    return (RHO_WATER * (impact_speed_mps ** 2) * d_m) / SIGMA_WATER


def simulate_surface_droplet_hysteresis(
    n_droplets: int = 160,
    seed: int = 20261228,
    theta_adv_deg: float = 92.0,
    theta_rec_deg: float = 76.0,
) -> Dict[str, Any]:
    """Simulate raindrops adhering to and sliding down curved wet clearcoat/glass panels (Furmidge law)."""
    rng = np.random.default_rng(seed)
    cos_diff = math.cos(math.radians(theta_rec_deg)) - math.cos(math.radians(theta_adv_deg))
    droplets: List[Dict[str, Any]] = []
    sliding_count = 0
    pinned_count = 0

    for i in range(n_droplets):
        # Diameter 1.2..5.4 mm (smaller beads stay pinned; coalesced drops > ~3.4mm overcome Furmidge pinning and slide)
        d_mm = float(rng.uniform(1.2, 5.4))
        d_m = d_mm * 1e-3
        # Local surface slope angle (14..74 deg on fenders, hood, armor slopes, gimbal housing)
        slope_deg = float(rng.uniform(14.0, 74.0))
        vol = (math.pi / 6.0) * (d_m ** 3) * 0.68  # spherical cap volume on hydrophobic clearcoat
        f_grav = RHO_WATER * vol * GRAVITY * math.sin(math.radians(slope_deg))
        # Exact Furmidge retention force: F_pin = (2/pi) * w * sigma * (cos(theta_r) - cos(theta_a))
        f_pin = (2.0 / math.pi) * d_m * SIGMA_WATER * cos_diff
        sliding = f_grav > f_pin
        if sliding:
            sliding_count += 1
            slide_speed_mps = min(0.38, math.sqrt(max(0.0, (f_grav - f_pin) / (RHO_WATER * vol + 1e-12))) * 0.08)
            trail_len_mm = round(float(rng.uniform(18.0, 85.0)), 1)
        else:
            pinned_count += 1
            slide_speed_mps = 0.0
            trail_len_mm = 0.0

        vt = raindrop_terminal_velocity(d_mm)
        we = impact_weber_number(d_mm, vt)
        droplets.append(
            {
                "id": i,
                "u": round(float(rng.uniform(0.05, 0.95)), 4),
                "v": round(float(rng.uniform(0.05, 0.95)), 4),
                "diameter_mm": round(d_mm, 3),
                "slope_deg": round(slope_deg, 2),
                "terminal_v_mps": round(vt, 3),
                "weber_number": round(we, 1),
                "forms_splash_crown": we > 80.0,
                "sliding": sliding,
                "slide_speed_mps": round(slide_speed_mps, 4),
                "wet_trail_mm": trail_len_mm,
            }
        )

    splash_drops = sum(1 for d in droplets if d["forms_splash_crown"])
    return {
        "total_droplets": n_droplets,
        "pinned_beads": pinned_count,
        "sliding_streaks": sliding_count,
        "splash_crown_impacts": splash_drops,
        "mean_weber_number": round(float(np.mean([d["weber_number"] for d in droplets])), 2),
        "theta_advancing_deg": theta_adv_deg,
        "theta_receding_deg": theta_rec_deg,
        "droplets": droplets,
    }


def solve_coupled_shallow_water_wake(
    motion_data: Dict[str, Any],
    grid_n: int = 128,
    domain_m: float = 10.0,
    seed: int = 42,
) -> Dict[str, Any]:
    """2D Shallow-Water Wave PDE driven by real 4-wheel motion trajectories + stochastic raindrop crowns."""
    rng = np.random.default_rng(seed)
    h_curr = np.zeros((grid_n, grid_n), dtype=np.float64)
    h_prev = np.zeros((grid_n, grid_n), dtype=np.float64)
    foam = np.zeros((grid_n, grid_n), dtype=np.float64)

    dx = domain_m / grid_n
    c = 0.58       # capillary-gravity shallow creek wave speed (m/s)
    dt = 0.016     # CFL-stable step (c*dt/dx < 0.5)
    c2_dt2_dx2 = min(0.24, (c * dt / dx) ** 2)
    damping = 0.988

    frames = motion_data.get("frames", [])
    splash_crowns: List[Dict[str, Any]] = []
    wake_energy_series: List[float] = []

    def world_to_grid(wx: float, wy: float) -> Tuple[int, int]:
        gx = int(round((wx + domain_m * 0.5) / domain_m * (grid_n - 1)))
        gy = int(round((wy + domain_m * 0.5) / domain_m * (grid_n - 1)))
        return max(2, min(grid_n - 3, gx)), max(2, min(grid_n - 3, gy))

    # Run 72 coupled frames (3 PDE substeps per frame = 216 wave updates)
    for fi, fr in enumerate(frames):
        corners = fr.get("corners", {})
        for sub in range(3):
            # Inject 4-wheel rigid-body wake displacement + V-bow crest + churned foam
            for cname, cs in corners.items():
                wx, wy = cs["world_contact_xy"]
                gx, gy = world_to_grid(wx, wy)
                # Displace water outward around tire contact patch (ring crest + central depression)
                for oy in range(-2, 3):
                    for ox in range(-2, 3):
                        r2 = ox * ox + oy * oy
                        if r2 <= 4:
                            val = -0.022 if r2 <= 1 else 0.014
                            h_curr[gy + oy, gx + ox] += val
                            foam[gy + oy, gx + ox] = min(1.0, foam[gy + oy, gx + ox] + (0.24 if r2 <= 2 else 0.08))

            # Inject high-Weber stochastic raindrop impacts across the creek surface
            for _ in range(5):
                rx = int(rng.integers(4, grid_n - 4))
                ry = int(rng.integers(4, grid_n - 4))
                d_mm = float(rng.uniform(2.1, 4.4))
                vt = raindrop_terminal_velocity(d_mm)
                we = impact_weber_number(d_mm, vt)
                amp = 0.016 * (d_mm / 3.0)
                h_curr[ry, rx] -= amp
                h_curr[ry - 1 : ry + 2, rx - 1 : rx + 2] += amp * 0.22
                if fi >= len(frames) - 6 and sub == 0 and we > 80.0 and len(splash_crowns) < 36:
                    wx = (rx / (grid_n - 1)) * domain_m - domain_m * 0.5
                    wy = (ry / (grid_n - 1)) * domain_m - domain_m * 0.5
                    splash_crowns.append(
                        {
                            "x": round(wx, 3),
                            "y": round(wy, 3),
                            "radius_m": round(0.055 + 0.025 * (len(frames) - fi), 4),
                            "crown_height_m": round(0.028 * (d_mm / 3.5), 4),
                            "weber": round(we, 1),
                        }
                    )

            # 2D wave PDE step with absorbing sponge boundaries
            lap = (
                h_curr[1:-1, 2:] + h_curr[1:-1, :-2]
                + h_curr[2:, 1:-1] + h_curr[:-2, 1:-1]
                - 4.0 * h_curr[1:-1, 1:-1]
            )
            h_next = np.zeros_like(h_curr)
            h_next[1:-1, 1:-1] = damping * (2.0 * h_curr[1:-1, 1:-1] - h_prev[1:-1, 1:-1]) + c2_dt2_dx2 * lap
            # Soft edge absorption
            h_next[:3, :] *= 0.5
            h_next[-3:, :] *= 0.5
            h_next[:, :3] *= 0.5
            h_next[:, -3:] *= 0.5
            foam *= 0.965
            h_prev, h_curr = h_curr, h_next

        wake_energy_series.append(round(float(np.sqrt(np.mean(h_curr * h_curr))), 6))

    return {
        "height_field": h_curr,
        "foam_field": foam,
        "splash_crowns": splash_crowns,
        "final_wave_rms_m": wake_energy_series[-1] if wake_energy_series else 0.0,
        "peak_wave_height_m": round(float(np.max(np.abs(h_curr))), 5),
        "foam_coverage_pct": round(float(np.mean(foam > 0.15) * 100.0), 2),
        "wake_energy_series": wake_energy_series,
    }


def export_fluid_maps(height: np.ndarray, foam: np.ndarray, out_dir: Path) -> Dict[str, str]:
    """Export seamless high-contrast Height/Foam and Tangent-Space Normal maps for Blender & Three.js."""
    out_dir.mkdir(parents=True, exist_ok=True)
    # Upscale smoothly to 512x512 via bicubic interpolation for crisp GPU sampling
    h_norm = np.clip(0.5 + height / max(float(np.max(np.abs(height))), 1e-4) * 0.48, 0.0, 1.0)
    f_norm = np.clip(foam, 0.0, 1.0)
    h_img = Image.fromarray((h_norm * 255).astype(np.uint8), mode="L").resize((512, 512), Image.Resampling.BICUBIC)
    f_img = Image.fromarray((f_norm * 255).astype(np.uint8), mode="L").resize((512, 512), Image.Resampling.BICUBIC)

    # Pack R=Height, G=Foam, B=SlopeMag into RGB fluid data map
    h_arr = np.asarray(h_img, dtype=np.float32) / 255.0
    f_arr = np.asarray(f_img, dtype=np.float32) / 255.0
    gy, gx = np.gradient(h_arr)
    strength = 7.5
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(nx)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    n_rgb = np.stack([(nx * inv * 0.5 + 0.5), (ny * inv * 0.5 + 0.5), (nz * inv * 0.5 + 0.5)], axis=-1)
    n_img = Image.fromarray((np.clip(n_rgb, 0.0, 1.0) * 255).astype(np.uint8), mode="RGB")

    slope = np.clip(np.sqrt(gx * gx + gy * gy) * 12.0, 0.0, 1.0)
    hf_rgb = np.stack([h_arr, f_arr, slope], axis=-1)
    hf_img = Image.fromarray((np.clip(hf_rgb, 0.0, 1.0) * 255).astype(np.uint8), mode="RGB")

    p_hf = out_dir / "fluid_wake_height_foam.png"
    p_nor = out_dir / "fluid_wake_normal.png"
    hf_img.save(p_hf)
    n_img.save(p_nor)
    return {"height_foam_map": p_hf.name, "normal_map": p_nor.name}


def run_rain_fluid_engine(motion_json: Path, out_dir: Path) -> Dict[str, Any]:
    motion = json.loads(motion_json.read_text(encoding="utf-8"))
    droplets = simulate_surface_droplet_hysteresis(n_droplets=160)
    wake = solve_coupled_shallow_water_wake(motion, grid_n=128, domain_m=10.0)
    maps = export_fluid_maps(wake["height_field"], wake["foam_field"], out_dir)

    summary = {
        "schema_version": "3.0.0",
        "physics_models": [
            "Atlas-Ulbrich Raindrop Terminal Velocity v_t(d)",
            "Impact Weber Number Splash-Crown Criterion (We > 80)",
            "Contact-Angle Hysteresis Pinning & Sliding Wet Trails",
            "2D Shallow-Water Wave PDE Coupled to 4-Wheel Rigid-Body Wake",
        ],
        "droplet_hysteresis": {k: v for k, v in droplets.items() if k != "droplets"},
        "sample_droplets": droplets["droplets"][:48],
        "shallow_water_wake": {
            "grid_resolution": "128x128 (exported 512x512 bicubic)",
            "final_wave_rms_m": wake["final_wave_rms_m"],
            "peak_wave_height_m": wake["peak_wave_height_m"],
            "foam_coverage_pct": wake["foam_coverage_pct"],
            "splash_crown_count": len(wake["splash_crowns"]),
            "splash_crowns": wake["splash_crowns"],
            "maps": maps,
        },
    }
    (out_dir / "rain_fluid_state.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Teleion Rain, Droplet Adhesion & Shallow-Water Wake Engine")
    parser.add_argument("--motion-json", type=Path, default=ROOT / "output/learned_rig_motion.json")
    parser.add_argument("--out-dir", type=Path, default=ROOT / "output")
    args = parser.parse_args()

    res = run_rain_fluid_engine(args.motion_json, args.out_dir)
    dh = res["droplet_hysteresis"]
    sw = res["shallow_water_wake"]
    print(
        f"[D05 RAIN/FLUID] droplets={dh['total_droplets']} (pinned={dh['pinned_beads']}, sliding={dh['sliding_streaks']}, "
        f"splash_We>80={dh['splash_crown_impacts']}, mean_We={dh['mean_weber_number']}) | "
        f"wake_rms={sw['final_wave_rms_m']}m | peak={sw['peak_wave_height_m']}m | foam={sw['foam_coverage_pct']}%"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
