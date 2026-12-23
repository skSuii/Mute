using System;
using System.Collections.Generic;
using UnityEngine;

namespace Mute
{
    /// <summary>窗外天气（对应 Godot 的 窗外天气.gd）：四季 13 种天气 + 现实时间天色 + 闪电。设计稿 320×272。</summary>
    public class WindowWeather : PainterGraphic
    {
        public const float W = 320f, H = 272f, GROUND_Y = 220f, TREE_X = 242f, TREE_Y = 224f;

        public string weather_id = "spring_sun";
        float _t;
        public float flash;
        public bool active = true;
        public bool real_time = true;
        public float debug_hour = -1f;
        public Dictionary<string, object> rt = new Dictionary<string, object>();
        float _rt_day_k = 1f, _rt_tw, _rt_night_w, _rt_dl = 1f; // _rt_dl：0 夜 ~ 1 正午的连续日光强度（清晨/午后渐弱）

        public Dictionary<string, object> WEATHERS = new Dictionary<string, object>();
        public List<object> SEASON_ORDER = new List<object>();
        public string[][] PALETTES = new string[][]
        {
            new[]{"#9EC9BC","#7FB49F","#A6D592","#84BA78","#8A6250","#F6A9C6","#FBD3E2","#E687AC"},
            new[]{"#7FB6C9","#5E9F97","#86CB7C","#66AB60","#7A5A48","#57AD66","#8FD481","#3F8C55"},
            new[]{"#C9A48F","#B88A6E","#D9B36C","#BD9256","#7E5A48","#E88A45","#F5B95B","#C46C33"},
            new[]{"#C9D6E6","#AEBDD2","#F2F6FB","#D7E2EF","#7E6C78","#F7FAFF","#FFFFFF","#DCE7F3"},
        };

        public WindowWeather() { } // Unity 会忽略 MonoBehaviour 构造函数体
        void Awake() { InitData(); }
        void InitData()
        {
            if (WEATHERS.Count > 0) return;
            AddWeather("spring_sun", 0, "春暖花开", "#6FC3EE", "#A9E0F8", "#FBEAC8", 0f, "petals", 14f, false, "none", "#FFE3B0", 0.44f, 2);
            AddWeather("spring_drizzle", 0, "毛毛雨", "#9FB6CC", "#BCCBDB", "#DCE3E8", 0.42f, "drizzle", 12f, false, "drops", "#D5DDE8", 0.26f, 0);
            AddWeather("spring_rain", 0, "淅沥春雨", "#7E96B4", "#9CB2CB", "#C7D3DE", 0.55f, "rain", 24f, false, "drops", "#C2CEE0", 0.22f, 0);
            AddWeather("summer_sun", 1, "盛夏晴空", "#3FA8EA", "#83D1F7", "#D9F3FF", 0f, "none", 6f, false, "none", "#FFE9B8", 0.52f, 2);
            AddWeather("summer_thunder", 1, "雷阵雨", "#3D445E", "#59627F", "#8B93A8", 0.72f, "heavy_rain", 46f, true, "heavy", "#9EAECE", 0.16f, 0);
            AddWeather("summer_typhoon", 1, "刮台风", "#2F3A50", "#47566F", "#6E7E92", 0.85f, "typhoon_rain", 240f, true, "heavy", "#8C9BB8", 0.14f, 0);
            AddWeather("summer_hail", 1, "下冰雹", "#566478", "#7A889C", "#A9B6C4", 0.62f, "hail", 30f, false, "drops", "#B8C6DA", 0.20f, 0);
            AddWeather("autumn_sun", 2, "秋高气爽", "#6BB3E0", "#F2C98B", "#FBE6BE", 0f, "leaves", 22f, false, "none", "#FFD9A0", 0.44f, 3);
            AddWeather("autumn_wind", 2, "秋风落叶", "#8C9BAE", "#C9B08E", "#E6D2AF", 0.25f, "wind_leaves", 150f, false, "none", "#F0D8B8", 0.32f, 0);
            AddWeather("autumn_rain", 2, "秋雨绵绵", "#7F8AA0", "#9DA6B6", "#C6C8CE", 0.55f, "drizzle", 18f, false, "drops", "#C6CCD8", 0.2f, 0);
            AddWeather("winter_snow", 3, "飘雪", "#9FB4CE", "#C5D5E8", "#EAF1F8", 0.18f, "snow", 12f, false, "frost", "#E6F0FF", 0.36f, 0);
            AddWeather("winter_blizzard", 3, "暴风雪", "#6E7F99", "#97A7BD", "#C4D0DF", 0.55f, "blizzard", 190f, false, "frost", "#C9D8EE", 0.24f, 0);
            AddWeather("winter_sleet", 3, "雨夹雪", "#8C9BB0", "#AEBBCB", "#D3DBE4", 0.48f, "sleet", 30f, false, "sleet", "#D2DDEC", 0.26f, 0);
            SEASON_ORDER.Add(new Dictionary<string, object> { { "label", "春" }, { "ids", new List<object> { "spring_sun", "spring_drizzle", "spring_rain" } } });
            SEASON_ORDER.Add(new Dictionary<string, object> { { "label", "夏" }, { "ids", new List<object> { "summer_sun", "summer_thunder", "summer_typhoon", "summer_hail" } } });
            SEASON_ORDER.Add(new Dictionary<string, object> { { "label", "秋" }, { "ids", new List<object> { "autumn_sun", "autumn_wind", "autumn_rain" } } });
            SEASON_ORDER.Add(new Dictionary<string, object> { { "label", "冬" }, { "ids", new List<object> { "winter_snow", "winter_blizzard", "winter_sleet" } } });
            UpdateRealTime();
            set_weather(weather_id);
        }

