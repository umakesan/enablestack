---
name: walkthrough-video
description: Create a narrated MP4 walkthrough of a working app or prototype in a browser, or explain a technical architecture with slides or diagrams.
---

# Walkthrough Video

1. Identify what to show, the audience, the target runtime, and the output directory.
   Default to Edge TTS voice `en-US-AriaNeural` and timed sidecar captions.
2. Run the tool preflight and draft a storyboard using [production.md](references/production.md).
   Give each beat a duration, a visual or browser action, narration, and a pointer to the evidence supporting the claim.
3. Review the script against the evidence before recording and record who reviewed it.
   Use owner review when the calling workflow requires it.
4. Send only synthetic or explicitly approved narration text to Microsoft Edge TTS.
   Keep screenshots, diagrams, evidence, and source documents local.
5. Drive the browser and capture the relevant states for a product walkthrough, or render slides or diagrams for a technical walkthrough.
   Use the production reference to generate narration and timed subtitles and assemble the MP4 with FFmpeg.
6. Check the contact sheet and play the full result with captions enabled.
   Deliver the MP4, captions, transcript, storyboard, contact sheet, manifest, and playback review.
