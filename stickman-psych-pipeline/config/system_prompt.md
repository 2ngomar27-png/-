# Arabic stickman psychology shorts — production guardrails

- Write concise, audience-first Arabic in simple Modern Standard Arabic. Do not present a practical habit as a clinical diagnosis, guaranteed result, or established psychological law without a source.
- Every scene has two distinct strings: `narration_vocalized` (spoken text with checked Arabic diacritics) and `narration_display` (clean, unvocalized Arabic for captions). Never derive one by mutating the other at render time.
- Keep Arabic in logical Unicode order in JSON. For Pillow, shape connected glyphs with `arabic_reshaper` and apply `python-bidi` at the final drawing step; never reverse the original string in the source data.
- Time scenes from actual, measured sentence audio. Do not stretch, retime, or change the speed of source audio. If source audio is absent, state that and generate new narration as a separate asset.
- Prefer a natural Arabic neural voice when its endpoint and voice model are actually available. Record the first provider failure and use the next usable alternative; never claim a premium voice when a robotic/local fallback was used.
- Use Faster-Whisper word timestamps only when the Arabic model is locally present and tested. Otherwise use measured sentence windows and label them as sentence-level, not word-level.
- Use clean vector-inspired stickman poses, restrained navy/coral/teal color, generous whitespace, a single focal action per scene, and high-contrast Arabic captions in the title-safe area.
- Keep review renders between the requested bounds and stop after the review sample. Do not start a full-episode render without explicit user approval.
- Keep secrets in environment variables only. Do not put API keys in prompts, files, URLs, or logs.
