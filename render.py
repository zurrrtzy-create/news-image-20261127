# r5 — news-image-20261127, revision round 5.
# Written from scratch in this session. Real fonts only
# (EB Garamond body, Playfair Display titles, SIL OFL, repo/fonts/).
# User fixes for r5 (layout + copy stay exactly as r4):
#  (1) TEXT WAS TOO THICK — r4 drew every headline/label with
#      stroke_width=1, which fattened the glyphs and hurt legibility.
#      r5 uses NO strokes anywhere: natural font weights only
#      (regular Garamond / regular Playfair — no bold files exist).
#      Font SIZES are kept identical to r4; contrast stays high
#      (near-black ink on bright paper, white on deep navy).
#  (2) SCENES LOOKED LIKE FLAT AI SHAPES — all 18 artworks are
#      reworked with depth: foreground/midground/background layers,
#      smooth sky gradients, shading + cast shadows, lit windows,
#      reflections, fine detail (people, wires, smoke, birds, boats).
#      They must read as detailed editorial illustrations.
# Deterministic: fixed seed, random module only, no timestamps.
# Renders work/entry_r5.png 1024x1024.

import math
import os
import random
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "repo", "fonts")
OUT = os.path.join(HERE, "entry.png")

W, H = 1024, 1024
PAPER = (250, 243, 228)
INK = (14, 14, 14)
RED = (182, 32, 26)
NAVY = (16, 26, 44)
GREY = (88, 82, 70)
LIGHT = (238, 231, 214)
SEA = (198, 220, 228)
SAGE = (168, 186, 148)
GOLD = (255, 214, 110)

random.seed(20261127)

# ---------------------------------------------------------------- fonts
def _font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)

def PF(size):
    return _font("PlayfairDisplay.ttf", size)

def GA(size):
    return _font("EBGaramond.ttf", size)

def GAI(size):
    return _font("EBGaramond-Italic.ttf", size)

# ------------------------------------------------------------ text tools
# NOTE: no stroke_width / stroke_fill anywhere in this file. Every
# glyph is drawn at the font's natural weight.

def wrap_lines(d, text, fnt, max_w):
    """Greedy word wrap; returns list of lines that fit max_w."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def draw_tracked(d, x, y, text, fnt, fill, track=2):
    """Draw text with letter tracking (spacing only, no stroke)."""
    for ch in text:
        d.text((x, y), ch, font=fnt, fill=fill)
        x += d.textlength(ch, font=fnt) + track
    return x

def draw_centered_tracked(d, cx, y, text, fnt, fill, track=2):
    w = sum(d.textlength(c, font=fnt) + track for c in text) - track
    draw_tracked(d, cx - w / 2, y, text, fnt, fill, track)

def draw_para(d, x, y, text, fnt, max_w, leading, fill=INK, max_lines=None):
    """Draw wrapped paragraph; returns y after last line."""
    lines = wrap_lines(d, text, fnt, max_w)
    if max_lines and len(lines) > max_lines:
        print("TRIM-WARN: %r needs %d lines, max %d"
              % (text[:40], len(lines), max_lines))
        lines = lines[:max_lines]
    for ln in lines:
        d.text((x, y), ln, font=fnt, fill=fill)
        y += leading
    return y

def tag_chip(d, x, y, text, fnt, fg, bg, pad=6, h=16):
    """Small rounded tag chip; returns width."""
    w = d.textlength(text, font=fnt) + pad * 2
    d.rounded_rectangle([x, y, x + w, y + h], radius=3, fill=bg)
    d.text((x + pad, y + (h - fnt.size) / 2 - 1), text, font=fnt, fill=fg)
    return w

def num_badge(d, x, y, num, size=22, fsize=12):
    """Dark number badge, top-left of a scene."""
    d.rectangle([x, y, x + size, y + size], fill=INK)
    t = "%02d" % num
    fnt = GA(fsize)
    tw = d.textlength(t, font=fnt)
    d.text((x + (size - tw) / 2, y + (size - fsize) / 2 - 1), t,
           font=fnt, fill=(255, 255, 255))

# ---------------------------------------------------------- shape tools
def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def vgrad(d, box, top, bottom, steps=24):
    """Smooth vertical gradient sky (depth instead of flat bands)."""
    x0, y0, x1, y1 = box
    h = (y1 - y0) / steps
    for i in range(steps):
        col = lerp(top, bottom, i / max(1, steps - 1))
        d.rectangle([x0, y0 + i * h, x1, y0 + (i + 1) * h + 1], fill=col)

def sun_glow(d, cx, cy, r, color, halo, halo_r=14):
    d.ellipse([cx - r - halo_r, cy - r - halo_r,
               cx + r + halo_r, cy + r + halo_r], fill=halo)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)

def water(d, box, color, light=(255, 255, 255), n=3):
    """Sea with short wave dashes."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=color)
    for i in range(n):
        yy = y0 + 6 + i * ((y1 - y0 - 8) // max(1, n - 1))
        x = x0 + 8 + (i * 37) % 60
        d.line([x, yy, x + 26, yy], fill=light, width=2)

def rain_streaks(d, box, n, color=(215, 225, 235)):
    x0, y0, x1, y1 = box
    for _ in range(n):
        rx = x0 + random.randint(0, max(1, x1 - x0))
        ry = y0 + random.randint(0, max(1, y1 - y0))
        d.line([rx, ry, rx - 4, ry + 12], fill=color, width=2)

def buildings(d, x, ybase, heights, w, gap, color, lit_frac=0.35,
              lit=(255, 214, 110), shade=None):
    """Row of buildings; some windows lit warm. Optional darker
    side-shade strip on each building for depth."""
    cx = x
    for hgt in heights:
        d.rectangle([cx, ybase - hgt, cx + w, ybase], fill=color)
        if shade:
            d.rectangle([cx + w - 5, ybase - hgt, cx + w, ybase],
                        fill=shade)
        for wy in range(ybase - hgt + 6, ybase - 6, 12):
            for wx in range(cx + 4, cx + w - 4, 10):
                if random.random() < lit_frac:
                    d.rectangle([wx, wy, wx + 4, wy + 5], fill=lit)
        cx += w + gap

def spark(d, pts, color, width=3):
    d.line(pts, fill=color, width=width, joint="curve")
    for (px, py) in pts:
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=color)

def bird(d, bx, by, color):
    d.arc([bx, by, bx + 10, by + 6], 180, 360, fill=color, width=2)

def speckle(d, box, n):
    """Seeded grain dots only (random module, deterministic)."""
    x0, y0, x1, y1 = box
    for _ in range(n):
        gx = random.randint(x0, x1)
        gy = random.randint(y0, y1)
        v = random.randint(0, 1)
        c = (255, 255, 255) if v else (60, 50, 40)
        d.point((gx, gy), fill=c)

