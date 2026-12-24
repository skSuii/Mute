# Blender MCP 接入说明（本机 Windows）

## 现在的状态

- Blender 5.3.0 已安装在 `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`
- Blender 端插件 **MCP for Blender v2.9**（作者 Siddharth Ahuja）已安装并启用
  - 插件目录：`%APPDATA%\Blender Foundation\Blender\5.3\scripts\addons`
  - 已关闭重复副本 `blender_mcp.py`，只保留 `addon.py`（两个同名插件同时启用会重复注册 RNA 类而报错）
- 已开启「自动启动服务」（插件默认 `auto_start_server=True`），**Blender 一打开就监听 `127.0.0.1:9876`**
- 客户端桥接脚本：`blender_client.py`（纯标准库，不需要 `uv` / `uvx`）

## 日常怎么用

1. 打开 Blender（不用手动点任何按钮，服务会自动起来）
2. 直接告诉我要做什么，例如「用 Blender 建个马克杯并渲染一张图」

自检命令：

```powershell
cd C:\Users\14853\Documents\Mute\blender-mcp
python blender_client.py ping     # {"pong": true}
python blender_client.py scene    # 当前场景对象列表
```

## blender_client.py 的用法

| 命令 | 作用 |
| --- | --- |
| `ping` | 连通性检查 |
| `scene` | `get_scene_info`，场景名 / 对象数 / 对象列表 / 材质数 |
| `code --code "..."` | 执行内联 Python（在主线程执行，异常会回传 traceback） |
| `code --file script.py` | 执行脚本文件，适合长代码 |
| `shot --out view.png` | 视口截图，走离屏渲染，Blender 不在前台也能出图 |
| `raw --cmd <type> --params <json>` | 直接调插件的其他命令 |

其他可用命令（多数需要先在插件面板里开启对应开关或用自带密钥）：

- 场景读取：`get_object_info`、`get_world_state_snapshot`、`list_scene_items`、`describe_node_type`、`bpy_api_lookup`
- 导出：`export_scene`
- 素材库：`get_polyhaven_status`、`search_polyhaven_assets`、`download_polyhaven_asset`、`set_texture`
- 外部模型：`get_sketchfab_status`、`search_sketchfab_models`、`download_sketchfab_model`、`get_hyper3d_status`、`create_rodin_job`
- AI 生成：`create_media_job`、`poll_media_job`、`save_media_result`（图/视频往返 Blender）

## 两个坑（已经踩过）

1. **节点名会被本地化**：中文界面下 Principled BSDF 的 `node.name` 是「原理化 BSDF」。写脚本时按 `bl_idname` 找节点，不要按名字找：
   ```python
   bsdf = next(n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
   ```
2. **端口被占用就起不来**：如果 9876 上还有别的进程（比如残留的 Blender），先确认 `Get-NetTCPConnection -LocalPort 9876`，必要时在插件面板里换端口，并给客户端传 `BLENDER_MCP_PORT` 环境变量。

## 文件清单

- `blender_client.py` — 客户端桥接脚本（agent 与你自己都能直接用）
- `demo_create.py` — 演示：创建一个金属橙色圆环 `MCP_Torus`
- `viewport.png` — 上面那次执行的视口截图
- `enable_addon.py` / `dedupe_addon.py` — 一次性的插件启用 / 去重脚本，换机器或重装 Blender 时可复用
