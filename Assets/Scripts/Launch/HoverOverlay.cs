using System.Collections.Generic;
using UnityEngine;

namespace Mute
{
    /// <summary>桌面互动浮层（对应 互动浮层.gd）：悬停角标 + 提示胶囊 + 点击浮字 callout + 粒子 burst + 长按进度环。</summary>
    public class HoverOverlay : PainterGraphic
    {
        static readonly Color C_INK = Us.Hex("26232D"), C_CREAM = Us.Hex("FFF6E8"), C_ROSE = Us.Hex("C2427E"), C_ROSE_SOFT = Us.Hex("F2A9C4"), C_YELLOW = Us.Hex("FFE08A");
        const float HOVER_FADE = 0.18f, CORNER_LEN = 18f, CORNER_THICK = 3f, CORNER_OFFSET = 7f;

        float _clock;
        readonly System.Random _rng = new System.Random(20261223);
        float R(float a, float b) => a + (float)_rng.NextDouble() * (b - a);
        int RI(int a, int b) => _rng.Next(a, b + 1);

        bool _hoverOn;
        float _hoverAlpha, _hoverPop;
        Rect2 _hoverRect;
        string _hoverLabel = "", _hoverSub = "";
        Color _hoverAccent = C_ROSE;
        bool _hoverSideRight;

        class Particle { public Vector2 pos, vel; public float age, life, size; public Color color; }
        class Callout { public Vector2 pos; public string text; public float age, life; public Color accent; }
        readonly List<Particle> _particles = new List<Particle>();
        readonly List<Callout> _callouts = new List<Callout>();

        bool _holdOn; Rect2 _holdRect; float _holdProgress;

        public void set_hover(Rect2 rect, string label, string sub, Color accent, bool sideRight = false)
        {
            bool changed = !_hoverOn || label != _hoverLabel || sub != _hoverSub || sideRight != _hoverSideRight;
            _hoverOn = true; _hoverRect = rect; _hoverLabel = label; _hoverSub = sub; _hoverAccent = accent; _hoverSideRight = sideRight;
            if (changed) _hoverPop = 1f;
            SetVerticesDirty();
        }
        public void clear_hover() { _hoverOn = false; SetVerticesDirty(); }
        public void callout(Vector2 pos, string text, Color? accent = null)
        {
            if (string.IsNullOrEmpty(text)) return;
            _callouts.Add(new Callout { pos = pos, text = text, age = 0f, life = 1.15f, accent = accent ?? C_ROSE });
            if (_callouts.Count > 8) _callouts.RemoveAt(0);
            SetVerticesDirty();
        }
        public void burst(Vector2 pos, Color accent, int amount = 10, float strength = 1f)
        {
            Color[] palette = { accent, Color.Lerp(accent, Color.white, 0.32f), C_CREAM, C_ROSE_SOFT, C_YELLOW };
            for (int i = 0; i < amount; i++)
            {
                float ang = R(-Mathf.PI * 0.94f, -Mathf.PI * 0.06f);
                float spd = R(75f, 225f) * strength;
                _particles.Add(new Particle
                {
                    pos = pos + new Vector2(R(-6f, 6f), R(-4f, 4f)), vel = new Vector2(Mathf.Cos(ang), Mathf.Sin(ang)) * spd,
                    age = 0f, life = R(0.42f, 0.74f), size = RI(5, 10), color = palette[RI(0, palette.Length - 1)]
                });
            }
            SetVerticesDirty();
        }
        public void clear_all()
        {
            _hoverOn = false; _hoverAlpha = 0f; _hoverPop = 0f; _hoverLabel = ""; _hoverSub = ""; _hoverSideRight = false; _hoverRect = default;
            _holdOn = false; _holdProgress = 0f; _particles.Clear(); _callouts.Clear(); SetVerticesDirty();
        }
        public void set_hold(Rect2 rect, float progress) { _holdOn = true; _holdRect = rect; _holdProgress = Mathf.Clamp01(progress); SetVerticesDirty(); }
        public void clear_hold() { if (!_holdOn) return; _holdOn = false; _holdProgress = 0f; SetVerticesDirty(); }
        public bool hover_visible() => _hoverAlpha > 0.01f && _hoverLabel != "";
        public int callout_count() => _callouts.Count;
        public int particle_count() => _particles.Count;

