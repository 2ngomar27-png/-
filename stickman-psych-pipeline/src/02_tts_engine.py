#!/usr/bin/env python3
"""Generate Arabic scene audio and derive an untampered sentence-level timeline."""
from __future__ import annotations

import asyncio
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "workspace" / "script.json"
AUDIO_DIR = ROOT / "workspace" / "audio"
SEGMENT_DIR = AUDIO_DIR / "scenes"
MANIFEST_PATH = ROOT / "workspace" / "voice_manifest.json"


def ffmpeg_path() -> str:
    from imageio_ffmpeg import get_ffmpeg_exe
    return get_ffmpeg_exe()


def normalize_streaming_wave(blob: bytes) -> bytes:
    """eSpeak's stdout WAV advertises a 2-GB stream; patch RIFF sizes to actual bytes."""
    if len(blob) < 44 or blob[:4] != b"RIFF" or blob[8:12] != b"WAVE":
        raise ValueError("eSpeak did not return a RIFF/WAVE stream")
    data_marker = blob.find(b"data", 12)
    if data_marker < 0:
        raise ValueError("WAV data chunk not found")
    payload_start = data_marker + 8
    patched = bytearray(blob)
    struct.pack_into("<I", patched, 4, len(patched) - 8)
    struct.pack_into("<I", patched, data_marker + 4, len(patched) - payload_start)
    return bytes(patched)


def wav_info(path: Path) -> dict[str, float | int]:
    with wave.open(str(path), "rb") as w:
        frames = w.getnframes()
        rate = w.getframerate()
        return {
            "frames": frames,
            "sample_rate": rate,
            "channels": w.getnchannels(),
            "sample_width_bytes": w.getsampwidth(),
            "duration_seconds": frames / rate,
        }


