using System;
using UnityEngine;

namespace Mute
{
    /// <summary>纸张阅读浮层（对应 纸张阅读.gd）：白稿纸 / 粉色便签 / 蓝色审稿单，全部程序化绘制。</summary>
    public class PaperReader : PainterGraphic
    {
        public const float PAPER_W = 720f, PAPER_H = 540f, FIT_W = 760f, FIT_H = 600f;
        public class Paper
        {
            public string kind, item, name, paper, line, ink, tag, title, byline, extra, note, stamp, stamp_sub, fold;
            public string[] lines;
        }
        public static readonly Paper[] PAPERS = {
            new Paper { kind = "grid", item = "纸团_1", name = "白稿纸", paper = "#FBF4E6", line = "#D99BAE", ink = "#2B2731",
                tag = "《未刊载》投稿原稿 · 第七稿", title = "走廊尽头的窗", byline = "高三(4)班  林晚",
                lines = new[] { "那扇窗总是比别的窗亮得早一点。", "早自习的朗读声漫过去的时候，", "它就安安静静地把一小块天光，", "放在我的课桌上。", "我想，总有一天要写一写它。" },
                extra = "——写于晚自习第三节，窗外有风", note = "开头太慢，但第三行很好。\n改一改再投！—— 编辑 周",
                stamp = "退 修", stamp_sub = "未刊载编辑部", fold = "h" },
            new Paper { kind = "note", item = "纸团_2", name = "粉色便签", paper = "#FCE9F0", line = "#E8B7CB", ink = "#3A2B36",
                tag = "便利贴 · 本来贴在冰箱上", title = "给明天的自己", byline = "",
                lines = new[] { "□ 把稿子投进《未刊载》的投稿箱", "□ 去三楼把走廊的窗关上，要下雨了", "□ 给窗台上的小花浇水", "□ 别又偷偷看隔壁班了（划掉）", "□ 记得买草莓牛奶！" },
                extra = "—— 记得，别再忘了。", note = "这一条最重要！",
                stamp = "已 读", stamp_sub = "明天的你", fold = "h" },
            new Paper { kind = "form", item = "纸团_3", name = "审稿单", paper = "#EEF6FB", line = "#B9D4E6", ink = "#26303B",
                tag = "《未刊载》第 1 期 · 审稿单", title = "审 稿 单", byline = "来稿：《山海纪行》观后感 · 高二(1)班 许澈",
                lines = new[] { "初审意见：", "　　写得很认真，山和海都写到了，", "只是窗外的天气好像比稿子还精彩。", "　　建议：留用，排在第八页。", "编辑部批注：别忘了给作者回信！" },
                extra = "审稿人：周    日期：十一月十九日", note = "留用！",
                stamp = "留 用", stamp_sub = "未刊载编辑部", fold = "none" },
        };

        int _idx = -1;
        float _anim, _target;
        public bool paper_open;
        public event Action closed;
        float _s, _rot, _ox, _oy; // 当前帧纸的几何缓存

        public void open_paper(int idx)
        {
            if (idx < 0 || idx >= PAPERS.Length) return;
            _idx = idx; paper_open = true; _anim = 0f; _target = 1f;
            gameObject.SetActive(true); SetVerticesDirty();
        }
        public void close_paper() { if (!paper_open) return; paper_open = false; _target = 0f; }
        public void close_instant()
        {
            bool was = _idx >= 0;
            paper_open = false; _target = 0f; _anim = 0f; _idx = -1;
            gameObject.SetActive(false);
            if (was) closed?.Invoke();
        }
        public void CloseSilent() { paper_open = false; _target = 0f; _anim = 0f; _idx = -1; gameObject.SetActive(false); }

        void Update()
        {
            if (_idx < 0) return;
            _anim = Mathf.MoveTowards(_anim, _target, Time.deltaTime / 0.22f);
            SetVerticesDirty();
            if (_anim <= 0f && _target <= 0f)
            {
                gameObject.SetActive(false);
                closed?.Invoke();
            }
        }