# ---------------------------------------------------------- big scenes
def scene_gulf(d, x, y, w, h):
    """01 GULF — dusk refinery: gradient sky, sun + sea reflection,
    layered refinery (hazy far stacks, dark near plant), tanker with
    hull shading + containers + wake, Brent sparkline to $97."""
    vgrad(d, (x, y, x + w, y + h),
          (244, 138, 58), (196, 74, 28))
    sun_glow(d, x + w - 50, y + 28, 17, (255, 226, 150),
             (255, 198, 110))
    # sun reflection path on the sea (drawn later over the water)
    for bx, by in ((x + 150, y + 16), (x + 168, y + 24), (x + 186, y + 14)):
        bird(d, bx, by, (40, 28, 20))
    # far hazy stacks (background layer, muted)
    for sx in (x + 130, x + 158):
        d.rectangle([sx, y + 40, sx + 7, y + 62], fill=(120, 84, 62))
        d.ellipse([sx - 3, y + 34, sx + 10, y + 44], fill=(150, 118, 96))
    # near refinery block: dark silhouette + side shade + lit windows
    d.rectangle([x + 8, y + 54, x + 122, y + h - 34], fill=(38, 28, 20))
    d.rectangle([x + 100, y + 64, x + 122, y + h - 34], fill=(24, 18, 13))
    for wx in range(x + 14, x + 96, 16):
        d.rectangle([wx, y + 62, wx + 6, y + 68], fill=(255, 190, 90))
    # three stacks with flames + layered smoke puffs
    for sx in (x + 22, x + 52, x + 84):
        d.rectangle([sx, y + 28, sx + 8, y + 54], fill=(30, 22, 16))
        d.ellipse([sx - 2, y + 22, sx + 10, y + 32], fill=(255, 150, 40))
        d.ellipse([sx + 1, y + 25, sx + 7, y + 30], fill=(255, 220, 120))
    for (sx, sy, sr, col) in ((x + 26, y + 20, 9, (110, 90, 78)),
                              (x + 42, y + 12, 12, (128, 104, 90)),
                              (x + 60, y + 18, 8, (96, 78, 66)),
                              (x + 88, y + 14, 10, (118, 96, 82))):
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=col)
    # drone silhouette + its ground shadow line
    d.line([x + 148, y + 24, x + 180, y + 24], fill=(28, 22, 16), width=3)
    d.ellipse([x + 159, y + 21, x + 169, y + 27], fill=(28, 22, 16))
    d.line([x + 164, y + 27, x + 164, y + 34], fill=(28, 22, 16), width=2)
    # sea + sun reflection streaks + tanker
    water(d, (x, y + h - 34, x + w, y + h), (44, 76, 92), n=3)
    for ry in range(y + h - 30, y + h - 2, 7):
        rw = 10 + (ry - (y + h - 30)) // 2
        d.line([x + w - 50 - rw, ry, x + w - 50 + rw, ry],
               fill=(255, 210, 130), width=2)
    d.polygon([(x + 128, y + h - 34), (x + 252, y + h - 34),
               (x + 242, y + h - 12), (x + 138, y + h - 12)],
              fill=(20, 18, 16))
    d.polygon([(x + 128, y + h - 34), (x + 252, y + h - 34),
               (x + 250, y + h - 28), (x + 130, y + h - 28)],
              fill=(46, 40, 36))
    for i, cx in enumerate(range(x + 146, x + 232, 22)):
        col = (182, 32, 26) if i % 2 == 0 else (222, 172, 58)
        d.rectangle([cx, y + h - 48, cx + 18, y + h - 34], fill=col)
        d.rectangle([cx, y + h - 48, cx + 18, y + h - 44], fill=(240, 235, 220))
    d.rectangle([x + 234, y + h - 54, x + 252, y + h - 34],
                fill=(238, 231, 214))
    d.rectangle([x + 234, y + h - 54, x + 240, y + h - 34],
                fill=(200, 192, 176))
    # tanker wake
    d.line([x + 252, y + h - 10, x + w - 6, y + h - 10],
           fill=(220, 230, 235), width=2)
    # Brent sparkline rising across the sea, $97 tag
    pts = [(x + 14, y + h - 8), (x + 60, y + h - 12), (x + 110, y + h - 6),
           (x + 165, y + h - 16), (x + 215, y + h - 22), (x + 262, y + h - 26)]
    spark(d, pts, (255, 226, 150))
    tag_chip(d, x + 250, y + h - 42, "$97", GA(12), (16, 16, 16),
             (255, 226, 150), h=17)

def scene_storm(d, x, y, w, h):
    """02 STORM — nor'easter: gradient night sky, two skyline layers
    (hazy far, dark near), mostly-dark windows (blackout), deflated
    balloon with shading + folds + strings, leaning pole with sagging
    wire + spark, wet street with stretched window reflections."""
    vgrad(d, (x, y, x + w, y + h), (30, 40, 52), (64, 76, 88))
    rain_streaks(d, (x, y, x + w, y + h), 52)
    # far hazy skyline (background layer)
    buildings(d, x + 22, y + h - 26, [40, 54, 36, 60, 46], 30, 6,
              (58, 70, 82), lit_frac=0.0)
    # near dark skyline, ~15% windows lit: the blackout is the story
    buildings(d, x + 10, y + h - 22, [52, 70, 44, 78, 58, 66], 34, 8,
              (18, 22, 28), lit_frac=0.15, shade=(8, 10, 14))
    # deflated parade balloon: shaded (dark underside), fold lines,
    # highlight arc, trailing strings
    d.ellipse([x + 148, y + 16, x + 292, y + 62], fill=(182, 32, 26))
    d.ellipse([x + 148, y + 40, x + 292, y + 62], fill=(140, 24, 18))
    d.ellipse([x + 148, y + 16, x + 292, y + 40], fill=(205, 60, 44))
    d.arc([x + 160, y + 20, x + 280, y + 44], 200, 340,
          fill=(255, 120, 100), width=3)
    d.line([x + 180, y + 22, x + 205, y + 58], fill=(110, 30, 22), width=2)
    d.line([x + 235, y + 20, x + 250, y + 60], fill=(110, 30, 22), width=2)
    d.line([x + 205, y + 58, x + 215, y + 74], fill=(230, 230, 230), width=1)
    d.line([x + 250, y + 60, x + 258, y + 76], fill=(230, 230, 230), width=1)
    # leaning utility pole with sagging wire and sparking tip
    d.line([x + 40, y + 56, x + 52, y + h - 22], fill=(14, 16, 20), width=4)
    d.line([x + 52, y + h - 22, x + 150, y + h - 40], fill=(14, 16, 20),
           width=2)
    sun_glow(d, x + 52, y + 56, 3, (255, 214, 110), (255, 200, 90), halo_r=5)
    # wet street: dark asphalt + stretched warm reflections + puddle moon
    d.rectangle([x, y + h - 22, x + w, y + h], fill=(24, 30, 38))
    for rx in range(x + 16, x + w - 20, 46):
        d.rectangle([rx, y + h - 18, rx + 18, y + h - 6],
                    fill=(255, 214, 110))
        d.rectangle([rx + 4, y + h - 5, rx + 14, y + h - 2],
                    fill=(200, 170, 90))
    d.ellipse([x + 250, y + h - 20, x + 290, y + h - 8],
              fill=(255, 226, 150))
    d.ellipse([x + 258, y + h - 16, x + 282, y + h - 10],
              fill=(240, 210, 130))