        void AddWeather(string id, int season, string name, string s0, string s1, string s2, float gloom, string type, float wind, bool lightning, string glass, string lcol, float lenergy, int sun)
        {
            WEATHERS[id] = new Dictionary<string, object>
            {
                {"season",(double)season},{"name",name},{"sky",new List<object>{s0,s1,s2}},{"gloom",(double)gloom},{"type",type},{"wind",(double)wind},
                {"lightning",lightning},{"glass",glass},{"lcol",lcol},{"lenergy",(double)lenergy},{"sun",(double)sun}
            };
        }

        public void set_weather(string id) { if (WEATHERS.ContainsKey(id)) weather_id = id; }
        public Dictionary<string, object> current_meta() => (Dictionary<string, object>)WEATHERS[weather_id];
        public void set_clock_override(float hours) { debug_hour = hours; real_time = false; UpdateRealTime(); }
        public void clear_clock_override() { debug_hour = -1f; real_time = true; }
        public Dictionary<string, object> real_time_meta() => rt;
        public float WeatherLEnergy() => MiniJson.Num(current_meta(), "lenergy", 0.3f);
        public Color WeatherLightColor() => Us.Hex(MiniJson.Str(current_meta(), "lcol", "#FFE9B8"));

        static float Hash(float i) { float x = Mathf.Sin(i * 127.1f + 311.7f) * 43758.5453f; return x - Mathf.Floor(x); }

        void UpdateRealTime()
        {
            float hour = debug_hour >= 0f ? debug_hour : (DateTime.Now.Hour + DateTime.Now.Minute / 60f + DateTime.Now.Second / 3600f);
            float t24 = Us.Fposmod(hour, 24f);
            float alt = Mathf.Cos((t24 - 12f) / 12f * Mathf.PI);
            float day_k = Us.SmoothStep(-0.12f, 0.24f, alt);
            float tw = Mathf.Clamp01(1f - Mathf.Abs(alt + 0.05f) / 0.24f);
            float night_w = Mathf.Clamp01((1f - day_k) * (1f - tw * 0.72f));
            // 连续日光强度：夜里 0，清晨/黄昏很弱，正午最高（一整天平滑变化，而不是整天都是 1）
            float dl = Us.SmoothStep(-0.08f, 0.88f, alt);
            _rt_day_k = day_k; _rt_tw = tw; _rt_night_w = night_w; _rt_dl = dl;
            int hh = ((int)Math.Floor(t24)) % 24; int mm = (int)Math.Floor((t24 - Mathf.Floor(t24)) * 60f);
            rt = new Dictionary<string, object>
            {
                {"hour",(double)t24},{"hh",(double)hh},{"mm",(double)mm},{"clock",string.Format("{0:00}:{1:00}", hh, mm)},
                {"phase",Phase(t24)},{"pm",t24 >= 12f},{"alt",(double)alt},{"day_k",(double)day_k},{"tw",(double)tw},{"night_w",(double)night_w},{"dl",(double)dl},{"is_night",alt < -0.12f}
            };
        }
        static string Phase(float h)
        {
            if (h < 4.5f) return "深夜";
            if (h < 6.2f) return "拂晓";
            if (h < 8.5f) return "清晨";
            if (h < 11f) return "上午";
            if (h < 13.5f) return "正午";
            if (h < 16.8f) return "午后";
            if (h < 18.6f) return "黄昏";
            if (h < 20f) return "入夜";
            return "夜晚";
        }

        void Update()
        {
            if (!active) return;
            float dt = Time.deltaTime;
            _t += dt;
            if (debug_hour < 0f) UpdateRealTime();
            var m = current_meta();
            flash = 0f;
            if (MiniJson.Bool(m, "lightning"))
            {
                float slot = Mathf.Floor(_t * 1.6f);
                float ph = Us.Fposmod(_t * 1.6f, 1f);
                if (Hash(slot * 7f + 3f) < 0.62f && ph < 0.18f) flash = 1f - ph / 0.18f;
            }
            SetVerticesDirty();
        }

