#!/usr/bin/env python3
"""Create a short, carefully vocalized Arabic review script for the two-minute rule."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "workspace" / "script.json"

SCRIPT = {
    "schema_version": 1,
    "video_id": "psych_001_review",
    "title": "قاعدة الدقيقتين لكسر التسويف",
    "language_style": "فصحى مبسطة",
    "source_note": "Review sample based on the two-minute-rule video idea in the provided stickman mindset brief.",
    "timing_note": "Scene timings are generated from measured narration audio; no original audio file was present in this checkout.",
    "scenes": [
        {
            "scene_id": 1,
            "is_short_candidate": False,
            "narration_vocalized": "هَلْ تُؤَجِّلُ مَهَمَّةً مُهِمَّةً، وَيَمْضِي يَوْمُكَ مِنْ دُونِ أَنْ تَبْدَأَ؟",
            "narration_display": "هل تؤجل مهمة مهمة، ويمضي يومك دون أن تبدأ؟",
            "pose": "overwhelmed_thinking",
            "prop": "task_stack",
            "on_screen_text": "المهمّة تبدو ضخمة",
            "caption_emphasis": "تؤجل",
        },
        {
            "scene_id": 2,
            "is_short_candidate": False,
            "narration_vocalized": "أَحْيانًا، تَبْدُو البِدَايَةُ أَكْبَرَ مِنَ المُهِمَّةِ نَفْسِها.",
            "narration_display": "أحيانًا، تبدو البداية أكبر من المهمة نفسها.",
            "pose": "deep_thinking",
            "prop": "big_to_small",
            "on_screen_text": "صغّر نقطة البداية",
            "caption_emphasis": "البداية",
        },
        {
            "scene_id": 3,
            "is_short_candidate": False,
            "narration_vocalized": "قاعِدَةُ الدَّقيقَتَيْنِ تُصَغِّرُها: اِبْدَأْ بِخُطْوَةٍ لا تَتَجاوَزُ دَقيقَتَيْنِ.",
            "narration_display": "قاعدة الدقيقتين تصغّرها: ابدأ بخطوة لا تتجاوز دقيقتين.",
            "pose": "aha_moment",
            "prop": "two_minute_clock",
            "on_screen_text": "خطوة واحدة · دقيقتان",
            "caption_emphasis": "دقيقتين",
        },
        {
            "scene_id": 4,
            "is_short_candidate": False,
            "narration_vocalized": "اِفْتَحِ المِلَفَّ، اُكْتُبِ العُنْوانَ، أَوِ ارْتَدِ حِذاءَكَ.",
            "narration_display": "افتح الملف، اكتب العنوان، أو ارتد حذاءك.",
            "pose": "neutral_explain",
            "prop": "micro_actions",
            "on_screen_text": "افتح · اكتب · تحرّك",
            "caption_emphasis": "افتح",
        },
        {
            "scene_id": 5,
            "is_short_candidate": False,
            "narration_vocalized": "لا تُطالِبْ نَفْسَكَ بِكُلِّ شَيْءٍ؛ اِبْدَأْ، وَخُذِ الخُطْوَةَ التَّالِيَةَ.",
            "narration_display": "لا تطلب من نفسك كل شيء. ابدأ، وخذ الخطوة التالية.",
            "pose": "climbing_steps",
            "prop": "progress_steps",
            "on_screen_text": "التقدّم خطوة خطوة",
            "caption_emphasis": "ابدأ",
        },
        {
            "scene_id": 6,
            "is_short_candidate": False,
            "narration_vocalized": "دَقيقَتانِ الآنَ. اِخْتَرْ مُهِمَّةً واحِدَةً، وَابْدَأْ.",
            "narration_display": "دقيقتان الآن. اختر مهمة واحدة، وابدأ.",
            "pose": "celebrating_win",
            "prop": "done_check",
            "on_screen_text": "ابدأ الآن",
            "caption_emphasis": "الآن",
        },
    ],
}


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(SCRIPT, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    words = sum(len(scene["narration_vocalized"].split()) for scene in SCRIPT["scenes"])
    print(f"Wrote {OUT.relative_to(ROOT)} — {len(SCRIPT['scenes'])} scenes, {words} vocalized words; timings deferred until audio measurement.")


if __name__ == "__main__":
    main()
