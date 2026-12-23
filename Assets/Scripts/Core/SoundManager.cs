using System.IO;
using System.Text;
using UnityEngine;

namespace Mute
{
    /// <summary>游戏设置（settings.cfg）：显示 / 界面 / 五路音量。</summary>
    public static class GameSettings
    {
        public static bool loaded;
        public static bool fullscreen = true;
        public static int window_w = 1600, window_h = 900;
        public static bool hint_enabled = true;
        public static float music_vol = 0.6f, amb_vol = 0.8f, sfx_vol = 1f, tv_vol = 0.7f, ui_vol = 0.8f;
        public static string Path => System.IO.Path.Combine(Application.persistentDataPath, "settings.cfg");

        public static void Load()
        {
            if (loaded) return;
            loaded = true;
            try
            {
                if (!File.Exists(Path)) return;
                string sec = "";
                foreach (var raw in File.ReadAllLines(Path, Encoding.UTF8))
                {
                    string l = raw.Trim();
                    if (l.Length == 0 || l.StartsWith(";") || l.StartsWith("#")) continue;
                    if (l.StartsWith("[") && l.EndsWith("]")) { sec = l.Substring(1, l.Length - 2); continue; }
                    int eq = l.IndexOf('=');
                    if (eq < 0) continue;
                    string k = l.Substring(0, eq).Trim(); string v = l.Substring(eq + 1).Trim();
                    if (sec == "display")
                    {
                        if (k == "fullscreen") fullscreen = v == "true" || v == "1";
                        else if (k == "window_size")
                        {
                            var parts = v.Split(',');
                            if (parts.Length >= 2 && int.TryParse(parts[0].Trim(), out int w) && int.TryParse(parts[1].Trim(), out int h)) { window_w = w; window_h = h; }
                        }
                    }
                    else if (sec == "ui")
                    {
                        if (k == "hint_enabled") hint_enabled = v == "true" || v == "1";
                    }
                    else if (sec == "audio")
                    {
                        float.TryParse(v, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out float f);
                        if (k == "music_vol") music_vol = Mathf.Clamp01(f);
                        else if (k == "amb_vol") amb_vol = Mathf.Clamp01(f);
                        else if (k == "sfx_vol") sfx_vol = Mathf.Clamp01(f);
                        else if (k == "tv_vol") tv_vol = Mathf.Clamp01(f);
                        else if (k == "ui_vol") ui_vol = Mathf.Clamp01(f);
                    }
                }
            }
            catch { }
        }

        public static void Save()
        {
            try
            {
                var sb = new StringBuilder();
                sb.AppendLine("[display]");
                sb.AppendLine("fullscreen=" + (fullscreen ? "true" : "false"));
                sb.AppendLine("window_size=" + window_w + ", " + window_h);
                sb.AppendLine("[ui]");
                sb.AppendLine("hint_enabled=" + (hint_enabled ? "true" : "false"));
                sb.AppendLine("[audio]");
                sb.AppendLine("music_vol=" + music_vol.ToString("0.###", System.Globalization.CultureInfo.InvariantCulture));
                sb.AppendLine("amb_vol=" + amb_vol.ToString("0.###", System.Globalization.CultureInfo.InvariantCulture));
                sb.AppendLine("sfx_vol=" + sfx_vol.ToString("0.###", System.Globalization.CultureInfo.InvariantCulture));
                sb.AppendLine("tv_vol=" + tv_vol.ToString("0.###", System.Globalization.CultureInfo.InvariantCulture));
                sb.AppendLine("ui_vol=" + ui_vol.ToString("0.###", System.Globalization.CultureInfo.InvariantCulture));
                File.WriteAllText(Path, sb.ToString(), new UTF8Encoding(false));
            }
            catch { }
        }

        public static void ApplyDisplay()
        {
            if (fullscreen) Screen.SetResolution(Display.main.systemWidth, Display.main.systemHeight, FullScreenMode.FullScreenWindow);
            else Screen.SetResolution(window_w, window_h, FullScreenMode.Windowed);
        }
    }

    /// <summary>
    /// 声音总控（对应 Godot 的 声音.gd，帧同步 / 遮挡 / 舞台化作了适合 Unity 的简化）：
    /// 五路独立音量（音乐 / 环境 / 音效 / 电视底噪 / 界面）+ 音乐淡入淡出 + 电视雪花循环 + 试玩场环境声。
    /// </summary>
    public class SoundManager : MonoBehaviour
    {
        public static SoundManager I;
        public const float DEFAULT_MUSIC = 0.6f, DEFAULT_AMB = 0.8f, DEFAULT_SFX = 1f, DEFAULT_TV = 0.7f, DEFAULT_UI = 0.8f;
        public float music_vol = 0.6f, amb_vol = 0.8f, sfx_vol = 1f, tv_vol = 0.7f, ui_vol = 0.8f;