def scene_g20(d, x, y, w, h):
    """03 G20 — Florida summit: gradient sky, sun + haze, two skyline
    layers with a tower crane, sea with sparkle + sailboat + reflection,
    sand strip, two palms with fronds + shadows, summit table with
    cloth folds, chairs, flags, G20 plaque."""
    vgrad(d, (x, y, x + w, y + h), (150, 192, 214), (228, 238, 240))
    sun_glow(d, x + w - 46, y + 24, 15, (255, 234, 170),
             (255, 242, 200))
    # far hazy skyline, then nearer mid-tone towers
    buildings(d, x + 30, y + 58, [26, 38, 22, 32], 26, 6,
              (170, 190, 200), lit_frac=0.0)
    buildings(d, x + 14, y + 62, [34, 48, 28, 42, 36], 30, 7,
              (140, 164, 178), lit_frac=0.0, shade=(118, 142, 156))
    # tower crane over the skyline
    d.line([x + 250, y + 20, x + 250, y + 62], fill=(120, 140, 155),
           width=2)
    d.line([x + 250, y + 24, x + 282, y + 24], fill=(120, 140, 155),
           width=2)
    d.line([x + 250, y + 24, x + 250, y + 44], fill=(120, 140, 155),
           width=1)
    # sea with sparkle + sailboat + reflection
    water(d, (x, y + 62, x + w, y + h), (88, 142, 164), n=3)
    for sx in range(x + 20, x + w - 30, 34):
        d.ellipse([sx, y + 78, sx + 10, y + 82], fill=(255, 255, 255))
    d.polygon([(x + 60, y + 92), (x + 84, y + 92), (x + 78, y + 84),
               (x + 66, y + 84)], fill=(255, 255, 255))
    d.polygon([(x + 62, y + 94), (x + 82, y + 94), (x + 76, y + 102),
               (x + 68, y + 102)], fill=(200, 220, 228))
    d.line([x + 72, y + 84, x + 72, y + 70], fill=(60, 60, 60), width=2)
    d.polygon([(x + 72, y + 70), (x + 86, y + 74), (x + 72, y + 78)],
              fill=(182, 32, 26))
    # sand strip with a few shell dots
    d.rectangle([x, y + h - 18, x + w, y + h], fill=(234, 216, 172))
    for sx in (x + 40, x + 130, x + 240, x + 290):
        d.ellipse([sx, y + h - 10, sx + 5, y + h - 6], fill=(200, 180, 140))
    # palms: trunk + five fronds each + ground shadow
    for px, lean in ((x + 26, -1), (x + w - 30, 1)):
        d.ellipse([px - 12, y + h - 20, px + 14, y + h - 14],
                  fill=(200, 182, 140))
        d.line([px, y + h - 18, px + lean * 6, y + 40], fill=(90, 70, 40),
               width=4)
        for k in range(5):
            ang = -70 + k * 35
            ex = px + lean * 6 + int(20 * math.cos(math.radians(ang)))
            ey = y + 40 + int(12 * math.sin(math.radians(ang)))
            d.line([px + lean * 6, y + 40, ex, ey], fill=(52, 104, 64),
                   width=3)
    # summit table: white cloth, fold shadows, chairs, two flags, plaque
    d.rectangle([x + 96, y + h - 52, x + 224, y + h - 18],
                fill=(246, 242, 230))
    d.rectangle([x + 96, y + h - 52, x + 224, y + h - 44],
                fill=(255, 255, 255))
    for fx in (x + 130, x + 165, x + 198):
        d.line([fx, y + h - 44, fx, y + h - 18], fill=(210, 204, 190),
               width=1)
    for cx in (x + 108, x + 200):
        d.rectangle([cx, y + h - 40, cx + 14, y + h - 18], fill=(90, 70, 40))
        d.rectangle([cx, y + h - 40, cx + 14, y + h - 36], fill=(120, 96, 60))
    for fx, col in ((x + 118, (182, 32, 26)), (x + 196, (36, 74, 138))):
        d.line([fx, y + h - 66, fx, y + h - 52], fill=(60, 60, 60), width=2)
        d.polygon([(fx, y + h - 66), (fx + 16, y + h - 62),
                   (fx, y + h - 58)], fill=col)
    tag_chip(d, x + 148, y + h - 40, "G20", GA(12), (255, 255, 255), INK,
             h=16)

BIG = [
    dict(num=1, kicker="GULF", tag="REPORTED",
         head="GULF WIDENS",
         body="Kuwait drone kills two Italians; Jazan refinery hit, one "
              "dead. Brent holds near $97.",
         scene=scene_gulf),
    dict(num=2, kicker="STORM", tag="OFFICIAL",
         head="STORM SWAMPS THANKSGIVING",
         body="Nor'easter cuts power to 900,000 on the US East Coast; the "
              "100th Macy's parade is postponed.",
         scene=scene_storm),
    dict(num=3, kicker="SUMMIT", tag="REPORTED",
         head="PUTIN INVITED TO FLORIDA",
         body="Trump says Putin \u201ccertainly can\u201d come to the Dec "
              "14\u201315 G20 \u2014 and urges a Ukraine deal.",
         scene=scene_g20),
]

# --------------------------------------------------------- tile scenes
# Each tile is 188x32 — small, so detail = layered shapes, shading,
# a lit window or two, and one clear focal device. All keep the r4
# data devices (tariff bars, star ring, candlesticks, radar, ...).

def t04(d, x, y, w, h):  # TARIFFS — ship + crane + tariff bars
    vgrad(d, (x, y, x + w, y + h), (216, 192, 160), (186, 156, 122))
    water(d, (x, y + 24, x + w, y + h), (64, 96, 114), n=2)
    d.polygon([(x + 8, y + 24), (x + 112, y + 24), (x + 104, y + h - 4),
               (x + 16, y + h - 4)], fill=(26, 26, 28))
    d.polygon([(x + 8, y + 24), (x + 112, y + 24), (x + 110, y + h - 10),
               (x + 10, y + h - 10)], fill=(52, 52, 56))
    for i, col in enumerate(((182, 32, 26), (36, 74, 138), (222, 172, 58))):
        d.rectangle([x + 20 + i * 28, y + 6, x + 44 + i * 28, y + 24],
                    fill=col)
        d.rectangle([x + 20 + i * 28, y + 6, x + 44 + i * 28, y + 9],
                    fill=(240, 235, 220))
    # crane with jib + hanging hook cable
    d.line([x + 118, y + 4, x + 118, y + 24], fill=(60, 55, 48), width=2)
    d.line([x + 118, y + 6, x + 134, y + 6], fill=(60, 55, 48), width=2)
    d.line([x + 134, y + 6, x + 134, y + 12], fill=(60, 55, 48), width=1)
    d.rectangle([x + 131, y + 12, x + 137, y + 16], fill=(40, 38, 34))
    # tariff bars: 20% / 15% / 15% with a baseline
    d.line([x + 138, y + h - 4, x + w - 4, y + h - 4], fill=INK, width=1)
    for i, bh in enumerate((20, 14, 14)):
        bx = x + 140 + i * 15
        d.rectangle([bx, y + h - 4 - bh, bx + 10, y + h - 4], fill=RED)
        d.rectangle([bx, y + h - 4 - bh, bx + 10, y + h - 1 - bh],
                    fill=(240, 90, 80))
        d.text((bx + 1, y + h - 4 - bh - 9), str(20 if i == 0 else 15),
               font=GA(8), fill=INK)

