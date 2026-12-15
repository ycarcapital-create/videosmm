#!/usr/bin/env python3
"""Kinetic reel: furniture workshop, stock vs cutting list, AI purchasing agent.

9:16, 1080x1920, 30 fps. Word pops are locked to the OpenAI TTS timestamps
from the 2026-12-15 voiceover (Whisper alignment, ±0.15 s).
"""

from __future__ import annotations

import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FONT_B = str(ROOT / "fonts" / "Unbounded-Black.ttf")
FONT_M = str(ROOT / "fonts" / "Unbounded-Medium.ttf")
OUT = Path("/tmp/asimo-reel")

W, H = 1080, 1920
FPS = 30
# Platform safe area: top ~150, bottom ~380, right ~120.
SAFE = (100, 250, 960, 1500)  # l, t, r, b
BRAND_BOX = (100, 168, 560, 236)

CREAM = (244, 230, 212)
AMBER = (255, 138, 61)
RED = (255, 84, 64)
INK = (18, 12, 9)
DEEP = (8, 6, 5)
GREEN = (214, 242, 140)

# (t0, t1, bg, trans, align, cta, lines)
# line: text, size, color, pop_at
SCENES = [
    (0.00, 1.70, "alert", "zoom", "center", False, [
        ("ДВА", 168, "cream", 0.00),
        ("ПРОСТОЯ", 128, "red", 0.36),
        ("ЗА МЕСЯЦ", 78, "amber", 1.06),
    ]),
    (1.70, 3.55, "night", "wipe", "left", False, [
        ("ИЗ-ЗА", 112, "cream", 1.70),
        ("ОДНОЙ", 128, "amber", 2.42),
        ("ДОСКИ", 148, "cream", 2.64),
    ]),
    (3.55, 5.50, "wood", "rise", "center", False, [
        ("НЕБОЛЬШАЯ", 64, "amber", 3.64),
        ("МЕБЕЛЬНАЯ", 92, "cream", 4.18),
        ("МАСТЕРСКАЯ", 86, "cream", 4.48),
    ]),
    (5.50, 7.12, "night", "pop", "center", False, [
        ("8", 280, "amber", 5.78),
        ("ЧАСОВ", 110, "cream", 6.28),
        ("В НЕДЕЛЮ", 64, "amber", 6.76),
    ]),
    (7.12, 8.88, "wood", "glitch", "left", False, [
        ("УХОДИЛИ", 100, "cream", 7.14),
        ("НА ОСТАТКИ", 96, "amber", 8.00),
    ]),
    (8.88, 10.32, "alert", "stamp", "center", False, [
        ("ЗАКУПАЛИ", 96, "cream", 8.94),
        ("ПО ПАМЯТИ", 108, "red", 9.66),
    ]),
    (10.32, 11.84, "alert", "shake", "left", False, [
        ("ДВАЖДЫ", 120, "red", 10.70),
        ("ЦЕХ ВСТАЛ", 100, "cream", 11.10),
    ]),
    (11.84, 13.30, "night", "iris", "center", False, [
        ("НА", 72, "amber", 11.86),
        ("6 ЧАСОВ", 140, "cream", 11.98),
    ]),
    (13.30, 15.20, "wood", "flash", "center", False, [
        ("КАК ОНИ", 100, "cream", 13.38),
        ("ЭТО", 88, "amber", 14.04),
        ("ОСТАНОВИЛИ?", 72, "cream", 14.22),
    ]),
    (15.20, 17.18, "ember", "slide", "left", False, [
        ("ПОСТАВИЛИ", 78, "amber", 15.32),
        ("ИИ-АГЕНТ", 108, "cream", 15.84),
        ("ЗАКУПОК", 108, "amber", 16.62),
    ]),
    (17.18, 18.62, "night", "drop", "center", False, [
        ("КАЖДЫЙ", 110, "cream", 17.70),
        ("ВЕЧЕР", 140, "amber", 18.12),
    ]),
    (18.62, 20.22, "wood", "split", "left", False, [
        ("СВЕРЯЕТ", 88, "cream", 18.68),
        ("РАСКРОЙ", 110, "amber", 18.92),
        ("НА 3 ДНЯ", 84, "cream", 19.80),
    ]),
    (20.22, 22.15, "night", "veil", "center", False, [
        ("ЧТО ЛЕЖИТ", 80, "cream", 20.78),
        ("НА СКЛАДЕ", 112, "amber", 21.42),
    ]),
    (22.15, 23.20, "ember", "tilt", "left", False, [
        ("ПИШЕТ", 110, "cream", 22.52),
        ("СПИСОК", 120, "amber", 22.84),
    ]),
    (23.20, 24.22, "night", "push", "center", False, [
        ("ТОЛЬКО", 120, "amber", 23.24),
        ("ТОГО", 130, "cream", 23.52),
    ]),
    (24.22, 25.48, "wood", "snap", "center", False, [
        ("ЧЕГО", 90, "cream", 24.26),
        ("НЕ ХВАТИТ", 100, "red", 24.50),
    ]),
    (25.48, 26.28, "result", "count", "center", False, [
        ("8", 300, "cream", 25.54),
        ("ЧАСОВ", 90, "amber", 25.98),
    ]),
    (26.28, 27.62, "result", "swap", "center", False, [
        ("СТАЛО", 64, "amber", 26.28),
        ("40", 300, "green", 26.64),
        ("МИНУТ", 90, "cream", 27.08),
    ]),
    (27.62, 29.22, "night", "drift", "left", False, [
        ("СЛЕДУЮЩИЙ", 78, "cream", 28.28),
        ("МЕСЯЦ", 130, "amber", 28.80),
    ]),
    (29.22, 30.98, "result", "bloom", "center", False, [
        ("0", 320, "green", 29.28),
        ("ПРОСТОЕВ", 90, "cream", 29.92),
    ]),
    (30.98, 32.38, "ember", "reveal", "center", False, [
        ("А ЕСЛИ", 100, "cream", 31.06),
        ("ПРОВЕРИТЬ", 92, "amber", 31.88),
    ]),
    (32.38, 33.62, "wood", "type", "center", False, [
        ("ВАШИ", 120, "cream", 32.42),
        ("ОСТАТКИ?", 110, "amber", 32.56),
    ]),
    (33.62, 35.18, "ember", "strike", "center", True, [
        ("ASIMO.BY", 92, "amber", 33.68),
    ]),
    (35.18, 36.90, "night", "zoom", "center", True, [
        ("КАКОЙ", 110, "cream", 35.18),
        ("ПРОЦЕСС?", 100, "amber", 35.48),
    ]),
    (36.90, 38.40, "wood", "wipe", "center", True, [
        ("СЪЕДАЕТ", 100, "cream", 37.04),
        ("ВСЕГО ВРЕМЕНИ", 72, "amber", 37.60),
    ]),
    (38.40, 39.55, "ember", "seal", "center", True, [
        ("ASIMO.BY", 96, "cream", 38.40),
    ]),
]