        static readonly System.Collections.Generic.Dictionary<string, float> TRIM = new System.Collections.Generic.Dictionary<string, float>
        {
            {"tv_boot",-2f},{"tv_off",-2f},{"tv_glitch",-1f},{"tv_tune",-1f},{"tv_signal",-1f},{"tv_knob",-2f},
            {"tv_ident_title",4f},{"tv_ident_news",3f},{"tv_ident_weather",7f},{"tv_ident_ad",3f},{"tv_ident_anime",3f},{"tv_ident_bars",1f},
            {"enter_black",-1f},{"enter_riser",-1f},
            {"fx_milk",-4f},{"fx_mug",-4f},{"fx_paper",-4f},{"fx_cup",-4f},{"fx_book",-3f},{"fx_pencil",-4f},{"fx_pot",-4f},{"fx_drawer",-4f},
            {"ui_click",-8f},{"ui_toggle",-8f},{"ui_open",-7f},{"ui_close",-7f},{"ui_init",-5f},
            {"step_walk_1",-5f},{"step_walk_2",-5f},{"step_walk_3",-5f},{"step_walk_4",-5f},
            {"step_run_1",-3f},{"step_run_2",-3f},{"step_run_3",-3f},{"step_run_4",-3f},{"jump",-4f},{"land",-2f},
        };
        static readonly System.Collections.Generic.HashSet<string> UI_KEYS = new System.Collections.Generic.HashSet<string> { "ui_click", "ui_toggle", "ui_open", "ui_close", "ui_init" };
        static readonly string[] AIR_POINTS = { "field_air_loop", "field_air_loop", "field_air_loop", "field_air_loop", "field_air_loop", "field_air_loop" };

        public string current_music = "";
        public bool field_active = false;
        public bool field_ducked = false;
        public System.Collections.Generic.Dictionary<string, int> play_counts = new System.Collections.Generic.Dictionary<string, int>();
        public System.Collections.Generic.List<string> missing_files = new System.Collections.Generic.List<string>();

        AudioSource[] pool2d = new AudioSource[12]; int next2d;
        AudioSource[] pool3d = new AudioSource[6]; int next3d;
        AudioSource musicA, musicB; float musicGainA, musicGainB, musicTargetA, musicTargetB;
        float musicFadeA = 0.5f, musicFadeB = 0.5f;
        AudioSource tvStatic; float tvGain, tvGainTarget, tvPitch = 1f, tvPitchTarget = 1f;
        AudioSource[] air = new AudioSource[6]; AudioSource lanternSrc, lanternLoopSrc;
        float fieldGain, fieldGainTarget, fieldFade = 0.8f, duckCur;
        Transform lanternT;
        readonly System.Collections.Generic.Dictionary<string, Vector3> propPos = new System.Collections.Generic.Dictionary<string, Vector3>();
        Vector3 tvPos; Camera stageCam;
        float saveDebounce = -1f;

        public static SoundManager EnsureExists()
        {
            if (I != null) return I;
            var go = new GameObject("Sound");
            DontDestroyOnLoad(go);
            return go.AddComponent<SoundManager>();
        }

        static float DbToLin(float db) => Mathf.Pow(10f, db / 20f);

        void Awake()
        {
            if (I != null && I != this) { Destroy(gameObject); return; }
            I = this;
            GameSettings.Load();
            music_vol = GameSettings.music_vol; amb_vol = GameSettings.amb_vol; sfx_vol = GameSettings.sfx_vol; tv_vol = GameSettings.tv_vol; ui_vol = GameSettings.ui_vol;
            for (int i = 0; i < pool2d.Length; i++) pool2d[i] = Make2d("sfx2d_" + i);
            for (int i = 0; i < pool3d.Length; i++) { pool3d[i] = Make2d("sfx3d_" + i); pool3d[i].spatialBlend = 1f; pool3d[i].rolloffMode = AudioRolloffMode.Linear; pool3d[i].minDistance = 1.0f; pool3d[i].maxDistance = 16f; pool3d[i].dopplerLevel = 0f; }
            musicA = Make2d("musicA"); musicB = Make2d("musicB");
            musicA.loop = true; musicB.loop = true;
            tvStatic = Make2d("tv_static"); tvStatic.loop = true; tvStatic.spatialBlend = 1f; tvStatic.rolloffMode = AudioRolloffMode.Linear; tvStatic.minDistance = 4.5f; tvStatic.maxDistance = 30f; tvStatic.volume = 0f;
            for (int i = 0; i < air.Length; i++) { air[i] = Make2d("air_" + i); air[i].loop = true; air[i].volume = 0f; }
            lanternSrc = Make2d("lantern"); lanternSrc.loop = true; lanternSrc.volume = 0f;
            lanternLoopSrc = Make2d("lantern_loop"); lanternLoopSrc.loop = true; lanternLoopSrc.volume = 0f;
        }

