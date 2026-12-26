from __future__ import annotations

import math
import os
import textwrap
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

# Run from the repository at: scripts/generate_animations.py
ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

USERNAME = os.getenv("GITHUB_USERNAME", "AramMehraban").strip()
TOKEN = os.getenv("PROFILE_TOKEN") or os.getenv("GITHUB_TOKEN")
AVATAR_URL = os.getenv("PROFILE_AVATAR_URL", "").strip()

W = 900
FRAMES = 24
TYPE_FRAMES = 16
DURATION_MS = 105
TIMEOUT = 20

BG_TOP = (5, 14, 28)
BG_BOTTOM = (10, 36, 54)
PANEL = (11, 27, 44)
PANEL_2 = (15, 42, 59)
BORDER = (33, 75, 96)
GRID = (15, 49, 66)
CYAN = (41, 204, 230)
TEAL = (61, 226, 190)
PALE = (183, 250, 239)
WHITE = (235, 244, 250)
MUTED = (142, 169, 188)
DIM = (59, 91, 109)

SESSION = requests.Session()
SESSION.headers.update({
    "Accept": "application/vnd.github+json",
    "User-Agent": f"{USERNAME}-animated-profile-generator",
    "X-GitHub-Api-Version": "2022-11-28",
})
if TOKEN:
    SESSION.headers["Authorization"] = f"Bearer {TOKEN}"


def load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        [
            "C:/Windows/Fonts/arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf",
        ]
        if bold else [
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        ]
    )
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            pass
    return ImageFont.load_default()


F_TITLE = load_font(31, True)
F_H2 = load_font(19, True)
F_H3 = load_font(14, True)
F_BODY = load_font(13)
F_SMALL = load_font(11)
F_TINY = load_font(9)


def base_image(width: int, height: int) -> Image.Image:
    image = Image.new("RGB", (width, height))
    px = image.load()
    for y in range(height):
        t = y / max(1, height - 1)
        c = tuple(round(BG_TOP[i] * (1 - t) + BG_BOTTOM[i] * t) for i in range(3))
        for x in range(width):
            px[x, y] = c
    d = ImageDraw.Draw(image)
    for x in range(0, width, 45):
        d.line((x, 0, x, height), fill=GRID, width=1)
    for y in range(0, height, 32):
        d.line((0, y, width, y), fill=GRID, width=1)
    d.rounded_rectangle((1, 1, width - 2, height - 2), radius=18, outline=BORDER, width=2)
    return image


def text_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont) -> int:
    box = draw.textbbox((0, 0), text, font=font)
    return box[2] - box[0]


def centered(draw: ImageDraw.ImageDraw, center_x: int, y: int, text: str,
             font: ImageFont.ImageFont, fill: tuple[int, int, int]) -> None:
    draw.text((center_x - text_width(draw, text, font) / 2, y), text, font=font, fill=fill)


def add_glow_scan(image: Image.Image, scan_x: int, y0: int, y1: int,
                  color: tuple[int, int, int] = CYAN, thickness: int = 3) -> Image.Image:
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.line((scan_x, y0, scan_x, y1), fill=(*color, 210), width=thickness)
    od.line((scan_x - 8, y0, scan_x - 8, y1), fill=(*color, 45), width=5)
    od.line((scan_x + 8, y0, scan_x + 8, y1), fill=(*color, 45), width=5)
    glow = overlay.filter(ImageFilter.GaussianBlur(radius=10))
    image = Image.alpha_composite(image.convert("RGBA"), glow)
    image = Image.alpha_composite(image, overlay)
    return image.convert("RGB")


def add_horizontal_glow(image: Image.Image, scan_y: int, x0: int, x1: int) -> Image.Image:
    overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.line((x0, scan_y, x1, scan_y), fill=(*TEAL, 180), width=2)
    glow = overlay.filter(ImageFilter.GaussianBlur(radius=8))
    out = Image.alpha_composite(image.convert("RGBA"), glow)
    out = Image.alpha_composite(out, overlay)
    return out.convert("RGB")


