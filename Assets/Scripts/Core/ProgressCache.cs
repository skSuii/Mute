using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;

namespace Mute
{
    /// <summary>进度缓存（对应 Godot 的 进度缓存.gd）：进度 / 书桌布置 / 内容缓存元数据 / 自动存档 / 清空。</summary>
    public static class ProgressCache
    {
        public const string WANTED_DIR = "C:/Program Files/Mute";
        const string PROGRESS_FILE = "progress.json";
        const string CACHE_SUBDIR = "cache";
        const string SAVE_SUBDIR = "save";
        const string DESK_FILE = "desk_layout.json";
        static string _override = "";
        static string _resolved = "";

        public static void set_base_dir_override(string path) { _override = path ?? ""; _resolved = ""; }
        public static string wanted_dir() => _override != "" ? _override : WANTED_DIR;

        static bool DirWritable(string d)
        {
            try
            {
                Directory.CreateDirectory(d);
                string probe = Path.Combine(d, ".write_probe");
                File.WriteAllText(probe, "ok", Encoding.UTF8);
                File.Delete(probe);
                return true;
            }
            catch { return Directory.Exists(d); }
        }

        public static string base_dir()
        {
            if (_resolved != "") return _resolved;
            string want = wanted_dir();
            if (DirWritable(want)) _resolved = want;
            else
            {
                string fb = Path.Combine(Application.persistentDataPath, "MuteCache");
                try { Directory.CreateDirectory(fb); } catch { }
                _resolved = fb;
            }
            return _resolved;
        }
        public static bool is_fallback() => base_dir().Replace('\\', '/') != wanted_dir().Replace('\\', '/');
        public static string progress_path() => Path.Combine(base_dir(), PROGRESS_FILE);
        public static string cache_dir() => Path.Combine(base_dir(), CACHE_SUBDIR);
        public static string content_cache_path(string id) => Path.Combine(cache_dir(), id + ".scn");
        public static string content_meta_path(string id) => Path.Combine(cache_dir(), id + ".json");
        public static string save_dir() => Path.Combine(base_dir(), SAVE_SUBDIR);
        public static string save_path(string id) => Path.Combine(save_dir(), id + ".json");
        public static string desk_layout_path() => Path.Combine(base_dir(), DESK_FILE);

        static Dictionary<string, object> ReadDict(string p)
        {
            try { if (File.Exists(p)) { var o = MiniJson.Parse(File.ReadAllText(p, Encoding.UTF8)); if (o is Dictionary<string, object> d) return d; } }
            catch { }
            return null;
        }
        static string Now() => DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss");

        // ---------- 书桌布置 ----------
        public static Dictionary<string, object> load_desk_layout() => ReadDict(desk_layout_path()) ?? new Dictionary<string, object>();
        public static bool save_desk_layout(Dictionary<string, object> data)
        {
            try { File.WriteAllText(desk_layout_path(), MiniJson.Stringify(data, 2), new UTF8Encoding(false)); return true; }
            catch { return false; }
        }

        // ---------- 进度 ----------
        public static Dictionary<string, object> load_progress()
        {
            var d = ReadDict(progress_path());
            if (d == null) return new Dictionary<string, object> { { "version", 1 }, { "entries", new Dictionary<string, object>() } };
            if (!(d.TryGetValue("entries", out var e) && e is Dictionary<string, object>)) d["entries"] = new Dictionary<string, object>();
            return d;
        }
        public static bool save_progress(Dictionary<string, object> data)
        {
            try { File.WriteAllText(progress_path(), MiniJson.Stringify(data, 2), new UTF8Encoding(false)); return true; }
            catch { return false; }
        }
        public static Dictionary<string, object> record_entry(string id)
        {
            var data = load_progress();
            var entries = (Dictionary<string, object>)data["entries"];
            Dictionary<string, object> prev = entries.TryGetValue(id, out var pv) && pv is Dictionary<string, object> pd ? pd : new Dictionary<string, object>();
            int count = MiniJson.Int(prev, "count", 0) + 1;
            bool seen_before = count > 1;
            string now = Now();
            string first = MiniJson.Str(prev, "first_seen", now);
            var entry = new Dictionary<string, object> { { "count", count }, { "first_seen", first }, { "last_seen", now } };
            entries[id] = entry;
            data["entries"] = entries; data["version"] = 1; data["updated"] = now;
            bool saved = save_progress(data);
            return new Dictionary<string, object>
            {
                { "id", id }, { "seen_before", seen_before }, { "count", count }, { "first_seen", first }, { "last_seen", now },
                { "saved", saved }, { "dir", base_dir() }, { "fallback", is_fallback() }
            };
        }

