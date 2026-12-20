import math
import re
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image

from utils.site import IMAGE_EXTENSIONS, SITE_ROOT, walk_site


MAX_FILE_BYTES: int | None = 1024 * 1024
MAX_SIDE_PX: int | None = 1920
LARGEST_IMAGES_COUNT = 20


def svg_pixels(value: str | None) -> float | None:
    if value is None:
        return None
    match = re.fullmatch(r"\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*(?:px)?\s*", value)
    if match is None:
        return None
    pixels = float(match[1])
    if not math.isfinite(pixels) or pixels < 0:
        raise ValueError(f"неверный размер SVG: {value}")
    return pixels


def inspect_svg(path: Path) -> tuple[float | None, float | None, str]:
    root = ElementTree.parse(path).getroot()
    if root.tag.rsplit("}", 1)[-1] != "svg":
        raise ValueError("корневой элемент не svg")
    width, height = svg_pixels(root.get("width")), svg_pixels(root.get("height"))
    if width is not None and height is not None:
        return width, height, f"{width:g} × {height:g} px"
    if root.get("viewBox") is not None:
        values = [float(value) for value in re.split(r"[\s,]+", root.get("viewBox").strip())]
        if len(values) != 4 or not all(math.isfinite(value) for value in values) or min(values[2:]) < 0:
            raise ValueError("неверный viewBox")
        # A viewBox uses SVG user units, not necessarily pixels.
        return None, None, f"{values[2]:g} × {values[3]:g} (viewBox)"
    return None, None, "SVG без фиксированных размеров"


def inspect_image(path: Path) -> dict:
    result = {
        "path": path, "size": 0, "width": None, "height": None,
        "dimensions": "не определены", "issues": [],
    }
    try:
        result["size"] = path.stat().st_size
        if path.suffix.casefold() == ".svg":
            width, height, dimensions = inspect_svg(path)
            result.update(width=width, height=height, dimensions=dimensions)
        else:
            with Image.open(path) as image:
                width, height = image.size
                result.update(width=width, height=height, dimensions=f"{width} × {height} px")
    except (OSError, ValueError, ElementTree.ParseError, Image.DecompressionBombError) as error:
        result["issues"].append(f"не удалось определить размер: {error}")

    if MAX_FILE_BYTES is not None and result["size"] > MAX_FILE_BYTES:
        result["issues"].append(f"вес больше {MAX_FILE_BYTES / 1024:g} КБ")
    if (
        MAX_SIDE_PX is not None
        and result["width"] is not None and result["height"] is not None
        and max(result["width"], result["height"]) > MAX_SIDE_PX
    ):
        result["issues"].append(f"сторона больше {MAX_SIDE_PX} px")
    return result


def check_images() -> list[dict]:
    results = []
    for folder, _, filenames in walk_site(SITE_ROOT):
        for name in filenames:
            path = folder / name
            if path.suffix.casefold() in IMAGE_EXTENSIONS:
                results.append(inspect_image(path))
    return sorted(results, key=lambda result: (-result["size"], str(result["path"])))


def format_image_size(size: int) -> str:
    if size >= 1024 * 1024:
        return f"{size / (1024 * 1024):.2f} МБ"
    return f"{size / 1024:.1f} КБ"