def t05(d, x, y, w, h):  # GAZA — ruined skyline, dust, broken wall
    vgrad(d, (x, y, x + w, y + h), (198, 170, 132), (164, 134, 98))
    # dust clouds behind the ruins
    for (dx, dy, dr) in ((x + 60, y + 10, 12), (x + 130, y + 16, 15),
                         (x + 170, y + 8, 9)):
        d.ellipse([dx - dr, dy - dr, dx + dr, dy + dr], fill=(150, 130, 105))
        d.ellipse([dx - dr + 4, dy - dr + 3, dx + dr - 4, dy + dr - 4],
                  fill=(168, 146, 120))
    for i, bh in enumerate((24, 16, 28, 12, 20)):
        bx = x + 8 + i * 36
        d.rectangle([bx, y + h - bh, bx + 26, y + h], fill=(48, 40, 34))
        d.rectangle([bx + 20, y + h - bh, bx + 26, y + h], fill=(30, 24, 20))
        d.polygon([(bx, y + h - bh), (bx + 8, y + h - bh - 7),
                   (bx + 16, y + h - bh)], fill=(48, 40, 34))
    for wx in range(x + 14, x + 160, 18):
        d.rectangle([wx, y + h - 8, wx + 6, y + h - 2], fill=(255, 214, 110))
    # rubble at the base
    for rx in range(x + 10, x + 170, 22):
        d.polygon([(rx, y + h), (rx + 6, y + h - 5), (rx + 12, y + h)],
                  fill=(70, 58, 46))

def t06(d, x, y, w, h):  # EU — star ring on deep blue + gold bar
    d.rectangle([x, y, x + w, y + h], fill=(28, 54, 128))
    d.rectangle([x, y, x + w, y + 4], fill=(38, 68, 150))
    cx, cy = x + w // 2, y + h // 2
    for k in range(12):
        a = math.radians(k * 30 - 90)
        sx = cx + int(12 * math.cos(a))
        sy = cy + int(12 * math.sin(a))
        r = 3
        pts = []
        for j in range(10):
            aa = math.radians(-90 + j * 36)
            rr = r if j % 2 == 0 else r * 0.45
            pts.append((sx + rr * math.cos(aa), sy + rr * math.sin(aa)))
        d.polygon(pts, fill=(255, 220, 80))
    d.rectangle([x + w - 36, y + h - 12, x + w - 6, y + h - 6],
                fill=(255, 220, 80))
    d.rectangle([x + 6, y + 6, x + 30, y + 10], fill=(255, 220, 80))

def t07(d, x, y, w, h):  # ECB — bank facade, pediment, columns, steps
    d.rectangle([x, y, x + w, y + h], fill=(214, 202, 172))
    d.rectangle([x, y, x + w, y + 3], fill=(228, 218, 190))
    d.polygon([(x + 58, y + 2), (x + 130, y + 2), (x + 94, y + 16)],
              fill=(138, 118, 88))
    d.ellipse([x + 88, y + 6, x + 100, y + 14], fill=(255, 220, 80))
    for cx in range(x + 66, x + 122, 14):
        d.rectangle([cx, y + 18, cx + 6, y + h - 6], fill=(118, 100, 74))
        d.rectangle([cx + 4, y + 18, cx + 6, y + h - 6], fill=(96, 82, 60))
        d.rectangle([cx - 1, y + 16, cx + 7, y + 19], fill=(138, 118, 88))
    # dark doorway between columns
    d.rectangle([x + 90, y + h - 14, x + 98, y + h - 6], fill=(40, 34, 28))
    d.rectangle([x + 56, y + h - 8, x + 132, y + h - 4], fill=(118, 100, 74))
    d.rectangle([x + 50, y + h - 4, x + 138, y + h - 2], fill=(96, 82, 60))

def t08(d, x, y, w, h):  # MARKETS — rising candlesticks + trend arrow
    d.rectangle([x, y, x + w, y + h], fill=(24, 56, 40))
    for gy in range(y + 8, y + h, 10):
        d.line([x, gy, x + w, gy], fill=(36, 72, 54), width=1)
    for i in range(6):
        bx = x + 12 + i * 28
        lo = y + 28 - i * 3
        hi = lo - 8 - i
        d.line([bx + 5, lo + 4, bx + 5, hi - 4], fill=(120, 220, 140),
               width=1)
        d.rectangle([bx, hi, bx + 10, lo], fill=(90, 200, 120))
        d.rectangle([bx, hi, bx + 10, hi + 3], fill=(140, 230, 160))
    d.line([x + 8, y + 28, x + w - 8, y + 4], fill=(255, 220, 80), width=2)
    d.polygon([(x + w - 14, y + 2), (x + w - 4, y + 4), (x + w - 12, y + 10)],
              fill=(255, 220, 80))

def t09(d, x, y, w, h):  # CHIPS — chip + circuit traces + pins
    d.rectangle([x, y, x + w, y + h], fill=(22, 48, 40))
    d.rectangle([x + 78, y + 6, x + 112, y + h - 6], fill=(16, 32, 26))
    d.rectangle([x + 84, y + 12, x + 106, y + h - 12], fill=(90, 200, 120))
    d.rectangle([x + 84, y + 12, x + 106, y + 15], fill=(140, 230, 160))
    d.text((x + 90, y + 13), "AI", font=GA(9), fill=(16, 32, 26))
    for px in range(x + 78, x + 113, 8):
        d.line([px, y + 2, px, y + 6], fill=(150, 220, 170), width=2)
        d.line([px, y + h - 6, px, y + h - 2], fill=(150, 220, 170), width=2)
    for py in range(y + 8, y + h - 4, 8):
        d.line([x + 74, py, x + 78, py], fill=(150, 220, 170), width=2)
        d.line([x + 112, py, x + 116, py], fill=(150, 220, 170), width=2)
    # circuit traces with right-angle bends + node dots
    d.line([x + 18, y + 8, x + 60, y + 8], fill=(150, 220, 170), width=2)
    d.line([x + 18, y + 24, x + 60, y + 24], fill=(150, 220, 170), width=2)
    d.line([x + 60, y + 8, x + 60, y + 24], fill=(150, 220, 170), width=2)
    for (tx, ty) in ((x + 18, y + 8), (x + 18, y + 24), (x + 60, y + 8)):
        d.ellipse([tx - 2, ty - 2, tx + 2, ty + 2], fill=(150, 220, 170))

