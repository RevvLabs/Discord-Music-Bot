"""
badge_icon — the tier emblems drawn on the profile card.

Two ladders share one emblem design and differ by the glyph in the middle:
  song badge     16 tiers, music note   bronze 1-4, silver 5-8, gold 9-12,
                                          diamond 13-16
  listener rank  11 tiers, headphones   bronze 1-3, silver 4-6, gold 7-9,
                                          diamond 10-11

The emblem grows more elaborate with the band:

  band     core shape            extras
  bronze   disc                  -
  silver   hexagon               -
  gold     8-point star          laurel leaves
  diamond  faceted gem           wings, crown; sparkles on its last two steps

Small stars under the emblem show the step inside the band.

Shapes are drawn at _SS x the requested size and downsampled, because Pillow
shapes are not anti-aliased. Pure-CPU: call from inside the to_thread render.
"""
from __future__ import annotations

import math
from functools import lru_cache

from PIL import Image, ImageDraw

_SS = 4
# (light, dark, accent) per band: bronze, silver, gold, diamond.
_BANDS = [
    ((222, 150, 85), (120, 64, 26), (255, 190, 130)),
    ((232, 236, 244), (118, 124, 140), (255, 255, 255)),
    ((255, 220, 95), (176, 112, 8), (255, 240, 170)),
    ((150, 240, 255), (70, 100, 235), (220, 250, 255)),
]
_DARK = (24, 25, 31, 255)


def _mask(size: int, draw_fn) -> Image.Image:
    m = Image.new("L", (size, size))
    draw_fn(ImageDraw.Draw(m))
    return m


def _gradient(size: int, mask: Image.Image, top, bottom) -> Image.Image:
    """Vertical top-to-bottom gradient, cut out by mask."""
    g = Image.new("RGBA", (size, size))
    d = ImageDraw.Draw(g)
    for y in range(size):
        t = y / (size - 1)
        d.line([(0, y), (size, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)) + (255,))
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(g, (0, 0), mask)
    return out


def _polygon(n: int, cx, cy, r, rot=-math.pi / 2):
    return [(cx + r * math.cos(rot + 2 * math.pi * i / n), cy + r * math.sin(rot + 2 * math.pi * i / n))
            for i in range(n)]


def _star(cx, cy, r_out, r_in, points=5, rot=-math.pi / 2):
    pts = []
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + math.pi * i / points
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _note(d: ImageDraw.ImageDraw, cx, cy, r, fill) -> None:
    """Eighth note centred near (cx, cy)."""
    hw = r * 0.40
    d.ellipse([cx - r * 0.5 - hw, cy + r * 0.35 - hw * 0.78, cx - r * 0.5 + hw, cy + r * 0.35 + hw * 0.78], fill=fill)
    sx = cx - r * 0.5 + hw - r * 0.15
    d.rectangle([sx, cy - r * 0.9, sx + r * 0.17, cy + r * 0.35], fill=fill)
    d.polygon([(sx, cy - r * 0.9), (sx + r * 0.7, cy - r * 0.5), (sx + r * 0.7, cy - r * 0.2),
               (sx + r * 0.17, cy - r * 0.55)], fill=fill)


def _headphones(d: ImageDraw.ImageDraw, cx, cy, r, fill) -> None:
    """Headphones centred on (cx, cy)."""
    lw = max(1, int(r * 0.22))
    d.arc([cx - r * 0.82, cy - r * 0.95, cx + r * 0.82, cy + r * 0.75], 180, 360, fill=fill, width=lw)
    for side in (-1, 1):
        x = cx + side * r * 0.72
        d.rounded_rectangle([x - r * 0.24, cy - r * 0.1, x + r * 0.24, cy + r * 0.72], radius=r * 0.16, fill=fill)
        d.line([(x, cy - r * 0.15), (x, cy - r * 0.05)], fill=fill, width=lw)


