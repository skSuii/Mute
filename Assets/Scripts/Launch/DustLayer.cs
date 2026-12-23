using System.Collections.Generic;
using UnityEngine;

namespace Mute
{
    /// <summary>浮尘粒子层（对应 浮尘.gd）：26 枚缓缓上浮的像素小方块 + 轻微闪烁。</summary>
    public class DustLayer : PainterGraphic
    {
        static readonly Color[] COLORS = { Us.Hex("FFFFFF"), Us.Hex("F2A9C4"), Us.Hex("FBE3EC"), Us.Hex("EBCFDB"), Us.Hex("FFFFFF") };
        const int COUNT = 26;
        const float FIELD_W = 1280f, FIELD_H = 720f;
        struct Item { public float x, y, size, speed, sway, phase, speedPh, alpha; public Color color; }
        readonly List<Item> items = new List<Item>();
        float _t;

        void Start()
        {
            var rng = new System.Random(20261221);
            float R(float a, float b) => a + (float)rng.NextDouble() * (b - a);
            for (int i = 0; i < COUNT; i++)
            {
                items.Add(new Item
                {
                    x = R(0, FIELD_W), y = R(0, FIELD_H), size = rng.Next(4, 11), speed = R(7, 20), sway = R(6, 22),
                    phase = R(0, Mathf.PI * 2), speedPh = R(0.4f, 1.1f), alpha = R(0.35f, 0.85f), color = COLORS[rng.Next(0, COLORS.Length)]
                });
            }
        }

        void Update()
        {
            _t += Time.deltaTime;
            SetVerticesDirty();
        }

        protected override void Draw(GdCanvas c)
        {
            if (c.size.x < 2f) return;
            float sx = c.size.x / FIELD_W, sy = c.size.y / FIELD_H;
            c.SetTransform(Vector2.zero, 0f, new Vector2(sx, sy));
            foreach (var p in items)
            {
                float y = Us.Fposmod(p.y - _t * p.speed, FIELD_H + 32f) - 16f;
                float x = p.x + Mathf.Sin(_t * p.speedPh + p.phase) * p.sway;
                float a = p.alpha * (0.62f + 0.38f * Mathf.Sin(_t * 0.9f + p.phase));
                Color col = p.color; col.a = a;
                c.Rect(Mathf.Round(x), Mathf.Round(y), p.size, p.size, col);
            }
            c.ResetTransform();
        }
    }
}