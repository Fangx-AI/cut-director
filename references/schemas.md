# 数据契约与工作区结构

所有剪辑产物必须落在原始视频同级的 `cut_director_work/` 目录内，原始视频永远只读：

```text
<video_dir>/
├── <source.mp4>                  # 原片，绝不修改
└── cut_director_work/
    ├── project.md                # 会话记忆与决策记录
    ├── probe.json                # 音视频流元数据（分辨率/FPS/VFR/HDR/底噪）
    ├── transcript.json           # 原始词级 verbatim 转写（不可变缓存）
    ├── takes_packed.md           # 短语级压缩视图（给 LLM 阅读，省 90% Token）
    ├── edl.json                  # 确定性剪辑账本（保留段 + 删除记录 + 候选遍次）
    ├── motion_plan.json          # 白板/MG 动效规划（motion 模式）
    ├── motion_assets/            # 渲染好的透明底动效层与可选轻音效
    ├── subtitles.json            # 校对分屏与改动清单
    ├── master.srt                # 成片时间线标准 SRT
    ├── styled.ass                # 烧录用 ASS 样式字幕
    ├── qa/
    │   ├── qa_report.json        # 数值质检 + 三级证据状态
    │   ├── contact_sheet.jpg     # 全片切点 before|after 拼图
    │   └── motion_sub_check.jpg  # 动效中点 + 首尾/最长屏字幕抽帧拼图
    ├── preview.mp4               # 可选 720p 快速预览
    ├── cut.fcpxml                # 可选 NLE 工程导出
    └── final.mp4                 # 最终交付成片
```

## 1. `transcript.json`

```json
{
  "version": 1,
  "source": "/abs/path/source.mp4",
  "engine": "faster-whisper",
  "language": "zh",
  "duration": 142.5,
  "words": [
    {"id": 0, "word": "今天", "start": 0.42, "end": 0.78},
    {"id": 1, "word": "教大家", "start": 0.78, "end": 1.24}
  ]
}
```

## 2. `edl.json`

```json
{
  "version": 1,
  "source": "/abs/path/source.mp4",
  "pace": "natural",
  "fade_ms": 25,
  "keep_segments": [
    {
      "id": "seg_01",
      "source_start": 0.35,
      "source_end": 12.84,
      "output_start": 0.0,
      "output_end": 12.49,
      "seam_risk": "low",
      "note": "开场钩子"
    }
  ],
  "deletions": [
    {
      "type": "retake",
      "source_start": 12.84,
      "source_end": 18.20,
      "text": "刚才那句重来一下……",
      "reason": "第二遍更流畅",
      "alternatives": [{"source_start": 12.84, "source_end": 17.50}]
    }
  ],
  "high_risk_seams": [
    {"output_time": 12.49, "reason": "连读接缝无完全静音，已在 ±60ms 能量谷点下刀"}
  ]
}
```

## 3. `motion_plan.json`

```json
{
  "version": 1,
  "canvas": {"width": 2560, "height": 1440, "fps": 30},
  "sfx": true,
  "overlays": [
    {
      "id": "m01",
      "template": "browser_typing",
      "slot": "left",
      "start": 4.2,
      "end": 11.5,
      "payoff_time": 4.45,
      "data": {
        "title": "Google Search Console",
        "url": "https://yourdomain.com",
        "lines": ["验证所有权", "复制 TXT 记录"],
        "highlight": "TXT"
      }
    }
  ]
}
```

## 4. `subtitles.json`

```json
{
  "version": 1,
  "style": "standard",
  "font": "Microsoft YaHei",
  "screens": [
    {
      "index": 1,
      "start": 0.04,
      "end": 2.35,
      "text": "今天教大家怎么让 Google 收录你的网站",
      "source_word_ids": [0, 1, 2, 3, 4],
      "highlight": "Google 收录"
    }
  ],
  "edits": [
    {"screen": 4, "from": "首页网粘粘贴到", "to": "首页网址粘贴到", "reason": "同音错字"}
  ]
}
```

## 5. `qa_report.json`

```json
{
  "version": 1,
  "verdict": {
    "numerical": "PASS",
    "visual_frame": "PENDING_REVIEW",
    "human_listening": "UNVERIFIED"
  },
  "duration_expected": 95.10,
  "duration_actual": 95.08,
  "av_sync_diff_sec": 0.02,
  "loudness_lufs": -14.2,
  "true_peak_dbtp": -1.4,
  "seam_alerts": [],
  "artifacts": {
    "contact_sheet": "qa/contact_sheet.jpg",
    "motion_sub_check": "qa/motion_sub_check.jpg"
  }
}
```
