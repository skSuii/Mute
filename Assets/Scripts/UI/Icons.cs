using UnityEngine;

namespace Mute
{
    public enum VecIconKind { Gear, EscKey }

    /// <summary>
    /// 游戏风格（像素 / 积木块）矢量小图标：
    /// Gear = 16×16 像素齿轮；EscKey = 20×14 像素键帽（带 3×5 像素字 ESC）。
    /// 颜色由 UiButton 的三态驱动：ink 描边/图标，paper 底色。
    /// </summary>
    public class VecIconGraphic : PainterGraphic
    {
        public VecIconKind kind = VecIconKind.Gear;
        public Color ink = Us.Hex("26232D");
        public Color paper = Us.Hex("FAF1E2");

        protected override void Draw(GdCanvas c)
        {
            if (c.size.x < 4f || c.size.y < 4f) return;
            if (kind == VecIconKind.Gear) DrawPixelGear(c);
            else DrawPixelEsc(c);
            c.ResetTransform();
        }

        // 16×16 像素齿轮：外圈 8 个齿，中间镂空
        void DrawPixelGear(GdCanvas c)
        {
            const int N = 16;
            float s = Mathf.Min(c.size.x, c.size.y);
            float px = s / N;
            c.SetBase(c.size * 0.5f, 0f, new Vector2(px, px));
            float o = -N * 0.5f;
            for (int gy = 0; gy < N; gy++)
            {
                int run = -1;
                for (int gx = 0; gx <= N; gx++)
                {
                    bool on = false;
                    if (gx < N)
                    {
                        float dx = gx - 7.5f, dy = gy - 7.5f;
                        float r = Mathf.Sqrt(dx * dx + dy * dy);
                        float ang = Mathf.Atan2(dy, dx);
                        float outer = Mathf.Cos(ang * 8f) > 0.15f ? 8.15f : 6.25f;
                        on = r <= outer && r >= 2.55f;
                    }
                    if (on && run < 0) run = gx;
                    else if (!on && run >= 0) { c.Rect(o + run, o + gy, gx - run, 1f, ink); run = -1; }
                }
            }
        }

        // 20×14 像素 Esc 键帽：深墨键帽 + 奶白键面 + 底部厚度 + 3×5 像素字 ESC
        void DrawPixelEsc(GdCanvas c)
        {
            const int W = 20, H = 14;
            float s = Mathf.Min(c.size.x / W, c.size.y / H);
            c.SetBase(c.size * 0.5f, 0f, new Vector2(s, s));
            float ox = -W * 0.5f, oy = -H * 0.5f;
            // 键帽外形（切角）
            c.Rect(ox + 2, oy + 0, 16, 1, ink);
            c.Rect(ox + 1, oy + 1, 18, 12, ink);
            c.Rect(ox + 0, oy + 2, 20, 9, ink);
            c.Rect(ox + 2, oy + 13, 16, 1, ink);
            // 键面（奶白）
            c.Rect(ox + 2, oy + 2, 16, 8, paper);
            // ESC 像素字（3×5，字距 1 像素）
            string[][] font =
            {
                new[] { "111", "100", "110", "100", "111" }, // E
                new[] { "111", "100", "111", "001", "111" }, // S
                new[] { "111", "100", "100", "100", "111" }, // C
            };
            int sx = 4, sy = 4;
            for (int li = 0; li < 3; li++)
            {
                int bx = sx + li * 4;
                for (int r = 0; r < 5; r++)
                {
                    string row = font[li][r];
                    for (int col = 0; col < 3; col++)
                        if (row[col] == '1') c.Rect(ox + bx + col, oy + sy + r, 1, 1, ink);
                }
            }
        }
    }
}