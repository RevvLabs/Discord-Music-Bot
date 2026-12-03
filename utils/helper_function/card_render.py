"""
card_render — shared drawing helpers for the image cards (now playing, profile).

Cards are drawn at SCALE x their final size and downsampled with LANCZOS at the
end. Pillow's shapes are not anti-aliased, so supersampling is what gives the
rounded corners, pills and progress bars smooth edges.

Text is always drawn in opaque colours: Pillow writes the fill's alpha straight
into an RGBA canvas, so translucent text would punch see-through holes in the
final PNG. Translucent shapes go through `layer()` + alpha_composite instead.
"""
from __future__ import annotations

import colorsys
from io import BytesIO

from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCALE = 2
FONT_PATH = "fonts/PetrovSans-SemiBold.ttf"
FONT_PATH_BRAND = "fonts/Mocosans-SimpleNote.ttf"

# Opaque text colours tuned for dark backgrounds.
WHITE = (255, 255, 255, 255)
DIM = (206, 208, 218, 255)
FAINT = (142, 145, 158, 255)

_font_cache: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}


def font(size: int, path: str = FONT_PATH) -> ImageFont.FreeTypeFont:
    """Font at `size` card units (scaled for supersampling)."""
    key = (path, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, size * SCALE)
    return _font_cache[key]


def s(v: float) -> int:
    """Card units -> canvas pixels."""
    return int(round(v * SCALE))


# Colour transparent image areas are flattened onto (matches the empty-avatar disc).
_FLATTEN_BG = (46, 48, 58)


def open_image(data: bytes | None) -> Image.Image | None:
    """
    Decode PNG / JPEG / WebP / GIF bytes into an RGB image. Animated images
    use their first frame. Transparency (RGBA, LA, or palette PNGs with a
    transparent index) is flattened onto a neutral dark grey: a plain
    convert("RGB") would turn transparent pixels black.
    """
    if not data:
        return None
    try:
        img = Image.open(BytesIO(data))
        img.seek(0)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            rgba = img.convert("RGBA")
            flat = Image.new("RGB", rgba.size, _FLATTEN_BG)
            flat.paste(rgba, (0, 0), rgba)
            return flat
        return img.convert("RGB")
    except Exception:
        return None


def cover(img: Image.Image, w: int, h: int) -> Image.Image:
    """Scale and centre-crop `img` to exactly w x h (CSS object-fit: cover)."""
    ratio = max(w / img.width, h / img.height)
    resized = img.resize((max(1, int(img.width * ratio)), max(1, int(img.height * ratio))), Image.LANCZOS)
    left = (resized.width - w) // 2
    top = (resized.height - h) // 2
    return resized.crop((left, top, left + w, top + h))


def accent_color(img: Image.Image | None, default=(120, 200, 255)) -> tuple[int, int, int]:
    """
    A vivid accent picked from the image: the most saturated of its dominant
    colours, normalised to a readable brightness on dark backgrounds.
    """
    if img is None:
        return default
    small = img.resize((64, 64)).quantize(colors=6).convert("RGB")
    counts = sorted(small.getcolors(64 * 64) or [], reverse=True)
    best, best_score = None, -1.0
    for count, (r, g, b) in counts:
        h, l, sat = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        score = sat * (count ** 0.5) * (0.3 if l < 0.12 or l > 0.92 else 1.0)
        if score > best_score:
            best, best_score = (h, l, sat), score
    if best is None:
        return default
    h, _, sat = best
    if sat < 0.18:  # greyscale artwork: keep it neutral rather than inventing a hue
        return (215, 218, 228)
    r, g, b = colorsys.hls_to_rgb(h, 0.66, min(1.0, max(sat, 0.55)))
    return int(r * 255), int(g * 255), int(b * 255)


def blurred_backdrop(img: Image.Image, w: int, h: int, darken: int = 170) -> Image.Image:
    """Heavily blurred, darkened version of `img` filling w x h (RGBA)."""
    small = cover(img, max(1, w // 24), max(1, h // 24)).filter(ImageFilter.GaussianBlur(4))
    bg = small.resize((w, h), Image.BICUBIC).convert("RGBA")
    bg.alpha_composite(Image.new("RGBA", (w, h), (10, 10, 14, darken)))
    return bg


def layer(size: tuple[int, int]) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    return lay, ImageDraw.Draw(lay)


def panel(img: Image.Image, box, radius: float, fill) -> None:
    """Composite a (possibly translucent) rounded rectangle; box in canvas px."""
    x0, y0, x1, y1 = box
    lay, d = layer((x1 - x0, y1 - y0))
    d.rounded_rectangle([0, 0, x1 - x0 - 1, y1 - y0 - 1], radius=s(radius), fill=fill)
    img.alpha_composite(lay, (x0, y0))


def glow(img: Image.Image, center, radius: int, color, alpha: int) -> None:
    """Soft coloured light blob (for subtle background depth)."""
    cx, cy = center
    # Blur on a small copy (fast), with room around the disc so the blur fades
    # out completely instead of being clipped into a visible edge.
    k = 8
    r = max(1, radius // k)
    size = r * 4
    lay, d = layer((size, size))
    d.ellipse([r, r, r * 3, r * 3], fill=(*color, alpha))
    lay = lay.filter(ImageFilter.GaussianBlur(r * 0.6))
    lay = lay.resize((size * k, size * k), Image.BICUBIC)
    off = size * k // 2
    # Clip to the canvas manually: alpha_composite rejects negative offsets.
    x, y = cx - off, cy - off
    sx, sy = max(0, -x), max(0, -y)
    box = (sx, sy, min(lay.width, img.width - x), min(lay.height, img.height - y))
    if box[2] > box[0] and box[3] > box[1]:
        img.alpha_composite(lay.crop(box), (x + sx, y + sy))


def shadow(img: Image.Image, box, radius: float, blur: float = 18, alpha: int = 120, offset: float = 8) -> None:
    """Drop shadow under a rounded rectangle; box in canvas px."""
    x0, y0, x1, y1 = box
    pad = s(blur) * 3
    w, h = x1 - x0 + pad * 2, y1 - y0 + pad * 2
    lay, d = layer((w, h))
    d.rounded_rectangle([pad, pad, w - pad, h - pad], radius=s(radius), fill=(0, 0, 0, alpha))
    lay = lay.filter(ImageFilter.GaussianBlur(s(blur)))
    img.alpha_composite(lay, (x0 - pad, y0 - pad + s(offset)))


def rounded(img: Image.Image, radius: float) -> Image.Image:
    """Copy of `img` with rounded corners (transparent outside)."""
    img = img.convert("RGBA")
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=s(radius), fill=255)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    return out


def circle(img: Image.Image, size: int) -> Image.Image:
    img = cover(img, size, size).convert("RGBA")
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, size - 1, size - 1], fill=255)
    img.putalpha(mask)
    return img


