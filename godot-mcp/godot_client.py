#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""godot-mcp 客户端桥接脚本（纯标准库，Windows 本地）。

用途：在命令行里调用已经运行中的 Godot 编辑器（需打开 Mute 项目并启用 godot_mcp 插件）。
它会在后台拉起已全局安装的 @satelliteoflove/godot-mcp MCP 服务端（stdio），
完成 MCP 握手后转发一次工具调用，用完即关。

常用：
    python godot_client.py status
    python godot_client.py tools            # 列出全部工具
    python godot_client.py tools scene      # 按关键字过滤工具
    python godot_client.py call godot_editor_read action=get_state
    python godot_client.py call godot_project action=get_info
    python godot_client.py call godot_scene '{"action":"open","path":"res://场景/xxx.scn"}'
    python godot_client.py shot --editor                # 编辑器视口截图 -> godot-mcp/shots/
    python godot_client.py shot --game --out a.png      # 运行中的游戏画面截图
"""

import argparse
import base64
import json
import os
import queue
import shutil
import socket
import subprocess
import sys
import threading
import time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(HERE)
SHOTS_DIR = os.path.join(HERE, "shots")

GODOT_HOST = os.environ.get("GODOT_HOST", "127.0.0.1")
GODOT_PORT = int(os.environ.get("GODOT_PORT", "6550"))
CLIENT_NAME = "doubao-godot-client"
CLIENT_VERSION = "1.0.0"
PROTOCOL_VERSION = "2025-06-18"
CONNECT_WAIT_SECONDS = float(os.environ.get("GODOT_MCP_WAIT", "20"))
RPC_TIMEOUT = 120.0


class GodotNotRunning(RuntimeError):
    pass


def _utf8_stdout():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def find_node():
    cands = [os.environ.get("GODOT_MCP_NODE"), r"C:\Program Files\nodejs\node.exe", shutil.which("node")]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    raise RuntimeError("找不到 node.exe，请设置环境变量 GODOT_MCP_NODE")


def find_server_cli():
    cands = [
        os.environ.get("GODOT_MCP_CLI"),
        os.path.join(os.environ.get("APPDATA", ""), "npm", "node_modules",
                     "@satelliteoflove", "godot-mcp", "dist", "cli.js"),
        os.path.join(os.environ.get("APPDATA", ""), "npm", "node_modules",
                     "@satelliteoflove", "godot-mcp", "dist", "index.js"),
    ]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    raise RuntimeError(
        "找不到 godot-mcp 服务端（dist/cli.js）。先执行：npm install -g @satelliteoflove/godot-mcp"
    )


def port_is_listening(host, port, timeout=0.4):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


class McpSession:
    """极简 MCP stdio 客户端（换行分隔 JSON-RPC）。"""

    def __init__(self):
        self.node = find_node()
        self.cli = find_server_cli()
        env = dict(os.environ)
        env.setdefault("GODOT_HOST", GODOT_HOST)
        env.setdefault("GODOT_PORT", str(GODOT_PORT))
        self.proc = subprocess.Popen(
            [self.node, self.cli],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=PROJECT_DIR,
            env=env,
        )
        self._q = queue.Queue()
        self._err = []
        self._id = 0
        threading.Thread(target=self._pump, args=(self.proc.stdout, True), daemon=True).start()
        threading.Thread(target=self._pump, args=(self.proc.stderr, False), daemon=True).start()
        self.server_info = {}
        self._initialize()

    def _pump(self, stream, is_out):
        for raw in iter(stream.readline, b""):
            text = raw.decode("utf-8", "replace").rstrip("\r\n")
            if not text:
                continue
            if is_out:
                self._q.put(text)
            else:
                self._err.append(text)

    def _send(self, obj):
        data = (json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8")
        self.proc.stdin.write(data)
        self.proc.stdin.flush()

    def _read_message(self, timeout):
        deadline = time.time() + timeout
        while True:
            remain = deadline - time.time()
            if remain <= 0:
                raise TimeoutError("等待 godot-mcp 响应超时")
            try:
                line = self._q.get(timeout=remain)
            except queue.Empty:
                raise TimeoutError("等待 godot-mcp 响应超时")
            try:
                msg = json.loads(line)
            except Exception:
                continue
            if isinstance(msg, dict) and "id" in msg and ("result" in msg or "error" in msg):
                return msg

    def rpc(self, method, params=None, timeout=RPC_TIMEOUT, notify=False):
        if notify:
            self._send({"jsonrpc": "2.0", "method": method, "params": params or {}})
            return None
        self._id += 1
        req_id = self._id
        self._send({"jsonrpc": "2.0", "id": req_id, "method": method, "params": params or {}})
        deadline = time.time() + timeout
        while True:
            msg = self._read_message(max(0.1, deadline - time.time()))
            if msg.get("id") == req_id:
                if "error" in msg:
                    err = msg["error"]
                    raise RuntimeError("MCP error %s: %s" % (err.get("code"), err.get("message")))
                return msg.get("result", {})

    def _initialize(self):
        res = self.rpc("initialize", {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": CLIENT_NAME, "version": CLIENT_VERSION},
        }, timeout=30)
        self.server_info = res.get("serverInfo", {})
        self.rpc("notifications/initialized", {}, notify=True)

    def list_tools(self):
        return self.rpc("tools/list", {}).get("tools", [])

    def call_tool(self, name, arguments, wait_connected=CONNECT_WAIT_SECONDS):
        """调用工具。服务端启动后是在后台连接 Godot 的，头一两秒可能还没连上，
        这里对“尚未连上/被别的客户端占着”的情况自动重试。"""
        deadline = time.time() + wait_connected
        last_text = ""
        while True:
            res = self.rpc("tools/call", {"name": name, "arguments": arguments})
            if not res.get("isError"):
                return res
            text = "\n".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
            last_text = text
            retriable = ("Never successfully connected" in text
                         or "Not connected to Godot" in text
                         or "already connected" in text
                         or "Another client" in text
                         or "rejected" in text.lower())
            if not retriable:
                raise RuntimeError(text)
            if not port_is_listening(GODOT_HOST, GODOT_PORT):
                raise GodotNotRunning(
                    "连不上 Godot：%s:%d 没有在监听。\n"
                    "请先在 Godot 编辑器里打开 Mute 项目（插件 godot_mcp 已启用，打开即自动监听）。"
                    % (GODOT_HOST, GODOT_PORT)
                )
            if time.time() >= deadline:
                hint = ""
                if "already connected" in last_text or "Another client" in last_text or "rejected" in last_text.lower():
                    hint = ("\n提示：一个 Godot 编辑器同一时间只服务一个 MCP 客户端。现在桥被别的客户端占着——"
                            "常见是 opencode 后台服务（opencode.exe serve --service，它会常驻连上 godot-mcp）"
                            "或豆包里的自定义连接器。关掉占用方（或稍等它断开）再试。")
                raise RuntimeError("等待连接 Godot 超时：\n" + last_text + hint)
            time.sleep(0.5)

    def close(self):
        try:
            if self.proc.stdin:
                self.proc.stdin.close()
        except Exception:
            pass
        try:
            self.proc.wait(timeout=3)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass


# ----------------------------------------------------------------------------
# 输出辅助
# ----------------------------------------------------------------------------

def _save_image(c):
    os.makedirs(SHOTS_DIR, exist_ok=True)
    ext = ".png" if "png" in (c.get("mimeType") or "").lower() else ".jpg"
    path = os.path.join(SHOTS_DIR, "shot_%s%s" % (datetime.now().strftime("%Y%m%d_%H%M%S"), ext))
    with open(path, "wb") as f:
        f.write(base64.b64decode(c["data"]))
    return path


def print_result(res):
    content = res.get("content", [])
    structured = res.get("structuredContent")
    texts = []
    for c in content:
        if c.get("type") == "text":
            texts.append(c.get("text", ""))
        elif c.get("type") == "image":
            path = _save_image(c)
            print("[image] 已保存: %s (%d bytes)" % (path, os.path.getsize(path)))
    for t in texts:
        print(t)
    if not texts and structured is not None:
        print(json.dumps(structured, ensure_ascii=False, indent=2))


def parse_arguments(tokens):
    """支持两种写法：
      1) 整段 JSON： '{"action":"get_state"}'
      2) key=value 简写： action=get_state viewport=2d limit=5
         以及位置参数作为 action： open
    """
    if not tokens:
        return {}
    joined = " ".join(tokens).strip()
    if joined.startswith("{"):
        return json.loads(joined)
    args = {}
    for t in tokens:
        if "=" in t:
            k, v = t.split("=", 1)
            try:
                v = json.loads(v)
            except Exception:
                pass
            args[k] = v
        else:
            args.setdefault("action", t)
    return args


# ----------------------------------------------------------------------------
# 子命令
# ----------------------------------------------------------------------------

def cmd_status(args):
    if not port_is_listening(GODOT_HOST, GODOT_PORT):
        print("✗ Godot 编辑器没有在监听 %s:%d（没打开，或 Mute 项目没打开）。" % (GODOT_HOST, GODOT_PORT))
        print("  → 在 Godot 里打开 C:\\Users\\14853\\Documents\\Mute 即可。")
        return 2
    s = McpSession()
    try:
        print("godot-mcp 服务端: %s %s" % (s.server_info.get("name", "godot-mcp"), s.server_info.get("version", "?")))
        info = s.call_tool("godot_project", {"action": "get_info"})
        state = s.call_tool("godot_editor_read", {"action": "get_state"})
        tools = s.list_tools()
        print("✓ 已连上 Godot 编辑器，可用工具 %d 个" % len(tools))
        for res in (info, state):
            for c in res.get("content", []):
                if c.get("type") == "text":
                    try:
                        d = json.loads(c["text"])
                        print(json.dumps(d, ensure_ascii=False, indent=2))
                    except Exception:
                        print(c["text"])
        return 0
    finally:
        s.close()


def cmd_tools(args):
    s = McpSession()
    try:
        tools = s.list_tools()
        kw = (args.keyword or "").lower()
        n = 0
        for t in tools:
            blob = (t.get("name", "") + " " + t.get("description", "")).lower()
            if kw and kw not in blob:
                continue
            n += 1
            desc = (t.get("description") or "").strip().splitlines()[0]
            print("- %s: %s" % (t.get("name"), desc[:160]))
            props = (t.get("inputSchema") or {}).get("properties", {})
            enums = ["%s: %s" % (k, ",".join(map(str, v["enum"]))) for k, v in props.items()
                     if isinstance(v, dict) and v.get("enum")]
            for e in enums:
                print("    " + e[:400])
        print("(%d/%d 个工具)" % (n, len(tools)))
        return 0
    finally:
        s.close()


def cmd_call(args):
    arguments = parse_arguments(args.arguments)
    s = McpSession()
    try:
        res = s.call_tool(args.tool, arguments)
        print_result(res)
        return 0
    finally:
        s.close()


def cmd_shot(args):
    action = "screenshot_game" if args.game else "screenshot_editor"
    arguments = {"action": action}
    if args.viewport:
        arguments["viewport"] = args.viewport
    s = McpSession()
    try:
        res = s.call_tool(args.tool_name or "godot_editor_read", arguments)
        saved = None
        for c in res.get("content", []):
            if c.get("type") == "image":
                os.makedirs(SHOTS_DIR, exist_ok=True)
                out = args.out or os.path.join(
                    SHOTS_DIR, "%s_%s.png" % ("game" if args.game else "editor",
                                              datetime.now().strftime("%Y%m%d_%H%M%S")))
                with open(out, "wb") as f:
                    f.write(base64.b64decode(c["data"]))
                saved = os.path.abspath(out)
                print("已保存截图: %s (%d bytes)" % (saved, os.path.getsize(out)))
            elif c.get("type") == "text":
                print(c.get("text", ""))
        return 0 if saved else 1
    finally:
        s.close()


def main():
    _utf8_stdout()
    p = argparse.ArgumentParser(description="godot-mcp 命令行客户端（Godot 编辑器需已打开 Mute 项目）")
    sub = p.add_subparsers(dest="cmd")

    sub.add_parser("status", help="连通性 + 项目/编辑器状态").set_defaults(func=cmd_status)

    pt = sub.add_parser("tools", help="列出 godot-mcp 的工具（可按关键字过滤）")
    pt.add_argument("keyword", nargs="?", default="")
    pt.set_defaults(func=cmd_tools)

    pc = sub.add_parser("call", help="调用任意工具：call <工具名> <JSON 或 key=value...>")
    pc.add_argument("tool")
    pc.add_argument("arguments", nargs=argparse.REMAINDER)
    pc.set_defaults(func=cmd_call)

    ps = sub.add_parser("shot", help="截图（默认编辑器视口，--game 截运行中的游戏）")
    ps.add_argument("--game", action="store_true", help="截运行中的游戏画面 (screenshot_game)")
    ps.add_argument("--editor", action="store_true", help="截编辑器视口 (默认)")
    ps.add_argument("--viewport", choices=["2d", "3d"], default=None, help="编辑器截图视口")
    ps.add_argument("--out", default=None, help="输出 PNG 路径（默认存到 godot-mcp/shots/）")
    ps.add_argument("--tool-name", default=None, help=argparse.SUPPRESS)
    ps.set_defaults(func=cmd_shot)

    args = p.parse_args()
    if not getattr(args, "func", None):
        p.print_help()
        return 1
    try:
        return args.func(args)
    except GodotNotRunning as e:
        print("✗ " + str(e))
        return 2
    except Exception as e:
        print("✗ " + str(e))
        return 1


if __name__ == "__main__":
    sys.exit(main())