def type_text(full: str, frame: int, total: int = TYPE_FRAMES) -> str:
    count = int(len(full) * min(1.0, max(0.0, frame / max(1, total - 1))))
    return full[:count]


def wrap_to_lines(text: str, width: int) -> list[str]:
    return textwrap.wrap(text, width=width, break_long_words=False, break_on_hyphens=False)


def save_gif(frames: list[Image.Image], name: str) -> None:
    if not frames:
        raise ValueError(f"No frames generated for {name}")
    path = ASSETS_DIR / name
    reference = frames[0].convert("P", palette=Image.Palette.ADAPTIVE, colors=128)
    indexed = [f.convert("RGB").quantize(palette=reference, dither=Image.Dither.NONE) for f in frames]
    indexed[0].save(
        path,
        save_all=True,
        append_images=indexed[1:],
        duration=DURATION_MS,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print(f"[OK] {path.relative_to(ROOT_DIR)} ({path.stat().st_size:,} bytes)")


def api_json(url: str, params: dict[str, Any] | None = None) -> Any:
    r = SESSION.get(url, params=params, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def fetch_profile_data() -> dict[str, Any]:
    data: dict[str, Any] = {
        "public_repos": 0, "followers": 0, "stars": 0, "forks": 0,
        "languages": [], "avatar": None, "contributions": None,
    }
    try:
        user = api_json(f"https://api.github.com/users/{USERNAME}")
        data["public_repos"] = int(user.get("public_repos", 0))
        data["followers"] = int(user.get("followers", 0))
        AVATAR = AVATAR_URL or user.get("avatar_url", "")
        if AVATAR:
            response = SESSION.get(AVATAR, timeout=TIMEOUT)
            response.raise_for_status()
            data["avatar"] = Image.open(BytesIO(response.content)).convert("RGB")

        repos: list[dict[str, Any]] = []
        for page in range(1, 4):
            batch = api_json(
                f"https://api.github.com/users/{USERNAME}/repos",
                {"per_page": 100, "page": page, "type": "owner", "sort": "updated", "direction": "desc"},
            )
            if not isinstance(batch, list):
                break
            repos.extend(batch)
            if len(batch) < 100:
                break

        own = [repo for repo in repos if not repo.get("fork", False)]
        data["stars"] = sum(int(repo.get("stargazers_count", 0)) for repo in own)
        data["forks"] = sum(int(repo.get("forks_count", 0)) for repo in own)

        lang_bytes: dict[str, int] = {}
        for repo in own[:30]:
            try:
                langs = api_json(repo.get("languages_url", "")) if repo.get("languages_url") else {}
                if isinstance(langs, dict):
                    for name, count in langs.items():
                        lang_bytes[name] = lang_bytes.get(name, 0) + int(count)
            except requests.RequestException:
                continue
        total = sum(lang_bytes.values())
        if total:
            ranked = sorted(lang_bytes.items(), key=lambda item: item[1], reverse=True)
            top = ranked[:6]
            other = sum(v for _, v in ranked[6:])
            if other:
                top.append(("Other", other))
            data["languages"] = [(k, v / sum(x for _, x in top) * 100) for k, v in top]
        else:
            counts: dict[str, int] = {}
            for repo in own:
                if repo.get("language"):
                    counts[repo["language"]] = counts.get(repo["language"], 0) + 1
            total_repos = max(1, sum(counts.values()))
            data["languages"] = [(k, v / total_repos * 100) for k, v in sorted(counts.items(), key=lambda x: x[1], reverse=True)[:6]]
    except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
        print(f"[WARN] GitHub REST data unavailable: {exc}")

    if TOKEN:
        query = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
        try:
            r = SESSION.post("https://api.github.com/graphql", json={"query": query, "variables": {"login": USERNAME}}, timeout=TIMEOUT)
            r.raise_for_status()
            body = r.json()
            data["contributions"] = body.get("data", {}).get("user", {}).get("contributionsCollection", {}).get("contributionCalendar")
        except (requests.RequestException, ValueError, TypeError):
            print("[WARN] Contribution calendar could not be fetched; set PROFILE_TOKEN to enable it.")
    return data


def load_avatar(profile_data: dict[str, Any]) -> Image.Image | None:
    avatar = profile_data.get("avatar")
    if avatar is None:
        local = ASSETS_DIR / "profile.jpg"
        if local.exists():
            try:
                avatar = Image.open(local).convert("RGB")
            except OSError:
                avatar = None
    if avatar is None:
        print("[WARN] Could not load profile avatar. Header will use AM initials.")
        return None
    return ImageOps.fit(avatar, (150, 150), method=Image.Resampling.LANCZOS)


def draw_avatar(draw: ImageDraw.ImageDraw, image: Image.Image | None, x: int, y: int, frame: int) -> None:
    pulse = int((math.sin(frame / FRAMES * math.tau) + 1) * 3)
    draw.ellipse((x - 9 - pulse, y - 9 - pulse, x + 159 + pulse, y + 159 + pulse), outline=(22, 111, 139), width=2)
    draw.ellipse((x - 4, y - 4, x + 154, y + 154), outline=CYAN, width=2)
    if image is not None:
        mask = Image.new("L", (150, 150), 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, 149, 149), radius=22, fill=255)
        draw._image.paste(image, (x, y), mask)  # PIL draw context is attached to the frame image
    else:
        draw.rounded_rectangle((x, y, x + 150, y + 150), radius=22, fill=PANEL_2, outline=TEAL, width=2)
        centered(draw, x + 75, y + 45, "AM", F_TITLE, WHITE)
        centered(draw, x + 75, y + 91, "GIS / DATA", F_SMALL, PALE)


def make_header(profile: dict[str, Any]) -> None:
    avatar = load_avatar(profile)
    frames = []
    title = "GIS & GEOSPATIAL DATA | DATA ANALYTICS SPECIALIST"
    subtitle = "Geospatial Intelligence  ·  Python Development  ·  SQL  ·  Business Intelligence"
    pitch = "Turning Geospatial and Business Data into Meaningful Insights."
    for i in range(FRAMES):
        im = base_image(900, 260)
        d = ImageDraw.Draw(im)
        draw_avatar(d, avatar, 36, 55, i)
        d.text((218, 38), "ARAM MEHRABAN", font=F_TITLE, fill=WHITE)
        d.text((220, 82), "GEOINFORMATION  /  DATA INTELLIGENCE", font=F_SMALL, fill=TEAL)
        # Title in a bordered box, revealed like a terminal/typewriter.
        d.rounded_rectangle((215, 108, 865, 151), radius=9, fill=PANEL_2, outline=(35, 126, 151), width=2)
        shown = type_text(title, min(i, TYPE_FRAMES - 1), TYPE_FRAMES)
        d.text((231, 121), shown, font=F_H3, fill=PALE)
        if i >= TYPE_FRAMES - 1:
            d.text((231 + text_width(d, title, F_H3), 121), "▌", font=F_H3, fill=CYAN)
        d.text((220, 166), subtitle, font=F_SMALL, fill=MUTED)
        d.text((220, 190), pitch, font=F_BODY, fill=WHITE)
        d.rounded_rectangle((215, 220, 865, 246), radius=8, fill=(9, 29, 45), outline=BORDER, width=1)
        d.text((232, 226), "GITHUB  ·  LINKEDIN  ·  EMAIL", font=F_SMALL, fill=TEAL)
        # Moving scan line crosses the text panel and photo.
        x = 225 + int(((i - 8) % 16) / 15 * 630) if i >= 8 else 225
        im = add_glow_scan(im, x, 28, 248, TEAL, 2)
        frames.append(im)
    save_gif(frames, "animated-header.gif")


def make_about() -> None:
    p1 = "I am a GIS and Geospatial Data professional with an engineering background, specializing in geospatial data processing, spatial analysis, spatial databases, Python programming, and data-driven solutions."
    p2 = "My work combines GIS technologies, Python, SQL, PostgreSQL/PostGIS, and Business Intelligence to transform complex geospatial and business datasets into meaningful insights."
    p3 = "I am particularly interested in building reproducible analytical workflows, automating data processing, developing spatial databases, and creating interactive data visualizations."
    full = p1 + "  " + p2 + "  " + p3
    lines = wrap_to_lines(full, 112)
    frames = []
    total_type = 18
    for i in range(32):
        im = base_image(900, 255)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((22, 20, 878, 234), radius=16, fill=PANEL, outline=BORDER, width=2)
        d.text((43, 37), "// ABOUT ME  |  PROFILE INITIALIZATION", font=F_H3, fill=CYAN)
        typed = type_text(full, min(i, total_type - 1), total_type)
        # Draw as three paragraphs while typing, then display complete text.
        cursor = 0
        y = 78
        for paragraph in (p1, p2, p3):
            part = typed[cursor:cursor + len(paragraph)]
            cursor += len(paragraph) + 2
            plines = wrap_to_lines(part, 112)
            for line in plines:
                d.text((44, y), line, font=F_BODY, fill=WHITE)
                y += 22
            y += 9
        if i < total_type - 1:
            d.text((44, min(211, y + 1)), "▌", font=F_BODY, fill=TEAL)
        else:
            scan_y = 68 + int(((i - total_type) / max(1, 32 - total_type - 1)) * 150)
            im = add_horizontal_glow(im, scan_y, 28, 872)
        frames.append(im)
    save_gif(frames, "animated-about.gif")


def make_focus() -> None:
    items = [
        ("GEOSPATIAL ANALYSIS", "QGIS  ·  ArcGIS Pro  ·  GeoPandas", "Spatial data, raster and vector workflows"),
        ("DATA ENGINEERING", "Python  ·  SQL  ·  PostgreSQL  ·  PostGIS", "Data preparation, automation and spatial SQL"),
        ("BUSINESS INTELLIGENCE", "Power BI  ·  DAX  ·  Tableau", "Analytics, dashboards and data storytelling"),
    ]
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 190)
        d = ImageDraw.Draw(im)
        d.text((30, 20), "// PROFESSIONAL FOCUS", font=F_H3, fill=CYAN)
        for idx, (title, tools, desc) in enumerate(items):
            x = 28 + idx * 290
            y = 59
            d.rounded_rectangle((x, y, x + 270, 162), radius=12, fill=PANEL, outline=TEAL if idx == i % 3 else BORDER, width=3 if idx == i % 3 else 1)
            d.text((x + 16, y + 15), f"0{idx + 1}  /  {title}", font=F_H3, fill=PALE if idx == i % 3 else CYAN)
            d.text((x + 16, y + 45), tools, font=F_SMALL, fill=WHITE)
            d.text((x + 16, y + 70), desc, font=F_TINY, fill=MUTED)
            if idx == i % 3:
                xx = x + 10 + int((i % 8) / 7 * 240)
                d.rounded_rectangle((xx, 147, xx + 34, 151), radius=2, fill=TEAL)
        im = add_glow_scan(im, 30 + int(i / (FRAMES - 1) * 840), 48, 177, TEAL, 2)
        frames.append(im)
    save_gif(frames, "animated-focus.gif")


