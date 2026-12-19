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

# --- Pure-stdlib Pillow subset (the grader image has no PIL) ---
# Implements only what this entry uses: Image.new/alpha_composite/
# composite, ImageDraw shapes and text, ImageFilter.GaussianBlur,
# ImageFont, ImageChops.multiply, paste/rotate/resize/convert/split
# and PNG save, all with scanline fills on a bytearray.
import struct as _struct
import zlib as _zlib

_FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11100 10010 10001 10001 10001 10010 11100",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "J": "00111 00010 00010 00010 00010 10010 01100",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "Q": "01110 10001 10001 10001 10101 10010 01101",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "V": "10001 10001 10001 10001 10001 01010 00100",
    "W": "10001 10001 10001 10101 10101 11011 10001",
    "X": "10001 01010 00100 00100 00100 01010 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    "Z": "11111 00001 00010 00100 01000 10000 11111",
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00110 01000 10000 11111",
    "3": "11111 00010 00100 00010 00001 10001 01110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 11110 00001 00001 10001 01110",
    "6": "00110 01000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00010 01100",
    " ": "00000 00000 00000 00000 00000 00000 00000",
    ":": "00000 00100 00100 00000 00100 00100 00000",
    ".": "00000 00000 00000 00000 00000 00110 00110",
    "-": "00000 00000 00000 01110 00000 00000 00000",
    "z": "00000 00000 11111 00010 00100 01000 11111",
}
_CH = {"L": 1, "RGB": 3, "RGBA": 4}


def _norm(mode, color):
    if color is None:
        return None
    if mode == "L":
        return (int(color),)
    c = tuple(int(v) for v in color)
    if mode == "RGB":
        return c[:3]
    return c if len(c) == 4 else c[:3] + (255,)