        void ComputeGeom(GdCanvas c)
        {
            float s = Mathf.Min((c.size.x - 120f) / FIT_W, (c.size.y - 60f) / FIT_H);
            s = Mathf.Clamp(s, 0.5f, 1.6f);
            _s = s;
            _ox = (c.size.x - PAPER_W * s) * 0.5f;
            _oy = (c.size.y - PAPER_H * s) * 0.5f;
        }
        float EaseA => 1f - Mathf.Pow(1f - Mathf.Clamp01(_anim), 3f);
        float CurS => _s * (0.92f + 0.08f * EaseA);
        Vector2 CurOrigin => new Vector2(canvas.size.x * 0.5f, canvas.size.y * 0.5f) - new Vector2(PAPER_W, PAPER_H) * CurS * 0.5f + new Vector2(0, (1f - EaseA) * 16f);
        float CurRot => -1.6f * (1f - EaseA);
        void PaperTransform(GdCanvas c) { var o = CurOrigin; float s = CurS; c.SetTransform(o + new Vector2(PAPER_W, PAPER_H) * s * 0.5f, CurRot, new Vector2(s, s)); }
        static Color H(string hex, float a) { var col = Us.Hex(hex); col.a = a; return col; }
        static Color C(float r, float g, float b, float a) => new Color(r, g, b, a);

        protected override void Draw(GdCanvas c)
        {
            if (_idx < 0 || c.size.x < 2f) return;
            ComputeGeom(c);
            var P = PAPERS[_idx];
            float a = Mathf.Clamp01(_anim);
            float ease = EaseA;
            c.Rect(0, 0, c.size.x, c.size.y, C(0.09f, 0.07f, 0.11f, 0.58f * a));
            float s = _s * (0.92f + 0.08f * ease);
            Vector2 center = new Vector2(c.size.x * 0.5f, c.size.y * 0.5f);
            Vector2 origin = center - new Vector2(PAPER_W, PAPER_H) * s * 0.5f + new Vector2(0, (1f - ease) * 16f);
            float rot = -1.6f * (1f - ease);
            Color paperCol = H(P.paper, a);
            // 投影
            c.SetTransform(center + new Vector2(6, 14), 0f, Vector2.one);
            c.ColoredPolygon(new[] { new Vector2(-PAPER_W, -PAPER_H) * s * 0.5f, new Vector2(PAPER_W, -PAPER_H) * s * 0.5f, new Vector2(PAPER_W, PAPER_H) * s * 0.5f, new Vector2(-PAPER_W, PAPER_H) * s * 0.5f }, C(0.05f, 0.03f, 0.06f, 0.30f * a));
            // 纸张主体
            c.SetTransform(origin + new Vector2(PAPER_W, PAPER_H) * s * 0.5f, rot, new Vector2(s, s));
            Vector2 half = new Vector2(PAPER_W, PAPER_H) * 0.5f;
            Vector2 q0 = new Vector2(-half.x, -half.y), q1 = new Vector2(half.x, -half.y), q2 = new Vector2(half.x, half.y), q3 = new Vector2(-half.x, half.y);
            c.ColoredPolygon(new[] { q0, q1, q2, q3 }, paperCol);
            c.Polyline(new[] { q0, q1, q2, q3, q0 }, C(0.45f, 0.32f, 0.26f, 0.35f * a), 2f);
            c.Line(new Vector2(-half.x + 6, -half.y + 6), new Vector2(half.x - 6, -half.y + 6), C(1, 1, 1, 0.5f * a), 3f);
            // 四角胶带
            Vector2[] tapes = { new Vector2(-half.x + 26, -half.y + 4), new Vector2(half.x - 26, -half.y + 2), new Vector2(-half.x + 18, half.y - 4), new Vector2(half.x - 22, half.y - 6) };
            foreach (var tp in tapes)
            {
                c.SetTransform(origin + (tp + half) * s, rot + (tp.x < 0 ? 38f : -38f), new Vector2(s, s));
                c.Rect(-30, -11, 60, 22, C(1f, 0.89f, 0.55f, 0.62f * a));
                c.Rect(-30, -11, 60, 3, C(1, 1, 1, 0.3f * a));
            }
            c.SetTransform(origin + new Vector2(PAPER_W, PAPER_H) * s * 0.5f, rot, new Vector2(s, s));
            // 折痕
            if (P.fold == "h") { c.Rect(-half.x, -3, PAPER_W, 6, C(0, 0, 0, 0.055f * a)); c.Rect(-half.x, 3, PAPER_W, 2, C(1, 1, 1, 0.5f * a)); }
            c.Line(new Vector2(0, -half.y), new Vector2(0, half.y), C(0, 0, 0, 0.05f * a), 5f);
            c.Line(new Vector2(3, -half.y), new Vector2(3, half.y), C(1, 1, 1, 0.4f * a), 2f);
            Wrinkle(c, new Vector2(-half.x + 60, half.y - 150), new Vector2(150, 96), -24f, a);
            Wrinkle(c, new Vector2(half.x - 210, -half.y + 70), new Vector2(150, 100), 20f, a);
            Wrinkle(c, new Vector2(half.x - 130, half.y - 110), new Vector2(120, 80), -34f, a);
            if (P.kind == "grid") DrawGrid(c, P, a, half);
            else if (P.kind == "note") DrawNote(c, P, a, half);
            else DrawForm(c, P, a, half);
            // 底部提示
            c.SetTransform(Vector2.zero);
            string hint = "点任意处 / Esc 合上";
            float tw = Fonts.Regular.Width(hint, 16);
            float hy = c.size.y - 26f;
            c.Rect(center.x - tw * 0.5f - 16, hy - 18, tw + 32, 28, C(0.10f, 0.09f, 0.14f, 0.66f * a));
            c.Text(Fonts.Regular, center.x - tw * 0.5f, hy + 1, hint, 16, C(1f, 0.96f, 0.9f, a));
        }

