![Fangxin Cut Skill · a train passes a lighthouse on the coast](assets/showcase/express.gif)

**Fangxin Cut Skill** is the Codex and Claude Code skill I use to edit talking heads and screen recordings. Give it a video and tell it what to cut and what to keep.

[中文](README.md) · [Voice](#talking-head) · [Screen](#screen-recording) · [Motion](#motion-studies) · [Try it](#try-the-edit)

```sh
npx skills add Fangx-AI/fangxin-cut-skill --skill fangxin-cut
```

Choose Codex or Claude Code. Open a new chat, attach a video and try this.

> Use $fangxin-cut. I recorded the intro three times. Keep the last take, including the bit where I crack up.

## Talking head

**“The thing I planned to do this month? I said the same thing last month.”**　[▶ Watch with Mandarin audio · 12.57 s](https://raw.githubusercontent.com/Fangx-AI/fangxin-cut-skill/main/assets/showcase/journal.mp4)

[![Fangxin on camera, then two calendar pages showing the same unchecked task](assets/showcase/journal.jpg)](https://raw.githubusercontent.com/Fangx-AI/fangxin-cut-skill/main/assets/showcase/journal.mp4)

I kept my voice running through this excerpt from my solo business journal. At 6.3 seconds, I cut to a calendar. Flip back a month and there it is again. Same task, both boxes still empty.

I made the calendar for this line, placed it with `insert` and used the [caption script](references/subtitle-styles.md) to highlight “this month” and “last month.”

## Screen recording

**Watch the front of the train as the preview goes full screen.**　[▶ Watch with sound · 7.2 s](https://raw.githubusercontent.com/Fangx-AI/fangxin-cut-skill/main/assets/showcase/coast.mp4)

[![A clip is selected, the play button gets a close-up and a small preview takes over the screen](assets/showcase/preview.gif)](https://raw.githubusercontent.com/Fangx-AI/fangxin-cut-skill/main/assets/showcase/coast.mp4)

> Zoom in where I click and cut the loading delay. Play the clip in the preview window first. When we go full screen, keep the train moving.

The cut removes 0.8 seconds of waiting. The small preview starts at 3.2 seconds and goes full screen at 4.8. Starting the second shot **1.6 seconds into the animation** keeps the train from jumping back.

[Mock recording](examples/clips.mp4) · [Train animation](examples/coast.mp4) · [Edit decisions](examples/coast.json) · [Render it locally](#try-the-edit)

## Motion studies

| 006　Flip each card on cue | 010　Count up to 250 entries |
| :---: | :---: |
| ![Three cards flip in sequence](assets/showcase/flip.gif) | ![Pages stack as the count rises](assets/showcase/counter.gif) |
| **014　Compare two color grades** | **021　Push in on the lighthouse** |
| ![A moving divider compares monochrome and color](assets/showcase/wipe.gif) | ![A close-up of the lighthouse returns to the wide shot](assets/showcase/zoom.gif) |

Four custom studies from the [guide to 21 editing techniques](references/effects.md). The bundled renderer supports focus boxes, punch-ins and overlays. Make animations such as the cards and counter separately, then add them to the timeline.

## One frame, two headlines

The left cover names the subject, “Coastal train edit.” The right tells viewers what they’ll learn, “How do I go full screen without a jump?”

[![The local cover editor compares two headlines over the same lighthouse frame](assets/showcase/compare.jpg)](assets/cover-compare.html)

Save the [cover editor](https://raw.githubusercontent.com/Fangx-AI/fangxin-cut-skill/main/assets/cover-compare.html) as an HTML file and open it locally. Load a frame, compare two headlines and export a 3∶4 or 9∶16 JPG. Images stay on your computer. An editable copy includes the original image.

## Edit your footage

| Try asking | Guide |
| --- | --- |
| I recorded five videos in one file. Split them and check each opening line against its cover. | [Batch edits](references/batch.md) |
| Only the second take says “about five seconds this time.” Keep both qualifiers. | [Choose a take](references/cut.md) |
| I’ve checked the captions. Just highlight the product name. | [Six caption styles](references/subtitle-styles.md) |
| At 1:05, use the previous take and shift the captions to match. | [Revisions](references/review.md) |

Your agent needs access to the footage, transcription and editing tools. Take selection and word-by-word highlighting need reliable word timestamps. With no timings, limit cuts to confirmed silence. If rendering is unavailable, the agent should identify which files still need to be exported.

## Try the edit

[Download the ZIP](https://github.com/Fangx-AI/fangxin-cut-skill/archive/refs/heads/main.zip), extract it and run these commands from the repository root. The mock recording, train animation and score are included. You need Python 3.10+, FFmpeg and ffprobe. No API key is required for this demo.

```sh
python scripts/check_setup.py
python scripts/director.py examples/coast.json preview-coast --render
```

Open `preview-coast/preview.mp4`. Expect 7.2 seconds and 180 frames. You’ll find the cuts in `plan.json` and the filters in `filters.txt`. Use a fresh output directory for each run.

<details>
<summary>Manual installation, migration and more examples</summary>

Rename the extracted folder containing `SKILL.md` to `fangxin-cut` and put it in `~/.codex/skills/` or `~/.claude/skills/`. If you used CutDirector, keep any local edits. The skill checks `~/.fangxin-cut/cover-notes.md` first and still reads `~/.cut-director/cover-notes.md`.

[Sunset demo](examples/preview.mp4) · [Execution guide](references/execution.md) · [Caption breaks](references/subtitles.md) · [Picture and sound](references/directing.md)

</details>

---

**Fangxin**　[My solo business journal](https://github.com/Fangx-AI/fangxin-skills) · [Report an editing issue](https://github.com/Fangx-AI/fangxin-cut-skill/issues)

Thanks to [qiaomu-cut](https://github.com/joeseesun/qiaomu-cut-skill) for inspiring the homepage and demo walkthrough, and to [cut-video](https://github.com/louisedesadeleer/cut-video) and [JJKoubo](https://github.com/darrenli6/JJKoubo) for ideas on rough cuts and captions. [More credits](references/sources.md)

Code uses [AGPL-3.0-or-later](LICENSES/AGPL-3.0-or-later.txt). Documentation and designated examples use [CC BY-SA 4.0](LICENSES/CC-BY-SA-4.0.txt). Retain **CutDirector by Fangx-AI**. The talking-head clip and stills are shown with permission for this showcase only. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
