"""Build a Red feasibility proof from MPFB's supplied humanoid mesh."""

import importlib
import json
import math
import os
from pathlib import Path
import sys
import time

import addon_utils
import bpy
from mathutils import Quaternion, Vector


ROOT = Path(__file__).resolve().parents[2]
RESOURCES = ROOT / "art/red/resources"
OUTPUT = Path(os.environ["RED_PROOF_OUTPUT"])
OUTPUT.mkdir(parents=True, exist_ok=True)

bpy.context.preferences.extensions.repos.new(
    name="Red Proof", module="red_proof",
    custom_directory=os.environ["RED_PROOF_EXTENSION_REPO"],
)
module_name = "bl_ext.red_proof.mpfb"
addon_utils.enable(module_name, default_set=True, persistent=False)
mpfb = importlib.import_module(module_name)
assert mpfb.ClassManager is not None, "MPFB registration failed"

HumanService = importlib.import_module(module_name + ".services.humanservice").HumanService
TargetService = importlib.import_module(module_name + ".services.targetservice").TargetService
ObjectService = importlib.import_module(module_name + ".services.objectservice").ObjectService
HumanObjectProperties = importlib.import_module(module_name + ".entities.objectproperties").HumanObjectProperties

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
human = HumanService.create_human(
    mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True,
    feet_on_ground=False, scale=0.1,
)
human.name = "Red - Supplied MPFB Human"
macros = {"gender": 1.0, "age": 0.5, "muscle": 1.0, "weight": 0.55, "height": 0.55, "proportions": 0.6}
for name, value in macros.items():
    HumanObjectProperties.set_value(name, value, entity_reference=human)
TargetService.reapply_macro_details(human)
for path, weight in [
    ("torso/torso-vshape-incr.target.gz", 0.2),
    ("torso/measure-shoulder-dist-incr.target.gz", 0.15),
    ("nose/nose-scale-depth-decr.target.gz", 0.8),
    ("mouth/mouth-upperlip-volume-decr.target.gz", 0.6),
]:
    TargetService.load_target(human, str(Path(mpfb.__file__).parent / "data/targets" / path), weight=weight)
ObjectService.activate_blender_object(human, deselect_all=True)
human.location.z = -ObjectService.get_lowest_point(human)
bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

rig = HumanService.add_builtin_rig(human, "default_no_toes", import_weights=True)
rig.name = "Red - Pose Rig"
shorts = HumanService.add_mhclo_asset(
    str(RESOURCES / "clothes/cortu_jeans_shorts/cortu_jeans_shorts.mhclo"), human,
    asset_type="Clothes", subdiv_levels=0, material_type="NONE",
    set_up_rigging=True, interpolate_weights=True, import_subrig=False, import_weights=True,
)
eyes = HumanService.add_mhclo_asset(
    str(RESOURCES / "eyes/low-poly/low-poly.mhclo"), human,
    asset_type="Eyes", subdiv_levels=0, material_type="NONE",
    set_up_rigging=True, interpolate_weights=True, import_subrig=False, import_weights=True,
)
shorts.name = "Red - Charcoal Shorts"
eyes.name = "Red - White Eyes"
bpy.context.view_layer.update()

assert len(human.data.vertices) == 19158, "Expected the downloaded MakeHuman base mesh"
assert len(rig.pose.bones) > 50, "The pose rig is incomplete"
for asset in (human, shorts, eyes):
    assert any(mod.type == "ARMATURE" and mod.object == rig for mod in asset.modifiers), asset.name
    assert len(asset.vertex_groups) > 0, f"No skinning weights on {asset.name}"


def evaluated_positions(obj):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [vertex.co.copy() for vertex in evaluated.data.vertices]


def check_deformation(obj, bone_name):
    bone = rig.pose.bones[bone_name]
    original = bone.matrix_basis.copy()
    before = evaluated_positions(obj)
    bone.rotation_mode = "XYZ"
    bone.rotation_euler.x = 0.15
    bpy.context.view_layer.update()
    after = evaluated_positions(obj)
    movement = max((a - b).length for a, b in zip(before, after))
    bone.matrix_basis = original
    bpy.context.view_layer.update()
    assert movement > 0.001, f"{obj.name} did not deform with {bone_name}"
    return movement


deformation = {
    "body": check_deformation(human, "upperarm01.R"),
    "shorts": check_deformation(shorts, "upperleg01.L"),
    "eyes": check_deformation(eyes, "head"),
}


def rotate_global(bone_name, axis, angle):
    bone = rig.pose.bones[bone_name]
    rest = bone.bone.matrix_local.to_quaternion()
    bone.rotation_mode = "QUATERNION"
    bone.rotation_quaternion = rest.inverted() @ Quaternion(axis, angle) @ rest


