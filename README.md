# motion-director

一个**框架无关的代码动效总导演与反 PPT / 反 AI-Slop 审美 Skill**（兼容 **Remotion** 与 **HTML / GSAP / Canvas / WebGL / HyperFrames / Playwright**）。

大多数 AI 写出来的代码视频之所以像“会动的 PPT”，是因为模型默认沿用**文档与网页排版思维**；而当你提醒它“别像 PPT、要酷炫”时，它又会立刻过矫成**二阶 AI 装逼模板**（角落假 HUD `01 / SPEAK`、套准角标、暗底径向光晕壁纸、无脑裁边巨字、每切大色块横扫、满屏乱晃）。

`motion-director` 不绑定任何单一渲染框架或特定特效模板，而是将代码动效策划、反 PPT/反 AI-Slop 视觉审美、三尺度时间连贯、实拍融合留存与全帧机器质检沉淀为 **7 道导演闸门 + 5 份渐进式手册 + 1 个全帧机器质检脚本**，负责把 AI 从“网页布局器”切换为**懂克制、懂相机、懂跨时间连贯与高留存、敢独立审片的动效导演**。

---

## 定位：它和重型垂直视频 Skill 有什么区别？

| 维度 | 重型垂直制片库 | `motion-director` |
|---|---|---|
| **核心定位** | 自带镜头模板仓、特效工程与渲染运行时的垂直产线 | **轻量、可叠加的「通用总导演大脑 + 独立质检尺子」** |
| **引擎耦合** | 通常强绑定单一框架与自家 Runtime / 镜头卡片 | **完全解耦**：Remotion、纯 HTML/GSAP、HyperFrames、Three.js 均可直接叠加 |
| **解决的问题** | 提供上百个现成镜头配方、专项 Shader 特效或全自动抓素材/配音脚本 | 解决“如何破题不套壳、如何消除一阶/二阶 AI Slop、如何用相机和实测曲线消除 PPT 感、如何阻止 AI 自我陶醉放行烂片” |

**推荐叠甲用法**：`motion-director`（总导演 + 审片层） + 具体引擎 API Skill（如 `remotion-best-practices` / `gsap-skills`） + 按需引入的专项视觉原语。

---

## 7 道导演闸门工作流（支持「短宣传片 / 长口播解说 / 实拍融合商单」多模式）

- **Mode A · 短宣传片（15–45s）**：单镜主句 `≤5–6` 词、4 段单峰能量弧、片尾 `≤25%`（定格 `0.6–1.4s`）、真实曲目倒推对尾 + 鼓点候选池。
- **Mode B · 长口播解说（2–30min）**：0–45s 延迟立题 4 拍钩子（50s 短片用 45° 漫画网点裂屏门户）、**三尺度时间连贯体系**、**反 Excel 2.0**（反事实幽灵曲线/剪刀差丝带分裂/双遍原地换皮桑基/定框 FLIP 华夫格/OS 与硬件外壳总画布/VLA 认知微模拟器/暗黑情报聚光灯）、动态 5 态避让 PiP 与碰撞感知字幕走廊、实景/静音视频 B-roll 优先、`≤0.75s` 零空白入场与 `0.58–0.86s` 柔顺实底转场、**人声主位（`LRA 4.4–5.0 LU`）+ BGM 跨镜粘合/频谱分轨/策略性静音（禁给普通硬切加 SFX）**、全量编码前 24 帧快检、9:16 竖屏**视觉满幅出血 + 信息收安全区**。
- **Mode B-Hybrid · 实拍 AR / 探厂 Vlog / 无痕商单融合**：**实拍人像前景抠像 Z 轴 AR 舞台**（人后劈字、双肩裁判席、3D 翼展、11f 胸卡↔表头 FLIP、反画中画 Inverse-PiP）、同装跨时空瞬移、**情绪熔断器**（`6–12f` SMPTE 彩条 `1kHz` 滴声、巴甫洛夫零字脑补、合规喜剧免责、跳点逃生舱）、**反滑走商单协议**（木马反证/蔡格尼克悬念插位/替观众开火）、**5 大高完播片尾引擎**与**克制 AIGC 融合护栏**。
- **Mode C · 活体动效图鉴海报（6–18s 静音无缝循环）**：零卡片装饰壳瑞士三阶微亮度网格（`#FDFDFD/#F2F2F2/#FFFFFF`）+ `≤1–3.5%` 单语义强调色像素预算、同屏 `6–12` 格 `T` / `T/2` 谐波主时钟与 `45%` 集体读屏停顿窗、**时间轴严格 `linear` × 物理空间严格缓动**双运动学、分数拍零漂移量化，以及 10 套纯矢量「可执行微隐喻」代码原语。

### 三尺度时间连贯架构