def _laurel(img: Image.Image, cx, cy, radius, light, dark, leaves: int) -> None:
    """Leaves up both sides of the emblem, along its upper arc."""
    S = img.width
    lw, lh = S * 0.055, S * 0.11
    for side in (-1, 1):
        for i in range(leaves):
            ang = math.radians(55 - i / (leaves - 1) * 125)  # 55deg (low) up to -70deg (high)
            px = cx + side * abs(radius * math.cos(ang))
            py = cy + radius * math.sin(ang)
            leaf = Image.new("RGBA", (int(lh * 2), int(lh * 2)), (0, 0, 0, 0))
            ImageDraw.Draw(leaf).ellipse([lh - lw / 2, lh / 2, lh + lw / 2, lh * 1.5],
                                         fill=(light if i % 2 == 0 else dark) + (255,))
            rot = -math.degrees(ang) - 90 * side + (180 if side < 0 else 0) + 35 * side
            leaf = leaf.rotate(rot, resample=Image.BICUBIC)
            img.alpha_composite(leaf, (int(px - leaf.width / 2), int(py - leaf.height / 2)))


def _wings(img: Image.Image, cx, cy, span, light, dark, feathers: int) -> None:
    S = img.width
    width = S * 0.07
    for side in (-1, 1):
        for i in range(feathers):
            t = i / max(1, feathers - 1)
            length = span * (1.0 - 0.45 * t)
            f = Image.new("RGBA", (int(length * 2), int(length * 2)), (0, 0, 0, 0))
            ImageDraw.Draw(f).ellipse([length, length - width / 2, length * 2, length + width / 2],
                                      fill=(light if i % 2 == 0 else dark) + (255,))
            ang = 18 - t * 55  # top feather points up, lower ones droop
            f = f.rotate(ang if side > 0 else 180 - ang, resample=Image.BICUBIC)
            img.alpha_composite(f, (int(cx + side * S * 0.16 - f.width / 2),
                                    int(cy - S * 0.02 + t * S * 0.08 - f.height / 2)))


def _crown(d: ImageDraw.ImageDraw, cx, top, w, h, fill, gem) -> None:
    x0 = cx - w / 2
    d.polygon([(x0, top + h), (x0, top + h * 0.25), (x0 + w * 0.25, top + h * 0.6), (cx, top),
               (x0 + w * 0.75, top + h * 0.6), (x0 + w, top + h * 0.25), (x0 + w, top + h)], fill=fill)
    r = h * 0.13
    for gx, gy in ((x0, top + h * 0.25), (cx, top), (x0 + w, top + h * 0.25)):
        d.ellipse([gx - r, gy - r, gx + r, gy + r], fill=gem)


def _sparkle(d: ImageDraw.ImageDraw, cx, cy, r, fill) -> None:
    d.polygon(_star(cx, cy, r, r * 0.22, 4, 0), fill=fill)


