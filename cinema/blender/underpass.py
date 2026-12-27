"""Build and render the coupe on the wet service road in Blender 5.2."""

from argparse import ArgumentParser
from itertools import pairwise
from math import atan2, radians
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
parser = ArgumentParser()
parser.add_argument("--model", type=Path, default=HERE.parent / "renders/coupe.glb")
parser.add_argument("--preview", action="store_true", help="Low resolution lighting test")
parser.add_argument("--blockout", action="store_true", help="Use a stand-in if the model is unavailable")
parser.add_argument("--metal", action="store_true", help="Use an available Metal GPU")
parser.add_argument("--width", type=int, default=2560)
parser.add_argument("--samples", type=int, default=48)
parser.add_argument("--frame", type=int, default=119)
args = parser.parse_args()
if args.blockout and not args.preview:
    parser.error("Use --preview for a blockout")
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = "CYCLES"
s.render.threads_mode = "FIXED"
s.render.threads = 3
s.cycles.samples = 5 if args.preview else args.samples
s.cycles.max_bounces = 5
s.cycles.diffuse_bounces = 2
s.cycles.glossy_bounces = 3
s.cycles.transmission_bounces = 4
s.cycles.volume_bounces = 0
s.cycles.sample_clamp_indirect = 5
s.cycles.use_denoising = True
s.cycles.use_adaptive_sampling = True
s.cycles.adaptive_threshold = 0.03
s.render.resolution_x = 800 if args.preview else args.width
s.render.resolution_y = round(s.render.resolution_x / 2.35)
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.view_settings.view_transform = "AgX"
s.view_settings.look = "AgX - Medium High Contrast"
s.view_settings.exposure = -0.7
s.world = bpy.data.worlds.new("Night")
s.world.color = (0.009, 0.018, 0.034)
if args.metal:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use = dev.type == "METAL"
    s.cycles.device = "GPU"


# Geometric helpers use metres and Z up. Positive Y points through the tunnel.
def section(label):
    global group
    group = bpy.data.collections.new(label)
    s.collection.children.link(group)


def place(name, geo, loc, mat=None, rot=(0, 0, 0), parent=None):
    ob = bpy.data.objects.new(name, geo)
    group.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    if mat and not geo.materials:
        geo.materials.append(mat)
    ob.parent = parent
    return ob


def mat(name, col, rough=0.35, metal=0.0, power=0.0):
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes.get("Principled BSDF")
    for key, val in [
        ("Base Color", (*col, 1.0)),
        ("Roughness", rough),
        ("Metallic", metal),
        ("Emission Color", (*col, 1.0)),
        ("Emission Strength", power),
    ]:
        b.inputs[key].default_value = val
    m.diffuse_color = (*col, 1.0)
    return m


meshes = {}