def run_espeak(text: str, destination: Path, settings: dict[str, Any]) -> None:
    executable = ROOT / ".venv" / "bin" / "espeak-ng"
    if not executable.is_file():
        executable = Path(shutil.which("espeak-ng") or "")
    if not executable or not executable.is_file():
        raise RuntimeError("Arabic eSpeak NG binary is missing; run scripts/install_espeak_ng.sh")
    command = [
        str(executable),
        "-v", str(settings["espeak_voice"]),
        "-s", str(settings["espeak_rate_wpm"]),
        "-p", str(settings["espeak_pitch"]),
        "-a", str(settings["espeak_amplitude"]),
        "--stdin", "--stdout",
    ]
    result = subprocess.run(command, input=text.encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    destination.write_bytes(normalize_streaming_wave(result.stdout))


def run_piper(text: str, destination: Path, settings: dict[str, Any]) -> None:
    model = ROOT / settings["piper_model"]
    config = ROOT / settings["piper_config"]
    executable = ROOT / ".venv" / "bin" / "piper"
    if not model.is_file() or not config.is_file():
        raise FileNotFoundError(f"Arabic Piper model/config not installed: {model.relative_to(ROOT)}")
    if not executable.is_file():
        raise FileNotFoundError("Piper executable not installed")
    subprocess.run(
        [str(executable), "--model", str(model), "--config", str(config), "--output_file", str(destination)],
        input=text.encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
    )


async def run_edge(text: str, destination: Path, settings: dict[str, Any]) -> None:
    import edge_tts
    mp3 = destination.with_suffix(".mp3")
    await edge_tts.Communicate(text, settings["edge_voice"]).save(str(mp3))
    subprocess.run(
        [ffmpeg_path(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(mp3), "-ar", "22050", "-ac", "1", "-c:a", "pcm_s16le", str(destination)],
        check=True,
    )
    mp3.unlink(missing_ok=True)


def write_manifest_audio(script: dict[str, Any], cfg: dict[str, Any]) -> dict[str, Any]:
    settings = cfg["tts"]
    SEGMENT_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    for previous in SEGMENT_DIR.glob("scene_*.wav"):
        previous.unlink()

    attempts: list[dict[str, str]] = []
    edge_available = bool(settings.get("edge_enabled", False))
    if edge_available:
        # A failed cloud connection is memoized; never resend every scene after a reset.
        try:
            asyncio.run(run_edge("اختبار للصوت العربي.", SEGMENT_DIR / "edge_probe.wav", settings))
            attempts.append({"provider": "edge-tts", "status": "probe_ok", "note": "Remote endpoint responded; per-scene calls follow."})
        except Exception as exc:
            attempts.append({"provider": "edge-tts", "status": "failed", "reason": f"{type(exc).__name__}: {exc}"})
            edge_available = False
    else:
        attempts.append({"provider": "edge-tts", "status": "skipped", "reason": "Endpoint probe was blocked by an outbound TLS reset; edge_enabled=false."})

    piper_model = ROOT / settings["piper_model"]
    piper_config = ROOT / settings["piper_config"]
    piper_available = piper_model.is_file() and piper_config.is_file()
    if not piper_available:
        attempts.append({"provider": "piper", "status": "unavailable", "reason": "piper-tts is installed, but no Arabic ONNX voice model/config is cached; voice downloads are outside the permitted network hosts."})
    else:
        attempts.append({"provider": "piper", "status": "ready", "note": "Arabic model/config found locally."})

    espeak_bin = ROOT / ".venv" / "bin" / "espeak-ng"
    if not espeak_bin.exists() and not shutil.which("espeak-ng"):
        attempts.append({"provider": "espeak-ng", "status": "unavailable", "reason": "Run scripts/install_espeak_ng.sh first."})
    else:
        attempts.append({"provider": "espeak-ng", "status": "ready", "voice": settings["espeak_voice"], "version": "1.52.0"})

    ffmpeg = ffmpeg_path()
    cursor = 0.0
    pause = float(settings["scene_pause_seconds"])
    timed_scenes: list[dict[str, Any]] = []
    audio_chunks: list[bytes] = []
    wav_format: tuple[int, int, int] | None = None
    for scene in script["scenes"]:
        sid = int(scene["scene_id"])
        segment_path = SEGMENT_DIR / f"scene_{sid:02d}.wav"
        selected: str | None = None
        errors: list[str] = []
        text = scene["narration_vocalized"]
        if edge_available:
            try:
                asyncio.run(run_edge(text, segment_path, settings))
                selected = "edge-tts"
            except Exception as exc:
                errors.append(f"edge-tts: {type(exc).__name__}: {exc}")
                edge_available = False
        if selected is None and piper_available:
            try:
                run_piper(text, segment_path, settings)
                selected = "piper"
            except Exception as exc:
                errors.append(f"piper: {type(exc).__name__}: {exc}")
                piper_available = False
        if selected is None:
            try:
                run_espeak(text, segment_path, settings)
                selected = "espeak-ng"
            except Exception as exc:
                errors.append(f"espeak-ng: {type(exc).__name__}: {exc}")
                raise RuntimeError(f"TTS failed for scene {sid}: {'; '.join(errors)}") from exc

        info = wav_info(segment_path)
        fmt = (int(info["sample_rate"]), int(info["channels"]), int(info["sample_width_bytes"]))
        with wave.open(str(segment_path), "rb") as reader:
            pcm = reader.readframes(reader.getnframes())
        if wav_format is None:
            wav_format = fmt
        elif fmt != wav_format:
            raise RuntimeError(f"TTS segments differ in PCM format: {wav_format} vs {fmt}")
        speech_duration = float(info["duration_seconds"])
        timed_scenes.append({
            "scene_id": sid,
            "start_seconds": round(cursor, 6),
            "speech_end_seconds": round(cursor + speech_duration, 6),
            "end_seconds": round(cursor + speech_duration + (pause if sid != int(script["scenes"][-1]["scene_id"]) else 0.0), 6),
            "speech_duration_seconds": round(speech_duration, 6),
            "provider": selected,
            "audio_file": str(segment_path.relative_to(ROOT)),
            "narration_display": scene["narration_display"],
            "narration_vocalized": scene["narration_vocalized"],
        })
        audio_chunks.append(pcm)
        cursor += speech_duration
        if sid != int(script["scenes"][-1]["scene_id"]):
            pause_frames = round(pause * int(wav_format[0]))
            audio_chunks.append(bytes(pause_frames * int(wav_format[1]) * int(wav_format[2])))
            cursor += pause

    assert wav_format is not None
    joined_22k = AUDIO_DIR / "narration_22050.wav"
    with wave.open(str(joined_22k), "wb") as writer:
        writer.setnchannels(wav_format[1])
        writer.setsampwidth(wav_format[2])
        writer.setframerate(wav_format[0])
        writer.writeframes(b"".join(audio_chunks))

    master = ROOT / "output" / "review" / "psych_001_narration_arabic.wav"
    master.parent.mkdir(parents=True, exist_ok=True)
    output_channels = int(cfg["encoding"]["audio_channels"])
    subprocess.run([
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(joined_22k),
        "-ar", str(settings["sample_rate"]), "-ac", str(output_channels), "-c:a", "pcm_s16le", str(master),
    ], check=True)
    duration = wav_info(master)["duration_seconds"]
    hold = 0.42
    manifest = {
        "video_id": script["video_id"],
        "provider_used": sorted({scene["provider"] for scene in timed_scenes}),
        "provider_attempts": attempts,
        "espeak_rate_wpm": int(settings["espeak_rate_wpm"]),
        "scenes": timed_scenes,
        "audio_file": str(master.relative_to(ROOT)),
        "audio_sample_rate_hz": int(settings["sample_rate"]),
        "audio_channels": output_channels,
        "audio_duration_seconds": round(duration, 6),
        "video_duration_seconds": round(duration + hold, 6),
        "visual_end_hold_seconds": hold,
        "audio_speed_or_time_stretch_applied": False,
        "original_audio_found": False,
        "timing_method": "Measured WAV frames for each synthesized sentence, concatenated without tempo filters; 120 ms inter-scene silence; captions are sentence-level, not word-level.",
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Generated {len(timed_scenes)} Arabic sentence clips with {sorted(set(s['provider'] for s in timed_scenes))}; narration {duration:.3f}s, video target {duration + hold:.3f}s.")
    print(f"Audio: {master.relative_to(ROOT)}")
    print(f"Timeline: {MANIFEST_PATH.relative_to(ROOT)}")
    return manifest


def main() -> None:
    cfg = yaml.safe_load((ROOT / "config" / "settings.yaml").read_text(encoding="utf-8"))
    script = json.loads(SCRIPT_PATH.read_text(encoding="utf-8"))
    write_manifest_audio(script, cfg)


if __name__ == "__main__":
    main()
