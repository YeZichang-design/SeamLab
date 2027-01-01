import argparse
from pathlib import Path
from .io import read, png
from .carve import METHODS, resize


def main():
    p = argparse.ArgumentParser(description="保持高度，缩窄静态图")
    p.add_argument("source", type=Path)
    p.add_argument("--width", type=int, required=True)
    p.add_argument("--method", choices=METHODS, default="dp")
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    try:
        if args.out.suffix.lower() != ".png" or (
            args.out.exists() and args.out.samefile(args.source)
        ):
            p.error("请指定不同于源文件的 PNG 路径")
        a, _ = resize(read(args.source), args.width, args.method)
        args.out.write_bytes(png(a))
        print(f"{a.shape[1]} × {len(a)}")
    except (ValueError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
