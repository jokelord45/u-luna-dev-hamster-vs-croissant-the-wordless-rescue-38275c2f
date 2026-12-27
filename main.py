#!/usr/bin/env python3
"""Wordless rescue: a tiny hamster hauls a giant croissant across a counter.

Procedural picture-book illustration drawn with Pillow at 2x and downscaled
to a clean 1024x1024 PNG. No text anywhere in the image.
"""
import math
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

SS = 2                      # supersample factor
W = H = 1024
CW = W * SS


def s(v):
    return round(v * SS)


def box(x0, y0, x1, y1):
    return [s(x0), s(y0), s(x1), s(y1)]


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(img, top, bottom, y0=0, y1=H):
    d = ImageDraw.Draw(img)
    for y in range(y0, y1):
        d.line([(0, s(y)), (CW, s(y) + SS)], fill=lerp(top, bottom, (y - y0) / max(1, y1 - y0)), width=SS)


def ellipse(d, cx, cy, rx, ry, fill, outline=None, width=1):
    d.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry), fill=fill,
              outline=outline, width=s(width) if outline else 1)


def rot_ellipse(img, cx, cy, rx, ry, angle, fill, outline=None, width=3):
    """Ellipse rotated by angle degrees (counter-clockwise in image space)."""
    pad = 8
    patch = Image.new("RGBA", (s(2 * rx + 2 * pad), s(2 * ry + 2 * pad)), (0, 0, 0, 0))
    pd = ImageDraw.Draw(patch)
    pd.ellipse([s(pad), s(pad), s(2 * rx + pad), s(2 * ry + pad)], fill=fill,
               outline=outline, width=s(width) if outline else 1)
    patch = patch.rotate(angle, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(patch, (round(s(cx) - patch.width / 2), round(s(cy) - patch.height / 2)))


def thick_line(d, pts, fill, width):
    pts = [(s(x), s(y)) for x, y in pts]
    d.line(pts, fill=fill, width=s(width), joint="curve")
    for x, y in (pts[0], pts[-1]):
        r = s(width) / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def soft_shadow(img, cx, cy, rx, ry, alpha=90):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ellipse(d, cx, cy, rx, ry, (90, 45, 20, alpha))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(s(14))))


def arc_line(d, cx, cy, rx, ry, start, end, fill, width):
    d.arc(box(cx - rx, cy - ry, cx + rx, cy + ry), start, end, fill=fill, width=s(width))


