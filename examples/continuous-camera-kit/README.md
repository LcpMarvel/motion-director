# Continuous Camera Kit（连续空间运镜可复用代码原语与离线样板）

配套 `motion-director` 的 [references/motion-choreography.md](../../references/motion-choreography.md) §3.3，提供零依赖、100% 确定性（支持 `window.seek(t)` 逐帧抓拍与浏览器双击离线交互）的连续运镜工具模块与两套完整示范。

## 文件清单

- **`camera_rig.js`**：框架无关的确定性运镜数学原语（UMD 兼容 `<script>` 与 CommonJS/Remotion/HyperFrames）：
  - `logZoom(z0, z1, p)` — 对数空间光学匀速缩放
  - `worldToScreen(wx, wy, cam, vw, vh)` & `inverseLabelScale(zoom, 0.35)` — 无限画布世界坐标投影与大倍率防糊字逆缩放
  - `selectiveDof(zoom, startZ, endZ, maxBlur)` — 选择性景深背景虚化（仅主角保持 `blur(0)`）
  - `lodSwap(p, center, width)` — 窄窗口无鬼影 LOD 代理置换（`dot ↔ 3D徽章 ↔ 1:1 矢量核心圆盘`）
  - `arcPoint(...)` & `elevationShadow(lift01)` — 2.5D 图层抛物线剥离与随离地高度插值的动态投影
  - `evalCameraTrack(keyframes, t)` — 声明式多关键帧相机轨道求值器
- **`01_infinite_canvas_lod_swap.html`**：14 秒完整演示「锁底不锁前景无限桌布 → `3.4×` 选择性景深 LOD 置换 → 逆向拉远帕累托线 → `6×` 俯冲卸旧 DOM 交棒 `1:1` 核心圆盘 → 顶栏不变形信标配文档模糊快滚 → 9 段环形图奇点坍缩 + 10 帧羽化深空虹膜」。
- **`02_polaroid_layer_peel_and_reticle.html`**：12 秒完整演示「`1px` 动态追踪框粘合 3 段硬切 → 高分单图法医级巡航（`1.7×` 斜推 → `2.2×` 反向回扫 → 上移 `11%Y` 拉出底部代码抽屉）→ `42f` 全幅缩帧拍立得扩幅 → `8f` 错峰非破坏性 2.5D 道具剥离」。

## 浏览器预览 & Playwright 确定性抓帧

- **直接预览**：双击任意 `.html` 文件即可离线播放、拖动进度条或点击分段节点直达。
- **确定性抓帧 / 嵌入 HyperFrames**：URL 追加 `?capture=1` 隐藏右侧控制台并锁定 `900×1200` 纯净画幅，循环调用 `window.seek(frame / fps)` 即可确定性逐帧导出无损序列。
