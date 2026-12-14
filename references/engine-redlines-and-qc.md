# Dual-Engine Redlines, Independent Critic Gauntlet & Machine QC

> **核心真相**：代码动效只有两类死法——**工程不稳**（预览好好的，导出闪烁/糊字/音画错位）与**自我陶醉**（Builder 自己审自己，曾把一段 15 秒全黑渲染签字放行 `VERIFIED / CLEAN`）。本手册同时锁死技术下限与审美上限。

---

## 1. 确定性第一铁律（全引擎通用）

所有渲染器本质都是**随机跳帧抓拍器**，同一帧渲染 100 次像素必须完全一致：
```text
FramePixels = pureFunction(frameOrTime, fps, props, stableSeed)
```
- 禁墙上时钟（`Date.now()`、`performance.now()`、累加式 `requestAnimationFrame`）、禁裸 `Math.random()`（改用 `random(seed)` / `mulberry32`）、禁渲染期发网络请求。
- 所有图片/字体/SVG/音视频提前本地化；渲染前等待 `document.fonts.ready`，肉眼确认中文字体无回退（防豆腐块/系统宋体）。
- **动态数字 / 图表防提前露假值**：任何滚数、柱状图、数据卡在到达自身语义触发帧前，必须保持未渲染或 `opacity: 0`（严禁把未启动的假初始值或最终大数字提前挂在屏上晒十几秒）。

---

## 2. Remotion（React）硬红线与 Chromium 避坑

> API 用法仍查 `remotion-best-practices`，此处只列高发翻车红线：

1. **禁裸 CSS 动画与 Tailwind 动效类**：禁 `transition:`、裸 `animation:`、`@keyframes`、`animate-*`。全部动态值由 `useCurrentFrame()` 经 `interpolate()` / `spring()` 算进 inline `style`。
2. **`interpolate()` 必双向 `clamp` 且 `inputRange` 严格递增**：反向映射请反转 `outputRange`（`[0, 10] -> [1, 0.2]`），绝不写递减 `inputRange`（`tsc` 全绿、渲染该帧直接崩）。
3. **视频标签只用 `<OffthreadVideo>`**：禁用 `<Video>`（容易音画不同步或跳帧）；静态资源走 `public/` + `staticFile()`。
4. **Chromium 3D/大倍率缩放文字发糊终极解法**：Chromium 会先把 3D/合成层按 1080p 光栅化再用 GPU 拉伸，导致放大文字/UI 发糊或撞上 `max texture size` 产生子像素抖动！解法二选一：① 静态 UI 推近改用**布局级 CSS `zoom`**（重算居中偏移 `Tx = halfW / zoom - cx`）或 **2×/4× 高清切图**；② **连续无限画布推拉（`>3×`）使用「锁底不锁前景 + 逆缩放投影 + LOD 代理无缝置换」**：背景底纹锁死 `1.0×`，推过 `~3×` 阈值瞬间卸载旧图表 DOM、在完全重合的屏幕坐标/半径交棒给全新的 `1:1` 矢量舞台容器（详见 `motion-choreography.md` §3.3）。
5. **大字容器间距用 `px` 不用 `em`**：Flex/Grid 的 `gap` 写 `em` 会按父容器默认 `16px` 解析，远小于视觉预期。
6. **Three.js / R3F（`@remotion/three`）**：禁 `useFrame()`（走墙上时钟必闪），一律由 `useCurrentFrame()` 驱动；`<ThreeCanvas>` 必传 `width`/`height`；Headless 渲染加 `--gl=angle`。
7. **结尾定格一致性**：需要结尾 Hold 时，所有子组件共享同一个 `Math.min(frame, holdFrame)` 夹紧后的帧号；**若片尾含实拍/AI 视频素材**，进入最终 `0.6–1.4s` Hold 段时必须切换为冻结末帧静图或锁死同一帧时间，防止视频流/`tpad` 尾帧微跳把 `G3` 定格打回 `0.0s`。

---

## 3. HTML / GSAP / Playwright / HyperFrames 硬红线

