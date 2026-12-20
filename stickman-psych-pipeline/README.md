# Arabic Stickman Psychology Review Pipeline

This checkout builds **one 18–28 second 1920×1080 review sample** about the two-minute rule. It is deliberately configured to stop at the sample; it does **not** render a full episode or a Shorts cut.

## What is installed

- Project-local Python virtualenv and Python media/Arabic packages are specified by `requirements.txt`.
- Node/Remotion packages are pinned in `package.json` / `package-lock.json`; the React scene and entrypoint are under `src/remotion-*.tsx`.
- IBM Plex Sans Arabic Regular/Bold and the upstream OFL license are in `assets/fonts/`.
- `imageio-ffmpeg` supplies the tested FFmpeg binary when the host has no system FFmpeg.
- `scripts/install_espeak_ng.sh` reproducibly builds Arabic eSpeak NG 1.52.0 into `.venv` from its GitHub source archive.

## Re-run in a fresh sandbox

From the repository root, run `bash setup.sh`. It uses the checked-in `requirements-lock.txt` and `package-lock.json`, recreates `.venv/` and `node_modules/`, verifies the local Arabic fonts and bundled FFmpeg, and installs/builds eSpeak NG only when it is missing. It does not render a video.

To regenerate only the review sample afterwards, run `bash stickman-psych-pipeline/scripts/run_review_sample.sh`. For a project-local bootstrap, run `bash setup.sh` from this directory.

The final deliverables are `output/review/psych_001_review_1920x1080.mp4`, `output/review/psych_001_review_contact_sheet.jpg`, and the separate `output/review/psych_001_narration_arabic.wav`. `workspace/script.json` keeps `narration_vocalized` (spoken, vocalized text) and `narration_display` (clean, unvocalized display text) separate. The voice manifest records actual WAV durations and scene boundaries.

## Tool/fallback record

1. **Arabic voice:** `edge-tts` is installed, but its test connection to `speech.platform.bing.com:443` was reset. `piper-tts` is installed, but there is no Arabic ONNX voice model/config in this checkout; the weights are not available from the network hosts permitted in this run. The smoke/review sample therefore uses the locally built Arabic eSpeak NG voice. It works offline but sounds noticeably more synthetic than a neural voice; the report does not label it premium. If a better voice is required, enable a reachable Edge voice endpoint or provide an Arabic Piper model, or add a provider adapter using a preconfigured API key environment variable. No credentials are embedded here.
2. **Transcription:** Faster-Whisper is installed but its tiny Arabic model is not cached. The network policy does not permit model downloads from Hugging Face. Captions fall back to sentence-level windows measured from each generated WAV clip; they are not falsely described as word timestamps. The `.ass` file and JSON note that limitation.
3. **Arabic graphics:** The bundled IBM Plex Sans Arabic fonts, `arabic-reshaper`, and `python-bidi` are tested together. Source strings stay in logical order; shaping and visual BiDi reordering happen only when drawing. The RTL smoke proof is written to ignored `workspace/qa/rtl-proof.png`.
4. **Remotion/browser:** Remotion and its renderer/CLI are installed and a portable composition is included. `remotion browser ensure` could not fetch Chrome Headless Shell from `remotion.media` because outbound TLS was reset. This checkout therefore renders with the tested Pillow scene renderer and the `imageio-ffmpeg` FFmpeg binary. The three-second smoke MP4 is an ignored QA artifact. Chromium is optional and best-effort for Remotion/UI/file inspection only; setup does not download it by default, and it never replaces the local FFmpeg binary or bundled Arabic fonts.
5. **Original audio:** No original narration/audio was found in the current Git checkout. No original audio was retimed, stretched, or overwritten; the generated voice remains a separate new asset.

## Guardrails

- Sentence timing is measured from WAV frames. No `atempo` filter or time-stretch is applied.
- Arabic display and spoken text are separate fields. Scene-level caption windows are the stated transcription fallback.
- `config/settings.yaml` explicitly disables full-episode rendering. The review render script produces one sample only.
- The eSpeak fallback is serviceable for proving the audio/render pipeline but should be replaced with a neural Arabic voice before premium publication if the user wants that voice quality.
