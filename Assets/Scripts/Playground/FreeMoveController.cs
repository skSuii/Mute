using System.Collections.Generic;
using UnityEngine;

namespace Mute
{
    /// <summary>
    /// 路人通模自由移动控制器（对应 Godot 场景/内容/自由移动.gd）：
    /// WASD/方向键相对相机移动、Shift 奔跑、Space 跳跃、鼠标环绕第三人称相机；
    /// 提灯挂到右手骨骼 hand.R 并保持世界竖直；自动存档 get_state / apply_state；脚步与跳跃 3D 音效。
    /// </summary>
    public class FreeMoveController : MonoBehaviour
    {
        public const float WALK_SPEED = 2.6f, RUN_SPEED = 5.4f;
        public const float GROUND_ACCEL = 18f, AIR_ACCEL = 5f;
        public const float GRAVITY = 24f, JUMP_VELOCITY = 7.2f, TURN_SPEED = 12f;
        public const float CAM_DIST = 4.6f, CAM_TARGET_H = 1.38f;
        public const float CAM_PITCH_MIN = -0.08f, CAM_PITCH_MAX = 0.98f;
        public const float MOUSE_SENS_X = 0.0026f, MOUSE_SENS_Y = 0.0022f;
        public const float LANTERN_GRIP = 0.15f;
        public const float STEP_STRIDE_WALK = 1.42f, STEP_STRIDE_RUN = 1.95f, LAND_MIN_FALL = 3.5f;
        static readonly Color NPC_TINT = Us.Hex("CFC4B4");

        // 由编辑器场景构建脚本按骨架 rest pose 预先算好的右臂持灯姿势（局部旋转）
        public Quaternion armUpperRot = Quaternion.identity, armForeRot = Quaternion.identity, armHandRot = Quaternion.identity;
        public bool hasArmPose;

        public float debugAutoWalk = 0f; // 调试/自检：>0 时自动前进这么多秒
        public bool debugRun = false;
        CharacterController cc;
        Transform model, lantern, cam, npcRoot, lanternGlow;
        Animator anim;
        string curAnim = "";
        bool frozen;
        public bool captureMouse = true; // 是否处于“锁定视角”操作模式（由 PlaygroundController 管理）
        public bool altMode = false;     // 按住 Alt 时：鼠标显示出来点图标，人物停止移动/转视角
        Vector3 velocity;
        float camYaw = 0f, camPitch = 0.26f;
        float stepDist;
        SoundManager snd;

        public float CamYaw => camYaw;
        public float CamPitch => camPitch;

        // ------------------------------------------------------------------
        void Awake()
        {
            cc = GetComponent<CharacterController>();
            model = transform.Find("模型");
            cam = transform.parent != null ? transform.parent.Find("相机") : null;
            snd = SoundManager.I;
            npcRoot = model != null && model.childCount > 0 ? model.GetChild(0) : null;
            if (npcRoot != null) anim = npcRoot.GetComponent<Animator>();
            if (anim != null && anim.runtimeAnimatorController != null) { anim.applyRootMotion = false; anim.Play("NPC_Idle"); curAnim = "NPC_Idle"; }
            SetupStyle();
            SetupLantern();
            // 初始背对相机，面向 -Z 深处
            transform.rotation = Quaternion.Euler(0f, 180f, 0f);
            UpdateCamera();
        }

        void Start()
        {
            snd = snd != null ? snd : SoundManager.I;
            if (snd != null && lantern != null) snd.set_lantern_node(lantern);
        }

        void OnDestroy()
        {
            if (snd != null) snd.clear_lantern_node();
        }

