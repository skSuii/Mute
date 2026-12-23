using System;
using System.Collections.Generic;
using UnityEngine;

namespace Mute
{
    /// <summary>电视节目（对应 Godot 的 电视节目.gd）：512×384 的 11 个频道 + 开机 / 雪花 / 花屏 / 黑屏 / 换台 / 拨天线 / OSD。</summary>
    public class TvShow : PainterGraphic
    {
        public const float BOOT = 0.7f, MANUAL_STATIC_TIME = 0.24f, SIGNAL_BURST_TIME = 0.42f, OSD_TIME = 1.6f;
        public static readonly string[][] SEGS = {
            new[]{"title","2.8"}, new[]{"static","0.20"}, new[]{"news","4.4"}, new[]{"static","0.18"}, new[]{"weather","3.0"},
            new[]{"static","0.18"}, new[]{"ad","3.2"}, new[]{"static","0.18"}, new[]{"anime","3.0"}, new[]{"static","0.18"},
            new[]{"music","3.6"}, new[]{"static","0.18"}, new[]{"docu","3.8"}, new[]{"static","0.18"}, new[]{"cook","3.4"},
            new[]{"static","0.18"}, new[]{"sport","3.4"}, new[]{"static","0.18"}, new[]{"shop","3.2"}, new[]{"static","0.18"},
            new[]{"bars","1.8"}, new[]{"static","0.22"},
        };
        public static readonly Dictionary<string, string>[] CHANNEL_SEQ = {
            new Dictionary<string,string>{{"num","05"},{"seg","title"},{"name","未刊电视"}},
            new Dictionary<string,string>{{"num","01"},{"seg","news"},{"name","未刊新闻"}},
            new Dictionary<string,string>{{"num","02"},{"seg","weather"},{"name","天气预报"}},
            new Dictionary<string,string>{{"num","03"},{"seg","ad"},{"name","广告时间"}},
            new Dictionary<string,string>{{"num","04"},{"seg","anime"},{"name","动画剧场"}},
            new Dictionary<string,string>{{"num","06"},{"seg","music"},{"name","未刊音乐"}},
            new Dictionary<string,string>{{"num","07"},{"seg","docu"},{"name","山海纪行"}},
            new Dictionary<string,string>{{"num","08"},{"seg","cook"},{"name","深夜食堂"}},
            new Dictionary<string,string>{{"num","09"},{"seg","sport"},{"name","校园体育"}},
            new Dictionary<string,string>{{"num","10"},{"seg","shop"},{"name","电视购物"}},
            new Dictionary<string,string>{{"num","00"},{"seg","bars"},{"name","信号测试"}},
        };
        public static readonly Dictionary<string, string> IDENT_BY_SEG = new Dictionary<string, string> {
            {"title","tv_ident_title"},{"news","tv_ident_news"},{"weather","tv_ident_weather"},{"ad","tv_ident_ad"},{"anime","tv_ident_anime"},
            {"music","tv_ident_anime"},{"docu","tv_ident_weather"},{"cook","tv_ident_ad"},{"sport","tv_ident_news"},{"shop","tv_ident_bars"},{"bars","tv_ident_bars"},
        };
        static readonly string[] TX_NAMES = { "scanlines", "tv_ident_bg", "tv_title_footer", "tv_news_bg", "tv_news_desk", "tv_anchor", "tv_anchor_blink", "tv_news_headline_1", "tv_news_headline_2", "tv_ticker", "tv_weather_bg", "tv_sun", "tv_cloud_big", "tv_cloud_small", "tv_weather_title", "tv_weather_temp", "tv_weather_cond", "tv_weather_info", "tv_weather_days", "tv_ad_bg", "tv_milk", "tv_ad_title", "tv_ad_sub", "tv_ad_price", "tv_cat_bg", "tv_cat_1", "tv_cat_2", "tv_cat_title", "tv_cat_sub", "tv_bars_bg", "tv_bug_news", "tv_bug_weather", "tv_bug_ad", "tv_bug_anime", "tv_bug_bars", "tv_bug_title", "tv_onair", "tv_clock", "title_weikanzai", "title_mute" };

        static readonly Color C_DARK = Us.Hex("0F0C16"), C_INK = Us.Hex("26232D"), C_ROSE = Us.Hex("C2427E");
        FontHandle _font;

        public float _t;
        public float _boot;
        public bool _forced;
        public string _forced_seg = "";
        public float _forced_t;
        public bool _forced_anim;
        public bool _powered = true;
        float _switch_t, _switch_elapsed, _signal_t, _signal_elapsed, _osd_t, _osd_anim, _clock;
        Dictionary<string, string> _osd_channel = new Dictionary<string, string>();
        string _audio_last_seg = "";
        public float Flash; // 供外部读取（未用）

        void Awake() { _font = Fonts.Bold; }
        protected override void OnEnable() { base.OnEnable(); _boot = 0f; _audio_last_seg = ""; if (SoundManager.I != null) SoundManager.I.play_sfx("tv_boot"); SetVerticesDirty(); }

        public float cycle_length() { float s = 0f; foreach (var sg in SEGS) s += float.Parse(sg[1], System.Globalization.CultureInfo.InvariantCulture); return s; }

        Dictionary<string, object> Locate(float t)
        {
            float tt = Us.Fposmod(t, cycle_length()); float acc = 0f;
            foreach (var sg in SEGS)
            {
                float d = float.Parse(sg[1], System.Globalization.CultureInfo.InvariantCulture);
                if (tt < acc + d) return new Dictionary<string, object> { { "id", sg[0] }, { "t", tt - acc }, { "dur", d } };
                acc += d;
            }
            return new Dictionary<string, object> { { "id", SEGS[0][0] }, { "t", 0.0 }, { "dur", 2.8 } };
        }
        float SegDur(string id) { foreach (var sg in SEGS) if (sg[0] == id) return float.Parse(sg[1], System.Globalization.CultureInfo.InvariantCulture); return 1f; }
        float SegStart(string id) { float acc = 0f; foreach (var sg in SEGS) { if (sg[0] == id) return acc; acc += float.Parse(sg[1], System.Globalization.CultureInfo.InvariantCulture); } return 0f; }
        int SeqIndex(string seg) { for (int i = 0; i < CHANNEL_SEQ.Length; i++) if (CHANNEL_SEQ[i]["seg"] == seg) return i; return -1; }

