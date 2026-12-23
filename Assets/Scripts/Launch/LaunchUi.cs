using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Mute
{
    public partial class LaunchController
    {
        Text hintText; Image hintIcon; UiBox hintBox; float hintW = 300f, hintH = 54f;
        UiButton fsBtn, hintBtn, exitBtn, initBtn, backBtn, wxCloseBtn, wxRandBtn;
        Text fsLabel, hintBtnLabel, initLabel, noteText, cacheNote, wxNote;
        UiDropdown resDd; UiBox resBox; Text resLabel, resArrow;
        UiSlider musicSlider, ambSlider, sfxSlider, tvSlider, uiSlider;
        Text musicValue, ambValue, sfxValue, tvValue, uiValue;
        UiBox exitBox; Text exitLabel;
        float panelScale = 1f;
        bool initArmed, initDoneFlash; float initTimer;
        float wxPanelW = 352f, wxPanelH = 300f;
        readonly Dictionary<string, UiButton> weatherBtns = new Dictionary<string, UiButton>();
        readonly Dictionary<string, Text> weatherLabels = new Dictionary<string, Text>();
        string weatherId = "spring_sun";

        static readonly Color C_INK_UI = Us.Hex("26232D"), C_GRAY = Us.Hex("9A8C98"), C_LABEL = Us.Hex("5E5260"), C_CREAM_UI = Us.Hex("FFF6E8"), C_ROSE_UI = Us.Hex("C2427E");

        // =====================================================================
        // 标题界面：设置按钮 + 提示条
        // =====================================================================
        void BuildTitleUI()
        {
            // ---- 设置按钮（右上角）：定制齿轮图标，不再用文字 ----
            btnSettingsRt = UiKit.NewRect("设置按钮", uiRoot);
            btnSettingsRt.anchorMin = btnSettingsRt.anchorMax = new Vector2(1, 1); btnSettingsRt.pivot = new Vector2(1, 1);
            btnSettingsRt.anchoredPosition = new Vector2(-30, -24); btnSettingsRt.sizeDelta = new Vector2(58, 58);
            btnSettingsGroup = btnSettingsRt.gameObject.AddComponent<CanvasGroup>(); btnSettingsGroup.alpha = 0f;
            var sboxRt = UiKit.NewRect("底", btnSettingsRt); UiKit.Full(sboxRt);
            var sbox = sboxRt.gameObject.AddComponent<UiBox>();
            var st0 = BoxStyle.ButtonNormal();
            sbox.bg = st0.bg; sbox.borderColor = st0.border; sbox.bwL = sbox.bwT = sbox.bwR = sbox.bwB = st0.bw;
            sbox.shadowColor = st0.shadow; sbox.shadowOffset = st0.shadowOff; sbox.shadowSize = st0.shadowSize;
            var sgear = UiKit.NewRect("齿轮图标", sboxRt); UiKit.TopLeft(sgear, 12, 11, 34, 34);
            var sicon = AddPainter<VecIconGraphic>(sgear.gameObject);
            sicon.kind = VecIconKind.Gear; sicon.ink = st0.font; sicon.paper = st0.bg; sicon.raycastTarget = false;
            var sbtn = btnSettingsRt.gameObject.AddComponent<UiButton>();
            sbtn.Bind(sbox, null); sbtn.icon = sicon; sbtn.onClick = OpenSettings;

            // ---- 提示条（底部居中）----
            hintRt = UiKit.NewRect("提示条", uiRoot);
            hintGroup = hintRt.gameObject.AddComponent<CanvasGroup>(); hintGroup.alpha = 0f; hintGroup.interactable = false; hintGroup.blocksRaycasts = false;
            var hbRt = UiKit.NewRect("底", hintRt); UiKit.Full(hbRt);
            hintBox = hbRt.gameObject.AddComponent<UiBox>();
            hintBox.bg = C_INK_UI; hintBox.shadowColor = new Color(0.949f, 0.663f, 0.769f, 0.95f); hintBox.shadowOffset = new Vector2(5, 5); hintBox.shadowSize = 2f;
            var iconRt = UiKit.NewRect("鼠标图标", hintRt);
            hintIcon = iconRt.gameObject.AddComponent<Image>();
            var iconSprite = atlas.MakeSprite("ui_mouse");
            hintIcon.sprite = iconSprite; hintIcon.color = C_CREAM_UI; hintIcon.raycastTarget = false; hintIcon.preserveAspect = true;
            var e = atlas.Get("ui_mouse");
            hintIcon.rectTransform.anchorMin = hintIcon.rectTransform.anchorMax = new Vector2(0, 1); hintIcon.rectTransform.pivot = new Vector2(0.5f, 0.5f);
            hintIcon.rectTransform.sizeDelta = new Vector2(e.w, e.h);
            hintText = UiKit.Label(hintRt, "提示文字", HINT_TEXTS[0], Fonts.Bold, 25, C_CREAM_UI, 0, 0, 10, 10, TextAnchor.MiddleLeft);
            hintRt.gameObject.SetActive(false);
            hintTextIdx = 0;
        }

        void Relayout()
        {
            Vector2 sz = canvasRt.rect.size; if (sz.x < 2f || sz.y < 2f) sz = new Vector2(1280, 720);
            // 提示条
            float tw = Fonts.Bold.Width(hintText != null ? hintText.text : HINT_TEXTS[0], 25);
            var e = atlas.Get("ui_mouse");
            float iw = Mathf.Max(1, e.w), ih = Mathf.Max(1, e.h);
            hintW = 20f + iw + 12f + tw + 26f; hintH = Mathf.Max(54f, 9f + Mathf.Max(ih, 34f) + 12f);
            UiKit.TopLeft(hintRt, Mathf.Round(sz.x * 0.5f - hintW * 0.5f), Mathf.Round(sz.y - 76f), hintW, hintH);
            ((RectTransform)hintIcon.transform).anchoredPosition = new Vector2(20f + iw * 0.5f, -(hintH * 0.5f));
            UiKit.TopLeft((RectTransform)hintText.transform, 20f + iw + 12f, 0f, tw + 6f, hintH);
            // 设置面板
            float k = Mathf.Min(sz.x / PANEL_W, sz.y / PANEL_H); if (k <= 0.01f) k = 1f;
            panelScale = k;
            UiKit.TopLeft(panelRt, Mathf.Round((sz.x - PANEL_W * k) * 0.5f), Mathf.Round((sz.y - PANEL_H * k) * 0.5f), PANEL_W, PANEL_H);
            panelRt.localScale = new Vector3(k, k, 1f);
            if (weatherOpen) PositionWeatherPanel();
        }

        // =====================================================================
        // 设置面板（1280×720 设计稿，整体缩放居中）
        // =====================================================================
        UiBox MakeButton(Transform parent, string name, float x, float y, float w, float h, string text, Action onClick, out Text label, float fontSize = 21f)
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
            return box;
        }

        Text MakeLabel(Transform parent, string name, float x, float y, float w, float h, string text, FontHandle font, int fs, Color col, TextAnchor anchor, bool wrap = false, float lineSpacing = 1f)
        {
            var t = UiKit.Label(parent, name, text, font, fs, col, x, y, w, h, anchor, wrap);
            if (wrap) { t.lineSpacing = lineSpacing; t.verticalOverflow = VerticalWrapMode.Overflow; }
            return t;
        }

        void ColorBlock(Transform parent, string name, float x, float y, float w, float h, Color c)
        {
            var rt = UiKit.NewRect(name, parent); UiKit.TopLeft(rt, x, y, w, h);
            var img = rt.gameObject.AddComponent<ColorRectImage>(); img.color = c;
        }

        void BuildModal()
        {
            modalRt = UiKit.NewRect("弹窗层", uiRoot); UiKit.Full(modalRt);
            var cg = modalRt.gameObject.AddComponent<CanvasGroup>(); cg.alpha = 0f;
            ColorBlock(modalRt, "压暗", 0, 0, 0, 0, new Color(0.10f, 0.08f, 0.13f, 0.55f));
            var dimRt = (RectTransform)modalRt.Find("压暗"); UiKit.Full(dimRt);

            panelRt = UiKit.NewRect("设置面板", modalRt); UiKit.TopLeft(panelRt, 0, 0, PANEL_W, PANEL_H);
            var pbox = panelRt.gameObject.AddComponent<UiBox>();
            pbox.bg = Us.Hex("FAF1E2"); pbox.borderColor = C_INK_UI; pbox.bwL = pbox.bwT = pbox.bwR = pbox.bwB = 3f;

            MakeLabel(panelRt, "标题", 64, 34, 300, 50, "设置", Fonts.Bold, 38, C_INK_UI, TextAnchor.MiddleCenter);
            MakeLabel(panelRt, "保存提示", 840, 52, 250, 28, "更改即时生效 · 自动保存", Fonts.Regular, 14, C_GRAY, TextAnchor.MiddleRight);
            MakeLabel(panelRt, "关闭提示", 1110, 50, 106, 30, "Esc 关闭", Fonts.Regular, 15, C_GRAY, TextAnchor.MiddleRight);
            ColorBlock(panelRt, "分隔线", 64, 100, 1152, 3, Us.Hex("E6D6C2"));
            var sectionCol = C_ROSE_UI; var labCol = C_LABEL;
            MakeLabel(panelRt, "显示节标", 64, 126, 200, 24, "显示", Fonts.Bold, 16, sectionCol, TextAnchor.MiddleLeft);
            MakeLabel(panelRt, "全屏标签", 64, 158, 220, 44, "全屏显示", Fonts.Regular, 21, labCol, TextAnchor.MiddleLeft);
            fsBtn = null; MakeButton(panelRt, "全屏按钮", 300, 158, 296, 44, "全屏：开", OnFullscreenToggled, out fsLabel);
            MakeLabel(panelRt, "分辨率标签", 64, 216, 220, 44, "窗口分辨率", Fonts.Regular, 21, labCol, TextAnchor.MiddleLeft);
            // 下拉：分辨率选择
            var ddRt = UiKit.NewRect("分辨率选择", panelRt); UiKit.TopLeft(ddRt, 300, 216, 296, 44);
            var ddBoxRt = UiKit.NewRect("底", ddRt); UiKit.Full(ddBoxRt);
            resBox = ddBoxRt.gameObject.AddComponent<UiBox>();
            resBox.bg = Us.Hex("FAF1E2"); resBox.borderColor = C_INK_UI; resBox.bwL = resBox.bwT = resBox.bwR = resBox.bwB = 3f; resBox.shadowColor = new Color(0.149f, 0.137f, 0.176f, 0.28f); resBox.shadowOffset = new Vector2(2, 4); resBox.shadowSize = 1f;
            resLabel = UiKit.Label(ddRt, "文字", "1280 × 720", Fonts.Bold, 21, C_INK_UI, 16, 0, 230, 44, TextAnchor.MiddleLeft);
            resArrow = UiKit.Label(ddRt, "箭头", "▾", Fonts.Bold, 20, C_INK_UI, 252, 0, 30, 44, TextAnchor.MiddleCenter);
            resDd = ddRt.gameObject.AddComponent<UiDropdown>();
            resDd.items = new[] { "1280 × 720", "1600 × 900", "1920 × 1080", "2560 × 1440" };
            resDd.Bind(resBox, resLabel, resArrow); resDd.onChanged = OnResolutionSelected;
            noteText = MakeLabel(panelRt, "说明", 64, 270, 532, 23, "当前全屏 · 按屏幕分辨率显示", Fonts.Regular, 14, C_GRAY, TextAnchor.MiddleCenter);
            ColorBlock(panelRt, "分隔线2", 64, 308, 532, 2, Us.Hex("EDE0CD"));
            MakeLabel(panelRt, "界面节标", 64, 324, 200, 24, "界面", Fonts.Bold, 16, sectionCol, TextAnchor.MiddleLeft);
            MakeLabel(panelRt, "提示标签", 64, 354, 220, 44, "操作提示条", Fonts.Regular, 21, labCol, TextAnchor.MiddleLeft);
            MakeButton(panelRt, "提示按钮", 300, 354, 296, 44, "提示条：开", OnHintToggled, out hintBtnLabel);
            ColorBlock(panelRt, "分隔线3", 64, 420, 532, 2, Us.Hex("EDE0CD"));
            MakeLabel(panelRt, "游戏节标", 64, 436, 200, 24, "游戏", Fonts.Bold, 16, sectionCol, TextAnchor.MiddleLeft);
            MakeButton(panelRt, "退出按钮", 300, 466, 296, 42, "退出游戏", OnExitPressed, out exitLabel);
            MakeLabel(panelRt, "初始化标签", 64, 520, 220, 42, "进度缓存", Fonts.Regular, 21, labCol, TextAnchor.MiddleLeft);
            MakeButton(panelRt, "初始化按钮", 300, 520, 296, 42, "初始化游戏", OnInitPressed, out initLabel);
            cacheNote = MakeLabel(panelRt, "缓存说明", 64, 576, 532, 49, "", Fonts.Regular, 13, C_GRAY, TextAnchor.MiddleCenter, true, 1.1f);
            MakeButton(panelRt, "返回按钮", 64, 648, 168, 44, "返回", CloseSettings, out _);
            ColorBlock(panelRt, "竖线", 620, 126, 2, 520, Us.Hex("EDE0CD"));
            MakeLabel(panelRt, "声音节标", 656, 126, 200, 24, "声音", Fonts.Bold, 16, sectionCol, TextAnchor.MiddleLeft);
            MakeLabel(panelRt, "声音副标", 656, 156, 560, 24, "五路独立音量 · 0~100% 连续可调", Fonts.Regular, 14, C_GRAY, TextAnchor.MiddleLeft);
            string[] slNames = { "音乐", "环境", "音效", "电视底噪", "界面" };
            float[] slDefault = { 0.6f, 0.8f, 1f, 0.7f, 0.8f };
            var sliders = new UiSlider[5]; var labels = new Text[5];
            for (int i = 0; i < 5; i++)
            {
                float y = 200 + i * 52;
                MakeLabel(panelRt, slNames[i] + "标签", 656, y, 96, 38, slNames[i], Fonts.Regular, 20, labCol, TextAnchor.MiddleLeft);
                sliders[i] = BuildSlider(panelRt, slNames[i] + "滑条", 760, y, 380, 38, slDefault[i], i);
                labels[i] = MakeLabel(panelRt, slNames[i] + "数值", 1150, y, 66, 38, SoundManager.vol_text(slDefault[i]), Fonts.Bold, 19, C_INK_UI, TextAnchor.MiddleRight);
            }
            musicSlider = sliders[0]; ambSlider = sliders[1]; sfxSlider = sliders[2]; tvSlider = sliders[3]; uiSlider = sliders[4];
            musicValue = labels[0]; ambValue = labels[1]; sfxValue = labels[2]; tvValue = labels[3]; uiValue = labels[4];
            MakeLabel(panelRt, "声音备注", 656, 478, 560, 56, "音乐 / 环境是配乐与场景底噪；音效管脚步、电视节目音与桌面小物；电视底噪只管雪花声，界面只管按钮与菜单提示音。", Fonts.Regular, 13, C_GRAY, TextAnchor.MiddleCenter, true, 1.1f);
            modalRt.gameObject.SetActive(false);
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

        // =====================================================================
        // 设置逻辑
        // =====================================================================
        void SetupDisplayPrefs()
        {
            GameSettings.loaded = false; GameSettings.Load();
            hintEnabled = GameSettings.hint_enabled;
            SyncAudioFromSettings();
            RefreshButtons();
            if (!Application.isEditor) GameSettings.ApplyDisplay();
        }
        void SyncAudioFromSettings()
        {
            if (snd == null) return;
            snd.music_vol = GameSettings.music_vol; snd.amb_vol = GameSettings.amb_vol; snd.sfx_vol = GameSettings.sfx_vol; snd.tv_vol = GameSettings.tv_vol; snd.ui_vol = GameSettings.ui_vol;
            if (musicSlider != null)
            {
                musicSlider.SetValue(GameSettings.music_vol, false); ambSlider.SetValue(GameSettings.amb_vol, false); sfxSlider.SetValue(GameSettings.sfx_vol, false);
                tvSlider.SetValue(GameSettings.tv_vol, false); uiSlider.SetValue(GameSettings.ui_vol, false);
                musicValue.text = SoundManager.vol_text(GameSettings.music_vol); ambValue.text = SoundManager.vol_text(GameSettings.amb_vol);
                sfxValue.text = SoundManager.vol_text(GameSettings.sfx_vol); tvValue.text = SoundManager.vol_text(GameSettings.tv_vol); uiValue.text = SoundManager.vol_text(GameSettings.ui_vol);
            }
        }
        int ResIndex()
        {
            for (int i = 0; i < RESOLUTIONS.Length; i++) if (RESOLUTIONS[i].x == GameSettings.window_w && RESOLUTIONS[i].y == GameSettings.window_h) return i;
            return 0;
        }
        void RefreshButtons()
        {
            if (fsLabel == null) return;
            fsLabel.text = GameSettings.fullscreen ? "全屏：开" : "全屏：关";
            hintBtnLabel.text = GameSettings.hint_enabled ? "提示条：开" : "提示条：关";
            int idx = ResIndex();
            resDd.selected = idx; resLabel.text = resDd.items[idx];
            bool fs = GameSettings.fullscreen;
            resDd.interactable = !fs;
            resDd.SetOpen(false);
            var stDis = BoxStyle.ButtonDisabled();
            if (fs) { resBox.bg = stDis.bg; resBox.borderColor = stDis.border; resBox.shadowColor = new Color(0, 0, 0, 0); resLabel.color = stDis.font; resArrow.color = stDis.font; }
            noteText.text = fs ? "当前全屏 · 按屏幕分辨率显示" : "窗口模式下可选分辨率，立即生效";
            if (initDoneFlash) initLabel.text = "已初始化 ✓";
            else if (initArmed) initLabel.text = "再点一次确认初始化";
            else initLabel.text = "初始化游戏";
            cacheNote.text = "进度与内容缓存：" + ProgressCache.base_dir() + "\n初始化游戏会清空它们，让你从头重新体验全部内容";
            ApplyHint();
            if (hintRt != null) Relayout();
        }
        void OnFullscreenToggled()
        {
            GameSettings.fullscreen = !GameSettings.fullscreen;
            if (!Application.isEditor) GameSettings.ApplyDisplay();
            GameSettings.Save(); RefreshButtons(); snd.play_sfx("ui_toggle");
        }
        void OnHintToggled()
        {
            GameSettings.hint_enabled = !GameSettings.hint_enabled;
            hintEnabled = GameSettings.hint_enabled;
            GameSettings.Save(); RefreshButtons(); snd.play_sfx("ui_toggle");
        }
        void OnResolutionSelected(int i)
        {
            if (i < 0 || i >= RESOLUTIONS.Length) return;
            GameSettings.window_w = RESOLUTIONS[i].x; GameSettings.window_h = RESOLUTIONS[i].y;
            if (!GameSettings.fullscreen && !Application.isEditor) GameSettings.ApplyDisplay();
            GameSettings.Save(); RefreshButtons(); snd.play_sfx("ui_click");
        }
        void OnVolumeChanged(int kind, float v)
        {
            Text lbl = null; float val = v;
            switch (kind)
            {
                case 0: GameSettings.music_vol = val; snd.set_music_volume(val, true); lbl = musicValue; break;
                case 1: GameSettings.amb_vol = val; snd.set_amb_volume(val, true); lbl = ambValue; break;
                case 2: GameSettings.sfx_vol = val; snd.set_sfx_volume(val, true); lbl = sfxValue; break;
                case 3: GameSettings.tv_vol = val; snd.set_tv_volume(val, true); lbl = tvValue; break;
                case 4: GameSettings.ui_vol = val; snd.set_ui_volume(val, true); lbl = uiValue; break;
            }
            if (lbl != null) lbl.text = SoundManager.vol_text(val);
        }
        void OnInitPressed()
        {
            if (initDoneFlash) return;
            if (!initArmed) { initArmed = true; initTimer = 2.6f; snd.play_sfx("ui_click"); RefreshButtons(); return; }
            initArmed = false; initDoneFlash = true; initTimer = 1.6f;
            ProgressCache.reset_all();
            snd.play_sfx("ui_init");
            // 回到初始桌面：小物归位、抽屉关上、垃圾桶收起、窗帘收起、天气重新随机
            ResetInteractions();
            SetCurtainClosed(false, true, true);
            if (lamp3D != null) lamp3D.SetOn(false);
            RandomizeWeather(true);
            hintWait = HINT_FIRST; hintHold = 0f;
            RefreshButtons();
        }

        // =====================================================================
        // 窗外天气（每次开启随机） + 窗帘
        // =====================================================================
        void RandomizeWeather(bool sound = false)
        {
            if (weatherShow == null) return;
            var ids = WeatherIds();
            if (ids.Count == 0) return;
            ApplyWeather(ids[UnityEngine.Random.Range(0, ids.Count)], false, sound);
        }
        void ToggleCurtain() { SetCurtainClosed(!curtainClosed, false, true); }
        void SetCurtainClosed(bool closed, bool instant, bool save)
        {
            curtainClosed = closed; curtainTarget = closed ? 1f : 0f;
            if (instant)
            {
                curtainT = curtainTarget;
                ApplyCurtainVisual();
            }
            if (save) SaveDeskLayout();
            RefreshHitRects();
            if (!instant && snd != null) snd.play_sfx("ui_toggle");
        }

        // =====================================================================
        // 天气面板（旧版点击窗户选天气的 UI，已停用；保留代码不再创建）
        // =====================================================================
        void BuildWeatherPanel()
        {
            wxPanelRt = UiKit.NewRect("天气面板", uiRoot); wxPanelRt.anchorMin = wxPanelRt.anchorMax = new Vector2(0, 1); wxPanelRt.pivot = new Vector2(0, 1);
            var bg = wxPanelRt.gameObject.AddComponent<UiBox>();
            bg.bg = Us.Hex("FBF0DA"); bg.borderColor = Us.Hex("26232D"); bg.bwL = bg.bwT = bg.bwR = bg.bwB = 3f;
            bg.shadowColor = new Color(0.76f, 0.26f, 0.49f, 0.92f); bg.shadowOffset = new Vector2(5, 5); bg.shadowSize = 0f;
            var cg = wxPanelRt.gameObject.AddComponent<CanvasGroup>(); cg.alpha = 1f;
            float pad = 16f, y = 12f;
            MakeLabel(wxPanelRt, "标题", pad, y, 220, 28, "窗外天气", Fonts.Bold, 20, Us.Hex("26232D"), TextAnchor.MiddleLeft);
            // 关闭按钮
            var clRt = UiKit.NewRect("关闭", wxPanelRt); UiKit.TopLeft(clRt, 352 - pad - 30, y, 30, 28);
            var clBox = clRt.gameObject.AddComponent<UiBox>(); clBox.bg = C_CREAM_UI; clBox.borderColor = Us.Hex("26232D"); clBox.bwL = clBox.bwT = clBox.bwR = clBox.bwB = 2f;
            var clLabel = UiKit.Label(clRt, "文字", "×", Fonts.Bold, 18, Us.Hex("26232D"), 0, 0, 30, 28, TextAnchor.MiddleCenter);
            wxCloseBtn = clRt.gameObject.AddComponent<UiButton>(); wxCloseBtn.Bind(clBox, clLabel); wxCloseBtn.onClick = CloseWeatherPanel;
            y = 44f;
            MakeLabel(wxPanelRt, "副标", pad, y, 330, 18, "点一种天气立刻变天；窗外昼夜跟随现实时间", Fonts.Regular, 12, Us.Hex("7A6E7C"), TextAnchor.MiddleLeft);
            y += 24f;
            // 四季按钮
            var seasons = weatherShow != null ? weatherShow.SEASON_ORDER : new List<object>();
            float maxRow = 320f;
            foreach (var so in seasons)
            {
                var sd = (Dictionary<string, object>)so; string label = MiniJson.Str(sd, "label", "");
                var ids = (List<object>)sd["ids"];
                float x = pad;
                Color lc = (label == "春" || label == "夏") ? C_ROSE_UI : label == "秋" ? Us.Hex("B5652A") : Us.Hex("4B7EA6");
                MakeLabel(wxPanelRt, "季" + label, x, y, 26, 28, label, Fonts.Bold, 15, lc, TextAnchor.MiddleCenter);
                x += 32f;
                foreach (var oid in ids)
                {
                    string id = (string)oid; string nm = id;
                    if (weatherShow.WEATHERS.TryGetValue(id, out var mo)) nm = MiniJson.Str((Dictionary<string, object>)mo, "name", id);
                    float bw = Fonts.Regular.Width(nm, 13) + 18f;
                    var brt = UiKit.NewRect("天气_" + id, wxPanelRt); UiKit.TopLeft(brt, x, y, bw, 28);
                    var bb = brt.gameObject.AddComponent<UiBox>();
                    bb.bg = C_CREAM_UI; bb.borderColor = Us.Hex("26232D"); bb.bwL = bb.bwT = bb.bwR = bb.bwB = 2f;
                    var bl = UiKit.Label(brt, "文字", nm, Fonts.Regular, 13, Us.Hex("26232D"), 0, 0, bw, 28, TextAnchor.MiddleCenter);
                    var ub = brt.gameObject.AddComponent<UiButton>();
                    ub.Bind(bb, bl); string capId = id; ub.onClick = () => ApplyWeather(capId, true, true);
                    weatherBtns[id] = ub; weatherLabels[id] = bl;
                    x += bw + 6f;
                }
                if (x > maxRow) maxRow = x;
                y += 32f;
            }
            wxPanelW = Mathf.Max(352f, maxRow + pad + 4f);
            // 底部：此刻窗外 + 换一换
            y += 4f;
            wxNote = MakeLabel(wxPanelRt, "此刻", pad, y, wxPanelW - pad * 2 - 74, 30, "此刻窗外：", Fonts.Bold, 13, Us.Hex("26232D"), TextAnchor.MiddleLeft);
            float rw = Fonts.Regular.Width("换一换", 13) + 20f;
            var rr = UiKit.NewRect("换一换", wxPanelRt); UiKit.TopLeft(rr, wxPanelW - pad - rw, y, rw, 30);
            var rb = rr.gameObject.AddComponent<UiBox>(); rb.bg = Us.Hex("FFE08A"); rb.borderColor = Us.Hex("26232D"); rb.bwL = rb.bwT = rb.bwR = rb.bwB = 2f;
            var rl = UiKit.Label(rr, "文字", "换一换", Fonts.Regular, 13, Us.Hex("26232D"), 0, 0, rw, 30, TextAnchor.MiddleCenter);
            var randBtn = rr.gameObject.AddComponent<UiButton>(); randBtn.Bind(rb, rl); randBtn.onClick = OnWeatherRandom;
            wxRandBtn = randBtn;
            wxPanelH = y + 30f + 14f;
            UiKit.TopLeft(wxPanelRt, 0, 0, wxPanelW, wxPanelH);
            wxPanelRt.gameObject.SetActive(false);
        }
        List<string> WeatherIds()
        {
            var ids = new List<string>();
            foreach (var so in weatherShow.SEASON_ORDER)
                foreach (var oid in (List<object>)((Dictionary<string, object>)so)["ids"]) ids.Add((string)oid);
            return ids;
        }
        void OnWeatherRandom()
        {
            var ids = WeatherIds(); ids.Remove(weatherId);
            if (ids.Count == 0) return;
            ApplyWeather(ids[UnityEngine.Random.Range(0, ids.Count)], true, true);
        }
        void ApplyWeather(string id, bool save = true, bool sound = true)
        {
            if (weatherShow == null || !weatherShow.WEATHERS.ContainsKey(id)) return;
            weatherShow.set_weather(id);
            var meta = weatherShow.current_meta();
            weatherId = weatherShow.weather_id;
            wlCol = Us.Hex(MiniJson.Str(meta, "lcol", "#FFE3B0"));
            wlEnergy = MiniJson.Num(meta, "lenergy", 0.44f);
            RefreshWeatherNote(); SyncWeatherButtons(); RefreshHitRects();
            if (sound) snd.play_sfx("ui_toggle");
            if (save) SaveDeskLayout();
        }
        string WeatherSeasonLabel(int season)
        {
            var names = new List<string>();
            foreach (var so in weatherShow.SEASON_ORDER) names.Add(MiniJson.Str((Dictionary<string, object>)so, "label", ""));
            if (names.Count == 0) names = new List<string> { "春", "夏", "秋", "冬" };
            return names[Mathf.Clamp(season, 0, names.Count - 1)];
        }
        string WeatherNoteText()
        {
            var meta = weatherShow.current_meta();
            string sname = WeatherSeasonLabel((int)MiniJson.Num(meta, "season", 0));
            string wname = MiniJson.Str(meta, "name", weatherId);
            var rtm = weatherShow.real_time_meta();
            string phase = rtm != null ? MiniJson.Str(rtm, "phase", "") : "", clk = rtm != null ? MiniJson.Str(rtm, "clock", "") : "";
            if (phase != "" && clk != "") return "此刻窗外：" + phase + " " + clk + " · " + sname + " · " + wname;
            return "此刻窗外：" + sname + " · " + wname;
        }
        void RefreshWeatherNote()
        {
            if (wxNote == null) return;
            string nt = WeatherNoteText();
            if (wxNote.text != nt) wxNote.text = nt;
        }
        void SyncWeatherButtons()
        {
            foreach (var kv in weatherBtns)
            {
                var btn = kv.Value; var lbl = weatherLabels[kv.Key];
                bool sel = kv.Key == weatherId;
                btn.normal.bg = sel ? C_ROSE_UI : C_CREAM_UI; btn.normal.font = sel ? C_CREAM_UI : Us.Hex("26232D");
                btn.hover.bg = sel ? C_ROSE_UI : Us.Hex("F7DCE6"); btn.hover.font = sel ? C_CREAM_UI : Us.Hex("26232D");
                btn.pressed.bg = C_ROSE_UI; btn.pressed.font = C_CREAM_UI;
                btn.Refresh();
            }
        }
        void PositionWeatherPanel()
        {
            if (wxPanelRt == null || cam == null) return;
            Vector3 vp = cam.WorldToViewportPoint(new Vector3(-1.50f, 0.70f, 1.45f));
            Vector2 a = new Vector2(vp.x * canvasSize.x + 14f, (1f - vp.y) * canvasSize.y + 10f);
            a.x = Mathf.Clamp(a.x, 12f, Mathf.Max(12f, canvasSize.x - wxPanelW - 12f));
            a.y = Mathf.Clamp(a.y, 12f, Mathf.Max(12f, canvasSize.y - wxPanelH - 12f));
            wxPanelRt.anchoredPosition = new Vector2(Mathf.Round(a.x), -Mathf.Round(a.y));
            wxPanelRt.sizeDelta = new Vector2(wxPanelW, wxPanelH);
        }
        void OpenWeatherPanel()
        {
            if (wxPanelRt == null || weatherOpen) return;
            ClearHover();
            weatherOpen = true; SyncWeatherButtons(); PositionWeatherPanel();
            wxPanelRt.gameObject.SetActive(true);
            StartCoroutine(FadeWx(wxPanelRt.GetComponent<CanvasGroup>(), 0f, 1f, 0.14f));
            snd.play_sfx("ui_open");
        }
        IEnumerator FadeWx(CanvasGroup cg, float a, float b, float dur)
        {
            float t = 0f; while (t < 1f) { t = Mathf.Min(1f, t + Time.deltaTime / dur); if (cg != null) cg.alpha = Mathf.Lerp(a, b, t); yield return null; }
            if (cg != null) cg.alpha = b;
        }
        void CloseWeatherPanel()
        {
            if (!weatherOpen) return;
            weatherOpen = false;
            if (wxPanelRt != null) wxPanelRt.gameObject.SetActive(false);
            snd.play_sfx("ui_close");
        }
        void ToggleWeatherPanel() { if (weatherOpen) CloseWeatherPanel(); else OpenWeatherPanel(); }
    }
}