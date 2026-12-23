#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""团结引擎 (Unity / Tuanjie) MCP 命令行桥接 —— 纯 Python 标准库。

原理：拉起同目录的 unity_mcp_launcher.js（内部运行 Tuanjie Cowork 自带 codely CLI 的
`codely serve unity-mcp --stdio --unity-project-path <工程根>`），走 MCP stdio 协议
与正在运行的团结编辑器通信。编辑器重启后端口会变，服务端每次自己从
<Temp/.com-unity-codely.json> 读取，不用手动配端口。

用法：
  python unity_client.py status                    连通性 + 编辑器/场景状态
  python unity_client.py tools [关键字]            列出工具（带关键字则展开参数细节）
  python unity_client.py call <工具> [参数...]     调用任意工具
  python unity_client.py console [get|clear] [...] 控制台读取 / 清空
  python unity_client.py shot [action] [参数...]   截图（默认 capture_scene_view）
  python unity_client.py script <file.cs> ["摘要"] [--runtime]  执行 C# 脚本（默认 Edit Mode）

全局选项（写在子命令前）：
  --project PATH   团结工程根目录（默认环境变量 UNITY_PROJECT_PATH 或 C:\\Users\\14853\\Documents\\Mute）
  --timeout SEC    单次工具调用超时秒数（默认 180）
  --json           输出原始 JSON（便于脚本再处理）
  --debug          把 codely 的 stderr 日志原样打到终端