        public Dictionary<string, object> current_state()
        {
            if (!_powered && !_forced) return new Dictionary<string, object> { { "id", "black" }, { "t", 0.0 }, { "dur", 1.0 }, { "off", true } };
            if (_boot < BOOT && !_forced) return new Dictionary<string, object> { { "id", "boot" }, { "t", (double)_boot }, { "dur", (double)BOOT } };
            if (_forced)
            {
                float d = SegDur(_forced_seg);
                return new Dictionary<string, object> { { "id", _forced_seg }, { "t", (double)Us.Fposmod(_forced_t, d) }, { "dur", (double)d } };
            }
            return Locate(_t);
        }
        public string current_id() => (string)current_state()["id"];

        public void force(string seg, float t = 0f, bool animate = false)
        {
            _forced = true; _forced_seg = seg; _forced_t = t; _forced_anim = animate; _boot = BOOT;
            if (seg == "glitch" && SoundManager.I != null) SoundManager.I.play_sfx("tv_glitch");
            SetVerticesDirty();
        }
        public void clear_force() { _forced = false; _audio_last_seg = ""; }
        public void skip_boot() { _boot = BOOT; _audio_last_seg = ""; }
        public void restart()
        {
            _forced = false; _powered = true; _boot = 0f; _t = 0f; _switch_t = 0f; _switch_elapsed = 0f; _signal_t = 0f; _signal_elapsed = 0f;
            _osd_t = 0f; _osd_anim = 0f; _osd_channel.Clear(); _audio_last_seg = "";
            if (SoundManager.I != null) SoundManager.I.play_sfx("tv_boot");
            SetVerticesDirty();
        }
        public Dictionary<string, string> current_channel()
        {
            int idx = SeqIndex(current_id()); if (idx < 0) return new Dictionary<string, string>();
            return new Dictionary<string, string>(CHANNEL_SEQ[idx]);
        }
        public Dictionary<string, string> switch_channel(int dir)
        {
            if (!_powered || dir == 0) return new Dictionary<string, string>();
            string cur = current_id(); _forced = false;
            int ci = SeqIndex(cur); int n = CHANNEL_SEQ.Length; int ni;
            if (ci < 0) ni = dir > 0 ? 0 : n - 1; else ni = ((ci + dir) % n + n) % n;
            var ch = CHANNEL_SEQ[ni];
            _t = SegStart(ch["seg"]); _boot = BOOT; _switch_t = MANUAL_STATIC_TIME; _switch_elapsed = 0f; _signal_t = 0f;
            _osd_channel = new Dictionary<string, string>(ch); _osd_t = OSD_TIME; _osd_anim = 0f;
            if (SoundManager.I != null) SoundManager.I.play_sfx("tv_tune");
            SetVerticesDirty();
            return new Dictionary<string, string>(ch);
        }
        public void signal_burst(float duration = SIGNAL_BURST_TIME)
        {
            if (!_powered || _boot < BOOT || _switch_t > 0f) return;
            _forced = false; _signal_t = Mathf.Max(0.1f, duration); _signal_elapsed = 0f;
            if (SoundManager.I != null) SoundManager.I.play_sfx("tv_signal");
            SetVerticesDirty();
        }
        public void set_power(bool on, bool with_boot = true)
        {
            if (on == _powered) return;
            _powered = on; _forced = false; _switch_t = 0f; _signal_t = 0f; _osd_t = 0f; _osd_anim = 0f;
            _boot = on ? (with_boot ? 0f : BOOT) : BOOT; _audio_last_seg = "";
            if (SoundManager.I != null)
            {
                if (on) { if (with_boot) SoundManager.I.play_sfx("tv_boot"); }
                else SoundManager.I.play_sfx("tv_off");
            }
            SetVerticesDirty();
        }
        public bool is_powered() => _powered;

        public Color get_glow()
        {
            if (!_powered && !_forced) return Us.Hex("14101C");
            if (!_forced && (_switch_t > 0f || _signal_t > 0f)) return Us.Hex("D9D4EC");
            switch (current_id())
            {
                case "title": return Us.Hex("FFD0DD");
                case "news": return Us.Hex("B9C8FF");
                case "weather": return Us.Hex("FFE9BC");
                case "ad": return Us.Hex("FFB7D6");
                case "anime": return Us.Hex("D9C2FF");
                case "music": return Us.Hex("F2B4E0");
                case "docu": return Us.Hex("C4E6D6");
                case "cook": return Us.Hex("FFD6A6");
                case "sport": return Us.Hex("BFE4FF");
                case "shop": return Us.Hex("FFE58E");
                case "bars": return Us.Hex("D6E4F2");
                case "glitch": return Us.Hex("EFE6FF");
                case "black": return Us.Hex("14101C");
                default: return Us.Hex("C9C6E0");
            }
        }

        void UpdateTvAudio()
        {
            float gain = 0f, pitch = 1f;
            if (_forced)
            {
                switch (_forced_seg)
                {
                    case "static": gain = 0.95f; pitch = 0.99f; break;
                    case "glitch": gain = 0.58f; pitch = 0.86f; break;
                    case "boot": gain = 0.62f * Mathf.Clamp01((_forced_t / BOOT - 0.30f) / 0.55f); pitch = 0.94f; break;
                    default: gain = 0f; break;
                }
            }
            else if (!_powered) gain = 0f;
            else if (_boot < BOOT) { gain = 0.62f * Mathf.Clamp01((_boot / BOOT - 0.30f) / 0.55f); pitch = 0.94f; }
            else if (_switch_t > 0f) { gain = 0.95f; pitch = 1.06f; }
            else if (_signal_t > 0f) { gain = 0.92f; pitch = 0.96f; }
            else if ((string)Locate(_t)["id"] == "static") { gain = 0.92f; pitch = 0.99f; }
            if (SoundManager.I != null) SoundManager.I.tv_static_target(gain, pitch);
        }

        void Update()
        {
            float dt = Time.deltaTime;
            _clock += dt;
            if (_osd_t > 0f) { _osd_t = Mathf.Max(0f, _osd_t - dt); _osd_anim += dt; }
            if (_forced) { if (_forced_anim) { _forced_t += dt; SetVerticesDirty(); } UpdateTvAudio(); return; }
            if (!_powered) { UpdateTvAudio(); return; }
            if (_boot < BOOT) { _boot += dt; SetVerticesDirty(); UpdateTvAudio(); return; }
            if (_switch_t > 0f) { _switch_t = Mathf.Max(0f, _switch_t - dt); _switch_elapsed += dt; SetVerticesDirty(); UpdateTvAudio(); return; }
            if (_signal_t > 0f) { _signal_t = Mathf.Max(0f, _signal_t - dt); _signal_elapsed += dt; SetVerticesDirty(); UpdateTvAudio(); return; }
            _t += dt;
            var st = Locate(_t); string id = (string)st["id"]; float stt = Us.Num(st["t"]);
            if (id != _audio_last_seg)
            {
                _audio_last_seg = id;
                if (IDENT_BY_SEG.ContainsKey(id) && stt < 1.0f && SoundManager.I != null) SoundManager.I.play_sfx(IDENT_BY_SEG[id]);
            }
            SetVerticesDirty();
            UpdateTvAudio();
        }

