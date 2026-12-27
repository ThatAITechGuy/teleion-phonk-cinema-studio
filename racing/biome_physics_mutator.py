#!/usr/bin/env python3
"""12-World × 8-Physics × 10-PostFX Composable Visual Recipe Generator & Mutator.

Provides modular world-recipe composition, insert-between-layer Post-FX ordering,
seeded genetic mutation, crossover breeding, schema validation, and generation
of `world_recipes_24.json` for `world_variations_lab.html`.
"""
from __future__ import annotations

import argparse
import copy
import json
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# 12 Distinct Biomes / Worlds
# ---------------------------------------------------------------------------
WORLDS_12: Dict[str, Dict[str, Any]] = {
    "rain_highway": {
        "id": "rain_highway",
        "name": "Rain Highway",
        "subtitle": "Wangan Midnight Wet Expressway",
        "sky_top": "#040814",
        "sky_horizon": "#152a48",
        "fog_color": "#0d1b30",
        "fog_density": 0.0062,
        "road_color": "#121620",
        "accent_color": "#00e5ff",
        "accent_alt": "#ff9e2c",
        "sun_color": "#7fb7ff",
        "sun_pos": [0.55, 0.24],
        "ambient": 0.65,
        "theme": "highway_night",
        "bank_scale": 0.16,
        "elev_scale": 0.35,
    },
    "fernwater_bioluminescent_creek": {
        "id": "fernwater_bioluminescent_creek",
        "name": "Fernwater Bioluminescent Creek",
        "subtitle": "Luminous Forest Glen & Glowing Stream",
        "sky_top": "#031217",
        "sky_horizon": "#0d3d42",
        "fog_color": "#08292e",
        "fog_density": 0.0072,
        "road_color": "#0b3d46",
        "accent_color": "#28ffcb",
        "accent_alt": "#7aff6e",
        "sun_color": "#5fffe0",
        "sun_pos": [0.52, 0.28],
        "ambient": 0.85,
        "theme": "fernwater_creek",
        "bank_scale": 0.12,
        "elev_scale": 0.45,
    },
    "daytona_banked_oval": {
        "id": "daytona_banked_oval",
        "name": "Daytona Banked Oval",
        "subtitle": "31° High-Banked Superspeedway Pack",
        "sky_top": "#12428c",
        "sky_horizon": "#f5be78",
        "fog_color": "#d4ae84",
        "fog_density": 0.0022,
        "road_color": "#2b3038",
        "accent_color": "#ffbf1f",
        "accent_alt": "#1d4ed8",
        "sun_color": "#ffe8ba",
        "sun_pos": [0.72, 0.22],
        "ambient": 1.15,
        "theme": "daytona_oval",
        "bank_scale": 0.68,
        "elev_scale": 0.20,
    },
    "monza_sunset_gp": {
        "id": "monza_sunset_gp",
        "name": "Monza Sunset GP",
        "subtitle": "Temple of Speed · Amber Golden Hour",
        "sky_top": "#2b163d",
        "sky_horizon": "#ff6e30",
        "fog_color": "#c95838",
        "fog_density": 0.0032,
        "road_color": "#25262d",
        "accent_color": "#ef1a2d",
        "accent_alt": "#ffffff",
        "sun_color": "#ff9d47",
        "sun_pos": [0.50, 0.30],
        "ambient": 1.05,
        "theme": "monza_sunset",
        "bank_scale": 0.14,
        "elev_scale": 0.25,
    },
    "suzuka_midnight_storm": {
        "id": "suzuka_midnight_storm",
        "name": "Suzuka Midnight Storm",
        "subtitle": "Torrential Downpour · Ferris Wheel & Lightning",
        "sky_top": "#040611",
        "sky_horizon": "#1c234a",
        "fog_color": "#111730",
        "fog_density": 0.0068,
        "road_color": "#10141e",
        "accent_color": "#ff2558",
        "accent_alt": "#3b82f6",
        "sun_color": "#a8c7ff",
        "sun_pos": [0.64, 0.20],
        "ambient": 0.62,
        "theme": "suzuka_storm",
        "bank_scale": 0.18,
        "elev_scale": 0.50,
    },
    "alpine_snow_pass": {
        "id": "alpine_snow_pass",
        "name": "Alpine Snow Pass",
        "subtitle": "High-Altitude Blizzard · Frosted Peaks",
        "sky_top": "#1c3354",
        "sky_horizon": "#c5dcf2",
        "fog_color": "#b4cde6",
        "fog_density": 0.0052,
        "road_color": "#45566b",
        "accent_color": "#ff6b1a",
        "accent_alt": "#8ce8ff",
        "sun_color": "#e8f6ff",
        "sun_pos": [0.32, 0.24],
        "ambient": 1.25,
        "theme": "alpine_snow",
        "bank_scale": 0.20,
        "elev_scale": 0.95,
    },
    "volcanic_basalt_canyon": {
        "id": "volcanic_basalt_canyon",
        "name": "Volcanic Basalt Canyon",
        "subtitle": "Hexagonal Basalt Spires & Molten Magma",
        "sky_top": "#170404",
        "sky_horizon": "#a8240c",
        "fog_color": "#591308",
        "fog_density": 0.0036,
        "road_color": "#1d181a",
        "accent_color": "#ff5900",
        "accent_alt": "#ffcf24",
        "sun_color": "#ff6a1a",
        "sun_pos": [0.48, 0.26],
        "ambient": 0.80,
        "theme": "volcanic_canyon",
        "bank_scale": 0.22,
        "elev_scale": 0.72,
    },
    "deep_ocean_trench": {
        "id": "deep_ocean_trench",
        "name": "Deep Ocean Trench",
        "subtitle": "Hadal Abyss · Bioluminescent Jellyfish & Vents",
        "sky_top": "#010814",
        "sky_horizon": "#063a5c",
        "fog_color": "#042642",
        "fog_density": 0.0082,
        "road_color": "#082940",
        "accent_color": "#00f0ff",
        "accent_alt": "#a855f7",
        "sun_color": "#38e8ff",
        "sun_pos": [0.50, 0.16],
        "ambient": 0.78,
        "theme": "ocean_trench",
        "bank_scale": 0.18,
        "elev_scale": 0.60,
    },
    "tropical_neon_lagoon": {
        "id": "tropical_neon_lagoon",
        "name": "Tropical Neon Lagoon",
        "subtitle": "Turquoise Surf · Palm Silhouettes & Outrun Dusk",
        "sky_top": "#210b42",
        "sky_horizon": "#ff3b9a",
        "fog_color": "#611b6e",
        "fog_density": 0.0038,
        "road_color": "#192638",
        "accent_color": "#00ffd5",
        "accent_alt": "#ff2ea6",
        "sun_color": "#ff73b8",
        "sun_pos": [0.50, 0.27],
        "ambient": 1.0,
        "theme": "tropical_lagoon",
        "bank_scale": 0.14,
        "elev_scale": 0.22,
    },
    "orbital_ring_galaxy": {
        "id": "orbital_ring_galaxy",
        "name": "Orbital Ring Galaxy",
        "subtitle": "Halo Road · Ringed Gas Giant & Starfield",
        "sky_top": "#02020a",
        "sky_horizon": "#1a0d38",
        "fog_color": "#09061a",
        "fog_density": 0.0020,
        "road_color": "#121a36",
        "accent_color": "#45e9ff",
        "accent_alt": "#c084fc",
        "sun_color": "#f3d19c",
        "sun_pos": [0.56, 0.23],
        "ambient": 0.90,
        "theme": "orbital_galaxy",
        "bank_scale": 0.35,
        "elev_scale": 0.85,
    },
    "desert_solar_dunes": {
        "id": "desert_solar_dunes",
        "name": "Desert Solar Dunes",
        "subtitle": "Sculpted Ochre Erg & Solar Concentrator Towers",
        "sky_top": "#2e4873",
        "sky_horizon": "#f7a440",
        "fog_color": "#d98e46",
        "fog_density": 0.0036,
        "road_color": "#3d2f25",
        "accent_color": "#ffcf33",
        "accent_alt": "#ff5e1a",
        "sun_color": "#fff0b3",
        "sun_pos": [0.66, 0.22],
        "ambient": 1.22,
        "theme": "desert_dunes",
        "bank_scale": 0.18,
        "elev_scale": 0.55,
    },
    "foggy_cyberpunk_underpass": {
        "id": "foggy_cyberpunk_underpass",
        "name": "Foggy Cyberpunk Underpass",
        "subtitle": "Brutalist Concrete Viaduct & Neon Billboards",
        "sky_top": "#060412",
        "sky_horizon": "#2e0d42",
        "fog_color": "#1d0b30",
        "fog_density": 0.0085,
        "road_color": "#14141d",
        "accent_color": "#ff1e8e",
        "accent_alt": "#00f6ff",
        "sun_color": "#ff42b3",
        "sun_pos": [0.50, 0.34],
        "ambient": 0.72,
        "theme": "cyberpunk_underpass",
        "bank_scale": 0.10,
        "elev_scale": 0.15,
    },
}

