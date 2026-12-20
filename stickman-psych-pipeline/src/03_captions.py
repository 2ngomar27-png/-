#!/usr/bin/env python3
"""Write Arabic ASS and JSON captions; use local Whisper word times only if cached."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = ROOT / "workspace" / "script.json"
MANIFEST_PATH = ROOT / "workspace" / "voice_manifest.json"
CAPTIONS_PATH = ROOT / "workspace" / "captions.json"
ASS_PATH = ROOT / "workspace" / "captions.ass"


def ass_timestamp(seconds: float) -> str:
    total_cs = max(0, round(seconds * 100))
    hours, rest = divmod(total_cs, 360000)
    minutes, rest = divmod(rest, 6000)
    secs, centiseconds = divmod(rest, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"


def ass_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")


def local_whisper_words(audio_path: Path, cfg: dict[str, Any]) -> tuple[list[dict[str, Any]] | None, str | None]:
    wcfg = cfg["whisper"]
    local_model = ROOT / wcfg["model_path"]
    if not local_model.exists():
        return None, f"Model weights not cached at {local_model.relative_to(ROOT)}; network policy does not allow model downloads from Hugging Face."
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel(str(local_model), device=wcfg["device"], compute_type=wcfg["compute_type"])
        segments, info = model.transcribe(
            str(audio_path), language=wcfg["language"], beam_size=int(wcfg["beam_size"]),
            word_timestamps=True, vad_filter=True,
        )
        words: list[dict[str, Any]] = []
        for segment in segments:
            for word in segment.words or []:
                words.append({"start_seconds": round(float(word.start), 3), "end_seconds": round(float(word.end), 3), "text": word.word.strip()})
        if not words:
            return None, "The local Whisper model returned no word timestamps."
        return words, None
    except Exception as exc:
        return None, f"Local faster-whisper load/transcription failed: {type(exc).__name__}: {exc}"


def main() -> None:
    cfg = yaml.safe_load((ROOT / "config" / "settings.yaml").read_text(encoding="utf-8"))
    script = json.loads(SCRIPT_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    audio = ROOT / manifest["audio_file"]
    words, whisper_error = local_whisper_words(audio, cfg)

    if words:
        events = [{"start_seconds": w["start_seconds"], "end_seconds": w["end_seconds"], "text": w["text"], "kind": "word", "timing_source": "faster-whisper-local"} for w in words]
        timing_method = "faster-whisper local word timestamps"
        whisper_status = "passed_local"
    else:
        events = []
        for entry in manifest["scenes"]:
            events.append({
                "scene_id": entry["scene_id"],
                "start_seconds": entry["start_seconds"],
                "end_seconds": entry["speech_end_seconds"],
                "text": entry["narration_display"],
                "kind": "sentence",
                "timing_source": "measured_sentence_clip_window_not_word_level",
            })
        timing_method = "sentence-level caption windows aligned to measured scene WAVs; word-level transcription unavailable"
        whisper_status = "not_run_model_unavailable" if whisper_error and "not cached" in whisper_error else "failed_local"

    header = [
        "[Script Info]", "ScriptType: v4.00+", "WrapStyle: 2", "ScaledBorderAndShadow: yes",
        "PlayResX: 1920", "PlayResY: 1080", "YCbCr Matrix: TV.601", "",
        "[V4+ Styles]", "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Default,IBM Plex Sans Arabic,54,&H00FFFFFF,&H00395EE6,&H001D3557,&HCC1D3557,1,0,0,0,100,100,0,0,1,2,0,2,96,96,66,1", "",
        "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    dialogues = []
    for event in events:
        text = ass_escape(event["text"])
        # Keep UTF-8 logical Arabic for libass/FriBidi; the Pillow renderer independently shapes and reorders at draw time.
        text = "{\\q2\\an2}" + text
        dialogues.append(
            f"Dialogue: 0,{ass_timestamp(float(event['start_seconds']))},{ass_timestamp(float(event['end_seconds']))},Default,,96,96,66,,{text}"
        )
    ASS_PATH.parent.mkdir(parents=True, exist_ok=True)
    ASS_PATH.write_text("\n".join(header + dialogues) + "\n", encoding="utf-8-sig")
    payload = {
        "schema_version": 1,
        "video_id": script["video_id"],
        "status": whisper_status,
        "timing_method": timing_method,
        "fallback_reason": whisper_error,
        "word_level": bool(words),
        "right_to_left_ass_override": "UTF-8 Arabic remains in logical order for libass/FriBidi; Pillow renderer uses arabic_reshaper then python-bidi",
        "events": events,
        "ass_file": str(ASS_PATH.relative_to(ROOT)),
    }
    CAPTIONS_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Captions: {len(events)} events; status={whisper_status}; method={timing_method}.")
    if whisper_error:
        print(f"Whisper fallback reason: {whisper_error}")
    print(f"Wrote {ASS_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
