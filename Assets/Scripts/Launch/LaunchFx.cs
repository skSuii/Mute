using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Mute
{
    public partial class LaunchController
    {
        // =====================================================================
        // 互动定义
        // =====================================================================
        class TargetDef
        {
            public string id, label, sub, action; public Color accent; public float pad; public bool sideRight;
            public List<Transform> roots = new List<Transform>(); public List<Renderer> meshes = new List<Renderer>();
        }
        class Home { public Vector3 pos, rot, scale; }
        readonly List<TargetDef> targetOrder = new List<TargetDef>();
        readonly Dictionary<string, TargetDef> targetDefs = new Dictionary<string, TargetDef>();
        readonly Dictionary<string, Rect2> hitRects = new Dictionary<string, Rect2>();
        readonly Dictionary<string, List<Transform>> propNodes = new Dictionary<string, List<Transform>>();
        readonly Dictionary<string, List<Home>> propHome = new Dictionary<string, List<Home>>();
        readonly Dictionary<string, Vector3> propSpawn = new Dictionary<string, Vector3>();
        readonly HashSet<string> movable = new HashSet<string> { "milk", "pencil", "pot", "book", "mug", "paper", "cup" };
        readonly Dictionary<string, Vector3> drawerHome = new Dictionary<string, Vector3>();
        readonly Dictionary<string, bool> drawerOpen = new Dictionary<string, bool> { { "drawer_1", false }, { "drawer_2", false }, { "drawer_3", false } };
        string drawerFocusId = "";
        readonly Dictionary<string, int> calloutIdx = new Dictionary<string, int>();
        bool interactInited;
        string hoverId = "", hoverInfoKey = "";
        string pressId = ""; Vector2 pressPos; float pressT; string draggingId = ""; float dragPlaneY; Vector2 dragGrab;
        Transform knobL, knobR; Vector3 knobLHome, knobRHome;
        // 垃圾桶
        class TrashLand { public Vector3 pos, rot, scale; }
        static readonly string[] TRASH_IDS = { "trash_paper_1", "trash_paper_2", "trash_paper_3", "trash_cap", "trash_eraser" };
        static readonly Dictionary<string, string> TRASH_NODES = new Dictionary<string, string> { { "trash_paper_1", "纸团_1" }, { "trash_paper_2", "纸团_2" }, { "trash_paper_3", "纸团_3" }, { "trash_cap", "瓶盖" }, { "trash_eraser", "半块橡皮" } };
        static readonly Dictionary<string, string[]> TRASH_PICK_TEXT = new Dictionary<string, string[]> { { "trash_cap", new[] { "捡起一枚汽水瓶盖！", "限量款金色瓶盖！" } }, { "trash_eraser", new[] { "捡起半块橡皮", "还能用，别浪费" } } };
        readonly Dictionary<string, TrashLand> trashLand = new Dictionary<string, TrashLand>();
        readonly Dictionary<string, Transform> trashTweens = new Dictionary<string, Transform>();
        bool trashOpen, trashBusy; int trashOpSeq; readonly HashSet<string> trashGone = new HashSet<string>();
        string paperOriginTid = "";
        System.Random trashRng = new System.Random(20261222);

        const float HOLD_DRAG_TIME = 0.42f, HOLD_MOVE_TOL = 14f, DRAG_LIFT = 0.15f, DRAWER_SLIDE = 0.82f, DRAWER_TILT = 16f;
        const float DESK_X_MIN = -4.28f, DESK_X_MAX = 4.28f, DESK_Z_MIN = -1.36f, DESK_Z_MAX = 1.28f, TV_KEEP_OUT_X = 1.82f, TV_KEEP_OUT_Z = -0.62f;

        Transform PNode(string rel) => sceneT.Find(rel);
        Transform TNode(string rel) => tvT.Find(rel);
        static Vector3 Rad(float deg) => new Vector3(deg, deg, deg);
        float R(float a, float b) => a + (float)trashRng.NextDouble() * (b - a);

        void RegProp(string id, params Transform[] nodes)
        {
            var arr = new List<Transform>(); var homes = new List<Home>();
            foreach (var n in nodes) { if (n == null) { Debug.LogWarning("[启动页] 互动节点缺失 " + id); continue; } arr.Add(n); homes.Add(new Home { pos = n.localPosition, rot = n.localEulerAngles, scale = n.localScale }); }
            propNodes[id] = arr; propHome[id] = homes;
        }
        void ClearProp(string id)
        {
            if (!propNodes.TryGetValue(id, out var arr)) return;
            var homes = propHome[id];
            for (int i = 0; i < arr.Count; i++)
            {
                var n = arr[i]; if (n == null) continue;
                tw.Kill(n); n.localPosition = homes[i].pos; n.localEulerAngles = homes[i].rot; n.localScale = homes[i].scale;
            }
        }
        void CollectMeshesRec(Transform t, List<Renderer> outp)
        {
            var r = t.GetComponent<Renderer>(); if (r != null) outp.Add(r);
            foreach (Transform ch in t) CollectMeshesRec(ch, outp);
        }
        void AddTarget(string id, string label, string sub, Color accent, string action, float pad, bool sideRight, params Transform[] roots)
        {
            var d = new TargetDef { id = id, label = label, sub = sub, accent = accent, action = action, pad = pad, sideRight = sideRight };
            foreach (var r in roots)
            {
                if (r == null) { Debug.LogWarning("[启动页] 命中节点缺失 " + id); continue; }
                d.roots.Add(r); CollectMeshesRec(r, d.meshes);
            }
            targetDefs[id] = d; targetOrder.Add(d); hitRects[id] = new Rect2();
        }

        void SetupInteractions()
        {
            knobL = TNode("旋钮_左"); knobR = TNode("旋钮_右");
            if (knobL != null) knobLHome = knobL.localEulerAngles;
            if (knobR != null) knobRHome = knobR.localEulerAngles;

            RegProp("milk", PNode("草莓牛奶"));
            RegProp("pencil", PNode("铅笔"));
            RegProp("pot", PNode("小盆栽"), PNode("小盆栽/花"), PNode("小盆栽/花心"));
            RegProp("book", PNode("书堆"), PNode("书堆/书_蓝_封"), PNode("书堆/书_蓝_页"), PNode("书堆/书_粉_封"), PNode("书堆/书_粉_页"), PNode("书堆/书_米_封"), PNode("书堆/书_米_页"));
            RegProp("mug", PNode("马克杯"));
            RegProp("paper", PNode("稿纸堆"), PNode("稿纸堆/纸_3"), PNode("稿纸堆/纸_4"), PNode("稿纸堆/顶页"));
            RegProp("cup", PNode("笔筒"), PNode("笔筒/铅笔_玫"), PNode("笔筒/铅笔_黄"), PNode("笔筒/铅笔_绿"));
            for (int i = 1; i <= 3; i++) { RegProp("drawer_" + i, deskT.Find("抽屉_" + i)); drawerHome["drawer_" + i] = propHome["drawer_" + i][0].pos; }
            RegProp("trash_bin", PNode("垃圾桶"));
            RegProp("antenna", TNode("天线_左"), TNode("天线_右"));
            foreach (var mid in movable) propSpawn[mid] = propHome[mid][0].pos;

            var trashRoot = PNode("垃圾物品");
            foreach (var tid in TRASH_IDS)
            {
                var tn = trashRoot != null ? trashRoot.Find(TRASH_NODES[tid]) : null;
                if (tn != null) trashLand[tid] = new TrashLand { pos = tn.localPosition, rot = tn.localEulerAngles, scale = tn.localScale };
            }

            // ---- 目标表（顺序即命中优先级）----
            AddTarget("milk", "草莓牛奶", "点一下 · 咕嘟咕嘟", Us.Hex("E0476F"), "milk", 5f, false, PNode("草莓牛奶"));
            AddTarget("pencil", "铅笔", "点一下 · 转一圈", Us.Hex("C99A2E"), "pencil", 8f, false, PNode("铅笔"));
            AddTarget("pot", "小盆栽", "戳一下 · 会开花", Us.Hex("4E9670"), "pot", 6f, false, PNode("小盆栽"));
            AddTarget("book", "书堆", "点一下 · 抖一抖", Us.Hex("C2427E"), "book", 6f, false, PNode("书堆"));
            AddTarget("mug", "马克杯", "点一下 · 冒热气", Us.Hex("D9578E"), "mug", 6f, false, PNode("马克杯"));
            AddTarget("paper", "稿纸堆", "点一下 · 翻一页", Us.Hex("B27A55"), "paper", 6f, false, PNode("稿纸堆"));
            AddTarget("cup", "笔筒", "摇一摇 · 啵！", Us.Hex("5B86B3"), "cup", 5f, false, PNode("笔筒"));
            for (int i = 0; i < TRASH_IDS.Length; i++)
            {
                string tid = TRASH_IDS[i]; var tnode = trashRoot != null ? trashRoot.Find(TRASH_NODES[tid]) : null;
                if (tid.StartsWith("trash_paper")) AddTarget(tid, "纸团 " + (i + 1), "点一下 · 展开看看写了什么", Us.Hex("D9C7A0"), "unfold", 8f, false, tnode);
                else if (tid == "trash_cap") AddTarget(tid, "汽水瓶盖", "点一下 · 捡起来", Us.Hex("E0B24C"), "pick", 6f, false, tnode);
                else AddTarget(tid, "半块橡皮", "点一下 · 捡起来", Us.Hex("E48AA4"), "pick", 6f, false, tnode);
            }
            AddTarget("trash_bin", "垃圾桶", "倒一倒 · 看看里面有什么", Us.Hex("5B86B3"), "trash", 5f, false, PNode("垃圾桶"));
            AddTarget("tv_antenna", "兔耳天线", "拨一下 · 调信号", Us.Hex("C2427E"), "tv_antenna", 8f, false, TNode("天线座"), TNode("天线_左"), TNode("天线_右"));
            AddTarget("tv_knob_l", "画面模式", "标准 → 暖光 → 冷调", Us.Hex("C2427E"), "tv_picture", 10f, true, TNode("旋钮_左"));
            AddTarget("tv_knob_r", "换台", "点一下下一台 · 右键上一台", Us.Hex("C2427E"), "tv_next", 10f, true, TNode("旋钮_右"));
            AddTarget("tv_power", "电视开关", "点一下：待机 / 开机", Us.Hex("C2427E"), "tv_power", 8f, true, TNode("3D电源按钮"));
            AddTarget("tv_screen", "换台", "左键下一台 · 右键上一台 · 滚轮也行", Us.Hex("C2427E"), "tv_next", 0f, false, TNode("屏幕"));
            var body = new List<Transform> { TNode("机身"), TNode("顶盖"), TNode("底饰条"), TNode("前面板"), TNode("屏幕框"), TNode("屏幕"), TNode("铭牌"), TNode("旋钮面板"), TNode("左脚"), TNode("右脚") };
            for (int i = 1; i <= 5; i++) body.Add(TNode("喇叭槽_" + i));
            AddTarget("tv_body", "换台", "左键下一台 · 右键上一台", Us.Hex("C2427E"), "tv_next", 0f, false, body.ToArray());
            for (int i = 1; i <= 3; i++) AddTarget("drawer_" + i, "抽屉", "拉一下 · 看看里面", Us.Hex("A56A4E"), "drawer", 4f, false, deskT.Find("抽屉_" + i + "/面板组"));
            AddTarget("window", "窗户", "点一下 · 拉上 / 拉开窗帘", Us.Hex("7FA7C9"), "curtain", 4f, false, PNode("窗户/玻璃"));
            AddTarget("lamp", "台灯", "拉一下拉绳 · 开灯 / 关灯", Us.Hex("E0A040"), "lamp", 6f, true, PNode("台灯/灯罩"), PNode("台灯/拉绳组"));
            interactInited = true;
        }

        void SetupStageAudio()
        {
            if (snd == null) return;
            snd.setup_stage3d(TNode("屏幕").position, cam);
            var map = new Dictionary<string, string> { { "fx_milk", "milk" }, { "fx_mug", "mug" }, { "fx_paper", "paper" }, { "fx_cup", "cup" }, { "fx_book", "book" }, { "fx_pencil", "pencil" }, { "fx_pot", "pot" } };
            foreach (var kv in map) if (propNodes.TryGetValue(kv.Value, out var arr) && arr.Count > 0) snd.set_stage_prop_pos(kv.Key, arr[0].position);
            for (int i = 1; i <= 3; i++) if (propNodes.TryGetValue("drawer_" + i, out var arr2) && arr2.Count > 0) snd.set_stage_prop_pos("fx_drawer_" + i, arr2[0].position);
            if (propNodes.TryGetValue("drawer_1", out var d1) && d1.Count > 0) snd.set_stage_prop_pos("fx_drawer", d1[0].position);
        }

        // =====================================================================
        // 命中测试 / 悬停
        // =====================================================================
        bool CanInteract() => interactInited && cam != null && introDone && !starting && !modalOpen && !inChapter && !weatherOpen && !paper.paper_open;

        Vector2 WorldToCanvas(Vector3 wp) { Vector3 vp = cam.WorldToViewportPoint(wp); return new Vector2(vp.x * canvasSize.x, (1f - vp.y) * canvasSize.y); }

        Rect2 RectForTarget(TargetDef d)
        {
            float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f; bool any = false;
            foreach (var mr in d.meshes)
            {
                if (mr == null || !mr.gameObject.activeInHierarchy) continue;
                Bounds b = mr.bounds;
                for (int ci = 0; ci < 8; ci++)
                {
                    Vector3 wp = new Vector3((ci & 1) == 0 ? b.min.x : b.max.x, (ci & 2) == 0 ? b.min.y : b.max.y, (ci & 4) == 0 ? b.min.z : b.max.z);
                    Vector3 vp = cam.WorldToViewportPoint(wp);
                    if (!IsFinite(vp.x) || !IsFinite(vp.y)) continue;
                    float cx = vp.x * canvasSize.x, cy = (1f - vp.y) * canvasSize.y;
                    if (cx < x0) x0 = cx; if (cy < y0) y0 = cy; if (cx > x1) x1 = cx; if (cy > y1) y1 = cy;
                    any = true;
                }
            }
            if (!any) return new Rect2();
            float pad = d.pad;
            return new Rect2(x0 - pad, y0 - pad, (x1 - x0) + pad * 2f, (y1 - y0) + pad * 2f);
        }
        static bool IsFinite(float f) => !float.IsNaN(f) && !float.IsInfinity(f);

        void RefreshHitRects()
        {
            if (!interactInited || cam == null) return;
            foreach (var d in targetOrder) hitRects[d.id] = RectForTarget(d);
        }

        string HitTest(Vector2 pos)
        {
            if (!interactInited) return "";
            if (hintRt != null && hintRt.gameObject.activeSelf && hintGroup != null && hintGroup.alpha > 0.25f && pos.x >= hintLeft && pos.x <= hintLeft + hintW && pos.y >= hintTop && pos.y <= hintTop + hintH && Mathf.Abs(pos.x - (canvasSize.x * 0.5f)) < hintW * 0.5f + 2f) return "";
            foreach (var d in targetOrder)
            {
                var r = hitRects[d.id];
                if (r.width > 0f && r.HasPoint(pos)) return d.id;
            }
            return "";
        }
        float hintLeft => Mathf.Round(canvasSize.x * 0.5f - hintW * 0.5f);
        float hintTop => Mathf.Round(canvasSize.y - 76f);

        void OverviewHoverInfo(string id, out string label, out string sub, out Color accent, out bool sideRight)
        {
            var d = targetDefs[id]; label = d.label; sub = d.sub; accent = d.accent; sideRight = d.sideRight;
            if (!tv.is_powered())
            {
                if (d.action == "tv_next") { label = "打开电视"; sub = "点一下开机 · 开机后可换台"; }
                else if (d.action == "tv_picture") sub = "先开电视，再调画面";
            }
            if (d.action == "drawer" && drawerOpen.TryGetValue(id, out bool od) && od) { label = "抽屉 · 开着"; sub = "再点一下 · 推回去"; }
            else if (d.action == "trash")
            {
                if (trashOpen) { label = "垃圾桶 · 空啦"; sub = trashGone.Count < TRASH_IDS.Length ? "再点一下 · 把东西收回去" : "东西都被你捡走了，再点一下收桶"; }
                else { label = "垃圾桶"; sub = "点一下 · 把里面的东西倒出来"; }
            }
            else if (d.action == "curtain")
            {
                var meta = weatherShow.current_meta();
                string wname = MiniJson.Str(meta, "name", weatherId);
                var rtm = weatherShow.real_time_meta();
                string ph = rtm != null ? MiniJson.Str(rtm, "phase", "") : "", clk = rtm != null ? MiniJson.Str(rtm, "clock", "") : "";
                label = "窗户 · " + wname;
                string now = (ph != "" && clk != "") ? ("此刻 " + ph + " " + clk + " · ") : "";
                sub = curtainClosed ? (now + "点一下 · 拉开窗帘") : (now + "点一下 · 拉上窗帘");
            }
        }

        void ClearHover()
        {
            hoverId = ""; hoverInfoKey = "";
            hoverIdleT = 0f; hoverLostT = 0f;
            if (overlay != null) overlay.clear_hover();
        }

        void UpdateHover(Vector2 pos)
        {
            if (!CanInteract()) { if (hoverId != "") ClearHover(); return; }
            string id = HitTest(pos);
            if (btnSettingsRt != null && btnSettingsRt.gameObject.activeInHierarchy && RectTransformUtility.RectangleContainsScreenPoint(btnSettingsRt, ActiveMouseScreen(), null)) id = "";
            if (id == "")
            {
                if (hoverId != "") ClearHover();
                return;
            }
            hoverId = id;
            var rect = hitRects.TryGetValue(id, out var rr) ? rr : new Rect2();
            OverviewHoverInfo(id, out string label, out string sub, out Color accent, out bool sideRight);
            hoverInfoKey = label + "|" + sub;
            if (overlay != null) overlay.set_hover(rect, label, sub, accent, sideRight);
        }
        void RefreshHoverNow()
        {
            if (hoverId != "" && hitRects.ContainsKey(hoverId))
            {
                OverviewHoverInfo(hoverId, out string label, out string sub, out Color accent, out bool sideRight);
                hoverInfoKey = label + "|" + sub;
                overlay.set_hover(hitRects[hoverId], label, sub, accent, sideRight);
            }
        }

        void ResetInteractions()
        {
            ClearHover();
            tw.KillAll();
            foreach (var id in propNodes.Keys)
            {
                var arr = propNodes[id]; var homes = propHome[id];
                for (int i = 0; i < arr.Count; i++) { var n = arr[i]; if (n == null) continue; n.localPosition = homes[i].pos; n.localEulerAngles = homes[i].rot; n.localScale = homes[i].scale; }
            }
            if (knobL != null) { tw.Kill(knobL); knobL.localEulerAngles = knobLHome; }
            if (knobR != null) { tw.Kill(knobR); knobR.localEulerAngles = knobRHome; }
            var sc = TNode("屏幕"); if (sc != null) { tw.Kill(sc); sc.localScale = new Vector3(1.98f, 1.485f, 1f); }
            tvKnobLSteps = 0; tvKnobRSteps = 0; tvPicMode = 0; tvFlash = 0f;
            look = Vector2.zero; lookNow = Vector2.zero; hasMouseMotion = false; mouseMoveAcc = 0f; mouseMovedThisFrame = false; pointerInsideWindow = true; hoverIdleT = 0f; hoverLostT = 0f; hoverDismissed = false; hoverAnchorPos = new Vector2(-999, -999);
            lastMousePos = new Vector2(-999, -999); mousePos = lastMousePos;
            if (overlay != null) overlay.clear_all();
            CancelPress(); draggingId = "";
            ResetDrawersInstant(); TrashResetInstant();
            paperOriginTid = "";
            if (paper != null) paper.CloseSilent();
            CloseWeatherPanel();
        }
        string NextCallout(string id, params string[] texts)
        {
            calloutIdx.TryGetValue(id, out int i); i = (i + 1) % texts.Length; calloutIdx[id] = i; return texts[i];
        }
        void Say(string targetId, Vector2 clickPos, string text, Color accent, int burstAmount = 10)
        {
            if (overlay == null) return;
            Vector2 anchor = clickPos;
            if (hitRects.TryGetValue(targetId, out var r) && r.width > 0f) anchor = new Vector2(r.center.x, r.yMin);
            overlay.callout(anchor, text, accent);
            if (burstAmount > 0) overlay.burst(clickPos, accent, burstAmount, 1f);
        }

        // =====================================================================
        // 触发
        // =====================================================================
        bool IsTvChannelTarget(string id) => !string.IsNullOrEmpty(id) && targetDefs.TryGetValue(id, out var d) && d.action == "tv_next";
        void TriggerTvChannel(int dir, Vector2 pos) => SwitchTvChannel(dir, pos);

        void SwitchTvChannel(int dir, Vector2 clickPos)
        {
            if (!tv.is_powered()) { SetTvPower(true, clickPos); return; }
            var ch = tv.switch_channel(dir);
            if (ch.Count == 0) return;
            tvKnobRSteps += dir;
            if (knobR != null)
            {
                var target = knobRHome; target.z = knobRHome.z - tvKnobRSteps * 60f;
                tw.Kill(knobR); tw.Add(knobR, TweenLite.Rot, target, 0f, 0.28f, TweenLite.OutBack);
            }
            var screen = TNode("屏幕");
            if (screen != null)
            {
                // 注意：屏幕 quad 的基准缩放是 1.98×1.485（见 LaunchController.Awake），换台回弹必须回到这个尺寸而不是 one
                Vector3 sBase = new Vector3(1.98f, 1.485f, 1f);
                tw.Kill(screen); screen.localScale = sBase;
                tw.Add(screen, TweenLite.Scale, new Vector3(1.98f * 1.032f, 1.485f * 1.026f, 1f), 0f, 0.08f, TweenLite.SineOut);
                tw.Add(screen, TweenLite.Scale, sBase, 0.08f, 0.26f, TweenLite.OutBack);
            }
            tvFlash = 0.38f;
            Vector2 p = clickPos;
            if (p.sqrMagnitude < 0.01f && hitRects.TryGetValue("tv_knob_r", out var r)) p = r.center;
            overlay.burst(p, Us.Hex("C2427E"), 10, 0.9f);
        }
        void TriggerTvPower(Vector2 clickPos) => SetTvPower(!tv.is_powered(), clickPos);
        void SetTvPower(bool on, Vector2 clickPos)
        {
            snd.play_sfx("tv_knob");
            tv.set_power(on, true);
            tvFlash = on ? 0.24f : 0f;
            Vector2 p = clickPos;
            if (p.sqrMagnitude < 0.01f && hitRects.TryGetValue("tv_power", out var r)) p = r.center;
            overlay.burst(p, on ? Us.Hex("FF7FB0") : Us.Hex("7C6B85"), 9, 0.9f);
            Say("tv_power", p, on ? "开机！" : "待机", on ? Us.Hex("C2427E") : Us.Hex("6A5E76"), 0);
        }
        void TriggerTvPicture(Vector2 clickPos)
        {
            if (!tv.is_powered()) { SetTvPower(true, clickPos); return; }
            tvPicMode = (tvPicMode + 1) % PIC_TINTS.Length;
            tvKnobLSteps += 1;
            snd.play_sfx("tv_knob");
            if (knobL != null)
            {
                var target = knobLHome; target.z = knobLHome.z - tvKnobLSteps * 90f;
                tw.Kill(knobL); tw.Add(knobL, TweenLite.Rot, target, 0f, 0.24f, TweenLite.OutBack);
            }
            tvFlash = 0.16f;
            Say("tv_knob_l", clickPos, "画面 · " + PIC_NAMES[tvPicMode], Us.Hex("C2427E"), 8);
        }
        void TriggerAntenna(Vector2 clickPos)
        {
            ClearProp("antenna");
            if (propNodes.TryGetValue("antenna", out var arr))
            {
                float[] signs = { 1f, -1f };
                for (int i = 0; i < arr.Count; i++)
                {
                    var n = arr[i]; var hr = propHome["antenna"][i].rot;
                    tw.Add(n, TweenLite.Rot, hr + new Vector3(0, 0, signs[i] * 18.3f), 0f, 0.08f, TweenLite.OutBack);
                    tw.Add(n, TweenLite.Rot, hr - new Vector3(0, 0, signs[i] * 11.5f), 0.08f, 0.11f, TweenLite.SineInOut);
                    tw.Add(n, TweenLite.Rot, hr + new Vector3(0, 0, signs[i] * 4.6f), 0.19f, 0.12f, TweenLite.SineInOut);
                    tw.Add(n, TweenLite.Rot, hr, 0.31f, 0.20f, TweenLite.OutBack);
                }
            }
            if (tv.is_powered())
            {
                tv.signal_burst(0.42f); tvFlash = 0.24f;
                Say("tv_antenna", clickPos, NextCallout("antenna", "沙沙——信号+1", "有了有了！", "再拨一下试试"), Us.Hex("C2427E"), 10);
            }
            else
            {
                snd.play_sfx("tv_knob", 0.86f, -4f);
                Say("tv_antenna", clickPos, "晃了晃", Us.Hex("6A5E76"), 6);
            }
        }

        void TriggerTarget(string id, Vector2 screenPos)
        {
            if (!targetDefs.TryGetValue(id, out var d)) return;
            switch (d.action)
            {
                case "tv_next": TriggerTvChannel(1, screenPos); break;
                case "tv_picture": TriggerTvPicture(screenPos); break;
                case "tv_power": TriggerTvPower(screenPos); break;
                case "tv_antenna": TriggerAntenna(screenPos); break;
                case "milk": FxMilk(screenPos); break;
                case "mug": FxMug(screenPos); break;
                case "paper": FxPaper(screenPos); break;
                case "cup": FxCup(screenPos); break;
                case "book": FxBook(screenPos); break;
                case "pencil": FxPencil(screenPos); break;
                case "pot": FxPot(screenPos); break;
                case "drawer": FxDrawer(id, screenPos); break;
                case "trash": TrashClick(screenPos); break;
                case "unfold": UnfoldPaper(id, screenPos); break;
                case "pick": PickTrash(id, screenPos); break;
                case "curtain": ToggleCurtain(); break;
                case "lamp": TriggerLamp(screenPos); break;
            }
            if (hoverId == id && CanInteract())
            {
                UpdateHover(mousePos);
                // 点击选中物品后不一直挂着标签：只再停留约 0.9 秒就自动淡出（鼠标再明显移动才会重新出现）
                if (hoverId != "") { hoverIdleT = HOVER_IDLE_HIDE - HOVER_CLICK_LINGER; hoverLostT = 0f; hoverAnchorPos = mousePos; hoverDismissed = false; }
            }
        }

        // =====================================================================
        // 小物特效
        // =====================================================================
        void FxMilk(Vector2 clickPos)
        {
            ClearProp("milk"); var n = PNode("草莓牛奶"); if (n == null) return;
            snd.play_sfx("fx_milk");
            var hp = propHome["milk"][0].pos; var hr = propHome["milk"][0].rot; var hs = propHome["milk"][0].scale;
            tw.Add(n, TweenLite.Pos, hp + new Vector3(0f, 0.42f, 0.02f), 0f, 0.16f, TweenLite.OutBack);
            tw.Add(n, TweenLite.Pos, hp, 0.16f, 0.34f, TweenLite.OutBounce);
            tw.Add(n, TweenLite.Rot, hr + new Vector3(5.7f, 35.5f, -12.6f), 0f, 0.16f, TweenLite.SineOut);
            tw.Add(n, TweenLite.Rot, hr, 0.16f, 0.34f, TweenLite.OutBack);
            tw.Add(n, TweenLite.Scale, new Vector3(hs.x * 1.12f, hs.y * 0.84f, hs.z * 1.12f), 0f, 0.06f, TweenLite.Linear);
            tw.Add(n, TweenLite.Scale, hs, 0.06f, 0.28f, TweenLite.OutElastic);
            Say("milk", clickPos, NextCallout("milk", "咕嘟咕嘟！", "草莓牛奶！", "再喝一口"), Us.Hex("E0476F"), 12);
        }
        void FxMug(Vector2 clickPos)
        {
            ClearProp("mug"); var n = PNode("马克杯"); if (n == null) return;
            snd.play_sfx("fx_mug");
            var hp = propHome["mug"][0].pos; var hr = propHome["mug"][0].rot; var hs = propHome["mug"][0].scale;
            tw.Add(n, TweenLite.Pos, hp + new Vector3(0f, 0.19f, 0f), 0f, 0.11f, TweenLite.OutBack);
            tw.Add(n, TweenLite.Pos, hp, 0.11f, 0.30f, TweenLite.OutBounce);
            tw.Add(n, TweenLite.Rot, hr + new Vector3(4.6f, 8f, -14.9f), 0f, 0.11f, TweenLite.SineOut);
            tw.Add(n, TweenLite.Rot, hr, 0.11f, 0.32f, TweenLite.OutBack);
            tw.Add(n, TweenLite.Scale, new Vector3(hs.x * 1.07f, hs.y * 0.90f, hs.z * 1.07f), 0f, 0.05f, TweenLite.Linear);
            tw.Add(n, TweenLite.Scale, hs, 0.05f, 0.28f, TweenLite.OutElastic);
            if (steamFx != null) steamFx.burst();
            Say("mug", clickPos, NextCallout("mug", "呼——暖乎乎的", "小心烫！", "再来一口热茶"), Us.Hex("D9578E"), 11);
        }
        void FxPaper(Vector2 clickPos)
        {
            ClearProp("paper");
            var arr = propNodes["paper"]; if (arr.Count < 4) return;
            var root = arr[0]; var p3 = arr[1]; var p4 = arr[2]; var top = arr[3];
            snd.play_sfx("fx_paper");
            var hr0 = propHome["paper"][0].rot;
            tw.Add(root, TweenLite.Rot, hr0 + new Vector3(0, 0, -3.2f), 0f, 0.10f, TweenLite.SineOut);
            tw.Add(root, TweenLite.Rot, hr0, 0.10f, 0.32f, TweenLite.OutBack);
            int[] idxs = { 2, 3 };
            foreach (int idx in idxs)
            {
                var n = idx == 2 ? p4 : top; var hp = propHome["paper"][idx].pos; var hr = propHome["paper"][idx].rot;
                tw.Add(n, TweenLite.Pos, hp + new Vector3(0.02f, 0.24f, 0.05f), 0.02f, 0.16f, TweenLite.OutBack);
                tw.Add(n, TweenLite.Pos, hp, 0.18f, 0.32f, TweenLite.OutBounce);
                tw.Add(n, TweenLite.Rot, hr + new Vector3(-34f, 22f, 3f), 0.02f, 0.16f, TweenLite.SineOut);
                tw.Add(n, TweenLite.Rot, hr, 0.18f, 0.32f, TweenLite.OutBack);
            }
            var hp3 = propHome["paper"][1].pos; var hr3 = propHome["paper"][1].rot;
            tw.Add(p3, TweenLite.Pos, hp3 + new Vector3(-0.02f, 0.10f, -0.02f), 0.04f, 0.14f, TweenLite.SineOut);
            tw.Add(p3, TweenLite.Pos, hp3, 0.18f, 0.30f, TweenLite.OutBounce);
            tw.Add(p3, TweenLite.Rot, hr3 + new Vector3(-8f, -16f, 0f), 0.04f, 0.14f, TweenLite.SineOut);
            tw.Add(p3, TweenLite.Rot, hr3, 0.18f, 0.30f, TweenLite.OutBack);
            Say("paper", clickPos, NextCallout("paper", "哗啦——翻一页", "下一页写着……", "再翻一张"), Us.Hex("B27A55"), 10);
        }
        void FxCup(Vector2 clickPos)
        {
            ClearProp("cup"); var arr = propNodes["cup"]; if (arr.Count == 0) return;
            var root = arr[0];
            snd.play_sfx("fx_cup");
            var hr0 = propHome["cup"][0].rot;
            tw.Add(root, TweenLite.Rot, hr0 + new Vector3(1.1f, 0f, -6f), 0f, 0.08f, TweenLite.SineOut);
            tw.Add(root, TweenLite.Rot, hr0 + new Vector3(-0.6f, 0f, 4f), 0.08f, 0.10f, TweenLite.SineInOut);
            tw.Add(root, TweenLite.Rot, hr0, 0.18f, 0.22f, TweenLite.OutBack);
            float[] lifts = { 0.26f, 0.35f, 0.20f }; float[] delays = { 0.02f, 0.06f, 0.10f }; float[] tilts = { -12.6f, 9.2f, -6.9f };
            for (int i = 0; i < 3 && i + 1 < arr.Count; i++)
            {
                var n = arr[i + 1]; var hp = propHome["cup"][i + 1].pos; var hr = propHome["cup"][i + 1].rot;
                tw.Add(n, TweenLite.Pos, hp + new Vector3(0f, lifts[i], 0f), delays[i], 0.15f, TweenLite.OutBack);
                tw.Add(n, TweenLite.Pos, hp, delays[i] + 0.15f, 0.30f, TweenLite.OutBounce);
                tw.Add(n, TweenLite.Rot, hr + new Vector3(0f, 0f, tilts[i]), delays[i], 0.15f, TweenLite.SineOut);
                tw.Add(n, TweenLite.Rot, hr, delays[i] + 0.15f, 0.30f, TweenLite.OutBack);
            }
            Say("cup", clickPos, NextCallout("cup", "啵！三支铅笔", "跳、跳、跳！", "铅笔体操时间"), Us.Hex("5B86B3"), 12);
        }
        void FxBook(Vector2 clickPos)
        {
            ClearProp("book"); var arr = propNodes["book"]; if (arr.Count == 0) return;
            var root = arr[0];
            snd.play_sfx("fx_book");
            var hr0 = propHome["book"][0].rot;
            tw.Add(root, TweenLite.Rot, hr0 + new Vector3(0, 0, 2.4f), 0f, 0.08f, TweenLite.SineOut);
            tw.Add(root, TweenLite.Rot, hr0, 0.08f, 0.30f, TweenLite.OutBack);
            float[,] g = { { 1, 2, 0.07f, 0.10f, 0.04f, 0.00f }, { 3, 4, 0.15f, -0.16f, -0.05f, 0.05f }, { 5, 6, 0.28f, 0.26f, 0.06f, 0.10f } };
            for (int gi = 0; gi < 3; gi++)
            {
                float delay = g[gi, 5], lift = g[gi, 2], dyaw = g[gi, 3] * Mathf.Rad2Deg, droll = g[gi, 4] * Mathf.Rad2Deg;
                for (int k = 0; k < 2; k++)
                {
                    int idx = (int)g[gi, k]; if (idx >= arr.Count) continue;
                    var n = arr[idx]; var hp = propHome["book"][idx].pos; var hr = propHome["book"][idx].rot;
                    tw.Add(n, TweenLite.Pos, hp + new Vector3(0f, lift, 0f), delay, 0.14f, TweenLite.OutBack);
                    tw.Add(n, TweenLite.Pos, hp, delay + 0.14f, 0.30f, TweenLite.OutBounce);
                    tw.Add(n, TweenLite.Rot, hr + new Vector3(0f, dyaw, droll), delay, 0.14f, TweenLite.SineOut);
                    tw.Add(n, TweenLite.Rot, hr, delay + 0.14f, 0.30f, TweenLite.OutBack);
                }
            }
            Say("book", clickPos, NextCallout("book", "咚、咚、咚", "书页抖了抖", "最上面是哪本？"), Us.Hex("C2427E"), 12);
        }
        void FxPencil(Vector2 clickPos)
        {
            ClearProp("pencil"); var n = PNode("铅笔"); if (n == null) return;
            snd.play_sfx("fx_pencil");
            var hp = propHome["pencil"][0].pos; var hr = propHome["pencil"][0].rot;
            tw.Add(n, TweenLite.Pos, hp + new Vector3(0f, 0.26f, 0.02f), 0f, 0.14f, TweenLite.OutBack);
            tw.Add(n, TweenLite.Pos, hp, 0.14f, 0.28f, TweenLite.OutBounce);
            tw.Add(n, TweenLite.Rot, hr + new Vector3(360f, 0f, 0f), 0f, 0.44f, TweenLite.SineInOut);
            Say("pencil", clickPos, NextCallout("pencil", "转一圈！", "翻个身", "铅笔杂技"), Us.Hex("C99A2E"), 10);
        }
        void FxPot(Vector2 clickPos)
        {
            ClearProp("pot"); var arr = propNodes["pot"]; if (arr.Count == 0) return;
            var root = arr[0];
            snd.play_sfx("fx_pot");
            var hr0 = propHome["pot"][0].rot; var hs0 = propHome["pot"][0].scale;
            tw.Add(root, TweenLite.Scale, new Vector3(hs0.x * 1.16f, hs0.y * 0.80f, hs0.z * 1.16f), 0f, 0.07f, TweenLite.SineOut);
            tw.Add(root, TweenLite.Scale, new Vector3(hs0.x * 0.90f, hs0.y * 1.18f, hs0.z * 0.90f), 0.07f, 0.12f, TweenLite.OutBack);
            tw.Add(root, TweenLite.Scale, hs0, 0.19f, 0.38f, TweenLite.OutElastic);
            tw.Add(root, TweenLite.Rot, hr0 + new Vector3(0, 0, -5.7f), 0f, 0.07f, TweenLite.SineOut);
            tw.Add(root, TweenLite.Rot, hr0 + new Vector3(0, 0, 4.6f), 0.07f, 0.11f, TweenLite.SineInOut);
            tw.Add(root, TweenLite.Rot, hr0, 0.18f, 0.26f, TweenLite.OutBack);
            for (int idx = 1; idx <= 2 && idx < arr.Count; idx++)
            {
                var n = arr[idx]; var hs = propHome["pot"][idx].scale;
                tw.Add(n, TweenLite.Scale, hs * 2.1f, 0.02f, 0.20f, TweenLite.OutBack);
                tw.Add(n, TweenLite.Scale, hs, 0.77f, 0.36f, TweenLite.SineInOut);
            }
            Say("pot", clickPos, NextCallout("pot", "小花开啦！", "别戳，痒！", "再戳就长高啦"), Us.Hex("4E9670"), 12);
        }

        // ---------- 台灯 ----------
        void TriggerLamp(Vector2 clickPos)
        {
            if (lamp3D == null) return;
            lamp3D.Pull();
            if (snd != null) snd.play_sfx("ui_toggle");
            Vector2 p = clickPos;
            if (p.sqrMagnitude < 0.01f) p = WorldToCanvas(lamp3D.transform.position + new Vector3(0f, 0.6f, 0f));
            overlay.burst(p, lamp3D.isOn ? Us.Hex("FFD27A") : Us.Hex("8A7A6A"), 9, 0.9f);
            Say("lamp", p, lamp3D.isOn ? "灯亮啦，暖乎乎的" : "灯关了", lamp3D.isOn ? Us.Hex("D99A3A") : Us.Hex("7A6A5A"), 0);
        }

        // ---------- 抽屉 ----------
        void FxDrawer(string id, Vector2 clickPos) => ToggleDrawer(id, clickPos);
        void ToggleDrawer(string id, Vector2 clickPos)
        {
            if (!drawerHome.ContainsKey(id) || !propNodes.TryGetValue(id, out var arr) || arr.Count == 0) return;
            var n = arr[0]; var bas = drawerHome[id];
            bool opening = !drawerOpen[id]; drawerOpen[id] = opening;
            tw.Kill(n);
            snd.set_stage_prop_pos("fx_drawer", n.position);
            snd.play_sfx("fx_drawer");
            Vector2 sayPos = clickPos;
            if (sayPos == Vector2.zero) sayPos = WorldToCanvas(n.position);
            if (opening)
            {
                tw.Add(n, TweenLite.Pos, bas + new Vector3(0f, 0.035f, -DRAWER_SLIDE), 0f, 0.38f, TweenLite.OutBack);
                tw.Add(n, TweenLite.Rot, new Vector3(-DRAWER_TILT, 0f, 0f), 0f, 0.38f, TweenLite.OutCubic);
                Say(id, sayPos, NextCallout("drawer", "拉开啦，看看里面", "抽屉里藏着不少东西", "咦，这格放的是这些"), Us.Hex("A56A4E"), 10);
            }
            else
            {
                tw.Add(n, TweenLite.Pos, bas, 0f, 0.24f, TweenLite.InOutCubic);
                tw.Add(n, TweenLite.Rot, Vector3.zero, 0f, 0.24f, TweenLite.InOutCubic);
                Say(id, sayPos, NextCallout("drawer_close", "咔哒，推回去了", "收好"), Us.Hex("A56A4E"), 6);
            }
            UpdateDrawerFocus(opening ? id : "");
        }
        void UpdateDrawerFocus(string preferId)
        {
            // 抽屉拉开时不再推动/拉远相机：桌面场景只做到书桌范围，镜头一动就会露出场景外的空白区域。
            // 只记录哪一格开着（供其它逻辑查询），相机始终停留在原位。
            if (preferId != "" && drawerOpen.TryGetValue(preferId, out bool po) && po) drawerFocusId = preferId;
            else if (drawerFocusId != "" && drawerOpen.TryGetValue(drawerFocusId, out bool fo) && fo) { }
            else drawerFocusId = "";
            for (int i = 1; i <= 3; i++) { string did = "drawer_" + i; if (drawerOpen[did]) drawerFocusId = did; }
            camFocusTarget = Vector3.zero;
        }
        void ResetDrawersInstant()
        {
            for (int i = 1; i <= 3; i++)
            {
                string did = "drawer_" + i; drawerOpen[did] = false;
                if (propNodes.TryGetValue(did, out var arr) && arr.Count > 0 && drawerHome.ContainsKey(did))
                {
                    var n = arr[0]; tw.Kill(n); n.localPosition = drawerHome[did]; n.localEulerAngles = Vector3.zero;
                }
            }
            drawerFocusId = ""; camFocusTarget = Vector3.zero; camFocusNow = Vector3.zero;
            if (cam != null) { cam.transform.localPosition = camHomePos; cam.orthographicSize = camHomeSize; }
        }

        // ---------- 长按拖动 ----------
        void TickPress(float dt)
        {
            if (draggingId != "") { if (!CanInteract()) FinishDrag(mousePos); return; }
            if (pressId == "") return;
            if (!CanInteract()) { CancelPress(); return; }
            if (clock - pressT < HOLD_DRAG_TIME)
            {
                float pr = Mathf.Clamp01((clock - pressT) / HOLD_DRAG_TIME);
                if (hitRects.TryGetValue(pressId, out var r)) overlay.set_hold(r, pr);
                return;
            }
            BeginDrag(pressId);
        }
        void CancelPress() { pressId = ""; if (overlay != null) overlay.clear_hold(); }
        Vector3 MouseToPlane(Vector2 canvasPos, float planeY)
        {
            if (cam == null) return Vector3.zero;
            var ray = cam.ViewportPointToRay(new Vector3(canvasPos.x / canvasSize.x, 1f - canvasPos.y / canvasSize.y, 0f));
            if (Mathf.Abs(ray.direction.y) < 0.0001f) return Vector3.zero;
            float t = (planeY - ray.origin.y) / ray.direction.y;
            return ray.origin + ray.direction * t;
        }
        void BeginDrag(string id)
        {
            pressId = ""; overlay.clear_hold();
            if (!movable.Contains(id)) return;
            var arr = propNodes[id]; if (arr.Count == 0) return;
            var root = arr[0];
            ClearProp(id);
            var hp = propHome[id][0].pos; var hs = propHome[id][0].scale;
            dragPlaneY = hp.y;
            Vector3 hitp = MouseToPlane(mousePos, dragPlaneY);
            dragGrab = new Vector2(hitp.x - hp.x, hitp.z - hp.z);
            draggingId = id; ClearHover();
            snd.play_sfx("ui_click");
            tw.Add(root, TweenLite.Pos, hp + new Vector3(0f, DRAG_LIFT, 0f), 0f, 0.12f, TweenLite.OutBack);
            tw.Add(root, TweenLite.Rot, Vector3.zero, 0f, 0.12f, TweenLite.SineOut);
            tw.Add(root, TweenLite.Scale, hs * 1.08f, 0f, 0.12f, TweenLite.SineOut);
        }
        void UpdateDrag()
        {
            if (draggingId == "") return;
            var arr = propNodes[draggingId]; if (arr.Count == 0) return;
            var root = arr[0];
            Vector3 p = MouseToPlane(mousePos, dragPlaneY);
            Vector2 flat = ClampDeskPos(draggingId, p.x - dragGrab.x, p.z - dragGrab.y);
            // 拖动中直接覆盖位置（不产生补间）
            Vector3 cur = root.localPosition; root.localPosition = new Vector3(flat.x, cur.y, flat.y);
        }
        Vector2 ClampDeskPos(string id, float x, float z)
        {
            x = Mathf.Clamp(x, DESK_X_MIN, DESK_X_MAX);
            z = Mathf.Clamp(z, DESK_Z_MIN, DESK_Z_MAX);
            if (Mathf.Abs(x) < TV_KEEP_OUT_X && z < TV_KEEP_OUT_Z) z = TV_KEEP_OUT_Z;
            return new Vector2(x, z);
        }
        void FinishDrag(Vector2 screenPos)
        {
            string id = draggingId; draggingId = "";
            if (id == "" || !movable.Contains(id)) return;
            if (pressId == id) pressId = "";
            var arr = propNodes[id]; if (arr.Count == 0) return;
            ClearProp(id);
            Vector2 at = screenPos != Vector2.zero ? screenPos : mousePos;
            Vector3 p = MouseToPlane(at, dragPlaneY);
            Vector2 flat = ClampDeskPos(id, p.x - dragGrab.x, p.z - dragGrab.y);
            PlaceProp(id, flat.x, flat.y, true, true);
        }
        void PlaceProp(string id, float x, float z, bool animated = true, bool save = true, bool announce = false)
        {
            if (!movable.Contains(id)) return;
            var arr = propNodes[id]; if (arr.Count == 0) return;
            var root = arr[0]; var h0 = propHome[id][0];
            Vector3 spawn = propSpawn.TryGetValue(id, out var sp) ? sp : h0.pos;
            float restY = spawn.y; var hr = h0.rot; var hs = h0.scale;
            h0.pos = new Vector3(x, restY, z);
            if (animated)
            {
                tw.Kill(root);
                tw.Add(root, TweenLite.Pos, new Vector3(x, restY, z), 0f, 0.20f, TweenLite.OutBounce);
                tw.Add(root, TweenLite.Scale, hs * 1.06f, 0f, 0.07f, TweenLite.SineOut);
                tw.Add(root, TweenLite.Scale, hs, 0.07f, 0.20f, TweenLite.OutBack);
                tw.Add(root, TweenLite.Rot, hr, 0f, 0.18f, TweenLite.SineOut);
            }
            else { root.localPosition = new Vector3(x, restY, z); root.localScale = hs; root.localEulerAngles = hr; }
            RefreshHitRects();
            if (save) SaveDeskLayout();
            if (announce)
            {
                string lbl = targetDefs.TryGetValue(id, out var info) ? info.label : "小物";
                string txt = NextCallout("placed", "%s 放这儿啦", "嗯，%s 的新位置不错").Replace("%s", lbl);
                Say(id, WorldToCanvas(root.position), txt, Us.Hex("C2427E"), 8);
            }
        }
        static float Snap3(float v) => Mathf.Round(v * 1000f) / 1000f;
        void SaveDeskLayout()
        {
            var props = new Dictionary<string, object>();
            foreach (var id in movable)
            {
                Vector3 v = propHome[id][0].pos; Vector3 sv = propSpawn.TryGetValue(id, out var s0) ? s0 : v;
                if (Mathf.Abs(v.x - sv.x) > 0.002f || Mathf.Abs(v.z - sv.z) > 0.002f)
                    props[id] = new List<object> { (double)Snap3(v.x), (double)Snap3(-v.z) };
            }
            ProgressCache.save_desk_layout(new Dictionary<string, object> { { "props", props }, { "curtain", curtainClosed ? 1 : 0 } });
        }
        void LoadDeskLayout()
        {
            var data = ProgressCache.load_desk_layout();
            if (data.TryGetValue("props", out var po) && po is Dictionary<string, object> props)
            {
                foreach (var kv in props)
                {
                    string sid = kv.Key; if (!movable.Contains(sid)) continue;
                    if (!(kv.Value is List<object> arr) || arr.Count < 2) continue;
                    float x = System.Convert.ToSingle(arr[0]), gz = System.Convert.ToSingle(arr[1]);
                    Vector2 flat = ClampDeskPos(sid, x, -gz);
                    PlaceProp(sid, flat.x, flat.y, false, false);
                }
            }
            // 窗外天气每次启动都随机（不读档）；窗帘的开关状态跟着桌面布局存档
            bool closed = MiniJson.Num(data, "curtain", 0f) >= 0.5f;
            SetCurtainClosed(closed, true, false);
        }

        // ---------- 垃圾桶 / 纸团 ----------
        Transform TrashNode(string tid)
        {
            if (!TRASH_NODES.ContainsKey(tid)) return null;
            var root = PNode("垃圾物品"); return root != null ? root.Find(TRASH_NODES[tid]) : null;
        }
        void TrashClick(Vector2 clickPos)
        {
            if (trashBusy) return;
            if (!trashOpen) TrashPourOut(clickPos); else TrashGatherBack(clickPos);
        }
        IEnumerator ClearTrashBusy(float sec, int seq)
        {
            yield return new WaitForSeconds(sec);
            if (seq == trashOpSeq) trashBusy = false;
        }
        void TrashPourOut(Vector2 clickPos)
        {
            trashOpen = true; trashBusy = true; int seq = ++trashOpSeq; trashGone.Clear();
            ClearProp("trash_bin");
            var bin = PNode("垃圾桶"); var binHome = propHome["trash_bin"][0].pos; var binRot = propHome["trash_bin"][0].rot;
            snd.set_stage_prop_pos("fx_cup", bin.position); snd.play_sfx("fx_cup");
            tw.Add(bin, TweenLite.Rot, binRot + new Vector3(0, 0, -13f), 0f, 0.10f, TweenLite.SineOut);
            tw.Add(bin, TweenLite.Rot, binRot + new Vector3(0, 0, 4f), 0.10f, 0.12f, TweenLite.SineInOut);
            tw.Add(bin, TweenLite.Rot, binRot, 0.22f, 0.22f, TweenLite.OutBack);
            // Godot mouth = bin_home + (0.10, 1.12, 0.14) → Unity z 取反
            Vector3 mouth = new Vector3(binHome.x + 0.10f, binHome.y + 1.12f, binHome.z - 0.14f);
            trashRng = new System.Random(20261222);
            for (int i = 0; i < TRASH_IDS.Length; i++)
            {
                string tid = TRASH_IDS[i]; var n = TrashNode(tid); if (n == null || !trashLand.ContainsKey(tid)) continue;
                var land = trashLand[tid];
                tw.Kill(n);
                n.gameObject.SetActive(true);
                n.localPosition = mouth + new Vector3(R(-0.05f, 0.05f), 0f, R(-0.04f, 0.04f));
                n.localEulerAngles = new Vector3(R(-69f, 69f), R(-69f, 69f), R(-69f, 69f));
                n.localScale = land.scale * 0.55f;
                float delay = 0.07f + i * 0.06f;
                Vector3 mid = mouth + (land.pos - mouth) * 0.55f + new Vector3(0f, 0.20f, 0.20f);
                tw.Add(n, TweenLite.Pos, mid, delay, 0.16f, TweenLite.SineOut);
                tw.Add(n, TweenLite.Scale, land.scale * 1.06f, delay, 0.16f, TweenLite.Linear);
                tw.Add(n, TweenLite.Pos, land.pos, delay + 0.16f, 0.20f, TweenLite.OutBounce);
                tw.Add(n, TweenLite.Rot, land.rot, delay + 0.16f, 0.20f, TweenLite.SineOut);
                tw.Add(n, TweenLite.Scale, land.scale, delay + 0.16f, 0.20f, TweenLite.Linear);
            }
            Say("trash_bin", clickPos, NextCallout("trash_pour", "哗啦——都倒出来了", "看看里面都写了什么", "三个纸团、一个瓶盖、半块橡皮"), Us.Hex("5B86B3"), 14);
            StartCoroutine(ClearTrashBusy(0.80f, seq));
        }
        void TrashGatherBack(Vector2 clickPos)
        {
            trashOpen = false; trashBusy = true; int seq = ++trashOpSeq;
            ClearProp("trash_bin");
            var bin = PNode("垃圾桶"); var binHome = propHome["trash_bin"][0].pos; var binRot = propHome["trash_bin"][0].rot;
            snd.set_stage_prop_pos("fx_cup", bin.position); snd.play_sfx("fx_cup");
            Vector3 mouth = new Vector3(binHome.x, binHome.y + 1.08f, binHome.z);
            tw.Add(bin, TweenLite.Rot, binRot + new Vector3(0, 0, 9f), 0f, 0.10f, TweenLite.SineOut);
            tw.Add(bin, TweenLite.Rot, binRot, 0.10f, 0.24f, TweenLite.OutBack);
            for (int i = 0; i < TRASH_IDS.Length; i++)
            {
                string tid = TRASH_IDS[i]; var n = TrashNode(tid); if (n == null) continue;
                tw.Kill(n);
                if (trashGone.Contains(tid) || !n.gameObject.activeSelf) { HideTrashItem(tid); continue; }
                float delay = 0.04f + i * 0.045f; Vector3 p0 = n.localPosition; Vector3 s0 = n.localScale;
                Vector3 mid = Vector3.Lerp(p0, mouth, 0.5f) + new Vector3(0f, 0.26f, 0f);
                tw.Add(n, TweenLite.Pos, mid, delay, 0.13f, TweenLite.SineInOut);
                tw.Add(n, TweenLite.Scale, s0 * 0.55f, delay, 0.13f, TweenLite.Linear);
                tw.Add(n, TweenLite.Pos, mouth, delay + 0.13f, 0.12f, TweenLite.InQuad);
                tw.Add(n, TweenLite.Scale, Vector3.zero, delay + 0.13f, 0.12f, TweenLite.Linear);
                string capTid = tid; tw.AddCallback(delay + 0.25f, () => HideTrashItem(capTid));
            }
            trashGone.Clear();
            Say("trash_bin", clickPos, NextCallout("trash_gather", "哗啦——都收回桶里了", "收好了，下次再倒"), Us.Hex("5B86B3"), 8);
            StartCoroutine(ClearTrashBusy(0.82f, seq));
        }
        void HideTrashItem(string tid)
        {
            var n = TrashNode(tid); if (n == null || !trashLand.ContainsKey(tid)) return;
            var land = trashLand[tid];
            n.localPosition = land.pos; n.localEulerAngles = land.rot; n.localScale = land.scale;
            n.gameObject.SetActive(false);
        }
        void UnfoldPaper(string tid, Vector2 clickPos)
        {
            if (!trashOpen || trashGone.Contains(tid)) return;
            int idx = int.Parse(tid.Substring(12)) - 1;
            var n = TrashNode(tid);
            if (n != null)
            {
                tw.Kill(n);
                var land = trashLand[tid];
                n.localPosition = land.pos + new Vector3(0f, 0.015f, 0f); n.localEulerAngles = land.rot; n.localScale = land.scale;
                n.gameObject.SetActive(false);
            }
            paperOriginTid = tid; ClearHover();
            OpenPaper(idx);
        }
        void PickTrash(string tid, Vector2 clickPos)
        {
            if (!trashOpen || trashGone.Contains(tid)) return;
            var n = TrashNode(tid); if (n == null || !n.gameObject.activeSelf) return;
            if (trashBusy) return;
            trashGone.Add(tid);
            var land = trashLand[tid];
            tw.Kill(n);
            tw.Add(n, TweenLite.Pos, land.pos + new Vector3(0f, 0.30f, 0f), 0f, 0.16f, TweenLite.OutBack);
            tw.Add(n, TweenLite.Scale, land.scale * 1.18f, 0f, 0.16f, TweenLite.Linear);
            tw.Add(n, TweenLite.Rot, land.rot + new Vector3(0f, 51.6f, 28.6f), 0f, 0.16f, TweenLite.Linear);
            tw.Add(n, TweenLite.Pos, land.pos + new Vector3(0f, 0.56f, -0.12f), 0.16f, 0.20f, TweenLite.InQuad);
            tw.Add(n, TweenLite.Scale, Vector3.zero, 0.16f, 0.20f, TweenLite.InBack);
            string capTid = tid; tw.AddCallback(0.36f, () => HideTrashItem(capTid));
            snd.play_sfx("fx_pencil");
            Color accent = tid == "trash_cap" ? Us.Hex("E0B24C") : Us.Hex("E48AA4");
            string[] texts = TRASH_PICK_TEXT.TryGetValue(tid, out var tx) ? tx : new[] { "捡起来啦" };
            Say(tid, clickPos, NextCallout(tid, texts), accent, 12);
            RefreshHitRects();
        }
        void TrashResetInstant()
        {
            trashOpSeq++; trashOpen = false; trashBusy = false; trashGone.Clear();
            foreach (var tid in TRASH_IDS) { var n = TrashNode(tid); if (n != null) tw.Kill(n); HideTrashItem(tid); }
        }
        // ---------- 纸张阅读 ----------
        void OpenPaper(int idx)
        {
            if (paper == null || paper.paper_open) return;
            ClearHover(); overlay.clear_all();
            paper.open_paper(idx);
            snd.play_sfx("fx_paper");
        }
        void ClosePaper()
        {
            if (paper == null || !paper.paper_open) return;
            paper.close_paper();
            snd.play_sfx("fx_paper");
        }
        void OnPaperClosed()
        {
            string tid = paperOriginTid; paperOriginTid = "";
            if (tid != "" && trashOpen && !trashGone.Contains(tid))
            {
                var n = TrashNode(tid);
                if (n != null && trashLand.ContainsKey(tid))
                {
                    var land = trashLand[tid];
                    n.localPosition = land.pos; n.localEulerAngles = land.rot; n.localScale = land.scale; n.gameObject.SetActive(true);
                }
            }
            RefreshHitRects();
        }
    }
}