using UnityEngine;

namespace Mute
{
    /// <summary>
    /// 3D 电视电源按钮：和机身、旋钮同一套积木块风格（标准材质 + 场景灯光，不是 UI 贴图）。
    /// 结构：深墨底座 → 玫粉按钮面 → 奶白方块电源符号；待机时按钮面和符号变灰紫，切换时有轻微按压回弹。
    /// </summary>
    public class PowerButton3D : MonoBehaviour
    {
        static readonly Color BezelCol = new Color(0.36f, 0.31f, 0.39f);
        static readonly Color FaceOn = new Color(0.95f, 0.66f, 0.77f), FaceOff = new Color(0.50f, 0.45f, 0.58f);
        static readonly Color SymOn = new Color(1.00f, 0.96f, 0.91f), SymOff = new Color(0.68f, 0.64f, 0.74f);

        public bool isOn = true;
        Material faceMat, symMat;
        bool inited, lastOn;
        float press = 0f;

        public static PowerButton3D Create(Transform tvT)
        {
            // tvT 的世界位置是 (0, 0.03, 0)；按钮中心放在世界 (1.21, 0.80)，正对机身前面板 (-0.455)
            var go = new GameObject("3D电源按钮");
            go.transform.SetParent(tvT, false);
            go.transform.localPosition = new Vector3(1.21f, 0.77f, -0.445f);
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = Vector3.one;
            var b = go.AddComponent<PowerButton3D>();
            b.Build(go.transform);
            return b;
        }

        public static Material MakeMat(Color c)
        {
            var sh = Shader.Find("Standard");
            var m = new Material(sh);
            m.SetColor("_Color", c);
            m.SetFloat("_Glossiness", 0.02f);
            m.SetFloat("_Metallic", 0f);
            m.SetFloat("_SpecularHighlights", 1f);
            return m;
        }

        static Transform Box(Transform parent, string name, Vector3 pos, Vector3 scale, Material mat)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            var col = go.GetComponent<Collider>(); if (col != null) Destroy(col);
            go.name = name;
            var t = go.transform; t.SetParent(parent, false);
            t.localPosition = pos; t.localRotation = Quaternion.identity; t.localScale = scale;
            var r = go.GetComponent<MeshRenderer>(); if (r != null) r.sharedMaterial = mat;
            return t;
        }

        void Build(Transform root)
        {
            var bezelMat = MakeMat(BezelCol);
            faceMat = MakeMat(FaceOn);
            symMat = MakeMat(SymOn);

            // 底座（深墨紫，嵌进旋钮面板）
            Box(root, "底座", new Vector3(0f, 0f, 0f), new Vector3(0.46f, 0.42f, 0.07f), bezelMat);
            // 按钮面（玫粉，凸出底座 0.022）
            Box(root, "按钮面", new Vector3(0f, 0f, -0.022f), new Vector3(0.36f, 0.32f, 0.07f), faceMat);

            // 方块电源符号：开口方环（左竖 + 右竖 + 下横）+ 顶部中间竖条
            var sym = new GameObject("符号").transform;
            sym.SetParent(root, false);
            sym.localPosition = new Vector3(0f, 0f, -0.040f);
            sym.localRotation = Quaternion.identity; sym.localScale = Vector3.one;
            Box(sym, "环_左", new Vector3(-0.084f, -0.002f, 0f), new Vector3(0.042f, 0.170f, 0.05f), symMat);
            Box(sym, "环_右", new Vector3(0.084f, -0.002f, 0f), new Vector3(0.042f, 0.170f, 0.05f), symMat);
            Box(sym, "环_下", new Vector3(0f, -0.066f, 0f), new Vector3(0.210f, 0.042f, 0.05f), symMat);
            Box(sym, "竖条", new Vector3(0f, 0.058f, 0f), new Vector3(0.042f, 0.115f, 0.05f), symMat);

            ApplyState(true);
            inited = true;
        }

        void ApplyState(bool on)
        {
            lastOn = on;
            Color f = on ? FaceOn : FaceOff;
            Color s = on ? SymOn : SymOff;
            if (faceMat != null) faceMat.SetColor("_Color", f);
            if (symMat != null) symMat.SetColor("_Color", s);
        }

        void Update()
        {
            if (!inited) return;
            if (isOn != lastOn) { ApplyState(isOn); press = 1f; }
            float dt = Time.deltaTime;
            if (press > 0f)
            {
                press = Mathf.Max(0f, press - dt / 0.24f);
                float s = 1f + 0.07f * Mathf.Sin(press * Mathf.PI);
                transform.localScale = new Vector3(s, s, 1f);
            }
        }
    }
}