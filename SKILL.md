---
name: whiteboard-viz
description: 口播炫酷白板与真实素材动效成片 Skill：支持 16:9 横屏（4:6 动态让位 + 60fps 丝滑缓推 + 左右侧翼暗幕）与 9:16 竖屏（头顶安全区白板 + 顶部暗幕 + 高对比底条字幕），自动抓取人物真实头像/GitHub 仓库截图/演讲封面嵌入暖象牙白板，Chrome HTML/SVG 矢量渲染 + 广播人声 + Sidechain 自动闪避底乐 + 真实 Foley 音效 + 拼图质检。Use when the user wants whiteboard motion graphics, real-media visual cards, YouTube/Douyin talking-head polish, or clean talking-head editing with subtitles.
---

# Whiteboard Viz（白板视觉 + 真实素材口播成片）

只做一件事并做到极致：**把原始口播变成带「真实素材 + 暖象牙矢量白板 + 镜头呼吸感 + 广播级混音 + 安全区精校字幕」的爆款成片**。

## 核心铁律（Hard Rules）

1. **原片只读**：绝不修改原视频，所有中间产物写入 `<视频目录>/cut_director_work/`。
2. **真实素材优先（Real-Media First）**：只要口播提到真实人物、开源项目、工具网站、演讲视频或新闻事件，**必须优先抓取真实图片嵌入白板**（GitHub 头像/主页、Chrome 实时网页截图、演讲封面缩略图），绝不全部用纯文字硬画。
3. **三模式交替刺激视觉神经（防视觉疲劳，拉满完播率）**：
   - 长于 45 秒的口播绝不能全程单一构图，必须每 10–15 秒交替切换以下 3 种空间模式：
     - **模式 A（前 3 秒强钩子 / 情绪爆点）**：开场 0.5–4s 用两行巨字标题 + **权威背书/爆款数据 Hook 胶囊**锁住 3 秒留存；情绪爆点叠 MediaPipe **人后大字 3D 景深**（巨字压到头发背后 + `boom.wav`）；非抠像全屏口播段每 5–8 秒穿插 `1.0× ↔ 1.08×` **节拍微推拉 Jump-cut**，打破单机位疲劳；
     - **模式 B（证据展示 / 轻要点）**：全屏口播 + **暖象牙真实素材白板**（16:9 横屏 4:6 动态让位 + 左右暗幕；9:16 竖屏头顶 `0%–31%` 顶栏 + 顶部暗幕）；
     - **模式 C（结构清单 / 多步拆解）**：**100% 静态暗化氛围背景**（单帧重度柔焦压暗静态图或深色暗角底图，严禁让背景里的模糊人影继续晃动分散注意力）+ **0.25s 丝滑滑入/淡入淡出过渡**（严禁 1 帧硬切）+ 人物缩进**右上角金边圆窗（PiP Circle）** + 全屏大字极简清单逐条金黄高亮；圆窗取景必须采用**宽头肩构图（裁切边长取源帧宽度的 85%–95%，如 1080 宽取 `1000×1000`）**，合成前必须先抽 3 个时间点目检圆窗裁切，确保**头顶留白 + 整张脸 + 下巴 + 领口**完整在圆内、绝不切嘴或切下巴！
   - **结尾 2.5 秒收藏截屏总卡**：干货类口播结尾必须追加 `2.5s` 深色金边《1 张图带走》核心要点汇总卡 + “建议直接截屏保存 / 点赞收藏防走丢” CTA，拉升收藏率与完播推流权重。
   - **语速先测后配乐**：转写后自动核算语速，若原片已被加速超过 `7.2 字/秒`，必须先对纯原片人声与画面做 `atempo=0.80` 保音高降速至 `5.8–6.8 字/秒` 黄金区间，再叠加 **100% 原速清脆 BGM 与 Foley 音效**，严禁对混音后的成片整体降速。
   - 字幕落在安全区（竖屏 `bottom=0.77`，浅色衣服用深底白字 + 极简英文双语）。
4. **真浏览器矢量渲染**：统一用 `scripts/render_chrome_overlay.py`（本机 Chrome + Playwright `omit_background=True`）输出透明 RGBA MOV，自带暖象牙纸感（`#FFFDF8`）、微点阵纹理、`±0.5°` 手绘倾角、弹簧缓动与顶部章节进度条。
5. **拒绝廉价合成音**：严禁使用单频正弦波合成滴滴声；音效只使用真实录音棚 Foley 素材（优先复用同仓喂鱼 `skills/behind-word-viz/assets/sfx/` 的 26 个真实音效），搭配 `scripts/gen_lofi_bed.py` 温暖底乐与 FFmpeg `sidechaincompress` 侧链自动闪避。
6. **字幕永远压最顶层**：单次编码中白板叠加完成后再烧录精校字幕；彩色白板出镜时字幕保持克制（`standard` 或 `box`），不与白板抢焦点。
7. **三级质检如实汇报**：明确区分 `numerical`、`visual_frame`（必须查看 Contact Sheet / 6 幕成片拼图）与 `human_listening (UNVERIFIED)`。

## 标准 6 步流水线

1. **探针与转写**：运行 `scripts/analyze_audio.py` 获取分辨率/横竖屏/VFR/HDR/静音区间，抽取 `ref_frame.jpg` 看清人物头顶与两侧留白；运行 `scripts/transcribe.py --engine whisper-cpp`（优先 `large-v3-turbo`）缓存 `transcript.json` 与 `takes_packed.md`。
2. **语义精剪与声学贴靠**：按 `takes_packed.md` 去掉长停顿、口误、重录，生成并贴靠 `edl.json`。
3. **真实素材采集**：按口播内容抓取真实头像、GitHub/产品网页实拍截图、演讲视频封面存入 `cut_director_work/real_media/` 并逐张核验清晰度。
4. **白板 HTML/SVG 与 6 帧预审**：基于 [assets/templates/whiteboard_landscape_16x9.html](assets/templates/whiteboard_landscape_16x9.html)（横屏）或 [assets/templates/whiteboard_portrait_9x16.html](assets/templates/whiteboard_portrait_9x16.html)（竖屏）生成专属白板 HTML，先抽 3–6 帧叠加在 `ref_frame.jpg` 上肉眼确认**零挡脸、字号清晰、真图无裁切**，再运行 `scripts/render_chrome_overlay.py` 渲染透明层。
5. **精校字幕与声音准备**：校对所有同音错字与专有名词写入 `subtitles.json`，用 `scripts/subtitle_pipeline.py` 生成零超宽告警的 `master.srt` + `styled.ass`；用 `scripts/gen_lofi_bed.py` 生成底乐并配置 `sfx_plan.json` 与 `camera_beats.json`。
6. **单次编码合成与拼图质检**：运行 `scripts/render.py`（`--camera-beats` + `--grade neutral_punch` + `--voice-polish` + `--bgm` + `--sfx-plan` + `--loudnorm -14` + `--fcpxml`），再运行 `scripts/qa_check.py` 核验数值与 6 幕成片拼图后交付。

## 参考文档

- 白板与视觉规范：[references/whiteboard-motion.md](references/whiteboard-motion.md)
- 字幕校对与安全区：[references/subtitle-rules.md](references/subtitle-rules.md)
- 数据契约：[references/schemas.md](references/schemas.md)
