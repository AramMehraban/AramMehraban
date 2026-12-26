from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

WIDTH = 900
FRAMES = 32
DURATION_MS = 90

NAVY_TOP = (7, 17, 31)
NAVY_BOTTOM = (10, 39, 57)
CARD = (14, 31, 48)
CYAN = (34, 184, 207)
TEAL = (69, 214, 197)
PALE = (139, 233, 208)
WHITE = (230, 237, 243)
MUTED = (145, 164, 183)
GRID = (20, 54, 72)


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        ]
    )
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


FONT_TITLE = load_font(34, bold=True)
FONT_SUBTITLE = load_font(16, bold=True)
FONT_SMALL = load_font(12)
FONT_CARD = load_font(14, bold=True)
FONT_CARD_SMALL = load_font(10)


def make_background(width: int, height: int) -> Image.Image:
    image = Image.new("RGB", (width, height))
    pixels = image.load()
    for y in range(height):
        ratio = y / max(1, height - 1)
        color = tuple(
            int(NAVY_TOP[channel] * (1 - ratio) + NAVY_BOTTOM[channel] * ratio)
            for channel in range(3)
        )
        for x in range(width):
            pixels[x, y] = color
    draw = ImageDraw.Draw(image)
    for x in range(0, width, 45):
        draw.line((x, 0, x, height), fill=GRID, width=1)
    for y in range(0, height, 32):
        draw.line((0, y, width, y), fill=GRID, width=1)
    draw.rounded_rectangle((1, 1, width - 2, height - 2), radius=16, outline=(38, 59, 80), width=2)
    return image


def draw_centered(draw: ImageDraw.ImageDraw, center_x: int, y: int, text: str, font: ImageFont.ImageFont, fill: tuple[int, int, int]) -> None:
    box = draw.textbbox((0, 0), text, font=font)
    text_width = box[2] - box[0]
    draw.text((center_x - text_width / 2, y), text, font=font, fill=fill)


def point_on_path(points: list[tuple[int, int]], progress: float) -> tuple[float, float]:
    progress = progress % 1.0
    segment_count = len(points) - 1
    scaled = progress * segment_count
    index = min(int(scaled), segment_count - 1)
    local = scaled - index
    x1, y1 = points[index]
    x2, y2 = points[index + 1]
    return x1 + (x2 - x1) * local, y1 + (y2 - y1) * local


