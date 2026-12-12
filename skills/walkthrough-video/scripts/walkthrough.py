#!/usr/bin/env python3
"""Synthesize reviewed narration and assemble local walkthrough media."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
import textwrap


DEFAULT_VOICE = "en-US-AriaNeural"
FRAME_MS = 40
STAMP = r"\d{2,}:\d{2}:\d{2},\d{3}"
BEAT_ID = r"[a-z0-9][a-z0-9-]*"


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def ffmpeg(*args, **kwargs):
    run("ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", *args, **kwargs)


def preflight(args):
    tools = ["ffmpeg", "ffprobe"]
    if not args.local_narration:
        tools.append("edge-tts")
    if args.kind == "product" or args.browser_driver:
        driver = args.browser_driver or next(
            (name for name in ("chrome-devtools-axi", "playwright") if shutil.which(name)),
            "chrome-devtools-axi or playwright",
        )
        tools.append(driver)
    missing = [tool for tool in tools if not shutil.which(tool)]
    if missing:
        raise ValueError("missing tools: " + ", ".join(missing))
    encoders = subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"], text=True)
    if not {"libx264", "aac", "png"} <= set(encoders.split()):
        raise ValueError("FFmpeg must include the libx264, aac and png encoders")
    print("Walkthrough tools ready:", ", ".join(tools))


def required_text(record, key):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be nonempty text")
    return value.strip()


def positive_seconds(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def load_storyboard(path):
    story = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(story, dict) or story.get("kind") not in ("product", "technical"):
        raise ValueError("kind must be product or technical")
    for key in ("title", "audience", "script_review"):
        required_text(story, key)
    if not positive_seconds(story.get("target_seconds")):
        raise ValueError("target_seconds must be positive")
    story.setdefault("voice", DEFAULT_VOICE)
    required_text(story, "voice")
    story.setdefault("captions", True)
    if type(story["captions"]) is not bool:
        raise ValueError("captions must be true or false")
    beats = story.get("beats")
    if not isinstance(beats, list) or not beats:
        raise ValueError("beats must be a nonempty array")
    seen = set()
    for beat in beats:
        if not isinstance(beat, dict):
            raise ValueError("each beat must be an object")
        beat_id = required_text(beat, "id")
        if beat_id != beat["id"] or not re.fullmatch(BEAT_ID, beat_id) or beat_id in seen:
            raise ValueError(f"invalid or repeated beat id: {beat_id!r}")
        seen.add(beat_id)
        for key in ("scene", "action", "visual", "narration", "evidence"):
            required_text(beat, key)
        if not positive_seconds(beat.get("seconds")):
            raise ValueError(f"{beat_id}: seconds must be positive")
    return story


@contextmanager
def new_directory(destination):
    """Publish a complete set of files only when the stage succeeds."""
    if destination.exists():
        raise ValueError(f"choose a new output directory: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as work:
        staged = Path(work) / "output"
        staged.mkdir()
        yield staged
        staged.rename(destination)


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def narration_id(story):
    script = [story["voice"], [(beat["id"], beat["narration"]) for beat in story["beats"]]]
    return hashlib.sha256(json.dumps(script).encode("utf-8")).hexdigest()


def narrate(args):
    if not args.allow_online_tts:
        raise ValueError("confirm the reviewed narration is synthetic or cleared for Microsoft Edge TTS "
                         "with --allow-online-tts")
    story = load_storyboard(args.storyboard)
    with new_directory(args.output) as out:
        text_file = out.parent / "speech.txt"
        for beat in story["beats"]:
            stem = out / beat["id"]
            text_file.write_text(beat["narration"], encoding="utf-8")
            run("edge-tts", "--voice", story["voice"], "--file", str(text_file),
                "--write-media", str(stem.with_suffix(".mp3")),
                "--write-subtitles", str(stem.with_suffix(".srt")), timeout=60)
        write_json(out / "narration.json", {"voice": story["voice"], "script_sha256": narration_id(story)})


def timestamp_ms(stamp):
    hours, minutes, seconds, millis = map(int, re.split(r"[:,]", stamp))
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + millis


def srt_time(milliseconds):
    seconds, millis = divmod(milliseconds, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"


def read_cues(path):
    text = path.read_text(encoding="utf-8-sig").strip()
    cues = []
    for block in re.split(r"\n\s*\n", text):
        lines = block.splitlines()
        timing = re.fullmatch(rf"({STAMP})\s+-->\s+({STAMP})", lines[1]) if len(lines) >= 3 else None
        if not timing or not lines[0].isdigit():
            raise ValueError(f"invalid subtitle block in {path}")
        start, end = map(timestamp_ms, timing.groups())
        if start >= end or (cues and start <= cues[-1][0]):
            raise ValueError(f"invalid subtitle timing in {path}")
        if cues and start < cues[-1][1]:
            previous_start, _, previous_text = cues[-1]
            cues[-1] = (previous_start, start, previous_text)
        caption = textwrap.fill(" ".join(lines[2:]), width=44, break_long_words=False)
        cues.append((start, end, caption))
    return cues


def audio_seconds(path):
    duration = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        text=True,
    )
    value = float(duration)
    if not positive_seconds(value):
        raise ValueError(f"invalid audio duration: {path}")
    return value


def beat_duration_ms(planned, audio, cues):
    minimum = max(planned * 1000, audio * 1000, cues[-1][1] if cues else 0)
    return math.ceil(minimum / FRAME_MS) * FRAME_MS


def make_segment(visual, audio, duration_ms, destination):
    duration = str(duration_ms / 1000)
    filters = (
        "fps=25,scale=1280:720:force_original_aspect_ratio=decrease:force_divisible_by=2,"
        "pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,format=yuv420p,"
        f"tpad=stop_mode=clone:stop_duration={duration}"
    )
    input_options = ["-loop", "1", "-framerate", "25"] if visual.suffix.lower() in {
        ".png", ".jpg", ".jpeg"
    } else []
    ffmpeg(*input_options, "-i", visual, "-i", audio,
           "-map", "0:v:0", "-map", "1:a:0", "-vf", filters, "-af", "apad",
           "-t", duration, "-c:v", "libx264", "-preset", "fast", "-crf", "20",
           "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "1", destination)


def make_contact_sheet(video, timeline, work, destination):
    for index, beat in enumerate(timeline):
        middle = (beat["start_ms"] + beat["duration_ms"] // 2) / 1000
        ffmpeg("-ss", str(middle), "-i", video, "-vf", "scale=384:216",
               "-frames:v", "1", work / f"frame-{index:04}.png")
    columns = min(3, len(timeline))
    rows = math.ceil(len(timeline) / columns)
    ffmpeg("-start_number", "0", "-i", work / "frame-%04d.png",
           "-vf", f"tile={columns}x{rows}:padding=8:margin=8",
           "-frames:v", "1", destination)


def assemble(args):
    story = load_storyboard(args.storyboard)
    narration = args.narration.resolve()
    receipt = narration / "narration.json"
    source = "local recordings"
    if receipt.exists():
        if json.loads(receipt.read_text(encoding="utf-8"))["script_sha256"] != narration_id(story):
            raise ValueError("narration is stale: synthesize again for the edited script or voice")
        source = f"edge-tts ({story['voice']})"
    with new_directory(args.output) as out:
        work = out.parent
        timeline, subtitles, segments = [], [], []
        offset = 0
        for index, beat in enumerate(story["beats"]):
            stem = narration / beat["id"]
            audio = stem.with_suffix(".mp3")
            visual = (args.storyboard.parent / beat["visual"]).resolve()
            cues = read_cues(stem.with_suffix(".srt")) if story["captions"] else []
            duration = beat_duration_ms(beat["seconds"], audio_seconds(audio), cues)
            segment = f"beat-{index:04}.mkv"
            make_segment(visual, audio, duration, work / segment)
            segments.append(f"file {segment}\nduration {duration / 1000:.3f}\n")
            timeline.append({"id": beat["id"], "scene": beat["scene"], "start_ms": offset,
                             "duration_ms": duration, "evidence": beat["evidence"]})
            subtitles.extend((offset + start, offset + end, caption) for start, end, caption in cues)
            offset += duration

        concat = work / "concat.txt"
        concat.write_text("".join(segments), encoding="utf-8")
        video = out / "walkthrough.mp4"
        ffmpeg("-f", "concat", "-i", concat, "-c:v", "copy",
               "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", video)
        ffmpeg("-xerror", "-i", video, "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-")
        make_contact_sheet(video, timeline, work, out / "contact.png")
        if story["captions"]:
            srt = "".join(f"{n}\n{srt_time(start)} --> {srt_time(end)}\n{caption}\n\n"
                          for n, (start, end, caption) in enumerate(subtitles, 1))
            (out / "walkthrough.srt").write_text(srt, encoding="utf-8")
        transcript = [story["title"], ""]
        for beat, timing in zip(story["beats"], timeline):
            transcript.extend([f"{srt_time(timing['start_ms'])}  {beat['scene']} ({beat['id']})",
                               beat["narration"], ""])
        (out / "transcript.txt").write_text("\n".join(transcript), encoding="utf-8")
        write_json(out / "storyboard.json", story)
        outputs = {path.name: sha256(path) for path in sorted(out.iterdir())}
        write_json(out / "manifest.json", {
            "kind": story["kind"], "target_seconds": story["target_seconds"],
            "duration_ms": offset, "narration": source, "beats": timeline, "sha256": outputs,
        })
    print(f"Rendered {offset / 1000:.2f}s to {args.output}. Review contact.png and play the full MP4.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("preflight")
    check.add_argument("--kind", required=True, choices=["product", "technical"])
    check.add_argument("--browser-driver", help="browser driver executable name or path")
    check.add_argument("--local-narration", action="store_true")
    speech = commands.add_parser("narrate")
    speech.add_argument("storyboard", type=Path)
    speech.add_argument("output", type=Path)
    speech.add_argument("--allow-online-tts", action="store_true")
    render = commands.add_parser("assemble")
    render.add_argument("storyboard", type=Path)
    render.add_argument("narration", type=Path)
    render.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        {"preflight": preflight, "narrate": narrate, "assemble": assemble}[args.command](args)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        parser.exit(1, f"walkthrough: {error}\n")


if __name__ == "__main__":
    main()
