<div align="center">

![CutDirector by Fangx-AI](assets/brand-banner.svg)

[中文](README.md) · [Quick start](#quick-start) · [Demo](#render-the-demo) · [Covers](#compare-two-covers)

</div>

# An AI editing skill for demos and talking heads

**“Skip the wait. Zoom in on the button. Show the result in the corner, then take it full screen.”**

Tell Codex or Claude Code how you want the video to look. CutDirector helps your agent turn that request into an editable timeline and render it locally with FFmpeg.

[![A simulated screencast and its edited version play side by side. The edit highlights the input field, skips a wait, shows a sunset in an inset and continues it full screen.](assets/edit-demo-en.gif)](examples/preview.mp4)

<div align="center">

[**Video + audio ↗**](https://raw.githubusercontent.com/Fangx-AI/cut-director/main/examples/preview.mp4) · [Source](examples/screen.mp4) · [Edit plan](examples/director.json)

</div>

The 8.8-second simulated recording on the left becomes an 8-second edit on the right. The sunset is a separate animation included in this repo. Run the same edit locally without an AI account or API key.

## Quick start

In Codex, send this instruction.

```text
$skill-installer install https://github.com/Fangx-AI/cut-director
```

Alternatively, [download the repo](https://github.com/Fangx-AI/cut-director/archive/refs/heads/main.zip). Put the folder containing `SKILL.md` in `~/.codex/skills/cut-director` or `~/.claude/skills/cut-director`. Restart the client, attach a clip and try one of these prompts.

**Clean up a talking head**

```text
Use $cut-director to keep the clearest complete take of each sentence.
Keep intentional pauses. Export the captioned video and an SRT file.
Flag up to three cuts I should listen to, using timestamps in the final edit.
```

**Edit a product walkthrough**

```text
Use $cut-director to open on the result, then walk through the steps.
Zoom after the pointer settles. Keep the feedback visible after each click.
Mark any skipped waiting time. Keep the inset clear of the controls.
```

Your agent needs access to your footage and editing tools. Word-level timestamps are needed to cut retakes precisely. Without them, the agent should only trim confirmed silence. If it cannot render, it should return an edit plan or project. The detailed guides and cover editor interface are in Chinese.

## Render the demo

From the repository root, run the following with Python 3.10+, FFmpeg with libx264 and AAC, and ffprobe on your PATH. No additional Python packages are required.

```sh
python scripts/director.py examples/director.json preview-v1 --render
```

Open `preview-v1/preview.mp4`. Expect **8 seconds, 1280 × 720, 25 fps**. Inspect `plan.json` for source and output timings, and `filters.txt` for the FFmpeg graph. Use a new output directory for each run.

| Output time | What happens | Renderer |
| --- | --- | --- |
| 0.60 s | Dim the area outside the input field | `focus` |
| 2.40 s | Skip 0.8 seconds and cut closer | `punch` |
| 3.84 s | Float in the animation below the button | `insert` |
| 5.52 s | Continue the same animation full screen | `insert` with a 1,680 ms offset |

<details>
<summary><b>Change one cut and watch the later timestamps move</b></summary>

Copy `examples/director.json` to `examples/recut.json`. Change the first keep range from `[0, 2400]` to `[0, 2200]`. Compile the plan without FFmpeg.

```sh
python scripts/director.py examples/recut.json plan-v2
```

The output now runs for 7.8 seconds. The inset still starts at 4,640 ms in the source, but moves from 3,840 to 3,640 ms in the output. The script runs explicit edit decisions. Transcription and take selection happen separately.

[Timeline compiler](scripts/director.py) · [Renderer](scripts/director_render.py) · [Project format](references/execution.md)

</details>

## Keep the button visible

Pause at 4.60 seconds. The first inset hid the confirmation button. The second sits below it. Record the reason in the project's `edit-notes.md` so an agent with access to the file can check for the same problem next time.

![The first picture-in-picture blocks the button. In the revision the button is visible.](assets/placement.jpg)

The [21 editing techniques](references/effects.md) cover attention, timing and transitions. The first 15 link to earlier demos. The bundled renderer implements the three operations above. Other techniques require an editor or animation tools.

## Compare two covers

[Save the offline editor as HTML](https://raw.githubusercontent.com/Fangx-AI/cut-director/main/assets/cover-compare.html) and open it in your browser. Pick a frame, type two headlines, select A or B and export a 1080 × 1440 or 1080 × 1920 JPEG. The editable copy includes the source image. Keep it private.

[![The same frame and crop with two headlines in the Chinese interface](assets/cover-demo.jpg)](assets/cover-compare.html)

## Six caption styles

| Standard | Highlight | Backplate |
| :---: | :---: | :---: |
| ![Standard](assets/subtitle-styles/standard.jpg) | ![Highlight](assets/subtitle-styles/highlight.jpg) | ![Backplate](assets/subtitle-styles/box.jpg) |
| **Pop** | **Minimal** | **Karaoke** |
| ![Pop](assets/subtitle-styles/variety.jpg) | ![Minimal](assets/subtitle-styles/minimal.jpg) | ![Karaoke](assets/subtitle-styles/karaoke.jpg) |

[Convert an existing SRT to ASS](references/subtitle-styles.md) without transcribing again. Karaoke requires real word timings.

## Contribute a reproducible edit

[Open an issue](https://github.com/Fangx-AI/cut-director/issues) with the output timestamp, what happened and what you expected to see or hear. Use a small public example and keep private footage out of the report.

[Editing guide](references/directing.md) · [Review checklist](references/review.md) · [Sources and credits](references/sources.md) · [Commit history](https://github.com/Fangx-AI/cut-director/commits/main/)

## License

Code is licensed under [AGPL-3.0-or-later](LICENSES/AGPL-3.0-or-later.txt). Documentation and example media use [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt). Credit **CutDirector by Fangx-AI**. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
