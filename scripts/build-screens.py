#!/usr/bin/env python3
"""Pre-sized copies of the screenshots shown in phone and watch frames.

Browsers smear small app text when they shrink a 1080px screenshot to a
240px frame, so every <img> in a .slot gets a srcset of copies resampled
ahead of time, saved as lossless WebP. Run after replacing a screenshot, then commit the output:

    python3 scripts/build-screens.py      (needs Pillow)

Each <img> keeps its hand-set `sizes` attribute; this only rewrites srcset.
"""
import hashlib, pathlib, re
from PIL import Image, ImageFilter

PUBLIC = pathlib.Path(__file__).resolve().parent.parent / "public"
OUT = PUBLIC / "screens/v2/sized"
WIDTHS = [144, 196, 232, 252, 288, 400, 464, 504, 720]
OUT.mkdir(exist_ok=True)
made = {}

def variants(rel):
    if rel not in made:
        src = PUBLIC / rel
        tag = hashlib.sha1(src.read_bytes()).hexdigest()[:8]
        im = Image.open(src)
        png = src.suffix == ".png"
        im = im.convert("RGBA" if png else "RGB")
        entries = []
        for w in [w for w in WIDTHS if w < im.width]:
            name = f"{src.stem}-{w}.webp"
            small = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
            small = small.filter(ImageFilter.UnsharpMask(radius=0.6, percent=60, threshold=0))
            small.save(OUT / name, lossless=True, method=6)
            entries.append(f"screens/v2/sized/{name}?v={tag} {w}w")
        entries.append(f"{rel}?v={tag} {im.width}w")
        made[rel] = ", ".join(entries)
    return made[rel]

def rewrite(match):
    tag = match.group(0)
    src = re.search(r'\ssrc="([^"?]+)', tag).group(1)
    if " sizes=" not in tag or not (PUBLIC / src).is_file():
        return tag
    tag = re.sub(r'\ssrcset="[^"]*"', "", tag)
    return tag.replace(" sizes=", f' srcset="{variants(src)}" sizes=', 1)

for page in PUBLIC.glob("*.html"):
    text = page.read_text()
    new = re.sub(r'<img\b[^>]*\ssrc="screens/v2/[^>]*>', rewrite, text)
    if new != text:
        page.write_text(new)
print(f"{len(made)} screenshots, {len(list(OUT.iterdir()))} sized copies")
