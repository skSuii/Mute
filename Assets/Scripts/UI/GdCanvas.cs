using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Mute
{
    /// <summary>常用小工具：颜色 / 数学（对齐 Godot 的 helper 语义）。</summary>
    public static class Us
    {
        public static Color Hex(string hex, float a = 1f)
        {
            hex = hex.TrimStart('#');
            if (hex.Length == 6) hex += "FF";
            uint v = Convert.ToUInt32(hex, 16);
            return new Color(((v >> 24) & 255) / 255f, ((v >> 16) & 255) / 255f, ((v >> 8) & 255) / 255f, (v & 255) / 255f * a);
        }
        public static Color A(Color c, float a) { c.a = a; return c; }
        public static Color Mul(Color c, float k) => new Color(c.r * k, c.g * k, c.b * k, c.a);
        public static Color Lerp(Color a, Color b, float t) => Color.Lerp(a, b, Mathf.Clamp01(t));
        public static float Fposmod(float a, float b) { float v = a % b; return v < 0 ? v + b : v; }
        public static float MoveToward(float from, float to, float d) => Mathf.MoveTowards(from, to, d);
        public static Vector2 MoveToward(Vector2 from, Vector2 to, float d) => Vector2.MoveTowards(from, to, d);
        public static float EaseInOut(float t) { t = Mathf.Clamp01(t); return t < 0.5f ? 2f * t * t : 1f - Mathf.Pow(-2f * t + 2f, 2f) / 2f; }
        public static float EaseOutCubic(float t) { t = 1f - Mathf.Clamp01(t); return 1f - t * t * t; }
        public static float EaseOutBack(float t) { t = Mathf.Clamp01(t); const float c1 = 1.70158f; const float c3 = c1 + 1f; return 1f + c3 * Mathf.Pow(t - 1f, 3f) + c1 * Mathf.Pow(t - 1f, 2f); }
        public static float Smooth(float t) { t = Mathf.Clamp01(t); return t * t * (3f - 2f * t); }
        /// <summary>0..1 的确定性伪随机（对齐 Godot hash01 的用途，不要求同值）。</summary>
        public static float Hash01(float n) { float x = Mathf.Sin(n * 127.1f + 311.7f) * 43758.5453f; return x - Mathf.Floor(x); }
        public static float Hash01(float a, float b) { return Hash01(a * 37.13f + b * 91.7f); }
        public static float Damp(float a, float b, float lambda, float dt) => Mathf.Lerp(a, b, 1f - Mathf.Exp(-lambda * dt));
        public static Vector2 V2(float x, float y) => new Vector2(x, y);
        public static Vector2 Rotated(Vector2 v, float rad) { float c = Mathf.Cos(rad), s = Mathf.Sin(rad); return new Vector2(v.x * c - v.y * s, v.x * s + v.y * c); }
        /// <summary>Godot 的 smoothstep(from,to,x) 语义（带 clamp 的 Hermite）。</summary>
        public static float SmoothStep(float from, float to, float x)
        {
            if (Mathf.Approximately(from, to)) return x < from ? 0f : 1f;
            float t = Mathf.Clamp01((x - from) / (to - from));
            return t * t * (3f - 2f * t);
        }
        public static float Rand(float seed) => Hash01(seed);
        /// <summary>把字典里的数字（float/double/int/long 装箱）安全转成 float。</summary>
        public static float Num(object o) { if (o == null) return 0f; if (o is float f) return f; if (o is double d) return (float)d; if (o is int i) return i; if (o is long l) return l; return System.Convert.ToSingle(o, System.Globalization.CultureInfo.InvariantCulture); }
    }

    /// <summary>Godot Rect2 的等价物（x 右 y 下）。</summary>
    public struct Rect2
    {
        public float x, y, width, height;
        public Rect2(float x, float y, float w, float h) { this.x = x; this.y = y; width = w; height = h; }
        public Rect2(Vector2 pos, Vector2 size) { x = pos.x; y = pos.y; width = size.x; height = size.y; }
        public float xMin => x; public float yMin => y; public float xMax => x + width; public float yMax => y + height;
        public Vector2 position => new Vector2(x, y);
        public Vector2 size => new Vector2(width, height);
        public Vector2 end => new Vector2(x + width, y + height);
        public Vector2 center => new Vector2(x + width * 0.5f, y + height * 0.5f);
        public Rect2 Grow(float g) => new Rect2(x - g, y - g, width + 2 * g, height + 2 * g);
        public bool HasPoint(Vector2 p) => p.x >= x && p.x < x + width && p.y >= y && p.y < y + height;
        public static Rect2 FromCenter(Vector2 c, float w, float h) => new Rect2(c.x - w * 0.5f, c.y - h * 0.5f, w, h);
    }
    /// <summary>字体句柄：等价于 Godot 的 SystemFont（字体族 + 粗体）。</summary>
    public class FontHandle
    {
        public Font font;
        public bool bold;
        public float Width(string s, int size)
        {
            if (string.IsNullOrEmpty(s)) return 0f;
            var style = bold ? FontStyle.Bold : FontStyle.Normal;
            font.RequestCharactersInTexture(s, size, style);
            float maxW = 0f, cur = 0f;
            foreach (char ch in s)
            {
                if (ch == '\n') { if (cur > maxW) maxW = cur; cur = 0f; continue; }
                if (font.GetCharacterInfo(ch, out CharacterInfo ci, size, style)) cur += ci.advance;
                else cur += (ch < 128 ? size * 0.55f : size);
            }
            if (cur > maxW) maxW = cur;
            return maxW;
        }
    }

    public static class Fonts
    {
        static FontHandle _bold, _regular, _hand;
        public static FontHandle Bold => _bold ?? (_bold = new FontHandle { font = Make(new[] { "Microsoft YaHei UI", "Microsoft YaHei", "SimHei" }), bold = true });
        public static FontHandle Regular => _regular ?? (_regular = new FontHandle { font = Make(new[] { "Microsoft YaHei UI", "Microsoft YaHei", "SimHei" }), bold = false });
        public static FontHandle Hand => _hand ?? (_hand = new FontHandle { font = Make(new[] { "KaiTi", "楷体", "STKaiti", "Microsoft YaHei" }), bold = false });
        public static FontHandle HandBold => new FontHandle { font = Hand.font, bold = true };
        static Font Make(string[] names)
        {
            var f = Font.CreateDynamicFontFromOSFont(names, 32);
            return f;
        }
    }

    /// <summary>运行时把所有用到的散图打进一张图集，供 PainterGraphic 单材质绘制。</summary>
    public class ArtAtlas
    {
        public struct Entry { public Rect uv; public int w; public int h; public bool ok; }
        readonly Dictionary<string, Entry> map = new Dictionary<string, Entry>();
        public Texture2D texture;
        public Vector2 whiteUv = Vector2.zero;
        readonly int size = 4096;

        public void Build()
        {
            texture = new Texture2D(size, size, TextureFormat.RGBA32, false);
            texture.filterMode = FilterMode.Point;
            texture.wrapMode = TextureWrapMode.Clamp;
            var fill = new Color32[size * size];
            texture.SetPixels32(fill);
            int x = 0, y = 0, rowH = 0;
            void Add(Texture2D t, string key)
            {
                if (t == null) return;
                if (x + t.width + 2 > size) { x = 0; y += rowH + 2; rowH = 0; }
                if (y + t.height + 2 > size) { Debug.LogWarning("[ArtAtlas] 图集放不下 " + key); return; }
                Color[] px = null;
                try { px = t.GetPixels(); } catch { px = null; }
                if (px != null && t.isReadable) texture.SetPixels(x, y, t.width, t.height, px);
                else
                {
                    // 不可读贴图：用 RenderTexture 拷贝
                    var rt = RenderTexture.GetTemporary(t.width, t.height, 0, RenderTextureFormat.ARGB32);
                    Graphics.Blit(t, rt);
                    var prev = RenderTexture.active; RenderTexture.active = rt;
                    var tmp = new Texture2D(t.width, t.height, TextureFormat.RGBA32, false);
                    tmp.ReadPixels(new Rect(0, 0, t.width, t.height), 0, 0); tmp.Apply();
                    RenderTexture.active = prev; RenderTexture.ReleaseTemporary(rt);
                    texture.SetPixels(x, y, t.width, t.height, tmp.GetPixels());
                }
                map[key] = new Entry { uv = new Rect((x + 0.5f) / size, (y + 0.5f) / size, (t.width - 1f) / size, (t.height - 1f) / size), w = t.width, h = t.height, ok = true };
                x += t.width + 2; if (t.height > rowH) rowH = t.height;
            }
            var all = Resources.LoadAll<Texture2D>("Art");
            foreach (var t in all) Add(t, t.name);
            // 预留一小块纯白像素：纯色填充（Rect / Line / Circle / 多边形）的 UV 指向这里
            if (x + 8 > size) { x = 0; y += rowH + 2; rowH = 0; }
            var wp = new Color32[16];
            for (int i = 0; i < 16; i++) wp[i] = new Color32(255, 255, 255, 255);
            texture.SetPixels32(x, y, 4, 4, wp);
            whiteUv = new Vector2((x + 2f) / size, (y + 2f) / size);
            texture.Apply(false, false);
        }

        public Entry Get(string name)
        {
            if (map.TryGetValue(name, out var e)) return e;
            Debug.LogWarning("[ArtAtlas] 缺少贴图 " + name);
            return new Entry { uv = new Rect(0, 0, 0, 0), w = 1, h = 1, ok = false };
        }
        public bool Has(string name) => map.ContainsKey(name);
        /// <summary>把图集里的某张贴图做成 UGUI Sprite（供 Image 使用）。</summary>
        public Sprite MakeSprite(string name, float pixelsPerUnit = 100f)
        {
            var e = Get(name);
            if (!e.ok || texture == null) return null;
            var px = new Rect(e.uv.x * size, e.uv.y * size, e.uv.width * size, e.uv.height * size);
            var sp = Sprite.Create(texture, px, new Vector2(0.5f, 0.5f), pixelsPerUnit);
            sp.name = name;
            return sp;
        }
    }

    public struct Mat2D
    {
        public float a, b, c, d, e, f; // [a c e; b d f]
        public static Mat2D Identity => new Mat2D { a = 1, d = 1 };
        public static Mat2D TRS(Vector2 t, float rotDeg, Vector2 s)
        {
            float r = rotDeg * Mathf.Deg2Rad; float cs = Mathf.Cos(r), sn = Mathf.Sin(r);
            return new Mat2D { a = cs * s.x, b = sn * s.x, c = -sn * s.y, d = cs * s.y, e = t.x, f = t.y };
        }
        public Vector2 Mul(Vector2 p) => new Vector2(a * p.x + c * p.y + e, b * p.x + d * p.y + f);
        public static Mat2D operator *(Mat2D m, Mat2D n) => new Mat2D
        {
            a = m.a * n.a + m.c * n.b,
            b = m.b * n.a + m.d * n.b,
            c = m.a * n.c + m.c * n.d,
            d = m.b * n.c + m.d * n.d,
            e = m.a * n.e + m.c * n.f + m.e,
            f = m.b * n.e + m.d * n.f + m.f
        };
    }

    /// <summary>
    /// 复刻 Godot CanvasItem 的 2D 绘制 API（draw_rect / draw_line / draw_colored_polygon / draw_circle /
    /// draw_arc / draw_texture_rect / draw_string / draw_set_transform）。坐标：x 向右、y 向下，原点在本控件左上角。
    /// </summary>
    public class GdCanvas
    {
        public VertexHelper vh;
        public Vector2 size;
        public Mat2D xf = Mat2D.Identity;
        public Mat2D baseXf = Mat2D.Identity;
        public ArtAtlas atlas;
        public float alpha = 1f; // 额外全局透明度
        public Vector2 whiteUv = Vector2.zero; // 当前绑定图集里的纯白像素 UV（纯色填充用）
        public List<TextCmd> texts = new List<TextCmd>();
        List<Vector2> tmp = new List<Vector2>();

        public struct TextCmd
        {
            public string text; public Vector2 pos; public int fsize; public FontHandle font; public Color color;
            public float rotDeg; public Vector2 scale;
        }

        public void Begin(VertexHelper v, Vector2 canvasSize, ArtAtlas at)
        {
            vh = v; size = canvasSize; atlas = at; xf = Mat2D.Identity; baseXf = Mat2D.Identity; alpha = 1f; texts.Clear();
            whiteUv = (at != null && at.texture != null) ? at.whiteUv : Vector2.zero;
        }

        /// <summary>设「基准变换」（例如电视画面 512×384 设计稿缩放到实际尺寸）。之后的 SetTransform 都叠加在它之上，ResetTransform 回到它。</summary>
        public void SetBase(Vector2 origin, float rotDeg = 0f, Vector2? scale = null)
        {
            baseXf = Mat2D.TRS(origin, rotDeg, scale ?? Vector2.one);
            xf = baseXf;
        }
        /// <summary>在当前基准变换之上做局部变换（等价 Godot draw_set_transform；基准为单位阵时就是绝对变换）。</summary>
        public void SetTransform(Vector2 origin, float rotDeg = 0f, Vector2? scale = null) { xf = baseXf * Mat2D.TRS(origin, rotDeg, scale ?? Vector2.one); }
        public void ResetTransform() { xf = baseXf; }

        void Vert(Vector2 p, Color c, Vector2 uv)
        {
            c.a *= alpha;
            if (uv.x == 0f && uv.y == 0f) uv = whiteUv; // 纯色顶点：采样图集里的白像素
            vh.AddVert(new Vector3(p.x, -p.y, 0f), c, uv);
        }

        void QuadRaw(Vector2 a, Vector2 b, Vector2 c, Vector2 d, Color col, Vector2 uva, Vector2 uvb, Vector2 uvc, Vector2 uvd)
        {
            int i = vh.currentVertCount;
            Vert(a, col, uva); Vert(b, col, uvb); Vert(c, col, uvc); Vert(d, col, uvd);
            vh.AddTriangle(i, i + 1, i + 2);
            vh.AddTriangle(i, i + 2, i + 3);
        }

        void TriRaw(Vector2 a, Vector2 b, Vector2 c, Color col)
        {
            int i = vh.currentVertCount;
            Vert(a, col, Vector2.zero); Vert(b, col, Vector2.zero); Vert(c, col, Vector2.zero);
            vh.AddTriangle(i, i + 1, i + 2);
        }

        // ---------- 填充矩形 ----------
        public void Rect(float x, float y, float w, float h, Color col)
        {
            if (w <= 0 || h <= 0 || col.a <= 0f) return;
            Vector2 p0 = xf.Mul(new Vector2(x, y));
            Vector2 p1 = xf.Mul(new Vector2(x + w, y));
            Vector2 p2 = xf.Mul(new Vector2(x + w, y + h));
            Vector2 p3 = xf.Mul(new Vector2(x, y + h));
            QuadRaw(p0, p1, p2, p3, col, Vector2.zero, Vector2.zero, Vector2.zero, Vector2.zero);
        }
        public void Rect(Rect r, Color col) { Rect(r.x, r.y, r.width, r.height, col); }

        // ---------- 描边矩形 ----------
        public void RectOutline(float x, float y, float w, float h, Color col, float width)
        {
            if (width <= 0) return;
            Rect(x - width * 0.5f, y - width * 0.5f, w + width, width, col);
            Rect(x - width * 0.5f, y + h - width * 0.5f, w + width, width, col);
            Rect(x - width * 0.5f, y + width * 0.5f, width, h - width, col);
            Rect(x + w - width * 0.5f, y + width * 0.5f, width, h - width, col);
        }

        // ---------- 线段 ----------
        public void Line(Vector2 a, Vector2 b, Color col, float width)
        {
            if (col.a <= 0f) return;
            Vector2 wa = xf.Mul(a), wb = xf.Mul(b);
            Vector2 d = wb - wa;
            float len = d.magnitude;
            if (len < 1e-4f) return;
            // 近似缩放：取 xf 的平均缩放
            float sx = Mathf.Sqrt(xf.a * xf.a + xf.b * xf.b);
            float sy = Mathf.Sqrt(xf.c * xf.c + xf.d * xf.d);
            float hw = width * 0.5f * (sx + sy) * 0.5f;
            Vector2 n = new Vector2(-d.y, d.x) / len * hw;
            QuadRaw(wa - n, wb - n, wb + n, wa + n, col, Vector2.zero, Vector2.zero, Vector2.zero, Vector2.zero);
        }
        public void Line(Vector2 a, Vector2 b, Color col, float width, bool antialiased) { Line(a, b, col, width); }

        public void Polyline(Vector2[] pts, Color col, float width, bool antialiased = false)
        {
            for (int i = 0; i + 1 < pts.Length; i++) Line(pts[i], pts[i + 1], col, width);
        }
        public void Polyline(List<Vector2> pts, Color col, float width) { Polyline(pts.ToArray(), col, width); }

        // ---------- 凸多边形 ----------
        public void ColoredPolygon(Vector2[] pts, Color col)
        {
            if (pts == null || pts.Length < 3 || col.a <= 0f) return;
            Vector2 p0 = xf.Mul(pts[0]);
            for (int i = 1; i + 1 < pts.Length; i++)
                TriRaw(p0, xf.Mul(pts[i]), xf.Mul(pts[i + 1]), col);
        }

        // ---------- 圆 ----------
        public void Circle(Vector2 c, float r, Color col, int segs = 32)
        {
            if (col.a <= 0f) return;
            Vector2 wc = xf.Mul(c);
            float sx = Mathf.Sqrt(xf.a * xf.a + xf.b * xf.b);
            float sy = Mathf.Sqrt(xf.c * xf.c + xf.d * xf.d);
            float rx = r * sx, ry = r * sy;
            Vector2 prev = wc + new Vector2(rx, 0);
            for (int i = 1; i <= segs; i++)
            {
                float ang = i / (float)segs * Mathf.PI * 2f;
                Vector2 cur = wc + new Vector2(Mathf.Cos(ang) * rx, Mathf.Sin(ang) * ry);
                TriRaw(wc, prev, cur, col);
                prev = cur;
            }
        }

        public void Arc(Vector2 c, float r, float startRad, float endRad, int points, Color col, float width, bool antialiased = false)
        {
            if (points < 2) return;
            Vector2 prev = c + new Vector2(Mathf.Cos(startRad), Mathf.Sin(startRad)) * r;
            for (int i = 1; i <= points; i++)
            {
                float a = Mathf.Lerp(startRad, endRad, i / (float)points);
                Vector2 cur = c + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * r;
                Line(prev, cur, col, width);
                prev = cur;
            }
        }

        // ---------- 贴图 ----------
        public void TexRect(float x, float y, float w, float h, string texName, Color? mod = null)
        {
            var e = atlas.Get(texName);
            if (!e.ok) return;
            Color col = mod ?? Color.white;
            Vector2 p0 = xf.Mul(new Vector2(x, y));
            Vector2 p1 = xf.Mul(new Vector2(x + w, y));
            Vector2 p2 = xf.Mul(new Vector2(x + w, y + h));
            Vector2 p3 = xf.Mul(new Vector2(x, y + h));
            var uv = e.uv;
            QuadRaw(p0, p1, p2, p3, col, new Vector2(uv.xMin, uv.yMax), new Vector2(uv.xMax, uv.yMax), new Vector2(uv.xMax, uv.yMin), new Vector2(uv.xMin, uv.yMin));
        }
        public void TexRect(Rect r, string texName, Color? mod = null) { TexRect(r.x, r.y, r.width, r.height, texName, mod); }
        /// <summary>src 为像素矩形（左上原点）。</summary>
        public void TexRectRegion(float x, float y, float w, float h, string texName, Rect srcPx, Color? mod = null)
        {
            var e = atlas.Get(texName);
            if (!e.ok) return;
            Color col = mod ?? Color.white;
            float u0 = Mathf.Lerp(e.uv.xMin, e.uv.xMax, srcPx.x / e.w);
            float u1 = Mathf.Lerp(e.uv.xMin, e.uv.xMax, (srcPx.x + srcPx.width) / e.w);
            // 图集 y 自下而上；srcPx 以左上为原点、y 向下
            float vTop = Mathf.Lerp(e.uv.yMax, e.uv.yMin, srcPx.y / e.h);
            float vBot = Mathf.Lerp(e.uv.yMax, e.uv.yMin, (srcPx.y + srcPx.height) / e.h);
            Vector2 p0 = xf.Mul(new Vector2(x, y));
            Vector2 p1 = xf.Mul(new Vector2(x + w, y));
            Vector2 p2 = xf.Mul(new Vector2(x + w, y + h));
            Vector2 p3 = xf.Mul(new Vector2(x, y + h));
            QuadRaw(p0, p1, p2, p3, col, new Vector2(u0, vTop), new Vector2(u1, vTop), new Vector2(u1, vBot), new Vector2(u0, vBot));
        }

        // ---------- 文字 ----------
        /// <summary>在 (pos.x, pos.y=基线) 处绘制文字；受当前 transform 影响（旋转 / 缩放）。</summary>
        public void Text(FontHandle f, float x, float y, string text, int fsize, Color col, float align = 0f)
        {
            if (string.IsNullOrEmpty(text) || col.a <= 0f) return;
            Vector2 wp = xf.Mul(new Vector2(x, y));
            float rotDeg = Mathf.Atan2(xf.b, xf.a) * Mathf.Rad2Deg;
            float sx = Mathf.Sqrt(xf.a * xf.a + xf.b * xf.b);
            float sy = Mathf.Sqrt(xf.c * xf.c + xf.d * xf.d);
            if (align > 0f)
            {
                float w = f.Width(text, fsize);
                wp = xf.Mul(new Vector2(x - w * align, y));
            }
            texts.Add(new TextCmd { text = text, pos = wp, fsize = fsize, font = f, color = col, rotDeg = rotDeg, scale = new Vector2(sx, sy) });
        }
        public float TextWidth(FontHandle f, string text, int fsize) => f.Width(text, fsize);
    }

    /// <summary>所有程序绘制层（浮尘 / 互动浮层 / 电视节目 / 窗外天气 / 纸张阅读）的基类。</summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public abstract class PainterGraphic : MaskableGraphic
    {
        protected GdCanvas canvas;
        protected ArtAtlas atlas;
        readonly List<Text> pool = new List<Text>();
        readonly List<GdCanvas.TextCmd> pendingTexts = new List<GdCanvas.TextCmd>();
        bool textsDirty;
        public float uiScale = 1f;

        public void SetAtlas(ArtAtlas a) { atlas = a; if (a != null && a.texture != null && canvasRenderer != null) canvasRenderer.SetTexture(a.texture); }
        protected abstract void Draw(GdCanvas c);

        protected override void OnEnable()
        {
            base.OnEnable();
            if (textsDirty) SetVerticesDirty();
        }

        protected override void OnRectTransformDimensionsChange()
        {
            base.OnRectTransformDimensionsChange();
            SetVerticesDirty();
        }

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            if (canvas == null) canvas = new GdCanvas();
            if (atlas != null && atlas.texture != null && canvasRenderer != null) canvasRenderer.SetTexture(atlas.texture);
            Rect r = rectTransform.rect;
            canvas.Begin(vh, new Vector2(r.width, r.height), atlas);
            Draw(canvas);
            // GdCanvas 的坐标原点在控件「左上角、y 向下」；UGUI 顶点空间原点是 RectTransform 的 pivot（多为中心、y 向上）。
            // 这里把整批顶点平移到本地空间：x - w*pivot.x，y + h*(1-pivot.y) 的相反数形式。
            if (vh.currentVertCount > 0)
            {
                Vector2 pv = rectTransform.pivot;
                float dx = -r.width * pv.x;                  // 画布 x=0 对齐 rect 左边缘
                float dy = r.height * (1f - pv.y);           // 画布 y=0（顶部）对齐 rect 顶边
                for (int i = 0; i < vh.currentVertCount; i++)
                {
                    UIVertex v = default;
                    vh.PopulateUIVertex(ref v, i);
                    v.position = new Vector3(v.position.x + dx, v.position.y + dy, 0f);
                    vh.SetUIVertex(v, i);
                }
            }
            // 文字子物体不能在 OnPopulateMesh（图形重建循环）里改：缓存下来，LateUpdate 里再同步
            pendingTexts.Clear();
            pendingTexts.AddRange(canvas.texts);
            textsDirty = true;
        }

        protected virtual void LateUpdate()
        {
            if (!textsDirty) return;
            textsDirty = false;
            SyncTexts(pendingTexts);
        }

        void SyncTexts(List<GdCanvas.TextCmd> cmds)
        {
            for (int i = 0; i < cmds.Count; i++)
            {
                Text t = i < pool.Count ? pool[i] : null;
                if (t == null)
                {
                    var go = new GameObject("txt", typeof(RectTransform));
                    go.transform.SetParent(transform, false);
                    t = go.AddComponent<Text>();
                    t.raycastTarget = false;
                    t.supportRichText = false;
                    t.horizontalOverflow = HorizontalWrapMode.Overflow;
                    t.verticalOverflow = VerticalWrapMode.Overflow;
                    t.alignment = TextAnchor.UpperLeft;
                    var rt = t.rectTransform;
                    rt.anchorMin = rt.anchorMax = new Vector2(0, 1);
                    rt.pivot = new Vector2(0, 1);
                    rt.sizeDelta = new Vector2(10, 10);
                    pool.Add(t);
                }
                if (!t.gameObject.activeSelf) t.gameObject.SetActive(true);
                var c = cmds[i];
                t.font = c.font.font;
                t.fontStyle = c.font.bold ? FontStyle.Bold : FontStyle.Normal;
                t.fontSize = c.fsize;
                t.color = c.color;
                if (t.text != c.text) t.text = c.text;
                float ascent = c.fsize * 0.86f;
                var r = t.rectTransform;
                r.anchoredPosition = new Vector2(c.pos.x, -(c.pos.y - ascent * c.scale.y));
                r.localRotation = Quaternion.Euler(0, 0, -c.rotDeg);
                r.localScale = new Vector3(c.scale.x, c.scale.y, 1f);
            }
            for (int i = cmds.Count; i < pool.Count; i++)
                if (pool[i] != null && pool[i].gameObject.activeSelf) pool[i].gameObject.SetActive(false);
        }
    }
}