# ---------------------------------------------------------------- kitchen
def draw_kitchen(img):
    vgrad(img, (250, 231, 199), (238, 199, 152), 0, 700)
    d = ImageDraw.Draw(img, "RGBA")
    # wall tiles
    for y in range(96, 700, 104):
        d.line([(0, s(y)), (CW, s(y))], fill=(226, 190, 148, 120), width=s(3))
    for row, y in enumerate(range(0, 700, 104)):
        offset = 90 if row % 2 else 0
        for x in range(offset, 1024, 180):
            d.line([(s(x), s(y)), (s(x), s(y + 104))], fill=(226, 190, 148, 90), width=s(3))

    # arched morning window, upper left
    d.rounded_rectangle(box(64, 54, 344, 392), radius=s(130), fill=(255, 250, 238))
    # window view clipped to the arch so hills never spill onto the wall
    view = Image.new("RGBA", img.size, (0, 0, 0, 0))
    vd = ImageDraw.Draw(view)
    vd.rounded_rectangle(box(84, 74, 324, 372), radius=s(112), fill=(188, 224, 232, 255))
    ellipse(vd, 150, 150, 42, 42, (255, 214, 110, 255))                 # sun
    ellipse(vd, 238, 168, 58, 26, (255, 255, 255, 230))                 # clouds
    ellipse(vd, 282, 146, 42, 22, (255, 255, 255, 230))
    ellipse(vd, 140, 368, 150, 72, (168, 205, 160, 255))                # hills
    ellipse(vd, 300, 380, 130, 66, (140, 190, 142, 255))
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(box(84, 74, 324, 372), radius=s(112), fill=255)
    img.paste(view, (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(s(204), s(80)), (s(204), s(372))], fill=(255, 250, 238), width=s(12))
    d.line([(s(88), s(238)), (s(320), s(238))], fill=(255, 250, 238), width=s(12))
    # gingham side curtains with scalloped hems
    for x0 in (84, 276):
        d.rounded_rectangle(box(x0, 74, x0 + 48, 252), radius=s(18), fill=(214, 96, 84, 240))
        for cx in (x0 + 10, x0 + 24, x0 + 38):
            ellipse(d, cx, 252, 11, 13, (214, 96, 84, 240))
        for y in range(104, 240, 34):
            d.line([(s(x0 + 4), s(y)), (s(x0 + 44), s(y))], fill=(255, 240, 220, 150), width=s(5))
    d.rounded_rectangle(box(84, 74, 324, 98), radius=s(12), fill=(196, 78, 68, 245))

    # shelf with jars, upper right
    d.rounded_rectangle(box(596, 196, 972, 220), radius=s(8), fill=(150, 96, 58))
    d.rectangle(box(596, 196, 972, 206), fill=(178, 122, 76))
    jar_specs = [(650, (198, 74, 66), 74), (738, (244, 196, 92), 92),
                 (834, (150, 190, 150), 66), (916, (236, 150, 96), 82)]
    for cx, colour, h in jar_specs:
        d.rounded_rectangle(box(cx - 34, 196 - h, cx + 34, 196), radius=s(14),
                            fill=colour + (235,), outline=(120, 76, 48), width=s(3))
        d.rounded_rectangle(box(cx - 38, 188 - h, cx + 38, 202 - h), radius=s(7),
                            fill=(122, 80, 52))
        ellipse(d, cx - 14, 196 - h / 2, 9, h / 3, (255, 255, 255, 90))

    # bunting strung between window and shelf
    flag_colours = [(214, 96, 84), (244, 196, 92), (150, 190, 150), (120, 170, 200)]
    pts = [(356 + i * 26, 84 + 34 * math.sin(i / 8 * math.pi)) for i in range(9)]
    thick_line(d, pts, (150, 110, 80, 200), 3)
    for i in range(8):
        x, y = pts[i]
        d.polygon([(s(x + 2), s(y + 2)), (s(x + 24), s(y + 5)), (s(x + 13), s(y + 40))],
                  fill=flag_colours[i % len(flag_colours)] + (235,))

    # counter
    vgrad(img, (196, 138, 88), (150, 94, 54), 688, 1024)
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle(box(0, 688, 1024, 716), fill=(222, 168, 112))
    d.line([(0, s(716)), (CW, s(716))], fill=(120, 74, 40), width=s(4))
    for x in range(-40, 1100, 256):                                     # plank seams
        d.line([(s(x), s(716)), (s(x - 60), s(1024))], fill=(128, 80, 44, 90), width=s(3))
    for i, y in enumerate(range(776, 1010, 72)):                        # faint wood grain
        for x in range(70 + (i * 97) % 180, 1024, 320):
            arc_line(d, x, y, 72, 9, 12, 168, (132, 84, 46, 55), 3)
    # warm pool of window light on the counter
    light = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(light)
    ld.polygon([(s(90), s(700)), (s(430), s(700)), (s(640), s(1024)), (s(60), s(1024))],
               fill=(255, 226, 160, 52))
    img.alpha_composite(light.filter(ImageFilter.GaussianBlur(s(26))))


# ---------------------------------------------------------------- croissant
def croissant_spine(t):
    # low, wide crescent: fat middle, tips curling down toward the counter
    x = 420 + 512 * t
    y = 658 - 112 * math.sin(math.pi * t)
    return x, y


