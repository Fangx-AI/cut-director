# 方法来源与边界

2026-12-14 核对。按剪辑相关性、能否看清具体做法、可重复性和与现有能力的互补程度选取。包含专业工具、综合项目和针对单个难题的小型 Skill。相同仓库快照计一次。链接固定到查阅时的源文件。此表是方法索引，未对这些项目做横向跑分或逐个安装验证。

| 公开项目和原文 | 吸收的做法 | 在本技能中的用途 |
|---|---|---|
| [browser-use/video-use](https://github.com/browser-use/video-use/blob/43cfc566833548093455c9d4a46bd69913b7e552/SKILL.md) | 转写定位候选，再按需回看画面和多次重录 | 清剪与镜头选择 |
| [real-simple-labs/agentic-video-editing](https://github.com/real-simple-labs/agentic-video-editing/blob/b3ec5ec03b81d48ebb0a9c332832e401fbf1805a/skills/apply-notes/SKILL.md) [补充原文](https://github.com/real-simple-labs/agentic-video-editing/blob/b3ec5ec03b81d48ebb0a9c332832e401fbf1805a/skills/video-qa/SKILL.md) | 分开做文件检查、目视审查与按时间点返修 | 审片记录 |
| [Agentchengfeng/chengfeng-videocut-skills](https://github.com/Agentchengfeng/chengfeng-videocut-skills/blob/a33b43e08c34fa8beeb5e78498e852f4e80975a5/plugins/chengfeng-videocut/skills/chengfeng-cut/SKILL.md) [补充原文](https://github.com/Agentchengfeng/chengfeng-videocut-skills/blob/a33b43e08c34fa8beeb5e78498e852f4e80975a5/plugins/chengfeng-videocut/skills/chengfeng-visual/SKILL.md) | 修字和删词分开记录，视觉提示对齐口播，保留人工更正 | 清剪、时间映射与复盘 |
| [iart-ai/b-roll-skills](https://github.com/iart-ai/b-roll-skills/blob/bcd56742a8a99edaa699a6f7bc5a45922a8ec567/skills/talking-head-b-roll/SKILL.md) | 让说话人、局部图层、整屏解释按内容轮换 | 每拍判断 |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes/blob/f3cf3dc210e4e1a250c553be995f83b8e7723a25/.agents/skills/motion-doctrine/SKILL.md) [补充原文](https://github.com/heygen-com/hyperframes/blob/f3cf3dc210e4e1a250c553be995f83b8e7723a25/skills/hyperframes/SKILL.md) | 用可逐帧定位的统一时间驱动，跨镜保持运动方向 | 引擎选择与转场 |
| [remotion-dev/skills](https://github.com/remotion-dev/skills/blob/95b307d6c8b2de01548b5c8f8a1e396c18c83bbd/skills/remotion-best-practices/SKILL.md) [补充原文](https://github.com/remotion-dev/skills/blob/95b307d6c8b2de01548b5c8f8a1e396c18c83bbd/skills/remotion-best-practices/remotion-markup/sequencing.md) | 区分组合时间、局部帧和媒体裁入点 | 时间换算与图层偏移 |
| [iamaanahmad/agents-video-editing-skills](https://github.com/iamaanahmad/agents-video-editing-skills/blob/46b6dc3e4f8a5e2104d18ac13190d0d8a2fea932/skills/audio-mixing/SKILL.md) [补充原文](https://github.com/iamaanahmad/agents-video-editing-skills/blob/46b6dc3e4f8a5e2104d18ac13190d0d8a2fea932/skills/motion-design-craft/SKILL.md) | 对白优先，音乐闪避，给文字稳定阅读时间 | 混音及效果验收 |
| [AskEditor/ai-video-editing-skills](https://github.com/AskEditor/ai-video-editing-skills/blob/e20000b262fb5f2b7e0e87f9354d44bc00e545ca/SKILL.md) | 先看关键帧再决定是否全片渲染 | 样片检查 |
| [joeseesun/qiaomu-cut-skill](https://github.com/joeseesun/qiaomu-cut-skill/blob/549813500aab9fb89032f2fbe34178a85c43b4f2/SKILL.md) | 每条片选择一个具体创意，复盘修改缘由 | 案例记录 |
| [yangdke/jianying-autoedit-agent](https://github.com/yangdke/jianying-autoedit-agent/blob/cd4417dd82b12141e581406f6830fa7566536892/SKILL.md) | 素材表和时间线相互核对，实际读回保存结果 | 已有工程的交付检查 |
| [jijiutong/ai-visual-director](https://github.com/jijiutong/ai-visual-director/blob/b47f664ca00c50539c5365109e9360f82170972d/sub-skills/storyboard/SKILL.md) | 先明确分镜意图，局部修改只影响有关镜头 | 单镜返修 |
| [melvynx/video-agent-skills](https://github.com/melvynx/video-agent-skills/blob/537c354e2429210a93b0dba8128624556362465a/skills/broll/SKILL.md) [补充原文](https://github.com/melvynx/video-agent-skills/blob/537c354e2429210a93b0dba8128624556362465a/skills/editing/SKILL.md) | 区分可复用素材、已用和被拒素材 | 素材登记 |
| [Barty-Bart/motion-graphics](https://github.com/Barty-Bart/motion-graphics/blob/3d83d987d658601d8a1269eb691622bdcd427335/skills/motion-broll/SKILL.md) [补充原文](https://github.com/Barty-Bart/motion-graphics/blob/3d83d987d658601d8a1269eb691622bdcd427335/skills/sound-effects/SKILL.md) | 以语义词驱动持续变形，声音按事件与实测拍点排布 | 效果 012、019 |
| [sunithvs/video-agent-skill](https://github.com/sunithvs/video-agent-skill/blob/6ccc8f2fdbd177a3306377e866c8724a512bffcb/plugins/video-editor/skills/youtube-editor/SKILL.md) | 长视频先定内容剪辑，再处理画面和交付规格 | 长片流程 |
| [joshcirre/editing-videos](https://github.com/joshcirre/editing-videos/blob/9fcf083d94a6750098c1c72b2ac5ccf71b5b60ac/SKILL.md) | 保留原编辑器的可编辑轨道和手改内容 | 已有工程优先 |
| [WyattBlue/auto-editor](https://github.com/WyattBlue/auto-editor/blob/7f5646c63548b1eefd3fbc6d7b0cf6fd58e6ca0d/skills/auto-editor-export/SKILL.md) [补充原文](https://github.com/WyattBlue/auto-editor/blob/7f5646c63548b1eefd3fbc6d7b0cf6fd58e6ca0d/skills/auto-editor/SKILL.md) | 识别活跃区后留出边界，区分时间线交付与成片 | 清剪与工程记录 |
| [modelscope/FunClip](https://github.com/modelscope/FunClip/blob/a52824bfffa285eccb1a7e5be784d587a40cce77/README.md) | 识别文字回定位到音视频切段 | 转写与剪辑位置 |
| [iCreos/openmontage](https://github.com/iCreos/openmontage/blob/08e2151fa02de28a5d6a312b3d575692bf147ad7/.agents/skills/video-edit/SKILL.md) | 本地合成按交付目标裁切、叠层、导出 | 预演脚本 |

[本项目历史案例](effects.md)另列来源和验证层级。本次对外部项目做方法归纳，脚本、测试和示范素材在本项目中独立编写或生成。没有打包第三方 Skill、依赖、字体、音效库或外部视频。若后续引入实现或素材，逐项核对对应版本、子目录和素材本身的许可、署名与使用范围。不能确定时仅保留链接。
