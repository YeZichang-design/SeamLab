"""Optional rebuild from extracted scikit-image 0.25.2 wheel data directory."""

import csv, sys, hashlib
from pathlib import Path
from PIL import Image, ImageOps

samples = [
    ("rocket.jpg", "留白", "SpaceX", "PD"),
    ("clock_motion.png", "留白", "Stefan van der Walt", "PD"),
    ("coffee.png", "边缘或多物", "Rachel Michetti", "CC0"),
    ("astronaut.png", "边缘或多物", "NASA", "PD"),
    ("camera.png", "建筑或文字", "Lav Varshney", "CC0"),
    ("text.png", "建筑或文字", "Wikipedia Corner.png", "PD"),
    ("grass.png", "纹理", "linolafett", "CC0"),
    ("chelsea.png", "纹理", "Stefan van der Walt", "CC0"),
]
with open("data/manifest.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(
        "id category author license source file original work transform sha256".split()
    )
    for i, (file, category, author, license) in enumerate(samples, 1):
        a = Image.open(Path(sys.argv[1]) / file).convert("RGB")
        original = a.size
        if i == 1:
            ImageOps.fit(a, (400, 300)).save("examples/campus.png")
        a.thumbnail((320, 320), Image.Resampling.LANCZOS)
        out = Path(f"data/{i}.png")
        a.save(out)
        writer.writerow(
            [
                i,
                category,
                author,
                license,
                "https://github.com/scikit-image/scikit-image/blob/v0.25.2/skimage/data/_fetchers.py",
                file,
                original,
                a.size,
                "RGB thumbnail LANCZOS 320",
                hashlib.sha256(out.read_bytes()).hexdigest(),
            ]
        )
