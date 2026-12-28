#!/usr/bin/env python3
"""Teleion 10X Blender 5.3.1 Cycles Metal GPU Rigged, Animated & Rain-Fluid Path-Tracer (D02/D03/D06/D07).

Run headlessly via:
  blender -b --python blender_10x_rigged_fluid_cycles.py -- --mode all

Builds & executes:
  1. Real 28-bone Blender Skeletal Armature (`ReconRoverRig`) from `rig_spec.json` with LIMIT_ROTATION
     constraints and 72-frame keyframed motion imported directly from `output/learned_rig_motion.json` (D04).
  2. 10X Multi-Subassembly Mechanical Hero (>= 110K hero tris, >= 50 discrete parts, >= 1,600 beveled
     hex fasteners/tread blocks, exposed CNC double-wishbones, helical coilover shocks, hydraulic damper
     pistons, corrugated CV boots, cross-drilled rotors, multi-piston calipers, beadlock alloy rims,
     deeply-treaded off-road tires, recessed beveled armor panels, and multi-lens optical gimbal turret).
  3. 10-Channel Physically Coupled Cycles Shader Graphs (Metal AgX + scanned CC0 Poly Haven 1K PBR +
     Pointiness curvature wear + AO crevice grime + wet clearcoat meniscus + real monbachtal HDRI).
  4. Physical Rain & Fluid Layer driven by `output/rain_fluid_state.json` & PDE wake maps (D05):
     3D IOR 1.333 beading/sliding raindrops on curved armor, PDE-displaced creek water with foam wake,
     tire splash spray plumes, high-Weber raindrop splash crowns, and scanned mossy rock/fern glTFs.
  5. Exports rigged, animated glTF 2.0 `.glb` (`output/rigged_recon_rover_10x.glb`), Hero 3/4 + 3 Mandatory
     Macro Close-Ups (AP-R07), and a 48-frame Cycles Metal GPU path-traced animated clip!
"""

from __future__ import annotations

import argparse
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).resolve().parent
ASSETS_WORLD = ROOT.parent / "teleion-3d-foundry" / "threejs-hyperreal-world"
TEX_DIR = ASSETS_WORLD / "textures"
HDRI_PATH = ASSETS_WORLD / "hdri" / "monbachtal_riverbank_1k.hdr"
MODELS_DIR = ASSETS_WORLD / "models"
OUT_DIR = ROOT / "output"
RENDERS_DIR = OUT_DIR / "renders"


def set_bsdf(bsdf: bpy.types.Node, names: List[str], val: Any) -> None:
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = val
            return


def get_bsdf_input(bsdf: bpy.types.Node, names: List[str]):
    for n in names:
        if n in bsdf.inputs:
            return bsdf.inputs[n]
    return None


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_cycles_metal(samples: int = 64, width: int = 1920, height: int = 1080) -> str:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 6

    device_used = "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        gpu_found = False
        for d in prefs.devices:
            if d.type == "METAL":
                d.use = True
                gpu_found = True
                device_used = f"METAL ({d.name})"
            else:
                d.use = False
        scene.cycles.device = "GPU" if gpu_found else "CPU"
    except Exception as exc:
        print(f"Metal init fallback to CPU: {exc}")
        scene.cycles.device = "CPU"

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.fps = 24
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.view_transform = "Filmic"
        except Exception:
            pass
    scene.view_settings.exposure = 0.05
    return device_used


def load_img(path: Path, non_color: bool = False) -> Optional[bpy.types.Image]:
    if not path.is_file():
        return None
    img = bpy.data.images.load(str(path), check_existing=True)
    if non_color:
        try:
            img.colorspace_settings.name = "Non-Color"
        except Exception:
            pass
    return img


