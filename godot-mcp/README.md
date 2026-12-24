# Godot MCP 接入说明（本机 Windows）

## 现在的状态

- Godot 4.8 stable：`C:\Godot_v4.8-stable_win64.exe`（控制台版 `C:\Godot_v4.8-stable_win64_console.exe`）
- MCP 服务端：**@satelliteoflove/godot-mcp v4.3.0**，已 npm 全局安装
  - 包目录：`C:\Users\14853\AppData\Roaming\npm\node_modules\@satelliteoflove\godot-mcp`
  - 入口：`dist\cli.js`（stdio MCP 服务），同时提供 `godot-mcp` 命令
- Godot 端插件：**godot-mcp v4.3.0**，已装进 `Mute\addons\godot_mcp\`，并在 `project.godot` 的 `[editor_plugins]` 里启用
  - 插件启用后自己往 `project.godot` 里写了两处（别删）：
    - `[autoload] MCPGameBridge="res://addons/godot_mcp/game_bridge/mcp_game_bridge.gd"`（运行游戏时与 MCP 通信的桥）
    - `[godot_mcp]` 段（`bind_mode=0`、`port_override_enabled=false`、`port_override=6550`）
  - 改动前的备份：`godot-mcp\project.godot.bak-before-godot-mcp`
- **Godot 编辑器一打开 Mute 项目就自动监听 `ws://127.0.0.1:6550`**（WebSocket；Blender MCP 用 9876，不冲突），编辑器底部还会多一个 “MCP” 面板
- 客户端桥接脚本：`godot_client.py`（纯标准库；内部拉起全局安装的 MCP 服务端走 stdio，用完即关）

## 日常怎么用

1. 打开 Godot 并载入 Mute 项目（不用点任何按钮）：
   ```powershell
   & 'C:\Godot_v4.8-stable_win64.exe' --path 'C:\Users\14853\Documents\Mute' --editor
   ```
2. 直接告诉我要做什么，例如「把教室场景打开看看」「运行游戏截个图」「给这个节点改个属性」

自检命令：

```powershell
cd C:\Users\14853\Documents\Mute\godot-mcp
python godot_client.py status                 # ✓ 已连上 Godot 编辑器，可用工具 21 个
python godot_client.py shot --editor --viewport 3d   # 存到 shots\editor_*.png
```

## godot_client.py 的用法

| 命令 | 作用 |
| --- | --- |
| `status` | 连通性 + 项目信息（名称/路径/Godot 版本）+ 编辑器状态（当前场景、是否在运行） |
| `tools [关键字]` | 列出 21 个工具及 action 枚举，可按关键字过滤，如 `tools scene` |
| `call <工具> <参数>` | 调用任意工具。参数可写 `key=value`（`call godot_project action=get_info`）或整段 JSON；裸词当 action（`call godot_scene open path=res://...`） |
| `shot [--editor\|--game] [--viewport 2d\|3d] [--out a.png]` | 截图：默认编辑器视口；`--game` 截运行中的游戏画面 |

环境变量：`GODOT_HOST` / `GODOT_PORT`（默认 `127.0.0.1` / `6550`）、`GODOT_MCP_WAIT`（等待连接秒数，默认 20）。

## 工具速览（21 个）

**编辑器/项目（不用运行游戏）**

- `godot_scene` — open / save / reload 场景（你直接改 `.tscn` 后 reload 让编辑器刷新）
- `godot_node_read` / `godot_node_edit` — 读节点属性、场景树、查找；改属性 / reparent
- `godot_editor_read` — get_state / get_selection / get_log_messages（编辑器报错）/ get_stack_trace / screenshot_editor / screenshot_game
- `godot_editor_edit` — select / run / stop / restart / rescan / set_viewport_2d 等（运行、停、重新扫描文件）
- `godot_project` — get_info / get_settings / addon_status / check_stale
- `godot_resource` — 按路径读资源（SpriteFrames、TileSet、Material、Texture2D…）
- `godot_scene3d` — 3D 空间数据：全局变换、Mesh AABB 等（引擎算出来的，.tscn 里看不到）
- `godot_docs` — 查 Godot 官方文档
- `godot_animation_read` / `godot_animation_edit` — AnimationPlayer 的动画/轨道/关键帧读写与预览
- `godot_tilemap_read` / `godot_tilemap_edit`、`godot_gridmap_read` / `godot_gridmap_edit` — 瓦片图 / GridMap 单元格读写

