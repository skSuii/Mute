using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Mute
{
    /// <summary>StyleBoxFlat 的 Unity 版本：背景色 + 四边描边 + 硬投影（全部程序绘制）。</summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public class UiBox : PainterGraphic
    {
        public Color bg = new Color(0, 0, 0, 0);
        public Color borderColor = new Color(0, 0, 0, 0);
        public float bwL, bwT, bwR, bwB;
        public Color shadowColor = new Color(0, 0, 0, 0);
        public float shadowSize;
        public Vector2 shadowOffset;
        public float marginL, marginT, marginR, marginB;
        public float drawAlpha = 1f;

        protected override void Draw(GdCanvas c)
        {
            float w = c.size.x, h = c.size.y;
            if (w <= 0 || h <= 0) return;
            float a0 = c.alpha; c.alpha = a0 * drawAlpha;
            if (shadowColor.a > 0.001f)
                c.Rect(shadowOffset.x - shadowSize, shadowOffset.y - shadowSize, w + shadowSize * 2f, h + shadowSize * 2f, shadowColor);
            if (bg.a > 0.001f) c.Rect(0, 0, w, h, bg);
            if (borderColor.a > 0.001f)
            {
                if (bwL > 0) c.Rect(0, 0, Mathf.Min(bwL, w), h, borderColor);
                if (bwR > 0) c.Rect(w - Mathf.Min(bwR, w), 0, Mathf.Min(bwR, w), h, borderColor);
                if (bwT > 0) c.Rect(0, 0, w, Mathf.Min(bwT, h), borderColor);
                if (bwB > 0) c.Rect(0, h - Mathf.Min(bwB, h), w, Mathf.Min(bwB, h), borderColor);
            }
            c.alpha = a0;
        }

        public void Touch() { SetVerticesDirty(); }
    }

    [Serializable]
    public struct BoxStyle
    {
        public Color bg, border, shadow, font;
        public float bw;
        public Vector2 shadowOff;
        public float shadowSize;

        public static BoxStyle ButtonNormal() => new BoxStyle
        {
            bg = Us.Hex("FAF1E2"), border = Us.Hex("26232D"), shadow = new Color(0.149f, 0.137f, 0.176f, 0.28f), font = Us.Hex("26232D"),
            bw = 3, shadowOff = new Vector2(3, 5), shadowSize = 1
        };
        public static BoxStyle ButtonHover() => new BoxStyle
        {
            bg = Us.Hex("26232D"), border = Us.Hex("26232D"), shadow = new Color(0.949f, 0.663f, 0.769f, 0.95f), font = Us.Hex("FDF6E8"),
            bw = 3, shadowOff = new Vector2(4, 6), shadowSize = 1
        };
        public static BoxStyle ButtonPressed() => new BoxStyle
        {
            bg = Us.Hex("3A3547"), border = Us.Hex("26232D"), shadow = new Color(0.761f, 0.259f, 0.494f, 0.9f), font = Us.Hex("FDF6E8"),
            bw = 3, shadowOff = new Vector2(1, 2), shadowSize = 1
        };
        public static BoxStyle ButtonDisabled() => new BoxStyle
        {
            bg = Us.Hex("EFE6D8"), border = Us.Hex("9A8C98"), shadow = new Color(0, 0, 0, 0), font = Us.Hex("9A8C98"),
            bw = 3, shadowOff = Vector2.zero, shadowSize = 0
        };
    }

    public static class UiKit
    {
        public static RectTransform NewRect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }

        /// <summary>撑满父级的全屏矩形。</summary>
        public static RectTransform Full(RectTransform rt)
        {
            rt.anchorMin = Vector2.zero; rt.anchorMax = Vector2.one; rt.pivot = new Vector2(0.5f, 0.5f);
            rt.offsetMin = Vector2.zero; rt.offsetMax = Vector2.zero;
            return rt;
        }
        /// <summary>纯点的锚点（左上），用 anchoredPosition 排布；返回自身，后续用 SetSize + SetPos。</summary>
        public static RectTransform TopLeft(RectTransform rt, float x, float y, float w, float h)
        {
            rt.anchorMin = rt.anchorMax = new Vector2(0, 1); rt.pivot = new Vector2(0, 1);
            rt.anchoredPosition = new Vector2(x, -y); rt.sizeDelta = new Vector2(w, h);
            return rt;
        }
        /// <summary>Godot Control 的 anchor_* + offset_* 语义（相对父级，画布坐标原点左上角）。</summary>
        public static RectTransform Layout(RectTransform rt, float al, float at, float ar, float ab, float ol, float ot, float orr, float ob)
        {
            rt.anchorMin = new Vector2(al, 1f - ab);
            rt.anchorMax = new Vector2(ar, 1f - at);
            rt.pivot = new Vector2(0f, 1f);
            rt.offsetMin = new Vector2(ol, -ob);
            rt.offsetMax = new Vector2(orr, -ot);
            return rt;
        }
        public static RectTransform Layout(RectTransform rt, float x, float y, float w, float h) => TopLeft(rt, x, y, w, h);

        public static Canvas CreateCanvas(string name, Transform parent, out RectTransform root)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var c = go.AddComponent<Canvas>();
            c.renderMode = RenderMode.ScreenSpaceOverlay;
            c.sortingOrder = 0;
            var cs = go.AddComponent<CanvasScaler>();
            cs.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            cs.referenceResolution = new Vector2(1280, 720);
            cs.screenMatchMode = CanvasScaler.ScreenMatchMode.Expand;
            root = (RectTransform)go.transform;
            return c;
        }

        public static Text Label(Transform parent, string name, string text, FontHandle font, int size, Color color, TextAnchor anchor, float al, float at, float ar, float ab, float ol, float ot, float orr, float ob, bool wrap = false)
        {
            var rt = NewRect(name, parent);
            Layout(rt, al, at, ar, ab, ol, ot, orr, ob);
            var t = rt.gameObject.AddComponent<Text>();
            t.font = font.font; t.fontStyle = font.bold ? FontStyle.Bold : FontStyle.Normal;
            t.fontSize = size; t.color = color; t.alignment = anchor; t.text = text;
            t.raycastTarget = false; t.supportRichText = false;
            t.horizontalOverflow = wrap ? HorizontalWrapMode.Wrap : HorizontalWrapMode.Overflow;
            t.verticalOverflow = VerticalWrapMode.Overflow;
            return t;
        }
        public static Text Label(Transform parent, string name, string text, FontHandle font, int size, Color color, float x, float y, float w, float h, TextAnchor anchor = TextAnchor.MiddleLeft, bool wrap = false)
        {
            var rt = NewRect(name, parent);
            TopLeft(rt, x, y, w, h);
            var t = rt.gameObject.AddComponent<Text>();
            t.font = font.font; t.fontStyle = font.bold ? FontStyle.Bold : FontStyle.Normal;
            t.fontSize = size; t.color = color; t.alignment = anchor; t.text = text;
            t.raycastTarget = false; t.supportRichText = false;
            t.horizontalOverflow = wrap ? HorizontalWrapMode.Wrap : HorizontalWrapMode.Overflow;
            t.verticalOverflow = VerticalWrapMode.Overflow;
            return t;
        }

        public static ColorRectImage NewColorRect(Transform parent, string name, Color c, float al, float at, float ar, float ab, float ol, float ot, float orr, float ob)
        {
            var rt = NewRect(name, parent);
            Layout(rt, al, at, ar, ab, ol, ot, orr, ob);
            var img = rt.gameObject.AddComponent<ColorRectImage>();
            img.color = c;
            return img;
        }
    }

    /// <summary>普通纯色块（UGUI Image 的轻封装，供暗角/遮罩/分隔线等使用）。</summary>
    public class ColorRectImage : Image
    {
        protected override void Awake() { base.Awake(); raycastTarget = false; }
    }

    /// <summary>自定义按钮：轮询鼠标命中并切换 normal/hover/pressed 三态样式。</summary>
    public class UiButton : MonoBehaviour
    {
        public BoxStyle normal = BoxStyle.ButtonNormal();
        public BoxStyle hover = BoxStyle.ButtonHover();
        public BoxStyle pressed = BoxStyle.ButtonPressed();
        public BoxStyle disabled = BoxStyle.ButtonDisabled();
        public bool interactable = true;
        public Action onClick;
        public bool isHover, isDown;
        public VecIconGraphic icon; // 可选：矢量图标随按钮三态变色
        RectTransform rt; UiBox box; Text label;
        bool visualDirty = true;
        int appliedState = -1;

        public void Bind(UiBox b, Text l) { box = b; label = l; }
        public RectTransform Rect => rt != null ? rt : (rt = (RectTransform)transform);
        public void SetInteractable(bool v) { if (interactable != v) { interactable = v; visualDirty = true; } }

        void Update()
        {
            Vector2 mp = Input.mousePosition;
            bool over = interactable && RectTransformUtility.RectangleContainsScreenPoint(Rect, mp, null);
            if (isHover != over) { isHover = over; visualDirty = true; }
            if (over && Input.GetMouseButtonDown(0)) { isDown = true; visualDirty = true; }
            if (isDown)
            {
                if (Input.GetMouseButtonUp(0))
                {
                    isDown = false; visualDirty = true;
                    if (over && interactable && onClick != null) onClick();
                }
            }
            int state = !interactable ? 3 : (isDown && over ? 2 : (over ? 1 : 0));
            if (visualDirty || state != appliedState) Apply(state);
        }

        void Apply(int state)
        {
            appliedState = state; visualDirty = false;
            BoxStyle s = state == 3 ? disabled : state == 2 ? pressed : state == 1 ? hover : normal;
            if (box != null)
            {
                box.bg = s.bg; box.borderColor = s.border; box.bwL = box.bwT = box.bwR = box.bwB = s.bw;
                box.shadowColor = s.shadow; box.shadowOffset = s.shadowOff; box.shadowSize = s.shadowSize;
                box.SetVerticesDirty();
                // 按下时文字右/下微移 1px（Godot Button 的按下位移）
                box.rectTransform.anchoredPosition = defaultPos + (state == 2 ? new Vector2(1f, -1f) : Vector2.zero);
            }
            if (label != null) label.color = s.font;
            if (icon != null) { icon.ink = s.font; icon.paper = s.bg; icon.SetVerticesDirty(); }
        }
        Vector2 defaultPos;
        void Start() { if (box != null) defaultPos = box.rectTransform.anchoredPosition; }

        public void Refresh() { visualDirty = true; }
    }

    /// <summary>滑条：底槽 + 已填色块 + 拖动钮（22x30 图）。</summary>
    public class UiSlider : MonoBehaviour
    {
        public float value = 0.6f;
        public float step = 0.01f;
        public Action<float> onChanged;
        public bool hovered;
        bool dragging;
        UiBox track, fill;
        Image knob;
        static Sprite knobSprite, knobSpriteHl;
        int lastShown = -1;

        public void Build(UiBox trackBox, UiBox fillBox, Image knobImg) { track = trackBox; fill = fillBox; knob = knobImg; }
        public RectTransform Rect => (RectTransform)transform;

        void Update()
        {
            Vector2 mp = Input.mousePosition;
            bool over = RectTransformUtility.RectangleContainsScreenPoint(Rect, mp, null);
            if (over != hovered) { hovered = over; lastShown = -1; }
            if (over && Input.GetMouseButtonDown(0)) dragging = true;
            if (!Input.GetMouseButton(0)) dragging = false;
            if (dragging)
            {
                RectTransformUtility.ScreenPointToLocalPointInRectangle(Rect, mp, null, out Vector2 lp);
                float w = Rect.rect.width;
                float knobW = 22f;
                float t = Mathf.Clamp01((lp.x - knobW * 0.5f) / (w - knobW));
                SetValue(t, true);
            }
            RefreshVisual();
        }

        public void SetValue(float v, bool notify)
        {
            v = Mathf.Clamp01(v);
            if (step > 0f) v = Mathf.Round(v / step) * step;
            if (Mathf.Abs(v - value) < 1e-5f && !notify) { value = v; return; }
            value = v;
            if (notify) onChanged?.Invoke(value);
        }

        public void RefreshVisual()
        {
            if (track == null) return;
            float w = Rect.rect.width, h = Rect.rect.height;
            float knobW = 22f;
            float usable = w - knobW;
            float cx = knobW * 0.5f + usable * value;
            // 底槽：中间 12 高，左右铺满整行
            track.rectTransform.offsetMin = new Vector2(0, -(h - 12f) * 0.5f - 12f + 0f); // 占位，下面直接设 anchored 位置
            UiKit.TopLeft(track.rectTransform, 2f, (h - 12f) * 0.5f, w - 4f, 12f);
            track.bwL = track.bwT = track.bwR = track.bwB = 2f;
            track.bg = Us.Hex("EADBC6"); track.borderColor = Us.Hex("26232D"); track.shadowColor = new Color(0, 0, 0, 0);
            track.SetVerticesDirty();
            // 填充：从左边到钮中心
            float fillW = Mathf.Max(4f, cx - 2f);
            UiKit.TopLeft(fill.rectTransform, 2f, (h - 12f) * 0.5f, fillW, 12f);
            fill.bwL = fill.bwT = fill.bwR = fill.bwB = 2f;
            fill.bg = hovered || dragging ? Us.Hex("E0959E") : Us.Hex("C2427E");
            fill.borderColor = Us.Hex("26232D");
            fill.SetVerticesDirty();
            // 钮
            if (knob != null)
            {
                if (knobSprite == null)
                {
                    var t1 = Resources.Load<Texture2D>("Art/Launch/slider_grabber");
                    var t2 = Resources.Load<Texture2D>("Art/Launch/slider_grabber_hl");
                    if (t1 != null) knobSprite = Sprite.Create(t1, new Rect(0, 0, t1.width, t1.height), new Vector2(0.5f, 0.5f));
                    if (t2 != null) knobSpriteHl = Sprite.Create(t2, new Rect(0, 0, t2.width, t2.height), new Vector2(0.5f, 0.5f));
                }
                knob.sprite = (hovered || dragging) && knobSpriteHl != null ? knobSpriteHl : knobSprite;
                UiKit.TopLeft((RectTransform)knob.transform, cx - knobW * 0.5f, (h - 30f) * 0.5f, 22f, 30f);
            }
        }
    }

    /// <summary>下拉选择（分辨率选择）：点击展开 4 个选项的小面板。</summary>
    public class UiDropdown : MonoBehaviour
    {
        public string[] items = new string[0];
        public int selected;
        public Action<int> onChanged;
        public bool open;
        public bool interactable = true;
        UiBox mainBox; Text mainLabel; Text arrow;
        UiBox popupBox; RectTransform popupRt;
        readonly List<Text> rowTexts = new List<Text>();
        int hoverRow = -1;
        int rowH = 36;

        public void Bind(UiBox box, Text label, Text arrowText) { mainBox = box; mainLabel = label; arrow = arrowText; }
        public RectTransform Rect => (RectTransform)transform;

        void Update()
        {
            if (!interactable) { if (open) SetOpen(false); return; }
            Vector2 mp = Input.mousePosition;
            bool overMain = RectTransformUtility.RectangleContainsScreenPoint(Rect, mp, null);
            bool mainHover = overMain && !open;
            mainBox.bg = open || mainHover ? Us.Hex("26232D") : Us.Hex("FAF1E2");
            mainBox.borderColor = Us.Hex("26232D");
            mainBox.shadowColor = open || mainHover ? new Color(0.949f, 0.663f, 0.769f, 0.95f) : new Color(0.149f, 0.137f, 0.176f, 0.28f);
            mainBox.shadowOffset = open || mainHover ? new Vector2(3, 5) : new Vector2(2, 4);
            mainBox.shadowSize = 1f; mainBox.bwL = mainBox.bwT = mainBox.bwR = mainBox.bwB = 3f;
            mainBox.SetVerticesDirty();
            Color mainCol = open || mainHover ? Us.Hex("FDF6E8") : Us.Hex("26232D");
            if (mainLabel != null) mainLabel.color = mainCol;
            if (arrow != null) arrow.color = mainCol;

            if (overMain && Input.GetMouseButtonDown(0)) { SetOpen(!open); return; }
            if (!open || popupRt == null) return;
            bool overPopup = RectTransformUtility.RectangleContainsScreenPoint(popupRt, mp, null);
            int hr = -1;
            if (overPopup)
            {
                RectTransformUtility.ScreenPointToLocalPointInRectangle(popupRt, mp, null, out Vector2 lp);
                hr = Mathf.FloorToInt((-lp.y - 4f) / rowH);
                if (hr < 0 || hr >= items.Length) hr = -1;
            }
            if (hr != hoverRow) { hoverRow = hr; RefreshRows(); }
            if (Input.GetMouseButtonDown(0))
            {
                if (overPopup && hoverRow >= 0)
                {
                    selected = hoverRow;
                    if (mainLabel != null) mainLabel.text = items[selected];
                    SetOpen(false);
                    onChanged?.Invoke(selected);
                }
                else if (!overMain) SetOpen(false);
            }
        }

        public void SetOpen(bool v)
        {
            open = v;
            if (open) EnsurePopup();
            if (popupRt != null) popupRt.gameObject.SetActive(open);
            if (open) { hoverRow = -1; RefreshRows(); }
        }

        void EnsurePopup()
        {
            if (popupRt != null) return;
            popupRt = UiKit.NewRect("下拉列表", transform);
            float w = Rect.rect.width;
            UiKit.TopLeft(popupRt, 0, Rect.rect.height + 2f, w, items.Length * rowH + 8f);
            popupBox = popupRt.gameObject.AddComponent<UiBox>();
            popupBox.bg = Us.Hex("FAF1E2"); popupBox.borderColor = Us.Hex("26232D");
            popupBox.bwL = popupBox.bwT = popupBox.bwR = popupBox.bwB = 3f;
            popupBox.shadowColor = new Color(0.149f, 0.137f, 0.176f, 0.28f); popupBox.shadowOffset = new Vector2(3, 5); popupBox.shadowSize = 1f;
            foreach (string it in items)
            {
                var t = UiKit.Label(popupRt, "项", it, Fonts.Bold, 20, Us.Hex("26232D"), 14, 4, w - 20, rowH, TextAnchor.MiddleLeft);
                rowTexts.Add(t);
            }
        }

        void RefreshRows()
        {
            for (int i = 0; i < rowTexts.Count; i++)
            {
                UiKit.TopLeft((RectTransform)rowTexts[i].transform, 14, 4 + i * rowH + 6, Rect.rect.width - 28, rowH - 8);
                bool sel = i == selected;
                rowTexts[i].color = i == hoverRow ? Us.Hex("FDF6E8") : (sel ? Us.Hex("C2427E") : Us.Hex("26232D"));
                rowTexts[i].font = Fonts.Bold.font;
            }
            if (popupBox != null) popupBox.SetVerticesDirty();
        }
    }
}