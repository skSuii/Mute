using UnityEngine;

namespace Mute
{
    /// <summary>
    /// 书桌台灯（积木块风格）：底座 + 灯杆 + 玫粉灯罩 + 发光灯泡 + 可拉动的拉绳。
    /// 点拉绳（或灯罩）切换开关：灯泡自发光 + 一盏暖色点光源照亮桌面；拉绳会跟着上下弹一下。
    /// </summary>
    public class Lamp3D : MonoBehaviour
    {
        public bool isOn = false;

        Light lampLight;
        Material bulbMat;
        Transform cordT;
        Vector3 cordBase;
        float pullT = 1f;
        float glowK = 0f;

        static readonly Color Ink = new Color(0.23f, 0.20f, 0.27f);
        static readonly Color Cream = new Color(1.00f, 0.96f, 0.91f);
        static readonly Color Rose = new Color(0.76f, 0.26f, 0.49f);
        static readonly Color RoseLight = new Color(0.95f, 0.66f, 0.77f);
        static readonly Color BulbOn = new Color(1.00f, 0.88f, 0.58f), BulbOff = new Color(0.82f, 0.78f, 0.72f);
        static readonly Color EmitOn = new Color(1.00f, 0.72f, 0.34f) * 1.6f;

        public static Lamp3D Create(Transform sceneT)
        {
            var go = new GameObject("台灯");
            go.transform.SetParent(sceneT, false);
            go.transform.localPosition = new Vector3(3.22f, 0.0f, 0.30f);
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = Vector3.one;
            var l = go.AddComponent<Lamp3D>();
            l.Build(go.transform);
            return l;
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
            QualitySettings.pixelLightCount = Mathf.Max(QualitySettings.pixelLightCount, 8);

            var inkMat = PowerButton3D.MakeMat(Ink);
            var creamMat = PowerButton3D.MakeMat(Cream);
            var roseMat = PowerButton3D.MakeMat(Rose);
            var roseLightMat = PowerButton3D.MakeMat(RoseLight);
            bulbMat = PowerButton3D.MakeMat(BulbOff);
            bulbMat.EnableKeyword("_EMISSION");
            bulbMat.SetColor("_EmissionColor", Color.black);

            // 底座
            Box(root, "底座", new Vector3(0f, 0.038f, 0.02f), new Vector3(0.46f, 0.075f, 0.34f), inkMat);
            Box(root, "底座面", new Vector3(0f, 0.086f, 0.02f), new Vector3(0.34f, 0.022f, 0.24f), roseMat);
            // 灯杆 + 关节
            Box(root, "灯杆", new Vector3(0f, 0.47f, 0.10f), new Vector3(0.06f, 0.76f, 0.06f), inkMat);
            Box(root, "关节", new Vector3(0f, 0.87f, 0.10f), new Vector3(0.11f, 0.11f, 0.11f), roseMat);
            // 灯罩 + 奶白下沿
            Box(root, "灯罩", new Vector3(0f, 1.04f, -0.04f), new Vector3(0.52f, 0.26f, 0.38f), roseMat);
            Box(root, "灯罩沿", new Vector3(0f, 0.905f, -0.04f), new Vector3(0.56f, 0.055f, 0.42f), creamMat);
            // 灯泡（发光体）
            Box(root, "灯泡", new Vector3(0f, 0.845f, -0.04f), new Vector3(0.20f, 0.10f, 0.20f), bulbMat);

            // 拉绳组（挂在灯罩右前方）
            var cordGo = new GameObject("拉绳组");
            cordT = cordGo.transform;
            cordT.SetParent(root, false);
            cordBase = new Vector3(0.17f, 0.878f, -0.255f);
            cordT.localPosition = cordBase; cordT.localRotation = Quaternion.identity; cordT.localScale = Vector3.one;
            Box(cordT, "拉绳", new Vector3(0f, -0.18f, 0f), new Vector3(0.022f, 0.36f, 0.022f), inkMat);
            Box(cordT, "拉绳珠", new Vector3(0f, -0.41f, 0f), new Vector3(0.08f, 0.10f, 0.08f), roseLightMat);

            // 暖色点光源
            var lg = new GameObject("台灯光");
            lg.transform.SetParent(root, false);
            lg.transform.localPosition = new Vector3(0f, 0.80f, -0.10f);
            lampLight = lg.AddComponent<Light>();
            lampLight.type = LightType.Point;
            lampLight.color = new Color(1f, 0.78f, 0.52f);
            lampLight.range = 5.2f;
            lampLight.intensity = 0f;
            lampLight.shadows = LightShadows.None;
            lampLight.renderMode = LightRenderMode.ForcePixel;

            ApplyNow();
        }

        public void Pull()
        {
            isOn = !isOn;
            pullT = 0f;
        }

        public void SetOn(bool on)
        {
            isOn = on;
            pullT = 1f;
            ApplyNow();
        }

        void ApplyNow()
        {
            glowK = isOn ? 1f : 0f;
            if (lampLight != null) lampLight.intensity = isOn ? 1.25f : 0f;
            ApplyBulb();
        }

        void ApplyBulb()
        {
            if (bulbMat == null) return;
            bulbMat.SetColor("_Color", Color.Lerp(BulbOff, BulbOn, glowK));
            bulbMat.SetColor("_EmissionColor", EmitOn * glowK);
        }

        void Update()
        {
            float dt = Time.deltaTime;
            // 拉绳回弹
            if (pullT < 1f)
            {
                pullT = Mathf.Min(1f, pullT + dt / 0.36f);
                float off = -0.075f * Mathf.Sin(pullT * Mathf.PI);
                if (cordT != null) cordT.localPosition = cordBase + new Vector3(0f, off, 0f);
            }
            // 灯光与灯泡亮度平滑过渡
            float target = isOn ? 1f : 0f;
            if (!Mathf.Approximately(glowK, target))
            {
                glowK = Mathf.MoveTowards(glowK, target, dt * 4.5f);
                if (lampLight != null) lampLight.intensity = 1.25f * glowK;
                ApplyBulb();
            }
        }
    }
}