        // ======================= 绘制 =======================
        float EaseOut(float x) => Us.EaseOutCubic(x);
        static float H01(float x) => Us.Fposmod(Mathf.Sin(x * 12.9898f) * 43758.5453f, 1f);
        Vector2 TS(string name) { var e = atlas != null ? atlas.Get(name) : default; return new Vector2(e.w, e.h); }
        void TA(GdCanvas c, string name, float x, float y, float a) { var s = TS(name); c.TexRect(x, y, s.x, s.y, name, new Color(1, 1, 1, Mathf.Clamp01(a))); }
        void TC(GdCanvas c, string name, float y, float a = 1f, float xoff = 0f) { var s = TS(name); TA(c, name, Mathf.Round((512f - s.x) * 0.5f + xoff), y, a); }
        void CText(GdCanvas c, float x, float y, string text, int fs, Color col) { float tw = _font.Width(text, fs); c.Text(_font, Mathf.Round(x - tw * 0.5f), Mathf.Round(y), text, fs, col); }

        protected override void Draw(GdCanvas c)
        {
            if (atlas == null || c.size.x < 2f) return;
            float sc = c.size.x / 512f;
            c.SetBase(Vector2.zero, 0f, new Vector2(sc, sc));
            c.Rect(0, 0, 512, 384, C_DARK);
            if (!_powered && !_forced) { DrawBlack(c); c.ResetTransform(); return; }
            if (_boot < BOOT && !_forced) { DrawBoot(c, _boot / BOOT); c.ResetTransform(); return; }
            if (_switch_t > 0f && !_forced) { DrawManualStatic(c); c.TexRect(0, 0, 512, 384, "scanlines"); DrawOsd(c, false); c.ResetTransform(); return; }
            if (_signal_t > 0f && !_forced) { DrawSignalNoise(c); c.TexRect(0, 0, 512, 384, "scanlines"); DrawOsd(c, true); c.ResetTransform(); return; }
            var st = current_state(); string id = (string)st["id"]; float t = Us.Num(st["t"]); float dur = Us.Num(st["dur"]);
            switch (id)
            {
                case "title": DrawTitle(c, t); break;
                case "static": DrawStatic(c, t); break;
                case "news": DrawNews(c, t, dur); break;
                case "weather": DrawWeather(c, t, dur); break;
                case "ad": DrawAd(c, t, dur); break;
                case "anime": DrawAnime(c, t, dur); break;
                case "music": DrawMusic(c, t, dur); break;
                case "docu": DrawDocu(c, t, dur); break;
                case "cook": DrawCook(c, t, dur); break;
                case "sport": DrawSport(c, t, dur); break;
                case "shop": DrawShop(c, t, dur); break;
                case "bars": DrawBars(c, t); break;
                case "glitch": DrawGlitch(c, t); break;
                case "black": DrawBlack(c); c.ResetTransform(); return;
                default: DrawStatic(c, t); break;
            }
            float fl = 0.03f + 0.03f * Mathf.Sin(_t * 17f + Mathf.Sin(_t * 5.3f) * 2f);
            if (_forced) fl = 0f;
            c.Rect(0, 0, 512, 384, new Color(1, 1, 1, Mathf.Max(0f, fl)));
            c.TexRect(0, 0, 512, 384, "scanlines");
            if (_osd_t > 0f && !_forced) DrawOsd(c, false);
            c.ResetTransform();
        }

        void DrawManualStatic(GdCanvas c)
        {
            float t = _switch_elapsed; int fi = (int)(t * 36f);
            c.TexRect(0, 0, 512, 384, "noise_" + (fi % 6), new Color(0.88f, 0.86f, 0.94f, 1f));
            float roll = Us.Fposmod(t * 1700f, 440f) - 28f;
            c.Rect(0, roll, 512, 26, new Color(0.04f, 0.03f, 0.06f, 0.40f));
            c.Rect(0, roll - 4f, 512, 3, new Color(1, 1, 1, 0.72f));
            Color[] cols = { Us.Hex("FF4FA3"), Us.Hex("3EE0FF"), Us.Hex("FFE45E"), Us.Hex("B78CFF") };
            for (int i = 0; i < 2; i++)
            {
                float y = H01(fi * 2.3f + i * 9.1f) * 220f + 40f;
                Color col = cols[(fi + i * 2) % cols.Length]; col.a = 0.55f;
                c.Rect(0, y, 512, 10f + i * 8f, col);
            }
            float q = Mathf.Clamp01(t / MANUAL_STATIC_TIME);
            c.Rect(96, 306, 320, 30, new Color(0.05f, 0.04f, 0.08f, 0.84f));
            c.Rect(96, 306, 320, 3, new Color(C_ROSE.r, C_ROSE.g, C_ROSE.b, 0.95f));
            c.Text(_font, 110, 328, "调 谐 中", 16, Us.Hex("FFF6E8"));
            c.Rect(200, 315, 180, 10, new Color(0.24f, 0.20f, 0.28f, 0.95f));
            float bx = 200f + 170f * EaseOut(q);
            c.Rect(Mathf.Round(bx), 312, 10, 16, Us.Hex("FFE08A"));
        }

        void DrawSignalNoise(GdCanvas c)
        {
            float t = _signal_elapsed; int fi = (int)(t * 38f);
            c.TexRect(0, 0, 512, 384, "noise_" + (fi % 6), new Color(0.94f, 0.92f, 0.98f, 1f));
            for (int i = 0; i < 4; i++)
            {
                float by = H01(fi * 1.9f + i * 7.3f) * 360f;
                float bh = 8f + H01(fi * 2.7f + i) * 30f;
                c.Rect(0, by, 512, bh, new Color(0.05f, 0.04f, 0.08f, 0.22f + 0.10f * i));
                if (i < 2) c.Rect(0, by + bh * 0.5f, 512, 3, new Color(1, 1, 1, 0.55f));
            }
            for (int i = 0; i < 3; i++)
            {
                float a = Us.Fposmod(t * 4f + i / 3f, 1f); float r = 30f + a * 90f;
                c.Arc(new Vector2(256, 192), r, -Mathf.PI * 0.85f, -Mathf.PI * 0.15f, 10, new Color(1f, 0.96f, 0.9f, (1f - a) * 0.55f), 2.5f);
            }
        }

