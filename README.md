# Fangxin Cut Skill

> 我试过一口气录完五条口播。五条都在一个文件里，同一句话要是说了三遍，剪的时候该留哪遍？

**方鑫的口播和录屏剪辑 Skill**，给 Codex、Claude Code 用。把整段素材交给它，按话题拆开、挑重录、校字幕。封面也可以直接从原片里选。

[English](README.en.md) · [安装](#安装) · [看剪辑效果](#录屏怎么剪) · [方鑫的其他工具](https://github.com/Fangx-AI/fangxin-skills)

![Fangxin Cut Skill](assets/brand-banner.svg)

## 最顺的那遍，有时得剪掉

假设你在拍一期 AI 换图实测，录了这三遍。

| 原话示例 | 怎么剪 |
| --- | --- |
| “这个图我用了五……等一下，重来。” | 连同重来口令一起剪掉。 |
| “以后换场景，五秒就搞定。” | 说得很顺，但把一次体验说成了每次都行。 |
| **“我这次换了个场景，大概用了五秒。”** | **留这一遍。** “这次”和“大概”都得留。 |

两遍意思都对，再听哪遍跟下句话接得上，看哪遍没在低头读稿。[挑重录的具体规则](references/cut.md)

## 安装

```sh
npx skills add Fangx-AI/fangxin-cut-skill --skill fangxin-cut
```

选择 Codex 或 Claude Code，装好后开一个新对话。项目原名 CutDirector，安装新版后用 `$fangxin-cut`。已经剪好的视频不用动。

<details>
<summary>手动安装和旧版迁移</summary>

[下载 ZIP](https://github.com/Fangx-AI/fangxin-cut-skill/archive/refs/heads/main.zip)。把解压后含有 `SKILL.md` 的那层目录改名为 `fangxin-cut`，放到 `~/.codex/skills/` 或 `~/.claude/skills/` 下。保留旧版中的个人修改。新版优先读取 `~/.fangxin-cut/cover-notes.md`，也兼容旧的 `~/.cut-director/cover-notes.md`。

</details>

## 你可以直接这样说

**五条录在一起** · [分条方法](references/batch.md)

```text
用 $fangxin-cut 剪这段视频。我一口气录了五条，中间有几次重来。
按内容分开，每条给我 MP4、字幕和封面。导出后对一下第一句话，别把封面配串了。
```

**只改一处** · [按时间返修](references/review.md)

```text
用 $fangxin-cut 看成片 1 分 05 秒。这句话换回上一遍，笑声留着。
后面字幕跟着走，其他地方别动。
```

**只做封面** · [原帧和标题怎么选](references/cover-copy.md)

```text
用 $fangxin-cut 从这条视频里挑一张我看着镜头的画面。
同一张图试两版大字。让第一次刷到的人一眼看懂，这条视频能帮他做什么。
```

剪口播需要智能体能读取素材、调用转写和剪辑工具。没有逐字时间时，只处理有把握的静音。只有剪辑计划、没有渲染条件时，会说明哪些文件还没生成。

## 录屏怎么剪

“等待那段剪掉。点完以后先把结果放右下角，别压住按钮，最后再铺满全屏。”

[![原始模拟录屏与本地渲染结果对比](assets/edit-demo.gif)](examples/preview.mp4)

[看 8 秒有声成片](https://raw.githubusercontent.com/Fangx-AI/fangxin-cut-skill/main/examples/preview.mp4) · [原片](examples/screen.mp4) · [剪辑参数](examples/director.json) · [复现样片](#在本机跑一遍)

**第 4.60 秒，第一版把「完成」挡住了。** 同一帧，左边是初稿，右边缩小了画中画，往下挪了一点。

![同帧对比，右图保留了完成按钮](assets/placement.jpg)

这次返修可以记在项目的 `edit-notes.md` 里。下一条录屏先找按钮在哪，再放画中画。要是按钮换到了右下角，小窗也得换位置。

[21 种剪辑手法](references/effects.md)里，前 15 种附历史演示。配套脚本直接支持框选、局部放大和画面叠加。其余手法给出做法和适用条件，需要配合相应剪辑工具。

## 封面和字幕

[保存封面编辑器](https://raw.githubusercontent.com/Fangx-AI/fangxin-cut-skill/main/assets/cover-compare.html)为 HTML 文件，双击就能用。两稿共用原帧和取景，可导出 3∶4 或 9∶16 的 JPG。照片在本机处理，可编辑副本里也有原图。

[![同一帧，两种标题](assets/cover-demo.jpg)](assets/cover-compare.html)

| 普通白字 | 重点高亮 | 半透明底条 |
| :---: | :---: | :---: |
| ![普通白字](assets/subtitle-styles/standard.jpg) | ![重点高亮](assets/subtitle-styles/highlight.jpg) | ![半透明底条](assets/subtitle-styles/box.jpg) |
| **综艺大字** | **极简** | **逐字变色** |
| ![综艺大字](assets/subtitle-styles/variety.jpg) | ![极简](assets/subtitle-styles/minimal.jpg) | ![逐字变色](assets/subtitle-styles/karaoke.jpg) |

默认用普通白字。已经有 SRT，可以直接[换样式](references/subtitle-styles.md)，不用重做转写。逐字变色需要真实的逐字时间。

## 在本机跑一遍

上面的录屏用模拟界面和预先做好的日落动画演示。下载仓库后，在根目录运行下面两条命令。需要 Python 3.10+、FFmpeg 和 ffprobe，不需要 API 密钥。

```sh
python scripts/check_setup.py
python scripts/director.py examples/director.json preview-v1 --render
```

打开 `preview-v1/preview.mp4`。原片 8.8 秒，省去 0.8 秒等待，成片 8 秒、200 帧。剪点写在 `plan.json`，滤镜写在 `filters.txt`。每次运行换一个新的输出目录。

<details>
<summary>改一个剪点，后面的画面会怎么变？</summary>

在 `examples/` 里复制 `director.json` 为 `recut.json`，把第一段从 `[0, 2400]` 改为 `[0, 2200]`。只算时间不需要 FFmpeg。

```sh
python scripts/director.py examples/recut.json plan-v2
```

查看 `plan-v2/plan.json`。片长变成 7.8 秒，画中画从成片 3.84 秒移到 3.64 秒。脚本执行写好的时间表，选重录和语音识别由智能体配合其他工具完成。

</details>

[执行手册](references/execution.md) · [字幕断句](references/subtitles.md) · [画面与声音](references/directing.md) · [反馈问题](https://github.com/Fangx-AI/fangxin-cut-skill/issues)

## 关于方鑫

我在[《一人公司纪实》](https://github.com/Fangx-AI/fangxin-skills)里写自己做产品、做内容时踩过的坑。剪视频时碰到的问题，就拿到这里一条一条改。

感谢[向阳乔木的 qiaomu-cut](https://github.com/joeseesun/qiaomu-cut-skill)给我的启发，尤其是怎么从一句拍摄需求讲到工程、环境检查和结果验收。清剪和字幕也参考了 [cut-video](https://github.com/louisedesadeleer/cut-video)、[JJKoubo](https://github.com/darrenli6/JJKoubo) 等项目。[更多来源](references/sources.md)

代码采用 [AGPL-3.0-or-later](LICENSES/AGPL-3.0-or-later.txt)，文档和示例素材采用 [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt)。保留原署名 **CutDirector by Fangx-AI**。详见 [LICENSE](LICENSE) 和 [NOTICE](NOTICE)。
