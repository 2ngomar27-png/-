#!/usr/bin/env python3
"""Render the review-only 1080p stickman sample with Pillow + bundled FFmpeg."""
from __future__ import annotations

import json
import math
import subprocess
import sys
import textwrap
import wave
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display
import yaml

ROOT = Path(__file__).resolve().parents[1]
W, H = 1920, 1080
FPS = 24
INK = "#1D3557"
CORAL = "#E63946"
MUTED = "#8292A5"
BLUE = "#547AA5"
MINT = "#2A9D8F"
GOLD = "#F4B942"
PAPER = "#FFFFFF"
CANVAS = "#F5F5F5"


def shape(text: str) -> str:
    """Convert logical Arabic into connected glyphs in visual RTL order for Pillow."""
    return get_display(arabic_reshaper.reshape(str(text)), base_dir="R")


def font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size=size)


def draw_ar(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str, used_font: ImageFont.FreeTypeFont,
            fill: str, anchor: str = "ra", stroke_width: int = 0, stroke_fill: str | None = None) -> None:
    draw.text(xy, shape(text), font=used_font, fill=fill, anchor=anchor,
              stroke_width=stroke_width, stroke_fill=stroke_fill)


def make_background() -> Image.Image:
    top = (250, 251, 253)
    bottom = (238, 242, 248)
    bg = Image.new("RGB", (W, H))
    pixels = bg.load()
    for y in range(H):
        t = y / max(1, H - 1)
        color = tuple(round(top[k] * (1 - t) + bottom[k] * t) for k in range(3))
        for x in range(W):
            pixels[x, y] = color

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-370, 170, 740, 1260), fill=(198, 219, 246, 70))
    gd.ellipse((1380, -500, 2260, 430), fill=(244, 215, 211, 72))
    gd.ellipse((790, 240, 1560, 1120), fill=(218, 232, 244, 58))
    glow = glow.filter(ImageFilter.GaussianBlur(92))
    bg = Image.alpha_composite(bg.convert("RGBA"), glow).convert("RGB")
    d = ImageDraw.Draw(bg, "RGBA")
    for x in range(98, W, 108):
        d.line((x, 0, x, H), fill=(29, 53, 87, 8), width=1)
    for y in range(74, H, 108):
        d.line((0, y, W, y), fill=(29, 53, 87, 7), width=1)
    d.ellipse((1030, 198, 1810, 806), outline=(29, 53, 87, 13), width=2)
    d.ellipse((1080, 235, 1760, 775), outline=(29, 53, 87, 10), width=2)
    return bg


def wrap_rtl(text: str, used_font: ImageFont.FreeTypeFont, max_width: float, draw: ImageDraw.ImageDraw) -> list[list[str]]:
    words = text.split()
    lines: list[list[str]] = []
    line: list[str] = []
    for word in words:
        candidate = line + [word]
        width = draw.textlength(shape(" ".join(candidate)), font=used_font)
        if line and width > max_width:
            lines.append(line)
            line = [word]
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines or [[]]


def draw_rtl_runs(draw: ImageDraw.ImageDraw, center_x: float, top: float, words: list[str],
                  used_font: ImageFont.FreeTypeFont, emphasis: str | None = None) -> None:
    gap = max(7, round(used_font.size * 0.27))
    widths = [draw.textlength(shape(word), font=used_font) for word in words]
    total = sum(widths) + gap * max(0, len(words) - 1)
    cursor = center_x + total / 2
    emphasized = {w.strip(" ،.؟!؛:") for w in (emphasis or "").split()}
    for word, word_width in zip(words, widths):
        token = word.strip(" ،.؟!؛:")
        draw.text((cursor, top), shape(word), font=used_font,
                  fill=CORAL if token in emphasized else PAPER, anchor="ra")
        cursor -= word_width + gap


