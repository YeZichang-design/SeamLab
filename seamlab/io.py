from io import BytesIO
from PIL import Image, ImageOps
import numpy as np
from .solver import check_rgb


def read(source):
    try:
        with Image.open(source, formats=["PNG", "JPEG"]) as im:
            if getattr(im, "n_frames", 1) != 1:
                raise ValueError("不支持多帧")
            rgb = ImageOps.exif_transpose(im).convert("RGBA")
            return np.array(
                Image.alpha_composite(
                    Image.new("RGBA", rgb.size, "white"), rgb
                ).convert("RGB")
            )
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("请检查文件，需完整的单帧 JPEG 或 PNG") from exc


def png(a):
    check_rgb(a)
    buf = BytesIO()
    Image.fromarray(a).save(buf, "PNG")
    return buf.getvalue()