def icon(data: bytes | None, size: int) -> Image.Image | None:
    """Square icon (keeps transparency) scaled to size x size px, or None."""
    if not data:
        return None
    try:
        im = Image.open(BytesIO(data))
        im.seek(0)
        return im.convert("RGBA").resize((size, size), Image.LANCZOS)
    except Exception:
        return None


def letter_badge(size: int, letter: str, color, fnt) -> Image.Image:
    """Round badge with a letter: fallback when a source has no icon."""
    lay, d = layer((size, size))
    d.ellipse([0, 0, size - 1, size - 1], fill=(*color, 70))
    bbox = d.textbbox((0, 0), letter, font=fnt)
    d.text(((size - (bbox[2] - bbox[0])) / 2 - bbox[0], (size - (bbox[3] - bbox[1])) / 2 - bbox[1]),
           letter, font=fnt, fill=(255, 255, 255, 235))
    return lay


def text_width(draw: ImageDraw.ImageDraw, text: str, fnt) -> int:
    return int(draw.textlength(text, font=fnt))


def fit(draw: ImageDraw.ImageDraw, text: str, fnt, max_px: int) -> str:
    """Truncate with an ellipsis so `text` fits in max_px."""
    text = text or ""
    if text_width(draw, text, fnt) <= max_px:
        return text
    while len(text) > 1 and text_width(draw, text + "…", fnt) > max_px:
        text = text[:-1]
    return text.rstrip() + "…"


def fit_spaced(draw: ImageDraw.ImageDraw, text: str, fnt, max_px: int, tracking: float = 2.2) -> str:
    """Like fit(), for text drawn with spaced()."""
    def width(t: str) -> int:
        return text_width(draw, t, fnt) + s(tracking) * max(0, len(t) - 1)
    if width(text) <= max_px:
        return text
    while len(text) > 1 and width(text + "…") > max_px:
        text = text[:-1]
    return text.rstrip() + "…"


def spaced(draw: ImageDraw.ImageDraw, xy, text: str, fnt, fill, tracking: float = 2.2) -> int:
    """Letter-spaced text (small caps labels). Returns the drawn width in px."""
    x, y = xy
    start = x
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += text_width(draw, ch, fnt) + s(tracking)
    return x - start - s(tracking)


def progress_bar(img: Image.Image, x: int, y: int, w: int, h: int, pct: float, color,
                 track_alpha: int = 42, knob: bool = False) -> None:
    """Rounded progress bar; coordinates in canvas px, pct in 0..1."""
    pct = max(0.0, min(1.0, pct))
    lay, d = layer((w + h * 2, h * 3))
    oy = h
    d.rounded_rectangle([0, oy, w, oy + h], radius=h // 2, fill=(255, 255, 255, track_alpha))
    fw = max(h, int(w * pct))
    d.rounded_rectangle([0, oy, fw, oy + h], radius=h // 2, fill=(*color, 255))
    if knob:
        r = int(h * 1.15)
        cx, cy = fw, oy + h // 2
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 255))
    img.alpha_composite(lay, (x, y - oy))


def pill(img: Image.Image, draw_xy, text: str, fnt, text_fill, bg, pad_x: float = 12, height: float = 30) -> int:
    """Rounded label; returns its width in px."""
    x, y = draw_xy
    probe = ImageDraw.Draw(img)
    tw = text_width(probe, text, fnt)
    w, h = tw + s(pad_x) * 2, s(height)
    panel(img, (x, y, x + w, y + h), height / 2, bg)
    bbox = probe.textbbox((0, 0), text, font=fnt)
    ty = y + (h - (bbox[3] - bbox[1])) // 2 - bbox[1]
    ImageDraw.Draw(img).text((x + s(pad_x), ty), text, font=fnt, fill=text_fill)
    return w


def finish(img: Image.Image, radius: float) -> BytesIO:
    """Round the card's corners, downsample to final size and encode PNG."""
    img = rounded(img, radius)
    final = img.resize((img.width // SCALE, img.height // SCALE), Image.LANCZOS)
    buf = BytesIO()
    final.save(buf, format="PNG", optimize=True)
    buf.seek(0)
    return buf