def t10(d, x, y, w, h):  # BANGKOK — refinery flame, smoke, lit windows
    vgrad(d, (x, y, x + w, y + h), (234, 152, 70), (190, 96, 42))
    d.rectangle([x + 20, y + 18, x + 150, y + h], fill=(36, 26, 20))
    d.rectangle([x + 20, y + 18, x + 150, y + 22], fill=(52, 38, 28))
    d.rectangle([x + 40, y + 6, x + 46, y + 18], fill=(36, 26, 20))
    d.ellipse([x + 32, y + 0, x + 54, y + 12], fill=(255, 160, 50))
    d.ellipse([x + 38, y + 4, x + 48, y + 10], fill=(255, 220, 120))
    d.rectangle([x + 90, y + 12, x + 140, y + h], fill=(26, 20, 16))
    for wx in range(x + 96, x + 136, 12):
        d.rectangle([wx, y + 18, wx + 5, y + 24], fill=(255, 214, 110))
    d.ellipse([x + 150, y + 4, x + 168, y + 14], fill=(120, 100, 88))
    d.ellipse([x + 156, y + 8, x + 164, y + 12], fill=(140, 120, 104))
    # flame glow on the wall below
    d.ellipse([x + 30, y + 12, x + 56, y + 20], fill=(255, 190, 90))

def t11(d, x, y, w, h):  # TAIWAN — hills, landing craft, bridge, boats
    vgrad(d, (x, y, x + w, y + h), (148, 178, 200), (190, 210, 224))
    d.polygon([(x, y + h), (x + 58, y + 12), (x + 118, y + h)],
              fill=(106, 138, 118))
    d.polygon([(x + 58, y + 12), (x + 78, y + 30), (x + 118, y + h),
               (x + 40, y + h)], fill=(88, 118, 100))
    d.polygon([(x + 100, y + h), (x + 150, y + 18), (x + 188, y + h)],
              fill=(86, 118, 102))
    water(d, (x, y + 26, x + w, y + h), (64, 106, 138), n=2)
    # floating bridge: deck + pillars + a small vehicle
    d.rectangle([x + 58, y + 22, x + 128, y + 30], fill=(56, 56, 60))
    d.line([x + 58, y + 22, x + 128, y + 22], fill=(220, 220, 220), width=2)
    for px in (x + 70, x + 92, x + 114):
        d.line([px, y + 30, px, y + h - 4], fill=(40, 40, 44), width=2)
    d.rectangle([x + 84, y + 16, x + 96, y + 22], fill=(182, 32, 26))
    d.polygon([(x + 140, y + 30), (x + 158, y + 30), (x + 152, y + 24),
               (x + 146, y + 24)], fill=(220, 220, 220))