        void DrawOsd(GdCanvas c, bool signalMode)
        {
            if (!signalMode && (_osd_t <= 0f || _osd_channel.Count == 0)) return;
            float a = 1f, slide = 0f;
            if (!signalMode)
            {
                float fin = Mathf.Clamp01(_osd_anim / 0.12f), fout = Mathf.Clamp01(_osd_t / 0.22f);
                a = Mathf.Min(fin, fout); slide = (1f - EaseOut(fin)) * 22f;
            }
            if (a <= 0.01f) return;
            float rx = 294f + slide, ry = 18f, rw = 198f, rh = 56f;
            c.Rect(rx + 4, ry + 4, rw, rh, new Color(C_ROSE.r, C_ROSE.g, C_ROSE.b, 0.9f * a));
            c.Rect(rx, ry, rw, rh, new Color(C_INK.r, C_INK.g, C_INK.b, 0.94f * a));
            c.Rect(rx, ry, 6, rh, new Color(0.949f, 0.663f, 0.769f, a));
            if (signalMode)
            {
                int dots = 1 + (int)(_signal_elapsed * 12f) % 3;
                string label = "信号调整中" + new string('.', dots);
                c.Text(_font, rx + 18, ry + 34, label, 18, new Color(1, 0.97f, 0.91f, a));
                for (int i = 0; i < 4; i++)
                {
                    float bh = 6f + i * 5f;
                    Color col = i <= (int)(_signal_elapsed * 9f) % 4 ? new Color(1f, 0.878f, 0.541f, a) : new Color(0.42f, 0.36f, 0.46f, a);
                    c.Rect(rx + 136 + i * 10, ry + 44 - bh, 6, bh, col);
                }
                return;
            }
            string num = _osd_channel.ContainsKey("num") ? _osd_channel["num"] : "--";
            string nm = _osd_channel.ContainsKey("name") ? _osd_channel["name"] : "";
            c.Text(_font, rx + 16, ry + 24, "CH", 12, new Color(0.949f, 0.663f, 0.769f, a));
            c.Text(_font, rx + 16, ry + 48, num, 27, new Color(1f, 0.965f, 0.91f, a));
            c.Rect(rx + 64, ry + 12, 2, 32, new Color(0.95f, 0.66f, 0.77f, 0.7f * a));
            c.Text(_font, rx + 77, ry + 42, nm, 19, new Color(1f, 0.965f, 0.91f, a));
        }

        void DrawBoot(GdCanvas c, float p)
        {
            if (p < 0.42f)
            {
                float q = p / 0.42f; float w = Mathf.Max(6f, q * 512f);
                c.Rect(256f - w * 0.5f, 190, w, 5, Us.Hex("FFF8FF"));
                c.Rect(256f - w * 0.2f, 188, w * 0.4f, 9, Us.Hex("FFD9E8"));
            }
            else
            {
                float q2 = Mathf.Clamp01((p - 0.42f) / 0.58f);
                float h = 5f + (384f - 5f) * (1f - Mathf.Pow(1f - q2, 3f));
                float y0 = 192f - h * 0.5f;
                string n = "noise_" + ((int)(p * 40f) % 6);
                c.TexRectRegion(0, y0, 512, h, n, new Rect(0, 192f - h * 0.5f, 512, h));
                c.Rect(0, y0, 512, h, new Color(1, 1, 1, (1f - q2) * 0.85f));
            }
        }

        void DrawStatic(GdCanvas c, float t)
        {
            int idx = (int)(t * 26f) % 6;
            c.TexRect(0, 0, 512, 384, "noise_" + idx);
            float by = Us.Fposmod(t * 1400f, 520f) - 68f;
            c.Rect(0, by, 512, 44, new Color(0.04f, 0.03f, 0.06f, 0.30f));
            c.Rect(0, by - 6, 512, 3, new Color(1, 1, 1, 0.35f));
        }

        void DrawGlitch(GdCanvas c, float t)
        {
            int fi = (int)(t * 42f); float seed = fi;
            Color[] cols = { Us.Hex("FF4FA3"), Us.Hex("3EE0FF"), Us.Hex("FFE45E"), Us.Hex("B78CFF"), Us.Hex("FFFFFF") };
            c.TexRect(0, 0, 512, 384, "noise_" + (fi % 6), new Color(0.70f, 0.68f, 0.76f, 1f));
            for (int i = 0; i < 3; i++)
            {
                Color cc = cols[(fi * 3 + i * 2) % cols.Length];
                float cy = H01(seed * 2.9f + i * 17.3f) * 384f;
                float ch = 22f + H01(seed * 4.7f + i * 3.1f) * 70f;
                float cw = 120f + H01(seed * 6.1f + i * 8.9f) * 260f;
                float cx = H01(seed * 7.3f + i * 2.7f) * Mathf.Max(1f, 512f - cw * 0.5f);
                c.Rect(cx, cy, cw, ch, new Color(cc.r, cc.g, cc.b, 0.62f));
                Color lighter = Color.Lerp(cc, Color.white, 0.45f); lighter.a = 0.85f;
                c.Rect(cx - 14f, cy + ch * 0.35f, cw + 40f, ch * 0.22f, lighter);
            }
            for (int i = 0; i < 8; i++)
            {
                float h1 = H01(seed * 1.7f + i * 13.1f), h2 = H01(seed * 2.3f + i * 7.7f), h3 = H01(seed * 3.1f + i * 5.3f);
                float by = h1 * 384f, bh = 6f + h2 * 34f; int mode = (int)(h3 * 400f) % 4; if (i < 2) mode = 0;
                if (mode == 0) { Color col = cols[(fi + i * 2) % cols.Length]; col.a = 0.82f; c.Rect(0, by, 512, bh, col); }
                else if (mode == 1)
                {
                    string n = "noise_" + ((int)(h3 * 310f) % 6); float sh = 20f + h2 * 90f;
                    Color tint = Color.Lerp(cols[(fi + i) % cols.Length], Color.white, 0.35f); tint.a = 1f;
                    c.TexRectRegion(0, by, 512, bh, n, new Rect(sh, by, 512, bh), tint);
                }
                else if (mode == 2) c.Rect(0, by, 512, bh, new Color(0.04f, 0.03f, 0.06f, 0.86f));
                else c.Rect(0, by + bh * 0.5f, 512, 3, new Color(1, 1, 1, 0.9f));
            }
            for (int i = 0; i < 5; i++)
            {
                float bx = H01(seed * 4.1f + i * 9.2f) * 512f, by2 = H01(seed * 5.3f + i * 3.9f) * 384f;
                float bw = 18f + H01(seed * 6.7f + i) * 90f, bh2 = 8f + H01(seed * 7.9f + i) * 26f;
                string n2 = "noise_" + ((fi + i * 3 + 1) % 6);
                c.TexRectRegion(bx, by2, bw, bh2, n2, new Rect(Us.Fposmod(bx + 61f, 512f - bw), by2 + 18f, bw, bh2));
            }
            float roll = Us.Fposmod(t * 520f, 470f) - 40f;
            c.Rect(0, roll, 512, 30, new Color(0.04f, 0.03f, 0.06f, 0.35f));
            c.Rect(0, roll - 4, 512, 3, new Color(1, 1, 1, 0.55f));
            float flash = H01(seed * 0.77f);
            if (flash > 0.58f) { Color fc = cols[(int)(flash * 530f) % cols.Length]; fc.a = 0.20f; c.Rect(0, 0, 512, 384, fc); }
        }

