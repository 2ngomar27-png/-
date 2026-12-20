#!/usr/bin/env python3
"""Small deterministic Arabic RTL and 3-second H.264/AAC smoke tests."""
from __future__ import annotations

import subprocess
import sys
import json
import wave
from array import array
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display
from imageio_ffmpeg import get_ffmpeg_exe

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    script = json.loads((ROOT / "workspace/script.json").read_text(encoding="utf-8"))
    voice = json.loads((ROOT / "workspace/voice_manifest.json").read_text(encoding="utf-8"))
    assert len(script["scenes"]) == len(voice["scenes"]) == 6
    assert all(scene.get("narration_vocalized") and scene.get("narration_display") for scene in script["scenes"])
    assert all(scene["narration_vocalized"] != scene["narration_display"] for scene in script["scenes"])
    assert voice["original_audio_found"] is False and voice["audio_speed_or_time_stretch_applied"] is False
    narration = ROOT / voice["audio_file"]
    with wave.open(str(narration), "rb") as wav:
        assert wav.getframerate() == 48000 and wav.getnchannels() == 1 and wav.getsampwidth() == 2
        duration = wav.getnframes() / wav.getframerate()
        samples = array("h")
        samples.frombytes(wav.readframes(wav.getnframes()))
        peak = max((abs(sample) for sample in samples), default=0)
        rms = int((sum(int(sample) * int(sample) for sample in samples) / max(1, len(samples))) ** 0.5)
    target = duration + float(voice["visual_end_hold_seconds"])
    assert 18 <= target <= 28, f"Narrated review target is {target:.2f}s, outside 18–28s"
    assert peak > 500 and rms > 80, f"Generated speech seems silent (peak={peak}, RMS={rms})"
    print(f"Arabic audio smoke passed: {voice['provider_used']} at {duration:.3f}s; {len(script['scenes'])} separate vocalized/display scenes, no time-stretch.")

    regular = ROOT / "assets/fonts/IBMPlexSansArabic-Regular.ttf"
    bold = ROOT / "assets/fonts/IBMPlexSansArabic-Bold.ttf"
    assert regular.is_file() and bold.is_file(), "Bundled IBM Plex Arabic fonts are missing"

    logical = "هل تبدأ الآن؟"
    reshaped = arabic_reshaper.reshape(logical)
    visual = get_display(reshaped, base_dir="R")
    assert visual != logical, "The RTL shaping pass did not reorder logical Arabic text"
    assert any("\uFB50" <= ch <= "\uFEFF" for ch in reshaped), "No Arabic presentation forms were produced"
    assert visual.startswith("؟"), f"Expected Arabic question punctuation on visual left edge, got {visual!r}"

    qa = ROOT / "workspace/qa"
    qa.mkdir(parents=True, exist_ok=True)
    proof = Image.new("RGB", (1500, 280), "#F5F5F5")
    draw = ImageDraw.Draw(proof)
    f = ImageFont.truetype(str(bold), 76)
    draw.text((1400, 75), visual, fill="#1D3557", font=f, anchor="ra")
    draw.rounded_rectangle((70, 65, 170, 165), radius=42, fill="#E63946")
    proof.save(qa / "rtl-proof.png")
    print(f"RTL smoke passed: logical {logical!r}; connected, visual-order text {visual!r}.")

    out_dir = ROOT / "workspace/smoke"
    out_dir.mkdir(parents=True, exist_ok=True)
    movie = out_dir / "ffmpeg_3s_1920x1080.mp4"
    ffmpeg = get_ffmpeg_exe()
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "color=c=0xF5F5F5:s=1920x1080:r=24:d=3",
        "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=3",
        "-t", "3", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "25", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "64k", "-ar", "48000", "-ac", "1", "-movflags", "+faststart", str(movie),
    ]
    subprocess.run(command, check=True)
    if not movie.is_file() or movie.stat().st_size < 10_000:
        raise RuntimeError("Smoke-test MP4 missing or unexpectedly small")
    decoded = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-i", str(movie), "-f", "null", "-"], capture_output=True, text=True)
    if decoded.returncode:
        raise RuntimeError(f"FFmpeg could not decode its smoke output: {decoded.stderr}")
    try:
        import av
        container = av.open(str(movie))
        streams = {s.type: s for s in container.streams}
        video = streams["video"]
        audio = streams["audio"]
        assert video.codec_context.name == "h264" and video.width == 1920 and video.height == 1080
        assert audio.codec_context.name == "aac"
        duration = float(container.duration / av.time_base)
        container.close()
        if not 2.95 <= duration <= 3.10:
            raise RuntimeError(f"Smoke-test duration is {duration:.3f}s, not approximately 3s")
        print(f"FFmpeg smoke passed: {video.width}x{video.height} H.264 + AAC, {duration:.3f}s; {movie.relative_to(ROOT)}")
    except ImportError:
        print(f"FFmpeg smoke passed: H.264/AAC output decoded; {movie.relative_to(ROOT)} ({movie.stat().st_size} bytes).")


if __name__ == "__main__":
    main()