        AudioSource Make2d(string n)
        {
            var go = new GameObject(n); go.transform.SetParent(transform, false);
            var s = go.AddComponent<AudioSource>(); s.playOnAwake = false; s.spatialBlend = 0f;
            return s;
        }

        AudioClip Clip(string key)
        {
            var c = Resources.Load<AudioClip>("Audio/" + key);
            if (c == null && !missing_files.Contains(key)) { missing_files.Add(key); Debug.LogWarning("[Sound] missing clip " + key); }
            return c;
        }

        // ================= 一次性音效 =================
        public void play_sfx(string key, float pitch = 1f, float vol_db = 0f)
        {
            var c = Clip(key); if (c == null) return;
            pool2d[next2d].Stop();
            var s = pool2d[next2d]; next2d = (next2d + 1) % pool2d.Length;
            s.clip = c; s.pitch = pitch; s.loop = false;
            float trim = TRIM.TryGetValue(key, out var t) ? t : -3f;
            s.volume = Mathf.Clamp01(DbToLin(trim + vol_db) * (UI_KEYS.Contains(key) ? ui_vol : sfx_vol));
            s.Play();
            play_counts[key] = (play_counts.TryGetValue(key, out var n) ? n : 0) + 1;
        }

        public void play_sfx_3d(string key, Vector3 pos, float pitch = 1f, float vol_db = 0f)
        {
            var c = Clip(key); if (c == null) return;
            var s = pool3d[next3d]; next3d = (next3d + 1) % pool3d.Length;
            s.Stop(); s.transform.position = pos;
            s.clip = c; s.pitch = pitch; s.loop = false;
            float trim = TRIM.TryGetValue(key, out var t) ? t : -3f;
            s.volume = Mathf.Clamp01(DbToLin(trim + vol_db) * sfx_vol);
            s.Play();
            play_counts[key] = (play_counts.TryGetValue(key, out var n) ? n : 0) + 1;
        }

        public void play_step_3d(bool run, Vector3 pos)
        {
            string key = (run ? "step_run_" : "step_walk_") + Random.Range(1, 5);
            play_sfx_3d(key, pos, Random.Range(0.94f, 1.07f), 0f);
        }

        // ================= 音乐 =================
        public void play_music(string kind, float fade = 0.6f)
        {
            if (current_music == kind) return;
            current_music = kind;
            var c = Clip("bgm_" + kind); if (c == null) return;
            // A 播放，B 淡出
            if (musicTargetA > 0.5f && musicGainB <= 0.001f) { /* swap */ }
            var tmp = musicA; musicA = musicB; musicB = tmp;
            float tg = musicGainA; musicGainA = musicGainB; musicGainB = tg;
            float tt = musicTargetA; musicTargetA = musicTargetB; musicTargetB = tt;
            musicA.clip = c; musicA.time = 0f; musicA.pitch = 1f; musicA.Play();
            musicTargetA = 1f; musicFadeA = Mathf.Max(0.01f, fade);
            musicTargetB = 0f; musicFadeB = Mathf.Max(0.01f, fade);
        }
        public void stop_music(float fade = 0.6f) { current_music = ""; musicTargetA = 0f; musicTargetB = 0f; musicFadeA = musicFadeB = Mathf.Max(0.01f, fade); }
        public bool is_music_playing() => current_music != "";

        // ================= 电视底噪 =================
        public void tv_static_target(float gain, float pitch = 1f)
        {
            tvGainTarget = Mathf.Clamp01(gain); tvPitchTarget = pitch;
            if (tvStatic.clip == null) { tvStatic.clip = Clip("tv_static_loop"); tvStatic.transform.position = tvPos; }
            if (!tvStatic.isPlaying && tvGainTarget > 0.001f) tvStatic.Play();
        }
        public void tv_silence() { tvGainTarget = 0f; }
        public float tv_static_level() => tvGain;

        // ================= 试玩场环境声 =================
        public void enter_field(float fade = 0.9f)
        {
            field_active = true; fieldGainTarget = 1f; fieldFade = Mathf.Max(0.01f, fade);
            for (int i = 0; i < air.Length; i++)
            {
                if (air[i].clip == null) { var c = Clip("field_air_loop"); if (c == null) break; air[i].clip = c; }
                air[i].pitch = 0.92f + i * 0.035f; air[i].volume = 0f;
                if (!air[i].isPlaying) air[i].Play();
            }
            if (lanternSrc.clip == null) lanternSrc.clip = Clip("lantern_loop");
        }
        public void leave_field(float fade = 0.9f) { field_active = false; fieldGainTarget = 0f; fieldFade = Mathf.Max(0.01f, fade); }
        public void set_field_ducked(bool v) { field_ducked = v; }
        public bool is_field_ducked() => field_ducked;
        public void set_lantern_node(Transform t) { lanternT = t; }
        public void clear_lantern_node() { lanternT = null; }