        void DrawBlack(GdCanvas c)
        {
            // 待机黑屏保持纯净，不画任何装饰线/扫描线
            c.Rect(0, 0, 512, 384, Us.Hex("050409"));
        }

        // ---------- 台标 CH05 ----------
        void DrawTitle(GdCanvas c, float t)
        {
            c.TexRect(0, 0, 512, 384, "tv_ident_bg");
            float tq = EaseOut(t / 0.30f); float s = 1f + 0.09f * (1f - tq); float a = Mathf.Clamp01(t / 0.12f);
            var tw = TS("title_weikanzai");
            c.SetTransform(new Vector2(256, 54f + tw.y * 0.5f), 0f, new Vector2(s, s));
            c.TexRect(-tw.x * 0.5f, -tw.y * 0.5f, tw.x, tw.y, "title_weikanzai", new Color(1, 1, 1, a));
            c.SetTransform(Vector2.zero);
            float a2 = Mathf.Clamp01((t - 0.16f) / 0.2f);
            c.TexRect(126, 238, 260, 70, "title_mute", new Color(1, 1, 1, a2));
            float a3 = Mathf.Clamp01((t - 0.28f) / 0.22f);
            TC(c, "tv_title_footer", 330, a3);
            TA(c, "tv_bug_title", 12, 12, 1f);
            var onair = TS("tv_onair"); float oa = 0.72f + 0.28f * (0.5f + 0.5f * Mathf.Sin(t * 7f));
            TA(c, "tv_onair", 512f - 12f - onair.x, 12, oa);
            float sp = 0.35f + 0.65f * (0.5f + 0.5f * Mathf.Sin(t * 9f));
            c.Rect(40, 318, 8, 8, new Color(0.95f, 0.66f, 0.77f, sp));
            c.Rect(468, 318, 8, 8, new Color(1, 1, 1, 0.9f - sp * 0.6f));
        }

        // ---------- 新闻 CH01 ----------
        void DrawNews(GdCanvas c, float t, float dur)
        {
            c.TexRect(0, 0, 512, 384, "tv_news_bg");
            float half = dur * 0.5f; string card = "tv_news_headline_1"; float lt = t;
            if (t >= half) { card = "tv_news_headline_2"; lt = t - half; }
            var cs = TS(card); float cq = EaseOut(lt / 0.20f), ca = Mathf.Clamp01(lt / 0.10f);
            float cx = 512f - 24f - cs.x + (1f - cq) * 44f;
            TA(c, card, Mathf.Round(cx), 56, ca);
            float bt = Us.Fposmod(t, 2.1f); bool blink = bt > 1.84f && bt < 1.98f;
            float bob = Mathf.Round(Mathf.Sin(t * 2.4f) * 2f);
            c.TexRect(52, 34f + bob, TS("tv_anchor").x, TS("tv_anchor").y, blink ? "tv_anchor_blink" : "tv_anchor");
            c.TexRect(0, 0, 512, 384, "tv_news_desk");
            c.Rect(0, 340, 512, 44, C_INK);
            c.Rect(0, 340, 512, 3, C_ROSE);
            float tw = TS("tv_ticker").x; float scroll = Us.Fposmod(t * 78f, tw);
            var ts = TS("tv_ticker");
            c.TexRect(-scroll, 346, ts.x, ts.y, "tv_ticker");
            c.TexRect(-scroll + tw, 346, ts.x, ts.y, "tv_ticker");
            c.Rect(0, 343, 10, 41, new Color(0.15f, 0.137f, 0.176f, 0.55f));
            c.Rect(502, 343, 10, 41, new Color(0.15f, 0.137f, 0.176f, 0.55f));
            TA(c, "tv_bug_news", 12, 12, 1f);
            var ck = TS("tv_clock"); TA(c, "tv_clock", 512f - 12f - ck.x, 12, 1f);
            float ldot = 0.35f + 0.65f * (0.5f + 0.5f * Mathf.Sin(t * 6.5f));
            c.Rect(24, 52, 8, 8, new Color(0.95f, 0.30f, 0.42f, ldot));
        }

