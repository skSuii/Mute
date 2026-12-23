using System;
using System.Collections.Generic;
using UnityEngine;

namespace Mute
{
    /// <summary>极简补间系统：等价于 Godot Tween 的 tween_property / tween_interval / parallel / callback 用法。</summary>
    public class TweenLite
    {
        public static float Linear(float x) => x;
        public static float SineInOut(float x) => -(Mathf.Cos(Mathf.PI * x) - 1f) * 0.5f;
        public static float SineOut(float x) => Mathf.Sin(Mathf.Clamp01(x) * Mathf.PI * 0.5f);
        public static float OutQuad(float x) => 1f - (1f - x) * (1f - x);
        public static float InQuad(float x) => x * x;
        public static float InCubic(float x) => x * x * x;
        public static float OutCubic(float x) => 1f - Mathf.Pow(1f - x, 3f);
        public static float InOutCubic(float x) => x < 0.5f ? 4f * x * x * x : 1f - Mathf.Pow(-2f * x + 2f, 3f) / 2f;
        public static float OutBack(float x) { x = Mathf.Clamp01(x); const float c1 = 1.70158f, c3 = c1 + 1f; return 1f + c3 * Mathf.Pow(x - 1f, 3f) + c1 * Mathf.Pow(x - 1f, 2f); }
        public static float InBack(float x) { x = Mathf.Clamp01(x); const float c1 = 1.70158f, c3 = c1 + 1f; return c3 * x * x * x - c1 * x * x; }
        public static float OutBounce(float x)
        {
            x = Mathf.Clamp01(x); const float n1 = 7.5625f, d1 = 2.75f;
            if (x < 1f / d1) return n1 * x * x;
            if (x < 2f / d1) { x -= 1.5f / d1; return n1 * x * x + 0.75f; }
            if (x < 2.5f / d1) { x -= 2.25f / d1; return n1 * x * x + 0.9375f; }
            x -= 2.625f / d1; return n1 * x * x + 0.984375f;
        }
        public static float OutElastic(float x)
        {
            x = Mathf.Clamp01(x); if (x <= 0f) return 0f; if (x >= 1f) return 1f;
            return Mathf.Pow(2f, -10f * x) * Mathf.Sin((x * 10f - 0.75f) * (2f * Mathf.PI / 3f)) + 1f;
        }

        public const int Pos = 0, Rot = 1, Scale = 2, AncorPos = 3, AncorScale = 4;
        public class Tw
        {
            public bool isCallback; public Action cb;
            public Transform tr; public int ch; public Vector3 a, b;
            public float delay, dur, t; public Func<float, float> ease; public Action onDone; public bool done;
        }
        readonly List<Tw> list = new List<Tw>();
        public int Count => list.Count;

        /// <summary>添加一条属性轨道。从 from 到 to 在 delay 之后用 dur 秒走完（from/to 都是“属性当前基准值”，与 Godot 的 tween_property 一致取当前值）。</summary>
        public Tw Add(Transform tr, int ch, Vector3 to, float delay, float dur, Func<float, float> ease = null, Action onDone = null)
        {
            Vector3 from = Get(tr, ch);
            // 顺序链：若同通道已有未完成的轨道，则本段从上一段的终点出发（等价 Godot 对同一属性的连续 tween_property）
            for (int i = list.Count - 1; i >= 0; i--) { var e = list[i]; if (!e.isCallback && e.tr == tr && e.ch == ch) { from = e.b; break; } }
            // 旋转通道：把起点换算到终点的最近等价角，避免 localEulerAngles 的 0..360 包裹导致“关抽屉时转一整圈”
            if (ch == Rot)
            {
                from = new Vector3(
                    to.x + Mathf.DeltaAngle(to.x, from.x),
                    to.y + Mathf.DeltaAngle(to.y, from.y),
                    to.z + Mathf.DeltaAngle(to.z, from.z));
            }
            var tw = new Tw { tr = tr, ch = ch, a = from, b = to, delay = delay, dur = Mathf.Max(0.0001f, dur), ease = ease ?? Linear, onDone = onDone };
            list.Add(tw); return tw;
        }
        public Tw AddCallback(float delay, Action cb) { var tw = new Tw { isCallback = true, cb = cb, delay = delay, dur = 0.0001f }; list.Add(tw); return tw; }

        public static Vector3 Get(Transform tr, int ch)
        {
            switch (ch)
            {
                case Pos: return tr.localPosition;
                case Rot: return tr.localEulerAngles;
                case Scale: return tr.localScale;
                case AncorPos: return ((RectTransform)tr).anchoredPosition;
                case AncorScale: return tr.localScale;
            }
            return Vector3.zero;
        }
        public static void Set(Transform tr, int ch, Vector3 v)
        {
            switch (ch)
            {
                case Pos: tr.localPosition = v; break;
                case Rot: tr.localEulerAngles = v; break;
                case Scale: case AncorScale: tr.localScale = v; break;
                case AncorPos: ((RectTransform)tr).anchoredPosition = new Vector2(v.x, v.y); break;
            }
        }

        public void Update(float dt)
        {
            for (int i = 0; i < list.Count; i++)
            {
                var tw = list[i]; if (tw == null || tw.done) continue;
                if (tw.delay > 0f) { tw.delay -= dt; continue; }
                tw.t += dt / tw.dur;
                float x = Mathf.Clamp01(tw.t);
                if (tw.isCallback) { if (tw.t >= 1f) { tw.done = true; tw.cb?.Invoke(); } continue; }
                float k = tw.ease(x);
                Set(tw.tr, tw.ch, tw.a + (tw.b - tw.a) * k);
                if (x >= 1f) { tw.done = true; tw.onDone?.Invoke(); }
            }
            list.RemoveAll(t => t == null || t.done);
        }
        /// <summary>把某 Transform 的某通道恢复为 home 值（等价 _clear_prop：杀掉相关轨道并复位）。</summary>
        public void Reset(Transform tr, int ch, Vector3 home)
        {
            list.RemoveAll(t => !t.isCallback && t.tr == tr && (ch < 0 || t.ch == ch));
            Set(tr, ch, home);
        }
        public void Kill(Transform tr) { list.RemoveAll(t => !t.isCallback && t.tr == tr); }
        public void KillAll() { list.Clear(); }
    }
}