**运行中的游戏（先 `godot_editor_edit run` 或 `godot_scene run`）**

- `godot_input` — 注入输入（动作、手柄、键盘鼠标、序列）
- `godot_runtime_state` — digest / watch：读游戏内实时状态
- `godot_game_time` — freeze / step / thaw：把游戏时间捏在手里，方便一帧一帧看
- `godot_exec` — 在运行中的游戏里跑 GDScript（造测试场景用）
- `godot_profiler` — 性能快照 / 采样
- `godot_validate_meshes` — 检查运行中游戏里代码生成的网格有没有问题

## 在豆包里接成「自定义连接器」（可选）

路径：**插件·技能·伙伴 → 插件 → 右上角 + 添加 → 新建自定义连接器**

| 字段 | 填写 |
| --- | --- |
| 服务器名称 | `Godot` |
| 传输类型 | `STDIO` |
| 运行命令 | `C:\Program Files\nodejs\node.exe` |
| 参数 | `C:\Users\14853\AppData\Roaming\npm\node_modules\@satelliteoflove\godot-mcp\dist\cli.js` |
| 环境变量 | `GODOT_HOST=127.0.0.1`、`GODOT_PORT=6550`（默认值，可不填） |

配好后新开一个对话，工具里就会出现 `godot_*`。前提同样是 **Godot 已打开 Mute 项目**。

> 另外也顺手加进了 opencode 的全局 MCP 配置（`C:\Users\14853\.config\opencode\opencode.json`，和 blender 并列，用 `opencode mcp add` 写入的；原文件备份在 `opencode.json.bak-before-godot`）。**注意**：opencode 的后台服务（`opencode.exe serve --service`）一旦起来就会常驻占着 Godot 桥（还会顺带拉起 blender-mcp），这时命令行 `godot_client.py` 会被拒。两者不要同时用。

其他 MCP 客户端的通用 JSON：

```json
{
  "mcpServers": {
    "godot": {
      "command": "C:\\Program Files\\nodejs\\node.exe",
      "args": ["C:\\Users\\14853\\AppData\\Roaming\\npm\\node_modules\\@satelliteoflove\\godot-mcp\\dist\\cli.js"]
    }
  }
}
```

## 几个坑（已经踩过）

1. **Godot 没开 → Not connected**：编辑器没打开 Mute 项目，6550 就没人监听。`godot_client.py` 会直接提示你先打开项目。
2. **刚启动服务器就调工具会“抢跑”**：MCP 服务端启动后是在后台连编辑器的，头 1–2 秒就调工具可能得到 `Never successfully connected to Godot`。等一两秒重试即可（`godot_client.py` 已自动重试，最多等 20 秒）。
3. **一个编辑器同一时间只服务一个 MCP 客户端**：第二个客户端会被拒（close code 4001）并自动重试等待。最可能抢桥的是 opencode 后台服务（`opencode.exe serve --service`，见上）；豆包连接器和命令行也别同时用，后到的会等前一个退出。`godot_client.py` 被占住时会提示 `Another client is already connected`，关掉占用方再试。
4. **编辑器刚打开或项目改过名时会重新导入资源**：期间 CPU 100%、WebSocket 握手会卡住，等导入完就好（这次改名成 Mute 后第一次打开导了约 2–3 分钟）。
5. **端口被占用**：日志会写 `Failed to start server on 127.0.0.1:6550`。项目设置里把 `godot_mcp/port_override_enabled` 打开、`godot_mcp/port_override` 换一个端口，再给客户端 / 连接器设 `GODOT_PORT` 即可。
6. **卸载**：项目设置 → 插件里关掉 godot-mcp，删 `addons/godot_mcp/`，删 `project.godot` 的 `[autoload]` 那行和 `[godot_mcp]` 段（或直接用备份恢复）。

## 文件清单

- `godot_client.py` — 客户端桥接脚本（agent 与你自己都能直接用）
- `shots\` — 截图输出目录（`shot` 默认存这里；里面留了一张本次自检的编辑器 3D 视口截图）
- `project.godot.bak-before-godot-mcp` — 接入前 `project.godot` 的备份

## 接入时已验证

- `godot_client.py status` → ✓ 已连上 Godot 编辑器（godot-mcp 4.3.0，21 个工具），项目 `Mute`，`4.8-stable (official)`
- `godot_client.py shot --editor --viewport 3d` → 成功拿到 3D 视口 PNG（约 0.5 MB）