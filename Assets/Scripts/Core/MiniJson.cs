using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace Mute
{
    /// <summary>极简 JSON 读写（Dictionary&lt;string,object&gt; / List&lt;object&gt; / string / double / bool / null）。</summary>
    public static class MiniJson
    {
        public static object Parse(string s)
        {
            if (string.IsNullOrEmpty(s)) return null;
            int i = 0;
            try { return ReadValue(s, ref i); } catch { return null; }
        }

        static void Ws(string s, ref int i) { while (i < s.Length && char.IsWhiteSpace(s[i])) i++; }

        static object ReadValue(string s, ref int i)
        {
            Ws(s, ref i);
            if (i >= s.Length) return null;
            char c = s[i];
            if (c == '{') return ReadObj(s, ref i);
            if (c == '[') return ReadArr(s, ref i);
            if (c == '"') return ReadStr(s, ref i);
            if (c == 't') { i += 4; return true; }
            if (c == 'f') { i += 5; return false; }
            if (c == 'n') { i += 4; return null; }
            int st = i;
            while (i < s.Length && "+-0123456789.eE".IndexOf(s[i]) >= 0) i++;
            return double.Parse(s.Substring(st, i - st), CultureInfo.InvariantCulture);
        }
        static Dictionary<string, object> ReadObj(string s, ref int i)
        {
            var d = new Dictionary<string, object>();
            i++; Ws(s, ref i);
            if (s[i] == '}') { i++; return d; }
            while (true)
            {
                Ws(s, ref i); string k = ReadStr(s, ref i); Ws(s, ref i); i++;
                d[k] = ReadValue(s, ref i); Ws(s, ref i);
                if (s[i] == ',') { i++; continue; }
                i++; return d;
            }
        }
        static List<object> ReadArr(string s, ref int i)
        {
            var l = new List<object>();
            i++; Ws(s, ref i);
            if (s[i] == ']') { i++; return l; }
            while (true)
            {
                l.Add(ReadValue(s, ref i)); Ws(s, ref i);
                if (s[i] == ',') { i++; continue; }
                i++; return l;
            }
        }
        static string ReadStr(string s, ref int i)
        {
            var sb = new StringBuilder(); i++;
            while (s[i] != '"')
            {
                if (s[i] == '\\')
                {
                    i++; char e = s[i];
                    switch (e)
                    {
                        case 'n': sb.Append('\n'); break;
                        case 't': sb.Append('\t'); break;
                        case 'r': sb.Append('\r'); break;
                        case 'u': sb.Append((char)Convert.ToInt32(s.Substring(i + 1, 4), 16)); i += 4; break;
                        default: sb.Append(e); break;
                    }
                }
                else sb.Append(s[i]);
                i++;
            }
            i++; return sb.ToString();
        }

        public static string Stringify(object o, int indent = 2)
        {
            var sb = new StringBuilder();
            Write(sb, o, indent, 0);
            return sb.ToString();
        }
        static void Write(StringBuilder sb, object o, int indent, int depth)
        {
            if (o == null) { sb.Append("null"); return; }
            if (o is string) { WriteStr(sb, (string)o); return; }
            if (o is bool) { sb.Append((bool)o ? "true" : "false"); return; }
            if (o is int || o is long) { sb.Append(Convert.ToInt64(o).ToString(CultureInfo.InvariantCulture)); return; }
            if (o is float || o is double)
            {
                double v = Convert.ToDouble(o);
                if (Math.Abs(v - Math.Round(v)) < 1e-9 && Math.Abs(v) < 1e15) sb.Append(((long)Math.Round(v)).ToString(CultureInfo.InvariantCulture));
                else sb.Append(v.ToString("R", CultureInfo.InvariantCulture));
                return;
            }
            if (o is IDictionary<string, object>)
            {
                var d = (IDictionary<string, object>)o;
                if (d.Count == 0) { sb.Append("{}"); return; }
                sb.Append("{\n");
                int k = 0;
                foreach (var kv in d)
                {
                    Pad(sb, indent, depth + 1); WriteStr(sb, kv.Key); sb.Append(": ");
                    Write(sb, kv.Value, indent, depth + 1);
                    if (++k < d.Count) sb.Append(',');
                    sb.Append('\n');
                }
                Pad(sb, indent, depth); sb.Append('}');
                return;
            }
            if (o is System.Collections.IEnumerable)
            {
                var l = new List<object>();
                foreach (var e in (System.Collections.IEnumerable)o) l.Add(e);
                if (l.Count == 0) { sb.Append("[]"); return; }
                sb.Append("[\n");
                for (int i = 0; i < l.Count; i++)
                {
                    Pad(sb, indent, depth + 1); Write(sb, l[i], indent, depth + 1);
                    if (i + 1 < l.Count) sb.Append(',');
                    sb.Append('\n');
                }
                Pad(sb, indent, depth); sb.Append(']');
                return;
            }
            WriteStr(sb, o.ToString());
        }
        static void Pad(StringBuilder sb, int indent, int depth) { if (indent > 0) sb.Append(' ', indent * depth); }
        static void WriteStr(StringBuilder sb, string s)
        {
            sb.Append('"');
            foreach (char c in s)
            {
                switch (c)
                {
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\t': sb.Append("\\t"); break;
                    default: sb.Append(c); break;
                }
            }
            sb.Append('"');
        }

        // 便捷取值
        public static Dictionary<string, object> Dict(Dictionary<string, object> d, string key)
        {
            if (d != null && d.TryGetValue(key, out var v) && v is Dictionary<string, object> dd) return dd;
            return null;
        }
        public static string Str(Dictionary<string, object> d, string key, string def = "")
        {
            if (d != null && d.TryGetValue(key, out var v) && v is string s) return s;
            return def;
        }
        public static float Num(Dictionary<string, object> d, string key, float def = 0f)
        {
            if (d != null && d.TryGetValue(key, out var v) && v is double dd) return (float)dd;
            return def;
        }
        public static int Int(Dictionary<string, object> d, string key, int def = 0)
        {
            if (d != null && d.TryGetValue(key, out var v) && v is double dd) return (int)dd;
            return def;
        }
        public static bool Bool(Dictionary<string, object> d, string key, bool def = false)
        {
            if (d != null && d.TryGetValue(key, out var v) && v is bool b) return b;
            return def;
        }
        public static void Set(Dictionary<string, object> d, string key, object v) { d[key] = v; }
    }
}