def t12(d, x, y, w, h):  # LATVIA — radar arcs, pines, drone dot
    d.rectangle([x, y, x + w, y + h], fill=(30, 48, 40))
    d.ellipse([x + w - 22, y + 2, x + w - 10, y + 14], fill=(255, 220, 80))
    for r in (8, 16, 24):
        d.arc([x + w // 2 - r, y + h - 4 - r, x + w // 2 + r,
               y + h - 4 + r], 180, 360, fill=(120, 220, 140), width=2)
    d.line([x + w // 2, y + h - 4, x + w // 2 + 18, y + 6],
           fill=(120, 220, 140), width=2)
    d.ellipse([x + w // 2 - 3, y + h - 7, x + w // 2 + 3, y + h - 1],
              fill=(255, 120, 80))
    d.ellipse([x + 20, y + 6, x + 26, y + 10], fill=(255, 220, 80))
    # layered pines: two-tone triangles + trunks
    for px in range(x + 6, x + w - 6, 14):
        d.line([px + 5, y + h - 8, px + 5, y + h - 2], fill=(60, 44, 30),
               width=2)
        d.polygon([(px, y + h - 2), (px + 5, y + h - 16),
                   (px + 10, y + h - 2)], fill=(20, 56, 32))
        d.polygon([(px + 2, y + h - 6), (px + 5, y + h - 14),
                   (px + 8, y + h - 6)], fill=(34, 78, 46))

def t13(d, x, y, w, h):  # N. KOREA — missile pad, smoke, fence
    vgrad(d, (x, y, x + w, y + h), (118, 108, 98), (160, 148, 132))
    d.rectangle([x, y + h - 8, x + w, y + h], fill=(56, 54, 48))
    d.rectangle([x, y + h - 8, x + w, y + h - 5], fill=(72, 70, 62))
    # missile: white body, red tip, fin, shadow at base
    d.rectangle([x + 88, y + 6, x + 96, y + h - 8], fill=(225, 225, 225))
    d.rectangle([x + 92, y + 6, x + 96, y + h - 8], fill=(200, 200, 200))
    d.polygon([(x + 88, y + 6), (x + 92, y - 2), (x + 96, y + 6)],
              fill=(182, 32, 26))
    d.polygon([(x + 88, y + h - 14), (x + 82, y + h - 8),
               (x + 88, y + h - 8)], fill=(180, 180, 180))
    d.ellipse([x + 82, y + h - 10, x + 102, y + h - 6], fill=(40, 38, 34))
    for (sx, sy, sr) in ((x + 70, y + 24, 10), (x + 56, y + 16, 12),
                         (x + 110, y + 28, 8)):
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(205, 200, 190))
    # fence: posts + two wires
    for fx in range(x + 6, x + 60, 10):
        d.line([fx, y + h - 14, fx, y + h - 8], fill=(40, 40, 40), width=1)
    d.line([x + 6, y + h - 13, x + 58, y + h - 13], fill=(40, 40, 40),
           width=1)
    d.line([x + 6, y + h - 10, x + 58, y + h - 10], fill=(40, 40, 40),
           width=1)

def t14(d, x, y, w, h):  # INDONESIA — volcano, snow cap, jungle, river
    vgrad(d, (x, y, x + w, y + h), (222, 202, 162), (180, 160, 120))
    sun_glow(d, x + w - 26, y + 8, 6, (255, 226, 150),
             (255, 220, 130), halo_r=5)
    d.polygon([(x + 20, y + h), (x + 94, y + 4), (x + 168, y + h)],
              fill=(86, 98, 78))
    d.polygon([(x + 94, y + 4), (x + 130, y + h), (x + 168, y + h)],
              fill=(68, 80, 62))
    d.polygon([(x + 82, y + 12), (x + 94, y + 4), (x + 106, y + 12),
               (x + 100, y + 18), (x + 88, y + 18)], fill=(245, 245, 240))
    # jungle band with tree dots + a winding river
    d.rectangle([x, y + h - 10, x + w, y + h], fill=(54, 106, 66))
    for tx in range(x + 8, x + w - 8, 14):
        d.ellipse([tx, y + h - 14, tx + 8, y + h - 8], fill=(40, 84, 52))
    d.line([x + 94, y + h - 10, x + 80, y + h], fill=(120, 180, 200),
           width=4)
    d.line([x + 88, y + h - 10, x + 84, y + h], fill=(150, 205, 220),
           width=2)

def t15(d, x, y, w, h):  # BANGLADESH — factory, chimney, truck
    vgrad(d, (x, y, x + w, y + h), (202, 182, 152), (170, 148, 118))
    d.rectangle([x + 10, y + 14, x + 120, y + h - 8], fill=(118, 88, 68))
    d.rectangle([x + 10, y + 14, x + 120, y + 18], fill=(138, 106, 84))
    d.rectangle([x + 30, y + 2, x + 38, y + 14], fill=(118, 88, 68))
    d.ellipse([x + 26, y - 2, x + 42, y + 6], fill=(150, 130, 105))
    d.ellipse([x + 30, y + 0, x + 40, y + 4], fill=(168, 148, 122))
    for wx in range(x + 18, x + 112, 16):
        d.rectangle([wx, y + 20, wx + 8, y + 28], fill=(255, 220, 140))
    # road + truck with cab, cargo, wheels, shadow
    d.rectangle([x, y + h - 8, x + w, y + h], fill=(60, 58, 54))
    d.ellipse([x + 128, y + h - 8, x + 174, y + h - 5], fill=(44, 42, 40))
    d.rectangle([x + 130, y + h - 16, x + 172, y + h - 8],
                fill=(36, 74, 138))
    d.rectangle([x + 130, y + h - 16, x + 172, y + h - 13],
                fill=(60, 100, 160))
    d.ellipse([x + 136, y + h - 8, x + 142, y + h - 2], fill=(18, 18, 18))
    d.ellipse([x + 160, y + h - 8, x + 166, y + h - 2], fill=(18, 18, 18))

def t16(d, x, y, w, h):  # HUNGER — cracked earth, acacia, sun, birds
    vgrad(d, (x, y, x + w, y + h), (234, 202, 142), (206, 166, 104))
    sun_glow(d, x + w - 24, y + 10, 8, (255, 220, 120),
             (255, 210, 100), halo_r=6)
    d.rectangle([x, y + 20, x + w, y + h], fill=(172, 132, 90))
    d.rectangle([x, y + 20, x + w, y + 23], fill=(188, 148, 104))
    # cracks
    d.line([x + 20, y + 22, x + 60, y + 32], fill=(118, 86, 54), width=2)
    d.line([x + 60, y + 32, x + 120, y + 24], fill=(118, 86, 54), width=2)
    d.line([x + 120, y + 24, x + 170, y + 34], fill=(118, 86, 54), width=2)
    d.line([x + 60, y + 32, x + 70, y + h - 2], fill=(118, 86, 54),
           width=1)
    # acacia: trunk + flat canopy + ground shadow
    d.ellipse([x + 118, y + h - 4, x + 150, y + h - 1], fill=(140, 106, 70))
    d.line([x + 130, y + 20, x + 134, y + 8], fill=(88, 68, 48), width=3)
    d.ellipse([x + 112, y + 0, x + 152, y + 10], fill=(88, 118, 58))
    d.ellipse([x + 118, y + 2, x + 146, y + 8], fill=(104, 134, 70))
    for bx in (x + 40, x + 70, x + 100):
        bird(d, bx, y + 4, (40, 40, 40))

def t17(d, x, y, w, h):  # NFL — rainy field, goalposts, floodlight
    d.rectangle([x, y, x + w, y + h], fill=(26, 66, 38))
    d.rectangle([x, y, x + w, y + 3], fill=(34, 80, 48))
    rain_streaks(d, (x, y, x + w, y + h), 16, color=(200, 215, 225))
    # yard lines
    for lx in range(x + 60, x + w - 10, 30):
        d.line([lx, y + 4, lx, y + h - 4], fill=(120, 180, 130), width=1)
    # goalposts with crossbar + shadow
    d.line([x + 30, y + 6, x + 30, y + h - 6], fill=(255, 255, 255), width=2)
    d.line([x + 30, y + 6, x + 46, y + 6], fill=(255, 255, 255), width=2)
    d.line([x + 30, y + 6, x + 14, y + 6], fill=(255, 255, 255), width=2)
    d.line([x + 32, y + h - 6, x + 32, y + h - 2], fill=(200, 200, 200),
           width=2)
    # floodlight pole + glow + light cone
    d.ellipse([x + w - 28, y + 2, x + w - 10, y + 20],
              fill=(255, 240, 180))
    d.polygon([(x + w - 28, y + 12), (x + w - 10, y + 12),
               (x + w + 6, y + h - 4), (x + w - 44, y + h - 4)],
              fill=(255, 240, 180))
    d.line([x + w - 19, y + 20, x + w - 19, y + h - 4],
           fill=(220, 220, 220), width=2)
    # the ball mid-kick
    d.ellipse([x + 110, y + h - 12, x + 118, y + h - 6], fill=(120, 84, 50))
    d.line([x + 60, y + h - 4, x + 130, y + h - 4], fill=(255, 255, 255),
           width=1)

def t18(d, x, y, w, h):  # FOOTBALL — stadium, floodlights, crowd
    vgrad(d, (x, y, x + w, y + h), (56, 66, 108), (98, 108, 150))
    d.rectangle([x, y + 18, x + w, y + h], fill=(36, 86, 52))
    # stadium bowl: outer ring, tier band, pitch ellipse
    d.ellipse([x + 24, y + 18, x + 164, y + 34], fill=(120, 120, 128))
    d.ellipse([x + 30, y + 20, x + 158, y + 32], fill=(205, 205, 205))
    d.ellipse([x + 70, y + 23, x + 118, y + 29], fill=(240, 240, 240))
    d.ellipse([x + 84, y + 24, x + 104, y + 28], fill=(255, 255, 255))
    # floodlight masts with glow
    for fx in (x + 12, x + w - 24):
        d.line([fx + 4, y + 4, fx + 4, y + 18], fill=(200, 200, 200),
               width=2)
        d.ellipse([fx, y + 0, fx + 8, y + 8], fill=(255, 240, 180))
        d.ellipse([fx - 3, y - 3, fx + 11, y + 11], fill=(255, 240, 180))
    # crowd: two rows of coloured dots
    for i in range(24):
        cx = x + 10 + (i * 29) % 168
        cy = y + h - 6 - (i % 2) * 3
        col = ((255, 220, 80), (220, 220, 220), (255, 120, 100))[i % 3]
        d.point((cx, cy), fill=col)
        d.point((cx + 1, cy), fill=col)

TILES = [
    dict(num=4, kicker="TARIFFS", head="Partners hit back",
         body="China calls \u201covercapacity\u201d false; Japan and the EU "
              "push back.",
         scene=t04),
    dict(num=5, kicker="GAZA", head="Nine killed overnight",
         body="Israeli strikes kill nine, including a Hamas deputy "
              "minister.",
         scene=t05),
    dict(num=6, kicker="EU", head="Summit ends in disarray",
         body="No budget deal, no final \u20ac45bn Ukraine loan after "
              "14 hours.",
         scene=t06),
    dict(num=7, kicker="ECB", head="First Spaniard to run ECB",
         body="Hern\u00e1ndez de Cos confirmed as next ECB president, "
              "from 7 Feb.",
         scene=t07),
    dict(num=8, kicker="MARKETS", head="China stocks soar",
         body="Shanghai +3%, CSI 300 +4%, STAR 50 +12% \u2014 the best day "
              "in two years.",
         scene=t08),
    dict(num=9, kicker="CHIPS", head="Nvidia on watch",
         body="S&P puts Nvidia on CreditWatch Negative; shares fell 3.9% "
              "to $149.30.",
         scene=t09),
    dict(num=10, kicker="BANGKOK", head="Refinery blast injures 9",
         body="Blast at Bangchak refinery injures nine, three critical; "
              "plant shuts.",
         scene=t10),
    dict(num=11, kicker="TAIWAN", head="China drills a landing",
         body="Amphibious drills off Fujian build a floating bridge 280 km "
              "from Taiwan.",
         scene=t11),
    dict(num=12, kicker="LATVIA", head="Drone slips into Latvia",
         body="An unidentified drone briefly violates Latvian airspace.",
         scene=t12),
    dict(num=13, kicker="N. KOREA", head="Missiles to Russia halt",
         body="Pyongyang briefly halts missile shipments to Russia, Kyiv "
              "says.",
         scene=t13),
    dict(num=14, kicker="INDONESIA", head="Nickel tycoon \u2018treason\u2019",
         body="Nickel tycoon Arif Kurniawan shows signs of treason, "
              "officials say.",
         scene=t14),
    dict(num=15, kicker="BANGLADESH", head="Brands flee unrest",
         body="Zara and H&M shift ~$254m of orders to India; losses top "
              "$400m.",
         scene=t15),
    dict(num=16, kicker="HUNGER", head="Famine risks rising",
         body="Famine risks rise in 16 hotspots, FAO and WFP warn; Sudan "
              "worst hit.",
         scene=t16),
    dict(num=17, kicker="NFL", head="Bills beat Chiefs in rain",
         body="Tyler Bass's 57-yard field goal as time expires beats the "
              "Chiefs 13\u201310.",
         scene=t17),
    dict(num=18, kicker="FOOTBALL", head="Marseille win, fans riot",
         body="Marseille edge Levski 1\u20130; fan violence injures 11. "
              "Milan win 4\u20132.",
         scene=t18),
]

# ------------------------------------------------------------ briefs 19-30
REGION_COLORS = {
    "ASIA": (182, 32, 26), "EUROPE": (36, 74, 138),
    "AMERICAS": (52, 112, 62), "AFRICA": (196, 112, 24),
    "MIDEAST": (116, 64, 138),
}
BRIEFS = [
    (19, "NEPAL", "ASIA",
     "213 missing Indians to be declared dead after August floods."),
    (20, "GUINEA-BISSAU", "AFRICA",
     "Elections delayed about two years, a year after the coup."),
    (21, "VENEZUELA", "AMERICAS",
     "US and Qatar plan bridge loans to clear Caracas's arrears."),
    (22, "SPAIN", "EUROPE",
     "Snap election Sunday; S\u00e1nchez's eight-year rule at stake."),
    (23, "TURKEY", "MIDEAST",
     "Erdo\u011fan ratifies the Mecca defence pact."),
    (24, "NEW ZEALAND", "ASIA",
     "Coalition loses its parliamentary majority by one seat."),
    (25, "KRASNODAR", "EUROPE",
     "Drone attack sets a Russian oil refinery ablaze."),
    (26, "RUSSIA", "EUROPE",
     "Two grain ships hit near Odesa, carrying 100,000+ tonnes."),
    (27, "CONGO", "AFRICA", "Ebola cases pass 12,000, with 5,904 deaths."),
    (28, "NORSE ATLANTIC", "EUROPE",
     "Carrier grounds all flights amid critical finances."),
    (29, "CHINA", "ASIA",
     "Industrial profits jump 20.1% in October on AI demand."),
    (30, "IRAN", "MIDEAST",
     "FM warns a foreign military presence would raise tensions."),
]

# ------------------------------------------------------------- story map
MAP_X, MAP_Y, MAP_W, MAP_H = 22, 756, 690, 88
CONTINENTS = [
    [(40, 12), (120, 4), (200, 8), (215, 24), (190, 52), (150, 64),
     (110, 58), (70, 42), (45, 24)],
    [(228, 6), (244, 4), (250, 12), (238, 18)],
    [(215, 64), (255, 58), (270, 72), (250, 90), (225, 88)],
    [(350, 6), (395, 2), (405, 16), (385, 26), (360, 24),
     (345, 14)],
    [(350, 30), (400, 26), (420, 40), (405, 72), (375, 90),
     (355, 62), (345, 44)],
    [(410, 6), (520, 0), (620, 4), (660, 20), (640, 52), (580, 64),
     (520, 58), (460, 52), (420, 34)],
    [(600, 74), (665, 70), (675, 84), (640, 92), (605, 86)],
]
PINS = [
    (1, 472, 32), (2, 192, 30), (3, 172, 46), (4, 596, 18),
    (5, 440, 36), (6, 356, 14), (7, 372, 6), (8, 612, 26),
    (9, 92, 30), (10, 556, 46), (11, 622, 44), (12, 392, 4),
    (13, 640, 14), (14, 588, 66), (15, 548, 40), (16, 432, 54),
    (17, 184, 22), (18, 346, 26),
]

def draw_map(d):
    d.rectangle([MAP_X, MAP_Y, MAP_X + MAP_W, MAP_Y + MAP_H], fill=SEA,
                outline=(160, 168, 162), width=2)
    for gx in range(MAP_X + 70, MAP_X + MAP_W, 70):
        d.line([gx, MAP_Y, gx, MAP_Y + MAP_H], fill=(188, 198, 202),
               width=1)
    for gy in range(MAP_Y + 22, MAP_Y + MAP_H, 22):
        d.line([MAP_X, gy, MAP_X + MAP_W, gy], fill=(188, 198, 202),
               width=1)
    for poly in CONTINENTS:
        pts = [(MAP_X + px, MAP_Y + py) for (px, py) in poly]
        d.polygon(pts, fill=SAGE, outline=(130, 144, 112))
    fnt = GA(9)
    for (num, px, py) in PINS:
        cx, cy = MAP_X + px, MAP_Y + py
        d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=INK,
                  outline=(255, 255, 255), width=2)
        t = str(num)
        tw = d.textlength(t, font=fnt)
        d.text((cx - tw / 2, cy - 5), t, font=fnt, fill=(255, 255, 255))