def make_workflow() -> None:
    cards = [
        ("DATA SOURCES", "APIs  ·  CSV  ·  Open Data"),
        ("PREPARATION", "Python  ·  SQL  ·  Cleaning"),
        ("SPATIAL ANALYSIS", "QGIS  ·  GeoPandas  ·  PostGIS"),
        ("VISUALIZATION", "Power BI  ·  Tableau  ·  Maps"),
    ]
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 174)
        d = ImageDraw.Draw(im)
        d.text((28, 16), "// DATA-TO-INSIGHT PIPELINE", font=F_H3, fill=CYAN)
        for idx, (title, detail) in enumerate(cards):
            x = 22 + idx * 220
            active = (i // 6) % 4 == idx
            d.rounded_rectangle((x, 55, x + 200, 140), radius=12, fill=PANEL_2 if active else PANEL, outline=TEAL if active else BORDER, width=3 if active else 1)
            d.text((x + 13, 69), f"0{idx + 1}", font=F_SMALL, fill=TEAL)
            d.text((x + 46, 68), title, font=F_H3, fill=WHITE if active else MUTED)
            d.text((x + 13, 103), detail, font=F_TINY, fill=PALE if active else MUTED)
        px = 47 + int(i / (FRAMES - 1) * 805)
        d.ellipse((px - 8, 145, px + 8, 161), fill=(20, 91, 112), outline=CYAN, width=1)
        d.ellipse((px - 3, 150, px + 3, 156), fill=PALE)
        im = add_horizontal_glow(im, 153, 28, 872)
        frames.append(im)
    save_gif(frames, "animated-workflow.gif")


def make_stack() -> None:
    tools = ["Python", "SQL", "QGIS", "ArcGIS Pro", "ArcGIS Online", "GeoPandas", "Shapely", "Rasterio", "ArcPy", "Pandas", "NumPy", "PostgreSQL", "PostGIS", "Power BI", "Power Query", "DAX", "Excel", "Tableau", "Streamlit", "GitHub Actions"]
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 238)
        d = ImageDraw.Draw(im)
        d.text((28, 18), "// TECHNOLOGY STACK  |  TOOLSET", font=F_H3, fill=CYAN)
        for n, tool in enumerate(tools):
            row, col = divmod(n, 5)
            x, y = 28 + col * 171, 53 + row * 42
            active = (n == (i // 2) % len(tools))
            d.rounded_rectangle((x, y, x + 157, y + 29), radius=7, fill=PANEL_2 if active else PANEL, outline=TEAL if active else BORDER, width=2 if active else 1)
            d.ellipse((x + 10, y + 11, x + 18, y + 19), fill=TEAL if active else CYAN)
            d.text((x + 27, y + 8), tool, font=F_SMALL, fill=WHITE if active else MUTED)
        im = add_glow_scan(im, 25 + int(i / (FRAMES - 1) * 850), 44, 225, CYAN, 2)
        frames.append(im)
    save_gif(frames, "animated-stack.gif")


def make_core_technologies() -> None:
    rows = [
        ("GIS & GEOSPATIAL", "QGIS  ·  ArcGIS Pro  ·  ArcGIS Online"),
        ("GEOSPATIAL PYTHON", "GeoPandas  ·  Shapely  ·  Rasterio  ·  ArcPy"),
        ("PROGRAMMING", "Python  ·  SQL  ·  Pandas  ·  NumPy"),
        ("DATABASES", "PostgreSQL  ·  PostGIS  ·  Spatial SQL"),
        ("BUSINESS INTELLIGENCE", "Power BI  ·  Tableau  ·  DAX"),
        ("DATA PROCESSING", "Power Query  ·  Excel  ·  Data Cleaning"),
        ("DEVELOPMENT", "Streamlit  ·  Git  ·  GitHub Actions  ·  VS Code  ·  Linux"),
    ]
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 310)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((24, 16, 876, 292), radius=14, fill=PANEL, outline=BORDER, width=2)
        d.text((44, 30), "// CORE TECHNOLOGIES", font=F_H3, fill=CYAN)
        d.text((46, 57), "AREA", font=F_TINY, fill=TEAL)
        d.text((280, 57), "TECHNOLOGIES", font=F_TINY, fill=TEAL)
        d.line((43, 76, 855, 76), fill=BORDER, width=1)
        active = (i // 3) % len(rows)
        for idx, (area, technology) in enumerate(rows):
            y = 88 + idx * 27
            if idx == active:
                d.rounded_rectangle((39, y - 4, 859, y + 21), radius=5, fill=PANEL_2, outline=(25, 115, 139), width=1)
            d.text((51, y), area, font=F_SMALL, fill=PALE if idx == active else MUTED)
            d.text((280, y), technology, font=F_SMALL, fill=WHITE if idx == active else MUTED)
        im = add_glow_scan(im, 34 + int(i / (FRAMES - 1) * 830), 17, 290, TEAL, 2)
        frames.append(im)
    save_gif(frames, "animated-core-technologies.gif")


def make_stats(profile: dict[str, Any]) -> None:
    metrics = [
        ("PUBLIC REPOS", profile.get("public_repos", 0)),
        ("FOLLOWERS", profile.get("followers", 0)),
        ("STARS", profile.get("stars", 0)),
        ("FORKS", profile.get("forks", 0)),
    ]
    maxv = max([v for _, v in metrics] + [1])
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 205)
        d = ImageDraw.Draw(im)
        d.text((28, 18), "// GITHUB STATISTICS  |  LIVE PROFILE API", font=F_H3, fill=CYAN)
        for idx, (label, value) in enumerate(metrics):
            x = 63 + idx * 215
            progress = min(1, (i / 9))
            shown = round(value * progress)
            bar_h = 78 * (shown / maxv if maxv else 0)
            d.rounded_rectangle((x, 57, x + 130, 148), radius=9, fill=PANEL, outline=BORDER, width=1)
            d.rounded_rectangle((x + 18, 137 - bar_h, x + 112, 137), radius=5, fill=CYAN if idx % 2 == 0 else TEAL)
            d.text((x + 18, 66), f"{shown:,}", font=F_H2, fill=WHITE)
            d.text((x + 18, 158), label, font=F_SMALL, fill=MUTED)
        d.text((28, 185), "Refreshed by GitHub Actions  ·  Values represent public profile data", font=F_TINY, fill=MUTED)
        im = add_glow_scan(im, 38 + int(i / (FRAMES - 1) * 820), 45, 174, TEAL, 2)
        frames.append(im)
    save_gif(frames, "animated-github-stats.gif")


def make_languages(profile: dict[str, Any]) -> None:
    languages = profile.get("languages") or []
    if not languages:
        languages = [("No public language data", 100.0)]
    languages = languages[:7]
    frames = []
    maxv = max([v for _, v in languages] + [1])
    for i in range(FRAMES):
        im = base_image(900, 250)
        d = ImageDraw.Draw(im)
        d.text((28, 18), "// PROGRAMMING LANGUAGES  |  REPOSITORY CODE VOLUME", font=F_H3, fill=CYAN)
        for idx, (name, value) in enumerate(languages):
            y = 58 + idx * 25
            d.text((31, y), name[:20], font=F_SMALL, fill=WHITE)
            x0, x1 = 245, 785
            d.rounded_rectangle((x0, y + 1, x1, y + 15), radius=6, fill=(20, 48, 65))
            wave = 0.94 + 0.06 * math.sin((i / FRAMES * math.tau) + idx * 0.75)
            grow = min(1, (i + 1) / 9)
            width = max(3, int((x1 - x0) * (value / maxv) * wave * grow))
            color = CYAN if idx % 2 == 0 else TEAL
            d.rounded_rectangle((x0, y + 1, x0 + width, y + 15), radius=6, fill=color)
            d.text((810, y), f"{value:.1f}%", font=F_SMALL, fill=PALE)
        d.text((30, 226), "Bars animate from zero to the latest language distribution", font=F_TINY, fill=MUTED)
        im = add_glow_scan(im, 235 + int(i / (FRAMES - 1) * 560), 48, 224, TEAL, 2)
        frames.append(im)
    save_gif(frames, "animated-languages.gif")


def make_contributions(profile: dict[str, Any]) -> None:
    calendar = profile.get("contributions")
    weeks = calendar.get("weeks", []) if calendar else []
    days = [day for week in weeks for day in week.get("contributionDays", [])]
    frames = []
    level_fill = {"NONE": (19, 43, 58), "FIRST_QUARTILE": (24, 90, 103), "SECOND_QUARTILE": (25, 133, 145), "THIRD_QUARTILE": (37, 178, 181), "FOURTH_QUARTILE": (76, 226, 196)}
    for i in range(FRAMES):
        im = base_image(900, 190)
        d = ImageDraw.Draw(im)
        d.text((28, 17), "// GITHUB CONTRIBUTION CALENDAR", font=F_H3, fill=CYAN)
        if days:
            # Render up to the latest 52 weeks of verified GraphQL data.
            for index, day in enumerate(days[-364:]):
                col, row = divmod(index, 7)
                x, y = 30 + col * 15, 53 + row * 15
                color = level_fill.get(day.get("contributionLevel", "NONE"), level_fill["NONE"])
                d.rounded_rectangle((x, y, x + 10, y + 10), radius=2, fill=color)
            total = int(calendar.get("totalContributions", 0))
            d.text((30, 169), f"{total:,} contributions in the last year  ·  Verified GitHub GraphQL data", font=F_SMALL, fill=PALE)
        else:
            for col in range(52):
                for row in range(7):
                    x, y = 30 + col * 15, 53 + row * 15
                    d.rounded_rectangle((x, y, x + 10, y + 10), radius=2, fill=level_fill["NONE"])
            d.text((30, 169), "Contribution counts require PROFILE_TOKEN (GraphQL). Calendar scan animation is active.", font=F_SMALL, fill=MUTED)
        scan_x = 28 + int(i / (FRAMES - 1) * 820)
        im = add_glow_scan(im, scan_x, 46, 165, TEAL, 3)
        frames.append(im)
    save_gif(frames, "animated-contributions.gif")


def make_quote() -> None:
    quotes = [
        "Behind every good map is data, analysis and curiosity.",
        "Coordinates tell you where. Analysis helps explain why.",
        "SQL joins tables. Spatial joins connect the world.",
        "First clean the data. Then trust the insights.",
        "A good map tells a story. A good analysis explains it.",
        "Measure twice, reproject once.",
        "Keep calm and check your CRS.",
    ]
    today_index = datetime.now(timezone.utc).date().toordinal() % len(quotes)
    quote = quotes[today_index]
    frames = []
    for i in range(28):
        im = base_image(900, 135)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((22, 18, 878, 116), radius=14, fill=PANEL, outline=BORDER, width=2)
        d.text((42, 32), "// DAILY GIS & DEVELOPER THOUGHT", font=F_H3, fill=CYAN)
        shown = type_text(quote, min(i, 17), 18)
        d.text((43, 67), f'"{shown}"', font=F_H2, fill=WHITE)
        d.text((43, 96), "DATA  ·  SPATIAL THINKING  ·  CURIOSITY", font=F_TINY, fill=TEAL)
        if i >= 18:
            x = 35 + int((i - 18) / 9 * 825)
            im = add_glow_scan(im, x, 25, 108, TEAL, 2)
        frames.append(im)
    save_gif(frames, "animated-quote.gif")


def make_projects_heading() -> None:
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 74)
        d = ImageDraw.Draw(im)
        d.text((30, 24), "// FEATURED PROJECTS", font=F_H2, fill=WHITE)
        d.text((305, 28), "GIS  ·  DATA ENGINEERING  ·  BUSINESS INTELLIGENCE", font=F_SMALL, fill=TEAL)
        im = add_glow_scan(im, 25 + int(i / (FRAMES - 1) * 850), 5, 68, CYAN, 2)
        frames.append(im)
    save_gif(frames, "animated-projects-heading.gif")


