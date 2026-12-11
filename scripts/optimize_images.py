"""Make web-sized WebP copies of every JPEG/PNG under assets/.

For assets/<path>/<name>.<ext> it writes:
  assets/web/<path>/<name>-600.webp   (previews: galleries, thumbnails, cards)
  assets/web/<path>/<name>-1000.webp  (images shown in a page, for most screens)
  assets/web/<path>/<name>-1600.webp  (images shown in a page, for sharp screens)
plus assets/web/icon-192.png for the favicon.

Originals are never modified; pages link to them so a click opens the full-size
file. A copy is only rebuilt when its original's contents change (tracked in
assets/web/manifest.json), and copies of deleted originals are removed.
_includes/img_url.html falls back to the original when a copy is missing.

Usage: python scripts/optimize_images.py   (needs Pillow: pip install pillow)
"""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
OUT = ASSETS / "web"
MANIFEST = OUT / "manifest.json"
WIDTHS = (600, 1000, 1600)
EXTS = {".jpg", ".jpeg", ".png"}
QUALITY = 80
VERSION = 1  # bump to rebuild every copy after changing the settings above
ICON = ("icon.png", OUT / "icon-192.png")


def digest(path):
    return f"{VERSION}:{hashlib.sha1(path.read_bytes()).hexdigest()}"


def outputs_for(rel):
    stem = OUT / Path(rel).with_suffix("")
    return [(w, stem.parent / f"{stem.name}-{w}.webp") for w in WIDTHS]


def make_copies(src, outputs):
    with Image.open(src) as img:
        img = ImageOps.exif_transpose(img)  # phone photos store rotation in EXIF
        img = img.convert("RGBA" if img.mode in ("RGBA", "LA", "P") else "RGB")
        for width, dst in outputs:
            copy = img
            if copy.width > width:
                copy = copy.resize((width, round(copy.height * width / copy.width)), Image.LANCZOS)
            dst.parent.mkdir(parents=True, exist_ok=True)
            # Saved without EXIF, so camera and GPS metadata isn't published with the copies.
            copy.save(dst, "WEBP", quality=QUALITY, method=4)


def make_icon(src, dst):
    with Image.open(src) as img:
        img.thumbnail((192, 192), Image.LANCZOS)
        dst.parent.mkdir(parents=True, exist_ok=True)
        img.save(dst, "PNG", optimize=True)


def main():
    old = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    new = {}
    made = before = after = 0

    sources = [p for p in sorted(ASSETS.rglob("*"))
               if p.suffix.lower() in EXTS and OUT not in p.parents]
    for src in sources:
        rel = src.relative_to(ASSETS).as_posix()
        new[rel] = digest(src)
        outputs = outputs_for(rel)
        if old.get(rel) == new[rel] and all(dst.exists() for _, dst in outputs):
            continue
        make_copies(src, outputs)
        made += 1
        before += src.stat().st_size
        after += outputs[-1][1].stat().st_size
        print(f"{rel}: {src.stat().st_size // 1024} KB -> {outputs[-1][1].stat().st_size // 1024} KB")

    icon_rel, icon_dst = ICON
    if (ASSETS / icon_rel).exists():
        key = "favicon:" + icon_rel
        new[key] = digest(ASSETS / icon_rel)
        if old.get(key) != new[key] or not icon_dst.exists():
            make_icon(ASSETS / icon_rel, icon_dst)

    for rel in old.keys() - new.keys():
        if not rel.startswith("favicon:"):
            for _, dst in outputs_for(rel):
                dst.unlink(missing_ok=True)
            print(f"removed copies of deleted {rel}")

    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(new, indent=1, sort_keys=True))
    if made:
        print(f"\n{made} images: {before / 2**20:.1f} MB -> {after / 2**20:.1f} MB at 1600px")
    else:
        print("All web copies are up to date.")


if __name__ == "__main__":
    main()
