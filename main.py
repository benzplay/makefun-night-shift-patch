#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Night Shift Operator: retro-futuristic mission patch.

Procedural PIL art, drawn at 3x supersample in a 1024 design space and
downsampled to exactly 1024x1024. Writes /output/entry.png (falling back
to a local entry.png when /output is not writable, e.g. local preview).

Design: a circular embroidered patch. Brick-red outer band with cream
curved lettering, dark navy field, cream crescent moon and stars, and a
bold AI operator silhouette: round helmet, glowing amber visor, antenna.
Mid-century screen-print palette, high contrast, readable at sleeve size.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 3            # supersample factor
W = 1024         # design-space size
OUT = "/output/entry.png"
CX = CY = 512    # patch centre

# palette: mid-century screen print
BG = (13, 16, 36)          # near-black navy backdrop
NAVY = (20, 30, 68)        # patch field
NAVY_D = (13, 20, 48)
BRICK = (178, 52, 38)      # outer band
BRICK_D = (140, 38, 28)
CREAM = (246, 231, 198)
AMBER = (255, 176, 44)     # visor glow
AMBER_L = (255, 214, 120)
INK = (10, 13, 30)         # operator silhouette
TEAL = (44, 128, 128)


def sc(v):
    return v * S


def box(b):
    return [sc(b[0]), sc(b[1]), sc(b[2]), sc(b[3])]


def pts(p):
    return [(sc(x), sc(y)) for x, y in p]


def load_font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(path):
            return ImageFont.truetype(path, int(sc(size)))
    return ImageFont.load_default()


class Canvas:
    def __init__(self):
        self.img = Image.new("RGB", (W * S, W * S), BG)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    def circle(self, cx, cy, r, **kw):
        self.d.ellipse(box([cx - r, cy - r, cx + r, cy + r]), **kw)

    def ring(self, cx, cy, r, width, **kw):
        self.d.ellipse(box([cx - r, cy - r, cx + r, cy + r]),
                       outline=kw.get("fill"), width=int(sc(width)))

    def poly(self, p, **kw):
        self.d.polygon(pts(p), **kw)

    def line(self, p, width, **kw):
        self.d.line(pts(p), width=int(sc(width)), joint="curve", **kw)


def star(c, cx, cy, r, fill, waist=0.32):
    """Four-point sparkle star."""
    p = []
    for i in range(8):
        ang = math.radians(i * 45 - 90)
        rad = r if i % 2 == 0 else r * waist
        p.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    c.poly(p, fill=fill)


def dashed_ring(c, cx, cy, r, width, fill, dash_deg=4.2, gap_deg=3.0):
    """Embroidered stitch ring."""
    a = 0.0
    while a < 360.0:
        c.d.arc(box([cx - r, cy - r, cx + r, cy + r]), a, a + dash_deg,
                fill=fill, width=int(sc(width)))
        a += dash_deg + gap_deg


def curved_text(c, text, radius, size, centre_deg, top=True, tracking=6):
    """Cream bold lettering following the patch band.

    Top text reads left-to-right over the crown; bottom text reads
    left-to-right under the base with letter tops toward the centre.
    """
    font = load_font(size)
    widths = []
    for ch in text:
        bb = c.d.textbbox((0, 0), ch, font=font)
        widths.append((bb[2] - bb[0]) / S + tracking)
    total = sum(widths) - tracking
    span = math.degrees(total / radius)
    if top:
        ang = centre_deg - span / 2
        step_sign = 1
    else:
        ang = centre_deg + span / 2
        step_sign = -1
    for ch, w in zip(text, widths):
        mid = ang + step_sign * math.degrees((w / 2) / radius)
        rad = math.radians(mid)
        x = CX + radius * math.cos(rad)
        y = CY + radius * math.sin(rad)
        theta = mid + 90 if top else mid - 90   # clockwise degrees
        tile = int(sc(size * 2.2))
        t = Image.new("RGBA", (tile, tile), (0, 0, 0, 0))
        td = ImageDraw.Draw(t)
        bb = td.textbbox((0, 0), ch, font=font)
        td.text(((tile - (bb[2] - bb[0])) / 2 - bb[0],
                 (tile - (bb[3] - bb[1])) / 2 - bb[1]),
                ch, font=font, fill=CREAM + (255,))
        t = t.rotate(-theta, resample=Image.BICUBIC, center=(tile / 2, tile / 2))
        c.img.paste(t, (int(sc(x) - tile / 2), int(sc(y) - tile / 2)), t)
        ang += step_sign * math.degrees(w / radius)


def draw_patch(c):
    # outer patch: brick band, stitched edge, cream pinstripe
    c.circle(CX, CY, 492, fill=BRICK_D)
    c.circle(CX, CY, 484, fill=BRICK)
    dashed_ring(c, CX, CY, 466, 5, CREAM + (230,))
    # inner navy field with cream border
    c.circle(CX, CY, 356, fill=CREAM)
    c.circle(CX, CY, 344, fill=NAVY)
    # subtle radial shading on the field (screen-print flat bands)
    c.circle(CX, CY - 40, 300, fill=(24, 36, 80, 90))
    c.circle(CX, CY - 90, 230, fill=(29, 43, 94, 70))