        static Color HC(string s) => Us.Hex(s);
        Color[] _RtSky(Dictionary<string, object> m)
        {
            var sky = (List<object>)m["sky"];
            Color d0 = HC((string)sky[0]), d1 = HC((string)sky[1]), d2 = HC((string)sky[2]);
            float gloom = MiniJson.Num(m, "gloom");
            Color[] day = { d0, d1, d2 };
            float k = 0.20f + gloom * 0.26f;
            Color[] night = { Color.Lerp(HC("#0A1029"), Darken(d0, 0.5f), k), Color.Lerp(HC("#141E3E"), Darken(d1, 0.5f), k), Color.Lerp(HC("#26325A"), Darken(d2, 0.45f), k) };
            bool pm = rt.TryGetValue("pm", out var pmv) && pmv is bool b && b;
            Color[] tw_cols = pm ? new[] { HC("#4A4E93"), HC("#F08A72"), HC("#FFD08E") } : new[] { HC("#66559A"), HC("#F28FA6"), HC("#FFCB96") };
            if (gloom > 0.4f)
            {
                tw_cols[0] = Color.Lerp(tw_cols[0], HC("#3A4668"), 0.5f);
                tw_cols[1] = Color.Lerp(tw_cols[1], HC("#7A7F9C"), 0.45f);
                tw_cols[2] = Color.Lerp(tw_cols[2], HC("#A8A6B8"), 0.30f);
            }
            var o = new Color[3];
            for (int i = 0; i < 3; i++) { var c = Color.Lerp(night[i], day[i], _rt_day_k); o[i] = Color.Lerp(c, tw_cols[i], _rt_tw * (0.86f - gloom * 0.30f)); }
            return o;
        }
        static Color Darken(Color c, float k) => c * (1f - k);

        void Ellipse(GdCanvas c, Vector2 center, float rx, float ry, Color col)
        {
            // 用多边形近似椭圆
            var pts = new Vector2[24];
            for (int i = 0; i < 24; i++) { float a = i / 24f * Mathf.PI * 2f; pts[i] = center + new Vector2(Mathf.Cos(a) * rx, Mathf.Sin(a) * ry); }
            c.ColoredPolygon(pts, col);
        }