        // ---------- 内容缓存元数据 ----------
        public static Dictionary<string, object> read_content_meta(string id) => ReadDict(content_meta_path(id)) ?? new Dictionary<string, object>();
        public static bool content_cache_fresh(string id, string version, string source_path)
        {
            if (!File.Exists(content_cache_path(id))) return false;
            var meta = read_content_meta(id);
            if (meta.Count == 0) return false;
            if (MiniJson.Str(meta, "version", "") != version) return false;
            if (MiniJson.Str(meta, "source", "") != source_path) return false;
            long cur = 0;
            try { if (File.Exists(source_path)) cur = new DateTimeOffset(File.GetLastWriteTimeUtc(source_path)).ToUnixTimeSeconds(); } catch { }
            int meta_mtime = MiniJson.Int(meta, "source_mtime", -1);
            if (cur > 0 && meta_mtime != cur) return false;
            return true;
        }
        /// <summary>Unity 版没有二进制场景缓存：只写元数据 + 占位文件，保持与 Godot 相同的缓存目录结构。</summary>
        public static bool write_content_cache(string id, string version, string source_path)
        {
            try
            {
                Directory.CreateDirectory(cache_dir());
                File.WriteAllText(content_cache_path(id), "unity-native-scene:" + id, Encoding.UTF8);
                long mtime = 0;
                try { if (File.Exists(source_path)) mtime = new DateTimeOffset(File.GetLastWriteTimeUtc(source_path)).ToUnixTimeSeconds(); } catch { }
                var meta = new Dictionary<string, object>
                {
                    { "id", id }, { "version", version }, { "source", source_path }, { "source_mtime", (double)mtime }, { "saved_at", Now() }
                };
                File.WriteAllText(content_meta_path(id), MiniJson.Stringify(meta, 2), new UTF8Encoding(false));
                return true;
            }
            catch { return false; }
        }

        // ---------- 自动存档 ----------
        public static Dictionary<string, object> read_save(string id) => ReadDict(save_path(id)) ?? new Dictionary<string, object>();
        public static Dictionary<string, object> write_save(string id, Dictionary<string, object> data)
        {
            string now = Now(); bool ok = false;
            try
            {
                Directory.CreateDirectory(save_dir());
                var payload = new Dictionary<string, object>(data);
                payload["version"] = 1; payload["saved_at"] = now;
                File.WriteAllText(save_path(id), MiniJson.Stringify(payload, 2), new UTF8Encoding(false));
                ok = true;
            }
            catch { }
            return new Dictionary<string, object> { { "saved", ok }, { "saved_at", now }, { "path", save_path(id) }, { "dir", base_dir() }, { "fallback", is_fallback() } };
        }
        public static bool has_save(string id) => File.Exists(save_path(id));

        // ---------- 清空 ----------
        public static bool reset_all()
        {
            bool ok = true;
            try { if (File.Exists(progress_path())) File.Delete(progress_path()); } catch { ok = false; }
            try { if (File.Exists(desk_layout_path())) File.Delete(desk_layout_path()); } catch { ok = false; }
            foreach (string d in new[] { cache_dir(), save_dir() })
            {
                try
                {
                    if (Directory.Exists(d))
                    {
                        foreach (var f in Directory.GetFiles(d)) { try { File.Delete(f); } catch { ok = false; } }
                        Directory.Delete(d, true);
                    }
                }
                catch { ok = false; }
            }
            _resolved = "";
            return ok;
        }
    }
}