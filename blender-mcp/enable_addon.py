import sys, traceback
import addon_utils
import bpy

target = "addon"
print("BLENDER_VERSION:", bpy.app.version_string)

mods = [m.__name__ for m in addon_utils.modules()]
print("HAS_TARGET:", target in mods)
print("MODULES_SAMPLE:", [m for m in mods if "mcp" in m.lower() or m == "addon"])

try:
    bpy.ops.preferences.addon_enable(module=target)
    print("ENABLE_OP_OK")
except Exception as e:
    print("ENABLE_OP_FAIL:", e)
    traceback.print_exc()

enabled = [a for a in bpy.context.preferences.addons.keys()]
print("ENABLED_MATCH:", [a for a in enabled if "mcp" in a.lower() or a == "addon"])

try:
    bpy.ops.wm.save_userpref()
    print("PREFS_SAVED")
except Exception as e:
    print("PREFS_SAVE_FAIL:", e)