# ---------------------------------------------------------------------------
# 8 Dynamic Physics Laws
# ---------------------------------------------------------------------------
PHYSICS_8: Dict[str, Dict[str, Any]] = {
    "earth_1g": {
        "id": "earth_1g",
        "name": "Standard Earth 1G",
        "gravity_mps2": 9.81,
        "downforce_g": 1.0,
        "tire_grip": 0.96,
        "restitution": 0.18,
        "fluid_drag": 0.28,
        "crosswind_mps": 0.0,
        "time_scale": 1.0,
        "drift_slip_deg": 4.0,
        "hop_amp_m": 0.06,
        "visual_cue": "clean_grounded",
    },
    "lunar_016g": {
        "id": "lunar_016g",
        "name": "Low-G Lunar 0.16G",
        "gravity_mps2": 1.62,
        "downforce_g": 0.15,
        "tire_grip": 0.54,
        "restitution": 0.45,
        "fluid_drag": 0.02,
        "crosswind_mps": 0.0,
        "time_scale": 0.82,
        "drift_slip_deg": 12.0,
        "hop_amp_m": 1.45,
        "visual_cue": "lunar_float_arc",
    },
    "high_downforce_25g": {
        "id": "high_downforce_25g",
        "name": "High-Downforce Aero 2.5G",
        "gravity_mps2": 9.81,
        "downforce_g": 2.5,
        "tire_grip": 1.38,
        "restitution": 0.08,
        "fluid_drag": 0.36,
        "crosswind_mps": 0.0,
        "time_scale": 1.24,
        "drift_slip_deg": 2.0,
        "hop_amp_m": 0.02,
        "visual_cue": "aero_vortex_ribbons",
    },
    "black_ice_hydroplane": {
        "id": "black_ice_hydroplane",
        "name": "Black-Ice Hydroplane",
        "gravity_mps2": 9.81,
        "downforce_g": 0.72,
        "tire_grip": 0.22,
        "restitution": 0.15,
        "fluid_drag": 0.14,
        "crosswind_mps": 4.0,
        "time_scale": 1.0,
        "drift_slip_deg": 32.0,
        "hop_amp_m": 0.05,
        "visual_cue": "ice_drift_skid",
    },
    "high_elasticity_bounce": {
        "id": "high_elasticity_bounce",
        "name": "High-Elasticity Bounce",
        "gravity_mps2": 9.81,
        "downforce_g": 0.65,
        "tire_grip": 0.85,
        "restitution": 0.92,
        "fluid_drag": 0.22,
        "crosswind_mps": 0.0,
        "time_scale": 1.05,
        "drift_slip_deg": 7.0,
        "hop_amp_m": 1.15,
        "visual_cue": "elastic_shock_rings",
    },
    "non_newtonian_drag": {
        "id": "non_newtonian_drag",
        "name": "Non-Newtonian Fluid Drag",
        "gravity_mps2": 9.81,
        "downforce_g": 1.15,
        "tire_grip": 0.78,
        "restitution": 0.24,
        "fluid_drag": 1.85,
        "crosswind_mps": 0.0,
        "time_scale": 0.88,
        "drift_slip_deg": 10.0,
        "hop_amp_m": 0.18,
        "visual_cue": "viscous_wake_ripples",
    },
    "crosswind_shear_gusts": {
        "id": "crosswind_shear_gusts",
        "name": "Crosswind Shear Gusts",
        "gravity_mps2": 9.81,
        "downforce_g": 0.95,
        "tire_grip": 0.80,
        "restitution": 0.20,
        "fluid_drag": 0.44,
        "crosswind_mps": 24.5,
        "time_scale": 1.02,
        "drift_slip_deg": 18.0,
        "hop_amp_m": 0.14,
        "visual_cue": "crosswind_streaks",
    },
    "bullet_time_035x": {
        "id": "bullet_time_035x",
        "name": "Bullet-Time 0.35x Dilation",
        "gravity_mps2": 9.81,
        "downforce_g": 1.45,
        "tire_grip": 1.05,
        "restitution": 0.28,
        "fluid_drag": 0.25,
        "crosswind_mps": 0.0,
        "time_scale": 0.35,
        "drift_slip_deg": 15.0,
        "hop_amp_m": 0.38,
        "visual_cue": "bullet_time_shockwaves",
    },
}

