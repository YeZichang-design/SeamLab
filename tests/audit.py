"""Audit the delivery tree and optionally compare with an independent full run."""

import csv
from hashlib import sha256
from pathlib import Path
import re
import sys
import numpy as np
from PIL import Image


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def audit(other=None):
    base = Path("results/full-c9bf13fc88")
    for doc in [Path("README.md"), *Path("docs").glob("*.md")]:
        for link in re.findall(r"\]\(([^)]+)\)", doc.read_text()):
            if not link.startswith("https://"):
                assert (doc.parent / link).is_file() or (
                    doc.parent / link
                ).is_dir(), link
    for html in Path("results").glob("*/*.html"):
        for link in re.findall('src="([^"]+)"', html.read_text()):
            assert (html.parent / link).is_file(), link
    for row in rows(Path("data/manifest.csv")):
        assert digest(Path("data") / (row["id"] + ".png")) == row["sha256"]
    print("Markdown and galleries linked; input digests verified")
    photos = rows(base / "photos.csv")
    assert len({(r["id"], r["rate"], r["method"]) for r in photos}) == 96
    for row in photos:
        path = base / "photos" / row["file"]
        assert digest(path) == row["sha256"]
        with Image.open(path) as im:
            assert im.size == (int(row["width"]), int(row["height"]))
            im.verify()
    print("96 outputs verified")
    if other:
        for name in ["quality.csv", "optimality.csv", "photos.csv", "key.csv"]:
            assert (base / name).read_bytes() == (other / name).read_bytes(), name
        for file in [*base.glob("photos/*.png"), *base.glob("*-*-*.png")]:
            assert np.array_equal(
                np.asarray(Image.open(file)),
                np.asarray(Image.open(other / file.relative_to(base))),
            ), file

        def timing_keys(folder):
            t = rows(folder / "timing.csv")
            assert len(t) == 240
            assert all(r["status"] == "ok" and float(r["total"]) > 0 for r in t)
            return {(r["group"], r["w"], r["k"], r["rep"], r["method"]) for r in t}

        original = timing_keys(base)
        assert len(original) == 240 and original == timing_keys(other)
        print(
            "Matched four deterministic CSVs, pixels of 96 photos and 36 geometry outputs, and 240 timing keys"
        )


if __name__ == "__main__":
    audit(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
