// unity-mcp 自检 / 示例：在团结编辑器 Edit Mode 里执行的一条最小 C# 脚本
// 用法：python unity_client.py script examples\hello_editor.cs "unity-mcp 自检"
UnityEngine.Debug.Log("[unity-mcp] hello from exec_editor_script, scene = "
    + UnityEngine.SceneManagement.SceneManager.GetActiveScene().path);