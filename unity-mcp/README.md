# 团结引擎（Unity / Tuanjie）MCP 接入说明（本机 Windows）

## 现在的状态

- 编辑器：**团结引擎 Tuanjie 2022.3.62t20（Tuanjie 1.11.3）**
  `C:\Program Files\Tuanjie\Hub\Editor\2022.3.62t20\Editor\Tuanjie.exe`（当前正开着）
- 工程：`C:\Users\14853\Documents\Mute\My`（工程清单里已有 `cn.tuanjie.codely.bridge` 1.0.98）
  - 编辑器一打开工程就会写发现文件 `My\Temp\.com-unity-codely.json`（字段 `unity_port` / `reloading` / `reason`）。**端口每次重启都会变，别硬编码**，服务端自己读。
- MCP 服务端：**Tuanjie Cowork 自带的 codely CLI**，不用另装任何 npm / pip 包
  - 路径：`C:\Users\14853\AppData\Local\Programs\Tuanjie Cowork\cli\bin\win32-x64\codely.exe`
  - 命令：`codely serve unity-mcp --stdio --unity-project-path <工程根>`
  - 暴露 15 个工具 + 2 个资源（`unity://system-prompt`、`unity://connection-status`），serverInfo 为 `unity-mcp-server 0.0.1`
- 启动器：**`unity_mcp_launcher.js`**（Node）—— 给 codely 补两样它自己搞不定的东西：
  1. `CODELY_TOKEN`：从 `~\.codely\cowork-settings.json` 的 `ContinueAccessToken` 现读现用（就是 Tuanjie Cowork 的登录态）；读不到就退回占位令牌 `local-bridge-only`（本地桥照常工作，只是事件上报会 401 多刷几行 stderr）
  2. `--unity-project-path`（默认 `C:\Users\14853\Documents\Mute\My`，可用环境变量 `UNITY_PROJECT_PATH` 覆盖）
- 命令行客户端：**`unity_client.py`**（纯 Python 标准库，内部拉起启动器走 MCP stdio，用完即关）
- 已注册进 **opencode 全局配置** `C:\Users\14853\.config\opencode\opencode.json`，服务器名 `unity`（和 blender、godot 并列；原文件备份在 `opencode.json.bak-before-unity`）
- 说明：这台机器上的团结引擎是 2022.3 内核，**不是** Unity 6 官方那套 `com.unity.ai.assistant` 的 Unity MCP；这里用的是团结引擎生态原生的 **Codely Bridge MCP**（`codely serve unity-mcp`），也是团结官方文档给的接法。

## 日常怎么用

1. 用团结 Hub / 编辑器打开 `Documents\Mute\My` 工程（不用点任何按钮）
2. 直接告诉我要做什么，比如「看看现在打开的是哪个场景」「运行游戏截个图」「建个 Cube 改个颜色」
3. 自检命令：

```powershell
cd C:\Users\14853\Documents\Mute\unity-mcp
python unity_client.py status
python unity_client.py shot capture_scene_view      # 截图默认存 <工程根>\screenshots\*.png
```

## unity_client.py 的用法

全局选项写在子命令**前面**：`--project <工程根>`、`--timeout <秒>`（默认 180）、`--json`、`--debug`。

| 命令 | 作用 |
| --- | --- |
| `status` | 连通性 + Bridge 端口 + 编辑器状态（Play 模式 / 是否编译中 / 当前场景 / 控制台未读） |
| `tools [关键字]` | 列出 15 个工具；带关键字则展开该工具的参数、枚举与必填项 |
| `call <工具> [参数...]` | 调用任意工具。`key=value` 写法；裸词当 action；值以 `{`/`[` 开头按 JSON 解析；`key=@文件` 把文件内容当值；也可整段 JSON |
| `console [get\|clear] [参数...]` | 读 / 清控制台（默认 get） |
| `shot [action] [参数...]` | 截图（默认 `capture_scene_view`），如 `shot capture_scene_view view=front filename=a.png` |
| `script <file.cs> ["摘要"] [--runtime]` | 执行 C# 脚本：默认 `exec_editor_script`（Edit Mode）；加 `--runtime` 走 `exec_runtime_script`（自动进/退 Play Mode） |

