using UnityEditor;
using UnityEngine;

namespace MuteEditor
{
    /// <summary>导入设置：像素风贴图用 Point 过滤；路人 FBX 的待机/行走/奔跑动作设为循环。</summary>
    public static class ImportSetup
    {
        [MenuItem("Mute/应用导入设置")]
        public static void Apply()
        {
            string[] guids = AssetDatabase.FindAssets("t:Texture2D", new[] { "Assets/Resources/Art/Launch" });
            foreach (var g in guids)
            {
                string p = AssetDatabase.GUIDToAssetPath(g);
                var ti = AssetImporter.GetAtPath(p) as TextureImporter;
                if (ti == null) continue;
                bool changed = false;
                if (ti.filterMode != FilterMode.Point) { ti.filterMode = FilterMode.Point; changed = true; }
                if (ti.textureCompression != TextureImporterCompression.Uncompressed) { ti.textureCompression = TextureImporterCompression.Uncompressed; changed = true; }
                if (ti.mipmapEnabled) { ti.mipmapEnabled = false; changed = true; }
                if (!ti.alphaIsTransparency) { ti.alphaIsTransparency = true; changed = true; }
                if (ti.wrapMode != TextureWrapMode.Clamp) { ti.wrapMode = TextureWrapMode.Clamp; changed = true; }
                if (ti.npotScale != TextureImporterNPOTScale.None) { ti.npotScale = TextureImporterNPOTScale.None; changed = true; }
                if (!ti.isReadable) { ti.isReadable = true; changed = true; }
                if (changed) ti.SaveAndReimport();
            }

            var mi = AssetImporter.GetAtPath("Assets/Models/npc_base.fbx") as ModelImporter;
            if (mi != null)
            {
                bool changed = false;
                if (mi.animationType != ModelImporterAnimationType.Generic) { mi.animationType = ModelImporterAnimationType.Generic; changed = true; }
                if (!mi.importAnimation) { mi.importAnimation = true; changed = true; }
                var clips = mi.defaultClipAnimations;
                foreach (var c in clips)
                {
                    string n = c.name;
                    if (n.EndsWith("NPC_Idle") || n.EndsWith("NPC_Walk") || n.EndsWith("NPC_Run"))
                    {
                        if (!c.loopTime) { c.loopTime = true; changed = true; }
                    }
                }
                if (changed) { mi.clipAnimations = clips; mi.SaveAndReimport(); }
            }

            var ai = AssetImporter.GetAtPath("Assets/Audio") as AudioImporter;
            string[] wavs = AssetDatabase.FindAssets("t:AudioClip", new[] { "Assets/Resources/Audio" });
            foreach (var g in wavs)
            {
                string p = AssetDatabase.GUIDToAssetPath(g);
                var imp = AssetImporter.GetAtPath(p) as AudioImporter;
                if (imp == null) continue;
                try
                {
                    var s = imp.defaultSampleSettings;
                    bool loop = p.Contains("bgm_") || p.Contains("_loop");
                    s.loadType = (loop && p.Contains("bgm_")) ? AudioClipLoadType.CompressedInMemory : AudioClipLoadType.DecompressOnLoad;
                    s.compressionFormat = AudioCompressionFormat.Vorbis;
                    s.quality = 0.7f;
                    imp.defaultSampleSettings = s;
                    imp.SaveAndReimport();
                }
                catch { }
            }
            AssetDatabase.SaveAssets();
            Debug.Log("[Mute] 导入设置完成");
        }
    }
}