rotate_global("upperarm01.R", Vector((0, 1, 0)), math.radians(-32))
rotate_global("upperarm01.L", Vector((0, 1, 0)), math.radians(40))
rotate_global("head", Vector((0, 0, 1)), math.radians(-8))
rig.pose.bones["wrist.R"].rotation_mode = "XYZ"
rig.pose.bones["wrist.R"].rotation_euler.y = math.radians(-75)
for finger in range(2, 6):
    for segment, angle in enumerate((0.8, 1.05, 0.65), start=1):
        bone = rig.pose.bones[f"finger{finger}-{segment}.R"]
        bone.rotation_mode = "XYZ"
        bone.rotation_euler.x = angle
for segment, angle in enumerate((0.25, 0.45, 0.45), start=1):
    bone = rig.pose.bones[f"finger1-{segment}.R"]
    bone.rotation_mode = "XYZ"
    bone.rotation_euler.x = angle
bpy.context.view_layer.update()


def color(hex_value):
    channels = [int(hex_value[index:index + 2], 16) / 255 for index in (0, 2, 4)]
    return tuple(value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in channels) + (1,)


def plain_material(name, hex_value, roughness=0.8):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.diffuse_color = color(hex_value)
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = color(hex_value)
    shader.inputs["Roughness"].default_value = roughness
    return material


def cel_material(name, interpolation):
    material = bpy.data.materials.new(name)
    material.use_fake_user = True
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    diffuse = nodes.new("ShaderNodeBsdfDiffuse")
    diffuse.inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
    convert = nodes.new("ShaderNodeShaderToRGB")
    normalize = nodes.new("ShaderNodeMath")
    normalize.operation = "MULTIPLY"
    normalize.inputs[1].default_value = 0.3
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = interpolation
    stops = [(0.0, "330914"), (0.10, "670e22"), (0.28, "b20e2a"), (0.50, "db203b"), (0.85, "f05b5e")]
    ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    for index, (position, hex_value) in enumerate(stops):
        stop = ramp.color_ramp.elements[0] if index == 0 else ramp.color_ramp.elements.new(position)
        stop.position = position
        stop.color = color(hex_value)
    emission = nodes.new("ShaderNodeEmission")
    output = nodes.new("ShaderNodeOutputMaterial")
    links = material.node_tree.links
    links.new(diffuse.outputs["BSDF"], convert.inputs["Shader"])
    links.new(convert.outputs["Color"], normalize.inputs[0])
    links.new(normalize.outputs[0], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], emission.inputs["Color"])
    links.new(emission.outputs["Emission"], output.inputs["Surface"])
    return material


hard = cel_material("Red - Graphic Cel", "CONSTANT")
soft = cel_material("Red - Soft Illustrated", "LINEAR")
charcoal = plain_material("Charcoal Training Shorts", "242630")
white = plain_material("Unmarked White Eyes", "f4eee4", roughness=0.5)
iron = plain_material("Cast Iron", "24262b", roughness=0.65)
for obj, material in ((human, hard), (shorts, charcoal), (eyes, white)):
    obj.data.materials.clear()
    obj.data.materials.append(material)
    for polygon in obj.data.polygons:
        polygon.material_index = 0
        polygon.use_smooth = True
    subdivision = obj.modifiers.new("Proof Surface Smoothing", "SUBSURF")
    subdivision.levels = 1
    subdivision.render_levels = 1
clearance = shorts.modifiers.new("Cloth Surface Clearance", "DISPLACE")
clearance.direction = "NORMAL"
clearance.strength = 0.003
clearance.mid_level = 0

# This is an equipment prop; the body remains the downloaded, skinned human mesh.
grip = rig.matrix_world @ rig.pose.bones["finger3-1.R"].head
bell_root = bpy.data.objects.new("Kettlebell - Hand Attachment", None)
bpy.context.collection.objects.link(bell_root)
bell_root.location = grip
bpy.context.view_layer.update()
bell_parts = []
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.115, location=grip + Vector((0, 0, -0.22)))
bell_body = bpy.context.object
bell_body.name = "Kettlebell - Cast Body"
for vertex in bell_body.data.vertices:
    vertex.co.y *= 0.85
    vertex.co.z = max(vertex.co.z, -0.095)
bell_parts.append(bell_body)
bpy.ops.mesh.primitive_torus_add(
    major_segments=64, minor_segments=12, major_radius=0.086, minor_radius=0.014,
    location=grip + Vector((0, 0, -0.09)), rotation=(math.pi / 2, 0, 0),
)
bell_handle = bpy.context.object
bell_handle.name = "Kettlebell - Handle"
bell_parts.append(bell_handle)
for obj in bell_parts:
    obj.data.materials.append(iron)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    obj.parent = bell_root
    obj.matrix_parent_inverse = bell_root.matrix_world.inverted()