        protected override void Draw(GdCanvas c)
        {
            if (atlas == null || c.size.x < 2f) return;
            float sc = c.size.x / W;
            c.SetBase(Vector2.zero, 0f, new Vector2(sc, sc));
            var m = current_meta();
            string type = MiniJson.Str(m, "type", "none");
            int season = (int)MiniJson.Num(m, "season");
            float wind = MiniJson.Num(m, "wind");
            float gloom = MiniJson.Num(m, "gloom");
                        int sun = (int)MiniJson.Num(m, "sun");
            float t = _t;
            var sky = _RtSky(m);

            // 天空三段渐变
            const int BANDS = 16;
            for (int i = 0; i < BANDS; i++)
            {
                float u0 = i / (float)BANDS, u1 = (i + 1) / (float)BANDS;
                Color col = u0 < 0.5f ? Color.Lerp(sky[0], sky[1], u0 * 2f) : Color.Lerp(sky[1], sky[2], (u0 - 0.5f) * 2f);
                c.Rect(0, u0 * H, W, (u1 - u0) * H + 1f, col);
            }

            // 星 / 日 / 月
            bool isNight = rt.TryGetValue("is_night", out var nv) && nv is bool nb && nb;
            float h24 = MiniJson.Num(rt, "hour", 12f);
            if (isNight && gloom < 0.5f)
            {
                for (int i = 0; i < 22; i++)
                {
                    float sx = Hash(i * 3.1f + 1f) * W, sy = Hash(i * 7.7f + 2f) * 150f;
                    float tw0 = 0.5f + 0.5f * Mathf.Sin(t * 2f + i);
                    c.Rect(sx, sy, 1.6f, 1.6f, new Color(1f, 0.97f, 0.9f, (0.25f + 0.5f * tw0) * _rt_night_w));
                }
                // 月亮：18:00 → 6:00 从左到右划过天空
                float mn = h24 >= 18f ? h24 - 18f : h24 + 6f;
                float mu = Mathf.Clamp01(mn / 12f);
                float mx = 70f + mu * 190f, my = 64f - Mathf.Sin(mu * Mathf.PI) * 28f;
                c.Circle(new Vector2(mx, my), 22f, new Color(1f, 0.96f, 0.82f, 0.22f * _rt_night_w));
                c.Circle(new Vector2(mx, my), 15f, Us.A(Us.Hex("#FFF3C8"), 0.92f * _rt_night_w));
                c.Circle(new Vector2(mx + 6f, my - 3f), 12.5f, Us.A(sky[0], 0.95f));
            }
            else if (sun > 0)
            {
                // 太阳：6:00 → 18:00 从左边升到中间再到右边落下
                float su = Mathf.Clamp01((h24 - 6f) / 12f);
                float sx = 58f + su * 200f, sy = 66f - Mathf.Sin(su * Mathf.PI) * 34f;
                Color sc0 = season == 2 ? Us.Hex("#FFE9B0") : Us.Hex("#FFF2C2");
                float pulse = 1f + 0.04f * Mathf.Sin(t * 1.7f);
                c.Circle(new Vector2(sx, sy), 34f * pulse, Us.A(sc0, 0.28f));
                c.Circle(new Vector2(sx, sy), 22f * pulse, Us.A(sc0, 0.55f));
                c.Circle(new Vector2(sx, sy), 14f, Us.A(Us.Hex("#FFF7DC"), 0.95f));
            }

            // 云
            int clouds = (type == "none" || type == "petals" || type == "leaves") ? 4 : (type == "typhoon_rain" || type == "blizzard" ? 7 : 6);
            for (int i = 0; i < clouds; i++)
            {
                float rate = type == "typhoon_rain" ? 26f : (type == "blizzard" ? 16f : 4.5f);
                float cw = 46f + Hash(i * 5.3f) * 50f;
                float cx = Us.Fposmod(Hash(i * 2.7f + 0.3f) * (W + 120f) + t * rate * (0.6f + Hash(i * 1.9f)), W + 140f) - 70f - (type == "typhoon_rain" || type == "blizzard" ? 40f : 0f);
                float cy = 34f + Hash(i * 9.1f + 0.7f) * 62f;
                Color cc = Color.Lerp(sky[1], Color.white, 0.55f); cc.a = type == "none" ? 0.72f : 0.8f;
                cc = Color.Lerp(cc, Us.Hex("#8E97A8"), gloom * 0.55f);
                Ellipse(c, new Vector2(cx, cy), cw * 0.55f, 10f, cc);
                Ellipse(c, new Vector2(cx - cw * 0.24f, cy + 2f), cw * 0.30f, 8f, cc);
                Ellipse(c, new Vector2(cx + cw * 0.22f, cy + 1f), cw * 0.33f, 9f, cc);
                Ellipse(c, new Vector2(cx + 2f, cy - 6f), cw * 0.28f, 9f, cc);
            }

            var pal = PALETTES[season];
            Color farC = Color.Lerp(HC(pal[0]), HC("#5A667C"), gloom * 0.6f);
            Color midC = Color.Lerp(HC(pal[1]), HC("#5A667C"), gloom * 0.6f);
            Color gnd = Color.Lerp(HC(pal[2]), HC("#5A667C"), gloom * 0.45f);
            Color gndD = Color.Lerp(HC(pal[3]), HC("#5A667C"), gloom * 0.45f);
            // 远山 / 近山
            Ellipse(c, new Vector2(70f, GROUND_Y + 14f), 120f, 54f, farC);
            Ellipse(c, new Vector2(210f, GROUND_Y + 18f), 150f, 40f, farC);
            Ellipse(c, new Vector2(120f, GROUND_Y + 30f), 120f, 34f, midC);
            Ellipse(c, new Vector2(286f, GROUND_Y + 26f), 90f, 30f, midC);
            // 地面
            c.Rect(0, GROUND_Y, W, H - GROUND_Y, gnd);
            c.Rect(0, GROUND_Y + 26f, W, H - GROUND_Y - 26f, gndD);

            // 树
            float tx = TREE_X, ty = TREE_Y;
            Color trunk = HC(pal[4]), leaf = HC(pal[5]), leafL = HC(pal[6]), leafD = HC(pal[7]);
            trunk = Color.Lerp(trunk, HC("#5A667C"), gloom * 0.5f); leaf = Color.Lerp(leaf, HC("#5A667C"), gloom * 0.5f);
            float sway = Mathf.Sin(t * (1.2f + wind * 0.02f)) * (0.06f + Mathf.Min(wind, 80f) * 0.0022f) + Mathf.Sin(t * 2.3f) * 0.015f;
            c.Rect(tx - 5f, ty - 46f, 10f, 52f, trunk);
            c.Rect(tx - 2f, ty - 58f, 4f, 16f, trunk);
            Vector2 crown = new Vector2(tx + sway * 30f, ty - 66f + Mathf.Abs(sway) * -16f);
            if (season == 3)
            {
                // 冬：光秃树枝 + 积雪
                c.Line(new Vector2(tx, ty - 44f), new Vector2(tx - 20f, ty - 70f), trunk, 4f);
                c.Line(new Vector2(tx, ty - 44f), new Vector2(tx + 20f, ty - 72f), trunk, 4f);
                c.Line(new Vector2(tx - 12f, ty - 60f), new Vector2(tx - 26f, ty - 62f), trunk, 3f);
                c.Line(new Vector2(tx + 12f, ty - 60f), new Vector2(tx + 28f, ty - 62f), trunk, 3f);
                c.Rect(tx - 24f, ty - 70f, 16f, 5f, HC("#FFFFFF"));
                c.Rect(tx + 14f, ty - 74f, 16f, 5f, HC("#FFFFFF"));
            }
            else
            {
                Ellipse(c, crown + new Vector2(0, 6f), 30f, 26f, leafD);
                Ellipse(c, crown + new Vector2(-12f, -4f), 22f, 20f, leaf);
                Ellipse(c, crown + new Vector2(14f, -2f), 20f, 18f, leaf);
                Ellipse(c, crown + new Vector2(-4f, -14f), 18f, 15f, leafL);
            }

            // 天气粒子
            DrawParticles(c, type, wind, t);

            // 闪电白闪
            if (flash > 0.01f) c.Rect(0, 0, W, H, new Color(1f, 1f, 0.95f, flash * 0.62f));
            // 全天按连续日光强度 dl 平滑压暗：正午最亮，清晨/黄昏/夜里逐级变暗
            float dayDim = 1f - _rt_dl;
            if (dayDim > 0.01f) c.Rect(0, 0, W, H, new Color(0.10f, 0.12f, 0.26f, dayDim * 0.46f));
            // 夜晚再叠一层深蓝夜色
            if (_rt_night_w > 0.01f) c.Rect(0, 0, W, H, new Color(0.04f, 0.06f, 0.18f, _rt_night_w * 0.52f));
            if (gloom > 0.01f) c.Rect(0, 0, W, H, new Color(0.28f, 0.33f, 0.42f, gloom * 0.22f));

            // 玻璃层：反光 + 雨打玻璃的落点水花/涟漪 + 滑落的水痕 + 霜花（画在天气之上，模拟窗玻璃）
            DrawGlass(c, type, wind, t, gloom);

            c.ResetTransform();
        }