        // ================= 舞台化（简化） =================
        public void setup_stage3d(Vector3 tv, Camera cam) { tvPos = tv; stageCam = cam; if (tvStatic.clip == null) tvStatic.clip = Clip("tv_static_loop"); tvStatic.transform.position = tv; }
        public void clear_stage3d() { tvSilenceHard(); }
        void tvSilenceHard() { tvGainTarget = 0f; tvGain = 0f; if (tvStatic != null) { tvStatic.Stop(); tvStatic.volume = 0f; } }
        public void set_stage_prop_pos(string key, Vector3 p) { propPos[key] = p; }

        // ================= 音量设置 =================
        public static string vol_text(float v) => Mathf.RoundToInt(Mathf.Clamp01(v) * 100f) + "%";
        public void set_music_volume(float v, bool save = true) { music_vol = Mathf.Clamp01(v); if (save) save_audio_now(); }
        public void set_amb_volume(float v, bool save = true) { amb_vol = Mathf.Clamp01(v); if (save) save_audio_now(); }
        public void set_sfx_volume(float v, bool save = true) { sfx_vol = Mathf.Clamp01(v); if (save) save_audio_now(); }
        public void set_tv_volume(float v, bool save = true) { tv_vol = Mathf.Clamp01(v); if (save) save_audio_now(); }
        public void set_ui_volume(float v, bool save = true) { ui_vol = Mathf.Clamp01(v); if (save) save_audio_now(); }
        public void save_audio_now()
        {
            GameSettings.music_vol = music_vol; GameSettings.amb_vol = amb_vol; GameSettings.sfx_vol = sfx_vol; GameSettings.tv_vol = tv_vol; GameSettings.ui_vol = ui_vol;
            GameSettings.Save();
        }
        public void reset_audio_defaults(bool apply = true)
        {
            music_vol = DEFAULT_MUSIC; amb_vol = DEFAULT_AMB; sfx_vol = DEFAULT_SFX; tv_vol = DEFAULT_TV; ui_vol = DEFAULT_UI;
            save_audio_now();
        }
        public int count(string key) => play_counts.TryGetValue(key, out var n) ? n : 0;
        public void reset_play_counts() { play_counts.Clear(); }

        void Update()
        {
            float dt = Time.unscaledDeltaTime;
            // 音乐淡入淡出（线性）
            musicGainA = Mathf.MoveTowards(musicGainA, musicTargetA, dt / musicFadeA);
            musicGainB = Mathf.MoveTowards(musicGainB, musicTargetB, dt / musicFadeB);
            musicA.volume = musicGainA * music_vol; musicB.volume = musicGainB * music_vol;
            if (musicGainB <= 0.001f && musicB.isPlaying) musicB.Stop();
            if (musicGainA <= 0.001f && musicA.isPlaying && musicTargetA <= 0f) musicA.Stop();
            // 电视底噪
            tvGain = Mathf.MoveTowards(tvGain, tvGainTarget, dt * 2.5f);
            tvPitch = Mathf.Lerp(tvPitch, tvPitchTarget, 1f - Mathf.Exp(-8f * dt));
            if (tvStatic != null)
            {
                tvStatic.volume = tvGain * tv_vol * 0.55f; tvStatic.pitch = tvPitch;
                if (tvStatic.isPlaying && tvGain <= 0.0005f && tvGainTarget <= 0f) tvStatic.Stop();
            }
            // 环境声
            fieldGain = Mathf.MoveTowards(fieldGain, fieldGainTarget, dt / fieldFade);
            duckCur = Mathf.MoveTowards(duckCur, field_ducked ? 1f : 0f, dt * 2f);
            float ambV = fieldGain * (1f - 0.55f * duckCur) * amb_vol;
            for (int i = 0; i < air.Length; i++) air[i].volume = ambV * 0.42f;
            if (ambV <= 0.0005f && !field_active)
            {
                for (int i = 0; i < air.Length; i++) if (air[i].isPlaying) air[i].Stop();
            }
            if (lanternSrc != null)
            {
                if (lanternT != null)
                {
                    lanternSrc.transform.position = lanternT.position;
                    if (lanternSrc.clip != null && !lanternSrc.isPlaying && ambV > 0.001f) lanternSrc.Play();
                    lanternSrc.volume = ambV * 0.5f; lanternSrc.spatialBlend = 0.85f; lanternSrc.minDistance = 1.5f; lanternSrc.maxDistance = 9f; lanternSrc.rolloffMode = AudioRolloffMode.Linear;
                }
                else if (lanternSrc.isPlaying) lanternSrc.Stop();
            }
        }
    }
}