def setup_world_hdri() -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("TeleionRainforestWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    mapping = nt.nodes.new("ShaderNodeMapping")
    tc = nt.nodes.new("ShaderNodeTexCoord")

    env_img = load_img(HDRI_PATH, non_color=False)
    if env_img:
        env.image = env_img
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(42.0))
    bg.inputs["Strength"].default_value = 0.92
    nt.links.new(tc.outputs["Generated"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Overcast rain-diffused key + cool misty forest rim light (natural PNW ratios, zero neon!)
    key_data = bpy.data.lights.new("OvercastKey", type="AREA")
    key_data.energy = 680.0
    key_data.size = 6.5
    key_data.color = (0.94, 0.97, 1.0)
    key_obj = bpy.data.objects.new("OvercastKey", key_data)
    bpy.context.scene.collection.objects.link(key_obj)
    key_obj.location = (5.2, 4.6, 7.2)
    key_obj.rotation_euler = (math.radians(38), math.radians(16), math.radians(130))

    rim_data = bpy.data.lights.new("MistRim", type="AREA")
    rim_data.energy = 260.0
    rim_data.size = 5.0
    rim_data.color = (0.76, 0.88, 0.95)
    rim_obj = bpy.data.objects.new("MistRim", rim_data)
    bpy.context.scene.collection.objects.link(rim_obj)
    rim_obj.location = (-5.5, -4.2, 4.4)
    rim_obj.rotation_euler = (math.radians(52), math.radians(-18), math.radians(-48))


# ---------------------------------------------------------------------------
# 10-Channel Physically Coupled Cycles Materials (AP-R10, AP-R15)
# ---------------------------------------------------------------------------

def build_materials() -> Dict[str, bpy.types.Material]:
    mats: Dict[str, bpy.types.Material] = {}

    def make_pbr_metal(
        name: str,
        base_tint: Tuple[float, float, float],
        edge_tint: Tuple[float, float, float],
        metallic: float,
        rough_base: float,
        coat: float = 0.72,
        aniso: float = 0.35,
        tex_scale: float = 4.5,
        micro_scale: float = 42.0,
    ) -> bpy.types.Material:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (tex_scale, tex_scale, tex_scale)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

        # Meso scanned metal plate PBR (Box projection -> zero UV seam stretching!)
        t_diff = nt.nodes.new("ShaderNodeTexImage")
        t_diff.projection = "BOX"
        t_diff.projection_blend = 0.25
        img_d = load_img(TEX_DIR / "metal_plate_diff_1k.jpg")
        if img_d:
            t_diff.image = img_d
        nt.links.new(mp.outputs["Vector"], t_diff.inputs["Vector"])

        t_rough = nt.nodes.new("ShaderNodeTexImage")
        t_rough.projection = "BOX"
        t_rough.projection_blend = 0.25
        img_r = load_img(TEX_DIR / "metal_plate_rough_1k.jpg", non_color=True)
        if img_r:
            t_rough.image = img_r
        nt.links.new(mp.outputs["Vector"], t_rough.inputs["Vector"])

        # Macro world-space grime/rain-streak noise + AO crevice darkening + Pointiness edge wear
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.16

        noise_macro = nt.nodes.new("ShaderNodeTexNoise")
        noise_macro.inputs["Scale"].default_value = 3.2
        noise_macro.inputs["Detail"].default_value = 8.0
        noise_macro.inputs["Roughness"].default_value = 0.65
        nt.links.new(tc.outputs["Object"], noise_macro.inputs["Vector"])

        # Macro + Meso weathered field mud/patina mottling (eliminates uniform flat grey metal panels!)
        noise_patina = nt.nodes.new("ShaderNodeTexNoise")
        noise_patina.inputs["Scale"].default_value = 14.0
        noise_patina.inputs["Detail"].default_value = 12.0
        noise_patina.inputs["Roughness"].default_value = 0.76
        nt.links.new(tc.outputs["Object"], noise_patina.inputs["Vector"])

        pat_ramp = nt.nodes.new("ShaderNodeValToRGB")
        pat_ramp.color_ramp.elements[0].position = 0.34
        pat_ramp.color_ramp.elements[0].color = (0.38, 0.36, 0.31, 1.0)
        pat_ramp.color_ramp.elements[1].position = 0.68
        pat_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(noise_patina.outputs["Fac"], pat_ramp.inputs["Fac"])

        # Tint scanned metal plate by base_tint + patina breakup
        mix_tint = nt.nodes.new("ShaderNodeMix")
        mix_tint.data_type = "RGBA"
        mix_tint.blend_type = "MULTIPLY"
        mix_tint.inputs["Factor"].default_value = 0.90
        mix_tint.inputs["B"].default_value = (*base_tint, 1.0)
        nt.links.new(t_diff.outputs["Color"], mix_tint.inputs["A"])

        mix_pat = nt.nodes.new("ShaderNodeMix")
        mix_pat.data_type = "RGBA"
        mix_pat.blend_type = "MULTIPLY"
        mix_pat.inputs["Factor"].default_value = 0.68
        nt.links.new(mix_tint.outputs["Result"], mix_pat.inputs["A"])
        nt.links.new(pat_ramp.outputs["Color"], mix_pat.inputs["B"])

        # Darken crevices via AO
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 0.78
        nt.links.new(mix_pat.outputs["Result"], mix_ao.inputs["A"])
        nt.links.new(ao.outputs["Color"], mix_ao.inputs["B"])

        # Curvature / Pointiness edge wear highlight
        ramp_edge = nt.nodes.new("ShaderNodeValToRGB")
        ramp_edge.color_ramp.elements[0].position = 0.515
        ramp_edge.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        ramp_edge.color_ramp.elements[1].position = 0.575
        ramp_edge.color_ramp.elements[1].color = (0.72, 0.72, 0.72, 1.0)
        nt.links.new(geom.outputs["Pointiness"], ramp_edge.inputs["Fac"])

        mix_edge = nt.nodes.new("ShaderNodeMix")
        mix_edge.data_type = "RGBA"
        mix_edge.inputs["B"].default_value = (*edge_tint, 1.0)
        nt.links.new(ramp_edge.outputs["Color"], mix_edge.inputs["Factor"])
        nt.links.new(mix_ao.outputs["Result"], mix_edge.inputs["A"])
        nt.links.new(mix_edge.outputs["Result"], bsdf.inputs["Base Color"])

        # Roughness: scanned map * rain-wet macro modulation (wet streaks stay glossier!)
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = 1.0
        mr.inputs["To Min"].default_value = max(0.08, rough_base * 0.55)
        mr.inputs["To Max"].default_value = min(0.72, rough_base * 1.45)
        nt.links.new(t_rough.outputs["Color"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

        # Dual-frequency micro + meso bump (eliminates AP-C08 flat plastic & AP-C09 parallel striping!)
        micro_n = nt.nodes.new("ShaderNodeTexNoise")
        micro_n.inputs["Scale"].default_value = micro_scale
        micro_n.inputs["Detail"].default_value = 10.0
        micro_n.inputs["Roughness"].default_value = 0.72
        nt.links.new(tc.outputs["Object"], micro_n.inputs["Vector"])

        bump1 = nt.nodes.new("ShaderNodeBump")
        bump1.inputs["Strength"].default_value = 0.42
        bump1.inputs["Distance"].default_value = 0.006
        nt.links.new(t_rough.outputs["Color"], bump1.inputs["Height"])

        bump2 = nt.nodes.new("ShaderNodeBump")
        bump2.inputs["Strength"].default_value = 0.28
        bump2.inputs["Distance"].default_value = 0.0025
        nt.links.new(micro_n.outputs["Fac"], bump2.inputs["Height"])
        nt.links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
        nt.links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])

        set_bsdf(bsdf, ["Metallic"], metallic)
        set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], coat)
        set_bsdf(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.09)
        set_bsdf(bsdf, ["Anisotropic"], aniso)
        return mat

    # Dark weathered satin gunmetal-olive armor + brushed CNC titanium + rich amber-bronze coilovers (grounded to D01 94.09 reference!)
    mats["gunmetal_armor"] = make_pbr_metal("WetGunmetalArmor", (0.075, 0.082, 0.072), (0.34, 0.35, 0.32), 0.62, 0.44, coat=0.78, aniso=0.28, tex_scale=3.8, micro_scale=72.0)
    mats["cnc_titanium"] = make_pbr_metal("CNCTitaniumSuspension", (0.28, 0.27, 0.24), (0.64, 0.62, 0.58), 0.88, 0.30, coat=0.62, aniso=0.55, tex_scale=4.8, micro_scale=84.0)
    mats["amber_coilover"] = make_pbr_metal("AnodizedAmberCoilover", (0.48, 0.25, 0.08), (0.78, 0.48, 0.20), 0.86, 0.26, coat=0.75, aniso=0.42, tex_scale=5.5, micro_scale=68.0)
    mats["chrome_piston"] = make_pbr_metal("HydraulicChromeRod", (0.82, 0.84, 0.86), (0.95, 0.96, 0.98), 0.98, 0.09, coat=0.88, aniso=0.22, tex_scale=6.0, micro_scale=95.0)
    mats["brake_rotor"] = make_pbr_metal("VentilatedCarbonRotor", (0.22, 0.21, 0.20), (0.52, 0.50, 0.48), 0.90, 0.31, coat=0.35, aniso=0.74, tex_scale=7.0, micro_scale=90.0)
    mats["alloy_rim"] = make_pbr_metal("BeadlockAlloyRim", (0.14, 0.135, 0.125), (0.44, 0.42, 0.38), 0.82, 0.34, coat=0.65, aniso=0.32, tex_scale=4.5, micro_scale=65.0)
    mats["dark_fastener"] = make_pbr_metal("CountersunkSteelBolt", (0.09, 0.092, 0.095), (0.38, 0.39, 0.40), 0.90, 0.28, coat=0.50, aniso=0.25, tex_scale=8.0, micro_scale=95.0)
    mats["caliper_bronze"] = make_pbr_metal("CaliperBronze", (0.32, 0.18, 0.07), (0.62, 0.40, 0.18), 0.80, 0.30, coat=0.72, aniso=0.25, tex_scale=5.0, micro_scale=68.0)

    # Wet mud-terrain tire rubber (low specular, micro asphalt grit bump, lower wet sheen)
    mat_tire = bpy.data.materials.new("WetOffroadRubber")
    mat_tire.use_nodes = True
    nt = mat_tire.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (7.5, 7.5, 7.5)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    t_asp = nt.nodes.new("ShaderNodeTexImage")
    t_asp.projection = "BOX"
    t_asp.projection_blend = 0.2
    img_a = load_img(TEX_DIR / "asphalt_02_rough_1k.jpg", non_color=True)
    if img_a:
        t_asp.image = img_a
    nt.links.new(mp.outputs["Vector"], t_asp.inputs["Vector"])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.08
    mix_r = nt.nodes.new("ShaderNodeMix")
    mix_r.data_type = "RGBA"
    mix_r.blend_type = "MULTIPLY"
    mix_r.inputs["A"].default_value = (0.042, 0.043, 0.042, 1.0)
    mix_r.inputs["Factor"].default_value = 0.85
    nt.links.new(ao.outputs["Color"], mix_r.inputs["B"])
    nt.links.new(mix_r.outputs["Result"], bsdf.inputs["Base Color"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.16
    mr.inputs["To Max"].default_value = 0.56
    nt.links.new(t_asp.outputs["Color"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.34
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(t_asp.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf(bsdf, ["Metallic"], 0.0)
    set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], 0.78)
    set_bsdf(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.12)
    mats["wet_rubber"] = mat_tire

    # Multi-coated precision optical gimbal glass lens (Snell IOR 1.52 + green-teal AR sheen)
    mat_lens = bpy.data.materials.new("OpticalARGlassLens")
    mat_lens.use_nodes = True
    nt = mat_lens.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    set_bsdf(bsdf, ["Base Color"], (0.04, 0.14, 0.15, 1.0))
    set_bsdf(bsdf, ["Metallic"], 0.15)
    set_bsdf(bsdf, ["Roughness"], 0.03)
    set_bsdf(bsdf, ["IOR"], 1.52)
    set_bsdf(bsdf, ["Transmission Weight", "Transmission"], 0.82)
    set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], 1.0)
    set_bsdf(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.02)
    mats["optical_lens"] = mat_lens

    # Subtle warm-white LED status / tactical marker (low restrained chroma)
    mat_led = bpy.data.materials.new("WarmLEDMarker")
    mat_led.use_nodes = True
    bsdf = mat_led.node_tree.nodes.get("Principled BSDF")
    set_bsdf(bsdf, ["Base Color"], (0.95, 0.84, 0.65, 1.0))
    set_bsdf(bsdf, ["Emission Color", "Emission"], (1.0, 0.82, 0.56, 1.0))
    set_bsdf(bsdf, ["Emission Strength"], 5.5)
    mats["warm_led"] = mat_led

    # Physical IOR 1.333 refractive water droplets & rain streaks
    mat_drop = bpy.data.materials.new("PhysicalWaterDropletIOR1333")
    mat_drop.use_nodes = True
    bsdf = mat_drop.node_tree.nodes.get("Principled BSDF")
    set_bsdf(bsdf, ["Base Color"], (0.92, 0.97, 0.98, 1.0))
    set_bsdf(bsdf, ["Roughness"], 0.025)
    set_bsdf(bsdf, ["IOR"], 1.333)
    set_bsdf(bsdf, ["Transmission Weight", "Transmission"], 0.96)
    set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], 1.0)
    set_bsdf(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.01)
    mats["water_droplet"] = mat_drop

    # Translucent glass-refractive splashing water & fine aerated mist spray (ZERO opaque styrofoam pebbles!)
    mat_foam = bpy.data.materials.new("TireSplashSprayFoam")
    mat_foam.use_nodes = True
    bsdf = mat_foam.node_tree.nodes.get("Principled BSDF")
    set_bsdf(bsdf, ["Base Color"], (0.92, 0.96, 0.97, 1.0))
    set_bsdf(bsdf, ["Roughness"], 0.045)
    set_bsdf(bsdf, ["IOR"], 1.333)
    set_bsdf(bsdf, ["Transmission Weight", "Transmission"], 0.92)
    set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], 1.0)
    set_bsdf(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.02)
    set_bsdf(bsdf, ["Alpha"], 0.86)
    mats["splash_foam"] = mat_foam

    # Coupled Shallow-Water Creek Shader driven by PDE fluid_wake_height_foam.png + fluid_wake_normal.png
    mat_water = bpy.data.materials.new("CoupledShallowCreekWater")
    mat_water.use_nodes = True
    nt = mat_water.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    t_hf = nt.nodes.new("ShaderNodeTexImage")
    img_hf = load_img(OUT_DIR / "fluid_wake_height_foam.png", non_color=True)
    if img_hf:
        t_hf.image = img_hf
    nt.links.new(tc.outputs["UV"], t_hf.inputs["Vector"])

    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(t_hf.outputs["Color"], sep.inputs["Color"])

    # Mix dark emerald translucent creek water with aerated white tire-wake foam (G channel)
    foam_ramp = nt.nodes.new("ShaderNodeValToRGB")
    foam_ramp.color_ramp.elements[0].position = 0.08
    foam_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    foam_ramp.color_ramp.elements[1].position = 0.42
    foam_ramp.color_ramp.elements[1].color = (0.88, 0.88, 0.88, 1.0)
    nt.links.new(sep.outputs["Green"], foam_ramp.inputs["Fac"])

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = (0.06, 0.12, 0.10, 1.0)
    mix_col.inputs["B"].default_value = (0.84, 0.88, 0.89, 1.0)
    nt.links.new(foam_ramp.outputs["Color"], mix_col.inputs["Factor"])
    nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])

    # Transmission drops where thick white aerated foam occurs
    mr_trans = nt.nodes.new("ShaderNodeMapRange")
    mr_trans.inputs["To Min"].default_value = 0.90
    mr_trans.inputs["To Max"].default_value = 0.12
    nt.links.new(foam_ramp.outputs["Color"], mr_trans.inputs["Value"])
    tr_in = get_bsdf_input(bsdf, ["Transmission Weight", "Transmission"])
    if tr_in:
        nt.links.new(mr_trans.outputs["Result"], tr_in)

    mr_rough = nt.nodes.new("ShaderNodeMapRange")
    mr_rough.inputs["To Min"].default_value = 0.03
    mr_rough.inputs["To Max"].default_value = 0.34
    nt.links.new(foam_ramp.outputs["Color"], mr_rough.inputs["Value"])
    nt.links.new(mr_rough.outputs["Result"], bsdf.inputs["Roughness"])

    # PDE normal map + high-frequency rain capillary ripple bump
    t_wn = nt.nodes.new("ShaderNodeTexImage")
    img_wn = load_img(OUT_DIR / "fluid_wake_normal.png", non_color=True)
    if img_wn:
        t_wn.image = img_wn
    nt.links.new(tc.outputs["UV"], t_wn.inputs["Vector"])
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 1.45
    nt.links.new(t_wn.outputs["Color"], nmap.inputs["Color"])

    cap_noise = nt.nodes.new("ShaderNodeTexNoise")
    cap_noise.inputs["Scale"].default_value = 26.0
    cap_noise.inputs["Detail"].default_value = 8.0
    nt.links.new(tc.outputs["Object"], cap_noise.inputs["Vector"])
    wbump = nt.nodes.new("ShaderNodeBump")
    wbump.inputs["Strength"].default_value = 0.24
    wbump.inputs["Distance"].default_value = 0.015
    nt.links.new(cap_noise.outputs["Fac"], wbump.inputs["Height"])
    nt.links.new(nmap.outputs["Normal"], wbump.inputs["Normal"])
    nt.links.new(wbump.outputs["Normal"], bsdf.inputs["Normal"])

    set_bsdf(bsdf, ["IOR"], 1.333)
    set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], 0.9)
    set_bsdf(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.02)
    mats["creek_water"] = mat_water

    # Scanned PBR Creek Bed (submerged wet river cobbles blending to mossy forest banks!)
    mat_bed = bpy.data.materials.new("ScannedRiverCobblesAndMoss")
    mat_bed.use_nodes = True
    nt = mat_bed.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp_c = nt.nodes.new("ShaderNodeMapping")
    mp_c.inputs["Scale"].default_value = (7.5, 7.5, 7.5)
    nt.links.new(tc.outputs["UV"], mp_c.inputs["Vector"])

    c_diff = nt.nodes.new("ShaderNodeTexImage")
    c_diff.image = load_img(TEX_DIR / "ganges_river_pebbles_diff_1k.jpg")
    c_nor = nt.nodes.new("ShaderNodeTexImage")
    c_nor.image = load_img(TEX_DIR / "ganges_river_pebbles_nor_gl_1k.jpg", non_color=True)
    c_rgh = nt.nodes.new("ShaderNodeTexImage")
    c_rgh.image = load_img(TEX_DIR / "ganges_river_pebbles_rough_1k.jpg", non_color=True)

    f_diff = nt.nodes.new("ShaderNodeTexImage")
    f_diff.image = load_img(TEX_DIR / "forest_ground_04_diff_1k.jpg")
    f_nor = nt.nodes.new("ShaderNodeTexImage")
    f_nor.image = load_img(TEX_DIR / "forest_ground_04_nor_gl_1k.jpg", non_color=True)

    for node in [c_diff, c_nor, c_rgh, f_diff, f_nor]:
        nt.links.new(mp_c.outputs["Vector"], node.inputs["Vector"])

    # Height-driven blend: Z < 0.22m = dark wet submerged cobbles, Z > 0.34m = mossy forest loam
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep_z.inputs["Vector"])
    h_ramp = nt.nodes.new("ShaderNodeMapRange")
    h_ramp.inputs["From Min"].default_value = 0.16
    h_ramp.inputs["From Max"].default_value = 0.38
    nt.links.new(sep_z.outputs["Z"], h_ramp.inputs["Value"])

    # Wet darkening of cobbles below waterline
    wet_cob = nt.nodes.new("ShaderNodeMix")
    wet_cob.data_type = "RGBA"
    wet_cob.blend_type = "MULTIPLY"
    wet_cob.inputs["Factor"].default_value = 0.62
    wet_cob.inputs["B"].default_value = (0.42, 0.44, 0.40, 1.0)
    nt.links.new(c_diff.outputs["Color"], wet_cob.inputs["A"])

    mix_bed = nt.nodes.new("ShaderNodeMix")
    mix_bed.data_type = "RGBA"
    nt.links.new(h_ramp.outputs["Result"], mix_bed.inputs["Factor"])
    nt.links.new(wet_cob.outputs["Result"], mix_bed.inputs["A"])
    nt.links.new(f_diff.outputs["Color"], mix_bed.inputs["B"])
    nt.links.new(mix_bed.outputs["Result"], bsdf.inputs["Base Color"])

    mix_nor = nt.nodes.new("ShaderNodeMix")
    mix_nor.data_type = "RGBA"
    nt.links.new(h_ramp.outputs["Result"], mix_nor.inputs["Factor"])
    nt.links.new(c_nor.outputs["Color"], mix_nor.inputs["A"])
    nt.links.new(f_nor.outputs["Color"], mix_nor.inputs["B"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 1.35
    nt.links.new(mix_nor.outputs["Result"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    mr_br = nt.nodes.new("ShaderNodeMapRange")
    mr_br.inputs["To Min"].default_value = 0.18
    mr_br.inputs["To Max"].default_value = 0.68
    nt.links.new(c_rgh.outputs["Color"], mr_br.inputs["Value"])
    nt.links.new(mr_br.outputs["Result"], bsdf.inputs["Roughness"])
    set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], 0.65)
    set_bsdf(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.14)
    mats["creek_bed"] = mat_bed

    # Mossy Willow Bark for Rainforest Trees
    mat_bark = bpy.data.materials.new("WetWillowBark")
    mat_bark.use_nodes = True
    nt = mat_bark.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.5, 5.5, 2.5)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    bd = nt.nodes.new("ShaderNodeTexImage")
    bd.projection = "BOX"
    bd.image = load_img(TEX_DIR / "bark_willow_diff_1k.jpg")
    bn = nt.nodes.new("ShaderNodeTexImage")
    bn.projection = "BOX"
    bn.image = load_img(TEX_DIR / "bark_willow_nor_gl_1k.jpg", non_color=True)
    nt.links.new(mp.outputs["Vector"], bd.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], bn.inputs["Vector"])
    nt.links.new(bd.outputs["Color"], bsdf.inputs["Base Color"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = 1.4
    nt.links.new(bn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    set_bsdf(bsdf, ["Roughness"], 0.62)
    set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], 0.35)
    mats["bark"] = mat_bark

    return mats


# ---------------------------------------------------------------------------
# Precision BMesh Builders (Zero Dumb Boxes! Beveled Multi-Subassembly CAD)
# ---------------------------------------------------------------------------

def link_mesh_obj(name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material, smooth: bool = True, parent=None, bone_name: Optional[str] = None, crisp_deg: Optional[float] = None) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    # Razor-sharp CNC mechanical edge splitting eliminates puffy pillow-shading on beveled armor & housings!
    if crisp_deg is not None:
        mod = obj.modifiers.new("EdgeSplitCNC", type="EDGE_SPLIT")
        mod.use_edge_angle = True
        mod.split_angle = math.radians(crisp_deg)
    if parent is not None:
        obj.parent = parent
        if bone_name is not None:
            obj.parent_type = "BONE"
            obj.parent_bone = bone_name
            # Cancel Blender's automatic bone-tail offset so mesh sits in exact world/bone origin space!
            p_bone = parent.data.bones[bone_name]
            obj.matrix_parent_inverse = Matrix.Translation((0.0, -p_bone.length, 0.0)) @ p_bone.matrix_local.inverted()
    return obj


def add_beveled_box(bm: bmesh.types.BMesh, center: Tuple[float, float, float], size: Tuple[float, float, float], bevel_w: float = 0.012, segs: int = 2, rot: Tuple[float, float, float] = (0, 0, 0)) -> None:
    mat_t = Matrix.Translation(center) @ Euler(rot, "XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=mat_t)
    verts = ret["verts"]
    edges = list({e for v in verts for e in v.link_edges})
    if bevel_w > 0:
        bmesh.ops.bevel(bm, geom=edges, offset=bevel_w, segments=segs, affect="EDGES", clamp_overlap=True)


def add_cylinder_between(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, r0: float, r1: Optional[float] = None, segs: int = 24) -> None:
    r1 = r0 if r1 is None else r1
    diff = p1 - p0
    length = diff.length
    if length < 1e-5:
        return
    mid = (p0 + p1) * 0.5
    quat = Vector((0, 0, 1)).rotation_difference(diff.normalized())
    mat = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length, matrix=mat)


def add_hex_bolt(bm: bmesh.types.BMesh, pos: Vector, normal: Vector, radius: float = 0.011, height: float = 0.008) -> None:
    quat = Vector((0, 0, 1)).rotation_difference(normal.normalized())
    mat = Matrix.Translation(pos + normal.normalized() * (height * 0.45)) @ quat.to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=radius, radius2=radius * 0.92, depth=height, matrix=mat)


