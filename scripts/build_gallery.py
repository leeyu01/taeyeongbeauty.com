#!/usr/bin/env python3
"""Build gallery assets from nail/*.jpg.

Creates (skipping files that are already up to date):
  thumbs/nailN.webp  480px wide  -> gallery grid
  view/nailN.webp    1200px max  -> hero + lightbox
  gallery.json       list of images, newest (highest number) first

Usage: python3 scripts/build_gallery.py
Requires: Pillow
"""
import json
import re
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "nail"
THUMBS = ROOT / "thumbs"
VIEW = ROOT / "view"

THUMB_BOX = (480, 600)
VIEW_BOX = (1200, 1200)


def needs_build(src: Path, dst: Path) -> bool:
    return not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime


def save(im: Image.Image, box, dst: Path, quality: int):
    im = im.copy()
    im.thumbnail(box, Image.LANCZOS)
    im.save(dst, "WEBP", quality=quality, method=6)
    return im.size


def main():
    THUMBS.mkdir(exist_ok=True)
    VIEW.mkdir(exist_ok=True)

    files = []
    for p in SRC.iterdir():
        m = re.fullmatch(r"nail(\d+)\.(jpe?g|png|webp)", p.name, re.I)
        if m:
            files.append((int(m.group(1)), p))
    files.sort(key=lambda x: x[0], reverse=True)  # newest first

    items = []
    for num, p in files:
        name = f"nail{num}.webp"
        t_dst, v_dst = THUMBS / name, VIEW / name
        with Image.open(p) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            if needs_build(p, t_dst):
                save(im, THUMB_BOX, t_dst, 75)
            if needs_build(p, v_dst):
                save(im, VIEW_BOX, v_dst, 80)
            with Image.open(t_dst) as t:
                tw, th = t.size
        items.append({
            "thumb": f"thumbs/{name}",
            "view": f"view/{name}",
            "full": f"nail/{p.name}",
            "w": tw,
            "h": th,
        })

    # remove generated files whose source no longer exists
    valid = {f"nail{n}.webp" for n, _ in files}
    for d in (THUMBS, VIEW):
        for f in d.glob("*.webp"):
            if f.name not in valid:
                f.unlink()

    (ROOT / "gallery.json").write_text(
        json.dumps({"images": items}, indent=1) + "\n", encoding="utf-8"
    )
    print(f"{len(items)} images -> gallery.json")


if __name__ == "__main__":
    main()