def draw_centered_wrapped(draw: ImageDraw.ImageDraw, text: str, center_x: float, top: float,
                          max_width: float, used_font: ImageFont.FreeTypeFont,
                          emphasis: str | None = None, line_gap: int = 12) -> None:
    lines = wrap_rtl(text, used_font, max_width, draw)
    line_height = used_font.size + line_gap
    for index, line in enumerate(lines[:2]):
        draw_rtl_runs(draw, center_x, top + index * line_height, line, used_font, emphasis)


def rounded(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], radius: int,
            fill: str, outline: str | None = None, width: int = 1) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def draw_header(draw: ImageDraw.ImageDraw, title_font: ImageFont.FreeTypeFont,
                small_font: ImageFont.FreeTypeFont, scene_no: int, scene_count: int) -> None:
    rounded(draw, (120, 54, 548, 118), 30, "#FFFFFF", "#E4EAF1", 2)
    draw.ellipse((146, 75, 182, 111), fill=CORAL)
    draw_ar(draw, (164, 77), "ع", font_path_font(24), PAPER, anchor="mt")
    draw_ar(draw, (510, 72), "فكرة نفسية • دليل عملي", small_font, INK, anchor="ra")
    draw_ar(draw, (1770, 70), "قاعدة الدقيقتين لكسر التسويف", title_font, INK, anchor="ra")
    draw_ar(draw, (1770, 139), f"المشهد {scene_no} من {scene_count}", small_font, MUTED, anchor="ra")


def draw_stickman(draw: ImageDraw.ImageDraw, x: int, y: int, pose: str, t: float) -> None:
    bob = int(4 * math.sin(t * 2.4))
    y += bob
    sw = 15
    head_y = y + 52
    radius = 48
    shoulder_y = y + 118
    hip_y = y + 270
    elbow_wave = int(7 * math.sin(t * 3.2))

    # Ground shadow and a small coral chest marker keep the line character crisp and consistent.
    draw.ellipse((x - 162, y + 384, x + 170, y + 414), fill="#DDE4EC")
    draw.ellipse((x - radius, head_y - radius, x + radius, head_y + radius),
                 fill=PAPER, outline=INK, width=sw)
    draw.line((x - 15, head_y + 14, x - 15, head_y + 15), fill=INK, width=6)
    draw.line((x + 15, head_y + 14, x + 15, head_y + 15), fill=INK, width=6)
    if pose in ("overwhelmed_thinking", "deep_thinking"):
        draw.arc((x - 18, head_y + 19, x + 18, head_y + 45), 200, 340, fill=INK, width=4)
    else:
        draw.arc((x - 19, head_y + 17, x + 19, head_y + 47), 20, 160, fill=INK, width=4)

    # Torso and hips.
    draw.line((x, shoulder_y, x, hip_y), fill=INK, width=sw)
    draw.line((x - 23, shoulder_y + 12, x + 23, shoulder_y + 12), fill=CORAL, width=9)

    if pose == "overwhelmed_thinking":
        arms = [((x, shoulder_y), (x - 69, shoulder_y - 48), (x - 54, head_y - 27)),
                ((x, shoulder_y), (x + 70, shoulder_y - 48), (x + 54, head_y - 27))]
        legs = [((x, hip_y), (x - 60, y + 356)), ((x, hip_y), (x + 62, y + 356))]
    elif pose == "deep_thinking":
        arms = [((x, shoulder_y), (x - 92, shoulder_y + 62), (x - 106, y + 238)),
                ((x, shoulder_y), (x + 60, shoulder_y + 48), (x + 37, head_y + 51))]
        legs = [((x, hip_y), (x - 56, y + 357)), ((x, hip_y), (x + 58, y + 357))]
    elif pose == "aha_moment":
        arms = [((x, shoulder_y), (x - 89, shoulder_y + 62), (x - 115, y + 236)),
                ((x, shoulder_y), (x + 72, shoulder_y - 68), (x + 78, y + 2 + elbow_wave))]
        legs = [((x, hip_y), (x - 58, y + 357)), ((x, hip_y), (x + 58, y + 357))]
    elif pose == "climbing_steps":
        arms = [((x, shoulder_y), (x - 70, shoulder_y + 28), (x - 89, shoulder_y - 6)),
                ((x, shoulder_y), (x + 72, shoulder_y - 44), (x + 106, shoulder_y - 85))]
        legs = [((x, hip_y), (x - 42, y + 345)), ((x, hip_y), (x + 78, y + 300))]
    elif pose == "celebrating_win":
        arms = [((x, shoulder_y), (x - 71, shoulder_y - 52), (x - 92, y + 11)),
                ((x, shoulder_y), (x + 71, shoulder_y - 52), (x + 92, y + 11))]
        legs = [((x, hip_y), (x - 68, y + 354)), ((x, hip_y), (x + 68, y + 354))]
    else:
        arms = [((x, shoulder_y), (x - 83, shoulder_y + 54), (x - 91, y + 226)),
                ((x, shoulder_y), (x + 86, shoulder_y - 32), (x + 138, shoulder_y - 64))]
        legs = [((x, hip_y), (x - 58, y + 356)), ((x, hip_y), (x + 58, y + 356))]

    for points in arms + legs:
        draw.line(points, fill=INK, width=sw, joint="curve")
        for px, py in points[1:2]:
            draw.ellipse((px - 8, py - 8, px + 8, py + 8), fill=CORAL)
    for points in arms:
        hx, hy = points[-1]
        draw.ellipse((hx - 9, hy - 9, hx + 9, hy + 9), fill=CORAL)