def make_project_card(filename: str, number: str, title: str, description: str, stack: str) -> None:
    frames = []
    for i in range(FRAMES):
        im = base_image(435, 126)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((10, 10, 425, 116), radius=13, fill=PANEL, outline=BORDER, width=1)
        d.rounded_rectangle((11, 11, 17, 115), radius=3, fill=TEAL)
        d.text((30, 23), f"{number}  /  {title}", font=F_H3, fill=WHITE)
        d.text((30, 54), description[:54], font=F_SMALL, fill=MUTED)
        d.text((30, 82), stack[:52], font=F_TINY, fill=PALE)
        x = 20 + int(i / (FRAMES - 1) * 395)
        im = add_glow_scan(im, x, 12, 114, TEAL, 2)
        frames.append(im)
    save_gif(frames, filename)


def make_additional_projects() -> None:
    items = [
        ("EMAIL MARKETING ANALYTICS", "Power BI dashboard  ·  User demographics  ·  DAX"),
        ("CHINOOK DATA ANALYSIS", "SQL  ·  Python  ·  Revenue and customer analysis"),
        ("GIS TIDAL ZONES ANALYSIS", "GIS  ·  Geospatial data  ·  Coastal environments"),
        ("PYTHON QR CODE GENERATOR", "Python  ·  QR generation  ·  Configurable exports"),
    ]
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 206)
        d = ImageDraw.Draw(im)
        d.text((28, 16), "// ADDITIONAL PUBLIC PROJECTS", font=F_H3, fill=CYAN)
        for idx, (title, detail) in enumerate(items):
            y = 52 + idx * 36
            active = idx == (i // 6) % 4
            d.rounded_rectangle((28, y, 872, y + 29), radius=7, fill=PANEL_2 if active else PANEL, outline=TEAL if active else BORDER, width=2 if active else 1)
            d.ellipse((42, y + 10, 51, y + 19), fill=TEAL if active else CYAN)
            d.text((64, y + 7), title, font=F_SMALL, fill=WHITE if active else MUTED)
            d.text((360, y + 7), detail, font=F_TINY, fill=PALE if active else MUTED)
        im = add_glow_scan(im, 25 + int(i / (FRAMES - 1) * 850), 42, 198, TEAL, 2)
        frames.append(im)
    save_gif(frames, "animated-additional-projects.gif")


def make_connect_button(filename: str, label: str, sublabel: str) -> None:
    frames = []
    for i in range(FRAMES):
        im = base_image(260, 66)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((7, 7, 253, 59), radius=12, fill=PANEL, outline=TEAL, width=2)
        d.text((25, 16), label, font=F_H3, fill=WHITE)
        d.text((25, 38), sublabel, font=F_TINY, fill=MUTED)
        im = add_glow_scan(im, 10 + int(i / (FRAMES - 1) * 240), 8, 58, CYAN, 2)
        frames.append(im)
    save_gif(frames, filename)


def make_footer() -> None:
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 104)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((22, 14, 878, 90), radius=14, fill=PANEL, outline=BORDER, width=2)
        centered(d, 450, 31, "THANK YOU FOR VISITING MY GITHUB PROFILE", F_H3, WHITE)
        centered(d, 450, 57, "Turning geospatial and business data into meaningful insights.", F_SMALL, PALE)
        im = add_glow_scan(im, 25 + int(i / (FRAMES - 1) * 850), 13, 91, TEAL, 2)
        frames.append(im)
    save_gif(frames, "animated-footer.gif")


