import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import walkthrough


class WalkthroughTests(unittest.TestCase):
    def test_unauthorized_narration_stops_before_contacting_tts(self):
        result = subprocess.run(
            [sys.executable, SCRIPTS / "walkthrough.py", "narrate", "missing.json", "unused"],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("--allow-online-tts", result.stderr)

    def test_edge_cues_with_overlapping_end_and_start(self):
        with TemporaryDirectory() as work:
            path = Path(work) / "overlap.srt"
            path.write_text(
                "1\n00:00:00,100 --> 00:00:02,050\nFirst.\n\n"
                "2\n00:00:02,000 --> 00:00:03,000\nSecond.\n",
                encoding="utf-8",
            )
            self.assertEqual(walkthrough.read_cues(path), [
                (100, 2000, "First."),
                (2000, 3000, "Second."),
            ])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
    def test_assemble_still_and_short_clip_with_continuous_caption_timing(self):
        with TemporaryDirectory(prefix="walkthrough test ") as work:
            root = Path(work)
            speech = root / "speech"
            speech.mkdir()
            out = root / "delivery"
            walkthrough.ffmpeg("-f", "lavfi", "-i", "color=red:s=320x180",
                               "-frames:v", "1", "-threads", "1", root / "still.png")
            walkthrough.ffmpeg("-f", "lavfi", "-i", "color=blue:s=320x180:r=25",
                               "-t", "0.32", "-c:v", "libx264", root / "clip.mp4")
            beats = []
            for name, visual in [("first", "still.png"), ("second", "clip.mp4")]:
                walkthrough.ffmpeg("-f", "lavfi", "-i", "sine=duration=0.8",
                                   speech / f"{name}.mp3")
                (speech / f"{name}.srt").write_text(
                    f"1\n00:00:00,100 --> 00:00:00,800\n{name} caption\n",
                    encoding="utf-8",
                )
                beats.append({
                    "id": name, "scene": name, "action": "Show the fixture", "visual": visual,
                    "seconds": 0.5, "evidence": f"fixture:{name}", "narration": f"{name} caption",
                })
            storyboard = root / "storyboard.json"
            walkthrough.write_json(storyboard, {
                "kind": "product", "title": "Test", "audience": "Tests",
                "script_review": "Verified the synthetic fixture", "target_seconds": 1.8,
                "beats": beats,
            })
            subprocess.run(
                [sys.executable, SCRIPTS / "walkthrough.py", "assemble", storyboard, speech, out],
                check=True, capture_output=True,
            )
            manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
            first, second = manifest["beats"]
            self.assertGreaterEqual(first["duration_ms"], 800)
            self.assertEqual(second["start_ms"], first["duration_ms"])
            cues = walkthrough.read_cues(out / "walkthrough.srt")
            self.assertEqual(cues[1], (second["start_ms"] + 100, second["start_ms"] + 800,
                                       "second caption"))
            video = out / "walkthrough.mp4"
            streams = json.loads(subprocess.check_output([
                "ffprobe", "-v", "error", "-show_entries", "stream=codec_name,duration",
                "-of", "json", video,
            ], text=True))["streams"]
            self.assertEqual([stream["codec_name"] for stream in streams], ["h264", "aac"])
            for stream in streams:
                self.assertAlmostEqual(float(stream["duration"]), manifest["duration_ms"] / 1000,
                                       delta=0.04)
            for name, digest in manifest["sha256"].items():
                self.assertEqual(walkthrough.sha256(out / name), digest)
            self.assertTrue((out / "contact.png").is_file())
            self.assertIn("second caption", (out / "transcript.txt").read_text(encoding="utf-8"))