def draw_clock(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int, t: float, two_minute: bool = False) -> None:
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill="#F8FAFD", outline=INK, width=12)
    draw.ellipse((cx - radius + 18, cy - radius + 18, cx + radius - 18, cy + radius - 18), outline="#DDE5EF", width=4)
    for i in range(12):
        angle = (i / 12) * 2 * math.pi - math.pi / 2
        r0, r1 = radius * 0.78, radius * 0.88
        p0 = (cx + math.cos(angle) * r0, cy + math.sin(angle) * r0)
        p1 = (cx + math.cos(angle) * r1, cy + math.sin(angle) * r1)
        draw.line((p0, p1), fill=BLUE if i % 3 else CORAL, width=7 if i % 3 == 0 else 4)
    angle = t * 2.2 - math.pi / 2
    draw.line((cx, cy, cx + math.cos(angle) * radius * 0.60, cy + math.sin(angle) * radius * 0.60), fill=CORAL, width=10)
    draw.line((cx, cy, cx + radius * 0.20, cy - radius * 0.30), fill=INK, width=12)
    draw.ellipse((cx - 11, cy - 11, cx + 11, cy + 11), fill=GOLD, outline=INK, width=3)
    if two_minute:
        draw.ellipse((cx + radius * .38, cy - radius * .97, cx + radius * 1.10, cy - radius * .25), fill=CORAL)
        draw_ar(draw, (cx + radius * .74, cy - radius * .89), "٢", font_path_font(40), PAPER, anchor="mm")


def font_path_font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(ROOT / "assets" / "fonts" / "IBMPlexSansArabic-Bold.ttf"), size=size)