        void Wrinkle(GdCanvas c, Vector2 center, Vector2 sz, float angDeg, float a)
        {
            c.SetTransform(center, angDeg, Vector2.one);
            c.ColoredPolygon(new[] { new Vector2(0, -sz.y * 0.5f), new Vector2(sz.x * 0.5f, 0), new Vector2(0, sz.y * 0.5f) }, C(0, 0, 0, 0.045f * a));
            c.ColoredPolygon(new[] { new Vector2(0, -sz.y * 0.5f), new Vector2(-sz.x * 0.5f, 0), new Vector2(0, sz.y * 0.5f) }, C(1, 1, 1, 0.22f * a));
            c.Line(new Vector2(0, -sz.y * 0.5f), new Vector2(0, sz.y * 0.5f), C(0, 0, 0, 0.06f * a), 1.5f);
            PaperTransform(c);
        }

        void RotatedText(GdCanvas c, Vector2 pos, float angDeg, string text, int fsize, Color col, FontHandle font, int lineGap)
        {
            Vector2 center = CurOrigin + new Vector2(PAPER_W, PAPER_H) * CurS * 0.5f;
            float baseRot = CurRot;
            Vector2 world = center + Us.Rotated(pos, baseRot * Mathf.Deg2Rad) * CurS;
            c.SetTransform(world, baseRot + angDeg, new Vector2(CurS, CurS));
            var arr = text.Split('\n');
            for (int i = 0; i < arr.Length; i++) c.Text(font, 0, i * lineGap, arr[i], fsize, col);
            PaperTransform(c);
        }

        void Stamp(GdCanvas c, Vector2 pos, float angDeg, string text, string sub, Color col)
        {
            Vector2 center = CurOrigin + new Vector2(PAPER_W, PAPER_H) * CurS * 0.5f;
            float baseRot = CurRot;
            Vector2 world = center + Us.Rotated(pos, baseRot * Mathf.Deg2Rad) * CurS;
            c.SetTransform(world, baseRot + angDeg, new Vector2(CurS, CurS));
            float w = 132f, h = 96f;
            c.RectOutline(-w * 0.5f, -h * 0.5f, w, h, new Color(col.r, col.g, col.b, col.a * 0.9f), 5f);
            c.RectOutline(-w * 0.5f + 7, -h * 0.5f + 7, w - 14, h - 14, new Color(col.r, col.g, col.b, col.a * 0.55f), 2f);
            float tw = Fonts.Bold.Width(text, 40);
            c.Text(Fonts.Bold, -tw * 0.5f, 8, text, 40, col);
            float sw = Fonts.Regular.Width(sub, 13);
            c.Text(Fonts.Regular, -sw * 0.5f, 30, sub, 13, new Color(col.r, col.g, col.b, col.a * 0.9f));
            PaperTransform(c);
        }