        void Update()
        {
            float dt = Time.deltaTime; _clock += dt;
            _hoverAlpha = Mathf.MoveTowards(_hoverAlpha, _hoverOn ? 1f : 0f, dt / HOVER_FADE);
            _hoverPop = Mathf.MoveTowards(_hoverPop, 0f, dt / 0.24f);
            bool active = _hoverAlpha > 0.005f || _hoverOn || _holdOn || _particles.Count > 0 || _callouts.Count > 0;
            for (int i = _particles.Count - 1; i >= 0; i--)
            {
                var p = _particles[i]; p.age += dt;
                if (p.age >= p.life) { _particles.RemoveAt(i); continue; }
                p.vel.y += 430f * dt; p.vel *= Mathf.Max(0f, 1f - 1.4f * dt);
                p.pos += p.vel * dt;
            }
            for (int i = _callouts.Count - 1; i >= 0; i--) { var c = _callouts[i]; c.age += dt; if (c.age >= c.life) _callouts.RemoveAt(i); }
            if (active) SetVerticesDirty();
        }

        protected override void Draw(GdCanvas c)
        {
            if (c.size.x < 2f) return;
            if (_hoverAlpha > 0.01f && _hoverRect.width > 1f) DrawHoverBrackets(c);
            if (_holdOn) DrawHold(c);
            DrawParticles(c);
            DrawCallouts(c);
            if (_hoverAlpha > 0.01f && _hoverRect.width > 1f && _hoverLabel != "" && _callouts.Count == 0) DrawTooltip(c);
        }

        static Rect2 Grow(Rect2 r, float g) { r.x -= g; r.y -= g; r.width += 2 * g; r.height += 2 * g; return r; }
        static Rect2 Intersect(Rect2 a, Rect2 b)
        {
            float x0 = Mathf.Max(a.xMin, b.xMin), y0 = Mathf.Max(a.yMin, b.yMin), x1 = Mathf.Min(a.xMax, b.xMax), y1 = Mathf.Min(a.yMax, b.yMax);
            return new Rect2(x0, y0, Mathf.Max(0, x1 - x0), Mathf.Max(0, y1 - y0));
        }
        static Rect2 R2(float x, float y, float w, float h) => new Rect2(Mathf.Round(x), Mathf.Round(y), Mathf.Round(w), Mathf.Round(h));
        static Color A(Color col, float a) { col.a = a; return col; }

        void DrawCorner(GdCanvas c, float x0, float y0, float x1, float y1, bool left, bool top, Color col, float alpha)
        {
            float len = CORNER_LEN + 4f * Us.EaseOutCubic(_hoverPop), t = CORNER_THICK;
            float hx = left ? x0 : x1 - len, hy = top ? y0 : y1 - t;
            c.Rect(hx, hy, len, t, A(col, alpha));
            float vx = left ? x0 : x1 - t, vy = top ? y0 : y1 - len;
            c.Rect(vx, vy, t, len, A(col, alpha));
        }

