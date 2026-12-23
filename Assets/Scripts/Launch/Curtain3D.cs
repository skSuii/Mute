using UnityEngine;

namespace Mute
{
    /// <summary>
    /// 3D 窗帘（积木块风格，和场景里原有的 帘_左 / 帘_右 同一种做法与配色）：
    /// 两片带褶皱的布帘，从两侧收拢状态（藏在侧边帘子后面）向中间展开，盖住整块玻璃。
    /// amount: 0 收拢 / 1 展开。
    /// </summary>
    public class Curtain3D : MonoBehaviour
    {
        const float GapL = -4.05f, GapR = -1.79f;        // 两侧原有收拢窗帘的内边缘：展开后覆盖这个区间
        const float PanelW = 1.13f, YC = 1.82f, H = 2.30f; // 每片宽度；纵向与原有帘子一致（0.67 ~ 2.97）
        const float ZRoot = 1.385f;                       // 前脸 1.365：在侧边帘子（前脸 1.355）之后、窗棂（前脸 1.41）之前
        const float OpenL = -4.25f, OpenR = -1.59f;      // 收拢时缩到侧边帘子后面

        Transform left, right;
        float _amount;
        public float amount
        {
            get => _amount;
            set
            {
                value = Mathf.Clamp01(value);
                if (Mathf.Abs(value - _amount) > 1e-5f) { _amount = value; Apply(); }
            }
        }

        public static Curtain3D Create(Transform sceneT, Transform winT)
        {
            var go = new GameObject("窗帘_可开合");
            go.transform.SetParent(sceneT, false);
            go.transform.localPosition = Vector3.zero;
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = Vector3.one;
            var c = go.AddComponent<Curtain3D>();
            c.Build(go.transform, winT);
            return c;
        }

        static Material CloneMat(Transform winT, string node, Color fallback)
        {
            var t = winT != null ? winT.Find(node) : null;
            var r = t != null ? t.GetComponent<Renderer>() : null;
            if (r != null && r.sharedMaterial != null) return new Material(r.sharedMaterial);
            var m = new Material(Shader.Find("Standard"));
            m.SetColor("_Color", fallback); m.SetFloat("_Glossiness", 0.02f); m.SetFloat("_Metallic", 0f);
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

        void Build(Transform root, Transform winT)
        {
            var lightMat = CloneMat(winT, "帘_左_亮", new Color(0.97f, 0.75f, 0.83f));
            var darkMat = CloneMat(winT, "帘_左_折1", new Color(0.91f, 0.58f, 0.71f));
            var topMat = CloneMat(winT, "帘_左_顶", new Color(0.89f, 0.50f, 0.66f));

            // 帘杆：接在两侧原有 帘_顶 之间（略内缩，避免与原有顶条共面）
            Box(root, "帘杆", new Vector3(-2.92f, 3.005f, 1.403f), new Vector3(2.22f, 0.09f, 0.094f), topMat);

            left = new GameObject("帘_开合_左").transform;
            left.SetParent(root, false); left.localRotation = Quaternion.identity;
            BuildPanel(left, 1f, lightMat, darkMat, topMat);

            right = new GameObject("帘_开合_右").transform;
            right.SetParent(root, false); right.localRotation = Quaternion.identity;
            BuildPanel(right, -1f, lightMat, darkMat, topMat);

            Apply();
        }

        void BuildPanel(Transform panel, float dir, Material lightMat, Material darkMat, Material topMat)
        {
            const int N = 6;
            float pw = PanelW / N;
            // 6 条竖向褶皱：亮/暗交替、前后错开 0.035（0.04 厚度相邻彼此重叠 0.005，不漏缝），靠场景自身灯光照出立体明暗
            for (int i = 0; i < N; i++)
            {
                bool front = (i % 2 == 0);
                Box(panel, "褶_" + (i + 1),
                    new Vector3(dir * (i + 0.5f) * pw, YC, front ? 0f : 0.035f),
                    new Vector3(pw + 0.008f, H, 0.04f),
                    front ? lightMat : darkMat);
            }
            // 底边压条（和侧边帘子的束带/顶条同色）
            Box(panel, "底边", new Vector3(dir * PanelW * 0.5f, YC - H * 0.5f + 0.055f, -0.005f), new Vector3(PanelW, 0.10f, 0.045f), topMat);
        }

        void Apply()
        {
            if (left == null || right == null) return;
            float a = Mathf.SmoothStep(0f, 1f, _amount);
            float sx = Mathf.Lerp(0.10f, 1f, a);
            left.localPosition = new Vector3(Mathf.Lerp(OpenL, GapL, a), 0f, ZRoot);
            left.localScale = new Vector3(sx, 1f, 1f);
            right.localPosition = new Vector3(Mathf.Lerp(OpenR, GapR, a), 0f, ZRoot);
            right.localScale = new Vector3(sx, 1f, 1f);
        }
    }
}