1. **纯函数 `window.seek(t)` 或单主时间轴 `tl`**：
   - 所有环境微动（光晕、漂移、呼吸）必须挂进可寻址主时间轴 `tl`，**禁裸 `gsap.to(..., { repeat: -1 })`**（预览会动，抓拍导出全静止）。
   - 场景内优先 **`tl.fromTo(el, from, to, at)`**，慎用 `tl.from()`（`immediateRender: true` 在非顺序 seek 时常导致元素提前闪现或隐身）。
   - **GSAP 强制重绘技巧**：Playwright 逐帧抓拍时，执行 `tl.time(t + 0.001); tl.time(t);` 迫使 GSAP 刷新边界状态，并等 2 个 `requestAnimationFrame` 再截图。
2. **禁同一元素叠双 transform tween**：绝不同时给同一 `<img>` 写 `y` 入场和 `scale` Ken Burns 推镜（后者会静默覆写前者）。拆成**外层容器做入场位移 + 内层元素做推镜缩放**，或合并进单条 `fromTo`。
3. **场景退场必对根容器硬关（防隐藏镜头 SVG 穿透）**：多镜头共存于同一 DOM 时，仅给子元素或文字设 `opacity: 0` 常导致隐藏镜头的 `<svg>` 路径/滤镜穿透叠在后续画面上！必须对整个场景根容器同步执行：
   ```js
   tl.set(sceneRoot, { opacity: 0, visibility: "hidden", pointerEvents: "none" }, beatEnd);
   ```
   杜绝 SVG 穿透和非顺序 seek 复活旧镜头。
4. **3D 透视用 GSAP 原生属性**：用 `gsap.set(el, { transformPerspective: 1200, rotationY: -8 })`，勿手写 CSS `transform: perspective(...)`。
5. **禁 `<iframe>` 嵌活网页**：抓拍器无法驱动 iframe 内部时钟，必冻结或白屏。
6. **图表点线单 SVG 坐标系 + DOM 标注零硬编码像素（防 10–20px 错位漂移）**：
   - **图表单坐标系铁律**：折线/曲线图的 `<path>` 曲线、起止/拐点 `<circle>`、辅助线、数值标注与动画笔尖**必须放进同一个 `<svg>`** 并共用同一套数值坐标（`<circle>` 写在 `<path>` 之后压盖端点，`0.00px` 零漂移）；**严禁**把点放在卡片内 inline `<svg>` 而把曲线画在外部全屏叠层 `<svg>` 靠心算 `top + padding + line-height` 拼坐标（浏览器字体行高差异必造成 10–15px 脱节悬浮）。
   - **DOM 标注动态锚定与刚体绑定**：针对按钮、数字、文字、进度条的圈选 / 斜划 / 刀切 / 下划线，**严禁手填舞台绝对坐标**；归属单张卡片的标注直接把 `<svg style="position:absolute;inset:0;overflow:visible">` 挂进该卡片 DOM 内部（随卡片缩放、`demote` 或位移 100% 同步），按 `offsetParent` 布局盒计算未变形坐标（免疫 `scaleX(0)` 等初始 transform），圆形/椭圆用比例三阶贝塞尔（`κ = 0.5523`）适配任意尺寸目标，倒计时等动态读数旁锁 `min-width + tabular-nums` 防邻居偏移；并在 **`document.fonts.ready` 后重算锚定路径 + 刷新 `strokeDasharray`**，杜绝字体加载前按回退字宽算歪。
   - **环形/徽章内文字留白**：Donut/圆环内 `<text>` 必须设 `dominant-baseline="central"` 真垂直居中且内孔净宽比字宽多留 `≥ 8px`。
7. **电影级画质渲染参数（Playwright + FFmpeg）**：
   - Chromium 锁定确定性参数：`--deterministic-mode --run-all-compositor-stages-before-draw --disable-threaded-animation --font-render-hinting=none`；
   - **2× 超采样抗锯齿**：`deviceScaleFactor: 2` 抓帧再用 Lanczos 缩回目标分辨率，文字边缘极其锐利；
   - **180° 快门运动模糊**：快动作段抓 `8` 个子帧用 FFmpeg `tmix` 合成自然拖影（`4` 子帧会出重影），**必须在切点 `CUTS` 处强制截断**，绝不让模糊跨镜头糊成一团。

