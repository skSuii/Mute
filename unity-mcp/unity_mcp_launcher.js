#!/usr/bin/env node
/*
 * 团结引擎 (Unity / Tuanjie) MCP stdio 启动器
 * ------------------------------------------------------------
 * 作用：把 Tuanjie Cowork 自带的 codely CLI 的 `serve unity-mcp` 包一层：
 *   1. 自动从 ~/.codely/cowork-settings.json 读取当前登录令牌塞进 CODELY_TOKEN
 *      （codely 用它做事件上报；没登录过也能用占位令牌，只是上报会 401 刷 stderr 日志）
 *   2. 补上 --unity-project-path（团结工程根目录）
 *   3. 其余参数原样透传，stdio 原样透传，stdin/stdout 不被污染
 *
 * 用法（MCP 客户端里通常直接把下面这条填进 command）：
 *   node unity_mcp_launcher.js
 * 可选环境变量：
 *   UNITY_PROJECT_PATH   团结工程根目录（默认 C:\Users\14853\Documents\Mute）
 *   UNITY_MCP_CODELY     codely.exe 路径（默认 Tuanjie Cowork 安装目录里那个）
 *   CODELY_TOKEN         已有令牌则优先使用，不读 cowork-settings.json
 */
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const os = require('os');

const CODELY =
  process.env.UNITY_MCP_CODELY ||
  path.join(process.env.LOCALAPPDATA || '', 'Programs', 'Tuanjie Cowork', 'cli', 'bin', 'win32-x64', 'codely.exe');
const PROJECT = process.env.UNITY_PROJECT_PATH || 'C:\\Users\\14853\\Documents\\Mute';

function resolveToken() {
  if (process.env.CODELY_TOKEN) return process.env.CODELY_TOKEN;
  try {
    const file = path.join(os.homedir(), '.codely', 'cowork-settings.json');
    const settings = JSON.parse(fs.readFileSync(file, 'utf8'));
    if (settings && typeof settings.ContinueAccessToken === 'string' && settings.ContinueAccessToken.length > 20) {
      return settings.ContinueAccessToken;
    }
  } catch (_) {
    /* ignore, fall through */
  }
  return 'local-bridge-only'; // 占位令牌：本地桥功能不受影响，仅事件上报 401
}

if (!fs.existsSync(CODELY)) {
  console.error('[unity-mcp] 找不到 codely.exe: ' + CODELY);
  process.exit(1);
}

const args = ['serve', 'unity-mcp', '--stdio', '--unity-project-path', PROJECT, ...process.argv.slice(2)];
const child = spawn(CODELY, args, {
  stdio: 'inherit',
  windowsHide: true,
  env: { ...process.env, CODELY_TOKEN: resolveToken() },
});
child.on('error', (err) => {
  console.error('[unity-mcp] 启动 codely 失败: ' + err.message);
  process.exit(1);
});
child.on('exit', (code, signal) => {
  process.exit(code === null ? (signal ? 1 : 0) : code);
});
for (const sig of ['SIGINT', 'SIGTERM']) {
  process.on(sig, () => {
    try { child.kill(); } catch (_) {}
  });
}