def box(name, loc, size, material, fillet=0.0, rot=(0, 0, 0), parent=None):
    key = (*size, material)
    if key not in meshes:
        mesh = bpy.data.meshes.new(name)
        x, y, z = (v * 0.5 for v in size)
        mesh.from_pydata(
            [
                (-x, -y, -z),
                (x, -y, -z),
                (x, y, -z),
                (-x, y, -z),
                (-x, -y, z),
                (x, -y, z),
                (x, y, z),
                (-x, y, z),
            ],
            [],
            [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
        )
        meshes[key] = mesh
    ob = place(name, meshes[key], loc, material, rot, parent)
    if fillet:
        bevel = ob.modifiers.new("Edge radius", "BEVEL")
        bevel.width = fillet
        bevel.segments = 2 if fillet < 0.03 else 6
        bevel.harden_normals = True
    return ob


def strip(name, start, end, width, thick, material, fillet=0.005):
    a, b = Vector(start), Vector(end)
    delta = b - a
    return box(
        name,
        (a + b) * 0.5,
        (width, thick, delta.length),
        material,
        fillet,
        delta.to_track_quat("Z", "Y").to_euler()
        if abs(delta.y) > 0.0001
        else (0, atan2(delta.x, delta.z), 0),
    )


def area(name, loc, target, color, power, width, height):
    data = bpy.data.lights.new(name, "AREA")
    data.color, data.energy = color, power
    data.shape, data.size, data.size_y = "RECTANGLE", width, height
    place(name, data, loc, rot=(Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler())


def detail(m, road=False):
    tree = m.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    bsdf.location = (440, 120)
    tree.nodes["Material Output"].location = (760, 120)

    def node(kind, x, y):
        n = tree.nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        return n

    link = tree.links.new
    coords = node("TexCoord", -960, 230).outputs["Object"]

    def noise(scale, y):
        n = node("TexNoise", -700, y)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 4
        n.inputs["Roughness"].default_value = 0.68
        link(coords, n.inputs["Vector"])
        return n.outputs["Fac"]

    def ramp(src, y, stops):
        n = node("ValToRGB", -420, y)
        r = n.color_ramp
        r.elements.remove(r.elements[1])
        for idx, (pos, val) in enumerate(stops):
            el = r.elements.new(pos) if idx else r.elements[0]
            el.position, el.color = pos, (val, val, val, 1)
        link(src, n.inputs[0])
        return n.outputs[0]

    macro = noise(0.85 if road else 1.7, 400)
    grain = noise(96 if road else 58, -300)
    if road:
        # Smoother low areas have a shallow dielectric film of water.
        link(ramp(macro, 500, [(0.42, 0.075), (0.51, 0.18), (0.59, 0.43)]), bsdf.inputs["Roughness"])
        link(ramp(macro, 180, [(0.42, 0.008), (0.48, 0.021), (0.62, 0.068)]), bsdf.inputs["Base Color"])
        bsdf.inputs["IOR"].default_value = 1.42
        strength = ramp(macro, -140, [(0.42, 0.03), (0.5, 0.13), (0.57, 0.56)])
    else:
        link(ramp(macro, 220, [(0.18, 0.018), (0.78, 0.23)]), bsdf.inputs["Base Color"])
    bump = node("Bump", 70, -220)
    bump.inputs["Strength"].default_value = 0.33
    if road:
        link(strength, bump.inputs["Strength"])
    bump.inputs["Distance"].default_value = 0.0023 if road else 0.0035
    link(grain, bump.inputs["Height"])
    link(bump.outputs[0], bsdf.inputs["Normal"])


steel = mat("Blackened steel", (0.036, 0.05, 0.062), 0.29, 0.68)
zinc = mat("Galvanized metal", (0.35, 0.42, 0.46), 0.31, 0.72)
matte = mat("Joint rubber", (0.007, 0.009, 0.012), 0.73)
concrete = mat("Poured concrete", (0.22, 0.22, 0.21), 0.68)
detail(concrete)
road = mat("Rain on tarmac", (0.025, 0.026, 0.029), 0.24)
detail(road, True)
paint = mat("Aged road paint", (0.41, 0.36, 0.275), 0.38)
brass = mat("Amber reflector", (1.0, 0.22, 0.026), 0.32, 0.4)
blue = (0.16, 0.68, 1.0)
warm = (1.0, 0.154, 0.034)
lamp = mat("Arc white", blue, 0.22, 0, 6.0)
amber = mat("Safety strip", warm, 0.24, 0, 9.0)
section("01   ·   Wet road")
box("Asphalt", (0, 36, -0.12), (14, 100, 0.24), road)
for side in (-1, 1):
    for x in (2.85, 3.06):
        box("Lane edge", (side * x, 20, 0.0006), (0.09, 70, 0.001), paint)
    box("Gutter", (side * 3.58, 20, 0.001), (0.28, 70, 0.002), steel)
    for i in range(-45, 118):
        box("Slat", (side * 3.58, i * 0.11, 0.003), (0.23, 0.034, 0.004), matte)
    for i in range(-2, 13):
        box("Stud", (side * 2.94, i * 3.4, 0.011), (0.07, 0.09, 0.021), brass, 0.004)
    for i in range(3):
        box(
            "Hold line",
            (side * 2.39, -2.85 - 0.24 * i, 0.001),
            (0.84, 0.105, 0.002),
            paint,
            rot=(0, 0, side * radians(27)),
        )
    for i in range(-1, 12):
        y = i * 4
        box("Curb", (side * 4.34, y, 0.185), (1.17, 3.99, 0.37), concrete, 0.022)
        box("Rail", (side * 3.88, y, 0.414), (0.18, 3.99, 0.09), zinc, 0.012)
        for dy in (-1.5, 1.5):
            box("Cat eye", (side * 3.775, y + dy, 0.285), (0.06, 0.16, 0.048), amber, 0.004)
section("02   ·   Service gallery")
box("Crown", (0, 36, 4.72), (11, 100, 0.48), concrete)
for side in (-1, 1):
    for i in range(-3, 22):
        y = i * 4
        box("Cast panel", (side * 4.9, y, 2.31), (0.2, 3.985, 4.58), concrete, 0.006)
        for z in (0.77, 2.51, 3.08):
            box("Gasket", (side * 4.797, y, z), (0.025, 3.99, 0.023), matte)
        for z in (1.93, 2.07, 2.21):
            box("Bus duct", (side * 4.64, y, z), (0.115, 4, 0.09), steel, 0.015)
        for dy in (-1.62, 1.62):
            box("Band", (side * 4.56, y + dy, 2.07), (0.08, 0.063, 0.52), zinc, 0.006)
    for x in (1.78, 2.08, 2.32):
        box("Ceiling duct", (side * x, 20, 4.21), (0.16, 68, 0.17), steel, 0.04)
    for i in range(-1, 13):
        box("Recess", (side * 4.71, i * 4 + 1, 1.23), (0.17, 3.08, 0.14), steel, 0.015)
        box("Running light", (side * 4.61, i * 4 + 1, 1.22), (0.03, 2.98, 0.039), amber, 0.004)
section("03   ·   Ribbed luminaires")
for i in range(-2, 18):
    y = 4.6 * i + 2.4
    color = lamp if i % 4 != 2 else amber
    for side in (-1, 1):
        path = [(4.22, 0.4), (4.22, 2.72), (3.03, 3.92), (0.08, 3.92)]
        for (x1, z1), (x2, z2) in pairwise(path):
            strip("Rib", (side * x1, y, z1), (side * x2, y, z2), 0.29, 0.49, steel, 0.018)
            if i >= 0:
                strip(
                    "Sleeve",
                    (side * x1, y - 0.253, z1),
                    (side * x2, y - 0.253, z2),
                    0.226,
                    0.024,
                    zinc,
                    0.003,
                )
                strip(
                    "Tube", (side * x1, y - 0.272, z1), (side * x2, y - 0.272, z2), 0.126, 0.021, color, 0.007
                )
        box("Foot", (side * 4.22, y, 0.51), (0.44, 0.77, 0.27), steel, 0.018)
    if -1 <= i <= 10:
        area("Overhead", (0, y, 3.65), (0, y, 0.12), blue if color == lamp else warm, 270, 5.84, 0.34)
    if 0 <= i <= 10:
        for side in (-1, 1):
            area(
                "Practical",
                (side * 3.99, y, 1.67),
                (0, y - 0.7, 0.84),
                blue if color == lamp else warm,
                115,
                0.28,
                2.2,
            )
box("Portal", (0, 82, 2.4), (9, 0.1, 4.7), steel)
section("04   ·   Camera and photographic lights")
area("Driver softbox", (3.6, -1.5, 2.7), (0.37, 0, 0.45), (0.69, 0.92, 1.0), 335, 5.3, 0.36)
area("Warm rake", (-3.8, 0.5, 1.6), (0, 0, 0.44), warm, 355, 0.7, 2.25)
area("Sky bounce", (0, -4, 3.1), (0, 0, 0.6), (0.73, 0.91, 1.0), 115, 4.6, 1.65)
area("Plate bounce", (-3.62, -4.4, 1.46), (-1.2, -1.6, 0.64), (0.76, 0.76, 0.92), 84, 1.95, 1.25)
camdata = bpy.data.cameras.new("Prime")
camdata.lens = 45
camdata.dof.use_dof = True
camdata.dof.aperture_fstop = 2.6
camdata.dof.aperture_blades = 8
pos = Vector((-0.92, -8.01, 1.10))
target = Vector((-0.25, 0.05, 0.60))
camdata.dof.focus_distance = (target - pos).length - 0.8
s.camera = place("Plate camera", camdata, pos, rot=(target - pos).to_track_quat("-Z", "Y").to_euler())
# A twelve-beat camera move at 142 BPM. Frame 119 is the selected hero plate.
s.render.fps = 30
s.frame_start, s.frame_end = 1, 153
for f, location in ((1, (-2.64, -8.17, 1.41)), (77, pos), (153, (0.88, -7.48, 0.73))):
    s.camera.location = location
    s.camera.rotation_euler = (target - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    camdata.dof.focus_distance = (target - Vector(location)).length - 0.8
    s.camera.keyframe_insert("location", frame=f)
    s.camera.keyframe_insert("rotation_euler", frame=f)
    camdata.dof.keyframe_insert("focus_distance", frame=f)
for i in range(4):
    s.timeline_markers.new(f"Beat {i * 4 + 1}", frame=1 + round(4 * i * 60 * 30 / 142))
s.frame_set(args.frame)
section("05   ·   Coupe")
car = place("Turntable", None, (0, 0, 0.004), rot=(0, 0, -radians(37)))
if args.blockout:
    box("Body", (0, 0, 0.545), (1.94, 4.53, 0.83), steel, 0.17, parent=car)
    box("Glass", (0, -0.07, 1.03), (1.75, 2.45, 0.55), matte, 0.21, parent=car)
    for side in (-1, 1):
        box("Lamps", (side * 0.58, -2.26, 0.68), (0.52, 0.035, 0.104), amber, 0.015, parent=car)
else:
    before = set(s.objects)
    bpy.ops.import_scene.gltf(filepath=str(args.model.resolve()))
    model = set(s.objects) - before
    for obj in model:
        if not obj.parent:
            obj.parent = car
        for old in list(obj.users_collection):
            old.objects.unlink(obj)
        group.objects.link(obj)
    bpy.context.view_layer.update()
    for m in {slot.material for obj in model for slot in obj.material_slots if slot.material}:
        tree = m.node_tree
        if not tree:
            continue
        emission = tree.nodes.get("Emission")
        if emission:
            # glTF unlit materials normally disappear in secondary rays.
            # Make the lamp geometry luminous in water and body reflections.
            tree.links.new(emission.outputs[0], tree.nodes["Material Output"].inputs["Surface"])
            emission.inputs["Strength"].default_value = 1.8
        bsdf = tree.nodes.get("Principled BSDF")
        if bsdf and abs(bsdf.inputs["Metallic"].default_value - 0.74) < 0.001:
            bsdf.inputs["Coat Weight"].default_value = 0.48
            bsdf.inputs["Coat Roughness"].default_value = 0.12
            m.name = "Graphite metallic"
    for side in (-1, 1):
        loc = car.matrix_world @ Vector((side * 0.593, -2.415, 0.71))
        aim = car.matrix_world @ Vector((side * 0.593, -3.37, -0.2))
        area("Brake spill", loc, aim, (1.0, 0.004, 0.008), 13.0, 0.45, 0.16)

# Use Blender 5.2's socket-based compositor controls. The scene stays editable.
tree = s.compositing_node_group = bpy.data.node_groups.new("Optical finish", "CompositorNodeTree")
tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
layers = tree.nodes.new("CompositorNodeRLayers")
output = tree.nodes.new("NodeGroupOutput")
glow = tree.nodes.new("CompositorNodeGlare")
layers.location = (-350, 0)
output.location = (260, 0)
glow.inputs["Type"].default_value = "Fog Glow"
glow.inputs["Threshold"].default_value = 1.45
glow.inputs["Strength"].default_value = 0.44
glow.inputs["Size"].default_value = 0.72
tree.links.new(layers.outputs["Image"], glow.inputs["Image"])
tree.links.new(glow.outputs["Image"], output.inputs["Image"])
s.render.filepath = str(HERE / ("preview.png" if args.preview else "Underpass.png"))
if not args.preview:
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = car
    for screen in bpy.data.screens:
        for area3d in screen.areas:
            if area3d.type == "VIEW_3D":
                space = area3d.spaces.active
                space.region_3d.view_perspective = "CAMERA"
                space.region_3d.view_camera_zoom = 12.0
                space.overlay.show_overlays = False
                space.shading.color_type = "MATERIAL"
                space.shading.show_cavity = True
    s.timeline_markers.new("Hero frame", frame=args.frame)
    s.render.filepath = "//Underpass.png"
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "Underpass.blend"), compress=True)
bpy.ops.render.render(write_still=True)
