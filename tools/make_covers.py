#!/usr/bin/env python3
"""Typographic book covers, 1240x1754 PNG, matching the generic builder's cover page:
solid accent background, gold rule, kicker small caps, big serif title, subtitle,
STARLIGHTSAGA imprint at bottom."""
import json, pathlib
from PIL import Image, ImageDraw, ImageFont

SERIF_B = "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf"
SERIF_R = "/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf"
SANS_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"

W, H = 1240, 1754
CREAM = "#f5f0e1"
CREAM2 = "#ddd6c2"
GOLD = "#c9a86a"

def tracked_width(draw, text, font, tracking):
    return sum(draw.textlength(ch, font=font) for ch in text) + tracking * max(0, len(text) - 1)

def draw_tracked(draw, cx, y, text, font, fill, tracking):
    w = tracked_width(draw, text, font, tracking)
    x = cx - w / 2
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking

def wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        trial = f"{cur} {wd}".strip()
        if draw.textlength(trial, font=font) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines

def fit_title(draw, title, max_w, start_size, max_lines):
    size = start_size
    while size >= 60:
        font = ImageFont.truetype(SERIF_B, size)
        lines = wrap(draw, title, font, max_w)
        if len(lines) <= max_lines:
            return font, lines
        size -= 6
    return ImageFont.truetype(SERIF_B, 60), wrap(draw, title, ImageFont.truetype(SERIF_B, 60), max_w)

def fit_subtitle(draw, sub, max_w, start_size, max_lines):
    size = start_size
    while size >= 30:
        font = ImageFont.truetype(SERIF_R, size)
        lines = wrap(draw, sub, font, max_w)
        if len(lines) <= max_lines:
            return font, lines
        size -= 3
    return ImageFont.truetype(SERIF_R, 30), wrap(draw, sub, ImageFont.truetype(SERIF_R, 30), max_w)

def make_cover(title, subtitle, kicker, accent, out_path):
    img = Image.new("RGB", (W, H), accent)
    d = ImageDraw.Draw(img)
    # gold rule
    d.rectangle([W // 2 - 150, 330, W // 2 + 150, 336], fill=GOLD)
    # kicker
    kf = ImageFont.truetype(SANS_B, 34)
    draw_tracked(d, W // 2, 385, kicker, kf, GOLD, 7)
    # title + subtitle block, vertically centered in band 470..1420
    tf, tlines = fit_title(d, title, 1080, 118, 3)
    sf, slines = fit_subtitle(d, subtitle, 1000, 44, 4)
    t_lh = int(tf.size * 1.18)
    s_lh = int(sf.size * 1.5)
    block_h = len(tlines) * t_lh + 26 + len(slines) * s_lh
    y = 470 + max(0, (1420 - 470 - block_h) // 2)
    for ln in tlines:
        d.text((W // 2, y), ln, font=tf, fill=CREAM, anchor="ma")
        y += t_lh
    y += 26
    for ln in slines:
        d.text((W // 2, y), ln, font=sf, fill=CREAM2, anchor="ma")
        y += s_lh
    # imprint
    imf = ImageFont.truetype(SANS_B, 36)
    draw_tracked(d, W // 2, 1630, "STARLIGHTSAGA", imf, GOLD, 10)
    img.save(out_path)
    print(f"{out_path.name}: title {len(tlines)} lines @ {tf.size}px, subtitle {len(slines)} lines @ {sf.size}px")

def main():
    out_dir = pathlib.Path.home() / "workspace/goals/whop/files/covers-04-10"
    out_dir.mkdir(parents=True, exist_ok=True)
    base = pathlib.Path.home() / "workspace/whop/books-04-10"
    singles = [
        ("04-womans-guide", "womans-guide-to-her-body-cover.png"),
        ("05-your-cycle", "your-cycle-your-power-cover.png"),
        ("06-eat-more", "eat-more-weigh-less-cover.png"),
        ("07-gut-reset", "the-gut-reset-cover.png"),
        ("08-beat-procrastination", "beat-procrastination-cover.png"),
        ("09-do-less", "do-less-get-more-done-cover.png"),
        ("10-write-better", "write-better-cover.png"),
    ]
    for folder, fname in singles:
        meta = json.loads((base / folder / "meta.json").read_text())
        make_cover(meta["title"], meta["subtitle"], meta["kicker"], meta["accent"], out_dir / fname)
    bundles = [
        ("The Women's Health Pair", "A Woman's Guide to Her Body + Your Cycle, Your Power",
         "WOMEN'S HEALTH · TWO-BOOK BUNDLE", "#6d2e3f", "womens-health-pair-cover.png"),
        ("The Healthy Living Pair", "Eat More, Weigh Less + The Gut Reset",
         "HEALTH & WELLBEING · TWO-BOOK BUNDLE", "#2f5233", "health-pair-cover.png"),
        ("The Productivity & Writing Trio", "Beat Procrastination + Do Less, Get More Done + Write Better",
         "PRODUCTIVITY & WRITING · THREE-BOOK BUNDLE", "#1f2f4d", "productivity-writing-trio-cover.png"),
        ("The Complete Library", "All 7 Books: Health, Productivity & Writing",
         "THE COMPLETE LIBRARY · SEVEN BOOKS", "#4a3b28", "complete-library-7-cover.png"),
    ]
    for title, sub, kicker, accent, fname in bundles:
        make_cover(title, sub, kicker, accent, out_dir / fname)

if __name__ == "__main__":
    main()
