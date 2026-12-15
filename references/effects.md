# 效果库

先匹配任务，再挑一条。用一段参数说明镜头，至少包含原片时间、触发词或动作、素材、目标区域、进出方式、稳定停留、声音、避让区域、退出条件。先做完整一拍，检查首帧、动作峰值、稳定帧和撤场后一帧。

001–015 来自 [CutDirector 旧版](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/PROMPT-LIBRARY.md)。序号链接到原配方，演示链接到原视频。001–009 沿用旧版验证记录，010–015 是旧版本地 Remotion 演示，本轮没有在 ChatCut 重跑。016–021 是新编排的手法。表中只有标明对应算子的部分可直接交给[本地脚本](execution.md)，其余用已有编辑器或动画工程制作。

| 编号和镜头 | 何时用 | 制作与替换 | 退回条件 |
|---|---|---|---|
| [001](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-001-gesture-logo-pop.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/verified-prompts/prompt-001-gesture-logo-pop.mp4) 手势弹标|两侧手势分别介绍对象|逐帧标两次指尖停点，在延长线上放有权使用的透明图。抬手触发，落稳后钉住，收手撤掉|左右镜像先看成片。挡脸或手没指向就改单侧文字 |
| [002](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-002-split-screen-explainer.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/verified-prompts/prompt-002-split-screen-explainer.mp4) 双栏讲解|需要同时看提纲和正文|窄栏只列当前要点，宽栏放对应原文。语义切换时换高亮，正文独立滚动后停稳|竖屏读不清就拆成上下两镜 |
| [003](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-003-brand-mode-comparison.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/verified-prompts/prompt-003-brand-mode-comparison.mp4) 品牌双模式|同一主体有两种工作方式|固定品牌标识和基线，两侧依次展现输入与各自结果，最后同框|并非同条件时取消性能对比 |
| [004](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-004-top-chapter-progress-rail.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/verified-prompts/prompt-004-top-chapter-progress-rail.mp4) 章节导航|长片有可跳转的明确章节|按成片章节起点算段宽，活动章保留全称，过短段只留刻度。重剪重算|遮住教程顶栏就下移或只在换章时显示 |
| [005](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-005-diagonal-card-waterfall.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/verified-prompts/prompt-005-diagonal-card-waterfall.mp4) 斜向瀑布墙|展示多份真实作品的广度|统一缩略图比例，错开列起点，沿一条斜线移动，最后减速停在主图|素材少就只展示主图，禁止复制充数量 |
| [006](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-006-editable-three-card-flip.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/verified-prompts/prompt-006-editable-three-card-flip.mp4) 三卡翻面|三组一一对应的问题和答案|正反各三面，在转过 90° 时切换卡面，背面补反向旋转。按提及顺序翻，读完再动|信息多改成逐页，检查反字和穿帮 |
| [007](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-007-hd-page-focus-lock.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/verified-prompts/prompt-007-hd-page-focus-lock.mp4) 页面焦点锁定|控件很小或输入位置难找|实录作底，目标停稳后按控件外沿留边，压暗外部，点击后撤框。可用 focus|页面滚动或弹窗遮挡就分段重定框 |
| [008](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-008-real-image-deck-hero.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/verified-prompts/prompt-008-real-image-deck-hero.mp4) 图组落主卡|从候选里挑一项|先选主图，次图错开入场，主图最后在原视线位置展开。内容边缘留白|需要逐张检查时改顺序展示 |
| [009](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-009-input-feedback-result.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/verified-prompts/prompt-009-input-feedback-result.mp4) 输入、反馈、结果|要解释操作为何有效|原始输入可读一拍，动作发生后给真实反馈，最后锁定结果。模拟演示显式标记|没有中间证据时说清省略，不能编造运行状态 |
| [010](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-010-three-stage-count-hook.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/prompt-examples/prompt-010-three-stage-count-hook.mp4) 三段式数字片头|有可信的范围、变化与落点|先给量级，再给参照，最后定格目标数与单位。数字等宽，原始来源随镜保存|缺时间范围或口径就保留原话 |
| [011](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-011-task-board-progression.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/prompt-examples/prompt-011-task-board-progression.mp4) 任务看板|一个对象在多个状态间流动|同一卡片按事件从待办移至进行中再到完成，其他卡片为它让位|只做到一半就停在当前列 |
| [012](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-012-semantic-audio-accent.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/prompt-examples/prompt-012.mp4) 语义重音落拍|话意和配乐同时转折|标记关键音节、最近强拍和视觉着陆帧。动作先起，落稳时碰拍|错拍优先移动音乐，不挤压咬字 |
| [013](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-013-incremental-payoff.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/prompt-examples/prompt-013.mp4) 短句累积|数个短句共同导向结论|沿同一左边界逐句增加，读过的降低对比，最后一句停稳后一起退|无法一眼扫完就只留当句 |
| [014](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-014-matched-before-after.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/prompt-examples/prompt-014.mp4) 同构图前后对比|需要看同一局部的差别|找两个共同锚点配准尺度和位置，先看原图，按变化切换，最后短暂切回|机位或条件不同改为带说明的并列 |
| [015](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/references/prompt-015-demo-relay.md) [演示](https://github.com/Fangx-AI/fangxin-cut-skill/blob/d9d2673c4c1c0176c310b263cfdf81745ac0d67c/assets/prompt-examples/prompt-015.mp4) 演示接力|多段操作有明确交接物|上一镜以产物收尾，下一镜从同一产物开场，保持光标方向，末尾留完整结果|不同任务不能剪成一次执行 |
| 016 声桥换场|讲解转到实录|先保留说话声，在动词落点切到动作，环境声短交叉，回人时对齐嘴型|说话者身份不明先给人脸 |
| 017 动作匹配切|跨场景仍是同一动作|标记接触帧，两侧对齐动作轴、大小与速度，跨帧只保留一次触碰|反向或速度差大就切全景 |
| 018 讲者让位|画面从人物转向证据|先测字幕与关键区域。将静音的辅机位放空侧，保持主声轨唯一，结果出现时退出。可用 insert|两侧均有信息时回全屏交替 |
| 019 关键词变形|一个概念发展成关系图|从原句抽一个真实词，复制为解释层，沿词的基线展开连线，再落到下一对象|字幕层保持稳定，术语不确定时不变形 |
| 020 前景遮挡转场|真实物体已扫过镜头|用连续帧描出运动边界，借遮挡揭开下一镜，保持运动方向和边缘模糊|边缘跟踪漂移就切在遮挡最满的一帧 |
| 021 同源局部切近|演示细节只在局部变化|匹配画幅比例，目标靠近原视线位置，短暂停稳，操作结束恢复全景。可用 punch|放大暴露模糊或隐藏下个入口就改外框 |

## 怎样让动效有用

- 先画稳定帧。从最终位置向前设计入场。30 fps 下可先试 4–8 帧快速反馈、8–14 帧面板进入，按时长换算其他帧率。进入减速，退出略短。只有具备重量和弹性的物件才回弹。
- 同一时间只让一个主体抢视线。错开 2–4 帧可以表达次序，不要让所有元素永远漂浮。上个镜头结束的对象、方向或色块可以接任下个镜头的起点。
- 文字按最终字号和手机尺寸实际读完。重点词精确匹配原话。跟踪标记要检查遮挡前后，丢失时淡出或重新定位。抠像在黑白底各查一次边缘。
- 视觉落点优先于音效堆叠。遮掉特效再看一次，原片更清楚就用原片。在同一段做强弱版时固定声音、节奏和构图，只改一个变量。