# ---------------------------------------------------------------------------
# 10 Composable Post-FX / Shader / Camera / HUD Layers
# ---------------------------------------------------------------------------
POSTFX_10: Dict[str, Dict[str, Any]] = {
    "wet_reflections": {
        "id": "wet_reflections",
        "name": "Wet Reflections",
        "category": "Surface / Specular",
        "default_strength": 0.68,
    },
    "rain_streak_particles": {
        "id": "rain_streak_particles",
        "name": "Rain Streak Particles",
        "category": "Weather / Particles",
        "default_strength": 0.72,
    },
    "bloom_halation": {
        "id": "bloom_halation",
        "name": "Bloom Halation",
        "category": "Optics / Glow",
        "default_strength": 0.62,
    },
    "chromatic_speed_split": {
        "id": "chromatic_speed_split",
        "name": "Chromatic Speed Split",
        "category": "Lens / Speed",
        "default_strength": 0.55,
    },
    "vhs_scanlines": {
        "id": "vhs_scanlines",
        "name": "VHS Scanlines",
        "category": "Retro / Analog",
        "default_strength": 0.58,
    },
    "neon_edge_sobel": {
        "id": "neon_edge_sobel",
        "name": "Neon Edge Sobel",
        "category": "Shader / Stylize",
        "default_strength": 0.55,
    },
    "thermal_vision": {
        "id": "thermal_vision",
        "name": "Thermal Vision",
        "category": "Shader / FLIR",
        "default_strength": 0.78,
    },
    "volumetric_god_rays": {
        "id": "volumetric_god_rays",
        "name": "Volumetric God-Rays",
        "category": "Atmosphere / Light",
        "default_strength": 0.65,
    },
    "telemetry_race_hud": {
        "id": "telemetry_race_hud",
        "name": "Telemetry Race HUD",
        "category": "Broadcast HUD",
        "default_strength": 1.0,
    },
    "animated_track_minimap": {
        "id": "animated_track_minimap",
        "name": "Animated Track Minimap",
        "category": "Broadcast HUD",
        "default_strength": 1.0,
    },
}

