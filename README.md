<div align="center">

![Fangxin Cut](assets/brand-banner.svg)

# Fangxin Cut · 极简白板与人后大字口播引擎

**只留最能打的口播白板真实素材特效 + 跨平台人后大字抠像 + 广播级混音，彻底零噪音。**

</div>

## 核心能力

- **白板视觉 + 真实素材优先（[SKILL.md](SKILL.md)）**：
  - **16:9 横屏**：4:6 三分法人物动态让位 + 60fps 丝滑缓推 + 左右平滑渐变压暗（Side Scrim）+ 暖象牙微倾白板（[whiteboard_landscape_16x9.html](assets/templates/whiteboard_landscape_16x9.html)）。
  - **9:16 竖屏**：头顶 `0%–31%` 安全区大白板 + 顶部暗幕 + 自动抓取人物头像/GitHub 网页截图/演讲封面嵌入白板（[whiteboard_portrait_9x16.html](assets/templates/whiteboard_portrait_9x16.html)）。
- **跨平台人后大字抠像（Windows / macOS / Linux）**：
  - `scripts/matte_windows_win.py` 基于 MediaPipe SelfieSegmenter 仅在关键金句时段分段抠像，把 215px 巨型判断词精准压到人物背后、背景之上。
- **广播级声音与安全区字幕**：
  - `scripts/transcribe.py`（原生 `whisper-cli` + 省 90% Token 的 `takes_packed.md`）
  - `scripts/analyze_audio.py`（10ms 底噪自适应与静音贴靠）
  - `scripts/gen_lofi_bed.py`（温暖 Lo-Fi Tech Beat）+ `scripts/render.py`（Sidechain 自动闪避 + 广播人声润色 + `-14 LUFS` + FCPXML 1.10 导出）
  - `scripts/subtitle_pipeline.py`（横竖屏短边自适应 + 校对后 Karaoke 重对齐）+ `scripts/qa_check.py`（数值 + Contact Sheet 拼图质检）

## 安装

```bash
npx -y skills add Fangx-AI/fangxin-cut-skill -g --all
```

## 致谢

- 竖屏「人后大字」与中英双语字幕视觉范式致敬开源项目 [weiyu-vibevideo-skills](https://github.com/sakuraoxo-clio/weiyu-vibevideo-skills)（喂鱼 / sakuraoxo）。本仓库所有脚本与模板均为独立原创重写，不包含任何非商用受限文件。
