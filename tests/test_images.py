import subprocess, sys
from io import BytesIO
import numpy as np
import pytest
from PIL import Image
from seamlab.io import read, png
from seamlab.carve import remove, resize, replay, METHODS
from seamlab.cases import B, C, joint, stale
from seamlab.solver import energy, solve
from seamlab.enumerate import brute, score


def reference(a):
    h, w = a.shape[:2]

    def pixel(y, x):
        return a[max(0, min(y, h - 1)), max(0, min(x, w - 1))].tolist()

    def diff(u, v):
        return sum(abs(i - j) for i, j in zip(u, v))

    return [
        [
            diff(pixel(y - 1, x), pixel(y + 1, x))
            + diff(pixel(y, x - 1), pixel(y, x + 1))
            for x in range(w)
        ]
        for y in range(h)
    ]


def test_pipeline():
    rng = np.random.default_rng(101)
    for h in range(1, 6):
        for w in range(1, 6):
            for a in [
                rng.integers(0, 256, (h, w, 3), dtype=np.uint8),
                np.zeros((h, w, 3), np.uint8),
            ]:
                b = a.copy()
                out, steps = resize(a, 1)
                assert np.array_equal(b, a)
                assert len(steps) == w - 1
                for i, t in enumerate(steps):
                    e = reference(b)
                    assert energy(b).tolist() == e
                    p = brute(e)
                    assert (p, score(e, p), w - i) == (t.cols, t.cost, t.width)
                    b = np.array(
                        [list(row[:x]) + list(row[x + 1 :]) for row, x in zip(b, p)]
                    )
                    assert np.array_equal(b, replay(a, steps[: i + 1]))
                assert np.array_equal(b, out)
                assert not np.shares_memory(resize(a, w)[0], a)


def test_examples():
    right, wrong = stale(B)
    assert right[1:] == ((1, 1), 4, [3, 3])
    assert wrong[1:] == ((1, 2), 6, [3, 2])
    out, t = resize(B, 2)
    assert t[1].cols == (1, 1) and out[1, :, 0].tolist() == [3, 3]
    assert joint(C) == (70, (3, (2, 2), (0, 0)), (2, (0, 1), (0, 0)))


@pytest.mark.parametrize(
    "p", [[0], [-1, 0], [4, 3], [0, 2], [2, 0], [0.0, 0.0], [True, False]]
)
def test_invalid(p):
    with pytest.raises(ValueError):
        remove(B, p)


def test_limits():
    for bad in [False, 0, -1, 1.1, 5]:
        with pytest.raises(ValueError):
            resize(B, bad)
    for bad in [B[:0], B[:, :, 0], B.astype(float)]:
        with pytest.raises(ValueError):
            energy(bad)
    with pytest.raises(ValueError):
        remove(B[:, :1], [0, 0])
    for bad in [[], [[-1]], [[1.2]]]:
        with pytest.raises(ValueError):
            solve(bad)
    for c in range(3):
        a = np.zeros((1, 3, 3), np.uint8)
        a[0, 0, c] = 255
        assert energy(a).tolist() == [[255, 255, 0]]


def test_decode(tmp_path):
    f = tmp_path / "file.png"
    Image.new("RGBA", (1, 1), (0, 0, 0, 0)).save(f)
    assert read(f).min() == 255
    Image.new("L", (2, 1), 77).save(f)
    assert (read(f) == 77).all()
    ex = Image.Exif()
    ex[274] = 6
    Image.new("RGB", (2, 1)).save(f, "JPEG", exif=ex)
    assert read(f).shape == (2, 1, 3)
    Image.new("RGB", (2, 2)).save(
        f, save_all=True, append_images=[Image.new("RGB", (2, 2), "red")]
    )
    with pytest.raises(ValueError):
        read(f)
    with pytest.raises(ValueError):
        read(BytesIO(b"bad"))


def test_cli(tmp_path):
    src = tmp_path / "x.png"
    src.write_bytes(png(B))
    out = tmp_path / "out.png"

    def run(w, m, f):
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "seamlab.cli",
                src,
                "--width",
                str(w),
                "--method",
                m,
                "--out",
                f,
            ],
            capture_output=True,
        ).returncode

    for method in METHODS:
        assert run(2, method, out) == 0
        assert np.array_equal(read(out), resize(B, 2, method)[0])
    assert run(0, "dp", out) != 0 and run(2, "dp", src) != 0