CAMERA_MODES = ("CHASE", "LOW_HERO", "ORBIT", "HELICAM", "HOOD")


# ---------------------------------------------------------------------------
# Composable Recipe API
# ---------------------------------------------------------------------------

def compose_recipe(
    world_id: str,
    physics_id: str = "earth_1g",
    postfx_stack: Optional[List[Dict[str, Any]]] = None,
    camera_mode: str = "CHASE",
    recipe_id: Optional[str] = None,
    title: Optional[str] = None,
    seed: int = 20261227,
) -> Dict[str, Any]:
    if world_id not in WORLDS_12:
        raise ValueError(f"Unknown world '{world_id}'. Valid: {list(WORLDS_12.keys())}")
    if physics_id not in PHYSICS_8:
        raise ValueError(f"Unknown physics '{physics_id}'. Valid: {list(PHYSICS_8.keys())}")
    if camera_mode not in CAMERA_MODES:
        raise ValueError(f"Unknown camera '{camera_mode}'. Valid: {CAMERA_MODES}")

    stack: List[Dict[str, Any]] = []
    for item in (postfx_stack or []):
        fx_id = item["id"] if isinstance(item, dict) else str(item)
        if fx_id not in POSTFX_10:
            raise ValueError(f"Unknown Post-FX '{fx_id}'. Valid: {list(POSTFX_10.keys())}")
        strength = float(item.get("strength", POSTFX_10[fx_id]["default_strength"])) if isinstance(item, dict) else POSTFX_10[fx_id]["default_strength"]
        enabled = bool(item.get("enabled", True)) if isinstance(item, dict) else True
        stack.append({"id": fx_id, "enabled": enabled, "strength": round(max(0.0, min(1.0, strength)), 3)})

    w = WORLDS_12[world_id]
    p = PHYSICS_8[physics_id]
    return {
        "id": recipe_id or f"{world_id}__{physics_id}",
        "title": title or f"{w['name']} · {p['name']}",
        "world_id": world_id,
        "physics_id": physics_id,
        "camera_mode": camera_mode,
        "speed_multiplier": 1.0,
        "postfx_stack": stack,
        "seed": int(seed),
    }


