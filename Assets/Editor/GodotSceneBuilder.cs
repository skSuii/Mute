using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace MuteEditor
{
    /// <summary>
    /// 把 Godot 的 .tscn（由 Tools 里的 parse_tscn.py 导出的 JSON）重建为 Unity/Tuanjie 场景。
    /// 只重建 3D 世界（网格 / 材质 / 灯光 / 相机 / 碰撞 / 角色）；UI 由运行时脚本搭建。
    /// 坐标系换算：Godot(right-handed, -Z forward) → Unity(left-handed, +Z forward)：S = diag(1,1,-1)，M_u = S * M_g * S。
    /// </summary>
    public static class GodotSceneBuilder
    {
        // =====================================================================
        // 迷你 JSON 解析器
        // =====================================================================
        class JsonParser
        {
            string s; int i;
            public static object Parse(string text) { var p = new JsonParser { s = text, i = 0 }; return p.ReadValue(); }
            void Ws() { while (i < s.Length && char.IsWhiteSpace(s[i])) i++; }
            object ReadValue()
            {
                Ws();
                char c = s[i];
                if (c == '{') return ReadObj();
                if (c == '[') return ReadArr();
                if (c == '"') return ReadStr();
                if (c == 't') { i += 4; return true; }
                if (c == 'f') { i += 5; return false; }
                if (c == 'n') { i += 4; return null; }
                return ReadNum();
            }
            Dictionary<string, object> ReadObj()
            {
                var d = new Dictionary<string, object>();
                i++; Ws();
                if (s[i] == '}') { i++; return d; }
                while (true)
                {
                    Ws(); string k = ReadStr(); Ws(); i++; // ':'
                    d[k] = ReadValue(); Ws();
                    if (s[i] == ',') { i++; continue; }
                    i++; break;
                }
                return d;
            }
            List<object> ReadArr()
            {
                var l = new List<object>();
                i++; Ws();
                if (s[i] == ']') { i++; return l; }
                while (true)
                {
                    l.Add(ReadValue()); Ws();
                    if (s[i] == ',') { i++; continue; }
                    i++; break;
                }
                return l;
            }
            string ReadStr()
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
            object ReadNum()
            {
                int st = i;
                while (i < s.Length && ("+-0123456789.eE".IndexOf(s[i]) >= 0)) i++;
                var t = s.Substring(st, i - st);
                if (t.IndexOf('.') < 0 && t.IndexOf('e') < 0 && t.IndexOf('E') < 0 && long.TryParse(t, out var lv)) return (double)lv;
                return double.Parse(t, CultureInfo.InvariantCulture);
            }
        }

        // =====================================================================
        // Godot 值解析
        // =====================================================================
        static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

        static List<float> Nums(string raw)
        {
            var res = new List<float>();
            if (raw == null) return res;
            int a = raw.IndexOf('('); int b = raw.LastIndexOf(')');
            if (a < 0 || b < 0) return res;
            foreach (var p in raw.Substring(a + 1, b - a - 1).Split(','))
                res.Add(float.Parse(p.Trim(), Inv));
            return res;
        }

        static Color ParseColor(string raw, Color? def = null)
        {
            var n = Nums(raw);
            if (n.Count >= 3) return new Color(n[0], n[1], n[2], n.Count > 3 ? n[3] : 1f);
            return def ?? Color.white;
        }

        static Vector3 ParseVec3(string raw, Vector3 def) { var n = Nums(raw); return n.Count >= 3 ? new Vector3(n[0], n[1], n[2]) : def; }

        static string SubId(string raw)
        {
            if (string.IsNullOrEmpty(raw)) return null;
            int a = raw.IndexOf('"'), b = raw.LastIndexOf('"');
            return (a >= 0 && b > a) ? raw.Substring(a + 1, b - a - 1) : null;
        }

        struct Xf { public Vector3 pos; public Quaternion rot; public Vector3 scale; public bool has; }

        static Xf ParseTransform(string raw)
        {
            var n = Nums(raw);
            if (n.Count < 12) return new Xf { pos = Vector3.zero, rot = Quaternion.identity, scale = Vector3.one, has = false };
            // 9 个数是 basis 的行（row-major）+ 3 个数原点
            var m = new float[3, 3];
            for (int r = 0; r < 3; r++) for (int c = 0; c < 3; c++) m[r, c] = n[r * 3 + c];
            // S = diag(1,1,-1) → 第 3 行 / 第 3 列取负
            for (int k = 0; k < 3; k++) { m[2, k] = -m[2, k]; m[k, 2] = -m[k, 2]; }
            var c0 = new Vector3(m[0, 0], m[1, 0], m[2, 0]);
            var c1 = new Vector3(m[0, 1], m[1, 1], m[2, 1]);
            var c2 = new Vector3(m[0, 2], m[1, 2], m[2, 2]);
            var sc = new Vector3(c0.magnitude, c1.magnitude, c2.magnitude);
            if (sc.x < 1e-6f) sc.x = 1; if (sc.y < 1e-6f) sc.y = 1; if (sc.z < 1e-6f) sc.z = 1;
            c0 /= sc.x; c1 /= sc.y; c2 /= sc.z;
            Quaternion q = Quaternion.identity;
            if (c2.sqrMagnitude > 1e-8f && c1.sqrMagnitude > 1e-8f && Vector3.Cross(c1, c2).sqrMagnitude > 1e-8f)
                q = Quaternion.LookRotation(c2, c1);
            return new Xf { pos = new Vector3(n[9], n[10], -n[11]), rot = q, scale = sc, has = true };
        }

        static Xf Apply(Transform t, Xf x) { if (x.has) { t.localPosition = x.pos; t.localRotation = x.rot; t.localScale = x.scale; } return x; }

        static readonly HashSet<string> UiTypes = new HashSet<string> {
            "Control", "ColorRect", "Label", "Button", "HSlider", "OptionButton", "Panel", "PanelContainer",
            "HBoxContainer", "VBoxContainer", "CenterContainer", "TextureRect", "SubViewportContainer",
            "CanvasLayer", "MarginContainer", "ScrollContainer", "GridContainer", "CheckBox", "LineEdit"
        };

        class Ctx
        {
            public Dictionary<string, object> root;
            public Dictionary<string, object> sub;
            public Dictionary<string, object> ext;
            public Dictionary<string, Transform> map = new Dictionary<string, Transform>();
            public string materialDir;
            public bool isLaunch;
            public HashSet<string> usedSub = new HashSet<string>();
            public Dictionary<string, Material> matCache = new Dictionary<string, Material>();
        }

        static Dictionary<string, object> D(Dictionary<string, object> d, string key)
        {
            object o; if (d != null && d.TryGetValue(key, out o) && o is Dictionary<string, object>) return (Dictionary<string, object>)o; return null;
        }
        static string S(Dictionary<string, object> d, string key, string def = null)
        {
            object o; if (d != null && d.TryGetValue(key, out o) && o is string) return (string)o; return def;
        }
        static string SubProps(Ctx c, string raw) { var id = SubId(raw); if (id == null) return null; var sd = D(c.sub, id); return sd == null ? null : (string)sd["type"] + "|" + id; }

        // =====================================================================
        // 入口
        // =====================================================================
        [MenuItem("Mute/重建 Launch 场景 (启动页)")]
        public static void BuildLaunch() { Build("launch_scene.json", "Assets/Scenes/Launch.scene", true); }

        [MenuItem("Mute/重建 Playground 场景 (试玩场)")]
        public static void BuildPlayground() { Build("playground_scene.json", "Assets/Scenes/Playground.scene", false); }

        [MenuItem("Mute/重建全部场景")]
        public static void BuildAll()
        {
            BuildLaunch();
            BuildPlayground();
            EditorBuildSettings.scenes = new[]
            {
                new EditorBuildSettingsScene("Assets/Scenes/Launch.scene", true),
                new EditorBuildSettingsScene("Assets/Scenes/Playground.scene", true),
            };
            AssetDatabase.SaveAssets();
            Debug.Log("[Mute] 场景重建完成");
        }

        static void Build(string jsonFile, string scenePath, bool isLaunch)
        {
            var text = File.ReadAllText(Path.Combine(Application.dataPath, "Editor/SceneData", jsonFile));
            var root = (Dictionary<string, object>)JsonParser.Parse(text);
            var ctx = new Ctx
            {
                root = root,
                sub = (Dictionary<string, object>)root["sub"],
                ext = (Dictionary<string, object>)root["ext"],
                isLaunch = isLaunch,
                materialDir = isLaunch ? "Assets/Materials/Launch" : "Assets/Materials/Playground",
            };
            Directory.CreateDirectory(Path.Combine(Application.dataPath, isLaunch ? "Materials/Launch" : "Materials/Playground"));

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var rootGo = new GameObject(isLaunch ? "启动页" : "试玩场");
            if (isLaunch) rootGo.AddComponent<Mute.LaunchController>(); else rootGo.AddComponent<Mute.PlaygroundController>();
            ctx.map[""] = rootGo.transform;

            var nodes = (List<object>)root["nodes"];
            object envSub = null;
            string envRaw = null;

            foreach (object o in nodes)
            {
                var n = (Dictionary<string, object>)o;
                string name = (string)n["name"];
                string type = (string)n["type"];
                string parent = n["parent"] as string;
                string pkey = (string.IsNullOrEmpty(parent) || parent == ".") ? "" : parent;
                string path = pkey == "" ? name : pkey + "/" + name;
                var props = (Dictionary<string, object>)n["props"];
                string header = n["header"] as string ?? "";

                bool parentOk = pkey == "" || ctx.map.ContainsKey(pkey);
                Transform pt = parentOk ? ctx.map[pkey] : null;

                // 三维视口（SubViewport 的 3D 世界）→ 建世界根（它挂在 UI 容器下，但在 Unity 里作为独立世界根）
                if (type == "SubViewport" && name == "三维视口")
                {
                    var vgo = new GameObject("三维视口");
                    vgo.transform.SetParent(rootGo.transform, false);
                    ctx.map[path] = vgo.transform;
                    continue;
                }

                if (!parentOk || pt == null) { ctx.map[path] = null; continue; } // 位于 UI / 已跳过子树
                if (UiTypes.Contains(type) || type == "SubViewport") { ctx.map[path] = null; continue; }

                switch (type)
                {
                    case "Node3D":
                    case "StaticBody3D":
                    case "CharacterBody3D":
                    case "Node":
                        {
                            if (name == "蒸汽")
                            {
                                // 蒸汽 由运行时 SteamFx 生成
                                var steamGo = new GameObject("蒸汽");
                                steamGo.transform.SetParent(pt, false);
                                Apply(steamGo.transform, ParseTransform(S(props, "transform")));
                                ctx.map[path] = steamGo.transform;
                                break;
                            }
                            var go = new GameObject(name);
                            go.transform.SetParent(pt, false);
                            Apply(go.transform, ParseTransform(S(props, "transform")));
                            ctx.map[path] = go.transform;
                            // 实例化 glb 的节点（模型）：挂上 FBX 预制体
                            if (header.Contains("instance=ExtResource"))
                            {
                                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Models/npc_base.fbx");
                                if (prefab != null)
                                {
                                    var inst = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                                    inst.name = "npc_base";
                                    inst.transform.SetParent(go.transform, false);
                                }
                            }
                            break;
                        }
                    case "MeshInstance3D":
                        {
                            var go = new GameObject(name);
                            go.transform.SetParent(pt, false);
                            var xf = ParseTransform(S(props, "transform"));
                            // 网格
                            var meshRaw = S(props, "mesh");
                            var meshId = SubId(meshRaw);
                            var meshDef = meshId != null ? D(ctx.sub, meshId) : null;
                            string meshType = meshDef != null ? (string)meshDef["type"] : "BoxMesh";
                            var mprops = meshDef != null ? (Dictionary<string, object>)meshDef["props"] : new Dictionary<string, object>();
                            Mesh mesh; Vector3 msz;
                            bool isQuad = false;
                            if (meshType == "QuadMesh" || meshType == "PlaneMesh")
                            {
                                // 镜像修正：S=diag(1,1,-1) 把 Godot 朝 +Z 的 Quad 变成从背面看（UV 左右颠倒），
                                // 改用 UV.x 翻转过的 Quad 网格，贴图方向即与 Godot 一致。
                                mesh = GetBuiltin("Quad"); // Unity 内置 Quad 从 -Z 面看即正像（Godot 的四元面朝 +Z，经 Z 镜像后等同 Unity 内置 Quad）
                                { var n2 = Nums(S(mprops, "size")); msz = n2.Count >= 2 ? new Vector3(n2[0], n2[1], 1f) : Vector3.one; } // QuadMesh.size 是 Vector2(w,h)
                                isQuad = true;
                            }
                            else
                            {
                                mesh = GetBuiltin("Cube");
                                msz = ParseVec3(S(mprops, "size"), Vector3.one);
                            }
                            _ = isQuad;
                            go.transform.localPosition = xf.pos; go.transform.localRotation = xf.rot;
                            go.transform.localScale = new Vector3(xf.scale.x * msz.x, xf.scale.y * msz.y, xf.scale.z * msz.z);

                            var mf = go.AddComponent<MeshFilter>(); mf.sharedMesh = mesh;
                            var mr = go.AddComponent<MeshRenderer>();
                            var matRaw = S(props, "material_override");
                            Material mat = MaterialFor(ctx, matRaw);
                            if (mat != null) mr.sharedMaterial = mat;
                            if (S(props, "cast_shadow") == "0") mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                            mr.receiveShadows = true;
                            ctx.map[path] = go.transform;
                            break;
                        }
                    case "Camera3D":
                        {
                            var go = new GameObject(name);
                            go.transform.SetParent(pt, false);
                            var xf = ParseTransform(S(props, "transform"));
                            go.transform.localPosition = xf.pos; go.transform.localRotation = xf.rot;
                            var cam = go.AddComponent<Camera>();
                            var proj = S(props, "projection", "0");
                            if (proj == "1") { cam.orthographic = true; cam.orthographicSize = float.Parse(S(props, "size", "5.4"), Inv) * 0.5f; } // Godot 的 size 是竖向高度，Unity 是半高
                            else { cam.orthographic = false; cam.fieldOfView = float.Parse(S(props, "fov", "66"), Inv); }
                            cam.nearClipPlane = 0.05f;
                            cam.farClipPlane = float.Parse(S(props, "far", "100"), Inv);
                            cam.tag = "MainCamera";
                            go.AddComponent<AudioListener>();
                            ctx.map[path] = go.transform;
                            break;
                        }
                    case "DirectionalLight3D":
                        {
                            var go = new GameObject(name);
                            go.transform.SetParent(pt, false);
                            var xf = ParseTransform(S(props, "transform"));
                            go.transform.localPosition = xf.pos; go.transform.localRotation = xf.rot;
                            var l = go.AddComponent<Light>(); l.type = LightType.Directional;
                            l.color = ParseColor(S(props, "light_color"), Color.white);
                            l.intensity = float.Parse(S(props, "light_energy", "1"), Inv);
                            bool sh = S(props, "shadow_enabled", "false") == "true";
                            l.shadows = sh ? LightShadows.Soft : LightShadows.None;
                            l.shadowStrength = float.Parse(S(props, "shadow_opacity", "0.85"), Inv);
                            l.shadowBias = 0.04f; l.shadowNormalBias = 0.4f;
                            ctx.map[path] = go.transform;
                            break;
                        }
                    case "OmniLight3D":
                        {
                            var go = new GameObject(name);
                            go.transform.SetParent(pt, false);
                            var xf = ParseTransform(S(props, "transform"));
                            go.transform.localPosition = xf.pos; go.transform.localRotation = xf.rot;
                            var l = go.AddComponent<Light>(); l.type = LightType.Point;
                            l.color = ParseColor(S(props, "light_color"), Color.white);
                            l.intensity = float.Parse(S(props, "light_energy", "1"), Inv);
                            l.range = float.Parse(S(props, "omni_range", "5"), Inv);
                            l.shadows = LightShadows.None;
                            // Godot 的 omni_attenuation 是衰减指数；Unity point light 固定平方反比衰减，这里保留原值供后续调参
                            ctx.map[path] = go.transform;
                            break;
                        }
                    case "CollisionShape3D":
                        {
                            // 挂在父节点（StaticBody3D）下，用子对象承载碰撞体
                            var shapeRaw = S(props, "shape");
                            var shapeId = SubId(shapeRaw);
                            var shapeDef = shapeId != null ? D(ctx.sub, shapeId) : null;
                            if (shapeDef == null) { ctx.map[path] = null; break; }
                            string st = (string)shapeDef["type"];
                            var sp = (Dictionary<string, object>)shapeDef["props"];
                            var xf = ParseTransform(S(props, "transform"));
                            var go = new GameObject("碰撞");
                            go.transform.SetParent(pt, false);
                            go.transform.localPosition = xf.pos; go.transform.localRotation = xf.rot;
                            if (st == "BoxShape3D")
                            {
                                var bc = go.AddComponent<BoxCollider>();
                                bc.size = ParseVec3(S(sp, "size"), Vector3.one);
                            }
                            else if (st == "WorldBoundaryShape3D")
                            {
                                // 无限平面 y=0 → 一块大薄板，顶面在 y=0
                                var bc = go.AddComponent<BoxCollider>();
                                bc.size = new Vector3(400f, 1f, 400f);
                                bc.center = new Vector3(0f, -0.5f, 0f);
                            }
                            else if (st == "CapsuleShape3D")
                            {
                                // 角色胶囊由 CharacterController 负责
                            }
                            ctx.map[path] = go.transform;
                            break;
                        }
                    case "WorldEnvironment":
                        {
                            envRaw = S(props, "environment");
                            break;
                        }
                    case "FogVolume":
                        break;
                    default:
                        ctx.map[path] = null;
                        break;
                }
            }

            // ---------- 场景级渲染设置 ----------
            if (envRaw != null)
            {
                var envId = SubId(envRaw);
                var envDef = D(ctx.sub, envId);
                var ep = (Dictionary<string, object>)envDef["props"];
                if (isLaunch)
                {
                    Color bg = ParseColor(S(ep, "background_color"), new Color(0.937f, 0.875f, 0.784f));
                    RenderSettings.skybox = null;
                    RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
                    Color amb = ParseColor(S(ep, "ambient_light_color"), Color.white);
                    float ambE = float.Parse(S(ep, "ambient_light_energy", "1"), Inv);
                    RenderSettings.ambientLight = new Color(amb.r * ambE, amb.g * ambE, amb.b * ambE, 1f);
                    RenderSettings.fog = false;
                    var cam = UnityEngine.Object.FindObjectOfType<Camera>();
                    if (cam != null) { cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = bg; }
                }
                else
                {
                    RenderSettings.skybox = null;
                    RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
                    Color amb = ParseColor(S(ep, "ambient_light_color"), Color.white);
                    float ambE = float.Parse(S(ep, "ambient_light_energy", "1"), Inv);
                    RenderSettings.ambientLight = new Color(amb.r * ambE, amb.g * ambE, amb.b * ambE, 1f);
                    bool fogOn = S(ep, "fog_enabled", "false") == "true";
                    RenderSettings.fog = fogOn;
                    RenderSettings.fogMode = FogMode.Exponential;
                    RenderSettings.fogDensity = float.Parse(S(ep, "fog_density", "0.01"), Inv);
                    RenderSettings.fogColor = ParseColor(S(ep, "fog_light_color"), Color.black);
                    var cam = UnityEngine.Object.FindObjectOfType<Camera>();
                    if (cam != null) { cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = RenderSettings.fogColor; }
                }
            }

            if (!isLaunch)
            {
                SetupPlayground(ctx, rootGo);
            }

            AssetDatabase.SaveAssets();
            EditorSceneManager.MarkSceneDirty(scene);
            bool ok = EditorSceneManager.SaveScene(scene, scenePath);
            Debug.Log("[Mute] saved scene " + scenePath + " ok=" + ok + " nodes=" + nodes.Count + " mats=" + ctx.matCache.Count);
        }

        static Mesh cubeMesh, quadMesh;
        static Mesh GetBuiltin(string kind)
        {
            if (kind == "Cube")
            {
                if (cubeMesh == null) cubeMesh = Resources.GetBuiltinResource<Mesh>("Cube.fbx");
                if (cubeMesh == null) cubeMesh = BuildCubeMesh();
                return cubeMesh;
            }
            if (quadMesh == null) quadMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            if (quadMesh == null) quadMesh = BuildQuadMesh();
            return quadMesh;
        }

        static Mesh quadMirror;
        static Mesh GetQuadMirror()
        {
            if (quadMirror != null) return quadMirror;
            const string assetPath = "Assets/Models/QuadMirror.asset";
            quadMirror = AssetDatabase.LoadAssetAtPath<Mesh>(assetPath);
            if (quadMirror != null) return quadMirror;
            var baseQuad = GetBuiltin("Quad");
            var m = UnityEngine.Object.Instantiate(baseQuad);
            m.name = "QuadMirror";
            var uv = m.uv;
            for (int i = 0; i < uv.Length; i++) uv[i] = new Vector2(1f - uv[i].x, uv[i].y);
            m.uv = uv;
            Directory.CreateDirectory(Path.Combine(Application.dataPath, "Models"));
            AssetDatabase.CreateAsset(m, assetPath);
            quadMirror = m;
            return quadMirror;
        }

        static Mesh BuildCubeMesh()
        {
            var g = GameObject.CreatePrimitive(PrimitiveType.Cube);
            var m = g.GetComponent<MeshFilter>().sharedMesh;
            return m;
        }
        static Mesh BuildQuadMesh()
        {
            var g = GameObject.CreatePrimitive(PrimitiveType.Quad);
            return g.GetComponent<MeshFilter>().sharedMesh;
        }

        // =====================================================================
        // 材质
        // =====================================================================
        static Material MaterialFor(Ctx ctx, string matRaw)
        {
            var id = SubId(matRaw);
            if (id == null) return null;
            if (ctx.matCache.TryGetValue(id, out var cached)) return cached;
            var def = D(ctx.sub, id);
            if (def == null) return null;
            var p = (Dictionary<string, object>)def["props"];

            bool unshaded = S(p, "shading_mode") == "0";
            bool hasTex = p.ContainsKey("albedo_texture");
            bool transparent = p.ContainsKey("transparency") && S(p, "transparency") != "0";
            bool additive = S(p, "blend_mode") == "1";
            Color col = ParseColor(S(p, "albedo_color"), Color.white);

            Shader sh = null;
            Material m;
            if (unshaded)
            {
                sh = Shader.Find("Mute/Unlit");
                m = new Material(sh);
                m.SetColor("_Color", col);
                if (hasTex) m.SetTexture("_MainTex", LoadTexture(ExtPath(ctx, S(p, "albedo_texture"))));
                if (additive) { m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha); m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.One); m.SetOverrideTag("RenderType", "Transparent"); m.renderQueue = 3000; }
            }
            else
            {
                sh = Shader.Find("Standard");
                m = new Material(sh);
                m.SetColor("_Color", col);
                m.SetFloat("_Glossiness", 0.02f);
                m.SetFloat("_Metallic", 0f);
                if (hasTex) m.SetTexture("_MainTex", LoadTexture(ExtPath(ctx, S(p, "albedo_texture"))));
                if (transparent || additive)
                {
                    m.SetFloat("_Mode", 2f);
                    m.SetOverrideTag("RenderType", "Transparent");
                    m.SetInt("_SrcBlend", additive ? (int)UnityEngine.Rendering.BlendMode.SrcAlpha : (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
                    m.SetInt("_DstBlend", additive ? (int)UnityEngine.Rendering.BlendMode.One : (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
                    m.SetInt("_ZWrite", 0);
                    m.DisableKeyword("_ALPHATEST_ON");
                    m.EnableKeyword("_ALPHABLEND_ON");
                    m.DisableKeyword("_ALPHAPREMULTIPLY_ON");
                    m.renderQueue = 3000;
                }
                if (S(p, "cull_mode") == "2") { m.SetFloat("_Cull", 0f); }
                if (S(p, "emission_enabled") == "true")
                {
                    Color em = ParseColor(S(p, "emission"), Color.black);
                    float emE = float.Parse(S(p, "emission_energy_multiplier", "1"), Inv);
                    m.EnableKeyword("_EMISSION");
                    m.SetColor("_EmissionColor", new Color(em.r * emE, em.g * emE, em.b * emE, 1f));
                    m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
                }
            }
            string path = ctx.materialDir + "/" + id + ".mat";
            if (File.Exists(path)) AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(m, path);
            ctx.matCache[id] = m;
            return m;
        }

        static string ExtPath(Ctx ctx, string extRaw)
        {
            var id = SubId(extRaw);
            if (id == null) return null;
            var ed = D(ctx.ext, id);
            return ed != null ? (string)ed["path"] : null;
        }

        static Texture2D LoadTexture(string resPath)
        {
            if (string.IsNullOrEmpty(resPath)) return null;
            string file = Path.GetFileName(resPath);
            string a = "Assets/Resources/Art/Launch/" + file;
            var t = AssetDatabase.LoadAssetAtPath<Texture2D>(a);
            if (t == null) t = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Resources/Art/Launch/tv/" + file);
            if (t == null) Debug.LogWarning("[Mute] texture not found for " + resPath);
            return t;
        }

        // =====================================================================
        // 试玩场：角色控制器 + 自动移动组件
        // =====================================================================
        static void SetupPlayground(Ctx ctx, GameObject rootGo)
        {
            var player = GameObject.Find("路人");
            if (player == null) return;
            var cc = player.GetComponent<CharacterController>();
            if (cc == null) cc = player.AddComponent<CharacterController>();
            cc.center = new Vector3(0f, 0.9f, 0f);
            cc.height = 1.8f; cc.radius = 0.32f;
            cc.stepOffset = 0.3f; cc.slopeLimit = 46f; cc.skinWidth = 0.04f;
            ctx.map["__player"] = player.transform;

            var fm = player.GetComponent<Mute.FreeMoveController>();
            if (fm == null) fm = player.AddComponent<Mute.FreeMoveController>();

            // 模型实例：npc_base（挂 Animator + 去掉右臂轨道的动画片段 + 预先算好的持灯右臂姿势）
            var model = player.transform.Find("模型");
            Transform npc = model != null ? model.Find("npc_base") : null;
            if (npc == null && model != null && model.childCount > 0) npc = model.GetChild(0);
            if (npc == null || npc.name != "npc_base") return;
            var anim = npc.GetComponent<Animator>();
            if (anim == null) anim = npc.gameObject.AddComponent<Animator>();
            var ctrl = BuildNpcController();
            if (ctrl != null) anim.runtimeAnimatorController = ctrl;

            // 姿势方向都在模型空间里给：+X 角色右、+Y 上、+Z 朝前（FBX 导入后 RIG_NPC 自带 270° X 旋转，所以基准根取 npc_base）
            Quaternion parentBasis = Quaternion.identity;
            var shoulder = FindDeepT(npc, "shoulder.R");
            if (shoulder != null) parentBasis = AccumRel(npc, shoulder);
            if (AimBone(npc, "upper_arm.R", parentBasis, new Vector3(-0.25f, -0.35f, 1.0f), out parentBasis, out Quaternion qUa)
                && AimBone(npc, "forearm.R", parentBasis, new Vector3(-0.10f, 0.55f, 1.0f), out parentBasis, out Quaternion qFa)
                && AimBone(npc, "hand.R", parentBasis, new Vector3(-0.05f, 0.35f, 1.0f), out _, out Quaternion qHa))
            {
                fm.armUpperRot = qUa; fm.armForeRot = qFa; fm.armHandRot = qHa; fm.hasArmPose = true;
            }
        }

        static Transform FindDeepT(Transform t, string name)
        {
            if (t.name == name) return t;
            foreach (Transform ch in t) { var r = FindDeepT(ch, name); if (r != null) return r; }
            return null;
        }

        /// <summary>骨骼相对骨架节点（RIG_NPC）的 rest 姿态旋转（不含 RIG_NPC 自身旋转）。</summary>
        static Quaternion AccumRel(Transform rig, Transform bone)
        {
            var stack = new List<Transform>();
            var cur = bone;
            while (cur != null && cur != rig) { stack.Add(cur); cur = cur.parent; }
            stack.Reverse();
            var q = Quaternion.identity;
            foreach (var t in stack) q = q * t.localRotation;
            return q;
        }

        static bool AimBone(Transform rig, string boneName, Quaternion parentGlobal, Vector3 desiredDir, out Quaternion newGlobal, out Quaternion localRot)
        {
            newGlobal = parentGlobal; localRot = Quaternion.identity;
            var b = FindDeepT(rig, boneName);
            if (b == null) return false;
            Quaternion gRest = AccumRel(rig, b);
            Vector3 curDir = (gRest * Vector3.up).normalized;
            Quaternion q = Quaternion.FromToRotation(curDir, desiredDir.normalized);
            newGlobal = q * gRest;
            localRot = Quaternion.Inverse(parentGlobal) * newGlobal;
            localRot = Quaternion.Normalize(localRot);
            return true;
        }

        static bool IsArmBonePath(string p)
        {
            return p == "upper_arm.R" || p == "forearm.R" || p == "hand.R"
                || p.EndsWith("/upper_arm.R") || p.EndsWith("/forearm.R") || p.EndsWith("/hand.R");
        }

        static AnimationClip MakeMaskedClip(AnimationClip src, string assetPath, string clipName)
        {
            if (File.Exists(assetPath)) AssetDatabase.DeleteAsset(assetPath);
            var clip = new AnimationClip { name = clipName, frameRate = src.frameRate > 0f ? src.frameRate : 30f, wrapMode = WrapMode.Loop };
            foreach (var b in AnimationUtility.GetCurveBindings(src))
            {
                if (IsArmBonePath(b.path)) continue;
                var curve = AnimationUtility.GetEditorCurve(src, b);
                if (curve != null) clip.SetCurve(b.path, b.type, b.propertyName, curve);
            }
            foreach (var b in AnimationUtility.GetObjectReferenceCurveBindings(src))
            {
                if (IsArmBonePath(b.path)) continue;
                var keys = AnimationUtility.GetObjectReferenceCurve(src, b);
                if (keys != null && keys.Length > 0) AnimationUtility.SetObjectReferenceCurve(clip, b, keys);
            }
            clip.EnsureQuaternionContinuity();
            AssetDatabase.CreateAsset(clip, assetPath);
            return clip;
        }

        static AnimatorController BuildNpcController()
        {
            const string dir = "Assets/Animations";
            if (!AssetDatabase.IsValidFolder(dir)) AssetDatabase.CreateFolder("Assets", "Animations");
            var clips = new Dictionary<string, AnimationClip>();
            foreach (var o in AssetDatabase.LoadAllAssetsAtPath("Assets/Models/npc_base.fbx"))
            {
                if (!(o is AnimationClip c) || c.name.StartsWith("__preview__")) continue;
                foreach (var key in new[] { "NPC_Idle", "NPC_Walk", "NPC_Run" })
                    if (c.name.EndsWith(key)) clips[key] = MakeMaskedClip(c, dir + "/" + key + ".anim", key);
            }
            if (clips.Count == 0) return null;
            string ctrlPath = dir + "/NpcField.controller";
            if (File.Exists(ctrlPath)) AssetDatabase.DeleteAsset(ctrlPath);
            var ctrl = AnimatorController.CreateAnimatorControllerAtPath(ctrlPath);
            var sm = ctrl.layers[0].stateMachine;
            foreach (var key in new[] { "NPC_Idle", "NPC_Walk", "NPC_Run" })
            {
                if (!clips.TryGetValue(key, out var clip)) continue;
                var st = sm.AddState(key); st.motion = clip;
                if (key == "NPC_Idle") sm.defaultState = st;
            }
            EditorUtility.SetDirty(ctrl);
            AssetDatabase.SaveAssets();
            return ctrl;
        }
    }
}