        void DrawHoverBrackets(GdCanvas c)
        {
            float pop = Us.EaseOutCubic(_hoverPop);
            float grow = CORNER_OFFSET + 5f * pop;
            var r = Grow(_hoverRect, grow);
            r = new Rect2(Mathf.Round(r.x), Mathf.Round(r.y), Mathf.Round(r.width), Mathf.Round(r.height));
            r = Intersect(r, new Rect2(6, 6, Mathf.Max(0, c.size.x - 12), Mathf.Max(0, c.size.y - 12)));
            if (r.width < 2f || r.height < 2f) return;
            float x0 = r.xMin, y0 = r.yMin, x1 = r.xMax, y1 = r.yMax;
            float a = Mathf.Clamp01(_hoverAlpha);
            Vector2[] offs = { new Vector2(3, 3), Vector2.zero };
            foreach (var off in offs)
            {
                bool shadow = off != Vector2.zero;
                Color col = shadow ? _hoverAccent : C_INK; float ca = shadow ? 0.92f * a : a;
                DrawCorner(c, x0 + off.x, y0 + off.y, x1 + off.x, y1 + off.y, true, true, col, ca);
                DrawCorner(c, x0 + off.x, y0 + off.y, x1 + off.x, y1 + off.y, false, true, col, ca);
                DrawCorner(c, x0 + off.x, y0 + off.y, x1 + off.x, y1 + off.y, true, false, col, ca);
                DrawCorner(c, x0 + off.x, y0 + off.y, x1 + off.x, y1 + off.y, false, false, col, ca);
            }
            float pulse = 0.65f + 0.35f * Mathf.Sin(_clock * 5.5f);
            Vector2[] mids = { new Vector2((x0 + x1) * 0.5f, y0), new Vector2((x0 + x1) * 0.5f, y1), new Vector2(x0, (y0 + y1) * 0.5f), new Vector2(x1, (y0 + y1) * 0.5f) };
            foreach (var m in mids)
            {
                float mx = Mathf.Round(m.x), my = Mathf.Round(m.y);
                c.Rect(mx - 4f, my - 4f, 8f, 8f, A(_hoverAccent, 0.95f * a * pulse));
                c.Rect(mx - 2f, my - 2f, 4f, 4f, A(C_CREAM, a));
            }
        }

        void DrawTooltip(GdCanvas c)
        {
            float alpha = _hoverAlpha;
            float labelW = Fonts.Bold.Width(_hoverLabel, 20);
            float subW = _hoverSub != "" ? Fonts.Regular.Width(_hoverSub, 14) : 0f;
            float totalW = 14f + labelW + 16f; if (subW > 0f) totalW += 17f + subW;
            float h = 38f;
            float maxX = Mathf.Max(12f, c.size.x - totalW - 12f);
            float tx = Mathf.Clamp(_hoverRect.center.x - totalW * 0.5f, 12f, maxX);
            float ty = _hoverRect.yMin - h - 16f;
            bool placedBelow = false, placedSide = false;
            if (_hoverSideRight)
            {
                float sx = _hoverRect.xMax + 18f;
                if (sx + totalW <= c.size.x - 12f)
                {
                    tx = sx; ty = Mathf.Clamp(_hoverRect.center.y - h * 0.5f, 82f, Mathf.Max(82f, c.size.y - h - 12f)); placedSide = true;
                }
            }
            if (!placedSide)
            {
                if (ty < 82f) { ty = _hoverRect.yMax + 16f; placedBelow = true; }
                if (ty + h > c.size.y - 12f) { ty = _hoverRect.yMin - h - 16f; placedBelow = false; }
                ty = Mathf.Clamp(ty, 82f, Mathf.Max(82f, c.size.y - h - 12f));
            }
            float a = Mathf.Clamp01(alpha);
            c.Rect(tx + 4f, ty + 4f, totalW, h, A(_hoverAccent, 0.95f * a));
            c.Rect(tx, ty, totalW, h, A(C_INK, 0.95f * a));
            c.Rect(tx, ty, 6f, h, A(_hoverAccent, a));
            float baseY = ty + 26f;
            c.Text(Fonts.Bold, tx + 14f, baseY, _hoverLabel, 20, A(C_CREAM, a));
            if (subW > 0f)
            {
                float divX = Mathf.Round(tx + 14f + labelW + 8f);
                c.Rect(divX, ty + 9f, 2f, h - 18f, A(C_CREAM, 0.26f * a));
                c.Text(Fonts.Regular, divX + 10f, baseY - 1f, _hoverSub, 14, A(C_ROSE_SOFT, a));
            }
            float ax = Mathf.Clamp(_hoverRect.center.x, tx + 18f, tx + totalW - 18f);
            float ay = Mathf.Clamp(_hoverRect.center.y, ty + 8f, ty + h - 8f);
            if (placedSide) { for (int i = 0; i < 3; i++) c.Rect(tx - 6f - i * 5f, Mathf.Round(ay) - 2f, 4f, 4f, A(C_INK, a)); }
            else if (placedBelow) { for (int i = 0; i < 3; i++) c.Rect(Mathf.Round(ax) - 2f + i * 2f, ty - 6f - i * 5f, 4f, 4f, A(C_INK, a)); }
            else { for (int i = 0; i < 3; i++) c.Rect(Mathf.Round(ax) - 2f + i * 2f, ty + h + 2f + i * 5f, 4f, 4f, A(C_INK, a)); }
        }