| 时间尺度 | 核心问题 | 可编程导演解法 |
|---|---|---|
| **帧级微动（`0.03–1.75s`）** | 弹框乱抖、曲线缩放变形、声画慢半拍 | 严格切分 **Tier A 脆快语义微动（`2–10f` 零回弹）** 与 **Tier B 2.5D 相机/坐标域重投影（`0.50–1.75s`，重算点位不 `scaleX`）**；数据弹出**提前口播 `50–160ms`**；数据板慢漂保活、实拍机位 100% 锁静 |
| **镜间连贯（`15–90s`）** | 一句换一张图、画风跳切割裂、黑白闪瞎 | **单一持久化舞台演化（以演化代切镜）** + 单活项立即降权 + 预留微拉远零重排；跨模态必叠 **≥2 道桥接**（同轴线、先叠图后换底、同坐标 PiP 锚点、三段式亮↔暗极性桥）；`1f` VCR 暂停罩插短批注 |
| **跨分钟宏观（`2–30min`）** | 看 3 分钟就散架、旧图重画失忆、配乐碎裂 | **活体总图每 `1.5–4min` 局部快速回场**（保留历史伤疤）；裸口播 `≤15–20s`、每 `25–45s` 回归主景；PiP 长图升侧卡、高潮让位 `1.5s`；`???` 开环与首尾闭环；**BGM 与切镜解耦贯通 30–60s + 反转急刹静音** |

```text
需求 / 文案 / 参考片
   │
   ├─▶ Gate 1 · 构思排雷         先想 5 个点子扔掉 #1-#2 反射；过「盖标测试」；MOVES 与 LOOK 严格解耦
   ▼
Gate 2 · 6 层单世界与唯一系统     锁定 Ground/Light/Depth/Texture/Material/Sound；单帧率时钟 + 单模糊语法 + 一色一义
   ▼
Gate 3 · 摄像机与跨镜轮换         对数缩放单相机统领；main/sub 语义分级；跨镜版式不连 3；先画英雄帧再倒推进场
   ▼
Gate 4 · 实测专业曲线与做减法     少淡入、超大空降急停、整片 ≤1 次 spring；切在动中；2–3f 100% 实色 Dip；结尾 0.6–1.4s
   ▼
Gate 5 · 封杀两代 AI Slop         同时拦一阶 PPT 卡片与二阶假 HUD/角标/暗黑光晕；按「有条件品味表」防教条
   ▼
Gate 6 · 声音弧线（双模式分流）   短片配乐倒推对尾 + 静音反差；长口播纯人声主位 + 提前 2–3f 轻音效；单次无漂移混音
   ▼
Gate 7 · 双引擎红线 + 冷眼审片    防 SVG 穿透/假值挂屏 → 长片 24 帧快检 → 机器全帧扫描 → 独立全新上下文 Critic 盲审返工
```

---

## 目录结构

```text
motion-director/
├── SKILL.md                               # 主技能入口（双模式路由 + 7 道导演闸门 + 按需加载）
├── references/
│   ├── anti-ppt-composition.md            # 6 层世界、Web→Video 尺度、UI 镜头放大、9:16 出血、一/二阶 Slop 黑名单与有条件品味表
│   ├── explainer-data-storytelling.md     # Mode B 长口播、反 Excel 2.0（反事实/双遍桑基/VLA 模拟器）、动态 5 态 PiP、碰撞字幕与跨分钟连贯
│   ├── live-hybrid-and-retention.md       # Mode B-Hybrid 实拍抠像 Z 轴 AR 舞台、探厂 Vlog 缝合、情绪熔断器、无痕商单协议、5 大片尾引擎与克制 AIGC
│   ├── motion-choreography.md             # 双档实测微动、坐标域重投影、连续空间运镜 8 大无缝语法、跨模态双桥接与 BGM 跨镜粘合/声场切章
│   └── engine-redlines-and-qc.md          # Remotion / HTML+GSAP / Playwright 硬红线、LOD 防糊字、独立冷眼审片与 7 级修复顺序
├── examples/
│   └── continuous-camera-kit/             # 可直接复用的确定性连续运镜 ES 模块（camera_rig.js）+ 2 套离线可播可拖动的 HTML 高级运镜样板
├── scripts/
│   └── make_contact_sheet.py              # 全帧机器门控 + 时间戳接触表 + 转场 3 帧连拍（cut-1f | cut | cut+1f）工具
├── LICENSE
└── README.md
```

---

## 安装

### 方式 1：通过 `skills` CLI 安装（推荐）

```bash
npx skills add LcpMarvel/motion-director
```

### 方式 2：克隆并软链到全局 Agent 目录