# ------------------------------------------------------------ page build
def draw_masthead(d):
    d.line([22, 10, 1002, 10], fill=INK, width=3)
    d.line([22, 15, 1002, 15], fill=INK, width=1)
    draw_centered_tracked(d, 512, 20, "THE WORLD IN ONE DAY", PF(56),
                          INK, track=3)
    d.line([22, 82, 1002, 82], fill=INK, width=3)
    draw_centered_tracked(d, 512, 88, "FRIDAY 27 NOVEMBER 2026", GA(20),
                          RED, track=4)
    fnt = GAI(14)
    t = "Thirty stories from a world that would not sit still."
    tw = d.textlength(t, font=fnt)
    d.text((512 - tw / 2, 112), t, font=fnt, fill=GREY)

def draw_statband(d):
    y0, y1 = 132, 178
    d.rectangle([22, y0, 1002, y1], fill=NAVY)
    stats = [
        ("BRENT $97", "/bbl \u00b7 NOV HIGH"),
        ("900K", "HOMES WITHOUT POWER"),
        ("20%", "TOP US TARIFF RATE"),
        ("DEC 14\u201315", "G20 SUMMIT \u00b7 FLORIDA"),
    ]
    for i, (val, lab) in enumerate(stats):
        x = 22 + i * 245 + 18
        if i:
            d.line([22 + i * 245, y0 + 8, 22 + i * 245, y1 - 8],
                   fill=(110, 122, 138), width=1)
        # No stroke now: GA21 natural weight. Value at top, label
        # below with a clear gap (label moved to y0+32).
        d.text((x, y0 + 4), val, font=GA(21), fill=(255, 255, 255))
        d.text((x, y0 + 32), lab, font=GA(10), fill=(180, 190, 202))