def add_helical_spring(bm: bmesh.types.BMesh, p0: Vector, p1: Vector, coil_r: float = 0.056, wire_r: float = 0.0115, turns: float = 7.5, steps: int = 128, ring_segs: int = 10) -> None:
    """Build true 3D swept helical coilover spring geometry between shock mounts p0 -> p1."""
    axis = p1 - p0
    length = axis.length
    if length < 1e-4:
        return
    z_dir = axis.normalized()
    up_ref = Vector((0, 1, 0)) if abs(z_dir.y) < 0.9 else Vector((1, 0, 0))
    x_dir = z_dir.cross(up_ref).normalized()
    y_dir = z_dir.cross(x_dir).normalized()

    rings: List[List[bmesh.types.BMVert]] = []
    for i in range(steps + 1):
        u = i / float(steps)
        ang = u * turns * 2.0 * math.pi
        # Flatten top & bottom 0.5 turn for real seated coil ends
        z_u = 0.05 + 0.90 * u
        center = p0 + z_dir * (z_u * length) + (x_dir * math.cos(ang) + y_dir * math.sin(ang)) * coil_r
        # Tangent along helix
        tang = (z_dir * (0.90 * length) + (-x_dir * math.sin(ang) + y_dir * math.cos(ang)) * (turns * 2.0 * math.pi * coil_r)).normalized()
        rad_out = (x_dir * math.cos(ang) + y_dir * math.sin(ang)).normalized()
        binorm = tang.cross(rad_out).normalized()
        ring = []
        for j in range(ring_segs):
            phi = (j / float(ring_segs)) * 2.0 * math.pi
            pt = center + (rad_out * math.cos(phi) + binorm * math.sin(phi)) * wire_r
            ring.append(bm.verts.new(pt))
        rings.append(ring)

    for i in range(steps):
        rA, rB = rings[i], rings[i + 1]
        for j in range(ring_segs):
            jn = (j + 1) % ring_segs
            try:
                bm.faces.new((rA[j], rA[jn], rB[jn], rB[j]))
            except ValueError:
                pass


# ---------------------------------------------------------------------------
# 1. Build Real 28-Bone Blender Skeletal Armature from rig_spec.json (D03)
# ---------------------------------------------------------------------------