def draw_croissant(img):
    d = ImageDraw.Draw(img, "RGBA")
    # plate under the right half: the croissant is sliding off its left edge
    soft_shadow(img, 724, 716, 272, 34, 100)
    ellipse(d, 724, 700, 262, 44, (250, 248, 242), outline=(150, 170, 190), width=4)
    ellipse(d, 724, 698, 208, 32, None, outline=(176, 196, 214), width=5)

    shades = [(232, 158, 74), (244, 178, 92), (226, 142, 62), (250, 192, 106),
              (238, 166, 80), (224, 138, 58), (242, 174, 88)]
    n = 9
    for i in range(n):
        t = i / (n - 1)
        cx, cy = croissant_spine(t)
        bulge = math.sin(math.pi * t) ** 0.72
        ry = 30 + 104 * bulge
        rx = 34 + 62 * bulge
        # tangent angle of the spine, segment bands sit across it
        x2, y2 = croissant_spine(min(1.0, t + 0.02))
        x1, y1 = croissant_spine(max(0.0, t - 0.02))
        tangent = math.degrees(math.atan2(-(y2 - y1), x2 - x1))
        rot_ellipse(img, cx, cy, rx, ry, tangent, shades[i % len(shades)],
                    outline=(146, 82, 34), width=4)
    # pointed tips
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(s(452), s(614)), (s(376), s(680)), (s(464), s(696))],
              fill=(214, 128, 54), outline=(146, 82, 34))
    d.polygon([(s(902), s(614)), (s(980), s(676)), (s(892), s(696))],
              fill=(214, 128, 54), outline=(146, 82, 34))

    # flaky highlights + toasted ridges on each band
    for i in range(n):
        t = i / (n - 1)
        cx, cy = croissant_spine(t)
        bulge = math.sin(math.pi * t) ** 0.72
        ry = 30 + 104 * bulge
        rx = 34 + 62 * bulge
        rot_ellipse(img, cx - rx * 0.30, cy - ry * 0.46, rx * 0.34, ry * 0.24, 18,
                    (255, 226, 160, 95))
        arc_line(d, cx, cy, rx * 0.82, ry * 0.86, 200, 320, (166, 96, 40, 170), 5)
        arc_line(d, cx, cy + ry * 0.18, rx * 0.66, ry * 0.62, 25, 140, (176, 104, 44, 130), 4)
    # scattered crumbs + drag trail
    crumbs = [(452, 726, 9), (512, 748, 7), (584, 730, 10), (664, 756, 6),
              (742, 736, 8), (830, 758, 7), (902, 730, 9), (398, 752, 6)]
    for cx, cy, r in crumbs:
        ellipse(d, cx, cy, r, r * 0.72, (226, 164, 92), outline=(160, 102, 48), width=2)
    for i in range(3):                                                  # faint skid arcs
        arc_line(d, 540 + i * 26, 726 + i * 18, 120, 16, 15, 165, (120, 72, 38, 60), 4)
    # short strain ticks behind the croissant's right tip
    for (x, y) in [(952, 470), (966, 528), (958, 586)]:
        thick_line(d, [(x, y), (x + 34, y - 12)], (170, 120, 80, 160), 7)