        void SetupStyle()
        {
            if (model == null) return;
            var sh = Shader.Find("Standard");
            if (sh == null) return;
            var m = new Material(sh);
            m.SetColor("_Color", NPC_TINT);
            m.SetFloat("_Glossiness", 0f); m.SetFloat("_Metallic", 0f);
            m.SetFloat("_SpecularHighlights", 0f); m.SetFloat("_GlossyReflections", 0f);
            m.DisableKeyword("_SPECULARHIGHLIGHTS_OFF");
            foreach (var smr in model.GetComponentsInChildren<SkinnedMeshRenderer>(true)) smr.sharedMaterial = m;
            foreach (var mr in model.GetComponentsInChildren<MeshRenderer>(true)) { if (!(mr is SkinnedMeshRenderer)) mr.sharedMaterial = m; }
        }

        static Transform FindDeep(Transform t, string name)
        {
            if (t.name == name) return t;
            foreach (Transform ch in t) { var r = FindDeep(ch, name); if (r != null) return r; }
            return null;
        }

        void SetupLantern()
        {
            var raw = transform.Find("提灯");
            if (raw == null || npcRoot == null) return;
            var hand = FindDeep(npcRoot, "hand.R");
            if (hand == null) return;
            lantern = raw;
            lantern.SetParent(hand, false);
            lantern.localPosition = new Vector3(0f, LANTERN_GRIP, 0f);
            lantern.localRotation = Quaternion.identity;
            lantern.localScale = Vector3.one;
            if (hasArmPose)
            {
                var ua = FindDeep(npcRoot, "upper_arm.R"); var fa = FindDeep(npcRoot, "forearm.R");
                if (ua != null) ua.localRotation = armUpperRot;
                if (fa != null) fa.localRotation = armForeRot;
                if (hand != null) hand.localRotation = armHandRot;
            }
            SetupGlow();
        }

        // 提灯光晕：原版是加色 + billboard 的贴图 Quad；Unity 里换成程序生成的径向渐变光斑 + 跟随相机朝向
        void SetupGlow()
        {
            if (lantern == null) return;
            lanternGlow = FindDeep(lantern, "光晕");
            if (lanternGlow == null) return;
            var mr = lanternGlow.GetComponent<MeshRenderer>();
            var sp = Shader.Find("Sprites/Default"); if (sp == null) return;
            int n = 64;
            var tex = new Texture2D(n, n, TextureFormat.RGBA32, false);
            var px = new Color[n * n];
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    float dx = (x + 0.5f) / n * 2f - 1f, dy = (y + 0.5f) / n * 2f - 1f;
                    float r = Mathf.Sqrt(dx * dx + dy * dy);
                    float a = Mathf.Clamp01(1f - r); a = a * a * (3f - 2f * a); a = a * a;
                    px[y * n + x] = new Color(1f, 0.88f, 0.70f, a);
                }
            tex.SetPixels(px); tex.Apply(false, true);
            tex.wrapMode = TextureWrapMode.Clamp; tex.filterMode = FilterMode.Bilinear;
            var gm = new Material(sp); gm.mainTexture = tex; gm.SetColor("_Color", new Color(1f, 0.88f, 0.70f, 0.85f));
            if (mr != null) { mr.sharedMaterial = gm; mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; mr.receiveShadows = false; }
        }

        // ------------------------------------------------------------------
        public void set_frozen(bool v)
        {
            frozen = v;
            if (frozen)
            {
                velocity = Vector3.zero;
                if (anim != null && anim.runtimeAnimatorController != null) { anim.CrossFadeInFixedTime("NPC_Idle", 0.1f); anim.speed = 1f; curAnim = "NPC_Idle"; }
            }
        }

        public Dictionary<string, object> get_state()
        {
            Vector3 p = transform.position;
            float yaw = camYaw - Mathf.PI; while (yaw > Mathf.PI) yaw -= Mathf.PI * 2f; while (yaw < -Mathf.PI) yaw += Mathf.PI * 2f;
            float rot = transform.eulerAngles.y * Mathf.Deg2Rad - Mathf.PI; while (rot > Mathf.PI) rot -= Mathf.PI * 2f; while (rot < -Mathf.PI) rot += Mathf.PI * 2f;
            return new Dictionary<string, object>
            {
                { "pos", new List<object> { (double)p.x, (double)p.y, (double)(-p.z) } },
                { "rot", (double)rot }, { "cam_yaw", (double)yaw }, { "cam_pitch", (double)camPitch },
            };
        }