        void DrawGrid(GdCanvas c, Paper P, float a, Vector2 half)
        {
            float gx0 = -half.x + 52f, gy0 = -half.y + 128f;
            int cols = 20, rows = 14;
            float cw = (PAPER_W - 104f) / cols, ch = (PAPER_H - 128f - 34f) / rows;
            Color lineCol = H(P.line, 0.5f * a);
            for (int i = 0; i <= cols; i++) c.Line(new Vector2(gx0 + i * cw, gy0), new Vector2(gx0 + i * cw, gy0 + rows * ch), lineCol, 1.2f);
            for (int r = 0; r <= rows; r++) c.Line(new Vector2(gx0, gy0 + r * ch), new Vector2(gx0 + cols * cw, gy0 + r * ch), lineCol, 1.2f);
            c.Text(Fonts.Regular, -half.x + 52, -half.y + 44, P.tag, 18, C(0.62f, 0.38f, 0.46f, a));
            c.Line(new Vector2(-half.x + 52, -half.y + 56), new Vector2(half.x - 52, -half.y + 56), C(0.62f, 0.38f, 0.46f, 0.5f * a), 2f);
            c.Text(Fonts.Hand, -half.x + 52, -half.y + 108, P.title, 40, H(P.ink, a));
            c.Text(Fonts.Regular, half.x - 250, -half.y + 106, P.byline, 19, C(0.28f, 0.25f, 0.3f, a));
            for (int li = 0; li < P.lines.Length; li++)
            {
                string txt = P.lines[li];
                float baseY = gy0 + li * ch * 2f + ch * 0.98f;
                int indent = li == 0 ? 2 : 0;
                for (int ci = 0; ci < txt.Length && indent + ci < cols; ci++)
                {
                    string chs = txt.Substring(ci, 1);
                    float cw2 = Fonts.Hand.Width(chs, 25);
                    float x = gx0 + (indent + ci) * cw + cw * 0.5f;
                    c.Text(Fonts.Hand, x - cw2 * 0.5f, baseY, chs, 25, H(P.ink, a));
                }
            }
            c.Text(Fonts.Hand, gx0 + 4f * cw, gy0 + 11f * ch + 22f, P.extra, 23, H(P.ink, a));
            RotatedText(c, new Vector2(half.x - 236, gy0 + 5.2f * ch), -7f, P.note, 22, C(0.78f, 0.22f, 0.40f, a), Fonts.Hand, 32);
            Stamp(c, new Vector2(half.x - 150, -half.y + 146), 12f, P.stamp, P.stamp_sub, C(0.85f, 0.22f, 0.36f, 0.85f * a));
        }