# ---------------------------------------------------------------- hamster
def draw_hamster(img):
    soft_shadow(img, 252, 922, 150, 30, 110)
    d = ImageDraw.Draw(img, "RGBA")
    fur = (240, 170, 96)
    fur_dark = (214, 128, 62)
    cream = (255, 240, 214)
    outline = (128, 76, 40)

    # braced feet (one planted forward, one pushing back)
    rot_ellipse(img, 168, 902, 62, 26, 14, fur_dark, outline=outline, width=4)
    rot_ellipse(img, 348, 906, 66, 26, -10, fur_dark, outline=outline, width=4)
    for cx in (128, 150, 172):
        arc_line(d, cx, 896, 10, 12, 200, 340, outline, 3)
    for cx in (372, 394, 410):
        arc_line(d, cx, 900, 10, 12, 200, 340, outline, 3)
    # dust puffs kicked up by the braced feet
    for cx, cy, r in [(96, 922, 22), (132, 934, 16), (430, 926, 20), (458, 914, 14)]:
        ellipse(d, cx, cy, r, r * 0.5, (233, 206, 174, 115))
    # little round tail
    ellipse(d, 138, 812, 30, 30, cream, outline=outline, width=4)
    # body leaning away from the load
    rot_ellipse(img, 258, 778, 112, 126, 16, fur, outline=outline, width=5)
    rot_ellipse(img, 238, 806, 76, 92, 16, cream)
    rot_ellipse(img, 322, 716, 44, 66, 24, fur_dark)                    # back patch

    # ears
    ellipse(d, 158, 560, 40, 42, fur, outline=outline, width=5)
    ellipse(d, 158, 562, 20, 22, (244, 168, 158))
    ellipse(d, 312, 544, 40, 42, fur, outline=outline, width=5)
    ellipse(d, 312, 546, 20, 22, (244, 168, 158))
    # head, cheeks puffed with effort
    ellipse(d, 236, 640, 104, 94, fur, outline=outline, width=5)
    ellipse(d, 168, 682, 52, 44, cream)
    ellipse(d, 304, 682, 52, 44, cream)
    ellipse(d, 236, 700, 58, 42, cream)
    ellipse(d, 140, 664, 22, 15, (246, 150, 132, 190))                  # blush
    ellipse(d, 332, 664, 22, 15, (246, 150, 132, 190))
    # squeezed-shut determined eyes + angled brows
    arc_line(d, 192, 636, 24, 18, 15, 165, (70, 42, 26), 8)
    arc_line(d, 282, 636, 24, 18, 15, 165, (70, 42, 26), 8)
    thick_line(d, [(164, 600), (214, 618)], (110, 64, 34), 9)
    thick_line(d, [(310, 600), (260, 618)], (110, 64, 34), 9)
    # nose, straining mouth, one brave tooth
    ellipse(d, 236, 674, 13, 9, (214, 104, 104))
    arc_line(d, 236, 694, 26, 20, 20, 160, (110, 58, 40), 6)
    d.rounded_rectangle(box(226, 706, 246, 730), radius=s(5), fill=(255, 255, 255),
                        outline=(150, 110, 84), width=s(3))
    d.line([(s(236), s(708)), (s(236), s(728))], fill=(180, 150, 124), width=s(3))
    # whiskers trembling
    for dy, tilt in ((-8, -14), (4, 2), (16, 16)):
        thick_line(d, [(150, 676 + dy), (84, 676 + dy + tilt)], (150, 110, 80, 200), 3)
        thick_line(d, [(322, 676 + dy), (388, 676 + dy + tilt)], (150, 110, 80, 200), 3)

    # arms reaching up-back to grip the towel (dark under-stroke = outline)
    thick_line(d, [(306, 790), (386, 700)], outline, 46)
    thick_line(d, [(306, 790), (386, 700)], fur_dark, 37)
    thick_line(d, [(322, 736), (394, 666)], outline, 48)
    thick_line(d, [(322, 736), (394, 666)], fur, 39)
    ellipse(d, 396, 662, 26, 24, cream, outline=outline, width=4)       # paws
    ellipse(d, 390, 698, 24, 22, cream, outline=outline, width=4)

    # sweat drops flying off
    for cx, cy, r in [(116, 584, 15), (84, 640, 12), (352, 572, 13), (128, 512, 11)]:
        d.polygon([(s(cx), s(cy - r * 1.7)), (s(cx - r), s(cy + r * 0.6)),
                   (s(cx + r), s(cy + r * 0.6))], fill=(120, 196, 232, 235))
        ellipse(d, cx, cy + r * 0.35, r, r * 0.9, (120, 196, 232, 235))
        ellipse(d, cx - r * 0.3, cy, r * 0.28, r * 0.4, (230, 248, 255, 220))