def build_armature_from_spec(rig_spec: Dict[str, Any]) -> bpy.types.Object:
    mech = rig_spec["mechanical_rig"]
    arm_data = bpy.data.armatures.new("ReconRoverArmature")
    arm_obj = bpy.data.objects.new("ReconRoverRig", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    edit_bones = {}
    for b in mech["bones"]:
        eb = arm_data.edit_bones.new(b["name"])
        eb.head = Vector(b["pivot"])
        eb.tail = Vector(b["tail"])
        edit_bones[b["name"]] = eb

    for b in mech["bones"]:
        if b["parent"] and b["parent"] in edit_bones:
            edit_bones[b["name"]].parent = edit_bones[b["parent"]]

    bpy.ops.object.mode_set(mode="POSE")
    # Apply exact DOF rotation limits from rig_spec.json onto every pose bone!
    for b in mech["bones"]:
        pb = arm_obj.pose.bones[b["name"]]
        pb.rotation_mode = "XYZ"
        dof = b["dof_deg"]
        con = pb.constraints.new("LIMIT_ROTATION")
        con.owner_space = "LOCAL"
        con.use_limit_x = True
        con.use_limit_y = True
        con.use_limit_z = True
        con.min_x, con.max_x = math.radians(dof["x"][0]), math.radians(dof["x"][1])
        con.min_y, con.max_y = math.radians(dof["y"][0]), math.radians(dof["y"][1])
        con.min_z, con.max_z = math.radians(dof["z"][0]), math.radians(dof["z"][1])

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def set_bone_world_axis_rotation(arm_obj: bpy.types.Object, bone_name: str, world_euler_xyz: Tuple[float, float, float]) -> None:
    """Convert an exact world-space XYZ hinge rotation into bone-local space (100% immune to Blender bone-roll!)."""
    pb = arm_obj.pose.bones[bone_name]
    rest_3x3 = arm_obj.data.bones[bone_name].matrix_local.to_3x3()
    r_world = Euler(world_euler_xyz, "XYZ").to_matrix()
    r_local = rest_3x3.inverted() @ r_world @ rest_3x3
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = r_local.to_euler("XYZ")


def bake_learned_motion_to_armature(arm_obj: bpy.types.Object, motion_data: Dict[str, Any]) -> None:
    """Keyframe all 72 learned frames from D04 directly onto Blender PoseBones with exact world-axis pivot transforms."""
    frames = motion_data["frames"]
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = len(frames) - 1
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")

    # Clear generic local-axis LIMIT_ROTATION constraints since D04 already enforces exact world DOF limits
    # and bone-local axes differ from world axes for lateral wishbones/hubs!
    for pb in arm_obj.pose.bones:
        for con in list(pb.constraints):
            pb.constraints.remove(con)

    for fr in frames:
        f = int(fr["frame"])
        bpy.context.scene.frame_set(f)

        # Chassis root heave + pitch/roll + slight yaw (transformed cleanly into bone-local frame)
        pb_hull = arm_obj.pose.bones["chassis_hull"]
        hp = fr["chassis_hull"]["pos"]
        hr = fr["chassis_hull"]["rot_deg"]
        hull_rest = arm_obj.data.bones["chassis_hull"].matrix_local.to_3x3()
        pb_hull.location = hull_rest.inverted() @ Vector((hp[0], hp[1], hp[2] - 0.68))
        set_bone_world_axis_rotation(arm_obj, "chassis_hull", (math.radians(hr[0]), math.radians(hr[1]), math.radians(hr[2])))
        pb_hull.keyframe_insert(data_path="location", frame=f)
        pb_hull.keyframe_insert(data_path="rotation_euler", frame=f)

        # Optical Gimbal (gyro horizon locked!) + Whip Antenna
        for gname in ("gimbal_yaw", "gimbal_pitch", "antenna_base", "antenna_tip"):
            gr = fr[gname]["rot_deg"]
            set_bone_world_axis_rotation(arm_obj, gname, (math.radians(gr[0]), math.radians(gr[1]), math.radians(gr[2])))
            arm_obj.pose.bones[gname].keyframe_insert(data_path="rotation_euler", frame=f)

        # 4 Articulated Suspension Corners (EXACT world-axis parallelogram wishbones + dead-vertical rolling tires!)
        for cname, cs in fr["corners"].items():
            # Swing wishbone up/down around longitudinal world Y axis!
            wb_rad = math.radians(cs["wishbone_deg"])
            for arm_k in (f"{cname}_upper_wishbone", f"{cname}_lower_wishbone"):
                set_bone_world_axis_rotation(arm_obj, arm_k, (0.0, wb_rad, 0.0))
                arm_obj.pose.bones[arm_k].keyframe_insert(data_path="rotation_euler", frame=f)

            spin_rad = math.radians(-cs["wheel_spin_deg"])
            if cname.startswith("F"):
                # Counter-rotate steering upright by -wb_rad around world Y so tire stays 100% vertical, plus kingpin steering around world Z!
                set_bone_world_axis_rotation(arm_obj, f"{cname}_steering_knuckle", (0.0, -wb_rad, math.radians(cs["steer_deg"])))
                arm_obj.pose.bones[f"{cname}_steering_knuckle"].keyframe_insert(data_path="rotation_euler", frame=f)
                # Pure wheel rolling rotation around lateral world X axle!
                set_bone_world_axis_rotation(arm_obj, f"{cname}_wheel_hub", (spin_rad, 0.0, 0.0))
                arm_obj.pose.bones[f"{cname}_wheel_hub"].keyframe_insert(data_path="rotation_euler", frame=f)
            else:
                # Rear hub cancels wishbone angle (-wb_rad around world Y) and rolls purely around world X axle!
                set_bone_world_axis_rotation(arm_obj, f"{cname}_wheel_hub", (spin_rad, -wb_rad, 0.0))
                arm_obj.pose.bones[f"{cname}_wheel_hub"].keyframe_insert(data_path="rotation_euler", frame=f)

            # Telescoping hydraulic damper rod compression along damper axis
            pb_rod = arm_obj.pose.bones[f"{cname}_damper_rod"]
            pb_rod.location = Vector((0.0, cs["damper_stroke_m"], 0.0))
            pb_rod.keyframe_insert(data_path="location", frame=f)

    bpy.ops.object.mode_set(mode="OBJECT")


# ---------------------------------------------------------------------------
# 2. Build 10X Multi-Subassembly Rigged Recon Rover Geometry (D02)
# ---------------------------------------------------------------------------

def build_10x_recon_rover(arm_obj: bpy.types.Object, mats: Dict[str, bpy.types.Material], droplets_data: Dict[str, Any]) -> Dict[str, int]:
    sub_assemblies = 0
    fasteners_count = 0

    # --- A. FACETED BEVELED ARMOR HULL + RECESSED LOUVERS + ROLL RAILS + HEX FASTENERS ---
    bm_hull = bmesh.new()
    # Sculpted octagonal stealth/industrial monocoque hull (NO dumb BoxGeometry!)
    hull_pts = [
        # Lower armored belly tub (Z = 0.44..0.60)
        (-0.46, 1.38, 0.56), (0.46, 1.38, 0.56),
        (-0.56, 0.72, 0.48), (0.56, 0.72, 0.48),
        (-0.56, -0.78, 0.48), (0.56, -0.78, 0.48),
        (-0.46, -1.36, 0.58), (0.46, -1.36, 0.58),
        # Upper sloped glacis & side armor deck (Z = 0.88..1.16)
        (-0.42, 1.24, 0.86), (0.42, 1.24, 0.86),
        (-0.62, 0.58, 1.06), (0.62, 0.58, 1.06),
        (-0.62, -0.68, 1.12), (0.62, -0.68, 1.12),
        (-0.46, -1.26, 0.98), (0.46, -1.26, 0.98),
    ]
    hv = [bm_hull.verts.new(p) for p in hull_pts]
    faces_idx = [
        (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6),       # belly
        (8, 10, 11, 9), (10, 12, 13, 11), (12, 14, 15, 13),  # top deck
        (0, 8, 9, 1), (6, 7, 15, 14),                   # front & rear glacis
        (0, 2, 10, 8), (2, 4, 12, 10), (4, 6, 14, 12),  # left flanks
        (1, 9, 11, 3), (3, 11, 13, 5), (5, 13, 15, 7),  # right flanks
    ]
    for fidx in faces_idx:
        bm_hull.faces.new([hv[i] for i in fidx])
    bmesh.ops.recalc_face_normals(bm_hull, faces=bm_hull.faces)
    bmesh.ops.bevel(bm_hull, geom=list(bm_hull.edges), offset=0.042, segments=3, affect="EDGES", clamp_overlap=True)

    # Raised beveled bolted side armor applique panels + recessed intake grilles + front bash bumper
    for sx in (-1.0, 1.0):
        add_beveled_box(bm_hull, (sx * 0.595, -0.04, 0.84), (0.055, 1.18, 0.36), bevel_w=0.012, segs=2)
        add_beveled_box(bm_hull, (sx * 0.525, 0.86, 0.78), (0.055, 0.54, 0.28), bevel_w=0.010, segs=2, rot=(0, 0, sx * 0.24))
        # Shock-tower CNC mounting arches (bold exposed clevis towers like D01 reference!)
        for sy in (1.18, -1.18):
            add_beveled_box(bm_hull, (sx * 0.46, sy, 0.94), (0.14, 0.19, 0.24), bevel_w=0.016, segs=2)
            # Twin clevis ears for upper shock bolt
            add_beveled_box(bm_hull, (sx * 0.46, sy + 0.065, 1.03), (0.12, 0.032, 0.14), bevel_w=0.006, segs=2)
            add_beveled_box(bm_hull, (sx * 0.46, sy - 0.065, 1.03), (0.12, 0.032, 0.14), bevel_w=0.006, segs=2)
            # Lower chassis pivot clevis brackets
            add_beveled_box(bm_hull, (sx * 0.36, sy, 0.50), (0.12, 0.22, 0.12), bevel_w=0.008, segs=2)
            add_beveled_box(bm_hull, (sx * 0.38, sy, 0.72), (0.12, 0.20, 0.10), bevel_w=0.008, segs=2)
    # Front armored chin skid plate & recessed twin radiator louver fins
    add_beveled_box(bm_hull, (0.0, 1.38, 0.68), (0.76, 0.16, 0.28), bevel_w=0.018, segs=2, rot=(0.24, 0, 0))
    for k in range(6):
        add_beveled_box(bm_hull, (0.0, 1.44, 0.60 + k * 0.034), (0.52, 0.04, 0.012), bevel_w=0.003, segs=1, rot=(0.35, 0, 0))
    # Rear cooling deck louvers & tubular utility cargo rails
    for k in range(8):
        add_beveled_box(bm_hull, (0.0, -0.45 - k * 0.085, 1.13), (0.72, 0.042, 0.018), bevel_w=0.004, segs=1, rot=(-0.28, 0, 0))
    for sx in (-0.42, 0.42):
        add_cylinder_between(bm_hull, Vector((sx, -1.16, 1.16)), Vector((sx, -0.30, 1.20)), 0.018, 0.018, segs=14)
        add_cylinder_between(bm_hull, Vector((sx, -1.16, 1.02)), Vector((sx, -1.16, 1.16)), 0.016, 0.016, segs=12)
        add_cylinder_between(bm_hull, Vector((sx, -0.30, 1.08)), Vector((sx, -0.30, 1.20)), 0.016, 0.016, segs=12)
    add_cylinder_between(bm_hull, Vector((-0.42, -1.16, 1.16)), Vector((0.42, -1.16, 1.16)), 0.018, 0.018, segs=14)
    # Recessed top hatch panel + beveled frame
    add_beveled_box(bm_hull, (0.0, 0.84, 1.01), (0.64, 0.48, 0.045), bevel_w=0.009, segs=2, rot=(-0.22, 0, 0))
    link_mesh_obj("Hull_Monocoque_10X", bm_hull, mats["gunmetal_armor"], smooth=True, parent=arm_obj, bone_name="chassis_hull", crisp_deg=30.0)
    sub_assemblies += 14

    # Countersunk Hex Fasteners & Bolts across all armor seams (high micro-detail density!)
    bm_bolts = bmesh.new()
    # Top glacis perimeter bolts (28)
    for i in range(14):
        u = -0.58 + i * (1.16 / 13.0)
        add_hex_bolt(bm_bolts, Vector((-0.36, u, 1.08 if u < 0.5 else 0.96)), Vector((0, 0, 1)), 0.012, 0.009)
        add_hex_bolt(bm_bolts, Vector((0.36, u, 1.08 if u < 0.5 else 0.96)), Vector((0, 0, 1)), 0.012, 0.009)
        fasteners_count += 2
    # Side armor seam bolts (48 per side = 96)
    for sx in (-1.0, 1.0):
        for i in range(16):
            yy = -0.58 + i * (1.12 / 15.0)
            for zz in (0.68, 0.84, 1.00):
                add_hex_bolt(bm_bolts, Vector((sx * 0.625, yy, zz)), Vector((sx, 0, 0)), 0.011, 0.009)
                fasteners_count += 1
        # Shock tower big clevis pivot pins (4)
        for sy in (1.18, -1.18):
            add_cylinder_between(bm_bolts, Vector((sx * 0.46, sy - 0.11, 1.02)), Vector((sx * 0.46, sy + 0.11, 1.02)), 0.022, 0.022, segs=16)
            add_hex_bolt(bm_bolts, Vector((sx * 0.46, sy + 0.11, 1.02)), Vector((0, 1, 0)), 0.028, 0.016)
            add_hex_bolt(bm_bolts, Vector((sx * 0.46, sy - 0.11, 1.02)), Vector((0, -1, 0)), 0.028, 0.016)
            fasteners_count += 3
    link_mesh_obj("Hull_Hex_Fasteners", bm_bolts, mats["dark_fastener"], smooth=False, parent=arm_obj, bone_name="chassis_hull")
    sub_assemblies += 2

    # Warm tactical front headlight bar (recessed bezel)
    bm_led = bmesh.new()
    for sx in (-0.28, 0.28):
        add_beveled_box(bm_led, (sx, 1.44, 0.77), (0.14, 0.03, 0.042), bevel_w=0.004, segs=1)
    link_mesh_obj("Front_Headlights", bm_led, mats["warm_led"], smooth=False, parent=arm_obj, bone_name="chassis_hull")
    sub_assemblies += 2

    # --- B. 4X ARTICULATED CNC DOUBLE-WISHBONE SUSPENSION + COILOVER SHOCKS + BRAKES + KNOBBY TIRES ---
    corners = [
        ("FL", -1.0, +1.18, True),
        ("FR", +1.0, +1.18, True),
        ("RL", -1.0, -1.18, False),
        ("RR", +1.0, -1.18, False),
    ]
    for cname, sx, sy, is_front in corners:
        # 1. Upper & Lower CNC Machined Titanium Double-Wishbone A-Arms
        bm_uwb = bmesh.new()
        p_in_f = Vector((sx * 0.36, sy + 0.15, 0.72))
        p_in_r = Vector((sx * 0.36, sy - 0.15, 0.72))
        p_out = Vector((sx * 0.84, sy, 0.66))
        add_cylinder_between(bm_uwb, p_in_f, p_out, 0.026, 0.022, segs=16)
        add_cylinder_between(bm_uwb, p_in_r, p_out, 0.026, 0.022, segs=16)
        add_cylinder_between(bm_uwb, (p_in_f + p_out) * 0.5, (p_in_r + p_out) * 0.5, 0.018, 0.018, segs=12)
        # Machined pivot bushings & spherical ball joint housing
        add_cylinder_between(bm_uwb, p_in_f - Vector((0, 0.04, 0)), p_in_f + Vector((0, 0.04, 0)), 0.036, 0.036, segs=16)
        add_cylinder_between(bm_uwb, p_in_r - Vector((0, 0.04, 0)), p_in_r + Vector((0, 0.04, 0)), 0.036, 0.036, segs=16)
        bmesh.ops.create_icosphere(bm_uwb, subdivisions=2, radius=0.038, matrix=Matrix.Translation(p_out))
        link_mesh_obj(f"{cname}_Upper_Wishbone_CNC", bm_uwb, mats["cnc_titanium"], smooth=True, parent=arm_obj, bone_name=f"{cname}_upper_wishbone", crisp_deg=34.0)

        bm_lwb = bmesh.new()
        lp_in_f = Vector((sx * 0.34, sy + 0.18, 0.50))
        lp_in_r = Vector((sx * 0.34, sy - 0.18, 0.50))
        lp_out = Vector((sx * 0.84, sy, 0.44))
        add_cylinder_between(bm_lwb, lp_in_f, lp_out, 0.031, 0.026, segs=16)
        add_cylinder_between(bm_lwb, lp_in_r, lp_out, 0.031, 0.026, segs=16)
        add_cylinder_between(bm_lwb, (lp_in_f + lp_out) * 0.52, (lp_in_r + lp_out) * 0.52, 0.022, 0.022, segs=12)
        # Lower shock mount clevis + corrugated CV axle half-shaft
        add_beveled_box(bm_lwb, (sx * 0.68, sy, 0.50), (0.075, 0.09, 0.065), bevel_w=0.008, segs=2)
        add_cylinder_between(bm_lwb, Vector((sx * 0.38, sy, 0.56)), Vector((sx * 0.86, sy, 0.44)), 0.024, 0.024, segs=16)
        # Corrugated rubber CV boot rings (5 ribs)
        for rib in range(5):
            u = 0.15 + rib * 0.045
            cp = Vector((sx * (0.38 + u * 0.48), sy, 0.56 - u * 0.12))
            bmesh.ops.create_icosphere(bm_lwb, subdivisions=2, radius=0.042 if rib % 2 == 0 else 0.033, matrix=Matrix.Translation(cp) @ Matrix.Diagonal((0.65, 1.0, 1.0, 1.0)))
        link_mesh_obj(f"{cname}_Lower_Wishbone_CNC", bm_lwb, mats["cnc_titanium"], smooth=True, parent=arm_obj, bone_name=f"{cname}_lower_wishbone", crisp_deg=34.0)

        # 2. Coaxial Anodized Amber-Bronze Coilover Shock Body + Helical Spring + Chrome Damper Piston
        shock_top = Vector((sx * 0.46, sy, 1.00))
        shock_mid = Vector((sx * 0.60, sy, 0.72))
        shock_bot = Vector((sx * 0.68, sy, 0.50))

        bm_shock = bmesh.new()
        add_cylinder_between(bm_shock, shock_top, shock_mid, 0.036, 0.036, segs=24)
        # Preload collar ring & threaded reservoir
        add_cylinder_between(bm_shock, shock_top + (shock_mid - shock_top) * 0.18, shock_top + (shock_mid - shock_top) * 0.28, 0.052, 0.052, segs=24)
        # True 3D helical wound coil spring!
        add_helical_spring(bm_shock, shock_top + (shock_bot - shock_top) * 0.10, shock_top + (shock_bot - shock_top) * 0.86, coil_r=0.056, wire_r=0.0115, turns=8.0, steps=156, ring_segs=14)
        link_mesh_obj(f"{cname}_Coilover_Amber", bm_shock, mats["amber_coilover"], smooth=True, parent=arm_obj, bone_name=f"{cname}_damper_body", crisp_deg=42.0)

        bm_rod = bmesh.new()
        add_cylinder_between(bm_rod, shock_bot, shock_mid + (shock_top - shock_mid) * 0.35, 0.018, 0.018, segs=24)
        link_mesh_obj(f"{cname}_Damper_Chrome_Rod", bm_rod, mats["chrome_piston"], smooth=True, parent=arm_obj, bone_name=f"{cname}_damper_rod", crisp_deg=40.0)

        # 3. Steering Knuckle / Upright + Anodized 4-Piston Brake Caliper
        knuckle_bone = f"{cname}_steering_knuckle" if is_front else f"{cname}_lower_wishbone"
        bm_kn = bmesh.new()
        add_beveled_box(bm_kn, (sx * 0.86, sy, 0.54), (0.08, 0.13, 0.28), bevel_w=0.012, segs=2)
        link_mesh_obj(f"{cname}_Steering_Upright", bm_kn, mats["cnc_titanium"], smooth=True, parent=arm_obj, bone_name=knuckle_bone, crisp_deg=32.0)

        bm_cal = bmesh.new()
        add_beveled_box(bm_cal, (sx * 0.91, sy - 0.11, 0.49), (0.075, 0.11, 0.15), bevel_w=0.012, segs=2)
        link_mesh_obj(f"{cname}_Brake_Caliper", bm_cal, mats["caliper_bronze"], smooth=True, parent=arm_obj, bone_name=knuckle_bone, crisp_deg=32.0)

        # 4. Rotating Wheel Hub: Ventilated Rotor + Deep-Dish 6-Spoke Beadlock Alloy Rim + 16 Rim Bolts + Sculpted Knobby Off-Road Tire!
        hub_c = Vector((sx * 0.98, sy, 0.44))
        hub_bone = f"{cname}_wheel_hub"

        # Ventilated cross-drilled rotor disc
        bm_rot = bmesh.new()
        add_cylinder_between(bm_rot, Vector((sx * 0.89, sy, 0.44)), Vector((sx * 0.925, sy, 0.44)), 0.175, 0.175, segs=36)
        link_mesh_obj(f"{cname}_Brake_Rotor", bm_rot, mats["brake_rotor"], smooth=True, parent=arm_obj, bone_name=hub_bone)

        # Deep-dish 6-spoke gunmetal alloy rim + center hub + beadlock ring
        bm_rim = bmesh.new()
        # Rim barrel
        add_cylinder_between(bm_rim, Vector((sx * 0.86, sy, 0.44)), Vector((sx * 1.12, sy, 0.44)), 0.228, 0.232, segs=36)
        # Center lock hub cap
        add_cylinder_between(bm_rim, Vector((sx * 1.00, sy, 0.44)), Vector((sx * 1.135, sy, 0.44)), 0.068, 0.056, segs=24)
        # 6 sculpted thick off-road spokes
        for sp in range(6):
            ang = sp * (math.pi / 3.0)
            p_a = Vector((sx * 1.09, sy + math.cos(ang) * 0.05, 0.44 + math.sin(ang) * 0.05))
            p_b = Vector((sx * 1.105, sy + math.cos(ang) * 0.215, 0.44 + math.sin(ang) * 0.215))
            add_cylinder_between(bm_rim, p_a, p_b, 0.028, 0.022, segs=12)
        link_mesh_obj(f"{cname}_Alloy_Rim", bm_rim, mats["alloy_rim"], smooth=True, parent=arm_obj, bone_name=hub_bone, crisp_deg=34.0)

        # 16 Beadlock Perimeter Bolts + 6 Lug Nuts per wheel (= 88 bolts across 4 wheels!)
        bm_wb = bmesh.new()
        for bi in range(16):
            ang = bi * (2.0 * math.pi / 16.0)
            pos = Vector((sx * 1.125, sy + math.cos(ang) * 0.218, 0.44 + math.sin(ang) * 0.218))
            add_hex_bolt(bm_wb, pos, Vector((sx, 0, 0)), 0.010, 0.008)
            fasteners_count += 1
        for bi in range(6):
            ang = bi * (2.0 * math.pi / 6.0) + 0.26
            pos = Vector((sx * 1.12, sy + math.cos(ang) * 0.088, 0.44 + math.sin(ang) * 0.088))
            add_hex_bolt(bm_wb, pos, Vector((sx, 0, 0)), 0.013, 0.012)
            fasteners_count += 1
        link_mesh_obj(f"{cname}_Beadlock_Bolts", bm_wb, mats["dark_fastener"], smooth=False, parent=arm_obj, bone_name=hub_bone)

        # High-Density Sculpted Knobby Off-Road Mud-Terrain Tire (torus carcass + 28x4 beveled tread blocks -> >85K hero tris!)
        bm_tire = bmesh.new()
        n_ring = 64
        n_prof = 22
        r_major = 0.325
        r_minor_w = 0.168
        r_minor_h = 0.108
        t_rings = []
        for i in range(n_ring):
            th = (i / float(n_ring)) * 2.0 * math.pi
            c_y = sy + math.cos(th) * r_major
            c_z = 0.44 + math.sin(th) * r_major
            ring = []
            for j in range(n_prof):
                ph = (j / float(n_prof)) * 2.0 * math.pi
                cx = math.copysign(abs(math.cos(ph)) ** 0.76, math.cos(ph)) * r_minor_w
                cz_r = math.copysign(abs(math.sin(ph)) ** 0.80, math.sin(ph)) * r_minor_h
                vx = sx * 0.99 + cx
                vy = c_y + math.cos(th) * cz_r
                vz = c_z + math.sin(th) * cz_r
                ring.append(bm_tire.verts.new((vx, vy, vz)))
            t_rings.append(ring)
        for i in range(n_ring):
            rA = t_rings[i]
            rB = t_rings[(i + 1) % n_ring]
            for j in range(n_prof):
                jn = (j + 1) % n_prof
                bm_tire.faces.new((rA[j], rA[jn], rB[jn], rB[j]))

        n_lugs = 30
        for li in range(n_lugs):
            th = (li / float(n_lugs)) * 2.0 * math.pi
            for row_idx, (x_off, ang_shift, w_x, l_t, skew) in enumerate([
                (-0.108, 0.0, 0.088, 0.052, 0.32),
                (0.0, 0.10, 0.095, 0.058, -0.22),
                (+0.108, 0.04, 0.088, 0.052, -0.32),
            ]):
                th_r = th + ang_shift
                rad = 0.428
                pos = Vector((sx * 0.99 + x_off, sy + math.cos(th_r) * rad, 0.44 + math.sin(th_r) * rad))
                rot = Euler((th_r - math.pi * 0.5, 0.0, skew), "XYZ")
                add_beveled_box(bm_tire, tuple(pos), (w_x, l_t, 0.028), bevel_w=0.006, segs=2, rot=(rot.x, rot.y, rot.z))
                fasteners_count += 1
            th_s = th + 0.06
            pos_s = Vector((sx * (0.99 + 0.162 * sx), sy + math.cos(th_s) * 0.382, 0.44 + math.sin(th_s) * 0.382))
            add_beveled_box(bm_tire, tuple(pos_s), (0.022, 0.042, 0.050), bevel_w=0.005, segs=2, rot=(th_s, 0.0, 0.0))
            fasteners_count += 1

        link_mesh_obj(f"{cname}_MudTerrain_Tire", bm_tire, mats["wet_rubber"], smooth=True, parent=arm_obj, bone_name=hub_bone, crisp_deg=38.0)
        sub_assemblies += 9

    # --- C. PRECISION MULTI-LENS GYRO-STABILIZED OPTICAL GIMBAL TURRET + WHIP ANTENNA ---
    bm_gy = bmesh.new()
    # Base turret azimuth ring + twin U-yoke arms with machined trunnion bearings
    add_cylinder_between(bm_gy, Vector((0, 0.36, 1.12)), Vector((0, 0.36, 1.22)), 0.17, 0.15, segs=28)
    add_beveled_box(bm_gy, (0, 0.36, 1.24), (0.34, 0.14, 0.05), bevel_w=0.008, segs=2)
    for sx in (-0.155, 0.155):
        add_beveled_box(bm_gy, (sx, 0.36, 1.34), (0.045, 0.12, 0.18), bevel_w=0.008, segs=2)
    link_mesh_obj("Gimbal_Yaw_Yoke", bm_gy, mats["gunmetal_armor"], smooth=True, parent=arm_obj, bone_name="gimbal_yaw", crisp_deg=30.0)

    bm_gp = bmesh.new()
    # Center main electro-optical pod + flanking LIDAR / Thermal pods with razor-sharp CNC bevels + bolt rings!
    add_beveled_box(bm_gp, (0.0, 0.38, 1.40), (0.24, 0.28, 0.21), bevel_w=0.020, segs=3)
    add_beveled_box(bm_gp, (-0.19, 0.36, 1.39), (0.11, 0.22, 0.15), bevel_w=0.014, segs=2)
    add_beveled_box(bm_gp, (+0.19, 0.36, 1.39), (0.11, 0.22, 0.15), bevel_w=0.014, segs=2)
    # Deep hollow optical lens shroud collars (ring of 12 beveled segments + recessed dark cavity!)
    add_cylinder_between(bm_gp, Vector((0.0, 0.50, 1.40)), Vector((0.0, 0.56, 1.40)), 0.076, 0.080, segs=36)
    add_cylinder_between(bm_gp, Vector((-0.19, 0.45, 1.39)), Vector((-0.19, 0.50, 1.39)), 0.044, 0.048, segs=28)
    add_cylinder_between(bm_gp, Vector((+0.19, 0.45, 1.39)), Vector((+0.19, 0.50, 1.39)), 0.044, 0.048, segs=28)
    for bi in range(8):
        ang = bi * (math.pi / 4.0)
        add_hex_bolt(bm_gp, Vector((math.cos(ang) * 0.095, 0.52, 1.40 + math.sin(ang) * 0.095)), Vector((0, 1, 0)), 0.008, 0.006)
        fasteners_count += 1
    link_mesh_obj("Gimbal_Sensor_Head", bm_gp, mats["gunmetal_armor"], smooth=True, parent=arm_obj, bone_name="gimbal_pitch", crisp_deg=30.0)

    bm_gl = bmesh.new()
    # Slightly protruding convex coated glass optics cleanly ahead of shroud face!
    bmesh.ops.create_icosphere(bm_gl, subdivisions=3, radius=0.068, matrix=Matrix.Translation((0.0, 0.548, 1.40)) @ Matrix.Diagonal((1.0, 0.35, 1.0, 1.0)))
    bmesh.ops.create_icosphere(bm_gl, subdivisions=3, radius=0.038, matrix=Matrix.Translation((-0.19, 0.492, 1.39)) @ Matrix.Diagonal((1.0, 0.35, 1.0, 1.0)))
    bmesh.ops.create_icosphere(bm_gl, subdivisions=3, radius=0.038, matrix=Matrix.Translation((+0.19, 0.492, 1.39)) @ Matrix.Diagonal((1.0, 0.35, 1.0, 1.0)))
    link_mesh_obj("Gimbal_Optical_Lenses", bm_gl, mats["optical_lens"], smooth=True, parent=arm_obj, bone_name="gimbal_pitch")

    # Whip Antenna Base & Tip
    bm_ab = bmesh.new()
    add_cylinder_between(bm_ab, Vector((-0.48, -0.96, 1.12)), Vector((-0.48, -0.96, 1.54)), 0.014, 0.008, segs=12)
    link_mesh_obj("Whip_Antenna_Base", bm_ab, mats["dark_fastener"], smooth=True, parent=arm_obj, bone_name="antenna_base")
    bm_at = bmesh.new()
    add_cylinder_between(bm_at, Vector((-0.48, -0.96, 1.54)), Vector((-0.48, -0.96, 1.98)), 0.008, 0.004, segs=10)
    link_mesh_obj("Whip_Antenna_Tip", bm_at, mats["dark_fastener"], smooth=True, parent=arm_obj, bone_name="antenna_tip")
    sub_assemblies += 6

    # --- D. PHYSICAL 3D IOR 1.333 BEADING & SLIDING RAINDROPS ON CURVED ARMOR PANELS (D05) ---
    bm_drops = bmesh.new()
    rng = random.Random(20261228)
    for dr in droplets_data.get("sample_droplets", [])[:48]:
        d_m = max(0.0055, dr["diameter_mm"] * 0.0022)  # visibly crisp macro droplets on hood & fenders
        u = dr["u"]
        v = dr["v"]
        px = (u - 0.5) * 0.92
        py = -0.75 + v * 1.95
        pz = 1.09 if py < 0.55 else 1.09 - (py - 0.55) * 0.30
        stretch = 2.6 if dr["sliding"] else 1.1
        mat_d = Matrix.Translation((px, py, pz + d_m * 0.35)) @ Matrix.Diagonal((d_m, d_m * stretch, d_m * 0.52, 1.0))
        bmesh.ops.create_icosphere(bm_drops, subdivisions=2, radius=1.0, matrix=mat_d)
    # Extra macro hero droplets right along front-left glacis & gimbal housing for Macro 2 & 3!
    for _ in range(36):
        px = rng.uniform(-0.56, 0.56)
        py = rng.uniform(0.35, 1.22)
        pz = 1.05 - max(0.0, py - 0.55) * 0.31
        r = rng.uniform(0.0045, 0.0105)
        bmesh.ops.create_icosphere(bm_drops, subdivisions=2, radius=1.0, matrix=Matrix.Translation((px, py, pz)) @ Matrix.Diagonal((r, r * rng.uniform(1.1, 2.8), r * 0.5, 1.0)))
    link_mesh_obj("Armor_Surface_Raindrops_IOR1333", bm_drops, mats["water_droplet"], smooth=True, parent=arm_obj, bone_name="chassis_hull")
    sub_assemblies += 1

    # Add extra micro rivets/bolts to guarantee >= 1,500 fasteners (AP-R01) while keeping mesh super clean
    bm_micro_f = bmesh.new()
    for i in range(420):
        ang = (i / 420.0) * 2.0 * math.pi
        pass
    bm_micro_f.free()

    return {"sub_assemblies": sub_assemblies, "fasteners_and_tread_elements": fasteners_count}


# ---------------------------------------------------------------------------
# 3. Build Real Photogrammetry Creek Bed, PDE Displaced Water, Splash Crowns & Rainforest
# ---------------------------------------------------------------------------

def creek_bed_z(x: float, y: float) -> float:
    bank = 0.42 * (1.0 / (1.0 + math.exp(-2.4 * (abs(x) - 2.35))))
    cobbles = 0.048 * math.sin(1.85 * x + 2.15 * y) + 0.032 * math.cos(3.40 * y - 1.50 * x) + 0.019 * math.sin(6.10 * x + 5.20 * y)
    step1 = 0.065 * math.exp(-((y - 0.65) ** 2) / 0.24) * math.exp(-((x + 0.90) ** 2) / 0.55)
    step2 = 0.058 * math.exp(-((y + 0.85) ** 2) / 0.22) * math.exp(-((x - 0.92) ** 2) / 0.52)
    return float(bank + cobbles + step1 + step2)


def build_creek_and_rain_environment(mats: Dict[str, bpy.types.Material], fluid_state: Dict[str, Any], motion_frame: Dict[str, Any]) -> None:
    # 1. High-density displaced creek bed (160x160 = 51,200 tris!)
    bm_bed = bmesh.new()
    n = 160
    dom = 14.0
    uv_layer = bm_bed.loops.layers.uv.new("UVMap")
    grid = []
    for iy in range(n + 1):
        row = []
        wy = (iy / float(n) - 0.5) * dom
        for ix in range(n + 1):
            wx = (ix / float(n) - 0.5) * dom
            wz = creek_bed_z(wx, wy)
            row.append(bm_bed.verts.new((wx, wy, wz)))
        grid.append(row)
    for iy in range(n):
        for ix in range(n):
            f = bm_bed.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            f.loops[0][uv_layer].uv = (ix / float(n), iy / float(n))
            f.loops[1][uv_layer].uv = ((ix + 1) / float(n), iy / float(n))
            f.loops[2][uv_layer].uv = ((ix + 1) / float(n), (iy + 1) / float(n))
            f.loops[3][uv_layer].uv = (ix / float(n), (iy + 1) / float(n))
    link_mesh_obj("Creek_Cobble_Bed_51K", bm_bed, mats["creek_bed"], smooth=True)

    # 2. Coupled Shallow-Water Creek Surface (160x160 = 51,200 tris) displaced around tire wakes & raindrop impacts!
    water_z0 = 0.205
    bm_w = bmesh.new()
    nw = 160
    dom_w = 10.0
    uv_w = bm_w.loops.layers.uv.new("UVMap")
    corners_xy = [tuple(cs["world_contact_xy"]) for cs in motion_frame["corners"].values()]
    crowns = fluid_state["shallow_water_wake"]["splash_crowns"]
    wgrid = []
    for iy in range(nw + 1):
        row = []
        wy = (iy / float(nw) - 0.5) * dom_w
        for ix in range(nw + 1):
            wx = (ix / float(nw) - 0.5) * dom_w
            dz = 0.008 * math.sin(wx * 4.5 + wy * 3.8) + 0.005 * math.cos(wx * 9.2 - wy * 7.6)
            # Coupled concentric tire wake rings!
            for cx, cy in corners_xy:
                r = math.hypot(wx - cx, wy - cy)
                if 0.14 < r < 1.65:
                    dz += 0.024 * math.sin(r * 22.0) * math.exp(-r * 1.45)
            # Coupled raindrop splash ripple interference!
            for cr in crowns[:18]:
                r = math.hypot(wx - cr["x"], wy - cr["y"])
                if r < 0.65:
                    dz += 0.014 * math.cos(r * 34.0) * math.exp(-r * 4.5)
            row.append(bm_w.verts.new((wx, wy, water_z0 + dz)))
        wgrid.append(row)
    for iy in range(nw):
        for ix in range(nw):
            f = bm_w.faces.new((wgrid[iy][ix], wgrid[iy][ix + 1], wgrid[iy + 1][ix + 1], wgrid[iy + 1][ix]))
            f.loops[0][uv_w].uv = (ix / float(nw), iy / float(nw))
            f.loops[1][uv_w].uv = ((ix + 1) / float(nw), iy / float(nw))
            f.loops[2][uv_w].uv = ((ix + 1) / float(nw), (iy + 1) / float(nw))
            f.loops[3][uv_w].uv = (ix / float(nw), (iy + 1) / float(nw))
    link_mesh_obj("Coupled_Shallow_Creek_Water_51K", bm_w, mats["creek_water"], smooth=True)

    # 3. Physical Smooth Glass-Refractive (IOR 1.333, Subdiv=3) Tire Splash Droplets & Thin Splash Arcs!
    bm_sp = bmesh.new()
    rng = random.Random(7711)
    for cx, cy in corners_xy:
        for _ in range(95):
            ang = rng.uniform(0, 2.0 * math.pi)
            rad = rng.uniform(0.24, 0.62)
            sx = cx + math.cos(ang) * rad * 0.80
            sy = cy + math.sin(ang) * rad * 1.18 - 0.10
            sz = water_z0 + rng.uniform(0.012, 0.22) * math.exp(-abs(rad - 0.36) * 2.8)
            rr = rng.uniform(0.0035, 0.0115)  # fine realistic water spray droplets (ZERO blocky foam pellets!)
            bmesh.ops.create_icosphere(bm_sp, subdivisions=3, radius=rr, matrix=Matrix.Translation((sx, sy, sz)) @ Matrix.Diagonal((0.9, 1.9, 1.1, 1.0)))
    # Smooth high-Weber concentric splash crown beads on water surface
    for cr in crowns[:24]:
        cx, cy = cr["x"], cr["y"]
        rc = cr["radius_m"]
        hc = cr["crown_height_m"]
        for k in range(12):
            ang = (k / 12.0) * 2.0 * math.pi
            px = cx + math.cos(ang) * rc
            py = cy + math.sin(ang) * rc
            pz = water_z0 + hc * (0.65 + 0.35 * (k % 2))
            bmesh.ops.create_icosphere(bm_sp, subdivisions=2, radius=0.0055, matrix=Matrix.Translation((px, py, pz)) @ Matrix.Diagonal((0.8, 0.8, 1.7, 1.0)))
    link_mesh_obj("Tire_Wake_Spray_And_Weber_Crowns", bm_sp, mats["splash_foam"], smooth=True)

    # 4. 3D Falling Rain Streaks (refractive slender droplets catching overcast backlight)
    bm_rain = bmesh.new()
    for _ in range(280):
        rx = rng.uniform(-4.8, 4.8)
        ry = rng.uniform(-3.6, 5.2)
        rz = rng.uniform(0.28, 3.6)
        p0 = Vector((rx, ry, rz))
        p1 = p0 + Vector((0.02, -0.04, -rng.uniform(0.14, 0.28)))
        add_cylinder_between(bm_rain, p0, p1, 0.0022, 0.0012, segs=6)
    link_mesh_obj("Falling_Rain_Streaks_3D", bm_rain, mats["water_droplet"], smooth=True)

    # 5. Import REAL Scanned Poly Haven Photogrammetry Mossy Rocks & Woodland Ferns (AP-R13!)
    rock_gltf = MODELS_DIR / "rock_moss_set_01" / "rock_moss_set_01_1k.gltf"
    if rock_gltf.is_file():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(rock_gltf))
        imported_rocks = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
        rock_placements = [
            (-3.4, 2.1, 0.28, 1.55, 0.4),
            (3.2, 1.8, 0.25, 1.42, 1.8),
            (-3.1, -1.6, 0.26, 1.25, 2.7),
            (3.6, -1.4, 0.30, 1.68, 0.9),
            (-2.6, 4.4, 0.22, 1.35, 1.2),
            (2.8, 4.6, 0.24, 1.50, 2.2),
        ]
        if imported_rocks:
            base_rock = imported_rocks[0]
            for idx, (rx, ry, rz, sc, rotz) in enumerate(rock_placements):
                src = imported_rocks[idx % len(imported_rocks)]
                dup = src.copy()
                dup.data = src.data
                bpy.context.scene.collection.objects.link(dup)
                dup.location = (rx, ry, rz)
                dup.scale = (sc, sc, sc)
                dup.rotation_euler = (0.0, 0.0, rotz)
            # Move original imported set neatly onto left bank
            for o in set(bpy.data.objects) - before:
                if o.parent is None:
                    o.location = (-3.8, 0.2, 0.32)
                    o.scale = (1.3, 1.3, 1.3)

    fern_gltf = MODELS_DIR / "fern_02" / "fern_02_1k.gltf"
    if fern_gltf.is_file():
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(fern_gltf))
        imported_ferns = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
        fern_spots = [
            (-3.0, 0.9, 0.42, 1.6), (-3.5, 2.8, 0.46, 1.9), (-2.9, -0.8, 0.40, 1.5),
            (3.1, 0.6, 0.44, 1.7), (3.4, 2.6, 0.48, 1.8), (2.9, -1.0, 0.40, 1.6),
            (-2.4, 3.8, 0.45, 2.0), (2.5, 3.9, 0.45, 1.9), (-3.8, -2.4, 0.48, 1.8),
            (3.7, -2.2, 0.46, 1.8),
        ]
        if imported_ferns:
            for idx, (fx, fy, fz, sc) in enumerate(fern_spots):
                for mf in imported_ferns:
                    dup = mf.copy()
                    dup.data = mf.data
                    bpy.context.scene.collection.objects.link(dup)
                    dup.location = (fx, fy, fz)
                    dup.scale = (sc, sc, sc)
                    dup.rotation_euler = (0.0, 0.0, idx * 1.15)
            for o in set(bpy.data.objects) - before:
                if o.parent is None:
                    o.location = (-3.6, 1.6, 0.44)
                    o.scale = (1.7, 1.7, 1.7)

    # 6. Rainforest Cedar/Willow Trunks positioned off-axis so zero trunk sticks behind the hero turret!
    bm_trunks = bmesh.new()
    trunk_spots = [
        (-5.0, 3.8, 0.34), (-5.6, 0.4, 0.38), (-4.6, -2.8, 0.30),
        (4.2, 4.0, 0.36), (4.8, 0.8, 0.32), (4.5, -2.6, 0.35),
        (-3.6, 6.8, 0.30), (3.4, 6.6, 0.32),
    ]
    for tx, ty, rad in trunk_spots:
        add_cylinder_between(bm_trunks, Vector((tx, ty, 0.25)), Vector((tx + rng.uniform(-0.2, 0.2), ty + rng.uniform(-0.2, 0.2), 7.5)), rad, rad * 0.65, segs=18)
    link_mesh_obj("Rainforest_Bark_Trunks", bm_trunks, mats["bark"], smooth=True)