---

## 4. 独立冷眼审片循环（Independent Critic Gauntlet）

> **铁律：写代码的 Builder 绝对不能给自己打分！**
> 自己刚写完代码满脑子都是“我本来想表达什么”，大脑会自动脑补缺失的质感，看不见真实的黑帧、穿帮、PPT 感和读不清的字。

### Step 0：长片渲染前 24 帧快检 + DOM-to-SVG 几何门禁（>2min 视频强烈建议）
全量编码几分钟长片耗时高——开渲前先做两件事（合计 <40 秒）：
1. 用 Playwright / `remotion still` 跨全片快抓 **24 帧静帧拼图**，先肉眼扫清隐藏镜头 SVG 穿透、图形压字、竖屏安全区越界与假数字挂屏；
2. **局部几何硬门禁（防低分辨率接触表漏检）**：270px 迷你缩略图极易放过 `8–15px` 的小圈偏移或图表点线脱节——凡含手绘标注或 SVG 图表的项目，开渲前必在真实 Chromium（`document.fonts.ready` 后）跑自动化几何门禁，校验曲线端点到数据圆点距离 `≤ 2.0px`、无跨 SVG 分裂图表、锚定圈选中心偏差 `≤ 4.5px`、柱条切线全在条内、Donut 中心字留白 `≥ 3.5px`，并输出 `≥ 540px` 宽的局部放大拼图复核，全部通过再启动全量编码。

### Step 1：跑机器硬门控（算客观数字，不许口头估计）
```bash
# 短片（15-60s）：默认自适应切点，输出 16 格接触表 + 转场 3 帧连拍 + 5 项机器门控
python3 <skill-dir>/scripts/make_contact_sheet.py out/video.mp4 \
  --out qc/sheet.jpg --seams qc/seams.jpg --count 16 --cols 4

# 长片（2-10min 9:16 抖音/视频号口播）：放宽切点上限 + 裁字幕测死帧 + 画像素级安全区虚线框（防 VLM 肉眼误判右侧越界）
python3 <skill-dir>/scripts/make_contact_sheet.py out/long.mp4 \
  --out qc/sheet.jpg --seams qc/seams.jpg --count 24 --cols 6 --max-seams 24 \
  --crop-caption-bottom 0.28 --safe-guide douyin
```
重点盯住脚本打印的 **6 个客观信号**：
- **`G0` 有效交付**：尺寸、帧率、精确时长、无破音（`audio_max_volume_db <= -0.1`）。
- **`G2` 空帧/平色死帧**：是否有超过 3 帧的纯黑/纯白/纯平背景段（合规 2–3f 实色 Dip 放行，>3f 直接 `FAIL`）。
- **`G3` 结尾定格时长**：`end_hold_sec` 落在 **0.6–1.4s** 为 `PASS`；超过 `1.4s` 往往拖沓像网页页脚。
- **`FREEZE` 中段死帧分级与防字幕作弊**：
  - Mode B 带字幕口播必传 `--crop-caption-bottom 0.28`（9:16）或 `0.16`（16:9），**只对字幕区以上的主体舞台跑 `freezedetect`**（接触表仍保留完整字幕供可读性检查），防止底部字幕每 0.7s 翻行把静态死页切碎；
  - `0.6–1.5s` 静止段报 **`NOTE`**（对齐手册允许的刻意呼吸停顿）；单段 **`>1.5s`** 报 **`WARN`**，单段 `>3.0s` 或中段死帧占比 `mid_frozen_ratio_pct > 10%` 报 **`FAIL`**。