def draw_towel(img):
    """Checked tea towel: two taut strands from the paws to a loop that is
    cinched tight around the croissant's left tip."""
    d = ImageDraw.Draw(img, "RGBA")
    cloth = (250, 246, 236)
    red = (206, 74, 66)
    # loop hugging the tip (drawn as a band, not a filled disc)
    arc_line(d, 448, 656, 40, 48, 0, 360, (150, 90, 60), 24)
    arc_line(d, 448, 656, 40, 48, 0, 360, cloth, 17)
    arc_line(d, 448, 656, 40, 48, 40, 150, red, 6)
    arc_line(d, 448, 656, 40, 48, 220, 330, red, 6)
    # two taut strands down to the gripping paws
    for (x0, y0, x1, y1) in [(418, 632, 398, 660), (424, 678, 392, 696)]:
        thick_line(d, [(x0, y0), (x1, y1)], (150, 90, 60), 25)
        thick_line(d, [(x0, y0), (x1, y1)], cloth, 18)
        for t in (0.3, 0.62, 0.92):                                     # red checks
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            thick_line(d, [(x - 9, y - 6), (x + 9, y + 6)], red, 6)
    # knot where the strands meet the loop
    ellipse(d, 420, 654, 19, 17, cloth, outline=red, width=5)
    ellipse(d, 420, 654, 7, 6, red)
    # loose towel tail fluttering from the knot, so the cloth reads as cloth
    d.polygon([(s(414), s(668)), (s(366), s(716)), (s(392), s(730)),
               (s(404), s(706)), (s(430), s(720)), (s(438), s(680))],
              fill=cloth, outline=red)
    thick_line(d, [(404, 690), (386, 716)], red, 6)
    thick_line(d, [(422, 692), (414, 714)], red, 6)


def draw_props(img):
    d = ImageDraw.Draw(img, "RGBA")
    # jam jar for scale, far left on the counter
    soft_shadow(img, 92, 716, 58, 14, 80)
    d.rounded_rectangle(box(52, 612, 132, 712), radius=s(16), fill=(186, 52, 62, 240),
                        outline=(120, 40, 48), width=s(4))
    d.rounded_rectangle(box(46, 588, 138, 618), radius=s(10), fill=(214, 96, 84),
                        outline=(140, 58, 50), width=s(4))
    ellipse(d, 92, 664, 26, 30, (255, 240, 220))
    ellipse(d, 92, 660, 13, 15, (206, 74, 66))


def draw_mug(img):
    """Mug in the right foreground, drawn last so its steam stays in front."""
    d = ImageDraw.Draw(img, "RGBA")
    soft_shadow(img, 930, 934, 74, 16, 90)
    d.rounded_rectangle(box(876, 812, 978, 928), radius=s(16), fill=(96, 150, 178),
                        outline=(62, 104, 130), width=s(4))
    arc_line(d, 982, 868, 32, 38, 270, 90, (62, 104, 130), 14)
    ellipse(d, 927, 816, 48, 12, (122, 80, 52))
    ellipse(d, 927, 872, 26, 26, (255, 240, 220, 200))                  # plain medallion
    ellipse(d, 927, 872, 14, 14, (214, 96, 84, 220))
    # steam curls
    for cx in (906, 944):
        pts = [(cx + 12 * math.sin(i / 2.2), 792 - i * 13) for i in range(7)]
        thick_line(d, pts, (255, 255, 255, 175), 6)


def main():
    img = Image.new("RGBA", (CW, CW), (250, 231, 199, 255))
    draw_kitchen(img)
    draw_props(img)
    draw_croissant(img)
    draw_towel(img)
    draw_hamster(img)
    # paws over the towel so the grip reads
    d = ImageDraw.Draw(img, "RGBA")
    ellipse(d, 396, 662, 25, 23, (255, 240, 214), outline=(128, 76, 40), width=4)
    ellipse(d, 390, 698, 23, 21, (255, 240, 214), outline=(128, 76, 40), width=4)
    draw_mug(img)

    out_img = img.convert("RGB").resize((W, H), Image.LANCZOS)
    out_dir = Path("/output") if Path("/output").is_dir() else Path("output")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "entry.png"
    out_img.save(out_path, "PNG", optimize=True)
    os.chmod(out_path, 0o644)
    print(out_path)


if __name__ == "__main__":
    main()