def draw_prop(draw: ImageDraw.ImageDraw, scene: dict[str, Any], progress: float, t: float,
              medium: ImageFont.FreeTypeFont, bold: ImageFont.FreeTypeFont) -> None:
    cx, cy = 1384, 452
    # Soft disc behind the icon; the slight pulse makes every held scene feel alive.
    pulse = 1 + .025 * math.sin(t * 4.0)
    disc = int(220 * pulse)
    color = "#FCECEE" if scene["scene_id"] in (1, 2) else ("#EAF1FA" if scene["scene_id"] in (3, 4, 5) else "#E7F4F1")
    draw.ellipse((cx - disc, cy - disc, cx + disc, cy + disc), fill=color)
    prop = scene["prop"]

    if prop == "task_stack":
        for i, (dx, dy, tint) in enumerate([(-96, 26, "#E6EBF1"), (-42, 8, "#D5E0EB"), (12, -20, "#FFFFFF")]):
            x, y = cx - 104 + dx, cy - 72 + dy
            rounded(draw, (x, y, x + 225, y + 145), 22, tint, "#CAD5E2", 4)
            draw.line((x + 28, y + 42, x + 161, y + 42), fill=BLUE, width=8)
            draw.line((x + 28, y + 71, x + 191, y + 71), fill="#B7C3D0", width=7)
            draw.line((x + 28, y + 101, x + 144, y + 101), fill="#B7C3D0", width=7)
        draw.ellipse((cx + 98, cy - 153, cx + 178, cy - 73), fill=CORAL)
        draw_ar(draw, (cx + 138, cy - 149), "!", font_path_font(48), PAPER, anchor="mt")
    elif prop == "big_to_small":
        # A large, softened task block transitions into one small first step.
        rounded(draw, (cx - 238, cy - 106, cx + 84, cy + 112), 30, "#DCE5EF", "#AEBECD", 5)
        rounded(draw, (cx - 188, cy - 56, cx + 130, cy + 162), 30, "#EDF1F6", "#D0D9E3", 5)
        draw_ar(draw, (cx - 30, cy + 4), "مهمّة كبيرة", medium, BLUE, anchor="mm")
        draw.line((cx + 114, cy - 6, cx + 232, cy - 6), fill=CORAL, width=9)
        draw.polygon([(cx + 234, cy - 6), (cx + 204, cy - 30), (cx + 204, cy + 18)], fill=CORAL)
        small = int(108 + 7 * math.sin(t * 3))
        rounded(draw, (cx + 220 - small, cy + 42 - small, cx + 220 + small, cy + 42 + small), 24, "#FFFFFF", CORAL, 8)
        draw_ar(draw, (cx + 220, cy + 11), "بداية", font_path_font(36), INK, anchor="mt")
    elif prop == "two_minute_clock":
        draw_clock(draw, cx, cy - 15, 158, t, two_minute=True)
        rounded(draw, (cx - 128, cy + 128, cx + 128, cy + 200), 25, INK)
        draw_ar(draw, (cx, cy + 135), "دقيقتان", font_path_font(40), PAPER, anchor="mt")
    elif prop == "micro_actions":
        card_top, card_bottom = cy - 125, cy + 135
        rounded(draw, (cx - 165, card_top, cx + 165, card_bottom), 27, "#FFFFFF", "#D4DFEA", 5)
        rounded(draw, (cx - 165, card_top, cx + 165, card_top + 54), 25, INK)
        draw_ar(draw, (cx + 137, card_top + 8), "خطوة واحدة", font_path_font(26), PAPER, anchor="ra")
        rows = [cy - 28, cy + 34, cy + 96]
        for i, yy in enumerate(rows):
            draw.ellipse((cx + 99, yy - 20, cx + 139, yy + 20), fill="#E7F4F1", outline=MINT, width=4)
            if i < round(progress * 3):
                draw.line((cx + 108, yy, cx + 118, yy + 9, cx + 132, yy - 12), fill=MINT, width=6, joint="curve")
            draw.line((cx - 126, yy, cx + 69, yy), fill=BLUE if i == 0 else "#C1CBD6", width=7)
            draw.line((cx - 126, yy + 16, cx + 2, yy + 16), fill="#D6DEE7", width=5)
    elif prop == "progress_steps":
        # A clean, rising path: each interval adds a single visible step.
        base_x, base_y = cx - 235, cy + 176
        for i in range(5):
            step_w, step_h = 84, 40 + i * 22
            x = base_x + i * 89
            y = base_y - step_h
            fill = CORAL if i == min(4, int(progress * 5)) else ("#AFC5DB" if i < progress * 5 else "#E0E7EF")
            draw.rectangle((x, y, x + step_w, base_y), fill=fill)
            draw.line((x, y, x + step_w, y), fill=INK if fill == CORAL else BLUE, width=4)
        points = [(base_x + 24, base_y - 80), (base_x + 140, base_y - 139), (base_x + 258, base_y - 202), (base_x + 380, base_y - 260)]
        for i in range(len(points) - 1):
            draw.line((points[i], points[i + 1]), fill=INK, width=8)
        px, py = points[min(3, int(progress * 4))]
        draw.ellipse((px - 16, py - 16, px + 16, py + 16), fill=CORAL, outline=PAPER, width=4)
        draw.polygon([(cx + 170, cy - 128), (cx + 128, cy - 135), (cx + 154, cy - 169)], fill=CORAL)
    elif prop == "done_check":
        radius = int(148 + 5 * math.sin(t * 3.0))
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill="#FFFFFF", outline=MINT, width=13)
        draw.ellipse((cx - radius + 24, cy - radius + 24, cx + radius - 24, cy + radius - 24), outline="#CDE7E1", width=5)
        draw.line((cx - 74, cy + 3, cx - 19, cy + 60, cx + 91, cy - 76), fill=MINT, width=24, joint="curve")
        for angle in (0.0, 1.0, 2.1, 3.2, 4.4, 5.4):
            xx, yy = cx + math.cos(angle) * 204, cy + math.sin(angle) * 204
            r = 8 + (int(progress * 4) % 3)
            draw.ellipse((xx - r, yy - r, xx + r, yy + r), fill=GOLD if int(angle * 10) % 2 else CORAL)