def insert_postfx_between(
    recipe: Dict[str, Any],
    fx_id: str,
    index: Optional[int] = None,
    strength: Optional[float] = None,
    enabled: bool = True,
) -> Dict[str, Any]:
    if fx_id not in POSTFX_10:
        raise ValueError(f"Unknown Post-FX '{fx_id}'")
    out = copy.deepcopy(recipe)
    node = {
        "id": fx_id,
        "enabled": bool(enabled),
        "strength": round(float(POSTFX_10[fx_id]["default_strength"] if strength is None else strength), 3),
    }
    stack = out.setdefault("postfx_stack", [])
    if index is None or index >= len(stack):
        stack.append(node)
    else:
        stack.insert(max(0, int(index)), node)
    return out


def reorder_postfx(recipe: Dict[str, Any], from_idx: int, to_idx: int) -> Dict[str, Any]:
    out = copy.deepcopy(recipe)
    stack = out.get("postfx_stack", [])
    if not (0 <= from_idx < len(stack)) or not (0 <= to_idx < len(stack)):
        raise IndexError(f"Cannot reorder {from_idx} -> {to_idx} on stack len {len(stack)}")
    item = stack.pop(from_idx)
    stack.insert(to_idx, item)
    return out


def mutate_world(recipe: Dict[str, Any], seed: int = 20261227) -> Dict[str, Any]:
    rng = random.Random(seed)
    out = copy.deepcopy(recipe)
    world_keys = list(WORLDS_12.keys())
    phys_keys = list(PHYSICS_8.keys())
    fx_keys = list(POSTFX_10.keys())

    # Mutate world (50% chance) or physics (80% chance)
    if rng.random() < 0.55:
        out["world_id"] = rng.choice([w for w in world_keys if w != out["world_id"]])
    if rng.random() < 0.85:
        out["physics_id"] = rng.choice([p for p in phys_keys if p != out["physics_id"]])
    if rng.random() < 0.40:
        out["camera_mode"] = rng.choice(CAMERA_MODES)

    # Mutate Post-FX stack (keep HUD optional, guarantee 2-5 vibrant layers)
    stack = copy.deepcopy(out.get("postfx_stack", []))
    # Perturb strengths
    for n in stack:
        n["strength"] = round(max(0.2, min(1.0, float(n["strength"]) + rng.uniform(-0.22, 0.22))), 3)
    # Insert a new non-duplicate FX at a random slot
    unused = [k for k in fx_keys if all(x["id"] != k for x in stack)]
    if unused and len(stack) < 5:
        pick = rng.choice(unused)
        pos = rng.randint(0, len(stack))
        stack.insert(pos, {"id": pick, "enabled": True, "strength": round(rng.uniform(0.45, 0.88), 3)})
    elif len(stack) >= 2:
        i = rng.randrange(len(stack))
        j = (i + 1) % len(stack)
        stack[i], stack[j] = stack[j], stack[i]

    out["postfx_stack"] = stack
    out["seed"] = seed
    out["speed_multiplier"] = round(rng.uniform(0.75, 1.45), 2)
    out["id"] = f"mut_{out['world_id'][:10]}_{out['physics_id'][:8]}_{seed % 1000:03d}"
    out["title"] = f"{WORLDS_12[out['world_id']]['name']} × {PHYSICS_8[out['physics_id']]['name']} (Mut #{seed % 1000:03d})"
    out["lineage"] = {"op": "mutate_world", "parent": recipe.get("id"), "seed": seed}
    return out