参数写法：key=value；裸词（不带 =）当作 action；value 以 { 或 [ 开头按 JSON 解析；
1/0/true/false 按布尔解析；写 key=@文件路径 可把文件内容作为值（脚本用）。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PROJECT = r"C:\Users\14853\Documents\Mute"
NODE_CANDIDATES = [shutil.which("node"), r"C:\Program Files\nodejs\node.exe"]
CODELY_CANDIDATES = [
    os.environ.get("UNITY_MCP_CODELY"),
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Tuanjie Cowork", "cli", "bin", "win32-x64", "codely.exe"),
]

# codely 事件上报的噪音日志（401 时会刷屏），默认吞掉
NOISE_PREFIXES = (
    "Event ",
    "Failed to send event",
    "    at ",
    "Event retry",
)


def _first_existing(paths):
    for p in paths:
        if p and os.path.exists(p):
            return p
    return None


class McpError(RuntimeError):
    pass


class McpSession:
    """最小的 MCP stdio 客户端：initialize -> tools/list / tools/call。"""

    def __init__(self, project=None, timeout=180, debug=False):
        self.project = project or os.environ.get("UNITY_PROJECT_PATH") or DEFAULT_PROJECT
        self.timeout = timeout
        self.debug = debug
        self._next_id = 0
        self._pending = {}
        self._lock = threading.Lock()
        self.stderr_lines = []

        launcher = os.path.join(HERE, "unity_mcp_launcher.js")
        node = _first_existing(NODE_CANDIDATES)
        env = os.environ.copy()
        env["UNITY_PROJECT_PATH"] = self.project
        if node:
            cmd = [node, launcher]
        else:
            codely = _first_existing(CODELY_CANDIDATES)
            if not codely:
                raise McpError("找不到 node 或 codely.exe（Tuanjie Cowork 的 CLI），无法启动 unity-mcp 服务。")
            env.setdefault("CODELY_TOKEN", "local-bridge-only")
            cmd = [codely, "serve", "unity-mcp", "--stdio", "--unity-project-path", self.project]

        flags = 0
        if os.name == "nt":
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=HERE,
            env=env,
            creationflags=flags,
        )
        self._reader = threading.Thread(target=self._read_stdout, daemon=True)
        self._reader.start()
        self._errreader = threading.Thread(target=self._read_stderr, daemon=True)
        self._errreader.start()

        info = self._request(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "unity_client.py", "version": "1.0.0"},
            },
            timeout=30,
        )
        self.server_info = info.get("serverInfo", {})
        self._notify("notifications/initialized")

    # ---------- 传输层 ----------
    def _read_stdout(self):
        for raw in self.proc.stdout:
            line = raw.decode("utf-8", "replace").strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except Exception:
                if self.debug:
                    sys.stderr.write("[stdout] " + line + "\n")
                continue
            if "id" in msg and msg["id"] in self._pending:
                ev, box = self._pending.pop(msg["id"])
                box["msg"] = msg
                ev.set()
            # server -> client 的请求（如 ping）一律回空结果，避免服务端等回复
            elif "id" in msg and "method" in msg:
                self._write({"jsonrpc": "2.0", "id": msg["id"], "result": {}})

    def _read_stderr(self):
        for raw in self.proc.stderr:
            line = raw.decode("utf-8", "replace").rstrip()
            if not line:
                continue
            self.stderr_lines.append(line)
            if len(self.stderr_lines) > 400:
                del self.stderr_lines[:200]
            if self.debug and not line.startswith(NOISE_PREFIXES):
                sys.stderr.write("[codely] " + line + "\n")

    def _write(self, obj):
        data = (json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8")
        self.proc.stdin.write(data)
        self.proc.stdin.flush()

    def _notify(self, method, params=None):
        self._write({"jsonrpc": "2.0", "method": method, "params": params or {}})

    def _request(self, method, params=None, timeout=None):
        with self._lock:
            self._next_id += 1
            rid = self._next_id
        ev = threading.Event()
        box = {}
        self._pending[rid] = (ev, box)
        try:
            self._write({"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}})
        except Exception as e:
            self._pending.pop(rid, None)
            raise McpError("写入 unity-mcp 服务失败: %s" % e)
        if not ev.wait(timeout or self.timeout):
            self._pending.pop(rid, None)
            raise McpError("等待 %s 响应超时（%ss）。stderr 末尾:\n  %s" % (method, timeout or self.timeout, "\n  ".join(self.stderr_lines[-8:])))
        msg = box.get("msg", {})
        if "error" in msg:
            err = msg["error"]
            raise McpError("%s 返回错误: %s" % (method, err.get("message") if isinstance(err, dict) else err))
        return msg.get("result", {})

    # ---------- 语义层 ----------
    def list_tools(self):
        return self._request("tools/list").get("tools", [])

    def call_tool(self, name, arguments=None, timeout=None):
        return self._request("tools/call", {"name": name, "arguments": arguments or {}}, timeout=timeout)

    def close(self):
        try:
            if self.proc.stdin:
                self.proc.stdin.close()
        except Exception:
            pass
        try:
            self.proc.wait(timeout=2)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass


# ---------- 输出辅助 ----------
def result_text(result):
    parts = []
    for item in result.get("content", []) or []:
        if isinstance(item, dict) and item.get("type") == "text":
            parts.append(item.get("text", ""))
        elif isinstance(item, dict) and item.get("type") == "image":
            parts.append("<image %s %d bytes>" % (item.get("mimeType", ""), len(item.get("data", "") or "")))
    return "\n".join(parts)


def parse_value(s):
    if s.startswith("@") and len(s) > 1:
        with open(s[1:], "r", encoding="utf-8") as f:
            return f.read()
    if s.startswith("{") or s.startswith("["):
        try:
            return json.loads(s)
        except Exception:
            return s
    low = s.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "none"):
        return None
    return s


def parse_args(tokens):
    """把 ['action=get_state'] / ['get_state'] / ['{...}'] 解析成 dict。"""
    if not tokens:
        return {}
    if len(tokens) == 1 and tokens[0].lstrip().startswith("{"):
        return json.loads(tokens[0])
    out = {}
    for tok in tokens:
        if "=" in tok:
            k, v = tok.split("=", 1)
            out[k.strip()] = parse_value(v)
        else:
            out["action"] = tok
    return out


def read_discovery(project):
    path = os.path.join(project, "Temp", ".com-unity-codely.json")
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def jget(d, *keys, default="-"):
    cur = d
    for k in keys:
        if isinstance(cur, dict) and k in cur:
            cur = cur[k]
        else:
            return default
    return cur


def cmd_status(sess, project, as_json, timeout):
    disc = read_discovery(project)
    tools = sess.list_tools()
    res = sess.call_tool("unity_editor", {"action": "get_state"}, timeout=timeout)
    text = result_text(res)
    if res.get("isError"):
        print("unity_editor get_state 失败: " + text)
        return 1
    data = json.loads(text)
    state = data.get("state", {})
    payload = {
        "project": project,
        "bridge": disc,
        "server": sess.server_info,
        "tool_count": len(tools),
        "editor": {
            "applicationPath": data.get("data", {}).get("applicationPath"),
            "playMode": jget(state, "editor", "playMode"),
            "isCompiling": jget(state, "editor", "isCompiling"),
            "isUpdating": jget(state, "editor", "isUpdating"),
            "activeScenePath": jget(state, "scene", "activeScenePath"),
            "sceneDirty": jget(state, "scene", "dirty"),
            "srp": jget(state, "project", "srp"),
            "consoleUnread": jget(state, "console", "unreadCount"),
            "lastErrors": jget(state, "console", "lastErrors", default=[]),
        },
    }
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0
    print("✓ 已连上团结编辑器（%s %s，%d 个工具）" % (
        sess.server_info.get("name", "unity-mcp-server"), sess.server_info.get("version", ""), len(tools)))
    print("  工程      : %s" % project)
    if disc:
        print("  Bridge    : localhost:%s  reloading=%s reason=%s" % (
            disc.get("unity_port"), disc.get("reloading"), disc.get("reason")))
        if disc.get("reloading"):
            print("  ⚠ 编辑器正在重载/编译，稍等片刻再调用工具")
    else:
        print("  Bridge    : 未找到 Temp\\.com-unity-codely.json（确认编辑器已打开该工程）")
    e = payload["editor"]
    print("  Tuanjie   : %s" % e["applicationPath"])
    print("  Play 模式 : %s | 编译中: %s | 刷新中: %s" % (e["playMode"], e["isCompiling"], e["isUpdating"]))
    print("  当前场景  : %s (dirty=%s)" % (e["activeScenePath"], e["sceneDirty"]))
    errors = e["lastErrors"] or []
    print("  控制台    : 未读 %s 条，错误 %d 条" % (e["consoleUnread"], len(errors)))
    return 0


def cmd_tools(sess, keyword, as_json):
    tools = sess.list_tools()
    if keyword:
        tools = [t for t in tools if keyword.lower() in (t.get("name", "") + " " + t.get("description", "")).lower()]
    if as_json:
        print(json.dumps(tools, ensure_ascii=False, indent=2))
        return 0
    print("共 %d 个工具" % len(tools))
    for t in tools:
        desc = (t.get("description") or "").strip().replace("\n", " ")
        if not keyword:
            print("- %-20s %s" % (t.get("name"), desc[:110] + ("…" if len(desc) > 110 else "")))
            continue
        print("=" * 12, t.get("name"))
        print(desc)
        sch = t.get("inputSchema", {}) or {}
        props = sch.get("properties", {}) or {}
        req = sch.get("required", []) or []
        for k, v in props.items():
            extra = ""
            if "enum" in v:
                extra = "  [" + ", ".join(str(x) for x in v["enum"]) + "]"
            d = (v.get("description") or "").replace("\n", " ")[:160]
            mark = "*" if k in req else " "
            print("  %s %-22s (%s)%s  %s" % (mark, k, v.get("type", "?"), extra, d))
    return 0


def print_result(res, as_json):
    if as_json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(result_text(res))
    return 1 if res.get("isError") else 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="unity_client.py",
        description="团结引擎 (Tuanjie / Unity) MCP 命令行桥接",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--project", default=None, help="团结工程根目录")
    parser.add_argument("--timeout", type=int, default=180, help="单次工具调用超时秒数（默认 180）")
    parser.add_argument("--json", action="store_true", help="输出原始 JSON")
    parser.add_argument("--debug", action="store_true", help="显示 codely stderr 日志")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="连通性 + 编辑器状态")
    p_tools = sub.add_parser("tools", help="列出工具（带关键字展开参数）")
    p_tools.add_argument("keyword", nargs="?", default=None)
    p_call = sub.add_parser("call", help="调用任意工具：call <工具> key=value / action ...")
    p_call.add_argument("tool")
    p_call.add_argument("args", nargs=argparse.REMAINDER)
    p_console = sub.add_parser("console", help="控制台：console [get|clear] [参数...]")
    p_console.add_argument("args", nargs=argparse.REMAINDER)
    p_shot = sub.add_parser("shot", help="截图：shot [action] [参数...]（默认 capture_scene_view）")
    p_shot.add_argument("args", nargs=argparse.REMAINDER)
    p_script = sub.add_parser("script", help='执行 C# 脚本：script <file.cs> ["摘要"] [--runtime]')
    p_script.add_argument("file")
    p_script.add_argument("args", nargs=argparse.REMAINDER)

    ns = parser.parse_args(argv)
    project = ns.project or os.environ.get("UNITY_PROJECT_PATH") or DEFAULT_PROJECT

    sess = None
    try:
        sess = McpSession(project=project, timeout=ns.timeout, debug=ns.debug)

        if ns.cmd == "status":
            return cmd_status(sess, project, ns.json, ns.timeout)
        if ns.cmd == "tools":
            return cmd_tools(sess, ns.keyword, ns.json)
        if ns.cmd == "call":
            return print_result(sess.call_tool(ns.tool, parse_args(ns.args), timeout=ns.timeout), ns.json)
        if ns.cmd == "console":
            args = parse_args(ns.args)
            args.setdefault("action", "get")
            return print_result(sess.call_tool("unity_console", args, timeout=ns.timeout), ns.json)
        if ns.cmd == "shot":
            args = parse_args(ns.args)
            args.setdefault("action", "capture_scene_view")
            return print_result(sess.call_tool("unity_screenshot", args, timeout=ns.timeout), ns.json)
        if ns.cmd == "script":
            rest = list(ns.args)
            runtime = False
            if "--runtime" in rest:
                runtime = True
                rest.remove("--runtime")
            summary = rest[0] if rest else ("run editor script" if not runtime else "run runtime script")
            with open(ns.file, "r", encoding="utf-8") as f:
                code = f.read()
            tool = "exec_runtime_script" if runtime else "exec_editor_script"
            return print_result(sess.call_tool(tool, {"script": code, "summary": summary}, timeout=max(ns.timeout, 300)), ns.json)
        return 2
    except McpError as e:
        print("✗ " + str(e), file=sys.stderr)
        if "超时" in str(e) or "错误" in str(e):
            print("提示：确认团结编辑器已打开工程 %s，且没有卡在弹窗/编译中（可看 %s\\Temp\\.com-unity-codely.json 的 reloading/reason 字段）。" % (project, project), file=sys.stderr)
        return 1
    finally:
        if sess:
            sess.close()


if __name__ == "__main__":
    sys.exit(main())