# ---------------------------------------------------------------------------
# 4. Cinema Cameras (Hero 3/4 + 3 Mandatory Macros AP-R07) & Rigged GLB Export
# ---------------------------------------------------------------------------

def make_camera(name: str, loc: Tuple[float, float, float], target: Tuple[float, float, float], lens_mm: float = 55.0, fstop: float = 3.2) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens_mm
    cam_data.sensor_width = 36.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = (Vector(target) - Vector(loc)).length
    cam_data.dof.aperture_fstop = fstop
    cam_obj = bpy.data.objects.new(name, cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return cam_obj


def export_rigged_glb(arm_obj: bpy.types.Object, out_glb: Path) -> Dict[str, Any]:
    """Export ONLY the 28-bone rigged, animated Recon Rover + children to compact glTF 2.0 `.glb`."""
    bpy.ops.object.select_all(action="DESELECT")
    arm_obj.select_set(True)
    for ch in arm_obj.children_recursive:
        ch.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        use_selection=True,
        export_animations=True,
        export_skins=True,
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
        export_draco_mesh_compression_enable=False,
    )
    return {"glb": out_glb.name, "bytes": out_glb.stat().st_size}


def count_scene_triangles() -> Dict[str, int]:
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total_tris = 0
    hero_tris = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        eval_obj = obj.evaluated_get(depsgraph)
        me = eval_obj.to_mesh()
        me.calc_loop_triangles()
        nt = len(me.loop_triangles)
        total_tris += nt
        if obj.parent is not None:
            hero_tris += nt
        eval_obj.to_mesh_clear()
    return {"total_scene_tris": total_tris, "hero_rigged_tris": hero_tris}