        void DrawCallouts(GdCanvas c)
        {
            foreach (var cl in _callouts)
            {
                float q = Mathf.Clamp01(cl.age / cl.life);
                float a = Mathf.Min(1f, q / 0.12f) * (1f - Us.SmoothStep(0.68f, 1f, q));
                if (a <= 0.01f) continue;
                float tw = Fonts.Bold.Width(cl.text, 19);
                float w = tw + 30f, h = 34f;
                float yoff = -24f * Us.EaseOutCubic(q) - 4f * q;
                float px = Mathf.Clamp(cl.pos.x - w * 0.5f, 10f, Mathf.Max(10f, c.size.x - w - 10f));
                float py = Mathf.Clamp(cl.pos.y - 42f + yoff, 12f, Mathf.Max(12f, c.size.y - h - 12f));
                c.Rect(px + 3f, py + 4f, w, h, A(cl.accent, 0.92f * a));
                c.Rect(px, py, w, h, A(C_INK, 0.95f * a));
                c.Rect(px, py, 5f, h, A(cl.accent, a));
                c.Text(Fonts.Bold, px + 16f, py + 24f, cl.text, 19, A(C_CREAM, a));
            }
        }

        void DrawHold(GdCanvas c)
        {
            Vector2 cc = _holdRect.center;
            cc.x = Mathf.Clamp(cc.x, 40f, c.size.x - 40f); cc.y = Mathf.Clamp(cc.y, 96f, c.size.y - 44f);
            float r = 24f;
            c.Arc(cc, r, 0f, Mathf.PI * 2f, 32, A(C_INK, 0.72f), 6f);
            if (_holdProgress > 0.001f)
            {
                Color pc = Color.Lerp(C_ROSE, C_YELLOW, Mathf.Clamp01((_holdProgress - 0.6f) / 0.4f));
                c.Arc(cc, r, -Mathf.PI * 0.5f, -Mathf.PI * 0.5f + Mathf.PI * 2f * _holdProgress, 32, pc, 6f);
            }
            c.Rect(Mathf.Round(cc.x) - 5f, Mathf.Round(cc.y) - 5f, 10f, 10f, A(C_CREAM, 0.95f));
            string text = _holdProgress < 0.99f ? "按住拖动…" : "可以拿起来啦";
            float tw = Fonts.Bold.Width(text, 14);
            float w = tw + 20f;
            float px = Mathf.Clamp(cc.x - w * 0.5f, 8f, Mathf.Max(8f, c.size.x - w - 8f));
            float py = cc.y + r + 10f;
            c.Rect(px + 3f, py + 3f, w, 26f, A(C_ROSE, 0.9f));
            c.Rect(px, py, w, 26f, A(C_INK, 0.94f));
            c.Text(Fonts.Bold, px + 10f, py + 18f, text, 14, C_CREAM);
        }

        void DrawParticles(GdCanvas c)
        {
            foreach (var p in _particles)
            {
                float q = Mathf.Clamp01(p.age / p.life);
                float a = 1f - Us.SmoothStep(0.55f, 1f, q);
                float s = p.size * (1f - 0.45f * q);
                c.Rect(Mathf.Round(p.pos.x - s * 0.5f), Mathf.Round(p.pos.y - s * 0.5f), s, s, A(p.color, a));
            }
        }
    }
}