using UnityEngine;

namespace Mute
{
    /// <summary>
    /// 电视 MUTE 铭牌：不再是贴图 Quad，加载 Blender 导出的 3D 模型（底板 + 凸起的像素方块字）。
    /// 源文件：Blender/MUTE铭牌.blend；导出：Assets/Resources/Models/MUTE铭牌.fbx。
    /// </summary>
    public static class MutePlaque3D
    {
        public static GameObject Create(Transform tvT)
        {
            var oldPlaque = tvT.Find("铭牌");
            if (oldPlaque != null)
            {
                var oldR = oldPlaque.GetComponent<Renderer>();
                if (oldR != null) oldR.enabled = false; // 旧的贴图 Quad 停用，保留节点作位置/命中参考
            }
            var prefab = Resources.Load<GameObject>("Models/MUTE铭牌");
            if (prefab == null) { Debug.LogWarning("[启动页] 缺少 Models/MUTE铭牌.fbx"); return null; }

            var go = Object.Instantiate(prefab);
            go.name = "3D铭牌";
            var t = go.transform;
            t.SetParent(tvT, false);
            // FBX 导入后模型正面朝 +Z：绕 Y 转 180° 朝向相机(-Z)，字序仍从左到右
            t.localRotation = Quaternion.Euler(0f, 180f, 0f);
            t.localScale = Vector3.one;
            // 贴在机身前面板 (-0.41) 上：底板厚 0.03，字块再凸出约 0.014
            Vector3 worldCenter = oldPlaque != null ? oldPlaque.position : new Vector3(-1.01f, 0.41f, -0.43f);
            worldCenter.z = -0.426f;
            t.localPosition = tvT.InverseTransformPoint(worldCenter);

            // 用场景同款标准材质覆盖 FBX 自带材质：深墨描边 + 奶白底板 + 玫粉字（和旋帽 / 旋钮指示条 / 屏幕框同色）
            var cream = PowerButton3D.MakeMat(new Color(1.00f, 0.96f, 0.91f));
            var rose = PowerButton3D.MakeMat(new Color(0.76f, 0.26f, 0.49f));
            var ink = PowerButton3D.MakeMat(new Color(0.23f, 0.20f, 0.27f));
            foreach (var r in go.GetComponentsInChildren<Renderer>())
            {
                string nm = (r.name + "|" + (r.sharedMaterial != null ? r.sharedMaterial.name : "")).ToLowerInvariant();
                bool isText = r.name.Contains("字") || nm.Contains("mute");
                bool isFrame = r.name.Contains("边框") || nm.Contains("边框");
                r.sharedMaterial = isText ? rose : (isFrame ? ink : cream);
            }
            return go;
        }
    }
}