        // ---------- 天气 CH02 ----------
        void DrawWeather(GdCanvas c, float t, float dur)
        {
            c.TexRect(0, 0, 512, 384, "tv_weather_bg");
            TA(c, "tv_bug_weather", 12, 12, 1f);
            float q = EaseOut(t / 0.25f);
            TA(c, "tv_weather_title", 14, 54 - (1 - q) * 10f, Mathf.Clamp01(t / 0.12f));
            var cb = TS("tv_cloud_big");
            c.TexRect(150f + Mathf.Sin(t * 0.9f) * 10f, 108f + Mathf.Sin(t * 1.4f) * 3f, cb.x, cb.y, "tv_cloud_big");
            var cs = TS("tv_cloud_small");
            float csx = Us.Fposmod(430f - t * 22f + 120f, 640f) - 120f;
            c.TexRect(csx, 182f + Mathf.Sin(t * 1.8f + 1f) * 3f, cs.x, cs.y, "tv_cloud_small", new Color(1, 1, 1, 0.92f));
            float ss = 1f + 0.035f * Mathf.Sin(t * 3.2f);
            c.SetTransform(new Vector2(96, 172), 0f, new Vector2(ss, ss));
            c.TexRect(-68, -68, 136, 136, "tv_sun");
            c.SetTransform(Vector2.zero);
            float q2 = EaseOut(Mathf.Clamp01((t - 0.08f) / 0.28f));
            TA(c, "tv_weather_temp", 286, 84 - (1 - q2) * 12f, q2);
            float q3 = EaseOut(Mathf.Clamp01((t - 0.16f) / 0.28f));
            TA(c, "tv_weather_cond", 300, 170 - (1 - q3) * 10f, q3);
            TA(c, "tv_weather_info", 272, 214, q3);
            float q4 = EaseOut(Mathf.Clamp01((t - 0.22f) / 0.32f));
            TA(c, "tv_weather_days", 18, 286 + (1 - q4) * 18f, q4);
            for (int i = 0; i < 3; i++)
            {
                float a = 0.5f + 0.5f * Mathf.Sin(t * 5f + i * 2.1f);
                if (a > 0.4f) c.Rect(214f + i * 84f, 78f + (i % 2) * 14f, 6, 6, new Color(1, 1, 1, 0.85f * a));
            }
        }

        // ---------- 广告 CH03 ----------
        void DrawAd(GdCanvas c, float t, float dur)
        {
            c.TexRect(0, 0, 512, 384, "tv_ad_bg");
            TA(c, "tv_bug_ad", 12, 12, 1f);
            float by = Mathf.Abs(Mathf.Sin(t * 3.3f)) * 12f;
            var mk = TS("tv_milk"); c.TexRect(34, 92 - by, mk.x, mk.y, "tv_milk");
            float q = EaseOut(t / 0.26f); float ts = 1f + 0.07f * (1f - q);
            var ttl = TS("tv_ad_title");
            c.SetTransform(new Vector2(226f + ttl.x * 0.5f, 58f + ttl.y * 0.5f), 0f, new Vector2(ts, ts));
            c.TexRect(-ttl.x * 0.5f, -ttl.y * 0.5f, ttl.x, ttl.y, "tv_ad_title", new Color(1, 1, 1, Mathf.Clamp01(t / 0.12f)));
            c.SetTransform(Vector2.zero);
            var sub = TS("tv_ad_sub"); float ss = 1f + 0.035f * Mathf.Sin(t * 5.2f);
            c.SetTransform(new Vector2(250f + sub.x * 0.5f, 136f + sub.y * 0.5f), 0f, new Vector2(ss, ss));
            c.TexRect(-sub.x * 0.5f, -sub.y * 0.5f, sub.x, sub.y, "tv_ad_sub", new Color(1, 1, 1, Mathf.Clamp01((t - 0.12f) / 0.16f)));
            c.SetTransform(Vector2.zero);
            float rot = Mathf.Deg2Rad * (7f * Mathf.Sin(t * 4.2f)); float ps = 1f + 0.045f * Mathf.Sin(t * 6f);
            c.SetTransform(new Vector2(384, 282), rot * Mathf.Rad2Deg, new Vector2(ps, ps));
            c.TexRect(-86, -86, 172, 172, "tv_ad_price", new Color(1, 1, 1, Mathf.Clamp01((t - 0.18f) / 0.2f)));
            c.SetTransform(Vector2.zero);
            Vector2[] pts = { new Vector2(226, 250), new Vector2(492, 54), new Vector2(210, 86), new Vector2(470, 372), new Vector2(232, 330) };
            for (int i = 0; i < pts.Length; i++)
            {
                float a = 0.5f + 0.5f * Mathf.Sin(t * 6f + i * 1.7f);
                if (a > 0.35f)
                {
                    Color col = i % 2 == 0 ? new Color(1, 1, 1, 0.9f * a) : new Color(1f, 0.88f, 0.54f, 0.95f * a);
                    var p = pts[i]; c.Rect(p.x - 4, p.y, 9, 4, col); c.Rect(p.x, p.y - 4, 4, 9, col);
                }
            }
        }

        // ---------- 动画 CH04 ----------
        void DrawAnime(GdCanvas c, float t, float dur)
        {
            c.TexRect(0, 0, 512, 384, "tv_cat_bg");
            TA(c, "tv_bug_anime", 12, 12, 1f);
            for (int i = 0; i < 7; i++)
            {
                float ph = i * 1.37f; float py = Us.Fposmod(t * 26f + i * 57f, 400f) - 24f;
                float px = 40f + i * 66f + Mathf.Sin(t * 1.6f + ph) * 18f;
                float a = 0.55f + 0.35f * Mathf.Sin(t * 2.2f + ph);
                c.Rect(Mathf.Round(px), Mathf.Round(py), 7, 7, new Color(0.96f, 0.66f, 0.78f, a));
            }
            float catx = -150f + (t / dur) * (512f + 150f + 190f);
            int frame = (int)(t * 7f) % 2;
            var ct = TS("tv_cat_1"); c.TexRect(Mathf.Round(catx), 186, ct.x, ct.y, frame == 0 ? "tv_cat_1" : "tv_cat_2");
            float q = EaseOut(t / 0.28f);
            TA(c, "tv_cat_title", 24, 50 - (1 - q) * 10f, Mathf.Clamp01(t / 0.14f));
            TA(c, "tv_cat_sub", 24, 96, Mathf.Clamp01((t - 0.15f) / 0.2f));
        }

        // ---------- 信号测试 CH00 ----------
        void DrawBars(GdCanvas c, float t)
        {
            c.TexRect(0, 0, 512, 384, "tv_bars_bg");
            TA(c, "tv_bug_bars", 12, 12, 1f);
            float sy = Us.Fposmod(t * 150f, 430f) - 20f;
            c.Rect(0, sy, 512, 12, new Color(1, 1, 1, 0.16f));
            float bx = 60f + 392f * (0.5f - 0.5f * Mathf.Cos(t * 3.4f));
            c.Rect(Mathf.Round(bx), 250, 14, 14, C_INK);
            c.Rect(Mathf.Round(bx) + 3, 253, 8, 8, Us.Hex("FFE08A"));
        }

