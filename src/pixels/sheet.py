from collections.abc import Sequence

from PIL import Image, ImageDraw


def pack(frames: Sequence[Image.Image], columns: int) -> Image.Image:
    """Pack equal-size frames left to right, leaving unused cells transparent."""
    if not frames or type(columns) is not int or columns < 1:
        raise ValueError("Provide frames and a positive integer column count")
    w, h = frames[0].size
    rows = (len(frames) + columns - 1) // columns
    sheet = Image.new("RGBA", (w * columns, h * rows))
    for i, frame in enumerate(frames):
        if frame.size != (w, h) or frame.mode != "RGBA":
            raise ValueError("Frames must all have the same size and use RGBA")
        sheet.paste(frame, (i % columns * w, i // columns * h))
    return sheet


def preview(image: Image.Image, scale: int = 8, *, grid: bool = False) -> Image.Image:
    """Magnify for inspection. Optional guides only affect this copy."""
    if type(scale) is not int or scale < 1 or (grid and scale < 3):
        raise ValueError("Use a positive integer scale (at least 3 for guides)")
    w, h = image.width * scale, image.height * scale
    result = image.resize((w, h), Image.Resampling.NEAREST)
    if grid:
        overlay = Image.new("RGBA", result.size)
        draw = ImageDraw.Draw(overlay)
        for x in range(0, w, scale):
            draw.line((x, 0, x, h), fill=(128, 148, 180, 90))
        for y in range(0, h, scale):
            draw.line((0, y, w, y), fill=(128, 148, 180, 90))
        result = Image.alpha_composite(result, overlay)
    return result