def draw_sky(c):
    # fat cream crescent moon cradling the helmet from the left
    mask = Image.new("L", (W * S, W * S), 0)
    mk = ImageDraw.Draw(mask)
    mk.ellipse(box([222, 152, 642, 572]), fill=255)
    mk.ellipse(box([322, 120, 702, 500]), fill=0)
    # clip moon to the navy field
    field = Image.new("L", (W * S, W * S), 0)
    ImageDraw.Draw(field).ellipse(box([CX - 344, CY - 344, CX + 344, CY + 344]), fill=255)
    from PIL import ImageChops
    mask = ImageChops.multiply(mask, field)
    c.img.paste(Image.new("RGB", (W * S, W * S), CREAM), (0, 0), mask)
    c.d = ImageDraw.Draw(c.img, "RGBA")

    # stars: sparkles and dots, kept clear of helmet, moon and antenna
    star(c, 716, 302, 26, CREAM)
    star(c, 756, 470, 17, AMBER_L)
    star(c, 700, 640, 20, CREAM)
    star(c, 318, 636, 15, AMBER_L)
    for (x, y, r) in [(640, 226, 7), (262, 556, 6), (742, 562, 6),
                      (668, 262, 6), (404, 700, 6), (612, 724, 7)]:
        c.circle(x, y, r, fill=CREAM)


def draw_operator(c):
    # shoulders / suit on its own layer, clipped to the navy field
    layer = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.polygon(pts([(310, 880), (350, 672), (428, 610), (596, 610),
                    (674, 672), (714, 880)]), fill=BRICK + (255,))
    ld.polygon(pts([(310, 880), (350, 672), (428, 610), (512, 610),
                    (512, 880)]), fill=BRICK_D + (255,))
    field = Image.new("L", (W * S, W * S), 0)
    ImageDraw.Draw(field).ellipse(
        box([CX - 344, CY - 344, CX + 344, CY + 344]), fill=255)
    c.img.paste(layer, (0, 0), Image.composite(
        layer.split()[3], Image.new("L", (W * S, W * S), 0), field))
    c.d = ImageDraw.Draw(c.img, "RGBA")
    # collar arc under the helmet
    c.d.arc(box([414, 534, 610, 706]), 18, 162, fill=CREAM,
            width=int(sc(17)))
    # chest panel with status lights
    c.d.rounded_rectangle(box([446, 692, 578, 800]), radius=sc(18),
                          fill=NAVY_D, outline=CREAM, width=int(sc(6)))
    for i, col in enumerate([AMBER, TEAL, CREAM]):
        c.circle(480 + i * 32, 728, 12, fill=col)
    c.line([(476, 764), (548, 764)], 10, fill=AMBER)

    # helmet: cream shell ring, dark face
    c.circle(CX, 452, 158, fill=CREAM)
    c.circle(CX, 452, 140, fill=INK)
    # side ear caps (headset)
    c.circle(360, 472, 34, fill=BRICK, outline=CREAM, width=int(sc(7)))
    c.circle(664, 472, 34, fill=BRICK, outline=CREAM, width=int(sc(7)))
    c.circle(360, 472, 12, fill=AMBER)
    c.circle(664, 472, 12, fill=AMBER)

    # glowing amber visor: wide rounded band across the face
    glow = Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.rounded_rectangle(box([404, 402, 620, 496]), radius=sc(47),
                         fill=AMBER + (255,))
    glow = glow.filter(ImageFilter.GaussianBlur(sc(16)))
    c.img.paste(Image.alpha_composite(
        Image.new("RGBA", (W * S, W * S), (0, 0, 0, 0)), glow),
        (0, 0), glow)
    c.d = ImageDraw.Draw(c.img, "RGBA")
    c.d.rounded_rectangle(box([404, 402, 620, 496]), radius=sc(47),
                          fill=AMBER)
    # visor sheen + two alert eyes in the glow
    c.d.rounded_rectangle(box([424, 416, 600, 448]), radius=sc(16),
                          fill=AMBER_L)
    c.circle(466, 452, 15, fill=INK)
    c.circle(558, 452, 15, fill=INK)
    # small mouth grille under the visor
    for i in range(3):
        x = 486 + i * 26
        c.line([(x, 528), (x, 552)], 9, fill=CREAM)

    # antenna with amber beacon, angled off the helmet crown, kept
    # inside the navy field so it never touches the lettering band
    c.line([(438, 322), (402, 270)], 13, fill=CREAM)
    c.circle(396, 262, 21, fill=AMBER, outline=CREAM, width=int(sc(7)))
    c.circle(396, 262, 8, fill=AMBER_L)
    # signal arcs from the beacon
    for r in (34, 52):
        c.d.arc(box([396 - r, 262 - r, 396 + r, 262 + r]), 202, 278,
                fill=AMBER_L, width=int(sc(9)))


def main():
    c = Canvas()
    draw_patch(c)
    draw_sky(c)
    draw_operator(c)
    # re-state the field border over suit/sky spill, then lettering
    c.ring(CX, CY, 350, 11, fill=CREAM)
    curved_text(c, "NIGHT SHIFT OPERATOR", 412, 63, -90, top=True)
    curved_text(c, "EST. 03:00 - ALWAYS AWAKE", 412, 50, 90, top=False)
    # side rivets between the two lines of lettering
    star(c, 100, 512, 22, CREAM)
    star(c, 924, 512, 22, CREAM)

    img = c.img.resize((W, W), Image.LANCZOS)
    out = OUT
    try:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        img.save(out, "PNG", optimize=True)
    except OSError:
        out = "entry.png"
        img.save(out, "PNG", optimize=True)
    print(out, img.size, os.path.getsize(out))


if __name__ == "__main__":
    main()