        void Chip(GdCanvas c, float px, float py, float w, float h, Color bg, string text, Color fg, int fs)
        {
            c.Rect(px + 3, py + 3, w, h, new Color(0, 0, 0, 0.25f));
            c.Rect(px, py, w, h, bg);
            c.Rect(px, py, 5, h, new Color(1, 1, 1, 0.25f));
            CText(c, px + w * 0.5f + 2f, py + h * 0.5f + fs * 0.36f, text, fs, fg);
        }
        void PixNote(GdCanvas c, float x, float y, Color col, float a)
        {
            float px = Mathf.Round(x), py = Mathf.Round(y); var cc = new Color(col.r, col.g, col.b, a);
            c.Circle(new Vector2(px, py), 6f, cc);
            c.Rect(px + 4, py - 22, 3, 22, cc); c.Rect(px + 6, py - 23, 3, 6, cc); c.Rect(px + 8, py - 19, 3, 6, cc); c.Rect(px + 9, py - 14, 2, 5, cc);
        }

        // ---------- 未刊音乐 CH06（程序化舞台）----------
        void DrawMusic(GdCanvas c, float t, float dur)
        {
            c.Rect(0, 0, 512, 384, Us.Hex("241733"));
            c.Rect(0, 112, 512, 70, Us.Hex("2E1C41"));
            c.Rect(0, 340, 512, 44, Us.Hex("1A1027"));
            // 舞台聚光
            for (int i = 0; i < 3; i++)
            {
                float sway = Mathf.Sin(t * 1.3f + i * 2.1f) * 60f;
                Vector2 top = new Vector2(130 + i * 126, 0), bot = new Vector2(130 + i * 126 + sway, 340);
                c.ColoredPolygon(new[] { top + new Vector2(-14, 0), top + new Vector2(14, 0), bot + new Vector2(70, 0), bot + new Vector2(-70, 0) }, new Color(1f, 0.6f, 0.9f, 0.10f));
            }
            // 唱片
            float ang = t * 1.8f;
            c.Circle(new Vector2(120, 232), 64, Us.Hex("120C1C"));
            c.Circle(new Vector2(120, 232), 48, Us.Hex("2A1E38"));
            c.Circle(new Vector2(120, 232), 20, Us.Hex("F2A9C4"));
            c.Circle(new Vector2(120, 232), 6, Us.Hex("120C1C"));
            c.Line(new Vector2(120, 232), new Vector2(120 + Mathf.Cos(ang) * 46, 232 + Mathf.Sin(ang) * 46), new Color(1, 1, 1, 0.18f), 2f);
            // 跳动音柱
            for (int i = 0; i < 14; i++)
            {
                float h = 20 + 70 * Mathf.Abs(Mathf.Sin(t * 5.2f + i * 0.7f)) * (0.5f + 0.5f * Us.Hash01(i));
                c.Rect(220 + i * 19, 330 - h, 12, h, i % 2 == 0 ? Us.Hex("F2A9C4") : Us.Hex("B78CFF"));
            }
            // 飘出的音符
            for (int i = 0; i < 5; i++)
            {
                float ph = Us.Fposmod(t * 0.35f + i * 0.2f, 1f);
                PixNote(c, 300 + i * 34 + Mathf.Sin(t * 2f + i) * 14, 240 - ph * 120, i % 2 == 0 ? Us.Hex("FFE08A") : Us.Hex("F2A9C4"), 1f - ph);
            }
            CText(c, 380, 62, "未刊音乐", 34, Us.Hex("FFF6E8"));
            CText(c, 380, 92, "FM 98.5 · 深夜点歌台", 15, Us.Hex("F2A9C4"));
            TA(c, "tv_bug_bars", 12, 12, 1f);
            c.Rect(0, 343, 512, 3, C_ROSE);
            CText(c, 256, 368, "正在播放：《晚自习的风》", 16, Us.Hex("EADBC6"));
        }

        // ---------- 山海纪行 CH07（程序化风景）----------
        void DrawDocu(GdCanvas c, float t, float dur)
        {
            c.Rect(0, 0, 512, 384, Us.Hex("C4E6D6"));
            c.Rect(0, 0, 512, 150, Color.Lerp(Us.Hex("8FCFD8"), Us.Hex("D9F2E4"), 0.4f));
            // 太阳
            c.Circle(new Vector2(392, 86), 46, new Color(1f, 0.95f, 0.8f, 0.35f));
            c.Circle(new Vector2(392, 86), 30, Us.Hex("FFF3CF"));
            // 远山
            c.ColoredPolygon(new[] { new Vector2(0, 250), new Vector2(130, 110), new Vector2(260, 250) }, Us.Hex("7FA9A0"));
            c.ColoredPolygon(new[] { new Vector2(140, 250), new Vector2(310, 96), new Vector2(512, 250) }, Us.Hex("5E8F8B"));
            c.ColoredPolygon(new[] { new Vector2(300, 250), new Vector2(420, 150), new Vector2(512, 250) }, Us.Hex("6FA09A"));
            c.ColoredPolygon(new[] { new Vector2(110, 130), new Vector2(130, 110), new Vector2(150, 130), new Vector2(130, 126) }, Us.Hex("F2F6FB"));
            c.ColoredPolygon(new[] { new Vector2(290, 118), new Vector2(310, 96), new Vector2(330, 118), new Vector2(310, 112) }, Us.Hex("F2F6FB"));
            // 云海
            for (int i = 0; i < 4; i++)
            {
                float cx = Us.Fposmod(t * (8 + i * 3) + i * 150, 620) - 60;
                c.Circle(new Vector2(cx, 226 + i * 9), 46, new Color(1, 1, 1, 0.55f));
                c.Circle(new Vector2(cx + 40, 232 + i * 9), 34, new Color(1, 1, 1, 0.5f));
            }
            c.Rect(0, 250, 512, 134, Us.Hex("3E6F77"));
            // 小舟
            float bx = 60 + Us.Fposmod(t * 14f, 560f);
            c.ColoredPolygon(new[] { new Vector2(bx - 34, 322), new Vector2(bx + 34, 322), new Vector2(bx + 22, 336), new Vector2(bx - 22, 336) }, Us.Hex("26232D"));
            c.Line(new Vector2(bx, 322), new Vector2(bx, 284), Us.Hex("26232D"), 3f);
            c.ColoredPolygon(new[] { new Vector2(bx + 3, 286), new Vector2(bx + 3, 318), new Vector2(bx + 30, 318) }, Us.Hex("FFF6E8"));
            c.Rect(0, 296 + Mathf.Sin(t * 2f) * 2f, 512, 2, new Color(1, 1, 1, 0.25f));
            CText(c, 256, 58, "山 海 纪 行", 34, C_INK);
            Chip(c, 24, 330, 118, 30, Us.Hex("26232D"), "第 1 集 · 云海", Us.Hex("FFF6E8"), 15);
            TA(c, "tv_bug_bars", 12, 12, 1f);
        }

