![Fangxin Cut Skill · 海边列车驶过灯塔](assets/showcase/express.gif)

**Fangxin Cut Skill** 是我用来剪口播和录屏的 Codex / Claude Code 技能。把视频发给它，告诉它哪段要剪、哪句话得留。

[English](README.en.md) · [口播](#真人口播) · [录屏](#录屏演示) · [动效](#动效选片) · [本地试剪](#本地试剪)

```sh
npx skills add Fangx-AI/fangxin-cut-skill --skill fangxin-cut
```

选 Codex 或 Claude Code，装好后开一个新对话，附上视频，试试这样说。

> 用 $fangxin-cut 剪这条口播。开头我说了三遍，留最后一遍。说完我自己都笑了，那段别剪。

## 真人口播

**“我这个月要做的事，上个月我也说过一遍。”**　[▶ 听原声 · 12.57 秒](https://raw.githubusercontent.com/Fangx-AI/fangxin-cut-skill/main/assets/showcase/journal.mp4)

[![方鑫讲为什么写日报，画面切到两页日历，同一件待办盖上「还没做」](assets/showcase/journal.jpg)](https://raw.githubusercontent.com/Fangx-AI/fangxin-cut-skill/main/assets/showcase/journal.mp4)

剪这段《一人公司纪实》，我把人声从头留到尾。第 6.3 秒，画面从我脸上切到日历。翻回上个月，还是同一件事，两个方框都没打勾。

日历动画为这句话单独制作，用 `insert` 接入口播。[字幕脚本](references/subtitle-styles.md)给“这个月”“上个月”换了颜色。

## 录屏演示

**小窗切到全屏，盯着车头看。**　[▶ 有声版 · 7.2 秒](https://raw.githubusercontent.com/Fangx-AI/fangxin-cut-skill/main/assets/showcase/coast.mp4)

[![模拟录屏中先框选列车素材，再放大播放按钮，小窗里的列车接着驶入全屏](assets/showcase/preview.gif)](https://raw.githubusercontent.com/Fangx-AI/fangxin-cut-skill/main/assets/showcase/coast.mp4)

> 把鼠标点的地方放大。中间等加载那段剪掉。先在小窗里播一会儿，再切全屏，火车别从头开一遍。

原片里剪掉了 0.8 秒等待。小窗从成片第 3.2 秒开始播，到第 4.8 秒切全屏。全屏从动画的 **1.6 秒** 接着播，车头就不会往回跳。

[模拟录屏原片](examples/clips.mp4)　·　[列车动画](examples/coast.mp4)　·　[看剪点和参数](examples/coast.json)　·　[自己跑一遍](#本地试剪)

## 动效选片

| 006　说到哪张，翻哪张 | 010　写过的日志，叠到 250 篇 |
| :---: | :---: |
| ![依次翻开三张卡片](assets/showcase/flip.gif) | ![稿纸叠起，篇数增加](assets/showcase/counter.gif) |
| **014　同一帧，来回看调色** | **021　推近灯塔，再回全景** |
| ![黑白与彩色对比](assets/showcase/wipe.gif) | ![镜头推近灯塔](assets/showcase/zoom.gif) |

这四段是按[剪辑手册里的 21 种手法](references/effects.md)做的动效示例。随仓库提供的渲染脚本能直接框选、局部放大和叠加素材。翻牌、计数等动画要另外制作，再放到时间线上。

## 封面只换一句话

看左边，知道片子里有列车。看右边，知道看完能学会什么。两张用的是同一帧。

[![封面编辑器中对比「海边列车 剪辑拆解」和「小窗变全屏 怎么不跳帧？」](assets/showcase/compare.jpg)](assets/cover-compare.html)

把[封面编辑器](https://raw.githubusercontent.com/Fangx-AI/fangxin-cut-skill/main/assets/cover-compare.html)另存为 HTML，双击打开。选一张原帧，试两版大字，导出 3∶4 或 9∶16 的 JPG。照片在本机处理，保存的可编辑副本也包含原图。

## 剪自己的视频

| 你可以直接说 | 怎么处理 |
| --- | --- |
| 我一口气录了五条，分开导出。每条的第一句话都跟封面对一下。 | [分条与交付核对](references/batch.md) |
| 三遍里只有第二遍说了“这次大概五秒”，这两个限定词得留。 | [选重录](references/cut.md) |
| 字幕已经校过了，只给产品名换个颜色。 | [六种字幕样式](references/subtitle-styles.md) |
| 1 分 05 秒换回上一遍，后面字幕跟着挪。 | [按时间返修](references/review.md) |

智能体需要能读取视频、调用转写和剪辑工具。挑重录、逐字变色需要准确的逐字时间。缺少时间信息时，先处理能确定的静音。只有剪辑计划时，会标明哪些成片还没导出。

## 本地试剪

[下载仓库 ZIP](https://github.com/Fangx-AI/fangxin-cut-skill/archive/refs/heads/main.zip)，解压后在根目录运行。列车样片自带模拟录屏、动画和配乐，用 Python 3.10+、FFmpeg 和 ffprobe 就能剪，无需 API 密钥。

```sh
python scripts/check_setup.py
python scripts/director.py examples/coast.json preview-coast --render
```

打开 `preview-coast/preview.mp4`，应当是 7.2 秒、180 帧。同目录的 `plan.json` 记录剪点，`filters.txt` 记录滤镜。再试一次时换个输出目录。

<details>
<summary>手动安装、旧版迁移和更多示例</summary>

把解压后包含 `SKILL.md` 的目录改名为 `fangxin-cut`，放进 `~/.codex/skills/` 或 `~/.claude/skills/`。原项目名为 CutDirector。请保留自己的改动，新版优先读 `~/.fangxin-cut/cover-notes.md`，也兼容 `~/.cut-director/cover-notes.md`。

[日落样片](examples/preview.mp4) · [执行手册](references/execution.md) · [字幕断句](references/subtitles.md) · [画面与声音](references/directing.md)

</details>

---

**方鑫**　[一人公司纪实](https://github.com/Fangx-AI/fangxin-skills)　·　[反馈剪辑问题](https://github.com/Fangx-AI/fangxin-cut-skill/issues)

感谢向阳乔木的 [qiaomu-cut](https://github.com/joeseesun/qiaomu-cut-skill) 给我的首页和试剪流程带来灵感。清剪和字幕参考了 [cut-video](https://github.com/louisedesadeleer/cut-video) 和 [JJKoubo](https://github.com/darrenli6/JJKoubo)。[更多来源](references/sources.md)

代码采用 [AGPL-3.0-or-later](LICENSES/AGPL-3.0-or-later.txt)，文档及指定示例采用 [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt)，保留原署名 **CutDirector by Fangx-AI**。真人样片和截图仅获准用于本页展示，未授权复用。详见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。