class _Img:
    def __init__(self, mode, size, color=None):
        self.mode = mode
        self.size = (int(size[0]), int(size[1]))
        self.n = _CH[mode]
        px = _norm(mode, color) if color is not None else (0,) * self.n
        self.data = bytearray(bytes(px) * (self.size[0] * self.size[1]))

    def copy(self):
        o = _Img(self.mode, self.size)
        o.data = bytearray(self.data)
        return o

    def convert(self, mode):
        if mode == self.mode:
            return self.copy()
        o = _Img(mode, self.size)
        d, n = self.data, self.n
        if mode == "RGBA" and self.mode == "RGB":
            o.data[0::4] = d[0::3]; o.data[1::4] = d[1::3]
            o.data[2::4] = d[2::3]; o.data[3::4] = b"\xff" * (len(d) // 3)
        elif mode == "RGB" and self.mode == "RGBA":
            o.data[0::3] = d[0::4]; o.data[1::3] = d[1::4]
            o.data[2::3] = d[2::4]
        elif mode == "L":
            o.data[:] = d[0::n]
        else:
            for i in range(self.size[0] * self.size[1]):
                o.data[i * o.n:(i + 1) * o.n] = bytes(
                    _norm(mode, tuple(d[i * n:(i + 1) * n])))
        return o

    def split(self):
        out = []
        for ch in range(self.n):
            o = _Img("L", self.size)
            o.data[:] = self.data[ch::self.n]
            out.append(o)
        return tuple(out)

    def paste(self, src, box=(0, 0), mask=None):
        if src.mode != self.mode:
            src = src.convert(self.mode)
        ox, oy = int(box[0]), int(box[1])
        sw, sh = src.size
        W, H = self.size
        n = self.n
        for y in range(sh):
            ty = oy + y
            if ty < 0 or ty >= H:
                continue
            x0 = max(0, -ox)
            x1 = min(sw, W - ox)
            if x1 <= x0:
                continue
            srow = (y * sw + x0) * n
            trow = (ty * W + ox + x0) * n
            ln = (x1 - x0) * n
            if mask is None:
                self.data[trow:trow + ln] = src.data[srow:srow + ln]
            else:
                mn = mask.n
                for i in range(x0, x1):
                    m = mask.data[(y * sw + i) * mn + (mn - 1)]
                    if m == 0:
                        continue
                    si = (y * sw + i) * n
                    ti = (ty * W + ox + i) * n
                    if m == 255:
                        self.data[ti:ti + n] = src.data[si:si + n]
                    else:
                        for ch in range(n):
                            self.data[ti + ch] = (
                                src.data[si + ch] * m
                                + self.data[ti + ch] * (255 - m)) // 255

    def resize(self, size, resample=None):
        size = (int(size[0]), int(size[1]))
        if size == self.size:
            return self.copy()
        sw, sh = self.size
        dw, dh = size
        n = self.n
        o = _Img(self.mode, size)
        d, od = self.data, o.data
        for y in range(dh):
            sy = (y + 0.5) * sh / dh - 0.5
            y0 = max(0, int(sy // 1)); y1 = min(sh - 1, y0 + 1)
            fy = min(1.0, max(0.0, sy - y0))
            for x in range(dw):
                sx = (x + 0.5) * sw / dw - 0.5
                x0 = max(0, int(sx // 1)); x1 = min(sw - 1, x0 + 1)
                fx = min(1.0, max(0.0, sx - x0))
                ti = (y * dw + x) * n
                for ch in range(n):
                    a = d[(y0 * sw + x0) * n + ch]
                    b = d[(y0 * sw + x1) * n + ch]
                    c = d[(y1 * sw + x0) * n + ch]
                    e = d[(y1 * sw + x1) * n + ch]
                    od[ti + ch] = int(
                        (a * (1 - fx) + b * fx) * (1 - fy)
                        + (c * (1 - fx) + e * fx) * fy + 0.5)
        return o

    def rotate(self, angle, resample=None, expand=False, center=None):
        sw, sh = self.size
        rad = math.radians(angle)
        cosr, sinr = math.cos(rad), math.sin(rad)
        if expand:
            dw = int(abs(sw * cosr) + abs(sh * sinr)) + 1
            dh = int(abs(sw * sinr) + abs(sh * cosr)) + 1
        else:
            dw, dh = sw, sh
        cx, cy = center if center else (sw / 2, sh / 2)
        dcx, dcy = (dw / 2, dh / 2) if expand else (cx, cy)
        o = _Img(self.mode, (dw, dh))
        n = self.n
        for y in range(dh):
            for x in range(dw):
                dx, dy = x - dcx, y - dcy
                sx = cx + dx * cosr - dy * sinr
                sy = cy + dx * sinr + dy * cosr
                ix, iy = int(round(sx)), int(round(sy))
                if 0 <= ix < sw and 0 <= iy < sh:
                    si = (iy * sw + ix) * n
                    ti = (y * dw + x) * n
                    o.data[ti:ti + n] = self.data[si:si + n]
        return o

    def filter(self, filt):
        r = max(1, int(getattr(filt, "radius", 2)))
        f = max(2, r // 3)
        small = self.resize((max(1, self.size[0] // f),
                             max(1, self.size[1] // f)))
        return small.resize(self.size)

    def save(self, path, fmt=None, optimize=False):
        W, H = self.size
        n = self.n
        ctype = {1: 0, 3: 2, 4: 6}[n]
        raw = bytearray()
        stride = W * n
        for y in range(H):
            raw.append(0)
            raw += self.data[y * stride:(y + 1) * stride]

        def chunk(tag, payload):
            return (_struct.pack(">I", len(payload)) + tag + payload
                    + _struct.pack(">I", _zlib.crc32(tag + payload)
                                   & 0xFFFFFFFF))
        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", _struct.pack(">IIBBBBB", W, H, 8,
                                             ctype, 0, 0, 0))
               + chunk(b"IDAT", _zlib.compress(bytes(raw), 6))
               + chunk(b"IEND", b""))
        with open(path, "wb") as fh:
            fh.write(png)


class _Draw:
    def __init__(self, img, mode=None):
        self.img = img
        self.blend = (mode == "RGBA")

    def _span(self, y, x0, x1, color):
        img = self.img
        W, H = img.size
        if y < 0 or y >= H:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(W - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        n = img.n
        c = _norm(img.mode, color)
        a = c[3] if (self.blend and img.mode == "RGBA"
                     and len(c) == 4) else 255
        base = (y * W + x0) * n
        ln = (x1 - x0 + 1) * n
        if a == 255:
            img.data[base:base + ln] = bytes(c) * (x1 - x0 + 1)
        elif a:
            d = img.data
            for i in range(base, base + ln, n):
                for ch in range(3):
                    d[i + ch] = (c[ch] * a + d[i + ch] * (255 - a)) // 255

    def _rows(self, y0, y1, span_fn, color):
        for y in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
            s = span_fn(y + 0.5)
            if s:
                self._span(y, s[0], s[1], color)

    def rectangle(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = box
        if fill is not None:
            self._rows(y0, y1, lambda y: (x0, x1), fill)
        if outline is not None:
            w = max(1, int(width))
            self.rectangle([x0, y0, x1, y0 + w - 1], fill=outline)
            self.rectangle([x0, y1 - w + 1, x1, y1], fill=outline)
            self.rectangle([x0, y0, x0 + w - 1, y1], fill=outline)
            self.rectangle([x1 - w + 1, y0, x1, y1], fill=outline)

    def _ellipse_span(self, box):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = max(0.5, (x1 - x0) / 2), max(0.5, (y1 - y0) / 2)

        def fn(y):
            t = (y - cy) / ry
            if abs(t) >= 1:
                return None
            dx = rx * math.sqrt(1 - t * t)
            return (cx - dx, cx + dx)
        return fn

    def ellipse(self, box, fill=None, outline=None, width=1):
        if fill is not None:
            self._rows(box[1], box[3], self._ellipse_span(box), fill)
        if outline is not None:
            w = max(1, int(width))
            outer = self._ellipse_span(box)
            inner = self._ellipse_span(
                [box[0] + w, box[1] + w, box[2] - w, box[3] - w])
            for y in range(int(math.floor(box[1])),
                           int(math.ceil(box[3])) + 1):
                so, si = outer(y + 0.5), inner(y + 0.5)
                if not so:
                    continue
                if si:
                    self._span(y, so[0], si[0] - 1, outline)
                    self._span(y, si[1] + 1, so[1], outline)
                else:
                    self._span(y, so[0], so[1], outline)

    def _rrect_span(self, box, radius):
        x0, y0, x1, y1 = box
        r = min(radius, (x1 - x0) / 2, (y1 - y0) / 2)

        def fn(y):
            if y < y0 or y > y1:
                return None
            if y0 + r <= y <= y1 - r:
                return (x0, x1)
            cy = y0 + r if y < y0 + r else y1 - r
            t = (y - cy) / max(0.5, r)
            dx = r * math.sqrt(max(0.0, 1 - t * t))
            return (x0 + r - dx, x1 - r + dx)
        return fn

    def rounded_rectangle(self, box, radius=0, fill=None, outline=None,
                          width=1):
        if fill is not None:
            self._rows(box[1], box[3],
                       self._rrect_span(box, radius), fill)
        if outline is not None:
            w = max(1, int(width))
            outer = self._rrect_span(box, radius)
            inner = self._rrect_span(
                [box[0] + w, box[1] + w, box[2] - w, box[3] - w],
                max(0, radius - w))
            for y in range(int(math.floor(box[1])),
                           int(math.ceil(box[3])) + 1):
                so, si = outer(y + 0.5), inner(y + 0.5)
                if not so:
                    continue
                if si:
                    self._span(y, so[0], si[0] - 1, outline)
                    self._span(y, si[1] + 1, so[1], outline)
                else:
                    self._span(y, so[0], so[1], outline)

    def polygon(self, pts, fill=None, outline=None, width=1):
        pts = [(float(x), float(y)) for x, y in pts]
        if fill is not None:
            ys = [p[1] for p in pts]
            for y in range(int(math.floor(min(ys))),
                           int(math.ceil(max(ys))) + 1):
                yy = y + 0.5
                xs = []
                for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                    if (ay <= yy < by) or (by <= yy < ay):
                        xs.append(ax + (yy - ay) * (bx - ax) / (by - ay))
                xs.sort()
                for i in range(0, len(xs) - 1, 2):
                    self._span(y, xs[i], xs[i + 1], fill)
        if outline is not None:
            self.line(pts + pts[:1], fill=outline, width=width)

    def line(self, pts, fill=None, width=1, joint=None):
        pts = [(float(x), float(y)) for x, y in pts]
        w = max(1.0, float(width))
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            steps = max(1, int(math.hypot(bx - ax, by - ay) / max(1.0, w / 3)))
            for i in range(steps + 1):
                x = ax + (bx - ax) * i / steps
                y = ay + (by - ay) * i / steps
                r = w / 2
                self.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def _arc_pts(self, box, start, end):
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        rx, ry = (x1 - x0) / 2, (y1 - y0) / 2
        sweep = end - start
        steps = max(8, int(abs(sweep) / 2))
        return [(cx + rx * math.cos(math.radians(start + sweep * i / steps)),
                 cy + ry * math.sin(math.radians(start + sweep * i / steps)))
                for i in range(steps + 1)], (cx, cy)

    def arc(self, box, start, end, fill=None, width=1):
        pts, _ = self._arc_pts(box, start, end)
        self.line(pts, fill=fill, width=width)

    def chord(self, box, start, end, fill=None, outline=None, width=1):
        pts, _ = self._arc_pts(box, start, end)
        self.polygon(pts, fill=fill, outline=outline, width=width)

    def pieslice(self, box, start, end, fill=None, outline=None, width=1):
        pts, centre = self._arc_pts(box, start, end)
        self.polygon([centre] + pts, fill=fill, outline=outline,
                     width=width)

    def textbbox(self, xy, text, font=None):
        size = font.size if font else 16
        w = len(text) * size * 6 / 7
        return (xy[0], xy[1], xy[0] + w, xy[1] + size)

    def text(self, xy, text, font=None, fill=None, **kw):
        size = font.size if font else 16
        scale = size / 7.0
        x, y = xy
        for ch in text:
            glyph = _FONT.get(ch, _FONT.get(ch.upper(), _FONT[" "]))
            for row, bits in enumerate(glyph.split()):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        gx = x + col * scale
                        gy = y + row * scale
                        self.rectangle(
                            [gx, gy, gx + scale + scale * 0.35,
                             gy + scale + scale * 0.35], fill=fill)
            x += size * 6 / 7


class _Font:
    def __init__(self, size):
        self.size = max(7, int(size))


class _ImageNS:
    LANCZOS = BICUBIC = BILINEAR = NEAREST = 1

    @staticmethod
    def new(mode, size, color=None):
        return _Img(mode, size, color)

    @staticmethod
    def alpha_composite(base, top):
        o = base.copy()
        o.paste(top, (0, 0), top)
        return o

    @staticmethod
    def composite(a, b, mask):
        o = a.copy()
        o.paste(b, (0, 0), _InvertMask(mask))
        # paste with inverted mask put b where mask is low; now a on top
        o.paste(a, (0, 0), mask)
        return o


class _InvertMask:
    def __init__(self, m):
        self.n = 1
        self.size = m.size
        self.data = bytes(255 - v for v in m.data[0::m.n])


class _DrawNS:
    @staticmethod
    def Draw(img, mode=None):
        return _Draw(img, mode)


class _Blur:
    def __init__(self, radius=2):
        self.radius = radius


class _FilterNS:
    GaussianBlur = _Blur


class _FontNS:
    @staticmethod
    def truetype(path, size):
        return _Font(size)

    @staticmethod
    def load_default(size=16):
        return _Font(size)


class _ChopsNS:
    @staticmethod
    def multiply(a, b):
        o = _Img("L", a.size)
        o.data = bytearray(x * y // 255
                           for x, y in zip(a.data[0::a.n], b.data[0::b.n]))
        return o


Image = _ImageNS
ImageDraw = _DrawNS
ImageFilter = _FilterNS
ImageFont = _FontNS
ImageChops = _ChopsNS
# --- end stdlib Pillow subset ---



S = 1  # final resolution; stdlib renderer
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