def crossover_worlds(recipe_a: Dict[str, Any], recipe_b: Dict[str, Any], seed: int = 20261227) -> Dict[str, Any]:
    rng = random.Random(seed)
    world_id = recipe_a["world_id"] if rng.random() < 0.5 else recipe_b["world_id"]
    physics_id = recipe_b["physics_id"] if world_id == recipe_a["world_id"] else recipe_a["physics_id"]
    cam = recipe_a["camera_mode"] if rng.random() < 0.5 else recipe_b["camera_mode"]

    merged: List[Dict[str, Any]] = []
    seen = set()
    for node in (recipe_a.get("postfx_stack", [])[:2] + recipe_b.get("postfx_stack", [])[:3]):
        if node["id"] not in seen and len(merged) < 5:
            merged.append(copy.deepcopy(node))
            seen.add(node["id"])

    return {
        "id": f"xover_{world_id[:10]}_{physics_id[:8]}_{seed % 1000:03d}",
        "title": f"Fusion: {WORLDS_12[world_id]['name']} × {PHYSICS_8[physics_id]['name']}",
        "world_id": world_id,
        "physics_id": physics_id,
        "camera_mode": cam,
        "speed_multiplier": round(0.5 * (float(recipe_a.get("speed_multiplier", 1.0)) + float(recipe_b.get("speed_multiplier", 1.0))), 2),
        "postfx_stack": merged,
        "seed": seed,
        "lineage": {"op": "crossover_worlds", "parent_a": recipe_a.get("id"), "parent_b": recipe_b.get("id"), "seed": seed},
    }