COLORS = {"cream": CREAM, "amber": AMBER, "red": RED, "green": GREEN}


def font(size: int, black: bool = True) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_B if black else FONT_M, size)


MAX_TEXT_W = 840


def text_size(draw: ImageDraw.ImageDraw, text: str, fnt) -> tuple[int, int]:
    box = draw.textbbox((0, 0), text, font=fnt, anchor="lt")
    return box[2] - box[0], box[3] - box[1]


def em_height(fnt) -> int:
    ascent, descent = fnt.getmetrics()
    return ascent + descent


def fit_font(draw: ImageDraw.ImageDraw, text: str, size: int) -> tuple[ImageFont.FreeTypeFont, int, int, int]:
    size = int(size)
    while size >= 56:
        fnt = font(size)
        tw, th = text_size(draw, text, fnt)
        if tw <= MAX_TEXT_W:
            return fnt, size, tw, th
        size -= 2
    fnt = font(56)
    tw, th = text_size(draw, text, fnt)
    return fnt, 56, tw, th


def ease(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return 1 - (1 - u) ** 3


def bg_colors(name: str) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    return {
        "alert": ((48, 16, 12), (12, 7, 6)),
        "night": ((22, 14, 10), (6, 5, 4)),
        "wood": ((36, 22, 14), (10, 7, 5)),
        "ember": ((42, 22, 10), (8, 6, 4)),
        "result": ((16, 22, 14), (6, 8, 6)),
    }[name]


def lerp(a, b, u):
    return tuple(int(a[i] + (b[i] - a[i]) * u) for i in range(3))


def make_gradient(top, bot) -> np.ndarray:
    ys = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    arr = (np.array(top, np.float32) * (1 - ys) + np.array(bot, np.float32) * ys)
    return np.broadcast_to(arr, (H, W, 3)).copy()


def scene_at(t: float) -> int:
    for i, sc in enumerate(SCENES):
        if sc[0] <= t < sc[1]:
            return i
    return len(SCENES) - 1


class Renderer:
    def __init__(self):
        self.grain = np.random.default_rng(7).integers(-16, 17, (H, W, 1), dtype=np.int16)
        self.base = {name: make_gradient(*bg_colors(name)) for name in ("alert", "night", "wood", "ember", "result")}
        self.measure = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        self.f_brand = font(56)

    def frame(self, t: float) -> Image.Image:
        i = scene_at(t)
        t0, t1, bg, trans, align, cta, lines = SCENES[i]
        local = t - t0
        arr = self.base[bg].copy()
        self._decor(arr, t, bg, trans, local)
        im = Image.fromarray(arr.astype(np.uint8), "RGB")
        draw = ImageDraw.Draw(im)
        self._brand(draw, t)
        content_bottom = 1160 if cta else SAFE[3]
        self._lines(draw, lines, align, t, content_bottom, local, trans)
        if cta:
            self._cta(draw, t)
        # grain
        out = np.asarray(im).astype(np.int16)
        out += self.grain
        np.clip(out, 0, 255, out=out)
        return Image.fromarray(out.astype(np.uint8), "RGB")

    def _decor(self, arr, t, bg, trans, local):
        # drifting amber wash
        cx = int(540 + 160 * math.sin(t * 0.55))
        cy = int(780 + 120 * math.cos(t * 0.37))
        yy, xx = np.ogrid[:H, :W]
        r2 = (yy - cy) ** 2 + (xx - cx) ** 2
        glow = np.clip(1 - r2 / (520 ** 2), 0, 1).astype(np.float32)
        tint = np.array([255, 120, 40], np.float32) if bg != "result" else np.array([180, 220, 90], np.float32)
        arr += (glow[:, :, None] * tint * 0.16).astype(np.int16)
        # moving planks
        shift = int((t * 46) % 140)
        for k in range(-2, 16):
            y = k * 140 + shift
            if 0 <= y < H:
                arr[y : y + 3, :, :] = (arr[y : y + 3, :, :] * 0.55).astype(np.int16)
        # wipe bar on scene entrance
        if trans == "wipe" and local < 0.28:
            x = int(W * ease(local / 0.28))
            arr[:, :x, 0] = np.clip(arr[:, :x, 0] + 30, 0, 255)
        if trans == "glitch" and local < 0.12:
            off = 18
            arr[:, off:, 0] = arr[:, :-off, 0]
        if trans == "flash" and local < 0.08:
            arr += 80
        np.clip(arr, 0, 255, out=arr)

    def _brand(self, draw, t):
        label = "asimo.by"
        # pulse underline only, text stays put
        draw.text((102, 172), label, font=self.f_brand, fill=(0, 0, 0), anchor="lt")
        draw.text((100, 170), label, font=self.f_brand, fill=AMBER, anchor="lt")
        tw, _ = text_size(draw, label, self.f_brand)
        u = (math.sin(t * 3.0) + 1) / 2
        draw.rectangle((100, 232, 100 + int(tw * (0.45 + 0.55 * u)), 238), fill=AMBER)

    def _lines(self, draw, lines, align, t, bottom, local, trans):
        visible = []
        for text, size, color, at in lines:
            if t + 0.02 < at:
                continue
            fnt, size, tw, th = fit_font(draw, text, size)
            age = t - at
            visible.append((text, fnt, COLORS[color], tw, th, age))
        if not visible:
            return
        gap = 36
        heights = [em_height(fnt) for _, fnt, *_ in visible]
        total_h = sum(heights) + gap * (len(visible) - 1)
        top_limit = SAFE[1]
        avail = bottom - top_limit
        y = top_limit + max(0, (avail - total_h) / 2)
        # entrance slide of the whole block for the first 0.16s, without crossing safe top
        block_shift = 0
        if trans in ("rise", "drop", "slide", "push") and local < 0.18:
            block_shift = int((1 - ease(local / 0.18)) * 36)
            if trans == "rise":
                block_shift = -block_shift
        y += block_shift
        if y < top_limit:
            y = top_limit
        for text, fnt, col, tw, th, age in visible:
            # per-word pop: rise 28px over 0.14s
            dy = int((1 - ease(age / 0.14)) * 28) if age < 0.14 else 0
            if align == "center":
                x = (SAFE[0] + SAFE[2] - tw) / 2
            else:
                x = SAFE[0]
            yy = y + dy
            draw.text((x + 4, yy + 6), text, font=fnt, fill=(0, 0, 0), anchor="lt")
            draw.text((x, yy), text, font=fnt, fill=col, anchor="lt")
            y += em_height(fnt) + gap

    def _cta(self, draw, t):
        # Own zone, held for the whole CTA (33.62 → 39.55, > 3 s).
        x0, y0, x1, y1 = 100, 1200, 960, 1488
        draw.rounded_rectangle((x0, y0, x1, y1), radius=28, fill=(28, 16, 10))
        draw.rounded_rectangle((x0, y0, x1, y1), radius=28, outline=AMBER, width=4)
        f1, _, _, _ = fit_font(draw, "НАПИШИТЕ", 64)
        f2, _, _, _ = fit_font(draw, "В КОММЕНТАРИЯХ", 56)
        a, b = "НАПИШИТЕ", "В КОММЕНТАРИЯХ"
        aw, ah = text_size(draw, a, f1)
        bw, bh = text_size(draw, b, f2)
        ax = x0 + (x1 - x0 - aw) / 2
        bx = x0 + (x1 - x0 - bw) / 2
        draw.text((ax, y0 + 48), a, font=f1, fill=CREAM, anchor="lt")
        draw.text((bx, y0 + 48 + em_height(f1) + 8), b, font=f2, fill=AMBER, anchor="lt")

    def boxes(self, t: float) -> list[tuple[str, tuple[int, int, int, int]]]:
        """Resting bounding boxes of every visible text run (for QA)."""
        i = scene_at(t)
        t0, t1, bg, trans, align, cta, lines = SCENES[i]
        draw = self.measure
        boxes = [("asimo.by", BRAND_BOX)]
        visible = []
        for text, size, color, at in lines:
            if t + 0.02 < at:
                continue
            fnt, _size, tw, _th = fit_font(draw, text, size)
            visible.append((text, fnt, tw, em_height(fnt)))
        if visible:
            bottom = 1160 if cta else SAFE[3]
            gap = 36
            total_h = sum(th for *_, th in visible) + gap * (len(visible) - 1)
            y = SAFE[1] + max(0, (bottom - SAFE[1] - total_h) / 2)
            for text, fnt, tw, th in visible:
                x = (SAFE[0] + SAFE[2] - tw) / 2 if align == "center" else SAFE[0]
                boxes.append((text, (int(x), int(y), int(x + tw), int(y + th))))
                y += th + gap
        if cta:
            boxes.append(("НАПИШИТЕ", (100, 1270, 960, 1360)))
            boxes.append(("В КОММЕНТАРИЯХ", (100, 1376, 960, 1460)))
        return boxes


def qa(renderer: Renderer) -> dict:
    issues = []
    durations = []
    prev_trans = None
    for idx, (t0, t1, bg, trans, align, cta, lines) in enumerate(SCENES):
        dur = round(t1 - t0, 3)
        durations.append(dur)
        if dur > 2.001:
            issues.append(f"scene {idx} duration {dur}s > 2")
        if trans == prev_trans:
            issues.append(f"scene {idx} transition {trans} repeats previous")
        prev_trans = trans
        words = []
        for text, size, color, at in lines:
            fitted = fit_font(renderer.measure, text, size)[1]
            if fitted < 56:
                issues.append(f"scene {idx} font {fitted} < 56 for {text}")
            if not (t0 - 0.05 <= at <= t1 + 0.05):
                issues.append(f"scene {idx} pop {text} at {at} outside {t0}-{t1}")
            words += text.split()
        if cta:
            words += ["НАПИШИТЕ", "В", "КОММЕНТАРИЯХ"]
        words += ["asimo.by"]
        if len(words) > 8:
            issues.append(f"scene {idx} word count {len(words)}: {words}")
        for sample, tag in ((t0 + 0.04, "start"), ((t0 + t1) / 2, "mid"), (t1 - 0.06, "end")):
            boxes = renderer.boxes(sample)
            for n, (name, (x0, y0, x1, y1)) in enumerate(boxes):
                if x0 < 90 or y0 < 150 or x1 > 970 or y1 > 1550:
                    issues.append(f"s{idx} {tag} '{name}' outside safe {(x0, y0, x1, y1)}")
                for name2, b2 in boxes[n + 1 :]:
                    if x0 < b2[2] and b2[0] < x1 and y0 < b2[3] and b2[1] < y1:
                        issues.append(f"s{idx} {tag} overlap '{name}' & '{name2}'")
    avg = sum(durations) / len(durations)
    if not (1.0 <= avg <= 1.8):
        issues.append(f"average cut {avg:.3f}s outside 1.0–1.8")
    return {"issues": issues, "durations": durations, "avg": avg, "scenes": len(SCENES)}


def cover(renderer: Renderer) -> None:
    im = Image.fromarray(renderer.base["alert"].astype(np.uint8), "RGB")
    draw = ImageDraw.Draw(im)
    draw.text((102, 170), "asimo.by", font=font(56), fill=(0, 0, 0))
    draw.text((100, 168), "asimo.by", font=font(56), fill=AMBER)
    lines = [("ДВА", 160, CREAM), ("ПРОСТОЯ", 120, RED), ("ИЗ-ЗА ОДНОЙ", 64, CREAM), ("ДОСКИ", 108, AMBER)]
    y = 420
    for text, size, col in lines:
        fnt, size, tw, th = fit_font(draw, text, size)
        x = (SAFE[0] + SAFE[2] - tw) / 2
        draw.text((x + 4, y + 6), text, font=fnt, fill=(0, 0, 0), anchor="lt")
        draw.text((x, y), text, font=fnt, fill=col, anchor="lt")
        y += em_height(fnt) + 28
    sub = "МЕБЕЛЬНАЯ МАСТЕРСКАЯ"
    fnt = font(48, black=False)
    # 48 is under 56 — bump
    fnt = font(56, black=False)
    tw, th = text_size(draw, sub, fnt)
    x = (SAFE[0] + SAFE[2] - tw) / 2
    draw.text((x, 1360), sub, font=fnt, fill=CREAM)
    im.save(OUT / "cover.jpg", quality=92)
    # YouTube 16:9 thumb, same claim
    thumb = Image.new("RGB", (1280, 720), (28, 12, 9))
    d = ImageDraw.Draw(thumb)
    d.text((64, 48), "asimo.by", font=font(40), fill=AMBER)
    d.text((60, 180), "2 ПРОСТОЯ", font=font(120), fill=CREAM)
    d.text((60, 340), "ИЗ-ЗА ОДНОЙ ДОСКИ", font=font(52), fill=AMBER)
    d.text((60, 460), "8 ЧАСОВ  →  40 МИНУТ", font=font(48), fill=GREEN)
    d.text((60, 560), "мебельная мастерская", font=font(40), fill=CREAM)
    thumb.save(OUT / "yt-thumb.jpg", quality=92)


def write_sfx(cuts: list[float], path: Path, duration: float) -> None:
    sr = 44100
    n = int(duration * sr)
    audio = np.zeros(n, np.float32)
    rng = np.random.default_rng(2)
    for i, c in enumerate(cuts):
        start = int(c * sr)
        length = int(0.09 * sr)
        if start >= n:
            continue
        end = min(n, start + length)
        noise = rng.normal(0, 1, end - start).astype(np.float32)
        env = np.linspace(1, 0, end - start) ** 2
        # alternate tick pitch via a short sine
        freq = 180 if i % 2 == 0 else 320
        sine = np.sin(2 * math.pi * freq * np.arange(end - start) / sr).astype(np.float32)
        audio[start:end] += (0.35 * noise + 0.65 * sine) * env * 0.22
    # result thuds
    for c, freq in ((26.64, 90), (29.28, 70)):
        start = int(c * sr)
        length = int(0.22 * sr)
        end = min(n, start + length)
        env = np.linspace(1, 0, end - start) ** 1.4
        sine = np.sin(2 * math.pi * freq * np.arange(end - start) / sr).astype(np.float32)
        audio[start:end] += sine * env * 0.28
    audio = np.clip(audio, -1, 1)
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def render_video(renderer: Renderer) -> None:
    duration = SCENES[-1][1]
    frames = int(round(duration * FPS))
    silent = OUT / "silent.mp4"
    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
        "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-crf", "18", "-preset", "veryfast", "-movflags", "+faststart", str(silent),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    preview_dir = OUT / "previews"
    preview_dir.mkdir(parents=True, exist_ok=True)
    want = set()
    for idx, (t0, t1, *_) in enumerate(SCENES):
        for tag, t in (("start", t0 + 0.08), ("mid", (t0 + t1) / 2), ("end", max(t0 + 0.12, t1 - 0.08))):
            want.add((int(round(t * FPS)), f"s{idx:02d}_{tag}"))
    for n in range(frames):
        t = n / FPS
        im = renderer.frame(t)
        proc.stdin.write(im.tobytes())
        for fn, name in list(want):
            if fn == n:
                im.save(preview_dir / f"{name}.jpg", quality=85)
    proc.stdin.close()
    code = proc.wait()
    if code != 0:
        raise SystemExit(f"ffmpeg video failed {code}")
    write_sfx([sc[0] for sc in SCENES], OUT / "sfx.wav", duration)
    voice = OUT / "voice.mp3"
    out = OUT / "reel.mp4"
    mix = [
        "ffmpeg", "-y", "-i", str(silent), "-i", str(voice), "-i", str(OUT / "sfx.wav"),
        "-filter_complex",
        "[1:a]apad=pad_dur=1,volume=1.15[v];[2:a]volume=0.16[s];[v][s]amix=inputs=2:duration=shortest:normalize=0:dropout_transition=0[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", str(out),
    ]
    subprocess.check_call(mix)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    renderer = Renderer()
    report = qa(renderer)
    (OUT / "qa.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("issues", "avg", "scenes", "durations")}, ensure_ascii=False, indent=2))
    if report["issues"]:
        raise SystemExit("QA failed")
    cover(renderer)
    # contact previews before the long encode: start/mid/end of a few scenes
    preview_dir = OUT / "previews"
    preview_dir.mkdir(parents=True, exist_ok=True)
    picks = [0.4, 2.6, 4.6, 6.3, 9.4, 12.4, 14.4, 16.4, 19.4, 21.2, 26.9, 29.7, 34.4, 36.2, 38.8]
    for t in picks:
        renderer.frame(t).save(preview_dir / f"t{t:.1f}.jpg", quality=85)
    print("previews written")
    render_video(renderer)
    print("rendered", OUT / "reel.mp4")


if __name__ == "__main__":
    main()
