"""Generate the Conan Clean icon and all MSIX tile assets with Pillow.

Design: a deep-blue rounded square with a white package/cube and a green
sparkle (clean) accent. Rendered at 1024px and downsampled for crisp edges.
"""
import math
import os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(__file__), "..", "packaging", "assets")
S = 1024
BG_TOP, BG_BOT = (30, 94, 200), (14, 42, 112)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_glyph(d: ImageDraw.ImageDraw, size: int):
    """White isometric cube + green sparkle, centered on a size x size canvas."""
    c = size / 2
    r = size * 0.27
    cy = c + size * 0.02
    top = (c, cy - r)
    ur = (c + r * math.cos(math.radians(30)), cy - r / 2)
    lr = (c + r * math.cos(math.radians(30)), cy + r / 2)
    bot = (c, cy + r)
    ll = (c - r * math.cos(math.radians(30)), cy + r / 2)
    ul = (c - r * math.cos(math.radians(30)), cy - r / 2)
    ctr = (c, cy)
    d.polygon([top, ur, ctr, ul], fill=(255, 255, 255))            # top face
    d.polygon([ul, ctr, bot, ll], fill=(206, 224, 250))            # left face
    d.polygon([ur, lr, bot, ctr], fill=(150, 184, 238))            # right face
    # sparkle (4-point star)
    sx, sy, sr = c + r * 1.0, cy - r * 1.05, size * 0.15
    k = 0.22
    pts = []
    for i in range(8):
        ang = math.radians(i * 45 - 90)
        rad = sr if i % 2 == 0 else sr * k
        pts.append((sx + rad * math.cos(ang), sy + rad * math.sin(ang)))
    d.polygon(pts, fill=(80, 220, 140))
    sx2, sy2, sr2 = c - r * 1.05, cy + r * 0.95, size * 0.07
    pts = []
    for i in range(8):
        ang = math.radians(i * 45 - 90)
        rad = sr2 if i % 2 == 0 else sr2 * k
        pts.append((sx2 + rad * math.cos(ang), sy2 + rad * math.sin(ang)))
    d.polygon(pts, fill=(80, 220, 140))


def background(size: int, rounded: bool) -> Image.Image:
    img = Image.new("RGBA", (size, size))
    px = ImageDraw.Draw(img)
    for y in range(size):
        px.line([(0, y), (size, y)], fill=lerp(BG_TOP, BG_BOT, y / size) + (255,))
    if rounded:
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=int(size * 0.22), fill=255)
        img.putalpha(mask)
    return img


def square(size: int, rounded=True, glyph_scale=1.0) -> Image.Image:
    base = background(S, rounded)
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw_glyph(ImageDraw.Draw(layer), S)
    if glyph_scale != 1.0:
        n = int(S * glyph_scale)
        g = layer.resize((n, n), Image.LANCZOS)
        layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        layer.paste(g, ((S - n) // 2, (S - n) // 2), g)
    base.alpha_composite(layer)
    return base.resize((size, size), Image.LANCZOS)


def wide(w: int, h: int) -> Image.Image:
    img = background(max(w, h) * 2, rounded=False).resize((w, h), Image.LANCZOS)
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw_glyph(ImageDraw.Draw(layer), S)
    gs = layer.resize((int(h * 0.85),) * 2, Image.LANCZOS)
    img.alpha_composite(gs, ((w - gs.width) // 2, (h - gs.height) // 2))
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    save = lambda im, n: im.save(os.path.join(OUT, n))

    # Required MSIX visual assets
    save(square(50), "StoreLogo.png")
    save(square(44, glyph_scale=1.0), "Square44x44Logo.png")
    save(square(150), "Square150x150Logo.png")
    save(square(71), "SmallTile.png")
    save(square(310), "LargeTile.png")
    save(wide(310, 150), "Wide310x150Logo.png")
    save(wide(620, 300), "SplashScreen.png")
    # Scaled variants (Windows picks the best match)
    for sc in (100, 125, 150, 200, 400):
        f = sc / 100
        save(square(int(44 * f)), f"Square44x44Logo.scale-{sc}.png")
        save(square(int(150 * f)), f"Square150x150Logo.scale-{sc}.png")
    for t in (16, 24, 32, 48, 256):  # unplated targetsize variants for taskbar/start
        save(square(t, rounded=False), f"Square44x44Logo.targetsize-{t}.png")
        save(square(t, rounded=False), f"Square44x44Logo.altform-unplated_targetsize-{t}.png")
    # .ico for the exe / window
    ico = square(256)
    ico.save(os.path.join(OUT, "icon.ico"), sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    save(square(1024), "icon-1024.png")  # Store listing logo (use 1080 if you prefer)
    print("Wrote assets to", os.path.abspath(OUT))


if __name__ == "__main__":
    main()