def draw_stage(frame: Image.Image, scene: dict[str, Any], progress: float, t: float,
               body_font: ImageFont.FreeTypeFont, bold_font: ImageFont.FreeTypeFont) -> None:
    draw = ImageDraw.Draw(frame)
    panel = (1010, 235, 1776, 735)
    rounded(draw, (panel[0] + 2, panel[1] + 12, panel[2] + 2, panel[3] + 12), 42, "#DDE4ED")
    rounded(draw, panel, 42, "#FFFFFF", "#E4EAF1", 2)
    rounded(draw, (panel[0] + 36, panel[1] + 28, panel[2] - 36, panel[1] + 83), 23, "#F4F7FA")
    ordinal = ["الأولى", "الثانية", "الثالثة", "الرابعة", "الخامسة", "الأخيرة"][int(scene["scene_id"]) - 1]
    draw_ar(draw, (panel[2] - 58, panel[1] + 34), f"المرحلة {ordinal}", body_font, MUTED, anchor="ra")
    draw_prop(draw, scene, progress, t, body_font, bold_font)
    draw_ar(draw, ((panel[0] + panel[2]) / 2, panel[3] - 70), scene["on_screen_text"], bold_font, INK, anchor="mm")


def draw_footer(frame: Image.Image, scene: dict[str, Any], progress: float,
                caption_font: ImageFont.FreeTypeFont, small_font: ImageFont.FreeTypeFont,
                scene_index: int) -> None:
    draw = ImageDraw.Draw(frame)
    # Minimal floor line and chapter dots.
    draw.line((170, 785, 1750, 785), fill="#D7DFE8", width=3)
    for i in range(6):
        x = 820 + (i - 2.5) * 54
        r = 8 if i != scene_index else 13
        draw.ellipse((x - r, 785 - r, x + r, 785 + r), fill=CORAL if i == scene_index else "#C6D1DE")
    # Subtitle panel, safely inside a 16:9 title-safe area.
    rounded(draw, (116, 825, 1804, 1048), 38, INK)
    rounded(draw, (1767, 851, 1779, 1018), 6, CORAL)
    draw_ar(draw, (1717, 849), "الفكرة الأساسية", small_font, "#B9CDE1", anchor="ra")
    draw_centered_wrapped(draw, scene["narration_display"], 952, 891, 1500, caption_font,
                          scene.get("caption_emphasis"), line_gap=2)