        // =====================================================================
        // 窗玻璃效果：窗外的雨/雪落在玻璃上有反馈（撞击亮斑、扩散涟漪、溅起水珠、滑落水痕）
        // 设计坐标 320×272；颜色/透明度随昼夜（_rt_dl）与天气强度变化
        // =====================================================================
        void DrawGlass(GdCanvas c, string type, float wind, float t, float gloom)
        {
            float lum = 0.60f + 0.40f * _rt_dl + flash * 0.45f; // 夜间反光减弱，但仍能看到玻璃轮廓；闪电时玻璃整体被照亮
            Color cool = new Color(0.86f, 0.93f, 1f);
            bool wet = type == "drizzle" || type == "rain" || type == "heavy_rain" || type == "typhoon_rain" || type == "sleet" || type == "hail";
            bool frost = type == "snow" || type == "blizzard";

            // ---------- 1. 玻璃本体：斜向反光带 + 四边玻璃厚度高光 ----------
            c.Line(new Vector2(58f, 0f), new Vector2(0f, 102f), new Color(1f, 1f, 1f, 0.06f * lum + 0.015f), 20f);
            c.Line(new Vector2(84f, 0f), new Vector2(0f, 150f), new Color(1f, 1f, 1f, 0.045f * lum), 7f);
            c.Line(new Vector2(40f, 0f), new Vector2(0f, 72f), new Color(1f, 1f, 1f, 0.035f * lum), 3f);
            // 左上与右上角的斜切反光
            c.ColoredPolygon(new[] { new Vector2(0f, 0f), new Vector2(34f, 0f), new Vector2(0f, 26f) }, new Color(1f, 1f, 1f, 0.06f * lum));
            c.ColoredPolygon(new[] { new Vector2(W, 0f), new Vector2(W - 34f, 0f), new Vector2(W, 26f) }, new Color(1f, 1f, 1f, 0.055f * lum));
            // 玻璃四边：上/左亮边，右/下暗边 + 内侧一道细高光
            c.Rect(0f, 0f, W, 2.2f, new Color(1f, 1f, 1f, 0.15f * lum));
            c.Rect(0f, 0f, 2.2f, H, new Color(1f, 1f, 1f, 0.08f * lum));
            c.Rect(W - 2.2f, 0f, 2.2f, H, new Color(1f, 1f, 1f, 0.05f * lum));
            c.Rect(0f, H - 2.6f, W, 2.6f, new Color(0.05f, 0.07f, 0.16f, 0.22f));
            c.Rect(4.5f, 4.5f, W - 9f, 1f, new Color(1f, 1f, 1f, 0.07f * lum));

            // ---------- 2. 晴天/无雨的玻璃：缓慢扫过的一道柔光 ----------
            if (!wet && !frost)
            {
                float sweep = Us.Fposmod(t * 0.045f, 1f);
                float bx = Mathf.Lerp(-40f, W + 30f, sweep);
                c.Line(new Vector2(bx, 0f), new Vector2(bx - 34f, 92f), new Color(1f, 1f, 1f, 0.045f * lum), 16f);
                c.Line(new Vector2(bx + 10f, 0f), new Vector2(bx - 24f, 92f), new Color(1f, 1f, 1f, 0.03f * lum), 5f);
            }

            if (wet)
            {
                // ---------- 3. 附着在玻璃上的细密水汽珠（会随时间轻轻闪烁） ----------
                int beads = type == "drizzle" ? 22 : type == "rain" ? 34 : type == "heavy_rain" ? 48 : type == "typhoon_rain" ? 54 : type == "hail" ? 28 : 24;
                for (int i = 0; i < beads; i++)
                {
                    float bx = Hash(i * 4.13f + 9.1f) * W;
                    float by = 5f + Hash(i * 7.77f + 3.3f) * (H - 10f);
                    float br = 0.7f + Hash(i * 2.9f + 1.1f) * ((type == "heavy_rain" || type == "typhoon_rain") ? 2.1f : 1.6f);
                    float tw = 0.52f + 0.48f * Mathf.Sin(t * (1.1f + Hash(i * 1.37f + 0.2f) * 1.9f) + i * 2.3f);
                    c.Circle(new Vector2(bx, by), br, new Color(cool.r, cool.g, cool.b, 0.26f * tw * lum + 0.05f), 10);
                    if (br > 1.2f)
                        c.Circle(new Vector2(bx - br * 0.34f, by - br * 0.34f), br * 0.36f, new Color(1f, 1f, 1f, 0.38f * tw * lum), 8);
                }

                // ---------- 4. 雨点打在玻璃上：撞击亮斑 + 扩散涟漪 + 溅起的小水珠 ----------
                int impacts; float rate, maxR; bool isHail = type == "hail";
                switch (type)
                {
                    case "drizzle": impacts = 7; rate = 1.6f; maxR = 6.5f; break;
                    case "rain": impacts = 12; rate = 2.3f; maxR = 9.5f; break;
                    case "heavy_rain": impacts = 18; rate = 3.1f; maxR = 11f; break;
                    case "typhoon_rain": impacts = 24; rate = 3.8f; maxR = 11.5f; break;
                    case "hail": impacts = 13; rate = 3.4f; maxR = 15f; break;
                    default: impacts = 7; rate = 1.9f; maxR = 8.5f; break; // sleet
                }
                for (int i = 0; i < impacts; i++)
                {
                    float seed = i * 17.31f + 5.7f;
                    float rt = rate * (0.72f + 0.56f * Hash(seed + 0.3f));
                    float tt = t * rt + Hash(seed + 1.9f);
                    float cyc = Mathf.Floor(tt); float k = tt - cyc; // k: 0 刚撞上 → 1 涟漪消失
                    float cx = 8f + (W - 16f) * Hash(seed + cyc * 3.713f + 0.11f);
                    float cy2 = 7f + (H - 14f) * Hash(seed * 2.3f + cyc * 7.137f + 0.47f);
                    Vector2 ctr = new Vector2(cx, cy2);
                    float fade = 1f - k;

                    // 扩散的涟漪圆环（外圈 + 内圈余波）
                    float rr = 1.6f + maxR * (1f - fade * fade);
                    c.Arc(ctr, rr, 0f, Mathf.PI * 2f, 14, new Color(0.88f, 0.95f, 1f, 0.54f * fade * fade * lum), 1.05f);
                    if (k > 0.14f)
                        c.Arc(ctr, rr * 0.60f, 0f, Mathf.PI * 2f, 10, new Color(0.88f, 0.95f, 1f, 0.24f * fade * fade * lum), 0.8f);

                    // 撞击瞬间的亮斑与光晕
                    if (k < 0.22f)
                    {
                        float b = 1f - k / 0.22f;
                        c.Circle(ctr, 2.0f + (isHail ? 4.6f : 3.6f) * b, new Color(cool.r, cool.g, cool.b, 0.18f * b * lum), 12);
                        c.Circle(ctr, 1.1f + (isHail ? 1.9f : 1.5f) * b, new Color(1f, 1f, 1f, 0.85f * b * lum), 10);
                    }

                    // 溅起的小水珠（冰雹更大更猛）
                    if (k < 0.46f)
                    {
                        float u = k / 0.46f;
                        int drops = isHail ? 4 : 3;
                        for (int j = 0; j < drops; j++)
                        {
                            float ang = -Mathf.PI * 0.5f + (j - (drops - 1) * 0.5f) * 0.62f + (Hash(seed + j * 2.1f + cyc) - 0.5f) * 0.35f;
                            float sp = (isHail ? 25f : 15f) * (0.55f + 0.45f * Hash(seed * 1.3f + j));
                            Vector2 pos = new Vector2(cx + Mathf.Cos(ang) * sp * u, cy2 + Mathf.Sin(ang) * sp * u + (isHail ? 34f : 26f) * u * u);
                            float sr = (isHail ? 1.25f : 0.95f) * (1f - u * 0.45f);
                            c.Circle(pos, sr, new Color(cool.r, cool.g, cool.b, 0.72f * (1f - u) * lum + 0.08f), 8);
                        }
                    }
                }

                // ---------- 5. 滑落的水滴：沿玻璃蜿蜒滑下，拖出一条渐淡水痕 ----------
                if (!isHail)
                {
                    int slides = type == "drizzle" ? 3 : type == "rain" ? 6 : type == "heavy_rain" ? 9 : type == "typhoon_rain" ? 8 : 4;
                    for (int i = 0; i < slides; i++)
                    {
                        float seed = i * 11.73f + 2.9f;
                        float x0 = 11f + (W - 22f) * Hash(seed + 0.7f);
                        float cycLen = type == "drizzle" ? 8.5f : type == "rain" ? 6.2f : type == "heavy_rain" ? 4.6f : type == "typhoon_rain" ? 4.2f : 6.7f;
                        float spd = 0.80f + 0.55f * Hash(seed + 2.1f);
                        float prog = Us.Fposmod(t / cycLen * spd + Hash(seed + 4.4f), 1f);
                        float drift = (type == "typhoon_rain" ? wind * 0.012f : type == "heavy_rain" ? 0.9f : 0.4f) * (prog - 0.5f) * 2f;
                        float wobAmp = 1.6f + Hash(seed + 8.8f) * 1.6f;
                        float phase = i * 1.7f;

                        float p0 = Mathf.Max(0f, prog - 0.15f);
                        const int SEG = 7;
                        Vector2 prev = Vector2.zero;
                        for (int s = 0; s <= SEG; s++)
                        {
                            float p = Mathf.Lerp(p0, prog, s / (float)SEG);
                            Vector2 pt = new Vector2(
                                x0 + drift * (p - 0.5f) * 2f + Mathf.Sin(p * 15.7f + phase) * wobAmp * Mathf.Min(1f, p * 3f),
                                -8f + p * (H + 16f));
                            if (s > 0)
                            {
                                float a = s / (float)SEG; // 0 尾 → 1 头
                                c.Line(prev, pt, new Color(cool.r, cool.g, cool.b, (0.035f + 0.17f * a * a) * lum), 1.5f);
                            }
                            prev = pt;
                        }

                        float headX = x0 + drift * (prog - 0.5f) * 2f + Mathf.Sin(prog * 15.7f + phase) * wobAmp * Mathf.Min(1f, prog * 3f);
                        float headY = -8f + prog * (H + 16f);
                        Vector2 hp = new Vector2(headX, headY);
                        float hr = 1.8f + Hash(seed + 6.6f) * 1.3f;
                        c.Circle(hp, hr * 1.9f, new Color(cool.r, cool.g, cool.b, 0.17f * lum), 12);
                        c.Circle(hp, hr, new Color(0.90f, 0.96f, 1f, 0.78f * lum), 12);
                        c.Circle(new Vector2(headX - hr * 0.35f, headY - hr * 0.35f), hr * 0.38f, new Color(1f, 1f, 1f, 0.88f * lum), 8);
                        c.Circle(new Vector2(headX + hr * 0.5f, headY + hr * 0.55f), hr * 0.45f, new Color(0.10f, 0.16f, 0.32f, 0.20f * lum), 8);
                    }
                }
            }

            // ---------- 6. 雪天：玻璃四角霜花 + 边缘结霜 ----------
            if (frost)
            {
                float fa = 0.55f + gloom * 0.12f;
                Color fc = new Color(0.94f, 0.97f, 1f, Mathf.Min(0.85f, fa));
                c.ColoredPolygon(new[] { new Vector2(0f, 0f), new Vector2(62f, 0f), new Vector2(40f, 14f), new Vector2(0f, 52f) }, fc);
                c.ColoredPolygon(new[] { new Vector2(W, 0f), new Vector2(W - 52f, 0f), new Vector2(W - 32f, 14f), new Vector2(W, 42f) }, new Color(0.94f, 0.97f, 1f, fa * 0.9f));
                c.ColoredPolygon(new[] { new Vector2(0f, H), new Vector2(46f, H), new Vector2(24f, H - 16f), new Vector2(0f, H - 42f) }, new Color(0.94f, 0.97f, 1f, fa * 0.85f));
                c.ColoredPolygon(new[] { new Vector2(W, H), new Vector2(W - 40f, H), new Vector2(W - 22f, H - 14f), new Vector2(W, H - 38f) }, new Color(0.94f, 0.97f, 1f, fa * 0.8f));
                c.Rect(0f, 0f, W, 3f, new Color(0.92f, 0.96f, 1f, 0.45f * lum + 0.1f));
                c.Rect(0f, 0f, 3f, H, new Color(0.92f, 0.96f, 1f, 0.26f * lum + 0.06f));
                c.Rect(0f, H - 3f, W, 3f, new Color(0.92f, 0.96f, 1f, 0.32f));
                // 冰晶小星
                for (int i = 0; i < 12; i++)
                {
                    float kx = i < 6 ? 8f + Hash(i * 3.7f + 1f) * 46f : W - 8f - Hash(i * 3.7f + 1f) * 46f;
                    float ky = (i % 3 == 0) ? 6f + Hash(i * 5.3f + 2f) * 26f : H - 6f - Hash(i * 5.3f + 2f) * 26f;
                    float ks = 2.2f + Hash(i * 7.9f) * 2.2f;
                    float ka = 0.38f + 0.22f * Mathf.Sin(t * 0.9f + i);
                    Color kc = new Color(1f, 1f, 1f, ka * lum);
                    c.Line(new Vector2(kx - ks, ky), new Vector2(kx + ks, ky), kc, 1f);
                    c.Line(new Vector2(kx, ky - ks), new Vector2(kx, ky + ks), kc, 1f);
                    c.Line(new Vector2(kx - ks * 0.6f, ky - ks * 0.6f), new Vector2(kx + ks * 0.6f, ky + ks * 0.6f), kc, 0.8f);
                    c.Line(new Vector2(kx - ks * 0.6f, ky + ks * 0.6f), new Vector2(kx + ks * 0.6f, ky - ks * 0.6f), kc, 0.8f);
                }
            }
        }