        public void apply_state(Vector3 pos, float rot, float yaw, float pitch)
        {
            transform.position = pos;
            transform.rotation = Quaternion.Euler(0f, (rot + Mathf.PI) * Mathf.Rad2Deg, 0f);
            camYaw = yaw + Mathf.PI; camPitch = Mathf.Clamp(pitch, CAM_PITCH_MIN, CAM_PITCH_MAX);
            velocity = Vector3.zero;
            if (cc != null) cc.enabled = false;
            transform.position = pos;
            if (cc != null) cc.enabled = true;
            UpdateCamera();
        }

        // ------------------------------------------------------------------
        void Update()
        {
            float dt = Mathf.Min(Time.deltaTime, 0.05f);
            if (dt <= 0f) return;
            if (!frozen && captureMouse && !altMode)
            {
                // 不再依赖 Cursor.lockState == Locked：团结编辑器里锁光标时 Mouse X/Y 可能为 0，
                // 改由 PlaygroundController 决定是否进入“捕获视角”模式，直接读取鼠标轴。
                float mx = Input.GetAxisRaw("Mouse X"), my = Input.GetAxisRaw("Mouse Y");
                if (Mathf.Abs(mx) > 0.0001f || Mathf.Abs(my) > 0.0001f)
                {
                    camYaw += mx * 10f * MOUSE_SENS_X;                                   // 鼠标右移 → 视角右转
                    camPitch = Mathf.Clamp(camPitch - my * 10f * MOUSE_SENS_Y, CAM_PITCH_MIN, CAM_PITCH_MAX); // 鼠标上移 → 抬头
                }
            }
            Move(dt);
        }

        void Move(float dt)
        {
            if (cc == null) return;
            bool grounded = cc.isGrounded;
            if (frozen)
            {
                velocity.x = Mathf.MoveTowards(velocity.x, 0f, GROUND_ACCEL * dt);
                velocity.z = Mathf.MoveTowards(velocity.z, 0f, GROUND_ACCEL * dt);
                if (!grounded) velocity.y -= GRAVITY * dt; else velocity.y = Mathf.Min(velocity.y, 0f);
                cc.Move(velocity * dt);
                stepDist = 0f;
                return;
            }
            float ix = 0f, iz = 0f;
            if (!altMode)
            {
                if (Input.GetKey(KeyCode.A) || Input.GetKey(KeyCode.LeftArrow)) ix -= 1f;
                if (Input.GetKey(KeyCode.D) || Input.GetKey(KeyCode.RightArrow)) ix += 1f;
                if (Input.GetKey(KeyCode.W) || Input.GetKey(KeyCode.UpArrow)) iz += 1f;      // Godot input.y = -1 (forward)
                if (Input.GetKey(KeyCode.S) || Input.GetKey(KeyCode.DownArrow)) iz -= 1f;
            }
            bool run = !altMode && (Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift));
            if (debugAutoWalk > 0f) { debugAutoWalk -= dt; iz = 1f; run = debugRun; }
            float maxSpeed = run ? RUN_SPEED : WALK_SPEED;

            Vector3 fwd = new Vector3(-Mathf.Sin(camYaw), 0f, -Mathf.Cos(camYaw));
            // 屏幕右方向 = up × fwd（原先写反，导致 A 往右、D 往左）
            Vector3 right = new Vector3(-Mathf.Cos(camYaw), 0f, Mathf.Sin(camYaw));
            Vector3 dir = fwd * iz + right * ix;
            if (dir.sqrMagnitude > 1f) dir.Normalize();
            Vector3 target = dir * maxSpeed;
            float accel = grounded ? GROUND_ACCEL : AIR_ACCEL;
            velocity.x = Mathf.MoveTowards(velocity.x, target.x, accel * dt);
            velocity.z = Mathf.MoveTowards(velocity.z, target.z, accel * dt);

