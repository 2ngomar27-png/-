# Arabic Stickman Psychology Pipeline

A reusable, sandbox-friendly Arabic video pipeline plus a 27-second review sample. The setup and sample are intentionally separate: setup never starts a render, and the full episode remains gated on the user's approval.

## Rebuild a fresh sandbox

From the repository root:

```bash
bash setup.sh
```

The bootstrap uses the committed `stickman-psych-pipeline/requirements-lock.txt` and `stickman-psych-pipeline/package-lock.json`, installs project-local Python and Node dependencies, checks the bundled FFmpeg encoders and tracked Arabic fonts, and builds the local Arabic eSpeak NG fallback only if needed. Python is locked for the tested Python 3.11 runtime. `.venv/`, `node_modules/`, model caches, and transient frames are ignored by Git; the bootstrap recreates them after a reset.

To regenerate **only the review sample** after setup:

```bash
bash stickman-psych-pipeline/scripts/run_review_sample.sh
```

See `stickman-psych-pipeline/README.md` for the provider fallbacks, voice/model limitations, sample files, and detailed pipeline notes.

## Chromium is optional

Chromium/Chrome is a best-effort path for Remotion browser rendering or UI/file inspection—not a substitute for the local FFmpeg binary or the bundled IBM Plex Sans Arabic fonts. Neither the speech nor Pillow/FFmpeg render depends on Chromium. The default setup does not download a browser. To try the optional browser/composition check:

```bash
SANDBOX_CHECK_REMOTION_CHROMIUM=1 bash setup.sh
```

If Chrome download, shared libraries (for example `libnspr4.so`), or the Remotion check fail, setup emits a warning and keeps the local FFmpeg/font path intact. The existing render smoke test still exercises FFmpeg encoding directly.