world = bell_root.matrix_world.copy()
bell_root.parent = rig
bell_root.parent_type = "BONE"
bell_root.parent_bone = "wrist.R"
bell_root.matrix_world = world
bpy.context.view_layer.update()


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 900
scene.render.resolution_y = 1200
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.film_transparent = True
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0
scene.view_settings.gamma = 1
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = color("eee8da")
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
for name, position, energy, size in [
    ("Key - Large Softbox", (-3, -4, 5), 500, 4),
    ("Fill - Softbox", (4, -2, 3), 80, 3),
    ("Rim - Softbox", (-2, 3, 4), 250, 3),
]:
    light_data = bpy.data.lights.new(name, "AREA")
    light_data.energy = energy
    light_data.shape = "DISK"
    light_data.size = size
    light = bpy.data.objects.new(name, light_data)
    bpy.context.collection.objects.link(light)
    light.location = position
    aim(light, (0, 0, 1))
camera_data = bpy.data.cameras.new("Proof Camera")
camera = bpy.data.objects.new("Proof Camera", camera_data)
bpy.context.collection.objects.link(camera)
camera.location = (-3.4, -6.5, 2.6)
camera_data.type = "ORTHO"
camera_data.ortho_scale = 2.25
aim(camera, (0, 0, 0.92))
scene.camera = camera
scene.render.use_freestyle = True
line_style = scene.view_layers[0].freestyle_settings.linesets[0].linestyle
line_style.color = (0.06, 0.025, 0.035)
line_style.thickness = 1.1

ObjectService.activate_blender_object(rig, deselect_all=True)
rig.show_in_front = True
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces.active.region_3d.view_perspective = "CAMERA"

report = {
    "blender": bpy.app.version_string,
    "mpfb": list(mpfb.VERSION),
    "source": "MPFB supplied MakeHuman base.obj",
    "body_vertices": len(human.data.vertices),
    "body_faces": len(human.data.polygons),
    "bones": len(rig.pose.bones),
    "shorts_vertices": len(shorts.data.vertices),
    "eyes_vertices": len(eyes.data.vertices),
    "height": human.dimensions.z,
    "deformation_meters": deformation,
    "macros": macros,
}
(OUTPUT / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
print("RED PROOF: humanoid, fitted shorts, eyes, and actual rig-deformation checks passed", flush=True)
print(json.dumps(report, indent=2), flush=True)

scene.render.filepath = str(OUTPUT / "red-graphic.png")
bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT / "red-proof.blend"))
if "--check-only" not in sys.argv:
    render_seconds = {}
    for material, name in ((hard, "red-graphic.png"), (soft, "red-soft.png")):
        human.data.materials[0] = material
        scene.render.use_freestyle = material == hard
        scene.render.filepath = str(OUTPUT / name)
        started = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        render_seconds[name] = round(time.perf_counter() - started, 2)
    human.data.materials[0] = hard
    scene.render.use_freestyle = True
    scene.render.filepath = str(OUTPUT / "red-graphic.png")
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT / "red-proof.blend"))
    report["render_seconds"] = render_seconds
    (OUTPUT / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
    (OUTPUT / "index.html").write_text("""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Red / Blender Base-Mesh Proof</title><link rel="icon" href="data:,"><style>
*{box-sizing:border-box}body{margin:0;background:#f5f2e9;color:#20211e;font:16px/1.6 Arial,sans-serif}
main{width:min(1300px,calc(100% - 40px));margin:40px auto}h1{font-size:clamp(28px,4vw,48px);line-height:1.1}
.note{max-width:850px;color:#62615a}.views{display:grid;grid-template-columns:1fr 1fr;gap:24px}
figure{margin:0;border:1px solid #d7d3c8;background:#eee9de}img{display:block;width:100%;height:auto}
figcaption{padding:20px;border-top:1px solid #d7d3c8;background:#faf8f3}strong{display:block}a{color:#a70f2a}
@media(max-width:650px){.views{grid-template-columns:1fr}}
</style></head><body><main><p>Equipped Workouts / 3D feasibility test</p><h1>One Human Mesh. Two Render Treatments.</h1>
<p class="note">Blender 5.3 + MPFB 2.0.18. The supplied human mesh has a working pose rig, fitted shorts, and fitted eyes.
This is a technical and shading proof, not a finished Red design. Head shape, proportions, clothing, and hand contact need further review.</p>
<div class="views"><figure><img src="red-graphic.png" alt="Red human mesh holding a kettlebell, rendered with discrete shading bands and outlines.">
<figcaption><strong>Graphic Cel</strong>Discrete red shading bands and thin contour lines.</figcaption></figure>
<figure><img src="red-soft.png" alt="The same mesh and pose rendered with softer red shading."><figcaption><strong>Soft Illustrated</strong>Smoother shading transitions, without ink outlines.</figcaption></figure></div>
<p><a href="red-proof.blend">Editable Blender project</a> &middot; <a href="validation.json">Technical validation report</a></p>
<p class="note">This proof is separate from the website. No mascot biography or website redesign is included.</p>
</main></body></html>\n""")
    print(f"RED PROOF: renders and editable project saved in {OUTPUT}", flush=True)