        void DrawParticles(GdCanvas c, string type, float wind, float t)
        {
            switch (type)
            {
                case "petals":
                    for (int i = 0; i < 16; i++)
                    {
                        float x = Us.Fposmod(Hash(i * 3.3f) * 380f + t * (wind + 8f), 360f) - 20f + Mathf.Sin(t * 1.3f + i) * 12f;
                        float y = Us.Fposmod(Hash(i * 7.1f + 1f) * H + t * (10f + Hash(i * 2f) * 10f), H);
                        c.Rect(x, y, 5f, 3.5f, new Color(0.98f, 0.72f, 0.82f, 0.85f));
                    }
                    break;
                case "drizzle":
                    for (int i = 0; i < 22; i++)
                    {
                        float x = Us.Fposmod(Hash(i * 5.2f) * (W + 40f) + t * wind * 0.6f - t * 30f, W + 40f) - 20f;
                        float y = Us.Fposmod(Hash(i * 3.8f + 2f) * H + t * 130f, H);
                        c.Line(new Vector2(x, y), new Vector2(x + wind * 0.08f, y + 9f), new Color(0.78f, 0.86f, 0.95f, 0.55f), 1.3f);
                    }
                    break;
                case "rain":
                case "heavy_rain":
                case "typhoon_rain":
                case "sleet":
                {
                    int n = type == "rain" ? 30 : type == "heavy_rain" ? 46 : type == "typhoon_rain" ? 64 : 24;
                    float sp = type == "typhoon_rain" ? 330f : type == "heavy_rain" ? 260f : 190f;
                    float len = type == "typhoon_rain" ? 26f : 16f;
                    float sl = type == "typhoon_rain" ? 0.75f : type == "heavy_rain" ? 0.32f : 0.16f;
                    for (int i = 0; i < n; i++)
                    {
                        float x = Us.Fposmod(Hash(i * 5.2f) * (W + 120f) + t * wind * 2.2f, W + 120f) - 60f;
                        float y = Us.Fposmod(Hash(i * 3.8f + 2f) * H + t * sp * (0.8f + Hash(i * 1.4f) * 0.4f), H);
                        float l = len * (0.7f + Hash(i * 9.3f) * 0.6f);
                        c.Line(new Vector2(x, y), new Vector2(x + sl * l, y + l), new Color(0.78f, 0.86f, 0.96f, type == "rain" ? 0.6f : 0.72f), type == "typhoon_rain" ? 1.8f : 1.5f);
                    }
                    if (type == "sleet")
                        for (int i = 0; i < 14; i++)
                        {
                            float x = Us.Fposmod(Hash(i * 5.9f + 4f) * (W + 60f) + t * wind * 1.4f, W + 60f) - 30f;
                            float y = Us.Fposmod(Hash(i * 4.8f + 1f) * H + t * 55f, H);
                            c.Circle(new Vector2(x, y), 2.2f, new Color(1f, 1f, 1f, 0.85f));
                        }
                    break;
                }
                case "hail":
                    for (int i = 0; i < 26; i++)
                    {
                        float x = Us.Fposmod(Hash(i * 5.2f) * (W + 80f) + t * wind * 1.5f, W + 80f) - 40f;
                        float y = Us.Fposmod(Hash(i * 3.8f + 2f) * H + t * 280f, H);
                        c.Circle(new Vector2(x, y), 3.2f, new Color(0.9f, 0.96f, 1f, 0.9f));
                        c.Circle(new Vector2(x - 1f, y - 1f), 1.3f, new Color(1f, 1f, 1f, 0.95f));
                    }
                    break;
                case "leaves":
                case "wind_leaves":
                {
                    int n = type == "wind_leaves" ? 34 : 14;
                    for (int i = 0; i < n; i++)
                    {
                        float rate = (wind * 1.6f + 20f);
                        float x = Us.Fposmod(Hash(i * 3.3f) * 400f + t * rate, W + 80f) - 40f;
                        float y = Us.Fposmod(Hash(i * 7.1f + 1f) * H + t * (28f + Hash(i * 2f) * 26f) + Mathf.Sin(t * 2f + i) * 8f, H);
                        Color lc = (i % 3 == 0) ? Us.Hex("#E88A45") : ((i % 3 == 1) ? Us.Hex("#F5B95B") : Us.Hex("#C46C33"));
                        lc.a = 0.9f;
                        c.Rect(x, y, 6f, 4f, lc);
                    }
                    if (type == "wind_leaves")
                        for (int i = 0; i < 6; i++)
                        {
                            float x = Us.Fposmod(t * 260f + i * 80f, W + 120f) - 80f;
                            float y = 30f + i * 38f;
                            c.Line(new Vector2(x, y), new Vector2(x + 70f, y - 6f), new Color(1f, 1f, 1f, 0.22f), 1.8f);
                        }
                    break;
                }
                case "snow":
                case "blizzard":
                {
                    int n = type == "blizzard" ? 60 : 34;
                    float sp = type == "blizzard" ? 95f : 42f;
                    for (int i = 0; i < n; i++)
                    {
                        float x = Us.Fposmod(Hash(i * 5.2f) * (W + 100f) + t * wind * (type == "blizzard" ? 2.6f : 0.9f), W + 100f) - 50f + Mathf.Sin(t * 1.6f + i) * 9f;
                        float y = Us.Fposmod(Hash(i * 3.8f + 2f) * H + t * sp * (0.7f + Hash(i * 1.4f) * 0.6f), H);
                        float r = 1.3f + Hash(i * 6.6f) * (type == "blizzard" ? 2.2f : 1.8f);
                        c.Circle(new Vector2(x, y), r, new Color(1f, 1f, 1f, 0.88f));
                    }
                    if (type == "blizzard")
                        for (int i = 0; i < 7; i++)
                        {
                            float x = Us.Fposmod(t * 300f + i * 70f, W + 140f) - 90f;
                            float y = 24f + i * 32f;
                            c.Line(new Vector2(x, y), new Vector2(x + 84f, y - 10f), new Color(1f, 1f, 1f, 0.3f), 2f);
                        }
                    break;
                }
            }
        }
    }
}