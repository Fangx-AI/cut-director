<div align="center">

![Fangxin Cut](assets/brand-banner.svg)

# Fangxin Cut · 极简白板与人后大字口播引擎

**只留最能打的口播白板真实素材特效 + 跨平台人后大字抠像 + 广播级混音，彻底零噪音。**

</div>

## 核心能力

- **三模式交替刺激视觉神经（[SKILL.md](SKILL.md)）**：
  - **模式 A · 3 秒强钩子 + 人后立体大字 + 节拍微推拉**：开场 0.5–4s 弹出权威背书/爆款数据 Hook 胶囊；金句爆点用 `scripts/matte_windows_win.py`（MediaPipe 跨平台分段抠像）把 215px 巨字精准压到人物背后；非抠像全屏口播段自动穿插 `1.00× ↔ 1.08×` 节拍 Jump-cut，打破单机位疲劳。
  - **模式 B · 暖象牙真实素材白板**：16:9 横屏 4:6 动态让位 + 左右暗幕（[whiteboard_landscape_16x9.html](assets/templates/whiteboard_landscape_16x9.html)）；9:16 竖屏头顶 `0%–31%` 安全区白板 + 顶部暗幕（[whiteboard_portrait_9x16.html](assets/templates/whiteboard_portrait_9x16.html)），自动抓取真实头像、GitHub 网页实拍截图与演讲封面嵌入白板。
  - **模式 C · 静谧暗底 + 丝滑金边圆窗 PiP 清单**：**100% 静态重度柔焦暗底**（零晃动干扰）+ **0.25s 丝滑滑入/淡出过渡** + **85%–95% 宽头肩全脸圆窗裁切**（头顶留白、整张脸、下巴与领口完整入框）+ 全屏大字逐条金黄高亮清单。
  - **结尾 2.5s「1 张图带走」收藏截屏总卡**：干货口播末尾自动生成深色金边核心要点总览卡 + 截屏/收藏 CTA，撬动完播与收藏推流权重。
- **语速先测 + 广播级混音 + 安全区双语字幕**：
  - `scripts/transcribe.py`（原生 `whisper-cli` + 省 90% Token 的 `takes_packed.md`）+ 语速自动诊断（超 `7.2 字/秒` 先对纯原片保音高降速至 `5.8–6.8 字/秒`，再叠 **100% 原速清脆 BGM 与 Foley 音效**）
  - `scripts/analyze_audio.py`（10ms 底噪自适应与静音贴靠）
  - `scripts/gen_lofi_bed.py`（温暖 Lo-Fi Tech Beat）+ `scripts/render.py`（Sidechain 自动闪避 + 广播人声润色 + `-14 LUFS` + FCPXML 1.10 导出）
  - `scripts/subtitle_pipeline.py`（横竖屏短边自适应 + 校对后 Karaoke 重对齐）+ `scripts/qa_check.py`（数值 + 6/9 宫格 Contact Sheet 拼图质检）

## 安装

```bash
npx -y skills add Fangx-AI/fangxin-cut-skill -g --all
```

## 致谢

- 竖屏「人后大字」与中英双语字幕视觉范式致敬开源项目 [weiyu-vibevideo-skills](https://github.com/sakuraoxo-clio/weiyu-vibevideo-skills)（喂鱼 / sakuraoxo）。本仓库所有脚本与模板均为独立原创重写，不包含任何非商用受限文件。
