# Walkthrough production

## Prepare the run

Use Python 3.11 or later, FFmpeg with `libx264`, and its companion `ffprobe`.
Install `edge-tts` for online narration, for example with `pipx install edge-tts`.
For a browser capture, have a working `chrome-devtools-axi` or Playwright installation with Chromium.
Use `--browser-driver` to supply a different driver executable or a project-local Playwright executable.
Slide exports that do not use a browser need no browser driver.
Preflight checks executable availability and encoders, so also open the demo or first slide as a capture smoke test.

Set `WALKTHROUGH` to the installed skill directory and use a local output workspace.

```bash
python3 "$WALKTHROUGH/scripts/walkthrough.py" preflight --kind product
python3 "$WALKTHROUGH/scripts/walkthrough.py" preflight --kind technical
```

Add `--local-narration` to preflight when using supplied recordings.
Use `--browser-driver chrome-devtools-axi` with the technical preflight when rendering slides in Chrome.

## Storyboard and script review

Save the storyboard as JSON and order `beats` by playback order.
Use a stable, unique lowercase beat ID containing only letters, digits, and hyphens.
A scene may have multiple beats that use the same visual.
Use short spoken sentences and split a beat if a cue would cover too much of the frame or be hard to read.
Point each beat to the exact scenario, UI state, diagram section, decision ID, or source path and revision that backs up the narration.
Review the storyboard against the intended audience, runtime, and evidence.
Record the reviewer and what they checked in `script_review` before running narration or assembly.

```json
{
  "title": "Library returns",
  "kind": "technical",
  "audience": "Engineering and product reviewers",
  "target_seconds": 210,
  "voice": "en-US-AriaNeural",
  "captions": true,
  "script_review": "Author verified this fictional example against the design.",
  "beats": [
    {
      "id": "return",
      "scene": "Record the return",
      "seconds": 8,
      "action": "Highlight the write from the return service to the loan ledger.",
      "visual": "slides/return.png",
      "narration": "The return service records the loan status and receipt in one transaction.",
      "evidence": "design.md#return-ledger, decision ADR-002"
    }
  ]
}
```

The `voice` and `captions` fields are optional and default to the values shown.
The `visual` path is relative to the input storyboard directory unless it is absolute.
Use PNG or JPEG for stills, or video files readable by FFmpeg for motion.

## Product capture

Drive the actual scenario against a local prototype or an approved test environment with synthetic data.
Use a named browser session or an isolated browser context and start each scenario from a known fixture.
Wait for the intended visible state after each action.
Capture one screenshot per beat for a sequence of settled states.
When motion is necessary to explain an action, record the viewport using the browser driver's recording support, such as Playwright context video, and trim the clip to that beat.
Use desktop and phone captures when both views matter to the audience.
Keep browser chrome, notifications, credentials, and unrelated windows outside the recording.
Label simulated interactions as prototype behavior.

With `chrome-devtools-axi`, open the demo, set the viewport, drive the reviewed actions, and save the corresponding image for each beat.

```bash
export CHROME_DEVTOOLS_AXI_SESSION=walkthrough-demo
chrome-devtools-axi open http://127.0.0.1:3000
chrome-devtools-axi emulate --viewport 1280x720x1
chrome-devtools-axi snapshot
# Use click or fill with the element IDs from the snapshot, then verify the resulting state.
chrome-devtools-axi screenshot visuals/return.png
```

## Technical slides or diagrams

For an architecture review, aim for 3–4 minutes and about five slides or diagrams following one business scenario.
Show the goal, the system boundary and request path, state ownership, the design decision and its trade-off, and the resulting behavior or open risks.
Distinguish planned behavior from observations and cite evidence by decision ID or path and revision.
When used in a gated design workflow, record after Architect and bring the video and storyboard to Gate A alongside the underlying design evidence.
Refresh affected beats when the design materially changes.
Use 16:9 exports when possible, make labels readable on a phone, and leave space for captions at the bottom.
Export PNGs from the slide or diagram tool, or render HTML slides by taking viewport screenshots in a browser.

## Synthesize and assemble

Online Edge TTS receives the reviewed narration text and voice choice.
Use `--allow-online-tts` only after confirming all narration is synthetic or explicitly approved for sending to that service and any calling-workflow approval is recorded.
The narrator sends each beat's `narration` field separately with `edge-tts --write-media` and `--write-subtitles`.
It saves one MP3 and timed SRT per beat without sending the storyboard, evidence, or visuals.
When online synthesis is out of scope, use locally recorded `<beat-id>.mp3` files with matching per-beat `<beat-id>.srt` cues timed against each recording.
If captions were explicitly disabled in the storyboard, local recordings need no SRT files.
Use fresh directory names for the generated narration and delivery.

```bash
python3 "$WALKTHROUGH/scripts/walkthrough.py" narrate storyboard.json narration --allow-online-tts
python3 "$WALKTHROUGH/scripts/walkthrough.py" assemble storyboard.json narration delivery
```

FFmpeg normalizes visuals to 1280×720 and assembles an H.264/AAC MP4.
Each beat lasts at least its planned duration and extends when necessary to fit its narration or captions.
A short clip holds its last frame, and a longer clip is trimmed to the beat.
Assembly offsets each cue onto the final timeline and saves `walkthrough.srt` beside `walkthrough.mp4` by default.
Open the MP4 with the SRT loaded in a player that supports sidecar captions.
Package the two together when delivering a captioned video.

## Review and deliver

Compare the contact sheet with the manifest in reading order, from left to right and top to bottom.
There is one frame per beat.
Play the entire MP4 with audio and captions and verify that scene changes, cue timing, legibility, pronunciation, and spoken claims match the storyboard.
Check the measured runtime against the target and revise the script or scene lengths if needed.
The automatic decode check during assembly catches stream errors.
Record the visual and listening review in `playback-review.txt` with reviewer, date, video SHA-256 from the manifest, checks performed, and any open issues.
Keep the input visuals and per-beat audio and cues for revision.
Deliver the finished MP4, SRT when enabled, transcript, storyboard, contact sheet, manifest, and playback review.
The manifest maps scenes to their timing and evidence and identifies the delivered media and supporting files by SHA-256.
