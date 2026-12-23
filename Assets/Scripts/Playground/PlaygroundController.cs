using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Mute
{
    /// <summary>
    /// Mute · 试玩场（对应 Godot 场景/内容/试玩场.gd）：
    /// 自动存档（每 3 秒 + 打开暂停界面 / 返回 / 退出时）、Esc 暂停层（继续游戏 / 设置 / 退出游戏）、
    /// 设置页（全屏 / 分辨率 / 五路音量）、退出确认（返回登录界面 / 退出到桌面 / 取消）、
    /// 进场声音与墨色夜雾渲染设置（加性加载时覆盖启动页的 RenderSettings，离场时恢复）。
    /// </summary>
    public class PlaygroundController : MonoBehaviour
    {
        public Action onBackRequested;

        public const string SAVE_ID = "field";
        public const float AUTOSAVE_INTERVAL = 3.0f;
        static readonly string[] RES_NAMES = { "1280 × 720", "1600 × 900", "1920 × 1080", "2560 × 1440" };
        static readonly Vector2Int[] RESOLUTIONS = { new Vector2Int(1280, 720), new Vector2Int(1600, 900), new Vector2Int(1920, 1080), new Vector2Int(2560, 1440) };

        static readonly Color C_PAPER = Us.Hex("FAF1E2"), C_PAPER_LINE = Us.Hex("E6D6C2"), C_CREAM = Us.Hex("FFF6E8");
        static readonly Color C_INK = Us.Hex("26232D"), C_INK_DEEP = Us.Hex("3A3344"), C_SUB_SOFT = Us.Hex("9A8C98"), C_ROSE_SOFT = Us.Hex("F2A9C4");
        static readonly Color C_DIM = new Color(0.10f, 0.086f, 0.078f, 0.74f);

        FreeMoveController player;
        Camera cam;
        SoundManager snd;

        RectTransform canvasRoot, pauseRoot, menuPage, settingsPage, exitPage;
        UiButton fsBtn, backBtn, settingsBackBtn, exitBackBtn, exitDesktopBtn, exitCancelBtn;
        Text fsLabel, settingsNote, resLabel, resArrow, musicValue, ambValue, sfxValue, tvValue, uiValue, saveNote;
        UiBox resBox; UiDropdown resDd;
        UiSlider musicSlider, ambSlider, sfxSlider, tvSlider, uiSlider;

        bool menuOpen, settingsOpen, exitOpen, backSent;
        // 视角捕获 / Alt 鼠标
        bool mouseCapture, altHeld, hasAnchor; int anchorX, anchorY;
        RectTransform hudRoot; CanvasGroup hudGroup; UiButton escHudBtn; VecIconGraphic hudEscIcon;
        float autosaveT;
        bool lastSaveOk = true;
        string lastSavedAt = "";
        Dictionary<string, object> lastState = new Dictionary<string, object>();
        bool syncingAudioUi;

        // 进入前的渲染设置快照（返回启动页时恢复）
        bool oldFog; Color oldFogColor; FogMode oldFogMode; float oldFogDensity;
        UnityEngine.Rendering.AmbientMode oldAmbientMode; Color oldAmbient; Material oldSkybox;

        public bool is_menu_open() => menuOpen;
        public bool is_settings_open() => settingsOpen;
        public bool is_exit_dialog_open() => exitOpen;

        // =====================================================================
        void Awake()
        {
            SoundManager.EnsureExists();
            snd = SoundManager.I;
            player = FindObjectOfType<FreeMoveController>();
            var ct = transform.Find("相机");
            cam = ct != null ? ct.GetComponent<Camera>() : null;

            // 加性加载：用试玩场的墨色夜雾覆盖启动页的渲染设置（离场时恢复）
            oldFog = RenderSettings.fog; oldFogColor = RenderSettings.fogColor; oldFogMode = RenderSettings.fogMode; oldFogDensity = RenderSettings.fogDensity;
            oldAmbientMode = RenderSettings.ambientMode; oldAmbient = RenderSettings.ambientLight; oldSkybox = RenderSettings.skybox;
            RenderSettings.skybox = null;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = new Color(1f * 0.032f, 0.91764706f * 0.032f, 0.83137256f * 0.032f, 1f);
            RenderSettings.fog = true; RenderSettings.fogMode = FogMode.Exponential; RenderSettings.fogDensity = 0.075f;
            RenderSettings.fogColor = new Color(0.07058824f, 0.05882353f, 0.050980393f, 1f);

            BuildUi();
        }

        void Start()
        {
            backSent = false; menuOpen = false; settingsOpen = false; exitOpen = false;
            HideAllPages();
            pauseRoot.gameObject.SetActive(false);
            snd = snd != null ? snd : SoundManager.I;
            if (snd != null) snd.enter_field(1.6f);
            LoadSave();
            if (player != null) lastState = player.get_state();
            ApplyMouse(true);
            RefreshSaveNote();
        }

        void OnDestroy()
        {
            if (!backSent && lastState.Count > 0) ProgressCache.write_save(SAVE_ID, lastState);
            if (snd != null) { snd.leave_field(0.45f); snd.set_field_ducked(false); }
            Cursor.lockState = CursorLockMode.None; Cursor.visible = true;
            RenderSettings.fog = oldFog; RenderSettings.fogColor = oldFogColor; RenderSettings.fogMode = oldFogMode; RenderSettings.fogDensity = oldFogDensity;
            RenderSettings.ambientMode = oldAmbientMode; RenderSettings.ambientLight = oldAmbient; RenderSettings.skybox = oldSkybox;
        }

        void Update()
        {
            if (player != null) lastState = player.get_state();
            if (Input.GetKeyDown(KeyCode.Escape) && !backSent)
            {
                if (!menuOpen) OpenMenu();
                else if (exitOpen) CloseExitPage();
                else if (settingsOpen) CloseSettingsPage();
                else CloseMenu();
            }
            if (!backSent)
            {
                bool altNow = Input.GetKey(KeyCode.LeftAlt) || Input.GetKey(KeyCode.RightAlt);
                if (menuOpen || !mouseCapture) altHeld = false;
                else if (altNow != altHeld)
                {
                    altHeld = altNow;
                    if (player != null) player.altMode = altHeld;
                    if (altHeld)
                    {
                        // 按住 Alt：放出鼠标指针，用来点 HUD 图标（Esc 暂停 / 齿轮设置）
                        Cursor.lockState = CursorLockMode.None; Cursor.visible = true;
                    }
                    else
                    {
                        if (Application.isEditor) { Cursor.lockState = CursorLockMode.None; hasAnchor = TryGetCursor(out anchorX, out anchorY); }
                        else Cursor.lockState = CursorLockMode.Locked;
                        Cursor.visible = false;
                    }
                }
                // 编辑器下的软件捕获：系统光标每帧拉回锚点，防止滑出 Game 视图；视角只读 Mouse X/Y 增量
                if (mouseCapture && !altHeld && !menuOpen && Application.isEditor && hasAnchor) SetCursorPosSafe(anchorX, anchorY);
                RefreshHud();
            }
            if (menuOpen || backSent) return;
            autosaveT += Time.deltaTime;
            if (autosaveT >= AUTOSAVE_INTERVAL) SaveNow(false);
        }

        // =====================================================================
        // HUD：只在左上角保留一个像素风 Esc 键帽按钮（按住 Alt 显示鼠标后点击暂停）；右上角图标已删除
        // =====================================================================
        void OnHudEscPressed()
        {
            if (!altHeld || menuOpen || backSent) return;
            OpenMenu();
        }
        void RefreshHud()
        {
            if (hudRoot == null) return;
            bool show = !menuOpen && !backSent;
            if (hudRoot.gameObject.activeSelf != show) hudRoot.gameObject.SetActive(show);
            if (hudGroup != null) hudGroup.alpha = altHeld ? 1f : 0.88f;
        }

        // =====================================================================
        // 自动存档
        // =====================================================================
        void LoadSave()
        {
            if (player == null) return;
            var data = ProgressCache.read_save(SAVE_ID);
            if (data.Count == 0) return;
            if (!(data.TryGetValue("pos", out var po) && po is List<object> pl && pl.Count == 3)) return;
            float px = 0f, py = 0f, pz = 0f; bool ok = true;
            try { px = Us.Num(pl[0]); py = Us.Num(pl[1]); pz = Us.Num(pl[2]); } catch { ok = false; }
            if (!ok || Mathf.Abs(px) > 400f || Mathf.Abs(pz) > 400f || py < -10f || py > 50f) return;
            var pos = new Vector3(px, Mathf.Max(py, 0f), -pz); // 存档沿用 Godot 坐标（z 取反）
            float rot = MiniJson.Num(data, "rot", Mathf.PI);
            float yaw = MiniJson.Num(data, "cam_yaw", 0f);
            float pitch = MiniJson.Num(data, "cam_pitch", 0.26f);
            player.apply_state(pos, rot, yaw, pitch);
            lastSavedAt = MiniJson.Str(data, "saved_at", "");
            RefreshSaveNote();
        }

        bool SaveNow(bool feedback)
        {
            Dictionary<string, object> st = null;
            if (player != null) { st = player.get_state(); lastState = st; }
            else if (lastState.Count > 0) st = lastState;
            if (st == null) return false;
            var res = ProgressCache.write_save(SAVE_ID, st);
            lastSaveOk = res.TryGetValue("saved", out var sv) && sv is bool b && b;
            lastSavedAt = res.TryGetValue("saved_at", out var av) ? (av as string ?? "") : "";
            autosaveT = 0f;
            if (feedback) RefreshSaveNote();
            return lastSaveOk;
        }

        void RefreshSaveNote()
        {
            if (saveNote == null) return;
            if (!lastSaveOk) saveNote.text = "自动保存失败：无写入权限";
            else if (lastSavedAt.Length >= 19) saveNote.text = "进度已自动保存 · " + lastSavedAt.Substring(11, 8);
            else if (lastSavedAt != "") saveNote.text = "进度已自动保存";
            else saveNote.text = "进度自动保存";
        }

        // =====================================================================
        // 暂停层：打开 / 关闭
        // =====================================================================
        void OpenMenu()
        {
            if (menuOpen || backSent) return;
            menuOpen = true;
            if (player != null) player.set_frozen(true);
            SaveNow(true);
            pauseRoot.gameObject.SetActive(true);
            ApplyMouse(false);
            ShowMainPanel();
            if (snd != null) { snd.set_field_ducked(true); snd.play_sfx("ui_open"); }
        }

        void CloseMenu()
        {
            if (!menuOpen) return;
            menuOpen = false; settingsOpen = false; exitOpen = false;
            pauseRoot.gameObject.SetActive(false);
            HideAllPages();
            if (player != null) player.set_frozen(false);
            if (!backSent) ApplyMouse(true);
            if (snd != null) { snd.set_field_ducked(false); snd.play_sfx("ui_close"); }
        }

        void HideAllPages()
        {
            if (menuPage != null) menuPage.gameObject.SetActive(false);
            if (settingsPage != null) settingsPage.gameObject.SetActive(false);
            if (exitPage != null) exitPage.gameObject.SetActive(false);
        }

        void ShowMainPanel()
        {
            settingsOpen = false; exitOpen = false;
            if (settingsPage != null) settingsPage.gameObject.SetActive(false);
            if (exitPage != null) exitPage.gameObject.SetActive(false);
            if (menuPage != null) menuPage.gameObject.SetActive(true);
        }

        void OnResumePressed() { CloseMenu(); }

        void OnSettingsPressed()
        {
            if (backSent) return;
            if (snd != null) snd.play_sfx("ui_click");
            RefreshSettingsUi();
            settingsOpen = true; exitOpen = false;
            if (menuPage != null) menuPage.gameObject.SetActive(false);
            if (exitPage != null) exitPage.gameObject.SetActive(false);
            if (settingsPage != null) settingsPage.gameObject.SetActive(true);
        }

        void CloseSettingsPage()
        {
            if (!settingsOpen) return;
            settingsOpen = false;
            if (settingsPage != null) settingsPage.gameObject.SetActive(false);
            if (menuPage != null) menuPage.gameObject.SetActive(true);
            if (snd != null) snd.play_sfx("ui_close");
        }

        void OnQuitPressed()
        {
            if (backSent) return;
            if (snd != null) snd.play_sfx("ui_click");
            exitOpen = true; settingsOpen = false;
            if (menuPage != null) menuPage.gameObject.SetActive(false);
            if (settingsPage != null) settingsPage.gameObject.SetActive(false);
            if (exitPage != null) exitPage.gameObject.SetActive(true);
        }

        void CloseExitPage()
        {
            if (!exitOpen) return;
            exitOpen = false;
            if (exitPage != null) exitPage.gameObject.SetActive(false);
            if (menuPage != null) menuPage.gameObject.SetActive(true);
            if (snd != null) snd.play_sfx("ui_close");
        }

        void OnBackPressed()
        {
            if (backSent) return;
            if (snd != null) snd.play_sfx("ui_close");
            if (player != null) player.set_frozen(true);
            SaveNow(false);
            menuOpen = false; settingsOpen = false; exitOpen = false;
            if (pauseRoot != null) pauseRoot.gameObject.SetActive(false);
            backSent = true;
            ApplyMouse(false);
            onBackRequested?.Invoke();
        }

        void OnQuitDesktopPressed()
        {
            if (backSent) return;
            if (snd != null) snd.play_sfx("ui_close");
            if (player != null) player.set_frozen(true);
            SaveNow(false);
            backSent = true;
            ApplyMouse(false);
            Debug.Log("[试玩场] 退出到桌面");
            Application.Quit();
        }

        void ApplyMouse(bool capture)
        {
            mouseCapture = capture; altHeld = false;
            if (player != null) { player.captureMouse = capture; player.altMode = false; }
            if (capture)
            {
                if (Application.isEditor)
                {
                    // 团结编辑器里用 CursorLockMode.Locked 会把 Input.mousePosition 弄成乱值、Mouse X/Y 恒为 0（视角转不动）。
                    // 编辑器下改成：光标隐藏但不锁定，每帧用系统 API 把它拉回锚点；视角只吃 Mouse X/Y 的相对增量。
                    Cursor.lockState = CursorLockMode.None;
                    Cursor.visible = false;
                    hasAnchor = TryGetCursor(out anchorX, out anchorY);
                }
                else
                {
                    Cursor.lockState = CursorLockMode.Locked;
                    Cursor.visible = false;
                    hasAnchor = false;
                }
            }
            else
            {
                Cursor.lockState = CursorLockMode.None;
                Cursor.visible = true;
                hasAnchor = false;
            }
            if (hudRoot != null) hudRoot.gameObject.SetActive(!menuOpen && !backSent);
        }

#if UNITY_EDITOR_WIN || UNITY_STANDALONE_WIN
        [StructLayout(LayoutKind.Sequential)] struct POINT { public int X, Y; }
        [DllImport("user32.dll")] static extern bool GetCursorPos(out POINT p);
        [DllImport("user32.dll")] static extern bool SetCursorPos(int x, int y);
        static bool TryGetCursor(out int x, out int y)
        {
            try { POINT p; if (GetCursorPos(out p)) { x = p.X; y = p.Y; return true; } } catch { }
            x = 0; y = 0; return false;
        }
        static void SetCursorPosSafe(int x, int y) { try { SetCursorPos(x, y); } catch { } }
#else
        static bool TryGetCursor(out int x, out int y) { x = 0; y = 0; return false; }
        static void SetCursorPosSafe(int x, int y) { }
#endif

        // =====================================================================
        // 设置页逻辑（与启动页共用 GameSettings：settings.cfg）
        // =====================================================================
        int ResIndex()
        {
            for (int i = 0; i < RESOLUTIONS.Length; i++) if (RESOLUTIONS[i].x == GameSettings.window_w && RESOLUTIONS[i].y == GameSettings.window_h) return i;
            return 0;
        }

        void RefreshSettingsUi()
        {
            GameSettings.loaded = false; GameSettings.Load();
            bool fs = GameSettings.fullscreen;
            if (fsLabel != null) fsLabel.text = fs ? "全屏：开" : "全屏：关";
            int ri = ResIndex();
            if (resDd != null)
            {
                resDd.selected = ri; resLabel.text = resDd.items[ri];
                resDd.interactable = !fs; resDd.SetOpen(false);
                var stDis = BoxStyle.ButtonDisabled(); var stNor = BoxStyle.ButtonNormal();
                if (fs) { resBox.bg = stDis.bg; resBox.borderColor = stDis.border; resBox.shadowColor = new Color(0, 0, 0, 0); resLabel.color = stDis.font; resArrow.color = stDis.font; }
                else { resBox.bg = stNor.bg; resBox.borderColor = stNor.border; resBox.shadowColor = stNor.shadow; resLabel.color = stNor.font; resArrow.color = stNor.font; }
                resBox.SetVerticesDirty();
            }
            syncingAudioUi = true;
            float mv = snd != null ? snd.music_vol : 0.6f, av = snd != null ? snd.amb_vol : 0.8f, sv = snd != null ? snd.sfx_vol : 1f, tv = snd != null ? snd.tv_vol : 0.7f, uv = snd != null ? snd.ui_vol : 0.8f;
            if (musicSlider != null) musicSlider.SetValue(mv, false);
            if (ambSlider != null) ambSlider.SetValue(av, false);
            if (sfxSlider != null) sfxSlider.SetValue(sv, false);
            if (tvSlider != null) tvSlider.SetValue(tv, false);
            if (uiSlider != null) uiSlider.SetValue(uv, false);
            if (musicValue != null) musicValue.text = SoundManager.vol_text(mv);
            if (ambValue != null) ambValue.text = SoundManager.vol_text(av);
            if (sfxValue != null) sfxValue.text = SoundManager.vol_text(sv);
            if (tvValue != null) tvValue.text = SoundManager.vol_text(tv);
            if (uiValue != null) uiValue.text = SoundManager.vol_text(uv);
            syncingAudioUi = false;
            if (settingsNote != null)
            {
                if (fs) settingsNote.text = "当前全屏 · 按屏幕分辨率显示；切回窗口时使用所选分辨率";
                else { var sz = RESOLUTIONS[ri]; settingsNote.text = "当前窗口 " + sz.x + " × " + sz.y + " · 更改分辨率即时生效"; }
            }
        }

        void OnFullscreenPressed()
        {
            GameSettings.fullscreen = !GameSettings.fullscreen;
            if (!Application.isEditor) GameSettings.ApplyDisplay();
            RefreshSettingsUi(); GameSettings.Save();
            if (snd != null) snd.play_sfx("ui_toggle");
        }

        void OnResolutionSelected(int i)
        {
            if (i < 0 || i >= RESOLUTIONS.Length) return;
            GameSettings.window_w = RESOLUTIONS[i].x; GameSettings.window_h = RESOLUTIONS[i].y;
            if (!GameSettings.fullscreen && !Application.isEditor) GameSettings.ApplyDisplay();
            RefreshSettingsUi(); GameSettings.Save();
            if (snd != null) snd.play_sfx("ui_click");
        }

        void OnVolumeChanged(int kind, float v)
        {
            if (syncingAudioUi || snd == null) return;
            switch (kind)
            {
                case 0: snd.set_music_volume(v, true); if (musicValue != null) musicValue.text = SoundManager.vol_text(v); break;
                case 1: snd.set_amb_volume(v, true); if (ambValue != null) ambValue.text = SoundManager.vol_text(v); break;
                case 2: snd.set_sfx_volume(v, true); if (sfxValue != null) sfxValue.text = SoundManager.vol_text(v); break;
                case 3: snd.set_tv_volume(v, true); if (tvValue != null) tvValue.text = SoundManager.vol_text(v); break;
                case 4: snd.set_ui_volume(v, true); if (uiValue != null) uiValue.text = SoundManager.vol_text(v); break;
            }
        }

        // =====================================================================
        // 运行时搭 UI（稿纸 + 墨边 + 玫粉硬投影）
        // =====================================================================
        void BuildUi()
        {
            UiKit.CreateCanvas("试玩场界面", transform, out canvasRoot);
            var canvas = canvasRoot.GetComponent<Canvas>(); if (canvas != null) canvas.sortingOrder = 20;

            BuildHud(canvasRoot);
            pauseRoot = UiKit.NewRect("暂停层", canvasRoot); UiKit.Full(pauseRoot);

            // ---------- 暂停主面板 ----------
            menuPage = UiKit.NewRect("暂停菜单", pauseRoot); UiKit.Full(menuPage);
            var dim = UiKit.NewRect("压暗", menuPage); UiKit.Full(dim);
            var dimImg = dim.gameObject.AddComponent<ColorRectImage>(); dimImg.color = C_DIM;

            float cw = 440f, ch = 410f;
            var card = UiKit.NewRect("面板", menuPage);
            card.anchorMin = card.anchorMax = new Vector2(0.5f, 0.5f); card.pivot = new Vector2(0.5f, 0.5f);
            card.anchoredPosition = Vector2.zero; card.sizeDelta = new Vector2(cw, ch);
            var cardBox = card.gameObject.AddComponent<UiBox>();
            cardBox.bg = C_PAPER; cardBox.borderColor = C_INK; cardBox.bwL = cardBox.bwT = cardBox.bwR = cardBox.bwB = 3f;
            cardBox.shadowColor = new Color(0f, 0f, 0f, 0.55f); cardBox.shadowOffset = new Vector2(8, 10); cardBox.shadowSize = 2f;

            float cx = 42f, innerW = cw - 84f;
            MakeLabel(card, "标题", cx, 32, innerW, 56, "暂停", Fonts.Bold, 40, C_INK, TextAnchor.MiddleCenter);
            MakeLabel(card, "副标", cx, 90, innerW, 22, "游戏已暂停", Fonts.Regular, 15, C_SUB_SOFT, TextAnchor.MiddleCenter);
            ColorBlock(card, "分隔线", cx, 124, innerW, 2, C_PAPER_LINE);
            MakeButton(card, "继续按钮", (cw - 320f) * 0.5f, 140, 320, 52, "继续游戏", OnResumePressed, out _, 22);
            MakeButton(card, "设置按钮", (cw - 320f) * 0.5f, 204, 320, 52, "设置", OnSettingsPressed, out _, 22);
            MakeButton(card, "退出游戏按钮", (cw - 320f) * 0.5f, 268, 320, 52, "退出游戏", OnQuitPressed, out _, 22);
            saveNote = MakeLabel(card, "保存说明", cx, 334, innerW, 20, "进度自动保存", Fonts.Regular, 13, C_SUB_SOFT, TextAnchor.MiddleCenter);
            MakeLabel(card, "按键说明", cx, 358, innerW, 20, "Esc 继续", Fonts.Regular, 13, C_SUB_SOFT, TextAnchor.MiddleCenter);

            // ---------- 设置页（整页稿纸） ----------
            settingsPage = UiKit.NewRect("设置页", pauseRoot); UiKit.Full(settingsPage);
            var spBox = settingsPage.gameObject.AddComponent<UiBox>(); spBox.bg = C_PAPER;
            var content = UiKit.NewRect("内容", settingsPage);
            content.anchorMin = content.anchorMax = new Vector2(0.5f, 0.5f); content.pivot = new Vector2(0.5f, 0.5f);
            content.anchoredPosition = Vector2.zero; content.sizeDelta = new Vector2(880f, 720f);
            float W = 880f, midX = W * 0.5f;
            MakeLabel(content, "标题", 0, 38, W, 56, "设置", Fonts.Bold, 40, C_INK, TextAnchor.MiddleCenter);
            MakeLabel(content, "副标", 0, 96, W, 22, "显示与声音", Fonts.Regular, 15, C_SUB_SOFT, TextAnchor.MiddleCenter);
            ColorBlock(content, "分隔线", 0, 130, W, 2, C_PAPER_LINE);
            fsLabel = null;
            var fsB = MakeButton(content, "全屏按钮", midX - 160f, 148, 320, 52, "全屏：开", OnFullscreenPressed, out fsLabel, 22);
            MakeLabel(content, "分辨率标签", 0, 212, W, 20, "窗口分辨率", Fonts.Regular, 13, C_SUB_SOFT, TextAnchor.MiddleCenter);
            // 下拉：分辨率选择
            var ddRt = UiKit.NewRect("分辨率选择", content); UiKit.TopLeft(ddRt, midX - 160f, 236, 320, 52);
            var ddBoxRt = UiKit.NewRect("底", ddRt); UiKit.Full(ddBoxRt);
            resBox = ddBoxRt.gameObject.AddComponent<UiBox>();
            var stN = BoxStyle.ButtonNormal();
            resBox.bg = stN.bg; resBox.borderColor = stN.border; resBox.bwL = resBox.bwT = resBox.bwR = resBox.bwB = 3f;
            resBox.shadowColor = stN.shadow; resBox.shadowOffset = new Vector2(3, 5); resBox.shadowSize = 1f;
            resLabel = UiKit.Label(ddRt, "文字", RES_NAMES[0], Fonts.Bold, 21, C_INK, 16, 0, 250, 52, TextAnchor.MiddleLeft);
            resArrow = UiKit.Label(ddRt, "箭头", "▾", Fonts.Bold, 20, C_INK, 276, 0, 30, 52, TextAnchor.MiddleCenter);
            resDd = ddRt.gameObject.AddComponent<UiDropdown>();
            resDd.items = RES_NAMES; resDd.Bind(resBox, resLabel, resArrow); resDd.onChanged = OnResolutionSelected;

            settingsNote = MakeLabel(content, "说明", 0, 298, W, 20, "当前全屏 · 按屏幕分辨率显示；切回窗口时使用所选分辨率", Fonts.Regular, 13, C_SUB_SOFT, TextAnchor.MiddleCenter);
            MakeLabel(content, "声音标签", 0, 330, W, 20, "声音", Fonts.Regular, 13, C_SUB_SOFT, TextAnchor.MiddleCenter);
            string[] names = { "音乐", "环境", "音效", "电视底噪", "界面" };
            float[] defs = { 0.6f, 0.8f, 1f, 0.7f, 0.8f };
            var sliders = new UiSlider[5]; var vals = new Text[5];
            float rowX = 120f, rowW = 640f, labelW = 96f, sliderX = rowX + labelW + 10f, sliderW = 440f, valX = sliderX + sliderW + 10f, valW = rowW - (labelW + 10f + sliderW + 10f);
            for (int i = 0; i < 5; i++)
            {
                float y = 354f + i * 46f;
                MakeLabel(content, names[i] + "标签", rowX, y, labelW, 34, names[i], Fonts.Regular, 19, C_INK, TextAnchor.MiddleLeft);
                sliders[i] = BuildSlider(content, names[i] + "滑条", sliderX, y, sliderW, 34, defs[i], i);
                vals[i] = MakeLabel(content, names[i] + "数值", valX, y, valW, 34, SoundManager.vol_text(defs[i]), Fonts.Regular, 19, C_INK, TextAnchor.MiddleRight);
            }
            musicSlider = sliders[0]; ambSlider = sliders[1]; sfxSlider = sliders[2]; tvSlider = sliders[3]; uiSlider = sliders[4];
            musicValue = vals[0]; ambValue = vals[1]; sfxValue = vals[2]; tvValue = vals[3]; uiValue = vals[4];
            ColorBlock(content, "分隔线2", 0, 590, W, 2, C_PAPER_LINE);
            MakeButton(content, "返回按钮", midX - 160f, 606, 320, 52, "返回", CloseSettingsPage, out _, 22);

            // ---------- 退出确认 ----------
            exitPage = UiKit.NewRect("退出确认", pauseRoot); UiKit.Full(exitPage);
            var dim2 = UiKit.NewRect("压暗", exitPage); UiKit.Full(dim2);
            var dimImg2 = dim2.gameObject.AddComponent<ColorRectImage>(); dimImg2.color = C_DIM;
            float ew = 460f, eh = 396f;
            var card2 = UiKit.NewRect("面板", exitPage);
            card2.anchorMin = card2.anchorMax = new Vector2(0.5f, 0.5f); card2.pivot = new Vector2(0.5f, 0.5f);
            card2.anchoredPosition = Vector2.zero; card2.sizeDelta = new Vector2(ew, eh);
            var c2Box = card2.gameObject.AddComponent<UiBox>();
            c2Box.bg = C_PAPER; c2Box.borderColor = C_INK; c2Box.bwL = c2Box.bwT = c2Box.bwR = c2Box.bwB = 3f;
            c2Box.shadowColor = new Color(0f, 0f, 0f, 0.55f); c2Box.shadowOffset = new Vector2(8, 10); c2Box.shadowSize = 2f;
            float ex = 46f, einW = ew - 92f;
            MakeLabel(card2, "标题", ex, 32, einW, 56, "退出游戏", Fonts.Bold, 40, C_INK, TextAnchor.MiddleCenter);
            MakeLabel(card2, "副标", ex, 90, einW, 22, "要回到哪里？", Fonts.Regular, 15, C_SUB_SOFT, TextAnchor.MiddleCenter);
            ColorBlock(card2, "分隔线", ex, 124, einW, 2, C_PAPER_LINE);
            MakeButton(card2, "返回登录按钮", (ew - 320f) * 0.5f, 140, 320, 52, "返回登录界面", OnBackPressed, out _, 22);
            MakeButton(card2, "退出桌面按钮", (ew - 320f) * 0.5f, 204, 320, 52, "退出到桌面", OnQuitDesktopPressed, out _, 22);
            MakeButton(card2, "取消按钮", (ew - 320f) * 0.5f, 268, 320, 52, "取消", CloseExitPage, out _, 22);
            MakeLabel(card2, "提示", ex, 338, einW, 20, "退出前会自动保存当前进度", Fonts.Regular, 13, C_SUB_SOFT, TextAnchor.MiddleCenter);

            HideAllPages();
        }

        static T AddPainter<T>(GameObject go) where T : PainterGraphic
        {
            if (go.GetComponent<CanvasRenderer>() == null) go.AddComponent<CanvasRenderer>();
            return go.AddComponent<T>();
        }

        void BuildHud(Transform parent)
        {
            hudRoot = UiKit.NewRect("HUD", parent); UiKit.Full(hudRoot);
            hudGroup = hudRoot.gameObject.AddComponent<CanvasGroup>(); hudGroup.alpha = 0.88f; hudGroup.interactable = false; hudGroup.blocksRaycasts = false;
            var st = BoxStyle.ButtonNormal();

            // 左上：像素风 Esc 键帽图标按钮（图标自带宽高键帽和像素字 ESC，不再叠 Text）
            var escRt = UiKit.NewRect("Esc暂停图标", hudRoot); UiKit.TopLeft(escRt, 24, 22, 76, 52);
            var escBg = UiKit.NewRect("底", escRt); UiKit.Full(escBg);
            var escBox = escBg.gameObject.AddComponent<UiBox>();
            escBox.bg = st.bg; escBox.borderColor = st.border; escBox.bwL = escBox.bwT = escBox.bwR = escBox.bwB = st.bw;
            escBox.shadowColor = st.shadow; escBox.shadowOffset = st.shadowOff; escBox.shadowSize = st.shadowSize;
            var keyRt = UiKit.NewRect("Esc键帽", escBg); UiKit.TopLeft(keyRt, 8, 6, 60, 40);
            hudEscIcon = AddPainter<VecIconGraphic>(keyRt.gameObject);
            hudEscIcon.kind = VecIconKind.EscKey; hudEscIcon.ink = st.font; hudEscIcon.paper = st.bg; hudEscIcon.raycastTarget = false;
            escHudBtn = escRt.gameObject.AddComponent<UiButton>();
            escHudBtn.Bind(escBox, null); escHudBtn.icon = hudEscIcon; escHudBtn.onClick = OnHudEscPressed;

            // 底部操作提示
            var tip = UiKit.Label(hudRoot, "HUD提示", "按住 Alt 显示鼠标 · 点左上角 ESC 暂停", Fonts.Regular, 14, new Color(1f, 0.96f, 0.9f, 0.82f), 0, 0, 560, 24, TextAnchor.MiddleCenter);
            var trt = tip.rectTransform;
            trt.anchorMin = trt.anchorMax = new Vector2(0.5f, 0f); trt.pivot = new Vector2(0.5f, 0f);
            trt.anchoredPosition = new Vector2(0f, 16f); trt.sizeDelta = new Vector2(560f, 24f);
            var sh = tip.gameObject.AddComponent<Shadow>();
            sh.effectColor = new Color(0.06f, 0.05f, 0.08f, 0.92f); sh.effectDistance = new Vector2(1f, -1f);
        }

        UiButton MakeButton(Transform parent, string name, float x, float y, float w, float h, string text, Action onClick, out Text label, float fontSize = 22f)
        {
            var rt = UiKit.NewRect(name, parent); UiKit.TopLeft(rt, x, y, w, h);
            var brt = UiKit.NewRect("底", rt); UiKit.Full(brt);
            var box = brt.gameObject.AddComponent<UiBox>();
            var st = BoxStyle.ButtonNormal();
            box.bg = st.bg; box.borderColor = st.border; box.bwL = box.bwT = box.bwR = box.bwB = st.bw;
            box.shadowColor = st.shadow; box.shadowOffset = st.shadowOff; box.shadowSize = st.shadowSize;
            label = UiKit.Label(brt, "文字", text, Fonts.Bold, (int)fontSize, st.font, 0, 0, w, h, TextAnchor.MiddleCenter);
            var btn = rt.gameObject.AddComponent<UiButton>();
            btn.Bind(box, label); btn.onClick = onClick;
            return btn;
        }

        Text MakeLabel(Transform parent, string name, float x, float y, float w, float h, string text, FontHandle font, int fs, Color col, TextAnchor anchor)
        {
            var t = UiKit.Label(parent, name, text, font, fs, col, x, y, w, h, anchor);
            t.verticalOverflow = VerticalWrapMode.Overflow;
            return t;
        }

        void ColorBlock(Transform parent, string name, float x, float y, float w, float h, Color c)
        {
            var rt = UiKit.NewRect(name, parent); UiKit.TopLeft(rt, x, y, w, h);
            var img = rt.gameObject.AddComponent<ColorRectImage>(); img.color = c;
        }

        UiSlider BuildSlider(Transform parent, string name, float x, float y, float w, float h, float val, int kind)
        {
            var rt = UiKit.NewRect(name, parent); UiKit.TopLeft(rt, x, y, w, h);
            var trackRt = UiKit.NewRect("槽", rt);
            var track = trackRt.gameObject.AddComponent<UiBox>();
            var fillRt = UiKit.NewRect("填充", rt);
            var fill = fillRt.gameObject.AddComponent<UiBox>();
            var knobRt = UiKit.NewRect("钮", rt);
            var knob = knobRt.gameObject.AddComponent<Image>();
            knob.raycastTarget = false;
            var t1 = Resources.Load<Texture2D>("Art/Launch/slider_grabber");
            if (t1 != null) knob.sprite = Sprite.Create(t1, new Rect(0, 0, t1.width, t1.height), new Vector2(0.5f, 0.5f));
            var sl = rt.gameObject.AddComponent<UiSlider>();
            sl.step = 0.01f; sl.value = val;
            sl.Build(track, fill, knob);
            sl.onChanged = v => OnVolumeChanged(kind, v);
            return sl;
        }
    }
}