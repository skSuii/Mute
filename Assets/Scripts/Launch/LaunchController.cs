using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Mute
{
    /// <summary>启动页（标题书桌）总控：对应 Godot 的 启动页.gd。3D 场景来自 Launch.scene，UI 全部运行时搭建（见 LaunchUi.cs / LaunchFx.cs）。</summary>
    public partial class LaunchController : MonoBehaviour
    {
        public const string CONTENT_ID = "field", CONTENT_VERSION = "r16", CONTENT_SCENE_PATH = "res://场景/内容/试玩场.tscn";
        const float CAM_VIEW_W = 9.6f, CAM_SIZE_MIN = 5.4f, CAM_SIZE_MAX = 7.4f;
        const float ENTER_GLITCH_TIME = 0.38f, ENTER_BLACK_TIME = 0.22f, ENTER_PUSH_TIME = 1.15f, ENTER_REVEAL_TIME = 0.35f, PUSH_DIST = 0.82f;
        const float HINT_FIRST = 1.0f, HINT_SHOW = 2.8f, HINT_GAP = 4.2f, HINT_FADE = 0.26f;
        static readonly string[] HINT_TEXTS = { "点击空白处开始 · 试试电视换台", "点击空白处开始 · 桌上的小物都能点" };
        static readonly Color[] PIC_TINTS = { new Color(1f, 1f, 1f), new Color(1.06f, 0.965f, 0.88f), new Color(0.90f, 0.99f, 1.09f) };
        static readonly string[] PIC_NAMES = { "标准", "暖光", "冷调" };
        static readonly Vector2Int[] RESOLUTIONS = { new Vector2Int(1280, 720), new Vector2Int(1600, 900), new Vector2Int(1920, 1080), new Vector2Int(2560, 1440) };
        const float PANEL_W = 1280f, PANEL_H = 720f;

        // ---------- 场景引用 ----------
        Transform world, sceneT, tvT, deskT;
        Camera cam;
        Light glow, windowLight, keyL, fillL, rimL;
        Renderer screenRenderer, glassRenderer;
        Vector3 camHomePos; float camHomeSize = CAM_SIZE_MIN * 0.5f;
        // ---------- 运行时组件 ----------
        ArtAtlas atlas;
        TvShow tv; WindowWeather weatherShow; HoverOverlay overlay; PaperReader paper; DustLayer dust; SteamFx steamFx;
        SoundManager snd;
        Canvas canvas; RectTransform canvasRt;
        RectTransform tvRect, wxRect, overlayRt, dustRt, uiRoot, modalRt, panelRt, hintRt, wxPanelRt, paperRt, curtainRt, btnSettingsRt;
        Curtain3D curtain3D; PowerButton3D powerBtn3D; Lamp3D lamp3D; CanvasGroup wxGroup;
        float curtainT, curtainTarget; bool curtainClosed;
        Image vignette, curtain; CanvasGroup btnSettingsGroup, hintGroup, dustGroup;
        // ---------- 状态 ----------
        float clock, tvFlash, tvKnobLSteps, tvKnobRSteps; int tvPicMode;
        Vector2 look, lookNow; Vector3 camFocusNow, camFocusTarget;
        bool introDone, starting, inChapter, modalOpen, weatherOpen;
        bool hasMouseMotion; float mouseMoveAcc; bool mouseMovedThisFrame, pointerInsideWindow = true; Vector2 mousePos = new Vector2(-999, -999), lastMousePos;
        // 悬停标签自动收起：停在物品上不动 2.2 秒后自动淡出；点击后约 0.9 秒淡出；物品移走/失焦后 0.6 秒淡出
        const float HOVER_IDLE_HIDE = 2.2f, HOVER_LOST_GRACE = 0.6f, HOVER_CLICK_LINGER = 0.9f, HOVER_MOVE_EPS = 3f;
        float hoverIdleT, hoverLostT;
        Vector2 hoverAnchorPos = new Vector2(-999, -999), hoverDismissPos;
        bool hoverDismissed;
#if UNITY_EDITOR
        bool debugSkipMouseOverCheck; // 自动化测试用：绕过编辑器鼠标所在面板检查
        bool debugVirtualMouse;       // 自动化测试用：用 debugMousePos 代替 Input.mousePosition
        Vector2 debugMousePos;
#endif
        string enterStage = ""; float pushT; Vector3 pushFromPos, pushToPos; float pushFromSize, pushToSize;
        bool glitching;
        readonly TweenLite tw = new TweenLite();
        TweenLite.Tw uiTween;
        float hintWait = HINT_FIRST, hintHold, hintAlpha, hintTarget; int hintTextIdx = -1; bool hintEnabled = true;
        Vector2 canvasSize = new Vector2(1280, 720);

        static T AddPainter<T>(GameObject go) where T : PainterGraphic
        {
            if (go.GetComponent<CanvasRenderer>() == null) go.AddComponent<CanvasRenderer>();
            return go.AddComponent<T>();
        }

        // =====================================================================
        void Awake()
        {
            snd = SoundManager.EnsureExists();
            atlas = new ArtAtlas(); atlas.Build();
            world = transform.Find("三维视口");
            if (world == null) { Debug.LogError("[启动页] 找不到 三维视口"); return; }
            sceneT = world.Find("场景"); tvT = sceneT.Find("电视"); deskT = sceneT.Find("书桌");
            var camT = world.Find("相机");
            cam = camT.GetComponent<Camera>();
            if (cam != null && cam.GetComponent<AudioListener>() == null) cam.gameObject.AddComponent<AudioListener>();
            camHomePos = camT.localPosition; camHomeRot = camT.localRotation;
            glow = world.Find("电视光").GetComponent<Light>();
            windowLight = world.Find("窗外光").GetComponent<Light>();
            keyL = world.Find("主光").GetComponent<Light>();
            fillL = world.Find("辅光").GetComponent<Light>();
            rimL = world.Find("轮廓光").GetComponent<Light>();
            var screenT = tvT.Find("屏幕");
            screenRenderer = screenT.GetComponent<Renderer>();
            // 屏幕的 QuadMesh 在场景里丢了尺寸（1×1），这里还原 Godot 里的 1.98×1.485，否则 UI 画面只有电视开口的四分之一且是方形。
            screenT.localScale = new Vector3(1.98f, 1.485f, 1f);
            var glassT = sceneT.Find("窗户/玻璃");
            glassRenderer = glassT.GetComponent<Renderer>();
            if (screenRenderer != null) screenRenderer.enabled = false;
            if (glassRenderer != null) glassRenderer.enabled = false;

            // 画布
            canvas = UiKit.CreateCanvas("MuteCanvas", transform, out canvasRt);
            UiKit.Full(canvasRt);
            // 1) 电视画面（投影到屏幕 quad；套一层 RectMask2D 裁到屏幕范围内，等效 Godot SubViewport 贴到 Quad 上）
            tvRect = UiKit.NewRect("电视画面", canvasRt);
            tvRect.anchorMin = tvRect.anchorMax = new Vector2(0, 1); tvRect.pivot = new Vector2(0, 1);
            tvRect.gameObject.AddComponent<RectMask2D>();
            var tvView = UiKit.NewRect("画面", tvRect); UiKit.Full(tvView);
            tv = AddPainter<TvShow>(tvView.gameObject); tv.SetAtlas(atlas); tv.raycastTarget = false;
            // 2) 窗外天气（投影到玻璃 quad）
            wxRect = UiKit.NewRect("窗外天气", canvasRt);
            wxRect.anchorMin = wxRect.anchorMax = new Vector2(0, 1); wxRect.pivot = new Vector2(0, 1);
            wxRect.gameObject.AddComponent<RectMask2D>();
            var wxView = UiKit.NewRect("天气", wxRect); UiKit.Full(wxView);
            weatherShow = AddPainter<WindowWeather>(wxView.gameObject); weatherShow.SetAtlas(atlas); weatherShow.raycastTarget = false;
            wxGroup = wxRect.gameObject.AddComponent<CanvasGroup>(); wxGroup.alpha = 1f; wxGroup.interactable = false; wxGroup.blocksRaycasts = false;
            // 3) 浮尘
            dustRt = UiKit.NewRect("粒子层", canvasRt); UiKit.Full(dustRt);
            dust = AddPainter<DustLayer>(dustRt.gameObject); dust.SetAtlas(atlas); dust.raycastTarget = false;
            dustGroup = dustRt.gameObject.AddComponent<CanvasGroup>(); dustGroup.interactable = false; dustGroup.blocksRaycasts = false;
            // 4) 暗角
            var vgRt = UiKit.NewRect("暗角", canvasRt); UiKit.Full(vgRt);
            vignette = vgRt.gameObject.AddComponent<Image>();
            var vgSprite = atlas.MakeSprite("ui_vignette");
            vignette.sprite = vgSprite; vignette.color = Color.white; vignette.raycastTarget = false;
            vignette.preserveAspect = true; vignette.enabled = vgSprite != null;
            if (vgSprite != null) vignette.rectTransform.sizeDelta = Vector2.zero;
            // 5) 互动浮层
            overlayRt = UiKit.NewRect("互动浮层", canvasRt); UiKit.Full(overlayRt);
            overlay = AddPainter<HoverOverlay>(overlayRt.gameObject); overlay.SetAtlas(atlas); overlay.raycastTarget = false;
            // 6) 界面
            uiRoot = UiKit.NewRect("界面", canvasRt); UiKit.Full(uiRoot);
            // 7) 纸张阅读（覆盖界面，位于幕布之下）
            paperRt = UiKit.NewRect("纸张阅读", canvasRt); UiKit.Full(paperRt);
            paper = AddPainter<PaperReader>(paperRt.gameObject); paper.SetAtlas(atlas); paper.raycastTarget = false;
            paper.closed += OnPaperClosed; paper.gameObject.SetActive(false);
            // 8) 演出遮罩
            curtainRt = UiKit.NewRect("演出遮罩", canvasRt); UiKit.Full(curtainRt);
            curtain = curtainRt.gameObject.AddComponent<Image>(); curtain.color = new Color(0.0706f, 0.0588f, 0.0941f, 1f); curtain.raycastTarget = false;

            // 蒸汽：挂到马克杯根节点下（杯口正上方），这样拖拽/推倒/复位时都跟着杯子走
            var steamT = sceneT.Find("蒸汽");
            var mugT = sceneT.Find("马克杯");
            if (steamT != null && mugT != null)
            {
                steamT.SetParent(mugT, false);
                steamT.localPosition = new Vector3(0f, 0.45f, 0f);
                steamT.localRotation = Quaternion.identity;
                steamT.localScale = Vector3.one;
            }
            if (steamT != null) steamFx = steamT.gameObject.AddComponent<SteamFx>();

            // 3D 窗帘（积木块风格，和侧边原有的 帘_左/帘_右 同款材质）与 3D 电源按钮（和旋钮/机身同款积木块风格）
            curtain3D = Curtain3D.Create(sceneT, sceneT.Find("窗户"));
            foreach (var oldName in new[] { "电源灯", "铭条" })
            {
                var oldNode = tvT.Find(oldName);
                var oldR = oldNode != null ? oldNode.GetComponent<Renderer>() : null;
                if (oldR != null) oldR.enabled = false; // 旧的两块占位贴片停用，只保留位置参考
            }
            powerBtn3D = PowerButton3D.Create(tvT);
            MutePlaque3D.Create(tvT);
            lamp3D = Lamp3D.Create(sceneT);

            BuildTitleUI();
            BuildModal();

            SetupInteractions();
            // 窗外风景不再手动选择：每次启动随机天气
            RandomizeWeather(false);
            LoadDeskLayout();
            ApplyCurtainVisual();
            SetupStageAudio();
            SetupDisplayPrefs();
            ResetState();
            FitCamera();
            Relayout();

            StartCoroutine(IntroCo());
            snd.play_music("title", 0.9f);
            Debug.Log("[启动页] cache_dir=" + ProgressCache.base_dir() + " fallback=" + ProgressCache.is_fallback());
        }

        void ResetState()
        {
            clock = 0f; introDone = false; starting = false; inChapter = false;
            hintWait = HINT_FIRST; hintHold = 0f; hintAlpha = 0f; hintTarget = 0f;
            SetCurtain(1f);
            if (btnSettingsGroup != null) btnSettingsGroup.alpha = 0f;
            if (modalRt != null) modalRt.gameObject.SetActive(false); modalOpen = false;
            if (hintRt != null) hintRt.gameObject.SetActive(false);
            if (hintGroup != null) hintGroup.alpha = 0f;
        }

        IEnumerator IntroCo()
        {
            float t = 0f; const float D = 1.1f;
            while (t < 1f)
            {
                t = Mathf.Min(1f, t + Time.deltaTime / D);
                float e = TweenLite.OutCubic(t);
                SetCurtain(1f - e);
                if (btnSettingsGroup != null) btnSettingsGroup.alpha = e;
                yield return null;
            }
            SetCurtain(0f);
            if (btnSettingsGroup != null) btnSettingsGroup.alpha = 1f;
            introDone = true;
        }

        void SetCurtain(float a) { if (curtain != null) curtain.color = new Color(0.0706f, 0.0588f, 0.0941f, Mathf.Clamp01(a)); }

        // =====================================================================
        // 相机
        // =====================================================================
        // 注意：Godot Camera3D.size 是正交视图的竖向「总高」，Unity orthographicSize 是「半高」，所以这里返回的是 Unity 半高值（Godot 值 × 0.5）。
        // 16:9 时 Godot size=5.4 → Unity orthographicSize=2.7，可视宽 9.6 世界单位。
        float CamFitSize()
        {
            float aspect = canvasSize.x / Mathf.Max(1f, canvasSize.y);
            if (aspect < 0.05f) aspect = 16f / 9f;
            return Mathf.Clamp(CAM_VIEW_W / aspect, CAM_SIZE_MIN, CAM_SIZE_MAX) * 0.5f;
        }
        void FitCamera()
        {
            camHomeSize = CamFitSize();
            if (!inChapter && !starting && enterStage == "") cam.orthographicSize = camHomeSize;
        }
        void UpdateIdleCamera(float dt)
        {
            if (cam == null || enterStage != "" || starting || inChapter || glitching) return;
            Vector2 want = (introDone && !modalOpen && draggingId == "") ? look : Vector2.zero;
            lookNow = Vector2.Lerp(lookNow, want, 1f - Mathf.Pow(0.0012f, dt));
            if (lookNow.sqrMagnitude < 1e-7f) lookNow = Vector2.zero;
            float k = 1f - Mathf.Pow(0.0035f, dt);
            camFocusNow = Vector3.Lerp(camFocusNow, camFocusTarget, k);
            if ((camFocusNow - camFocusTarget).sqrMagnitude < 2e-6f) camFocusNow = camFocusTarget;
            if (camFocusNow.sqrMagnitude < 2e-6f) camFocusNow = Vector3.zero;
            cam.transform.localPosition = camHomePos + new Vector3(lookNow.x * 0.055f + camFocusNow.x, -lookNow.y * 0.030f + camFocusNow.y, 0f);
            cam.orthographicSize = camHomeSize + camFocusNow.z * 0.5f;
        }
        void UpdateProjection()
        {
            if (cam == null) return;
            canvasSize = canvasRt.rect.size;
            if (canvasSize.x < 2f) canvasSize = new Vector2(1280, 720);
            if ((canvasSize - prevCanvasSize).sqrMagnitude > 0.01f) { prevCanvasSize = canvasSize; FitCamera(); Relayout(); }
            // 电视屏幕
            var st = tvT.Find("屏幕");
            if (st != null) ProjectQuad(st, tvRect);
            // 玻璃
            var gs = sceneT.Find("窗户/玻璃");
            if (gs != null) ProjectQuad(gs, wxRect);
        }
        // 窗帘 / 窗外天气联动：3D 窗帘展开时，窗外天气 UI 逐渐淡出，避免 UI 画在 3D 窗帘上面
        void ApplyCurtainVisual()
        {
            if (curtain3D != null) curtain3D.amount = curtainT;
            if (wxGroup != null) wxGroup.alpha = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.38f, 0.92f, Mathf.SmoothStep(0f, 1f, curtainT)));
        }
        void ProjectQuad(Transform quad, RectTransform target)
        {
            float minX = float.MaxValue, minY = float.MaxValue, maxX = float.MinValue, maxY = float.MinValue;
            var rend = quad.GetComponent<Renderer>();
            if (rend == null) return;
            Bounds b = rend.bounds; // 用世界包围盒 8 角投影：不依赖 quad 的本地网格尺寸/缩放
            for (int i = 0; i < 8; i++)
            {
                Vector3 wp = new Vector3((i & 1) == 0 ? b.min.x : b.max.x, (i & 2) == 0 ? b.min.y : b.max.y, (i & 4) == 0 ? b.min.z : b.max.z);
                Vector3 vp = cam.WorldToViewportPoint(wp);
                float cx = vp.x * canvasSize.x, cy = (1f - vp.y) * canvasSize.y;
                if (cx < minX) minX = cx; if (cx > maxX) maxX = cx; if (cy < minY) minY = cy; if (cy > maxY) maxY = cy;
            }
            target.anchoredPosition = new Vector2(Mathf.Round(minX), -Mathf.Round(minY));
            target.sizeDelta = new Vector2(Mathf.Max(1f, Mathf.Round(maxX - minX)), Mathf.Max(1f, Mathf.Round(maxY - minY)));
        }

        // =====================================================================
        // 每帧
        // =====================================================================
        void Update()
        {
            if (cam == null) return;
            float dt = Time.deltaTime;
            clock += dt;
            tvFlash = Mathf.Max(0f, tvFlash - dt * 1.6f);
            tw.Update(dt);
            UpdateIdleCamera(dt);
            UpdateProjection();
            if (powerBtn3D != null && tv != null) powerBtn3D.isOn = tv.is_powered();

            if (!inChapter)
            {
                // 窗帘展开/收拢动画
                if (Mathf.Abs(curtainT - curtainTarget) > 0.0005f)
                {
                    curtainT = Mathf.Lerp(curtainT, curtainTarget, 1f - Mathf.Pow(0.0004f, dt));
                    if (Mathf.Abs(curtainT - curtainTarget) < 0.004f) curtainT = curtainTarget;
                }
                ApplyCurtainVisual();
                if (!starting) RefreshHitRects();
                if (CanInteract())
                {
                    if (draggingId == "")
                    {
                        // 直接比较当前鼠标坐标与锚点：只有真实移动超过 3px 才刷新/重置计时，轻微手抖不会让标签永远挂着
                        if (!pointerInsideWindow)
                        {
                            if (hoverId != "") ClearHover();
                            hoverDismissed = false; hoverAnchorPos = mousePos;
                        }
                        else if (hoverDismissed)
                        {
                            // 已自动收起：必须明显移动（>3px）才允许重新弹出，停在原地抖动不会把标签挂回来
                            if ((mousePos - hoverDismissPos).sqrMagnitude >= HOVER_MOVE_EPS * HOVER_MOVE_EPS)
                            {
                                hoverDismissed = false; hoverAnchorPos = mousePos;
                                UpdateHover(mousePos);
                                if (hoverId != "") { hoverIdleT = 0f; hoverLostT = 0f; }
                            }
                        }
                        else if ((mousePos - hoverAnchorPos).sqrMagnitude >= HOVER_MOVE_EPS * HOVER_MOVE_EPS)
                        {
                            hoverAnchorPos = mousePos;
                            UpdateHover(mousePos);
                            if (hoverId != "") { hoverIdleT = 0f; hoverLostT = 0f; }
                        }
                        else if (hoverId != "")
                        {
                            // 鼠标不动时也要持续校验：点抽屉/拉窗帘等让物品移走后，不能还挂着旧标签
                            bool stillOn = hitRects.TryGetValue(hoverId, out var hrr) && hrr.HasPoint(mousePos);
                            if (!stillOn)
                            {
                                hoverLostT += dt;
                                if (hoverLostT >= HOVER_LOST_GRACE) ClearHover();
                            }
                            else
                            {
                                hoverLostT = 0f;
                                hoverIdleT += dt;
                                if (hoverIdleT >= HOVER_IDLE_HIDE)
                                {
                                    hoverDismissed = true; hoverDismissPos = mousePos;
                                    ClearHover(); // 无操作/不在聚焦一段时间后自动消失，且原地不动不再弹出
                                }
                            }
                        }
                        TickPress(dt);
                    }
                    else UpdateDrag();
                }
                UpdateScreenGlow();
                UpdateWindowLight(dt);
                RefreshWeatherNote();
                TickHint(dt);
                if (initTimer > 0f) { initTimer -= dt; if (initTimer <= 0f) { initArmed = false; initDoneFlash = false; RefreshButtons(); } }
                if (glitching)
                {
                    cam.transform.localPosition = camHomePos + new Vector3(Mathf.Sin(clock * 71f) * 0.016f, Mathf.Sin(clock * 53f + 1.3f) * 0.012f, 0f);
                    cam.orthographicSize = camHomeSize * (1f + 0.006f * Mathf.Sin(clock * 89f));
                }
                if (enterStage == "push")
                {
                    pushT = Mathf.Min(pushT + dt / ENTER_PUSH_TIME, 1f);
                    ApplyPush(Us.EaseInOut(pushT));
                    UpdateProjection(); // 推镜改变相机后同一帧重投影，避免 UI（屏幕/电源按钮）滞后一帧错位
                }
            }
            UpdateMouseCoords();
            HandleMouseButtons();
            HandleKeys();
        }
        Vector2 prevCanvasSize = Vector2.zero;

        void UpdateMouseCoords()
        {
            Vector2 raw = Input.mousePosition;
#if UNITY_EDITOR
            if (debugVirtualMouse) raw = debugMousePos;
#endif
            bool rawOutside = raw.x < -0.5f || raw.y < -0.5f || raw.x > Screen.width + 0.5f || raw.y > Screen.height + 0.5f;
#if UNITY_EDITOR
            // 编辑器里鼠标移到 Game 视图外的其他面板（Scene/Project/层级等）时，Unity 不会触发失焦，
            // Input.mousePosition 可能还停在最后一个值上；直接看当前悬停在哪个编辑器窗口，不是在 Game 视图里就当作离开窗口
            if (Application.isFocused && !debugSkipMouseOverCheck)
            {
                var mw = UnityEditor.EditorWindow.mouseOverWindow;
                if (mw != null)
                {
                    string wn = mw.GetType().Name;
                    if (wn.IndexOf("GameView", StringComparison.OrdinalIgnoreCase) < 0) rawOutside = true;
                }
            }
#endif
            Vector2 mp = CanvasFromScreen(raw, out _);
            mouseMovedThisFrame = false;
            if (lastMousePos.x < -900f)
            {
                // 第一帧只记录基准位置，不算移动：避免用启动前残留的鼠标坐标误触发悬停
                lastMousePos = mp; mousePos = mp; hoverAnchorPos = mp;
                if (rawOutside) pointerInsideWindow = false;
                return;
            }
            if ((mp - lastMousePos).sqrMagnitude > 0.0001f)
            {
                Vector2 delta = mp - lastMousePos;
                lastMousePos = mp;
                if (rawOutside) { pointerInsideWindow = false; mouseMovedThisFrame = false; }
                else
                {
                    mouseMoveAcc += delta.magnitude;
                    mousePos = mp;
                    if (mouseMoveAcc >= 3f) hasMouseMotion = true;
                    pointerInsideWindow = true; mouseMovedThisFrame = true;
                    if (canvasSize.x > 0 && canvasSize.y > 0)
                        look = new Vector2(Mathf.Clamp((mp.x / canvasSize.x - 0.5f) * 2f, -1f, 1f), Mathf.Clamp((mp.y / canvasSize.y - 0.5f) * 2f, -1f, 1f));
                }
            }
            else if (rawOutside) pointerInsideWindow = false;
        }
        void OnApplicationFocus(bool focus)
        {
#if UNITY_EDITOR
            if (debugVirtualMouse) { pointerInsideWindow = true; return; }
#endif
            if (focus) { pointerInsideWindow = true; }
            else
            {
                pointerInsideWindow = false; mouseMovedThisFrame = false;
                if (hoverId != "") ClearHover();
            }
        }
        void OnGUI()
        {
#if UNITY_EDITOR
            if (debugVirtualMouse) return;
#endif
            var e = Event.current;
            if (e == null) return;
            string tn = e.type.ToString();
            if (tn == "MouseLeaveWindow") { pointerInsideWindow = false; mouseMovedThisFrame = false; }
            else if (tn == "MouseEnterWindow") pointerInsideWindow = true;
        }
        Vector2 ActiveMouseScreen()
        {
#if UNITY_EDITOR
            if (debugVirtualMouse) return debugMousePos;
#endif
            return Input.mousePosition;
        }
        Vector2 CanvasFromScreen(Vector2 screenPos, out Vector2 local)
        {
            RectTransformUtility.ScreenPointToLocalPointInRectangle(canvasRt, screenPos, null, out local);
            return new Vector2(local.x + canvasSize.x * 0.5f, canvasSize.y * 0.5f - local.y);
        }
        Vector2 MouseCanvas(out Vector2 local) => CanvasFromScreen(ActiveMouseScreen(), out local);
        Vector2 MouseCanvas() => MouseCanvas(out _);

        // =====================================================================
        // 灯光 / 屏幕
        // =====================================================================
        void UpdateScreenGlow()
        {
            if (glow == null) return;
            var st = tv.current_state();
            string id = (string)st["id"];
            Color col = tv.get_glow();
            float flick = 0.88f + 0.08f * Mathf.Sin(clock * 11f) + 0.04f * Mathf.Sin(clock * 29f + 1.3f);
            float e = 0.62f;
            if (id == "boot") { float bt = Mathf.Clamp01(Us.Num(st["t"]) / Mathf.Max(0.0001f, Us.Num(st["dur"]))); e = Mathf.Lerp(0.03f, 0.62f, bt * bt); }
            else if (id == "static") e = 0.54f + 0.20f * (0.5f + 0.5f * Mathf.Sin(clock * 41f));
            else if (id == "glitch")
            {
                float g1 = 0.5f + 0.5f * Mathf.Sin(clock * 47f), g2 = 0.5f + 0.5f * Mathf.Sin(clock * 31f + 1.7f);
                col = Color.Lerp(Color.Lerp(Us.Hex("FFE1F0"), Us.Hex("BFE9FF"), g1), Us.Hex("FFF7D6"), g2 * 0.45f);
                e = 0.36f + 0.44f * g1 * g2;
            }
            else if (id == "black") { col = Us.Hex("3A3350"); e = 0.015f; }
            if (tvFlash > 0f && id != "black" && id != "glitch") e += tvFlash * (0.35f + 0.20f * Mathf.Sin(clock * 43f));
            Color tint = PIC_TINTS[Mathf.Clamp(tvPicMode, 0, PIC_TINTS.Length - 1)];
            if (tvPicMode != 0) col = new Color(Mathf.Clamp01(col.r * tint.r), Mathf.Clamp01(col.g * tint.g), Mathf.Clamp01(col.b * tint.b), 1f);
            glow.color = col;
            glow.intensity = Mathf.Max(0f, e * flick);
        }

        // 世界光照基准（来自 Godot 场景主光/辅光/轮廓光）
        static readonly Color wkBaseKeyCol = Us.Hex("FFF4E4"), wkBaseFillCol = Us.Hex("FFDCE8"), wkBaseRimCol = Us.Hex("FFFFFF"), wkBaseAmbCol = Us.Hex("FFF3E6"), wkBaseBg = Us.Hex("EFDFC8");
        const float wkBaseKeyE = 0.60f, wkBaseFillE = 0.11f, wkBaseRimE = 0.08f, wkBaseAmbE = 0.28f;
        Color wlCol = Us.Hex("FFE3B0"); float wlEnergy = 0.44f;
        Color wk_wcol = Us.Hex("FFE3B0"); float wk_we = 0.44f, wk_day_k = 1f, wk_tw = 0f, wk_night_w = 0f, wk_dl = 1f;
        void UpdateWindowLight(float dt)
        {
            if (windowLight == null) return;
            float fl = weatherShow != null ? Mathf.Clamp01(weatherShow.flash) : 0f;
            var rtm = weatherShow != null ? weatherShow.real_time_meta() : null;
            if (rtm != null)
            {
                wk_day_k = MiniJson.Num(rtm, "day_k", 1f); wk_tw = MiniJson.Num(rtm, "tw", 0f); wk_night_w = MiniJson.Num(rtm, "night_w", 0f);
                wk_dl = MiniJson.Num(rtm, "dl", wk_day_k);
            }
            float k = 1f - Mathf.Pow(0.004f, Mathf.Max(0.001f, dt));
            Color wcol = Color.Lerp(wlCol, Us.Hex("8FA8F0"), Mathf.Clamp01(wk_night_w * 0.78f));
            wcol = Color.Lerp(wcol, Us.Hex("FFB27A"), Mathf.Clamp01(wk_tw * 0.42f));
            float w_e = wlEnergy * Mathf.Lerp(0.38f, 1.0f, wk_dl) * (1f + wk_tw * 0.12f);
            wk_wcol = Color.Lerp(wk_wcol, wcol, k);
            wk_we = Mathf.Lerp(wk_we, w_e, k);
            windowLight.color = Color.Lerp(wk_wcol, Color.white, fl * 0.85f);
            windowLight.intensity = wk_we * (1f + fl * 2.6f);
            // 室内三盏灯 + 环境光 + 背景：随一天中的日光强度 wk_dl 连续变化（夜里更暗更冷，黄昏偏暖）
            if (keyL != null)
            {
                Color kc = Color.Lerp(wkBaseKeyCol, Us.Hex("9AA9EC"), Mathf.Clamp01(wk_night_w * 0.62f));
                kc = Color.Lerp(kc, Us.Hex("FFC58E"), Mathf.Clamp01(wk_tw * 0.55f));
                keyL.color = kc; keyL.intensity = wkBaseKeyE * Mathf.Lerp(0.30f, 1.0f, wk_dl) * (1f + wk_tw * 0.06f);
            }
            if (fillL != null)
            {
                Color fc = Color.Lerp(wkBaseFillCol, Us.Hex("8FA2E6"), Mathf.Clamp01(wk_night_w * 0.55f));
                fc = Color.Lerp(fc, Us.Hex("FFB99A"), Mathf.Clamp01(wk_tw * 0.35f));
                fillL.color = fc; fillL.intensity = wkBaseFillE * Mathf.Lerp(0.42f, 1.0f, wk_dl);
            }
            if (rimL != null)
            {
                rimL.color = Color.Lerp(wkBaseRimCol, Us.Hex("BFD2FF"), Mathf.Clamp01(wk_night_w * 0.85f));
                rimL.intensity = wkBaseRimE * Mathf.Lerp(0.75f, 1.0f, wk_dl) + wk_night_w * 0.07f;
            }
            Color ac = Color.Lerp(wkBaseAmbCol, Us.Hex("6F80C4"), Mathf.Clamp01(wk_night_w * 0.58f));
            ac = Color.Lerp(ac, Us.Hex("FFB88C"), Mathf.Clamp01(wk_tw * 0.32f));
            Color amb = ac * wkBaseAmbE * Mathf.Lerp(0.30f, 1.0f, wk_dl);
            if (lamp3D != null && lamp3D.isOn) amb += new Color(0.085f, 0.055f, 0.022f); // 台灯开着时补一点暖色环境光
            RenderSettings.ambientLight = new Color(amb.r, amb.g, amb.b, 1f);
            Color bg = Color.Lerp(wkBaseBg, Us.Hex("232C4E"), Mathf.Clamp01(wk_night_w * 0.9f));
            bg = Color.Lerp(bg * 0.80f, bg, wk_dl);
            cam.backgroundColor = bg;
        }

        // =====================================================================
        // 提示条
        // =====================================================================
        void TickHint(float dt)
        {
            if (inChapter) { hintTarget = 0f; }
            else
            {
                bool active = hintEnabled && introDone && !starting && !modalOpen && hoverId == "";
                if (!active) { hintTarget = 0f; hintHold = 0f; hintWait = Mathf.Max(hintWait, HINT_FIRST * 0.8f); }
                else if (hintHold > 0f)
                {
                    hintHold -= dt; hintTarget = 1f;
                    if (hintHold <= 0f) hintWait = HINT_GAP;
                }
                else
                {
                    hintWait -= dt; hintTarget = 0f;
                    if (hintWait <= 0f) { AdvanceHintText(); hintHold = HINT_SHOW; hintTarget = 1f; }
                }
            }
            hintAlpha = Mathf.MoveTowards(hintAlpha, hintTarget, dt / HINT_FADE);
            ApplyHint();
        }
        void AdvanceHintText()
        {
            hintTextIdx = (hintTextIdx + 1) % HINT_TEXTS.Length;
            if (hintText != null) hintText.text = HINT_TEXTS[hintTextIdx];
        }
        void ApplyHint()
        {
            if (hintRt == null) return;
            float a = Mathf.Clamp01(hintAlpha);
            bool vis = a > 0.01f && !inChapter;
            if (hintRt.gameObject.activeSelf != vis) hintRt.gameObject.SetActive(vis);
            if (hintGroup != null) hintGroup.alpha = a;
            if (vis && hintIcon != null)
            {
                float pulse = 0.92f + 0.10f * (0.5f + 0.5f * Mathf.Sin(clock * 5.4f));
                hintIcon.rectTransform.localScale = new Vector3(pulse, pulse, 1f);
            }
        }

        // =====================================================================
        // 键盘
        // =====================================================================
        void HandleKeys()
        {
            if (inChapter) return; // 内容层自己处理按键
            if (Input.GetKeyDown(KeyCode.Escape))
            {
                if (paper.paper_open) ClosePaper();
                else if (weatherOpen) CloseWeatherPanel();
                else if (modalOpen) CloseSettings();
                else if (introDone && !starting) OpenSettings();
            }
            if (Input.GetKeyDown(KeyCode.Return) || Input.GetKeyDown(KeyCode.KeypadEnter) || Input.GetKeyDown(KeyCode.Space))
            {
                if (modalOpen) return;
                if (paper.paper_open) { ClosePaper(); return; }
                if (weatherOpen) return;
                if (introDone && !starting) StartGame();
            }
            if (Input.GetKeyDown(KeyCode.LeftArrow) || Input.GetKeyDown(KeyCode.RightArrow))
            {
                if (modalOpen || !introDone || starting || paper.paper_open || weatherOpen) return;
                RefreshHitRects();
                TriggerTvChannel(Input.GetKeyDown(KeyCode.LeftArrow) ? -1 : 1, Vector2.zero);
            }
        }

        // =====================================================================
        // 鼠标按键（桌面点击 / 右键 / 滚轮）
        // =====================================================================
        void HandleMouseButtons()
        {
            if (inChapter) return;
            Vector2 mp = mousePos;
            if (Input.GetMouseButtonDown(0))
            {
                if (modalOpen) return; // 设置面板按钮由 UiButton 轮询处理
                if (paper.paper_open) { ClosePaper(); return; }
                if (weatherOpen)
                {
                    if (wxPanelRt != null && RectTransformUtility.RectangleContainsScreenPoint(wxPanelRt, Input.mousePosition, null))
                    {
                        // 点面板内部：交给 UiButton；若点在空白处（无按钮命中）则什么也不做
                    }
                    else CloseWeatherPanel();
                    return;
                }
                if (btnSettingsRt != null && RectTransformUtility.RectangleContainsScreenPoint(btnSettingsRt, Input.mousePosition, null)) return; // 设置按钮自己处理
                if (CanInteract())
                {
                    RefreshHitRects();
                    string tid = HitTest(mp);
                    if (tid != "")
                    {
                        if (movable.Contains(tid))
                        {
                            pressId = tid; pressPos = mp; pressT = clock; mousePos = mp;
                            return;
                        }
                        TriggerTarget(tid, mp);
                        return;
                    }
                }
                OnAnyClick();
            }
            else if (Input.GetMouseButtonUp(0))
            {
                if (inChapter || modalOpen) return;
                if (draggingId != "") { FinishDrag(mp); return; }
                if (pressId != "")
                {
                    string pid = pressId; pressId = "";
                    if (overlay != null) overlay.clear_hold();
                    TriggerTarget(pid, mp);
                }
            }
            else if (Input.GetMouseButtonDown(1))
            {
                if (modalOpen || paper.paper_open) return;
                if (weatherOpen) { CloseWeatherPanel(); return; }
                if (CanInteract())
                {
                    RefreshHitRects();
                    string tid = HitTest(mp);
                    if (IsTvChannelTarget(tid)) TriggerTvChannel(-1, mp);
                }
            }
            float wheel = Input.mouseScrollDelta.y;
            if (Mathf.Abs(wheel) > 0.01f && !modalOpen && !paper.paper_open && !weatherOpen && CanInteract())
            {
                RefreshHitRects();
                string tid = HitTest(mp);
                if (IsTvChannelTarget(tid)) TriggerTvChannel(wheel > 0 ? -1 : 1, mp);
            }
        }
        void OnAnyClick()
        {
            if (inChapter || starting || modalOpen || !introDone || paper.paper_open || weatherOpen) return;
            StartGame();
        }

        // =====================================================================
        // 进入过场
        // =====================================================================
        void FadeTitleUI(bool showUi)
        {
            if (btnSettingsGroup != null)
            {
                float a0 = btnSettingsGroup.alpha; float a1 = showUi ? 1f : 0f;
                StartCoroutine(FadeGroup(btnSettingsGroup, a0, a1, showUi ? 0.30f : 0.25f));
            }
            if (dustGroup != null)
            {
                float d0 = dustGroup.alpha, d1 = showUi ? 1f : 0f;
                StartCoroutine(FadeGroup(dustGroup, d0, d1, showUi ? 0.50f : 0.45f, showUi ? 0f : 0.55f));
            }
        }
        IEnumerator FadeGroup(CanvasGroup g, float from, float to, float dur, float delay = 0f)
        {
            if (delay > 0f) yield return new WaitForSeconds(delay);
            float t = 0f;
            while (t < 1f && g != null) { t = Mathf.Min(1f, t + Time.deltaTime / dur); g.alpha = Mathf.Lerp(from, to, t); yield return null; }
            if (g != null) g.alpha = to;
        }
        void SetTitleLayersVisible(bool v)
        {
            if (world != null) world.gameObject.SetActive(v);
            if (dustRt != null) dustRt.gameObject.SetActive(v);
            if (vignette != null) vignette.gameObject.SetActive(v);
            if (overlayRt != null) overlayRt.gameObject.SetActive(v);
            if (uiRoot != null) uiRoot.gameObject.SetActive(v);
            if (tvRect != null) tvRect.gameObject.SetActive(v);
            if (wxRect != null) wxRect.gameObject.SetActive(v);
        }
        void ApplyPush(float k)
        {
            cam.transform.localPosition = Vector3.Lerp(pushFromPos, pushToPos, k);
            cam.orthographicSize = Mathf.Lerp(pushFromSize, pushToSize, k);
        }
        void StartGame()
        {
            if (starting || !introDone || modalOpen || inChapter) return;
            starting = true;
            ResetInteractions();
            look = Vector2.zero; lookNow = Vector2.zero;
            cam.transform.localPosition = camHomePos; cam.orthographicSize = camHomeSize;
            tv.set_power(true, false);
            FadeTitleUI(false);
            enterStage = "glitch"; glitching = true;
            tv.force("glitch", 0f, true);
            snd.stop_music(0.55f);
            StartCoroutine(StartGameCo());
        }
        IEnumerator StartGameCo()
        {
            yield return new WaitForSeconds(ENTER_GLITCH_TIME);
            // 去掉原来那段“黑屏矩形”过场：雪花噪点直接推进镜头（电视仍保持 glitch 噪点动画）
            glitching = false; enterStage = "push";
            cam.transform.localPosition = camHomePos; cam.orthographicSize = camHomeSize;
            snd.play_sfx("enter_riser");
            var screenT = tvT.Find("屏幕");
            Vector3 fwd = cam.transform.forward.normalized;
            float aspect = cam.aspect;
            Vector3 tpos = screenT.position - fwd * PUSH_DIST;
            float tsize = Mathf.Min(1.485f * 0.94f, 1.98f * 0.94f / Mathf.Max(aspect, 0.2f)) * 0.5f; // Godot size → Unity 半高
            pushFromPos = camHomePos; pushFromSize = camHomeSize;
            pushToPos = transform.InverseTransformPoint(tpos); pushToSize = tsize; pushT = 0f;
            enterStage = "push"; glitching = false;
            while (pushT < 1f) yield return null;
            ApplyPush(1f);
            enterStage = "reveal";
            yield return RevealContentCo();
            starting = false; enterStage = "";
            hintWait = HINT_FIRST; hintHold = 0f;
        }
        IEnumerator RevealContentCo()
        {
            SetCurtain(1f);
            FadeTitleUI(true);
            SetTitleLayersVisible(false);
            var op = SceneManager.LoadSceneAsync("Playground", LoadSceneMode.Additive);
            if (op != null) while (!op.isDone) yield return null;
            var pg = FindObjectOfType<PlaygroundController>();
            if (pg != null)
            {
                pg.onBackRequested = ReturnToTitle;
            }
            if (cam != null) { cam.enabled = false; var ll = cam.GetComponent<AudioListener>(); if (ll != null) ll.enabled = false; }
            ProgressCache.record_entry(CONTENT_ID);
            inChapter = true;
            float t = 0f;
            while (t < 1f) { t = Mathf.Min(1f, t + Time.deltaTime / ENTER_REVEAL_TIME); SetCurtain(1f - TweenLite.OutQuad(t)); yield return null; }
            SetCurtain(0f);
        }
        public void ReturnToTitle()
        {
            if (starting) return;
            StartCoroutine(ReturnToTitleCo());
        }
        IEnumerator ReturnToTitleCo()
        {
            starting = true;
            Cursor.lockState = CursorLockMode.None; Cursor.visible = true;
            float t = 0f; float c0 = curtain.color.a;
            while (t < 1f) { t = Mathf.Min(1f, t + Time.deltaTime / 0.24f); SetCurtain(Mathf.Lerp(c0, 1f, TweenLite.SineInOut(t))); yield return null; }
            SetCurtain(1f);
            if (cam != null) { cam.enabled = true; var ll = cam.GetComponent<AudioListener>(); if (ll != null) ll.enabled = true; }
            var op = SceneManager.UnloadSceneAsync("Playground");
            if (op != null) while (!op.isDone) yield return null;
            inChapter = false;
            GameSettings.loaded = false; GameSettings.Load(); SyncAudioFromSettings(); RefreshButtons();
            SetTitleLayersVisible(true);
            FadeTitleUI(true);
            tv.restart();
            snd.play_music("title", 1.0f);
            ResetInteractions();
            glitching = false; enterStage = ""; pushT = 0f;
            cam.transform.localPosition = camHomePos; cam.transform.rotation = camHomeRot;
            camHomeSize = CamFitSize(); cam.orthographicSize = camHomeSize;
            t = 0f;
            while (t < 1f) { t = Mathf.Min(1f, t + Time.deltaTime / 0.32f); SetCurtain(1f - TweenLite.SineInOut(t)); yield return null; }
            SetCurtain(0f);
            hintWait = HINT_FIRST; hintHold = 0f; hintAlpha = 0f; hintTarget = 0f; hintTextIdx = -1;
            if (hintText != null) hintText.text = HINT_TEXTS[0];
            ApplyHint();
            RefreshHitRects();
            starting = false;
        }
        Quaternion camHomeRot;
        void Start() { }

        // =====================================================================
        // 设置面板开关
        // =====================================================================
        void OpenSettings()
        {
            if (modalOpen || starting || inChapter || !introDone) return;
            initArmed = false; initDoneFlash = false; initTimer = 0f;
            ClearHover(); CloseWeatherPanel();
            modalOpen = true; modalRt.gameObject.SetActive(true);
            snd.play_sfx("ui_open");
            Relayout();
            RefreshButtons();
            StartCoroutine(ModalOpenCo());
        }
        IEnumerator ModalOpenCo()
        {
            float t = 0f; var cg = modalRt.GetComponent<CanvasGroup>();
            while (t < 1f)
            {
                t = Mathf.Min(1f, t + Time.deltaTime / 0.22f);
                if (cg != null) cg.alpha = Mathf.Min(1f, t * 1.4f);
                float k = panelScale * (0.94f + 0.06f * TweenLite.OutBack(t));
                panelRt.localScale = new Vector3(k, k, 1f);
                yield return null;
            }
            if (cg != null) cg.alpha = 1f;
            panelRt.localScale = new Vector3(panelScale, panelScale, 1f);
        }
        void CloseSettings()
        {
            if (!modalOpen) return;
            modalOpen = false; modalRt.gameObject.SetActive(false);
            initArmed = false; initDoneFlash = false; initTimer = 0f;
            RefreshButtons();
            snd.play_sfx("ui_close");
        }
        void OnExitPressed()
        {
            if (starting) return;
            starting = true; modalOpen = false; modalRt.gameObject.SetActive(false);
            snd.play_sfx("ui_close");
            StartCoroutine(ExitCo());
        }
        IEnumerator ExitCo()
        {
            float t = 0f; float c0 = curtain.color.a;
            while (t < 1f) { t = Mathf.Min(1f, t + Time.deltaTime / 0.35f); SetCurtain(Mathf.Lerp(c0, 1f, TweenLite.SineInOut(t))); yield return null; }
            SetCurtain(1f);
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }
    }
}