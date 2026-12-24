import bpy

# 两个同名插件副本(addon.py / blender_mcp.py)同时启用会重复注册 RNA 类，
# 这里只保留一份，避免冲突。
try:
    bpy.ops.preferences.addon_disable(module="blender_mcp")
    print("DISABLED: blender_mcp")
except Exception as e:
    print("DISABLE_FAIL:", e)

try:
    bpy.ops.preferences.addon_enable(module="addon")
    print("ENABLED: addon")
except Exception as e:
    print("ENABLE_FAIL:", e)

bpy.ops.wm.save_userpref()
print("FINAL ADDONS:", [a for a in bpy.context.preferences.addons.keys() if "mcp" in a.lower() or a == "addon"])
