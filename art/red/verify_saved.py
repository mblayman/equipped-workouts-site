"""Check that the saved proof works without loading MPFB or external textures."""

import json
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion, Vector


assert not any(name.endswith(".mpfb") for name in sys.modules), "Expected a standalone reopen, without MPFB"
rig = bpy.data.objects["Red - Pose Rig"]
assert rig.type == "ARMATURE" and len(rig.pose.bones) == 137
for name in ("Red - Supplied MPFB Human", "Red - Charcoal Shorts", "Red - White Eyes"):
    obj = bpy.data.objects[name]
    assert any(mod.type == "ARMATURE" and mod.object == rig for mod in obj.modifiers), name
assert len(bpy.data.objects["Red - Supplied MPFB Human"].data.vertices) == 19158
assert bpy.data.objects["Kettlebell - Hand Attachment"].parent_bone == "wrist.R"
assert bpy.data.materials.get("Red - Graphic Cel")
assert bpy.data.materials.get("Red - Soft Illustrated")
assert not [image.filepath for image in bpy.data.images if image.source == "FILE" and image.filepath]

eyes = bpy.data.objects["Red - White Eyes"]
depsgraph = bpy.context.evaluated_depsgraph_get()
before = [vertex.co.copy() for vertex in eyes.evaluated_get(depsgraph).data.vertices]
head = rig.pose.bones["head"]
original = head.matrix_basis.copy()
head.matrix_basis = original @ Quaternion(Vector((1, 0, 0)), 0.1).to_matrix().to_4x4()
bpy.context.view_layer.update()
after = [vertex.co.copy() for vertex in eyes.evaluated_get(depsgraph).data.vertices]
movement = max((a - b).length for a, b in zip(before, after))
assert movement > 0.001, "Saved rig did not deform its eye mesh"
head.matrix_basis = original
bpy.context.view_layer.update()

attachment = bpy.data.objects["Kettlebell - Hand Attachment"]
before_bell = attachment.matrix_world.translation.copy()
wrist = rig.pose.bones["wrist.R"]
original_wrist = wrist.matrix_basis.copy()
wrist.matrix_basis = original_wrist @ Quaternion(Vector((1, 0, 0)), 0.1).to_matrix().to_4x4()
bpy.context.view_layer.update()
bell_movement = (attachment.matrix_world.translation - before_bell).length
assert bell_movement > 0.001, "Kettlebell did not follow its saved hand attachment"
wrist.matrix_basis = original_wrist
bpy.context.view_layer.update()

output = Path(bpy.data.filepath).parent
report_path = output / "validation.json"
report = json.loads(report_path.read_text())
report["standalone_reopen"] = {
    "mpfb_loaded": False,
    "rig_bones": len(rig.pose.bones),
    "external_textures_required": False,
    "eye_deformation_meters": movement,
    "hand_attachment_movement_meters": bell_movement,
}
report_path.write_text(json.dumps(report, indent=2) + "\n")
print("RED PROOF: saved Blender file reopened and posed successfully without MPFB or external textures", flush=True)