def draw_frame(background: Image.Image, scene: dict[str, Any], scene_index: int, scene_count: int,
               progress: float, t: float, fonts: dict[str, ImageFont.FreeTypeFont]) -> Image.Image:
    frame = background.copy()
    d = ImageDraw.Draw(frame)
    draw_header(d, fonts["title"], fonts["small"], scene_index + 1, scene_count)
    # Character's motion follows the current spoken sentence, never the other way round.
    figure_y = 300 + int(12 * (1 - min(1, progress * 3)))
    draw_stickman(d, 666, figure_y, scene["pose"], t)
    draw_stage(frame, scene, progress, t, fonts["body"], fonts["bold"])
    draw_footer(frame, scene, progress, fonts["caption"], fonts["small"], scene_index)
    return frame


def format_ar_seconds(seconds: float) -> str:
    whole = max(0, round(seconds))
    m, s = divmod(whole, 60)
    digits = str(m).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))
    secs = str(s).zfill(2).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))
    return f"{digits}:{secs}"


def create_contact_sheet(tiles: list[tuple[Image.Image, dict[str, Any]]], out: Path,
                         title_font: ImageFont.FreeTypeFont, label_font: ImageFont.FreeTypeFont) -> None:
    sheet = Image.new("RGB", (1920, 896), "#101E32")
    d = ImageDraw.Draw(sheet)
    draw_ar(d, (1840, 24), "معاينة المراجعة • قاعدة الدقيقتين", title_font, PAPER, anchor="ra")
    thumb_w, thumb_h = 592, 333
    left, top, gap_x, gap_y = 48, 91, 24, 26
    for i, (frame, scene) in enumerate(tiles):
        col, row = i % 3, i // 3
        x = left + col * (thumb_w + gap_x)
        y = top + row * (thumb_h + 52 + gap_y)
        rounded(d, (x - 4, y - 4, x + thumb_w + 4, y + thumb_h + 48), 18, "#1A2B43")
        sheet.paste(frame.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS), (x, y))
        scene_digit = str(i + 1).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))
        label = f"المشهد {scene_digit}  •  {scene['on_screen_text']}"
        draw_ar(d, (x + thumb_w - 12, y + thumb_h + 8), label, label_font, "#DFE7F0", anchor="ra")
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, "JPEG", quality=92, optimize=True, progressive=True)