例子：

```powershell
python unity_client.py call unity_editor action=get_state
python unity_client.py call unity_gameview action=get_resolution
python unity_client.py script examples\hello_editor.cs "unity-mcp 自检"
python unity_client.py --timeout 300 call unity_editor action=refresh
```

## 15 个工具速览

**编辑器控制 / 状态**

- `unity_editor` — get_state / refresh（同步导入改动 + 编译 + 清 Console，默认把 Console 错误带回来）/ play / pause / resume / stop
- `unity_console` — get / clear（没有增量读：先 clear 定边界再 get；支持 filterText、types、format=json 等）
- `unity_menu` — execute / get_available_menus（按菜单路径执行；危险菜单有黑名单）
- `unity_gameview` — get_resolution / set_resolution / list_resolutions
- `unity_dialog` — 主线程被原生弹窗卡住时，按按钮文字正则点掉它
- `unity_job` — status / list / cancel：查询或取消桥接里的长任务（主线程忙时也能用）

**脚本（最常用的「双手」）**

- `exec_editor_script` — 在 Edit Mode 跑 C# 脚本（Roslyn Scripting），能写文件、改场景、资产、Prefab、Animation、ProjectSettings……**会自动退出 Play Mode**
- `exec_runtime_script` — 在 Play Mode 跑 C# 行为验证，**自动进入 Play Mode 并等待**，支持 Task / IEnumerator、`record_game_view` 录 MP4
- `execute_custom_tool` — 调在编辑器里用 C# 特性注册的自定义工具

**资源 / 画面 / 其他**

- `unity_screenshot` — capture_scene_view / capture_scene_camera / capture_main_camera / capture_specific_camera / capture_asset / capture_ui_toolkit / start_game_view_recording / finish_game_view_recording（**输出目录必须留在工程内**，默认 `<工程根>\screenshots`）
- `unity_shader` — compile（变体预热）/ preview（渲染预览图）
- `unity_package` — install_package / remove_package / list_packages（UPM）
- `unity_bake` — bake_navmesh / bake_lighting / clear_navmesh / clear_baked_data
- `unity_guid` — path_to_guid（团结引擎 `.meta` 里存的是加密 guid，交给运行中的编辑器解）
- `unity_wiki` — list_categories / list_category / read_article（查 Unity 开发经验 wiki）

完整 schema 随时用 `python unity_client.py tools <工具名>` 看。

## 在豆包里接成「自定义连接器」（可选）

路径：**插件·技能·伙伴 → 插件 → 右上角 + 添加 → 新建自定义连接器**

| 字段 | 填写 |
| --- | --- |
| 服务器名称 | `Unity` |
| 传输类型 | `STDIO` |
| 运行命令 | `C:\Program Files\nodejs\node.exe` |
| 参数 | `C:\Users\14853\Documents\Mute\unity-mcp\unity_mcp_launcher.js` |
| 环境变量 | 可不填（默认工程就是 `...\Mute\My`；要换工程填 `UNITY_PROJECT_PATH=<工程根>`） |

配好后新开一个对话，工具里就会出现 `unity_*` / `exec_*`。前提同样是**团结编辑器已打开该工程**。

## opencode 里加的配置（已写入）

`C:\Users\14853\.config\opencode\opencode.json` → `mcp.servers.unity`：

```json
"unity": {
  "type": "local",
  "command": [
    "C:\\Program Files\\nodejs\\node.exe",
    "C:\\Users\\14853\\Documents\\Mute\\unity-mcp\\unity_mcp_launcher.js"
  ],
  "environment": { "UNITY_PROJECT_PATH": "C:\\Users\\14853\\Documents\\Mute\\My" }
}
```

其他 MCP 客户端的通用 JSON：

