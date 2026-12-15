---
name: fangxin-cut
description: 方鑫的口播与录屏剪辑 Skill（原 CutDirector）。用于把一次连录拆成多条口播、选重录、剪口误、校字幕、精剪录屏、画中画、焦点标注、配乐与动效、审片返修、选帧和封面大字对照。Use for video editing, splitting a recording into separate clips, selecting takes, captions, screen tutorials, B-roll, motion graphics, edit review and cover design.
---

# Fangxin Cut Skill

口播项目先查当前项目的 `edit-notes.md`。封面偏好先查 `~/.fangxin-cut/cover-notes.md`，没有再读旧路径 `~/.cut-director/cover-notes.md`。只采用与作者和任务相符的确认项。个人反馈与素材仅留本机。

先说清这段要让观众看见、听懂或感受到什么。用素材中的一个时刻作为依据。能直接做的就做，别让用户填写制作表。

## 先选任务

- **一次连录了多条**。按[连录分条](references/batch.md)先划分内容边界，再在每条内选重录。整批共用一次转写。每条独立核对开头、字幕、封面和导出文件。

- **封面、封面大字或同图改稿**。先读[封面选帧、文案与复用](references/cover-copy.md)。检查陌生观众只看一秒能否说出主题和观看价值。保留原稿，在本机用[双稿封面编辑器](assets/cover-compare.html)对照同一原帧上的两版大字。选中后导出 JPG，可编辑副本含原图，留在本机。只改封面时跳过视频剪辑，成片含封面时核对标题、首屏与正片。
- **剪干净、剪口播、只配字幕**。默认自然节奏，按[清剪](references/cut.md)和[字幕](references/subtitles.md)执行。只配字幕不剪画面，只清剪且不要字幕就跳过字幕。没有额外要求时保留原声原画。要美化或强调时再用[六套字幕样式](references/subtitle-styles.md)。
- **精剪、导演版、做成片、配画面**。先读[导演判断与声音](references/directing.md)。口播先完成清剪，其他素材按镜头和主声轨组织。逐段决定保留、补充或切走。需要特效再查[效果库](references/effects.md)，不按固定间隔插入。
- **YouTube 级口播白板动效与一站式精剪**。读[白板与 MG 动效规范](references/whiteboard-motion.md)和[数据契约](references/schemas.md)，复用[暖象牙白板模板](assets/whiteboard-template/whiteboard_editorial.html)，配合 `scripts/transcribe.py`（原生 `whisper-cli` + `takes_packed.md`）、`scripts/analyze_audio.py`（10ms 底噪贴靠）、`scripts/render_chrome_overlay.py`（Chrome RGBA 矢量渲染）、`scripts/gen_lofi_bed.py`（Lo-Fi 底乐）、`scripts/subtitle_pipeline.py`（横竖屏自适应与校对后重对齐）、`scripts/render.py`（4:6 人物让位缓推 + Sidechain 闪避 + Foley 音效 + FCPXML）与 `scripts/qa_check.py`（数值 + Contact Sheet 拼图质检）。
- **照参考学、做一个特效**。先找参考里的触发动作、视线落点、稳定阅读时间和退出方式。按[效果库](references/effects.md)选接近的做法，用自己的素材试最短完整一拍。只要单镜就保留前后剪辑。
- **审片、改一处、记住这种剪法**。按[审片和案例](references/review.md)定位成片时间、回查源素材、局部修改、比较版本。只分析就给判断和证据，不动工程。

## 执行

1. 查本地素材和已有工程，确认分辨率、同步、授权及交付目标。保护原片和用户改过的轨道。外发、上传、付费生成或公开案例须有相应授权。
2. 有口播先收集人名和产品热词，取逐字时间，剪辑、字幕和重音共用同份转写。没有逐字时间就只处理有把握的静音，说明语气词、口误、重录及逐字字幕未处理。不确定就留。纯画面按动作定位。
3. 先定声音和内容，再定画面。只在字间下刀，尽量靠静音，接缝做 20–30 毫秒淡入淡出。原话、顺序含义和限定条件必须保真。图解与引语分开，模拟画面注明性质。
4. 有工程沿用原编辑器。需要本地预演或重算时间，按[执行手册](references/execution.md)使用 [director.py](scripts/director.py) 和[可运行样例](examples/director.json)。没有渲染条件就明确交付物是剪辑表或工程。最终尽量从原素材一次合成，字幕最后叠。
5. 执行相应文档的自检及[成片验收](references/review.md)。区分程序检查、看过的帧、听过的接缝和未验证项。工具成功退出不能证明内容正确。

## 交付

给成片或实际产物路径、时长变化和最多三处值得复听的**成片时间**，优先人声接缝、意思变过的重录、名字与近音词。删除原因、原片与成片时间映射、字幕改动、特效参数和素材来源留在工程旁。只有用户要先审清单才在执行前停下来。有人要求复用时先查本项目已确认案例，再查通用方法。外部方法的溯源见[来源表](references/sources.md)。