def encode(frames, audio_path: Path, out: Path, duration_seconds: float, render: dict[str, Any]) -> int:
    from imageio_ffmpeg import get_ffmpeg_exe
    ffmpeg = get_ffmpeg_exe()
    n_frames = math.ceil(duration_seconds * FPS)
    cmd = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-video_size", f"{W}x{H}", "-framerate", str(FPS), "-i", "pipe:0",
        "-i", str(audio_path),
        "-map", "0:v:0", "-map", "1:a:0", "-frames:v", str(n_frames),
        "-c:v", str(render["video_codec"]), "-preset", str(render["preset"]), "-crf", str(render["crf"]),
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-c:a", str(render["audio_codec"]), "-b:a", str(render["audio_bitrate"]),
        "-ar", str(render["audio_sample_rate"]), "-ac", str(render["audio_channels"]),
        "-movflags", "+faststart", str(out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for index in range(n_frames):
            frame = next(frames)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
    except (BrokenPipeError, StopIteration) as exc:
        if proc.stdin and not proc.stdin.closed:
            proc.stdin.close()
        error = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
        proc.wait()
        raise RuntimeError(f"FFmpeg stopped while encoding frame stream: {exc}; {error}") from exc
    stderr = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
    code = proc.wait()
    if code:
        raise RuntimeError(f"FFmpeg exited {code}: {stderr}")
    return n_frames


def probe_video_duration(path: Path) -> float | None:
    try:
        import av
        container = av.open(str(path))
        if container.duration is not None:
            value = float(container.duration / av.time_base)
            container.close()
            return value
        container.close()
    except Exception:
        pass
    return None


def main() -> None:
    cfg = yaml.safe_load((ROOT / "config" / "settings.yaml").read_text(encoding="utf-8"))
    script = json.loads((ROOT / "workspace" / "script.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "workspace" / "voice_manifest.json").read_text(encoding="utf-8"))
    render = cfg["render"]
    fps = int(render["fps"])
    if fps != FPS or int(render["width"]) != W or int(render["height"]) != H:
        raise ValueError("This review renderer is intentionally pinned to 1920x1080 at 24 fps.")

    regular_path = ROOT / cfg["fonts"]["arabic"]
    bold_path = ROOT / cfg["fonts"]["arabic_bold"]
    fonts = {
        "title": ImageFont.truetype(str(bold_path), 54),
        "body": ImageFont.truetype(str(regular_path), 30),
        "bold": ImageFont.truetype(str(bold_path), 40),
        "small": ImageFont.truetype(str(regular_path), 26),
        "caption": ImageFont.truetype(str(bold_path), 52),
    }
    background = make_background()
    audio_path = ROOT / manifest["audio_file"]
    with wave.open(str(audio_path), "rb") as reader:
        measured_audio_duration = reader.getnframes() / reader.getframerate()
    if abs(measured_audio_duration - float(manifest["audio_duration_seconds"])) > 0.02:
        raise RuntimeError("Narration WAV duration no longer matches the voice manifest; refusing to alter timing.")

    scenes = script["scenes"]
    timings = manifest["scenes"]
    video_duration = float(manifest["video_duration_seconds"])
    n_frames = math.ceil(video_duration * FPS)
    sample_indices = {}
    for idx, item in enumerate(timings):
        sample_indices[round((float(item["start_seconds"]) + float(item["speech_end_seconds"])) * .5 * FPS)] = idx
    tiles: list[tuple[Image.Image, dict[str, Any]]] = []

    def frame_stream():
        for frame_index in range(n_frames):
            t = frame_index / FPS
            index = len(scenes) - 1
            for candidate, entry in enumerate(timings):
                if float(entry["start_seconds"]) <= t < float(entry["end_seconds"]):
                    index = candidate
                    break
            item = timings[index]
            speech_duration = max(0.001, float(item["speech_duration_seconds"]))
            progress = min(1.0, max(0.0, (t - float(item["start_seconds"])) / speech_duration))
            frame = draw_frame(background, scenes[index], index, len(scenes), progress, t, fonts)
            if frame_index in sample_indices:
                sample_index = sample_indices[frame_index]
                tiles.append((frame.copy(), scenes[sample_index]))
            yield frame

    encoding = cfg["encoding"]
    video_path = ROOT / encoding["output_file"]
    sheet_path = ROOT / encoding["contact_sheet"]
    video_path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Rendering {n_frames} frames ({n_frames / FPS:.2f}s) at {W}x{H}, {FPS}fps; audio remains at its measured duration of {measured_audio_duration:.3f}s.", flush=True)
    encoded = encode(frame_stream(), audio_path, video_path, video_duration, encoding)
    if len(tiles) != len(scenes):
        raise RuntimeError(f"Expected {len(scenes)} scene contact-sheet frames; captured {len(tiles)}.")
    create_contact_sheet(tiles, sheet_path, fonts["title"], fonts["small"])
    measured_video = probe_video_duration(video_path)
    if measured_video is None:
        measured_video = encoded / FPS
    if not (18 <= measured_video <= 28):
        raise RuntimeError(f"Review video duration {measured_video:.3f}s is outside the requested 18–28s window.")
    summary = {
        "video": str(video_path.relative_to(ROOT)),
        "contact_sheet": str(sheet_path.relative_to(ROOT)),
        "resolution": f"{W}x{H}",
        "fps": FPS,
        "video_duration_seconds": round(measured_video, 3),
        "narration_duration_seconds": round(measured_audio_duration, 3),
        "frame_count": encoded,
        "codec": "H.264 / AAC",
        "full_episode_render_started": False,
        "audio_time_stretch_applied": False,
        "renderer": "Pillow Arabic-RTL scene renderer + imageio-ffmpeg bundled FFmpeg (Remotion Chrome download unavailable)",
    }
    summary_path = ROOT / "workspace" / "review_sample_manifest.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