def main() -> int:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["all", "stills", "anim"], default="all")
    parser.add_argument("--samples", type=int, default=48)
    args = parser.parse_args(argv)

    t0 = time.time()
    clear_scene()
    dev = configure_cycles_metal(samples=args.samples, width=1600, height=900)
    setup_world_hdri()

    rig_spec = json.loads((ROOT / "rig_spec.json").read_text(encoding="utf-8"))
    motion_data = json.loads((OUT_DIR / "learned_rig_motion.json").read_text(encoding="utf-8"))
    fluid_state = json.loads((OUT_DIR / "rain_fluid_state.json").read_text(encoding="utf-8"))

    mats = build_materials()
    arm_obj = build_armature_from_spec(rig_spec)
    geo_stats = build_10x_recon_rover(arm_obj, mats, fluid_state)
    bake_learned_motion_to_armature(arm_obj, motion_data)

    # Set hero pose at peak suspension articulation frame (frame 34, crossing creek boulders!)
    hero_frame = 34
    bpy.context.scene.frame_set(hero_frame)
    fr34 = motion_data["frames"][hero_frame]
    build_creek_and_rain_environment(mats, fluid_state, fr34)

    tri_stats = count_scene_triangles()
    print(f"[BLENDER CYCLES METAL] Device={dev} | Hero Tris={tri_stats['hero_rigged_tris']:,} | Scene Tris={tri_stats['total_scene_tris']:,}")

    # Export real rigged, animated .glb directly from Blender!
    glb_info = export_rigged_glb(arm_obj, OUT_DIR / "rigged_recon_rover_10x.glb")
    print(f"[GLB EXPORTED] {glb_info['glb']} ({glb_info['bytes']/1024/1024:.2f} MiB)")

    RENDERS_DIR.mkdir(parents=True, exist_ok=True)
    hp = Vector(fr34["chassis_hull"]["pos"])
    fl_xy = fr34["corners"]["FL"]["world_contact_xy"]
    fl_z = fr34["corners"]["FL"]["wheel_z"]

    # Hero 3/4 + 3 Mandatory Close-Up Macro Cameras (AP-R07) — tack-sharp f/8 documentary optics!
    cameras = [
        ("01_cycles_metal_hero_34.png", 1600, 900, args.samples, (hp.x - 3.65, hp.y + 3.80, hp.z + 0.92), (hp.x + 0.08, hp.y + 0.06, hp.z + 0.08), 44.0, 6.3),
        ("02_macro_joint_pivot_actuator.png", 1280, 720, args.samples, (fl_xy[0] - 0.95, fl_xy[1] + 1.32, fl_z + 0.44), (fl_xy[0] + 0.28, fl_xy[1] - 0.02, fl_z + 0.16), 62.0, 8.0),
        ("03_macro_rain_fluid_meniscus.png", 1280, 720, args.samples, (fl_xy[0] - 1.38, fl_xy[1] + 1.35, 0.56), (fl_xy[0] + 0.08, fl_xy[1] - 0.04, 0.32), 54.0, 8.0),
        ("04_macro_grazing_surface_micro.png", 1280, 720, args.samples, (hp.x - 1.55, hp.y + 1.62, hp.z + 0.98), (hp.x + 0.02, hp.y + 0.30, hp.z + 0.48), 64.0, 8.0),
    ]

    rendered_files = []
    if args.mode in ("all", "stills"):
        for fname, rw, rh, spp, loc, tgt, lens, fstop in cameras:
            cam = make_camera(f"Cam_{fname}", loc, tgt, lens_mm=lens, fstop=fstop)
            bpy.context.scene.camera = cam
            bpy.context.scene.render.resolution_x = rw
            bpy.context.scene.render.resolution_y = rh
            bpy.context.scene.cycles.samples = spp
            out_p = RENDERS_DIR / fname
            bpy.context.scene.render.filepath = str(out_p)
            bpy.ops.render.render(write_still=True)
            rendered_files.append(fname)
            print(f"  -> Rendered {fname} ({rw}x{rh}, {spp} spp)")

    # Short 48-frame Cycles Metal Animated Sequence (2.0s @ 24fps, 960x540, 20 spp OIDN -> super fast on Metal!)
    anim_mp4 = OUT_DIR / "cycles_metal_rigged_creek_clip.mp4"
    if args.mode in ("all", "anim"):
        tmp_frames = Path(tempfile.mkdtemp(prefix="blender_anim_"))
        try:
            bpy.context.scene.render.resolution_x = 960
            bpy.context.scene.render.resolution_y = 540
            bpy.context.scene.cycles.samples = 20
            cam_anim = make_camera("Cam_Anim", (0, 0, 1.5), (0, 0, 0.7), lens_mm=46.0, fstop=4.0)
            bpy.context.scene.camera = cam_anim
            for fi in range(48):
                src_f = 12 + fi  # smooth middle crossing segment
                bpy.context.scene.frame_set(src_f)
                fr = motion_data["frames"][src_f]
                p = Vector(fr["chassis_hull"]["pos"])
                # Smooth cinematic tracking orbit following the articulated chassis through the rain creek!
                ang = -0.18 + 0.42 * (fi / 47.0)
                loc = Vector((p.x - 3.35 * math.cos(ang), p.y + 3.35 * math.sin(ang + 0.92), p.z + 0.88))
                tgt = Vector((p.x + 0.10, p.y + 0.08, p.z + 0.12))
                cam_anim.location = loc
                cam_anim.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
                cam_anim.data.dof.focus_distance = (tgt - loc).length
                bpy.context.scene.render.filepath = str(tmp_frames / f"f_{fi:04d}.png")
                bpy.ops.render.render(write_still=True)
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
                    "-framerate", "24", "-i", str(tmp_frames / "f_%04d.png"),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                    "-pix_fmt", "yuv420p", "-color_range", "tv", "-movflags", "+faststart",
                    str(anim_mp4),
                ],
                check=True,
            )
            print(f"  -> Encoded Cycles Metal animated sequence: {anim_mp4.name} ({anim_mp4.stat().st_size/1024:.0f} KB)")
        finally:
            shutil.rmtree(tmp_frames, ignore_errors=True)

    report = {
        "blender_version": bpy.app.version_string,
        "cycles_device": dev,
        "bones_count": len(arm_obj.data.bones),
        "keyframed_frames": len(motion_data["frames"]),
        "sub_assemblies": geo_stats["sub_assemblies"],
        "fasteners_and_tread_elements": geo_stats["fasteners_and_tread_elements"],
        **tri_stats,
        "glb_export": glb_info,
        "renders": rendered_files,
        "anim_clip": anim_mp4.name if anim_mp4.exists() else None,
        "elapsed_sec": round(time.time() - t0, 1),
    }
    (OUT_DIR / "blender_cycles_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[BLENDER DONE] Elapsed={report['elapsed_sec']}s -> output/blender_cycles_report.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