def _emblem(size: int, band: int, step: int, band_steps: int, top_tier: bool, glyph) -> Image.Image:
    """Emblem for band 0-3, step 1..band_steps; top_tier adds the last sparkle."""
    S = size * _SS
    light, dark, accent = _BANDS[band]
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # Diamond sits lower and smaller so its crown fits above it.
    cx, cy = S / 2, S * (0.53 if band == 3 else 0.42)
    core_r = S * (0.24 + 0.012 * step + 0.02 * min(band, 2)) * (0.82 if band == 3 else 1)

    if band == 3:
        _wings(img, cx, cy, S * 0.36, light, dark, 2 + step // 2)
    elif band == 2:
        _laurel(img, cx, cy + S * 0.02, S * 0.34, light, dark, 4 + step)

    if band == 0:
        outer = _mask(S, lambda d: d.ellipse([cx - core_r, cy - core_r, cx + core_r, cy + core_r], fill=255))
        ir = core_r * 0.74
        inner = _mask(S, lambda d: d.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=255))
    elif band == 1:
        outer = _mask(S, lambda d: d.polygon(_polygon(6, cx, cy, core_r * 1.08, 0), fill=255))
        inner = _mask(S, lambda d: d.polygon(_polygon(6, cx, cy, core_r * 0.8, 0), fill=255))
    elif band == 2:
        outer = _mask(S, lambda d: d.polygon(_star(cx, cy, core_r * 1.18, core_r * 0.92, 8), fill=255))
        ir = core_r * 0.72
        inner = _mask(S, lambda d: d.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=255))
    else:
        gem = [(cx, cy - core_r * 1.2), (cx + core_r, cy - core_r * 0.35), (cx + core_r * 0.62, cy + core_r),
               (cx - core_r * 0.62, cy + core_r), (cx - core_r, cy - core_r * 0.35)]
        outer = _mask(S, lambda d: d.polygon(gem, fill=255))
        inner = _mask(S, lambda d: d.polygon(_polygon(6, cx, cy + core_r * 0.05, core_r * 0.66, 0), fill=255))

    img.alpha_composite(_gradient(S, outer, light, dark))
    d = ImageDraw.Draw(img)
    if band == 3:  # facet lines from each gem corner to the centre
        for p in gem:
            d.line([p, (cx, cy)], fill=(255, 255, 255, 70), width=max(1, int(S * 0.012)))
    img.paste(Image.new("RGBA", (S, S), _DARK), (0, 0), inner)

    d = ImageDraw.Draw(img)
    glyph(d, cx, cy, core_r * 0.5, light + (255,))
    if band == 3:
        _crown(d, cx, cy - core_r * 1.2 - S * 0.14, S * 0.26, S * 0.13, light + (255,), (255, 255, 255, 255))

    # Step stars under the emblem.
    pr, gap = S * 0.06, S * 0.15
    x0 = cx - gap * (step - 1) / 2
    for i in range(step):
        d.polygon(_star(x0 + i * gap, S * 0.89, pr * 1.5, pr * 0.65), fill=accent + (255,))

    if band == 3 and step >= band_steps - 1:
        sparkles = [(0.15, 0.18, 0.06), (0.86, 0.24, 0.045), (0.8, 0.72, 0.035)]
        for sx, sy, sr in sparkles[: 3 if top_tier else 2]:
            _sparkle(d, S * sx, S * sy, S * sr, (255, 255, 255, 240))

    return img.resize((size, size), Image.LANCZOS)


def _note_glyph(d, cx, cy, r, fill) -> None:
    _note(d, cx + r * 0.25, cy, r, fill)  # the flag makes the note look off-centre


# Tiers per band (bronze, silver, gold, diamond) for each ladder.
_SONG_BANDS = (4, 4, 4, 4)
_LISTENER_BANDS = (3, 3, 3, 2)
# Tier counts the ladders cover; profile.py checks its rank lists match, so a
# new rank can't silently reuse the top emblem.
SONG_BADGE_TIERS = sum(_SONG_BANDS)
LISTENER_RANK_TIERS = sum(_LISTENER_BANDS)


def _band_step(tier: int, bands: tuple[int, ...]) -> tuple[int, int, int, bool]:
    """(band, step, steps in that band, is top tier) for a 1-based tier, clamped."""
    tier = max(1, min(sum(bands), tier))
    left = tier
    for band, count in enumerate(bands):
        if left <= count:
            return band, left, count, tier == sum(bands)
        left -= count
    raise AssertionError("unreachable")


@lru_cache(maxsize=64)
def song_badge_icon(size: int, tier: int) -> Image.Image:
    """
    RGBA emblem, size x size, for song-badge tier 1-16 (clamped).
    Cached: callers composite it onto their card and must not draw on it.
    """
    return _emblem(size, *_band_step(tier, _SONG_BANDS), _note_glyph)


@lru_cache(maxsize=64)
def listener_rank_icon(size: int, tier: int) -> Image.Image:
    """
    RGBA emblem, size x size, for listener-rank tier 1-11 (clamped).
    Cached: callers composite it onto their card and must not draw on it.
    """
    return _emblem(size, *_band_step(tier, _LISTENER_BANDS), _headphones)