def build_world_recipes_24() -> Dict[str, Any]:
    """Build 24 curated recipes: 12 signature hero worlds + 12 radical cross-law mashups."""
    hero_12_specs: List[Tuple[str, str, str, List[str], str]] = [
        ("hero_01_rain_highway", "rain_highway", "earth_1g", ["wet_reflections", "rain_streak_particles", "bloom_halation", "telemetry_race_hud", "animated_track_minimap"], "CHASE"),
        ("hero_02_fernwater_creek", "fernwater_bioluminescent_creek", "non_newtonian_drag", ["wet_reflections", "bloom_halation", "volumetric_god_rays"], "LOW_HERO"),
        ("hero_03_daytona_oval", "daytona_banked_oval", "high_downforce_25g", ["chromatic_speed_split", "volumetric_god_rays", "telemetry_race_hud", "animated_track_minimap"], "CHASE"),
        ("hero_04_monza_sunset", "monza_sunset_gp", "earth_1g", ["volumetric_god_rays", "bloom_halation", "telemetry_race_hud", "animated_track_minimap"], "LOW_HERO"),
        ("hero_05_suzuka_storm", "suzuka_midnight_storm", "black_ice_hydroplane", ["wet_reflections", "rain_streak_particles", "bloom_halation", "chromatic_speed_split", "telemetry_race_hud"], "CHASE"),
        ("hero_06_alpine_snow", "alpine_snow_pass", "crosswind_shear_gusts", ["rain_streak_particles", "volumetric_god_rays", "bloom_halation", "animated_track_minimap"], "CHASE"),
        ("hero_07_volcanic_canyon", "volcanic_basalt_canyon", "bullet_time_035x", ["bloom_halation", "volumetric_god_rays", "chromatic_speed_split"], "LOW_HERO"),
        ("hero_08_ocean_trench", "deep_ocean_trench", "non_newtonian_drag", ["volumetric_god_rays", "bloom_halation", "wet_reflections"], "CHASE"),
        ("hero_09_tropical_lagoon", "tropical_neon_lagoon", "high_elasticity_bounce", ["wet_reflections", "bloom_halation", "vhs_scanlines"], "LOW_HERO"),
        ("hero_10_orbital_galaxy", "orbital_ring_galaxy", "lunar_016g", ["bloom_halation", "chromatic_speed_split", "volumetric_god_rays", "animated_track_minimap"], "CHASE"),
        ("hero_11_desert_dunes", "desert_solar_dunes", "crosswind_shear_gusts", ["volumetric_god_rays", "chromatic_speed_split", "telemetry_race_hud"], "LOW_HERO"),
        ("hero_12_cyberpunk_underpass", "foggy_cyberpunk_underpass", "bullet_time_035x", ["wet_reflections", "bloom_halation", "neon_edge_sobel", "vhs_scanlines"], "LOW_HERO"),
    ]

    mashup_12_specs: List[Tuple[str, str, str, List[str], str]] = [
        ("mash_13_lunar_daytona", "daytona_banked_oval", "lunar_016g", ["bloom_halation", "chromatic_speed_split", "telemetry_race_hud", "animated_track_minimap"], "HELICAM"),
        ("mash_14_thermal_cyberpunk", "foggy_cyberpunk_underpass", "high_downforce_25g", ["thermal_vision", "neon_edge_sobel", "telemetry_race_hud"], "CHASE"),
        ("mash_15_vhs_wangan_1994", "rain_highway", "black_ice_hydroplane", ["wet_reflections", "rain_streak_particles", "vhs_scanlines", "chromatic_speed_split"], "LOW_HERO"),
        ("mash_16_sobel_suzuka_anime", "suzuka_midnight_storm", "high_downforce_25g", ["neon_edge_sobel", "rain_streak_particles", "bloom_halation", "animated_track_minimap"], "CHASE"),
        ("mash_17_elastic_orbital", "orbital_ring_galaxy", "high_elasticity_bounce", ["bloom_halation", "neon_edge_sobel", "chromatic_speed_split"], "ORBIT"),
        ("mash_18_thermal_volcano", "volcanic_basalt_canyon", "crosswind_shear_gusts", ["thermal_vision", "volumetric_god_rays", "telemetry_race_hud"], "CHASE"),
        ("mash_19_bullettime_monza", "monza_sunset_gp", "bullet_time_035x", ["volumetric_god_rays", "chromatic_speed_split", "bloom_halation", "telemetry_race_hud"], "LOW_HERO"),
        ("mash_20_ice_desert_dunes", "desert_solar_dunes", "black_ice_hydroplane", ["volumetric_god_rays", "vhs_scanlines", "animated_track_minimap"], "CHASE"),
        ("mash_21_lunar_ocean_trench", "deep_ocean_trench", "lunar_016g", ["bloom_halation", "volumetric_god_rays", "neon_edge_sobel"], "ORBIT"),
        ("mash_22_aero_fernwater", "fernwater_bioluminescent_creek", "high_downforce_25g", ["wet_reflections", "volumetric_god_rays", "chromatic_speed_split", "telemetry_race_hud"], "CHASE"),
        ("mash_23_bullettime_alpine", "alpine_snow_pass", "bullet_time_035x", ["rain_streak_particles", "bloom_halation", "chromatic_speed_split", "telemetry_race_hud"], "LOW_HERO"),
        ("mash_24_outrun_lagoon_vhs", "tropical_neon_lagoon", "non_newtonian_drag", ["wet_reflections", "bloom_halation", "vhs_scanlines", "neon_edge_sobel"], "CHASE"),
    ]

    recipes: List[Dict[str, Any]] = []
    for idx, (rid, wid, pid, fxs, cam) in enumerate(hero_12_specs + mashup_12_specs, start=1):
        rec = compose_recipe(
            world_id=wid,
            physics_id=pid,
            postfx_stack=[{"id": f, "enabled": True, "strength": POSTFX_10[f]["default_strength"]} for f in fxs],
            camera_mode=cam,
            recipe_id=rid,
            seed=20261200 + idx,
        )
        recipes.append(rec)

    return {
        "schema_version": "2.0",
        "worlds_count": len(WORLDS_12),
        "physics_count": len(PHYSICS_8),
        "postfx_count": len(POSTFX_10),
        "recipes_count": len(recipes),
        "worlds": WORLDS_12,
        "physics": PHYSICS_8,
        "postfx": POSTFX_10,
        "recipes": recipes,
    }


