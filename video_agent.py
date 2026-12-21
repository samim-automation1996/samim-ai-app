import os
import json
import shutil
import subprocess
from pathlib import Path

FFMPEG = shutil.which("ffmpeg")
FFPROBE = shutil.which("ffprobe")

MAX_DURATION = 600
MAX_INPUT_SIZE = 200 * 1024 * 1024
MAX_OUTPUT_SIZE = 500 * 1024 * 1024


class VideoAgent:
    def __init__(self):
        if not FFMPEG or not FFPROBE:
            raise RuntimeError("FFmpeg অথবা FFprobe পাওয়া যায়নি")

    def run(self, args):
        result = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=1800
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr[-1500:])
        return result

    def inspect(self, video):
        video = Path(video).resolve()

        if not video.is_file():
            raise ValueError("ভিডিও ফাইল পাওয়া যায়নি")

        if video.stat().st_size > MAX_INPUT_SIZE:
            raise ValueError("ভিডিও ফাইল ২০০ MB-এর বেশি")

        result = self.run([
            FFPROBE, "-v", "error",
            "-show_entries",
            "format=duration,size:stream=codec_type,width,height",
            "-of", "json", str(video)
        ])

        data = json.loads(result.stdout)
        duration = float(data.get("format", {}).get("duration", 0))

        if duration <= 0 or duration > MAX_DURATION:
            raise ValueError("ভিডিওর দৈর্ঘ্য ১০ মিনিটের বেশি বা অবৈধ")

        return data

    def validate_output(self, source, output):
        source = Path(source).resolve()
        output = Path(output).resolve()

        if source == output:
            raise ValueError("মূল ভিডিওর ওপর লেখা যাবে না")

        if output.suffix.lower() != ".mp4":
            raise ValueError("আউটপুট ফাইল MP4 হতে হবে")

        output.parent.mkdir(parents=True, exist_ok=True)
        return source, output

    def check_output(self, output):
        output = Path(output)

        if not output.is_file():
            raise RuntimeError("আউটপুট ভিডিও তৈরি হয়নি")

        if output.stat().st_size > MAX_OUTPUT_SIZE:
            output.unlink(missing_ok=True)
            raise ValueError("আউটপুট ভিডিও ৫০০ MB-এর বেশি")

        return str(output)

    def trim(self, source, output, start, end):
        source, output = self.validate_output(source, output)
        info = self.inspect(source)

        start = float(start)
        end = float(end)
        duration = float(info["format"]["duration"])

        if start < 0 or end <= start or end > duration:
            raise ValueError("ভিডিও কাটার সময় সঠিক নয়")

        self.run([
            FFMPEG, "-y",
            "-i", str(source),
            "-ss", str(start),
            "-t", str(end - start),
            "-map", "0:v:0",
            "-map", "0:a?",
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-crf", "23",
            "-c:a", "aac",
            "-movflags", "+faststart",
            str(output)
        ])

        return self.check_output(output)

    def make_vertical(self, source, output):
        source, output = self.validate_output(source, output)
        self.inspect(source)

        self.run([
            FFMPEG, "-y",
            "-i", str(source),
            "-vf",
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920",
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-crf", "23",
            "-c:a", "aac",
            "-movflags", "+faststart",
            str(output)
        ])

        return self.check_output(output)


    def add_music(self, source, output, music, keep_audio=False):
        source, output = self.validate_output(source, output)
        info = self.inspect(source)
        duration = float(info["format"]["duration"])
        has_audio = any(s.get("codec_type") == "audio" for s in info["streams"])
        cmd = [FFMPEG, "-y", "-i", str(source),
               "-stream_loop", "-1", "-i", str(music)]
        if keep_audio and has_audio:
            cmd += ["-filter_complex",
                    "[1:a]volume=0.25[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]",
                    "-map", "0:v:0", "-map", "[a]"]
        else:
            cmd += ["-map", "0:v:0", "-map", "1:a:0"]
        if source.suffix.lower() in (".mp4", ".mov"):
            cmd += ["-c:v", "copy"]
        else:
            cmd += ["-c:v", "libx264", "-preset", "ultrafast"]
        cmd += ["-c:a", "aac", "-t", str(duration),
                "-movflags", "+faststart", str(output)]
        self.run(cmd)
        return self.check_output(output)


def available_tools():
    return ["inspect", "trim", "make_vertical"]