def main() -> None:
    print("=" * 64)
    print(f"{USERNAME} | Animated GitHub Profile Asset Generator")
    print("=" * 64)
    profile = fetch_profile_data()
    make_header(profile)
    make_about()
    make_focus()
    make_workflow()
    make_stack()
    make_core_technologies()
    make_stats(profile)
    make_languages(profile)
    make_contributions(profile)
    make_quote()
    make_projects_heading()
    make_project_card("animated-project-hamburg-mobility.gif", "01", "Hamburg Mobility & Urban Data", "Urban mobility and geospatial data platform", "Python · Streamlit · PostgreSQL · PostGIS")
    make_project_card("animated-project-hamburg-green-space.gif", "02", "Hamburg Green Space Analytics", "Urban green space analysis and GIS workflows", "QGIS · GeoPandas · Python · Spatial SQL")
    make_project_card("animated-project-adventureworks.gif", "03", "AdventureWorks Analytics", "Sales performance and profitability analysis", "SQL Server · Python · Power BI · DAX")
    make_project_card("animated-project-telco-churn.gif", "04", "Telco Customer Churn Analytics", "Customer churn, risk factors and revenue impact", "Python · SQL · Pandas · Streamlit")
    make_additional_projects()
    make_connect_button("animated-connect-github.gif", "GITHUB", "github.com/AramMehraban")
    make_connect_button("animated-connect-linkedin.gif", "LINKEDIN", "linkedin.com/in/AramMehraban")
    make_connect_button("animated-connect-email.gif", "EMAIL", "contact@arammehraban.de")
    make_footer()
    print("[SUCCESS] All animated profile assets generated.")


if __name__ == "__main__":
    main()