            bool wasOnFloor = grounded;
            float fallSpeed = velocity.y;
            bool jump = !altMode && Input.GetKeyDown(KeyCode.Space);
            if (!wasOnFloor) velocity.y -= GRAVITY * dt;
            else if (jump)
            {
                velocity.y = JUMP_VELOCITY; stepDist = 0f;
                if (snd != null) snd.play_sfx_3d("jump", transform.position + Vector3.up * 0.35f);
            }
            else if (velocity.y < 0f) velocity.y = -0.5f; // 贴地

            var flags = cc.Move(velocity * dt);

            bool onFloor = cc.isGrounded;
            if (onFloor)
            {
                if (!wasOnFloor && fallSpeed < -LAND_MIN_FALL && snd != null) snd.play_sfx_3d("land", transform.position + Vector3.up * 0.05f);
                float hsp = new Vector2(velocity.x, velocity.z).magnitude;
                if (hsp > 0.4f)
                {
                    float stride = STEP_STRIDE_WALK;
                    bool fast = run && hsp > (WALK_SPEED + RUN_SPEED) * 0.5f;
                    if (fast) stride = STEP_STRIDE_RUN;
                    stepDist += hsp * dt;
                    if (stepDist >= stride)
                    {
                        stepDist %= stride;
                        if (snd != null) snd.play_step_3d(fast, transform.position + Vector3.up * 0.06f);
                    }
                }
                else stepDist = 0f;
            }
            else stepDist = 0f;

            if ((flags & CollisionFlags.Above) != 0 && velocity.y > 0f) velocity.y = 0f;

            if (dir.sqrMagnitude > 0.01f)
            {
                float wantYaw = Mathf.Atan2(dir.x, dir.z) * Mathf.Rad2Deg;
                float cur = transform.eulerAngles.y;
                float ny = Mathf.LerpAngle(cur, wantYaw, 1f - Mathf.Exp(-TURN_SPEED * dt));
                transform.rotation = Quaternion.Euler(0f, ny, 0f);
            }
            UpdateAnim(run);
        }

        void UpdateAnim(bool run)
        {
            if (anim == null || anim.runtimeAnimatorController == null) return;
            float sp = new Vector2(velocity.x, velocity.z).magnitude;
            bool onFloor = cc != null && cc.isGrounded;
            string want = "NPC_Idle";
            if (!onFloor) want = sp > 0.6f ? "NPC_Walk" : "NPC_Idle";
            else if (sp > (WALK_SPEED + RUN_SPEED) * 0.5f) want = "NPC_Run";
            else if (sp > 0.25f) want = "NPC_Walk";
            if (curAnim != want)
            {
                anim.CrossFadeInFixedTime(want, 0.12f, 0, 0f);
                curAnim = want;
            }
            if (want == "NPC_Walk") anim.speed = Mathf.Clamp(sp / WALK_SPEED, 0.6f, 1.45f);
            else if (want == "NPC_Run") anim.speed = Mathf.Clamp(sp / RUN_SPEED, 0.75f, 1.25f);
            else anim.speed = 1f;
        }

        void LateUpdate()
        {
            UpdateCamera();
            if (lantern != null) lantern.rotation = Quaternion.identity; // 提灯靠重力自然垂下
            if (lanternGlow != null && cam != null) lanternGlow.rotation = cam.rotation; // billboard 光晕朝向相机
        }

        public void UpdateCamera()
        {
            if (cam == null) return;
            Vector3 target = transform.position + Vector3.up * CAM_TARGET_H;
            float cp = Mathf.Cos(camPitch);
            Vector3 offset = new Vector3(Mathf.Sin(camYaw) * cp, Mathf.Sin(camPitch), Mathf.Cos(camYaw) * cp) * CAM_DIST;
            Vector3 desired = target + offset;
            if (desired.y < 0.35f) desired.y = 0.35f;
            cam.position = desired;
            Vector3 look = target + Vector3.up * 0.12f;
            cam.rotation = Quaternion.LookRotation(look - desired, Vector3.up);
        }
    }
}