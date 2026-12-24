import bpy
import math

# 演示：由 agent 通过 MCP 在 Blender 里创建/更新一个金属橙色圆环
# 注意：界面为中文时节点名会被本地化，必须按 bl_idname 查找节点
obj = bpy.data.objects.get("MCP_Torus")
if obj is None:
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.mesh.primitive_torus_add(location=(0, 0, 2.4), major_radius=1.1, minor_radius=0.32)
    obj = bpy.context.active_object
    obj.name = "MCP_Torus"
obj.rotation_euler = (math.radians(22), 0, 0)

mat = bpy.data.materials.get("MCP_Orange") or bpy.data.materials.new("MCP_Orange")
mat.use_nodes = True
bsdf = next(n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
bsdf.inputs["Base Color"].default_value = (1.0, 0.42, 0.08, 1.0)
bsdf.inputs["Metallic"].default_value = 0.65
bsdf.inputs["Roughness"].default_value = 0.25
if not obj.data.materials:
    obj.data.materials.append(mat)

print("OK", obj.name, "polys=", len(obj.data.polygons), "mat=", mat.name)