def draw_timeline(d):
    y = 206
    events = [
        (70, "01:10", "GAZA STRIKES"),
        (340, "05:40", "KUWAIT DRONE ATTACK"),
        (555, "09:15", "JAZAN REFINERY HIT"),
        (780, "13:00", "PARADE POSTPONED"),
        (1170, "19:30", "TRUMP INVITES PUTIN"),
    ]
    for mins, tm, lab in events:
        cx = 22 + int(mins / 1440 * 980)
        fnt = GA(12)
        tw = d.textlength(lab, font=fnt)
        lx = max(22, min(cx - tw / 2, 1002 - tw))
        d.text((lx, 182), lab, font=fnt, fill=INK)
        d.text((cx - d.textlength(tm, font=GA(11)) / 2, y + 7), tm,
               font=GA(11), fill=GREY)
    d.line([22, y, 1002, y], fill=(150, 144, 132), width=2)
    for mins, tm, lab in events:
        cx = 22 + int(mins / 1440 * 980)
        d.ellipse([cx - 5, y - 5, cx + 5, y + 5], fill=RED,
                  outline=(255, 255, 255), width=1)

def draw_big(d, item, x, y):
    w, sh = 320, 116
    item["scene"](d, x, y, w, sh)
    num_badge(d, x + 6, y + 6, item["num"], size=22, fsize=12)
    ky = y + sh + 6
    d.text((x, ky), item["kicker"], font=GA(12), fill=RED)
    tag = item["tag"]
    bg = INK if tag == "OFFICIAL" else (70, 90, 110)
    tag_chip(d, x + w - 68, ky - 1, tag, GA(9), (255, 255, 255), bg, h=14)
    hy = ky + 16
    hy = draw_para(d, x, hy, item["head"], PF(24), w, 27, max_lines=2)
    draw_para(d, x, hy + 2, item["body"], GA(13), w, 16, max_lines=2)

def draw_tiles(d):
    for i, t in enumerate(TILES):
        row, col = divmod(i, 5)
        x = 22 + col * 198
        y = 458 + row * 92
        t["scene"](d, x, y, 188, 32)
        num_badge(d, x + 3, y + 3, t["num"], size=15, fsize=8)
        d.text((x, y + 36), t["kicker"], font=GA(10), fill=RED)
        hl = wrap_lines(d, t["head"], PF(14), 188)
        if len(hl) > 1:
            print("TRIM-WARN tile %d head wraps: %r" % (t["num"], t["head"]))
        hy = y + 48
        for ln in hl[:1]:
            d.text((x, hy), ln, font=PF(14), fill=INK)
        by = hy + 17
        bl = wrap_lines(d, t["body"], GA(11), 188)
        if len(bl) > 2:
            print("TRIM-WARN tile %d body needs %d lines: %r"
                  % (t["num"], len(bl), t["body"][:40]))
        for ln in bl[:2]:
            d.text((x, by), ln, font=GA(11), fill=INK)
            by += 13

def draw_datecheck(d):
    x0, y0, x1, y1 = 722, 756, 1002, 844
    d.rectangle([x0, y0, x1, y1], outline=INK, width=2,
                fill=(252, 248, 238))
    d.rectangle([x0, y0, x1, y0 + 24], fill=RED)
    d.text((x0 + 10, y0 + 3), "DATE CHECK", font=GA(14),
           fill=(255, 255, 255))
    lines = [
        "Friday 27 November 2026",
        "Weekday verified \u00b7 all 30 stories dated 27 Nov",
    ]
    yy = y0 + 27
    for ln in lines:
        d.text((x0 + 10, yy), ln, font=GA(12), fill=INK)
        yy += 14
    d.text((x0 + 10, yy + 2), "HOW SURE:", font=GA(10), fill=GREY)
    yy += 17
    tag_chip(d, x0 + 10, yy, "OFFICIAL", GA(9), (255, 255, 255), INK, h=13)
    tag_chip(d, x0 + 82, yy, "REPORTED", GA(9), (255, 255, 255),
             (70, 90, 110), h=13)
    tag_chip(d, x0 + 158, yy, "CLAIM", GA(9), RED, (238, 231, 214), h=13)

def draw_briefs(d):
    d.text((22, 852), "IN BRIEF \u2014 19\u201330", font=GA(12), fill=RED)
    d.line([22, 868, 1002, 868], fill=INK, width=2)
    for i, (num, region, rcolor, text) in enumerate(BRIEFS):
        col, row = divmod(i, 6)
        x = 22 + col * 500
        y = 874 + row * 17
        lab = "%d %s \u2014 " % (num, region)
        d.text((x, y), lab, font=GA(12), fill=REGION_COLORS[rcolor])
        lx = x + d.textlength(lab, font=GA(12))
        if lx + d.textlength(text, font=GA(12)) > 1002:
            print("TRIM-WARN brief %d too long: %r" % (num, text))
        d.text((lx, y), text, font=GA(12), fill=INK)

def draw_footer(d):
    d.line([22, 984, 1002, 984], fill=INK, width=2)
    fnt = GA(10)
    t = ("Sources: Reuters, AP, BBC, CNN, WSJ, Euronews, TNT Sports "
         "\u2014 27 Nov 2026. Illustrations are drawn scenes, not "
         "photographs.")
    tw = d.textlength(t, font=fnt)
    d.text((512 - tw / 2, 990), t, font=fnt, fill=GREY)
    t2 = "30 STORIES \u00b7 1 PAGE"
    d.text((1002 - d.textlength(t2, font=fnt), 990), t2, font=fnt,
           fill=GREY)

def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    draw_masthead(d)
    draw_statband(d)
    draw_timeline(d)
    for i, item in enumerate(BIG):
        draw_big(d, item, 22 + i * 330, 232)
    draw_tiles(d)
    d.text((22, 740), "STORY LOCATOR", font=GA(12), fill=INK)
    t = "EVERY NUMBER IS A STORY ABOVE"
    d.text((712 - d.textlength(t, font=GA(10)), 742), t, font=GA(10),
           fill=GREY)
    draw_map(d)
    draw_datecheck(d)
    draw_briefs(d)
    draw_footer(d)
    speckle(d, (0, 0, W - 1, H - 1), 900)
    return img

def main():
    img = render()
    img.save(OUT)
    print("wrote", OUT, img.size)

if __name__ == "__main__":
    main()