def run_self_tests() -> None:
    data = build_world_recipes_24()
    assert len(data["worlds"]) == 12
    assert len(data["physics"]) == 8
    assert len(data["postfx"]) == 10
    assert len(data["recipes"]) == 24

    # Verify all 12 worlds, 8 physics laws, and 10 post-FX layers are covered in the 24 recipes
    seen_w = {r["world_id"] for r in data["recipes"]}
    seen_p = {r["physics_id"] for r in data["recipes"]}
    seen_fx = {n["id"] for r in data["recipes"] for n in r["postfx_stack"]}
    assert seen_w == set(WORLDS_12.keys()), f"Missing worlds: {set(WORLDS_12) - seen_w}"
    assert seen_p == set(PHYSICS_8.keys()), f"Missing physics: {set(PHYSICS_8) - seen_p}"
    assert seen_fx == set(POSTFX_10.keys()), f"Missing postfx: {set(POSTFX_10) - seen_fx}"

    # Verify insert-between & reorder
    r0 = data["recipes"][0]
    r1 = insert_postfx_between(r0, "thermal_vision", index=1, strength=0.75)
    assert r1["postfx_stack"][1]["id"] == "thermal_vision"
    r2 = reorder_postfx(r1, 1, 0)
    assert r2["postfx_stack"][0]["id"] == "thermal_vision"

    # Verify deterministic mutation & crossover
    m1 = mutate_world(r0, seed=777)
    m2 = mutate_world(r0, seed=777)
    assert m1 == m2
    assert m1["id"] != r0["id"]

    x1 = crossover_worlds(data["recipes"][0], data["recipes"][9], seed=888)
    x2 = crossover_worlds(data["recipes"][0], data["recipes"][9], seed=888)
    assert x1 == x2
    assert x1["world_id"] in {data["recipes"][0]["world_id"], data["recipes"][9]["world_id"]}
    print("biome_physics_mutator.py SELF-TEST: PASS (12 worlds x 8 physics x 10 postfx x 24 recipes)")


def main() -> None:
    ap = argparse.ArgumentParser(description="12-World x 8-Physics x 10-PostFX Composable Lab Recipe Mutator")
    ap.add_argument("--write", action="store_true", help="Write world_recipes_24.json")
    ap.add_argument("--test", action="store_true", help="Run self-tests")
    ap.add_argument("--mutate-seed", type=int, default=None, help="Print a mutated sample recipe")
    args = ap.parse_args()

    if args.test:
        run_self_tests()
    if args.write or (not args.test and args.mutate_seed is None):
        out = ROOT / "world_recipes_24.json"
        payload = build_world_recipes_24()
        out.write_text(json.dumps(payload, indent=2))
        print(f"Wrote {out} ({out.stat().st_size:,} bytes) — {payload['worlds_count']} worlds × {payload['physics_count']} physics × {payload['postfx_count']} postfx ({payload['recipes_count']} recipes)")
    if args.mutate_seed is not None:
        base = build_world_recipes_24()["recipes"][0]
        print(json.dumps(mutate_world(base, seed=args.mutate_seed), indent=2))


if __name__ == "__main__":
    main()
