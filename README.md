<div align="center">

![CutDirector · 给 AI 智能体的剪辑时间线](assets/brand-banner.svg)

[English](README.en.md) · [快速上手](#快速上手) · [21 种手法](references/effects.md) · [封面](#同一帧试两版封面)

</div>

# 用 AI 剪口播、配字幕，把录屏讲清楚

**“把等待剪掉，按钮放大一点。结果先放右下角，别挡住操作，最后再铺满全屏。”**

CutDirector 是给 Codex 和 Claude Code 用的剪辑 Skill。用一句话描述你想要的效果，剪完能按时间点逐处修改。

[![左侧为 8.8 秒模拟录屏，右侧为 8 秒成片。依次框选输入框，跳过等待并放大，加入画中画，最后全屏展示日落动画。](assets/edit-demo.gif)](examples/preview.mp4)

<div align="center">

[**有声成片 ↗**](https://raw.githubusercontent.com/Fangx-AI/cut-director/main/examples/preview.mp4) · [原片](examples/screen.mp4) · [剪辑参数](examples/director.json) · [本地复现](#自己跑出这段样片)

</div>

左边是 8.8 秒模拟录屏。右边用仓库里的脚本剪掉 0.8 秒等待，把预制的日落动画从小窗接到全屏。

## 快速上手

### 在 Codex 里安装

```text
$skill-installer install https://github.com/Fangx-AI/cut-director
```

也可以[下载仓库](https://github.com/Fangx-AI/cut-director/archive/refs/heads/main.zip)，解压后把含有 `SKILL.md` 的目录放到 `~/.codex/skills/cut-director` 或 `~/.claude/skills/cut-director`。重启客户端，附上素材，选一句试试。

**一口气录了好几遍**

```text
用 $cut-director 剪这条口播。重说的地方留最自然、意思最完整的一遍。
保留有意的停顿，给我带字幕的成片和 SRT，标出最值得复听的三个时间点。
```

**刚录完一个产品教程**

```text
用 $cut-director 剪这段录屏。先展示结果，再从第一步开始。
鼠标停稳时再放大，点击后保留反馈。标明跳过的等待，别挡住按钮。
```

**只做封面，保留成片**

```text
用 $cut-director 从这段视频选一张眼神清楚的原帧。
同一张图写两版大字，让陌生人一秒看懂主题和收获。导出 3:4 和 9:16。
```

智能体需要能读取本地素材，并调用转写和视频处理工具。没有逐字时间时，口播只处理有把握的静音。没有可用的渲染工具时，先交付剪辑表或工程。[查看执行条件](references/execution.md)

## 同一帧试两版封面

左边只说“录屏教程”，右边直接点出画中画挡按钮的问题。把照片、色调和取景固定下来，只比较文字。

[![封面编辑器实拍。左稿为录屏教程怎么剪清楚，右稿为画中画放哪才不挡按钮。](assets/cover-demo.jpg)](assets/cover-compare.html)

**可以单独使用。** [保存编辑器 HTML](https://raw.githubusercontent.com/Fangx-AI/cut-director/main/assets/cover-compare.html) 到本机，用浏览器打开。选一张原帧，改两行字，就能导出 1080 × 1440 或 1080 × 1920 的 JPG。照片在本机处理。保存的可编辑副本含原图，请自行保管。

[选帧与文案检查](references/cover-copy.md) · [编辑器源码](assets/cover-compare.html)

## 六种字幕，一句原话

| 普通白字 | 重点高亮 | 半透明底条 |
| :---: | :---: | :---: |
| ![普通白字](assets/subtitle-styles/standard.jpg) | ![重点高亮](assets/subtitle-styles/highlight.jpg) | ![半透明底条](assets/subtitle-styles/box.jpg) |
| **综艺大字** | **极简** | **逐字变色** |
| ![综艺大字](assets/subtitle-styles/variety.jpg) | ![极简](assets/subtitle-styles/minimal.jpg) | ![逐字变色](assets/subtitle-styles/karaoke.jpg) |

默认用普通白字。已经有 SRT，可以直接[换样式](references/subtitle-styles.md)，不用重做转写。逐字变色需要真实的逐字时间。

## 21 种剪辑手法，按问题选

| 观众遇到的问题 | 试哪一招 | 如何检查 |
| --- | --- | --- |
| “刚才点了哪儿？” | 007 页面焦点锁定、021 局部切近 | 操作前看清目标，操作后看清反馈 |
| “前后到底改了什么？” | 014 同构图前后对比 | 两次画面用相同的位置和比例 |
| “讲到哪一步了？” | 011 任务看板、015 演示接力 | 上一镜的结果接上下一镜的输入 |
| “人像挡住操作了。” | 018 讲者让位 | 先标出控件和字幕的位置，再放小窗 |

[**打开完整效果库 →**](references/effects.md) 每一项都列出适用场景、做法和容易出错的地方。前 15 项附历史演示。内置脚本可直接渲染 `focus` 框选、`punch` 切近、`insert` 叠加三类效果。其余手法按指引在现有剪辑或动画工具里完成。

## 自己跑出这段样片

准备 Python 3.10+、FFmpeg（含 libx264 和 AAC）和 ffprobe。在仓库根目录运行，无需 AI 账号、API 密钥或额外的 Python 包。

```sh
python scripts/director.py examples/director.json preview-v1 --render
```

打开 `preview-v1/preview.mp4`。成片为 **8 秒、1280 × 720、25 fps**。`plan.json` 保留原片与成片的时间对应关系，`filters.txt` 记录实际使用的 FFmpeg 滤镜。再跑一次时请换个新的输出目录。

<details>
<summary><b>动手改一刀，看看后面的镜头怎么跟着移动</b></summary>

在 `examples/` 里复制一份 `director.json`，命名为 `recut.json`。把第一段保留范围从 `[0, 2400]` 改为 `[0, 2200]`，再运行下面的命令。只生成计划时不需要 FFmpeg。

```sh
python scripts/director.py examples/recut.json plan-v2
```

打开 `plan-v2/plan.json`，成片缩短到 7.8 秒。画中画的原片起点仍是 4640 毫秒，成片起点从 3840 移到 3640 毫秒。你只改了一处剪点。

[参数说明与限制](references/execution.md) · [时间映射源码](scripts/director.py) · [渲染源码](scripts/director_render.py)

</details>

示例使用模拟录屏、预先制作的日落动画和合成配乐。脚本按 JSON 执行已选定的剪点，语音识别和内容判断由智能体配合相应工具完成。

## 下一条视频，沿用你确认过的剪法

**同一条样片，停在第 4.60 秒。** 左边的初稿挡住了「完成」按钮。右边缩小预览，往下挪，操作和结果就能同时看清。[查看这次返修的坐标和帧号](references/review.md)

![左图预览遮住完成按钮，右图修订后按钮完整可见](assets/placement.jpg)

告诉智能体“教程里的画中画以后避开右边的按钮”。它会把适用条件和修改原因记在项目的 `edit-notes.md`。下次能读取这份记录时，就可以先检查按钮的位置。私人素材和反馈留在本机。

[口播清剪](references/cut.md) · [字幕断句](references/subtitles.md) · [画面与声音](references/directing.md) · [审片与返修](references/review.md) · [方法来源与致谢](references/sources.md)

清剪和字幕还参考了 [cut-video](https://github.com/louisedesadeleer/cut-video) 和 [JJKoubo](https://github.com/darrenli6/JJKoubo)。

## 参与改进

有一刀没剪对？[提一个 Issue](https://github.com/Fangx-AI/cut-director/issues)，写下成片时间、实际效果和你希望保留的内容。用公开样例就能复现的话，请附最小参数，别上传私人原片。

如果 CutDirector 帮你剪完了第一条视频，欢迎点个 Star，让更多创作者发现它。

## 更新与许可

- **2026-12-15**　新增封面双稿编辑器、21 种剪辑手法、时间映射和本地样片渲染。[提交记录](https://github.com/Fangx-AI/cut-director/commits/main/)
- **2026-12-14**　改进逐字字幕计时与输入检查，保护已有字幕文件。

代码采用 [AGPL-3.0-or-later](LICENSES/AGPL-3.0-or-later.txt)，文档与示例素材采用 [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt)。署名 **CutDirector by Fangx-AI**。详见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。
