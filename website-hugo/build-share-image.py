#!/usr/bin/env python3
"""Build the default share image (issue #26): static/images/mondaiycoffee-share.jpg, 1200x630.

What social sites show when someone shares a page (params.image in hugo.toml). It is made only
from the brand's own direction-B images in static/images/brand/, cut up and laid out again:

  - the cup in flight, its flames, the torn paper strips and the sky to its left come from the
    link preview card (MondaiyCoffee-Social-GitHub-Social-Preview-B-1280x640.png);
  - the wordmark, the "Community is rocket fuel." line and the cream "every Monday" card come
    from the wide banner (MondaiyCoffee-Social-Wide-Banner-B-2560x800.png), which draws them at
    twice the size, so they stay sharp when set larger here than on the preview card;
  - the sky behind them is clean sky from the wide banner, tiled.

So the type is the real Cooper Black (and Caveat, Lora) exactly as the brand images have it; no
font file is needed and nothing is redrawn. The words on the card are the banner's: if the
meeting time or address changes, remake the brand images first, then run this again.

Needs Python 3 with Pillow and numpy (pip install Pillow numpy). Run from website-hugo/:
    python3 build-share-image.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
BRAND = HERE / "static/images/brand"
OUT = HERE / "static/images/mondaiycoffee-share.jpg"
W, H = 1200, 630
SKY = np.array([40, 27, 15], float)     # the brand images' coffee sky (median of a clean patch)
MARKER = (23, 19, 15)                   # --marker in assets/rocket/rocket.css


def load(name):
    return Image.open(BRAND / name).convert("RGB")


def lift(img, box, bg=SKY, full=205.0):
    """Lift light type off the dark sky: alpha from how far each pixel stands above the sky,
    colour un-mixed from the sky, so it can be set down again at another size."""
    a = np.asarray(img.crop(box), float)
    diff = (a - bg).max(axis=2)
    alpha = np.clip(diff / full, 0, 1)
    alpha[alpha < 0.06] = 0                      # the sky's own grain stays behind
    safe = np.where(alpha > 0, alpha, 1)[..., None]
    rgb = np.clip(bg + (a - bg) / safe, 0, 255)
    return Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8), "RGBA")


def card_from(banner):
    """The cream card with its dark outline, cut along the outline. Its translucent shadow is
    left behind (it lay over the banner's strips) and drawn again by place_card."""
    x0, y0, x1, y1 = 180, 360, 1250, 700
    a = np.asarray(banner.crop((x0, y0, x1, y1)), int)
    cream = (a[..., 0] > 215) & (a[..., 1] > 205) & (a[..., 2] > 185)
    hull = np.zeros_like(cream)
    for y in range(cream.shape[0]):              # fill the type back in, row by row
        xs = np.nonzero(cream[y])[0]
        if len(xs) > 200:
            hull[y, xs.min():xs.max() + 1] = True
    for x in range(cream.shape[1]):              # and column by column
        ys = np.nonzero(hull[:, x])[0]
        if len(ys):
            hull[ys.min():ys.max() + 1, x] = True
    m = Image.fromarray((hull * 255).astype(np.uint8))
    m = m.filter(ImageFilter.GaussianBlur(4)).point(lambda v: 255 if v > 8 else 0)  # out to the outline, corners round
    m = m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1))
    out = banner.crop((x0, y0, x1, y1)).convert("RGBA")
    out.putalpha(m)
    return out.crop(m.getbbox())


def sky_tile(banner, w, h):
    """Clean sky from the wide banner (between the card and the cup), halved to this image's
    scale and tiled with flips so the stars do not repeat in an obvious grid."""
    patch = banner.crop((1260, 250, 1900, 580)).resize((320, 165), Image.LANCZOS)  # below "Coffee", above the strips
    variants = [patch, patch.transpose(Image.FLIP_LEFT_RIGHT),
                patch.transpose(Image.FLIP_TOP_BOTTOM), patch.transpose(Image.ROTATE_180)]
    out = Image.new("RGB", (w, h))
    for j, y in enumerate(range(0, h, 165)):
        for i, x in enumerate(range(0, w, 320)):
            out.paste(variants[(i + 2 * j) % 4], (x, y))
    return out


def place(canvas, layer, x, y, width):
    h = round(layer.height * width / layer.width)
    canvas.alpha_composite(layer.resize((width, h), Image.LANCZOS), (x, y))
    return h


def main():
    banner = load("MondaiyCoffee-Social-Wide-Banner-B-2560x800.png")
    preview = load("MondaiyCoffee-Social-GitHub-Social-Preview-B-1280x640.png")

    # The ground: the preview card at 630 tall, its left 60px trimmed so the cup sits further right.
    scale = H / preview.height
    base = preview.resize((round(preview.width * scale), H), Image.LANCZOS)
    trim = base.width - W
    base = base.crop((trim, 0, trim + W, H)).convert("RGBA")

    # Clear the preview's own words: clean sky over everything left of the cup and above the
    # strips, faded in at both edges so no seam shows.
    clear_right = round(830 * scale) - trim      # just left of the cup
    clear_bottom = round(490 * scale)            # just above the torn strips
    mask = np.zeros((H, W), float)
    mask[:clear_bottom, :clear_right] = 1
    fade = 40
    mask[:, clear_right - fade:clear_right] *= np.linspace(1, 0, fade)[None, :]
    mask[clear_bottom - 8:clear_bottom, :] *= np.linspace(1, 0, 8)[:, None]
    sky = sky_tile(banner, W, H).convert("RGBA")
    sky.putalpha(Image.fromarray((mask * 255).astype(np.uint8)))
    base.alpha_composite(sky)

    # The words, set larger than on the preview card.
    # wordmark and tagline in one piece, as the banner sets them (the tagline's ascenders reach
    # up between the wordmark's descenders, so they cannot be cut apart with a straight line)
    words = lift(banner, (185, 60, 1760, 335))
    domain = lift(preview, (92, 446, 306, 478), full=150)
    card = card_from(banner)

    left = 54
    y = 58
    y += place(base, words, left, y, 735) + 22
    cw = 660
    ch = round(card.height * cw / card.width)
    shadow = Image.new("RGBA", (cw, ch), MARKER + (0,))
    shadow.putalpha(card.split()[3].resize((cw, ch), Image.LANCZOS).point(lambda v: v * 0.8))
    base.alpha_composite(shadow, (left + 9, y + 11))   # falls down and to the right, like the brand's
    place(base, card, left, y, cw)
    y += ch + 20
    place(base, domain, left + 6, y, round(domain.width * 1.3))

    out = base.convert("RGB")
    out.save(OUT, "JPEG", quality=86, optimize=True, progressive=True)
    print(f"{OUT.relative_to(HERE)}: {out.width}x{out.height}, {OUT.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