        void DrawNote(GdCanvas c, Paper P, float a, Vector2 half)
        {
            c.SetTransform(new Vector2(half.x, -half.y), 45f, Vector2.one);
            c.ColoredPolygon(new[] { new Vector2(-26, -26), new Vector2(26, -26), new Vector2(26, 26) }, C(0.84f, 0.62f, 0.72f, 0.45f * a));
            PaperTransform(c);
            c.Text(Fonts.Regular, -half.x + 58, -half.y + 48, P.tag, 18, C(0.66f, 0.36f, 0.48f, a));
            c.Text(Fonts.Hand, -half.x + 58, -half.y + 122, P.title, 46, C(0.72f, 0.24f, 0.42f, a));
            c.Line(new Vector2(-half.x + 58, -half.y + 144), new Vector2(half.x - 58, -half.y + 144), C(0.80f, 0.45f, 0.58f, 0.6f * a), 2f);
            for (int r = 0; r < 7; r++)
            {
                float ly = -half.y + 186f + r * 44f;
                c.Line(new Vector2(-half.x + 46, ly), new Vector2(half.x - 46, ly), H(P.line, 0.75f * a), 1.5f);
            }
            for (int li = 0; li < P.lines.Length; li++)
            {
                float by = -half.y + 186f + li * 44f - 8f;
                c.Text(Fonts.Hand, -half.x + 64, by, P.lines[li], 27, H(P.ink, a));
                if (li == 3) c.Line(new Vector2(-half.x + 82, by - 10), new Vector2(-half.x + 82 + 360, by - 10), C(0.78f, 0.22f, 0.4f, 0.85f * a), 3f);
                if (li == 4)
                {
                    float xs = -half.x + 78f;
                    for (int k = 0; k < 22; k++)
                    {
                        float px = xs + k * 12f;
                        c.Line(new Vector2(px, by + 8f + (k % 2 == 0 ? 2f : -2f)), new Vector2(px + 12f, by + 8f + (k % 2 == 0 ? -2f : 2f)), C(0.78f, 0.22f, 0.4f, 0.85f * a), 2.5f);
                    }
                }
            }
            c.Text(Fonts.Hand, -half.x + 70, -half.y + 186f + 6f * 44f, P.extra, 24, H(P.ink, a));
            Vector2 hc = new Vector2(half.x - 78, half.y - 76);
            c.Circle(hc + new Vector2(-8, -4), 11f, C(0.88f, 0.34f, 0.5f, a));
            c.Circle(hc + new Vector2(8, -4), 11f, C(0.88f, 0.34f, 0.5f, a));
            c.ColoredPolygon(new[] { hc + new Vector2(-18, 2), hc + new Vector2(18, 2), hc + new Vector2(0, 24) }, C(0.88f, 0.34f, 0.5f, a));
            RotatedText(c, new Vector2(half.x - 340, half.y - 62), -5f, P.note, 27, C(0.80f, 0.24f, 0.42f, a), Fonts.Hand, 32);
            Stamp(c, new Vector2(half.x - 150, -half.y + 84), -11f, P.stamp, P.stamp_sub, C(0.86f, 0.30f, 0.48f, 0.8f * a));
        }

        void DrawForm(GdCanvas c, Paper P, float a, Vector2 half)
        {
            c.Rect(-half.x + 52, -half.y + 34, PAPER_W - 104f, 62f, C(0.24f, 0.36f, 0.48f, a));
            c.Text(Fonts.Bold, -half.x + 72, -half.y + 74, P.tag, 25, C(0.96f, 0.98f, 1.0f, a));
            c.Text(Fonts.Regular, half.x - 196, -half.y + 72, "NO. 01", 19, C(0.8f, 0.9f, 0.98f, a));
            c.Text(Fonts.Bold, -half.x + 52, -half.y + 150, P.title, 46, C(0.16f, 0.24f, 0.34f, a));
            c.Line(new Vector2(-half.x + 52, -half.y + 166), new Vector2(half.x - 52, -half.y + 166), C(0.24f, 0.36f, 0.48f, 0.8f * a), 3f);
            c.Text(Fonts.Regular, -half.x + 52, -half.y + 196, P.byline, 20, C(0.22f, 0.3f, 0.4f, a));
            c.Line(new Vector2(-half.x + 52, -half.y + 210), new Vector2(half.x - 52, -half.y + 210), H(P.line, 0.9f * a), 1.5f);
            for (int r = 0; r < 8; r++)
            {
                float ly = -half.y + 252f + r * 42f;
                c.Line(new Vector2(-half.x + 52, ly), new Vector2(half.x - 52, ly), H(P.line, 0.8f * a), 1.5f);
            }
            for (int li = 0; li < P.lines.Length; li++)
                c.Text(Fonts.Hand, -half.x + 64, -half.y + 252f + li * 42f - 9f, P.lines[li], 27, H(P.ink, a));
            c.Line(new Vector2(-half.x + 52, -half.y + 252f + 5f * 42f + 6f), new Vector2(half.x - 52, -half.y + 252f + 5f * 42f + 6f), C(0.24f, 0.36f, 0.48f, 0.6f * a), 1.5f);
            c.Text(Fonts.Regular, -half.x + 64, -half.y + 252f + 5f * 42f + 38f, P.extra, 20, C(0.24f, 0.32f, 0.42f, a));
            RotatedText(c, new Vector2(half.x - 214, -half.y + 238), -6f, P.note, 32, C(0.84f, 0.24f, 0.42f, a), Fonts.Hand, 36);
            Stamp(c, new Vector2(half.x - 150, half.y - 150), -14f, P.stamp, P.stamp_sub, C(0.86f, 0.22f, 0.36f, 0.86f * a));
        }
    }
}