def make_header_frame(frame_index: int) -> Image.Image:
    height = 220
    image = make_background(WIDTH, height)
    draw = ImageDraw.Draw(image)
    phase = frame_index / FRAMES

    # Decorative orbital badge on the left.
    cx, cy = 105, 110
    pulse = 3 + int((math.sin(phase * math.tau) + 1) * 2)
    draw.ellipse((cx - 57, cy - 57, cx + 57, cy + 57), outline=(22, 111, 132), width=2)
    draw.ellipse((cx - 43 - pulse, cy - 43 - pulse, cx + 43 + pulse, cy + 43 + pulse), outline=CYAN, width=2)
    draw.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=CARD, outline=TEAL, width=2)
    draw_centered(draw, cx, cy - 19, "AM", FONT_TITLE, WHITE)
    draw_centered(draw, cx, cy + 23, "GIS  /  DATA", FONT_SMALL, PALE)

    # Main profile text.
    draw.text((205, 55), "ARAM MEHRABAN", font=FONT_TITLE, fill=WHITE)
    draw.text((208, 103), "GIS  •  GEOSPATIAL DATA  •  ANALYTICS", font=FONT_SUBTITLE, fill=CYAN)
    draw.text((208, 135), "PYTHON  •  SQL  •  POSTGIS  •  POWER BI", font=FONT_SMALL, fill=MUTED)
    draw.rounded_rectangle((208, 170, 552, 199), radius=8, fill=(14, 44, 59), outline=(34, 126, 145), width=1)
    draw.ellipse((222, 181, 230, 189), fill=TEAL)
    draw.text((241, 178), "OPEN TO GIS & DATA ANALYTICS OPPORTUNITIES", font=FONT_SMALL, fill=WHITE)

    # Geospatial network at the right.
    nodes = [(615, 77), (671, 52), (722, 86), (778, 48), (842, 79), (819, 142), (755, 158), (696, 132), (641, 157)]
    edges = [(0, 1), (0, 7), (1, 2), (1, 3), (2, 3), (2, 7), (2, 4), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8), (0, 8)]
    for a, b in edges:
        draw.line((*nodes[a], *nodes[b]), fill=(30, 104, 126), width=2)
    for index, (x, y) in enumerate(nodes):
        radius = 4 + (1 if (frame_index // 4 + index) % 3 == 0 else 0)
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=CYAN if index % 2 == 0 else TEAL)

    route = [nodes[i] for i in (0, 1, 2, 4, 5, 6, 7, 8, 0)]
    px, py = point_on_path(route, phase)
    glow = 10 + int((math.sin(phase * math.tau * 2) + 1) * 3)
    draw.ellipse((px - glow, py - glow, px + glow, py + glow), fill=(18, 83, 105))
    draw.ellipse((px - 5, py - 5, px + 5, py + 5), fill=PALE, outline=WHITE, width=1)

    # Scanning highlight sweeps across the network area.
    scan_x = 590 + int((phase * 2 % 1) * 300)
    draw.line((scan_x, 35, scan_x, 185), fill=(38, 128, 147), width=1)
    draw.rounded_rectangle((574, 194, 872, 202), radius=4, fill=(20, 51, 67))
    segments = 18
    lit = int(segments * ((phase * 2) % 1))
    for i in range(segments):
        x = 580 + i * 16
        color = TEAL if i <= lit else (35, 75, 89)
        draw.rounded_rectangle((x, 196, x + 10, 200), radius=2, fill=color)

    return image


def make_workflow_frame(frame_index: int) -> Image.Image:
    width, height = 900, 158
    image = make_background(width, height)
    draw = ImageDraw.Draw(image)
    phase = (frame_index / FRAMES) * 4
    active_stage = int(phase) % 4
    local_progress = phase % 1.0

    draw.text((25, 16), "DATA-TO-INSIGHT PIPELINE", font=FONT_SUBTITLE, fill=CYAN)
    cards = [
        (25, "DATA SOURCES", "APIs  •  CSV  •  Open Data"),
        (245, "PREPARATION", "Python  •  SQL  •  Cleaning"),
        (465, "SPATIAL ANALYSIS", "QGIS  •  GeoPandas  •  PostGIS"),
        (685, "VISUALIZATION", "Power BI  •  Tableau  •  Maps"),
    ]
    centers = [(x + 92, 94) for x, _, _ in cards]

    # Connectors behind the cards.
    for index in range(3):
        x1 = cards[index][0] + 190
        x2 = cards[index + 1][0] - 8
        draw.line((x1, 94, x2, 94), fill=(34, 87, 105), width=3)

    # Cards with a moving active highlight.
    for index, (x, title, detail) in enumerate(cards):
        active = index == active_stage
        outline = TEAL if active else (38, 72, 91)
        fill = (17, 49, 62) if active else CARD
        draw.rounded_rectangle((x, 57, x + 190, 132), radius=11, fill=fill, outline=outline, width=3 if active else 1)
        draw.text((x + 13, 72), f"0{index + 1}", font=FONT_SMALL, fill=TEAL if active else MUTED)
        draw.text((x + 42, 70), title, font=FONT_CARD, fill=WHITE if active else MUTED)
        draw.text((x + 13, 101), detail, font=FONT_CARD_SMALL, fill=PALE if active else MUTED)
        if active:
            marker_x = x + 13 + int(150 * local_progress)
            draw.rounded_rectangle((marker_x, 120, marker_x + 28, 124), radius=2, fill=TEAL)

    # Particle travels through the pipeline, including connectors.
    path_points = [(cards[i][0] + 190, 94) for i in range(3)]
    path_points = [(centers[0][0], 94), (cards[0][0] + 190, 94), (cards[1][0] - 8, 94), (centers[1][0], 94), (cards[1][0] + 190, 94), (cards[2][0] - 8, 94), (centers[2][0], 94), (cards[2][0] + 190, 94), (cards[3][0] - 8, 94), (centers[3][0], 94)]
    particle_progress = (frame_index / FRAMES)
    # Use a simple left-to-right moving dot so the loop joins cleanly.
    px = 115 + particle_progress * 670
    draw.ellipse((px - 7, 87, px + 7, 101), fill=(21, 100, 118))
    draw.ellipse((px - 4, 90, px + 4, 98), fill=PALE)

    return image


def save_gif(frames: list[Image.Image], output_path: Path) -> None:
    palette_reference = frames[0].convert(
        "P", palette=Image.Palette.ADAPTIVE, colors=128
    )
    palette_frames = [
        frame.quantize(palette=palette_reference, dither=Image.Dither.NONE)
        for frame in frames
    ]
    palette_frames[0].save(
        output_path,
        save_all=True,
        append_images=palette_frames[1:],
        duration=DURATION_MS,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print(f"[OK] Generated: {output_path.relative_to(ROOT_DIR)} ({output_path.stat().st_size:,} bytes)")


def main() -> None:
    header_frames = [make_header_frame(i) for i in range(FRAMES)]
    workflow_frames = [make_workflow_frame(i) for i in range(FRAMES)]

    save_gif(header_frames, ASSETS_DIR / "animated-header.gif")
    save_gif(workflow_frames, ASSETS_DIR / "animated-workflow.gif")
    print("[SUCCESS] Animated profile assets generated.")


if __name__ == "__main__":
    main()