```json
{
  "mcpServers": {
    "unity": {
      "command": "C:\\Program Files\\nodejs\\node.exe",
      "args": ["C:\\Users\\14853\\Documents\\Mute\\unity-mcp\\unity_mcp_launcher.js"]
    }
  }
}
```

## 几个坑 / 纪律

1. **编辑器没开 → 连不上**：先确认 Hub / 编辑器开着 `Mute\My`；`Temp\.com-unity-codely.json` 里 `reloading=true` 时在编译/域重载，等它变 `ready`。
2. **CODELY_TOKEN**：不传令牌时 `codely serve unity-mcp` 会走浏览器设备授权流程并卡住；`unity_mcp_launcher.js` 已自动从 Cowork 登录态取令牌。令牌以后过期也没事——最多退化成占位令牌（stderr 刷 401 上报日志、每次调用慢 1~2 秒），本地桥不受影响。
3. **截图 / 录屏输出必须在 Unity 工程内**：`path` 传工程外目录会报 `'path' must stay inside the current Unity project`。默认就是 `<工程根>\screenshots`。
4. **写操作纪律**：任何写操作前先 `unity_editor get_state`；编辑器在 Play / Paused 时不要改 `.cs` / `.prefab` / 场景，先问用户是否停掉；`exec_editor_script` 会自动退出 Play Mode（丢弃运行态）。
5. **改 C# 代码的闭环**：`exec_editor_script` 用 `File.WriteAllText` 写文件 → `unity_editor action=refresh`（编译 + 清 Console，带 `console_mode=errors`）→ 读返回的 Console 错误；日志遵循「clear → act → get」；运行期行为验证用 `exec_runtime_script`；**有编译错误时桥不可用**，得先修编译错误。
6. **多客户端可并存**：和 Godot 不同，团结的 Codely Bridge 允许同一编辑器同时被多个 MCP 客户端连（opencode、豆包连接器、`unity_client.py` 可以一起用）。
7. **弹窗阻塞**：编辑器被原生模态框卡住时调 `unity_dialog action=click button=<按钮文字正则>`；长任务用 `unity_job` 轮询。
8. **回滚 / 卸载**：删掉 `opencode.json` 里的 `unity` 条目（或用 `opencode.json.bak-before-unity` 恢复），再删本目录即可；工程侧不用动任何东西（桥包本来就是 Cowork 注入的）。

## 文件清单（`C:\Users\14853\Documents\Mute\unity-mcp\`）

- `unity_client.py` — 命令行桥接客户端（agent 与你自己都能用）
- `unity_mcp_launcher.js` — stdio 启动器：自动注入 CODELY_TOKEN + 工程路径
- `examples\hello_editor.cs` — 最小 Edit Mode C# 脚本示例（自检用）
- `shots\unity_mcp_selftest.png` — 本次自检截的场景视图（960×540，默认 SampleScene）
- 备份：`C:\Users\14853\.config\opencode\opencode.json.bak-before-unity`

## 接入时已验证

- `unity_client.py status` → ✓ unity-mcp-server 0.0.1，15 个工具，Bridge `localhost:51947`（reloading=False, reason=ready），Tuanjie 2022.3.62t20，场景 `Assets/Scenes/SampleScene.scene`，Play 模式 stopped
- `unity_client.py console` → ✓ 读回控制台日志（1 组）
- `unity_client.py call unity_gameview action=get_resolution` → ✓ 1532×769（Free Aspect）
- `unity_client.py shot capture_scene_view filename=unity_mcp_selftest.png` → ✓ 960×540 PNG（已挪到 `shots\`）
- `unity_client.py script examples\hello_editor.cs "unity-mcp 自检"` → ✓ 7807 ms，抓回日志 `[unity-mcp] hello from exec_editor_script, scene = Assets/Scenes/SampleScene.scene`
- `opencode --print-logs --log-level debug mcp list` → ✓ `blender` / `godot` / `unity` 三个都是 connected