        // ---------- 深夜食堂 CH08 ----------
        void DrawCook(GdCanvas c, float t, float dur)
        {
            c.Rect(0, 0, 512, 384, Us.Hex("2C1F26"));
            c.Rect(0, 0, 512, 90, Us.Hex("3A2932"));
            c.Rect(0, 270, 512, 114, Us.Hex("5A4038"));
            c.Rect(0, 270, 512, 6, Us.Hex("8A6250"));
            // 吊灯
            for (int i = 0; i < 2; i++)
            {
                float lx = 136 + i * 240;
                c.Line(new Vector2(lx, 0), new Vector2(lx, 56), Us.Hex("1A1216"), 3f);
                c.ColoredPolygon(new[] { new Vector2(lx - 30, 84), new Vector2(lx + 30, 84), new Vector2(lx + 14, 56), new Vector2(lx - 14, 56) }, Us.Hex("F2C05E"));
                c.Circle(new Vector2(lx, 92), 22, new Color(1f, 0.86f, 0.5f, 0.22f));
            }
            // 锅
            c.Rect(164, 208, 184, 70, Us.Hex("26232D"));
            c.Rect(154, 204, 204, 12, Us.Hex("3A3547"));
            c.Rect(150, 196, 22, 10, Us.Hex("26232D")); c.Rect(340, 196, 22, 10, Us.Hex("26232D"));
            // 蒸汽
            for (int i = 0; i < 6; i++)
            {
                float ph = Us.Fposmod(t * 0.55f + i * 0.18f, 1f);
                float sx = 180 + i * 30 + Mathf.Sin(t * 2f + i) * 8;
                float sy = 196 - ph * 96;
                c.Circle(new Vector2(sx, sy), 10 + ph * 14, new Color(1, 1, 1, (1f - ph) * 0.28f));
            }
            // 热气 / 计时
            int sec = 3 + (int)(t * 1.0f);
            CText(c, 256, 58, "深 夜 食 堂", 34, Us.Hex("FFF6E8"));
            CText(c, 256, 84, "今日例汤 · 番茄浓汤", 16, Us.Hex("F2C05E"));
            Chip(c, 380, 318, 108, 32, Us.Hex("C2427E"), "炖煮 " + sec + " 秒", Us.Hex("FFF6E8"), 15);
            TA(c, "tv_bug_ad", 12, 12, 1f);
        }

        // ---------- 校园体育 CH09 ----------
        void DrawSport(GdCanvas c, float t, float dur)
        {
            c.Rect(0, 0, 512, 384, Us.Hex("BFE4FF"));
            c.Rect(0, 210, 512, 174, Us.Hex("D9734E"));
            c.Rect(0, 210, 512, 10, Us.Hex("8FCB7C"));
            for (int i = 0; i < 4; i++) c.Rect(0, 236 + i * 38, 512, 2, new Color(1, 1, 1, 0.55f));
            for (int i = 0; i < 3; i++) c.Rect(130 + i * 126, 210, 2, 174, new Color(1, 1, 1, 0.6f));
            // 跑动的小人
            float p = Us.Fposmod(t * 0.42f, 1f); float rx = -40 + p * 600;
            float bob = Mathf.Abs(Mathf.Sin(t * 9f)) * 8f;
            float ry = 250 - bob;
            c.Circle(new Vector2(rx, ry), 12, Us.Hex("F2C9A0"));
            c.Rect(rx - 9, ry + 10, 18, 30, Us.Hex("C2427E"));
            float leg = Mathf.Sin(t * 9f) * 12f;
            c.Line(new Vector2(rx - 4, ry + 40), new Vector2(rx - 4 - leg, ry + 64), Us.Hex("26232D"), 6f);
            c.Line(new Vector2(rx + 4, ry + 40), new Vector2(rx + 4 + leg, ry + 64), Us.Hex("26232D"), 6f);
            // 记分牌
            c.Rect(24, 24, 190, 58, C_INK);
            c.Rect(24, 24, 190, 5, C_ROSE);
            CText(c, 119, 52, "高二(4)班  2 : 1", 20, Us.Hex("FFF6E8"));
            CText(c, 119, 72, "下半场  " + (38 + (int)t) + "'", 14, Us.Hex("F2A9C4"));
            TA(c, "tv_bug_news", 12, 96, 1f);
            CText(c, 400, 50, "校 园 体 育", 28, C_INK);
        }

        // ---------- 电视购物 CH10 ----------
        void DrawShop(GdCanvas c, float t, float dur)
        {
            c.Rect(0, 0, 512, 384, Us.Hex("FFE58E"));
            for (int i = 0; i < 8; i++)
                c.ColoredPolygon(new[] { new Vector2(i * 70 - 10 + Mathf.Sin(t * 2f + i) * 6, 0), new Vector2(i * 70 + 26, 0), new Vector2(i * 70 + 58, 384), new Vector2(i * 70 + 22, 384) }, new Color(1, 1, 1, 0.16f));
            // 商品：草莓牛奶盒
            float by = Mathf.Abs(Mathf.Sin(t * 2.6f)) * 10f;
            var mk = TS("tv_milk"); float ms = 1.25f;
            c.SetTransform(new Vector2(150, 210 - by), 0f, new Vector2(ms, ms));
            c.TexRect(-mk.x * 0.5f, -mk.y * 0.5f, mk.x, mk.y, "tv_milk");
            c.SetTransform(Vector2.zero);
            // 价格爆炸贴
            float ps = 1f + 0.05f * Mathf.Sin(t * 6f);
            c.SetTransform(new Vector2(388, 176), 6f * Mathf.Sin(t * 3.2f), new Vector2(ps, ps));
            c.TexRect(-80, -80, 160, 160, "tv_ad_price");
            c.SetTransform(Vector2.zero);
            CText(c, 256, 54, "电 视 购 物", 32, C_INK);
            Chip(c, 30, 322, 200, 36, Us.Hex("C2427E"), "限时抢购 · 买二送一", Us.Hex("FFF6E8"), 16);
            Chip(c, 300, 318, 180, 40, C_INK, "热线 400-000-0000", Us.Hex("FFE08A"), 15);
            TA(c, "tv_bug_ad", 12, 12, 1f);
        }
    }
}