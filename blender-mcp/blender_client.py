#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Blender MCP 客户端（本机 9876 端口）

对应 Blender 端插件 "MCP for Blender"（addon.py）的 socket 协议：
TCP 9876，发送纯 JSON 命令，接收纯 JSON 响应。

用法示例：
  python blender_client.py ping
  python blender_client.py scene
  python blender_client.py code --code "import bpy; print(len(bpy.data.objects))"
  python blender_client.py code --file my_script.py
  python blender_client.py shot --out C:\Users\14853\Documents\Mute\blender-mcp\view.png
  python blender_client.py raw --cmd get_object_info --params "{\"name\":\"Cube\"}"
"""
import argparse
import json
import os
import socket
import sys

HOST = os.environ.get("BLENDER_MCP_HOST", "127.0.0.1")
PORT = int(os.environ.get("BLENDER_MCP_PORT", "9876"))


class BlenderError(RuntimeError):
    pass


def send_command(cmd_type, params=None, timeout=120.0):
    payload = json.dumps({"type": cmd_type, "params": params or {}}).encode("utf-8")
    try:
        sock = socket.create_connection((HOST, PORT), timeout=5.0)
    except OSError as exc:
        raise BlenderError(
            f"连不上 Blender MCP 服务 {HOST}:{PORT}（{exc}）。\n"
            "请先启动 Blender，并在 3D 视图侧边栏 MCP for Blender 面板里开启服务。"
        ) from exc

    with sock:
        sock.settimeout(timeout)
        sock.sendall(payload)
        buf = b""
        while True:
            try:
                chunk = sock.recv(65536)
            except socket.timeout:
                raise BlenderError(f"等待 Blender 响应超时（{timeout}s），命令可能仍在执行。")
            if not chunk:
                break
            buf += chunk
            try:
                return json.loads(buf.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
    raise BlenderError("Blender 关闭了连接，没有返回完整结果。")


def unwrap(resp):
    """把 {status, result} 统一成可读结构。"""
    if not isinstance(resp, dict):
        return resp
    status = resp.get("status")
    if status == "error":
        raise BlenderError(resp.get("message") or resp.get("error") or json.dumps(resp, ensure_ascii=False))
    if "result" in resp:
        return resp["result"]
    return resp


def main():
    ap = argparse.ArgumentParser(description="Blender MCP 客户端")
    ap.add_argument("action", choices=["ping", "scene", "code", "shot", "raw"])
    ap.add_argument("--code", help="要执行的 Python 代码")
    ap.add_argument("--file", help="要执行的 Python 脚本路径")
    ap.add_argument("--cmd", help="raw 模式的命令类型")
    ap.add_argument("--params", default="{}", help="raw 模式的参数字典(JSON)")
    ap.add_argument("--out", default=None, help="shot 模式的截图保存路径")
    ap.add_argument("--timeout", type=float, default=120.0)
    ap.add_argument("--json", action="store_true", help="输出原始完整 JSON")
    args = ap.parse_args()

    if args.action == "ping":
        resp = send_command("ping", timeout=15)
    elif args.action == "scene":
        resp = send_command("get_scene_info", timeout=args.timeout)
    elif args.action == "shot":
        params = {}
        if args.out:
            params["filepath"] = os.path.abspath(args.out)
        resp = send_command("get_viewport_screenshot", params, timeout=args.timeout)
    elif args.action == "raw":
        if not args.cmd:
            ap.error("raw 模式需要 --cmd")
        resp = send_command(args.cmd, json.loads(args.params), timeout=args.timeout)
    else:  # code
        if args.file:
            with open(args.file, "r", encoding="utf-8") as fh:
                code = fh.read()
        elif args.code:
            code = args.code
        elif not sys.stdin.isatty():
            code = sys.stdin.read()
        else:
            ap.error("code 模式需要 --code 或 --file")
        resp = send_command("execute_code", {"code": code}, timeout=args.timeout)

    if args.json:
        print(json.dumps(resp, ensure_ascii=False, indent=2))
        return

    try:
        data = unwrap(resp)
    except BlenderError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)

    if isinstance(data, dict) and "result" in data and len(data) <= 3:
        data = data["result"]
    if isinstance(data, (dict, list)):
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(data)


if __name__ == "__main__":
    try:
        main()
    except BlenderError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
