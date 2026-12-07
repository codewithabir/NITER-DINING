"""
Generates PNG PWA icons (192, 512, maskable 512) for the NITER DINING manifest.
Android Chrome requires raster icons of at least 192px and 512px to offer "Install app".

Run:  backend\\.venv\\Scripts\\python.exe scripts\\generate_pwa_icons.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

BRAND = (15, 61, 62)  # #0f3d3e
ACCENT = (245, 158, 11)  # #f59e0b
WHITE = (255, 255, 255)
OUT_DIR = Path(__file__).resolve().parent.parent / "frontend" / "public" / "icons"


def draw_icon(size: int, maskable: bool) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if maskable:
        # Full-bleed background; keep the glyph inside the central 80% safe zone
        d.rectangle([0, 0, size, size], fill=BRAND)
        pad = size * 0.22
    else:
        d.rounded_rectangle([0, 0, size - 1, size - 1], radius=int(size * 0.22), fill=BRAND)
        pad = size * 0.2

    # Stylised "N" (matching favicon.svg)
    stroke = max(4, int(size * 0.08))
    left, right = pad, size - pad * 1.35
    top, bottom = pad, size - pad
    d.line([(left, bottom), (left, top)], fill=WHITE, width=stroke)
    d.line([(left, top), (right, bottom)], fill=WHITE, width=stroke)
    d.line([(right, bottom), (right, top)], fill=WHITE, width=stroke)

    # Accent dot
    r = size * 0.075
    cx, cy = size - pad * 0.95, size - pad * 1.05
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ACCENT)
    return img


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    draw_icon(192, False).save(OUT_DIR / "icon-192.png")
    draw_icon(512, False).save(OUT_DIR / "icon-512.png")
    draw_icon(512, True).save(OUT_DIR / "icon-maskable-512.png")
    draw_icon(180, True).convert("RGB").save(OUT_DIR / "apple-touch-icon.png")
    print(f"Icons written to {OUT_DIR}")


if __name__ == "__main__":
    main()
