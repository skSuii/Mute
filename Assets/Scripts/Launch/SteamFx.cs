using System.Collections.Generic;
using UnityEngine;

namespace Mute
{
    /// <summary>马克杯蒸汽（对应 蒸汽.gd）：9 枚半透明像素小方块从杯口升起，可被点击 burst() 加速。</summary>
    public class SteamFx : MonoBehaviour
    {
        const int COUNT = 9;
        const float RISE = 0.62f, SPEED = 0.17f;
        class Puff { public Transform node; public MeshRenderer mr; public Material mat; public float f, sway, wob, ph, baseScale; }
        readonly List<Puff> puffs = new List<Puff>();
        float _t, _boost;
        System.Random rng = new System.Random(20261222);
        static Mesh cube;

        void Start()
        {
            if (cube == null)
            {
                var tmp = GameObject.CreatePrimitive(PrimitiveType.Cube);
                cube = tmp.GetComponent<MeshFilter>().sharedMesh;
                Destroy(tmp);
            }
            var sh = Shader.Find("Mute/Unlit");
            float R(float a, float b) => a + (float)rng.NextDouble() * (b - a);
            for (int i = 0; i < COUNT; i++)
            {
                var go = new GameObject("puff");
                go.transform.SetParent(transform, false);
                go.AddComponent<MeshFilter>().sharedMesh = cube;
                var mr = go.AddComponent<MeshRenderer>();
                mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                mr.receiveShadows = false;
                var mat = new Material(sh); mat.SetColor("_Color", new Color(1f, 0.98f, 0.95f, 0.5f));
                mr.material = mat;
                float s = R(0.045f, 0.085f);
                float f0 = (float)i / COUNT;
                puffs.Add(new Puff { node = go.transform, mr = mr, mat = mat, f = f0, sway = R(0.035f, 0.085f), wob = R(1.2f, 2.4f), ph = R(0f, Mathf.PI * 2f), baseScale = s });
            }
        }

        public void burst()
        {
            _boost = 1f;
            foreach (var p in puffs) p.f = (float)rng.NextDouble() * 0.32f;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            _t += dt;
            _boost = Mathf.MoveTowards(_boost, 0f, dt * 1.45f);
            float mul = 1f + _boost * 3.4f;
            foreach (var p in puffs)
            {
                p.f = Us.Fposmod(p.f + dt * SPEED * mul, 1f);
                float f = p.f;
                float x = Mathf.Sin(f * 5.2f + p.ph) * p.sway * (0.4f + f) * (1f + _boost * 0.55f);
                float z = Mathf.Cos(f * 3.1f + p.ph) * 0.05f;
                // Godot 的 (x,y,z) → Unity 用 (x, y, -z)，蒸汽对称，直接同位即可
                p.node.localPosition = new Vector3(x, f * RISE, z);
                // Godot: BoxMesh(size=base_scale) × scale sc → 实际边长 = base_scale * sc
                float edge = p.baseScale * (0.55f + 1.1f * f) * (1f + _boost * 0.65f);
                p.node.localScale = new Vector3(edge, edge, edge);
                float a = 0.52f * Mathf.Sin(Mathf.Clamp01(f) * Mathf.PI) * (0.55f + 0.45f * Mathf.Sin(_t * p.wob + p.ph)) * (1f + _boost * 0.85f);
                p.mat.SetColor("_Color", new Color(1f, 0.97f, 0.94f, Mathf.Clamp(a, 0f, 0.95f)));
            }
        }
    }
}