```bash
git clone https://github.com/LcpMarvel/motion-director.git
ln -sfn "$(pwd)/motion-director" ~/.agents/skills/motion-director
# 若同时使用 Claude Code：
ln -sfn ../../.agents/skills/motion-director ~/.claude/skills/motion-director
```

### 前置依赖（仅运行质检脚本时需要）

- **Python 3.10+**
- **FFmpeg & FFprobe**（需在 `PATH` 中，**不依赖** `drawtext` 滤镜）
- **Pillow**（可选但推荐：`pip install pillow`，用于给接触表和转场连拍图打精确时间戳与帧号水印）

---

## 使用方式

### 1. 从零做一条高质感视频（先交方案，再写代码）

> 按 `motion-director` 技能，用 Remotion（或 HTML+GSAP）制作一条 15 秒的 XXX 产品片。先过 Gate 1–3，给我 5 个立意（扔掉前 2 个后的选择）、6 层世界契约、跨镜版式轮换表和每镜物理动词方案；确认后再先做第一个镜头并跑质检审片。

### 2. 拯救已经写好但“像 PPT”的旧视频

> 先用 `motion-director` 的 `scripts/make_contact_sheet.py` 扫描 `out/video.mp4` 生成接触表和转场接缝连拍图，再起一个独立冷眼审片视角按一/二阶 Slop 清单和 7 级修复优先级诊断重构。

---

## 机器质检脚本（`make_contact_sheet.py`）

不依赖模型幻觉，单次命令在几秒内完成全帧扫描，输出客观门控报告 + 两张审片图：

```bash
# 短宣传片（15–60s）
python3 scripts/make_contact_sheet.py out/video.mp4 \
  --out qc/sheet.jpg \
  --seams qc/seams.jpg \
  --count 16 --cols 4

# 长口播解说（9:16 抖音/视频号：自动放宽切点上限 + 裁底部字幕专测主体死帧 + 缩略图叠加像素级红虚线安全区防 VLM 误判）
python3 scripts/make_contact_sheet.py out/long.mp4 \
  --out qc/sheet.jpg \
  --seams qc/seams.jpg \
  --count 24 --cols 6 --max-seams 24 \
  --crop-caption-bottom 0.28 --safe-guide douyin
```

### 自动计算的 6 项硬门控

| 门控 | 检测内容 | 防止什么翻车 |
|---|---|---|
| `G0_render_and_audio` | 分辨率、帧率、精确时长、音频峰值（`volumedetect`） | 坏文件、错误帧率、音频削波爆音（`≥ -0.1 dBFS`） |
| `G2_no_flat_blank_runs` | 全帧扫描连续 `>3` 帧低方差纯平/纯黑帧（合规 2–3f 实色 Dip 放行） | 转场未重叠导致的黑屏空档、白屏断层 |
| `G3_end_hold_0_6_to_1_4s` | 结尾定格时长是否落在 `0.6–1.4s` 区间 | 网页页脚式结尾硬拖 3–5 秒，或视频尾帧微跳打断定格 |
| `FREEZE_mid_video` | 三级死帧检测：`0.6–1.5s` 报呼吸 `NOTE`、`>1.5s` 报 `WARN`、`>3.0s` 或占比 `>10%` 报 `FAIL`，支持 `--crop-caption-bottom` 裁掉底部字幕区 | 静态 PPT 停页，同时不误杀高潮前刻意呼吸停顿 |
| `STAGNANT_stage_over_4s` | 在裁掉底部字幕后的主体舞台上按 1 秒步长扫描连续 `≥4s` 每秒像素变化 `<1.2/255` 的停滞段（`≥8s` 报 `FAIL`） | 专抓“靠底部字幕翻行 + 极微慢推镜糊弄 `freezedetect`”的 7–15 秒假动 PPT 死页 |
| `POPS_no_1f_flashes` | 精准区分 `INTRA_SHOT_POP`（镜内 1f 闪屏）与 `1F_DIRTY_DIP`（切点 1f 半透明脏黑夹帧），合规 2–3f 实色 Dip 零误报 | 转场半透明鬼影闪黑、单帧闪烁穿帮 |

同时自动生成：
- **`qc/sheet.jpg`**：全片时间戳 + 帧号水印接触表（`MM:SS.ss | fNNN`），供做**盖字测试**与**一格一句白描**；配合 `--safe-guide douyin|shorts|16x9` 可在每格叠加淡红半透明禁区与像素级红虚线边界（如抖音 `x=82% / y=14% / y=78%`），杜绝盲审 VLM 肉眼误判安全区越界；
- **`qc/seams.jpg`**：自动定位强切点并输出 **`CUT-1f | CUT | CUT+1f`** 3 帧连拍行，专抓半透明鬼影、横推撞字、擦除裁断半个字和单帧闪白。

---

## License

[MIT](./LICENSE) © 2026 LcpMarvel