- **`STAGNANT` 伪动态 PPT 死页检测（`STAGNANT_stage_over_4s`）**：在裁掉底部字幕后的主体舞台上按 **1 秒步长**检测连续 `≥4s` 且每秒像素变化 `<1.2/255` 的停滞段（`4–7s` 报 `WARN`，`≥8s` 报 **`FAIL`**），专抓“靠底部字幕翻行 + 0.5%/s 极微慢推镜糊弄 `freezedetect`”的 7–15 秒假动 PPT 页。
- **`POPS` 单帧跳变与接缝**：区分 **镜内 1f 异常闪屏（`INTRA_SHOT_POP`）** 与 **切点 1f 半透明脏黑夹帧（`1F_DIRTY_DIP`）**；合规的 2–3f 实色 Dip 零误报；对照 `qc/seams.jpg` 专抓半透明鬼影、横推迎头撞字、擦除裁断半个字、父级缩放带偏子元素。
- **Mode C 无痕循环 / 活体图鉴海报专检豁免**：静音循环多格海报豁免 `G3` 结尾定格与全帧 `STAGNANT`，改验 3 项客观门控：① **尾首闭合度**（`MAD(frame_0, frame_T)` 处于压缩噪底内，无硬跳回弹）；② **后半周期活跃并发率**（`50%–90% T` 读屏窗口内活跃格占比 `≤35–40%`，单格结论停留 `≥1.5s`）；③ **复位零鬼影与画质**（复位无新旧线稿/数字叠化重影，导出 `CRF 16–18` 防 `1px` 饱和细线紫边）。

### Step 2：派全新上下文的「独立冷眼 Critic」（子 Agent 或新会话）
- **只喂给 Critic 4 样东西**：`qc/sheet.jpg`、`qc/seams.jpg`、脚本 JSON 报告、用户原始需求/简报。**严禁把 Builder 的代码解释、自辩或“我修复了 X”传给 Critic！**
- **强迫 Critic 先“如实描述”，再“挑刺”**：
  1. **一格一句白描**：用一句话客观写下接触表每一格里实际看到了什么（凡是写出来像“平底上一张带字卡片”的格子直接标 FAIL）。
  2. **三项必杀测试**：
     - *盖字测试*：遮掉文字，每格还有没有画面世界与主体？
     - *盲审一句话测试*：不看文案，静音只看图能不能一句话复述片子讲了什么？
     - *手机缩略图与亮底字幕核查*：缩到 360px 宽检查核心字/UI 是否一眼可读；**凡出现 `#FFFFFF` 纯白网页/白皮书画面，必须核查字幕对比度**（禁纯白轻影字直接糊在白底上）与碰撞避让走廊。
  3. **核查一阶 & 二阶 Slop 与组件复制残留**：揪出角落假 HUD/编号、无理由暗黑光晕、等大卡片、假数据；**强制执行「副标题/译文/单位防复制残留核查」**（专抓复用图表模板时把上一镜英文副标题、旧单位或拼写错漏残留进新图的低级失误）。
  4. **输出裁决**：`SHIP` 或 `ONE MORE PASS`（每轮最多聚焦 **前 3 个最高杠杆缺陷**，防止胡乱微调越改越乱）。

### Step 3：严格按「7 级修复优先级」返工（2–3 轮收工）
绝不在构图和想法都烂的时候去死调贝塞尔曲线！严格按顺序修：
1. **破损 / 穿帮 / 失真 / 虚构事实**（黑帧、糊字、乱码、假数据、Logo 变形）
2. **核心创意与信息清晰度**（静音看不懂、盖标能给竞品用）
3. **镜头衔接与连续性**（硬断、切在静止、缺相机统领、PPT 翻页感）
4. **视觉层级与尺度**（主角不够大、UI 没推近、一帧多重点打架）
5. **节奏与时长分配**（太快读不完、无呼吸停顿、片尾拖太长）
6. **表面质感与材质统一**（缺光照/景深/统一调色颗粒）
7. **声音卡点与混音打磨**（最后精修声画 2–3 帧咬合与频段压限）

---

## 5. 审美自进化（把单次吐槽变成永久规则）

每次 Critic 抓出问题或用户给出反馈（“不要角落编号”“高潮前停一下更爽”“这个镜头推得太猛了”），不要只做一次性局部补丁——**提炼成 1 条通用规则**，征得同意后写入项目单一真源（`DESIGN.md` / `theme.ts` / `HARD_RULES.md`），让下一条片子直接站在更高基线上开拍。
