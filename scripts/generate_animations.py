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
PROFILE_TOKEN = os.getenv("PROFILE_TOKEN")
TOKEN = PROFILE_TOKEN or os.getenv("GITHUB_TOKEN")
AVATAR_URL = os.getenv("PROFILE_AVATAR_URL", "").strip()

W = 900
FRAMES = 36
TYPE_FRAMES = 21
DURATION_MS = 400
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
    """Quiet dark gradient canvas; the former moving grid is intentionally removed."""
    image = Image.new("RGB", (width, height), BG_TOP)
    draw = ImageDraw.Draw(image)
    # Horizontal gradient bands are fast to render and visually smooth at profile size.
    band = 4
    for y in range(0, height, band):
        t = y / max(1, height - 1)
        color = tuple(round(BG_TOP[j] * (1 - t) + BG_BOTTOM[j] * t) for j in range(3))
        draw.rectangle((0, y, width, min(height, y + band)), fill=color)
    draw.rounded_rectangle((1, 1, width - 2, height - 2), radius=18, outline=BORDER, width=2)
    return image



def text_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont) -> int:
    box = draw.textbbox((0, 0), text, font=font)
    return box[2] - box[0]


def centered(draw: ImageDraw.ImageDraw, center_x: int, y: int, text: str,
             font: ImageFont.ImageFont, fill: tuple[int, int, int]) -> None:
    draw.text((center_x - text_width(draw, text, font) / 2, y), text, font=font, fill=fill)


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
        "stats_available": False,
        "public_repos": 0, "followers": 0, "stars": 0, "forks": 0,
        "languages": [], "avatar": None, "contributions": None,
        "commits": None, "pull_requests": None,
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
        data["stats_available"] = True
    except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
        print(f"[WARN] GitHub REST data unavailable: {exc}")

    if PROFILE_TOKEN:
        query = """query($login:String!){user(login:$login){contributionsCollection{totalCommitContributions totalPullRequestContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
        try:
            r = SESSION.post("https://api.github.com/graphql", json={"query": query, "variables": {"login": USERNAME}}, timeout=TIMEOUT)
            r.raise_for_status()
            body = r.json()
            collection = body.get("data", {}).get("user", {}).get("contributionsCollection", {})
            data["contributions"] = collection.get("contributionCalendar")
            if "totalCommitContributions" in collection:
                data["commits"] = int(collection.get("totalCommitContributions", 0))
            if "totalPullRequestContributions" in collection:
                data["pull_requests"] = int(collection.get("totalPullRequestContributions", 0))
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
    """Place the portrait inside a card, crop it to a circle and dissolve pixels below it."""
    size = 142
    pulse = 2 + int((math.sin(frame / FRAMES * math.tau) + 1) * 2)
    draw.rounded_rectangle((x - 13, y - 16, x + size + 13, y + size + 78), radius=20,
                           fill=PANEL, outline=BORDER, width=2)
    cx, cy = x + size // 2, y + size // 2
    draw.ellipse((cx - size // 2 - pulse, cy - size // 2 - pulse,
                  cx + size // 2 + pulse, cy + size // 2 + pulse),
                 outline=(24, 126, 151), width=2)
    draw.ellipse((cx - size // 2 - 3, cy - size // 2 - 3,
                  cx + size // 2 + 3, cy + size // 2 + 3), outline=CYAN, width=2)
    if image is not None:
        portrait = ImageOps.fit(image, (size, size), method=Image.Resampling.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
        draw._image.paste(portrait, (x, y), mask)
    else:
        draw.ellipse((x, y, x + size, y + size), fill=PANEL_2, outline=TEAL, width=2)
        centered(draw, cx, y + 42, "AM", F_TITLE, WHITE)
        centered(draw, cx, y + 88, "GIS / DATA", F_SMALL, PALE)

    # Small, softly fading digital pixels fall below the circular portrait.
    for n in range(22):
        seed = (n * 37 + 11) % 139
        drift = (frame * (1 + n % 3) + n * 9) % 68
        px = x + seed
        py = y + size + (drift % 68)
        if py < y + size + 73:
            color = (int(15 + (n % 3) * 5), int(93 + (n % 4) * 18), int(111 + (n % 5) * 17))
            draw.rectangle((px, py, px + 3 + n % 3, py + 3 + n % 2), fill=color)


def make_header(profile: dict[str, Any]) -> None:
    avatar = load_avatar(profile)
    frames = []
    title = "GIS & GEOSPATIAL DATA ANALYTICS"
    subtitle = "GIS  ·  DATA ENGINEERING  ·  PYTHON  ·  SQL  ·  POWER BI"
    pitch = "Spatial intelligence and business data, transformed into clear insights."
    for i in range(FRAMES):
        im = base_image(900, 280)
        d = ImageDraw.Draw(im)
        draw_avatar(d, avatar, 37, 61, i)
        d.text((230, 42), "ARAM MEHRABAN", font=load_font(37, True), fill=WHITE)
        d.text((232, 93), "GEOINFORMATION  /  DATA INTELLIGENCE", font=F_H3, fill=TEAL)
        # Type once, then leave the full message readable for the rest of the loop.
        shown = type_text(title, min(i + 6, 17), 18)
        title_color = PALE if i >= 12 else (125 + min(i + 6, 17) * 7, 205 + min(i + 6, 17) * 2, 214 + min(i + 6, 17) * 2)
        d.rounded_rectangle((228, 121, 865, 166), radius=10, fill=PANEL_2, outline=(35, 126, 151), width=1)
        d.text((246, 132), shown, font=load_font(21, True), fill=title_color)
        if i >= 12:
            d.text((246 + text_width(d, title, load_font(21, True)), 132), "▌", font=F_H3, fill=CYAN)
        d.text((232, 181), subtitle, font=load_font(14, True), fill=PALE)
        d.text((232, 207), pitch, font=F_BODY, fill=MUTED)
        # Strong but restrained, slowly pulsing contact labels. Real links sit below the image in README.
        label_color = WHITE if (i // 5) % 2 == 0 else PALE
        d.rounded_rectangle((228, 233, 865, 263), radius=8, fill=(9, 29, 45), outline=BORDER, width=1)
        centered(d, 546, 240, "GITHUB   ·   LINKEDIN   ·   EMAIL", load_font(15, True), label_color)
        frames.append(im)
    save_gif(frames, "animated-header.gif")


def make_about() -> None:
    paragraphs = [
        "I am a GIS and Geospatial Data professional with an engineering background, specializing in geospatial data processing, spatial analysis, spatial databases and Python programming.",
        "My work combines QGIS, ArcGIS Pro, Python, SQL, PostgreSQL/PostGIS and Business Intelligence to turn complex spatial and business datasets into meaningful insights.",
        "I am interested in reproducible analytical workflows, data automation, spatial data platforms and clear, interactive visualizations.",
    ]
    full = "  ".join(paragraphs)
    total_type = 21
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 265)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((22, 17, 878, 247), radius=16, fill=PANEL, outline=BORDER, width=2)
        # Header is part of the textbox; low-contrast digital fade ends in a stable bright state.
        blend = 0.35 + 0.65 * min(1.0, i / max(1, total_type - 1))
        hdr = tuple(int(DIM[j] * (1 - blend) + CYAN[j] * blend) for j in range(3))
        d.text((43, 34), "// ABOUT ME  |  PROFILE INITIALIZATION", font=F_H3, fill=hdr)
        typed = type_text(full, min(i + 1, total_type - 1), total_type)
        cursor = 0
        y = 76
        for paragraph in paragraphs:
            part = typed[cursor:cursor + len(paragraph)]
            cursor += len(paragraph) + 2
            for line in wrap_to_lines(part, 100):
                d.text((44, y), line, font=load_font(14), fill=WHITE)
                y += 22
            y += 8
        if i < total_type - 1:
            d.text((44, min(226, y + 1)), "▌", font=load_font(14), fill=TEAL)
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
        im = base_image(900, 180)
        d = ImageDraw.Draw(im)
        active = (i // 12) % len(items)
        for idx, (title, tools, desc) in enumerate(items):
            x, y = 28 + idx * 290, 28
            selected = idx == active
            pulse = 0.5 + 0.5 * math.sin((i % 12) / 11 * math.pi)
            if selected:
                fill = (int(17 + 10 * pulse), int(62 + 20 * pulse), int(77 + 25 * pulse))
                outline = TEAL
            else:
                fill, outline = PANEL, BORDER
            d.rounded_rectangle((x, y, x + 270, 151), radius=13, fill=fill, outline=outline,
                                width=2 if selected else 1)
            d.text((x + 16, y + 18), f"0{idx + 1}  /  {title}", font=F_H3,
                   fill=WHITE if selected else MUTED)
            d.text((x + 16, y + 57), tools, font=F_SMALL,
                   fill=PALE if selected else DIM)
            d.text((x + 16, y + 91), desc, font=F_TINY,
                   fill=WHITE if selected else MUTED)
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
        im = base_image(900, 164)
        d = ImageDraw.Draw(im)
        active = (i // 9) % len(cards)
        for idx, (title, detail) in enumerate(cards):
            x = 22 + idx * 220
            selected = idx == active
            d.rounded_rectangle((x, 30, x + 200, 132), radius=12,
                                fill=PANEL_2 if selected else PANEL,
                                outline=TEAL if selected else BORDER,
                                width=2 if selected else 1)
            d.text((x + 14, 45), f"0{idx + 1}", font=F_H3, fill=TEAL if selected else DIM)
            d.text((x + 48, 47), title, font=F_H3,
                   fill=WHITE if selected else MUTED)
            d.text((x + 14, 87), detail, font=F_TINY,
                   fill=PALE if selected else DIM)
        frames.append(im)
    save_gif(frames, "animated-workflow.gif")


def make_stack() -> None:
    tools = ["Python", "SQL", "QGIS", "ArcGIS Pro", "ArcGIS Online", "GeoPandas", "Shapely", "Rasterio", "ArcPy", "Pandas", "NumPy", "PostgreSQL", "PostGIS", "Power BI", "Power Query", "DAX", "Excel", "Tableau", "Streamlit", "GitHub Actions"]
    frames = []
    # Each chip lights in sequence; earlier selections remain illuminated until the cycle restarts.
    total_frames = 72
    for i in range(total_frames):
        im = base_image(900, 230)
        d = ImageDraw.Draw(im)
        selected_count = min(len(tools), (i // 3) + 1)
        for n, tool in enumerate(tools):
            row, col = divmod(n, 5)
            x, y = 28 + col * 171, 27 + row * 47
            selected = n < selected_count
            d.rounded_rectangle((x, y, x + 157, y + 33), radius=8,
                                fill=PANEL_2 if selected else PANEL,
                                outline=TEAL if selected else BORDER,
                                width=2 if selected else 1)
            dot = TEAL if selected else DIM
            d.ellipse((x + 11, y + 12, x + 20, y + 21), fill=dot)
            d.text((x + 29, y + 8), tool, font=F_SMALL,
                   fill=WHITE if selected else MUTED)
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
        im = base_image(900, 276)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((24, 14, 876, 260), radius=14, fill=PANEL, outline=BORDER, width=1)
        active = (i // 5) % len(rows)
        for idx, (area, technology) in enumerate(rows):
            y = 34 + idx * 31
            if idx == active:
                # Text itself grows and brightens; no moving selection box or scan line.
                d.text((46, y - 1), area, font=load_font(16, True), fill=PALE)
                d.text((292, y - 1), technology, font=load_font(16, True), fill=WHITE)
            else:
                d.text((49, y + 2), area, font=F_SMALL, fill=MUTED)
                d.text((292, y + 2), technology, font=F_SMALL, fill=PALE)
        frames.append(im)
    save_gif(frames, "animated-core-technologies.gif")


def make_stats(profile: dict[str, Any]) -> None:
    if not profile.get("stats_available", False):
        im = base_image(900, 222)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((22, 15, 878, 207), radius=14, fill=PANEL, outline=BORDER, width=1)
        d.text((42, 29), "GITHUB PROFILE METRICS", font=F_H3, fill=CYAN)
        centered(d, 450, 94, "Live GitHub API data is currently unavailable.", F_H3, PALE)
        centered(d, 450, 126, "The scheduled GitHub Actions workflow will refresh this panel when access succeeds.", F_SMALL, MUTED)
        save_gif([im] * FRAMES, "animated-github-stats.gif")
        return

    metrics = [
        ("PUBLIC REPOS", int(profile.get("public_repos", 0))),
        ("FOLLOWERS", int(profile.get("followers", 0))),
        ("STARS", int(profile.get("stars", 0))),
        ("FORKS", int(profile.get("forks", 0))),
    ]
    if profile.get("commits") is not None:
        metrics.append(("COMMITS", int(profile["commits"])))
    if profile.get("pull_requests") is not None:
        metrics.append(("PULL REQUESTS", int(profile["pull_requests"])))

    max_log = max([math.log1p(value) for _, value in metrics] + [1.0])
    span = 756 / max(1, len(metrics) - 1)
    points = []
    for idx, (label, value) in enumerate(metrics):
        x = int(72 + idx * span)
        y = int(122 - (math.log1p(value) / max_log) * 55) if value else 122
        points.append((x, y, label, value))

    step = max(1, (FRAMES - 10) // max(1, len(points) - 1))
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 222)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((22, 15, 878, 207), radius=14, fill=PANEL, outline=BORDER, width=1)
        d.text((42, 29), "GITHUB PROFILE METRICS", font=F_H3, fill=CYAN)
        d.line((54, 125, 846, 125), fill=(31, 59, 75), width=1)
        revealed = min(len(points) - 1, i // step)
        for idx in range(revealed):
            x1, y1 = points[idx][0], points[idx][1]
            x2, y2 = points[idx + 1][0], points[idx + 1][1]
            d.line((x1, y1, x2, y2), fill=CYAN if idx % 2 == 0 else TEAL, width=3)
        for idx, (x, y, label, value) in enumerate(points):
            shown = idx <= revealed
            color = PALE if shown else DIM
            d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=TEAL if shown else BORDER,
                      outline=WHITE if shown else DIM, width=1)
            number = f"{value:,}"
            d.text((x - text_width(d, number, load_font(16, True)) / 2, 145),
                   number, font=load_font(16, True), fill=WHITE if shown else MUTED)
            label_font = load_font(9 if len(points) > 4 else 10, True)
            d.text((x - text_width(d, label, label_font) / 2, 175), label,
                   font=label_font, fill=color)
        frames.append(im)
    save_gif(frames, "animated-github-stats.gif")
def make_languages(profile: dict[str, Any]) -> None:
    languages = profile.get("languages") or []
    palette = [CYAN, TEAL, (118, 225, 203), (93, 179, 218), (153, 202, 242), (106, 209, 184), (175, 226, 218)]
    maxv = max([v for _, v in languages] + [1])
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 250)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((22, 14, 878, 235), radius=14, fill=PANEL, outline=BORDER, width=1)
        d.text((42, 28), "PROGRAMMING LANGUAGES  /  PUBLIC REPOSITORY CODE VOLUME", font=F_H3, fill=CYAN)
        growth = min(1.0, (i + 1) / 10.0)
        if not languages:
            centered(d, 450, 114, "Public language data is currently unavailable.", F_H3, PALE)
            centered(d, 450, 144, "The chart will refresh when GitHub API access succeeds.", F_SMALL, MUTED)
        for idx, (name, value) in enumerate(languages):
            y = 65 + idx * 22
            color = palette[idx % len(palette)]
            d.ellipse((43, y + 2, 54, y + 13), fill=color)
            d.text((67, y), name[:22], font=F_SMALL, fill=WHITE)
            x0, x1 = 270, 785
            d.rounded_rectangle((x0, y + 1, x1, y + 14), radius=6, fill=(20, 48, 65))
            width = max(3, int((x1 - x0) * (value / maxv) * growth))
            d.rounded_rectangle((x0, y + 1, x0 + width, y + 14), radius=6, fill=color)
            d.text((810, y), f"{value:.1f}%", font=F_SMALL, fill=PALE)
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
        d.rounded_rectangle((22, 13, 878, 177), radius=14, fill=PANEL, outline=BORDER, width=1)
        d.text((42, 26), "GITHUB CONTRIBUTION CALENDAR", font=F_H3, fill=CYAN)
        source_days = days[-364:] if days else []
        for index in range(364):
            col, row = divmod(index, 7)
            x, y = 40 + col * 15, 55 + row * 14
            day = source_days[index] if index < len(source_days) else None
            base = level_fill.get(day.get("contributionLevel", "NONE"), level_fill["NONE"]) if day else level_fill["NONE"]
            # A small runner travels through the cells like a restrained pixel game.
            runner = (i * 1) % 364
            distance = (index - runner) % 364
            if distance == 0:
                d.rounded_rectangle((x - 2, y - 2, x + 12, y + 12), radius=3,
                                    fill=(30, 112, 132), outline=WHITE, width=1)
            elif distance in (1, 2):
                base = tuple(min(255, int(c * (1.2 if distance == 1 else 1.08))) for c in base)
            d.rounded_rectangle((x, y, x + 9, y + 9), radius=2, fill=base)
        if days:
            total = int(calendar.get("totalContributions", 0))
            d.text((40, 160), f"{total:,} contributions in the last year  ·  Verified GitHub GraphQL data",
                   font=load_font(12, True), fill=PALE)
        else:
            d.text((40, 160), "Contribution counts unavailable — configure PROFILE_TOKEN for verified GraphQL data.",
                   font=load_font(11, True), fill=MUTED)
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
    quote = quotes[datetime.now(timezone.utc).date().toordinal() % len(quotes)]
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 140)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((22, 14, 878, 122), radius=14, fill=PANEL, outline=BORDER, width=1)
        d.text((42, 27), "DAILY GIS & DEVELOPER THOUGHT", font=F_H3, fill=CYAN)
        shown = type_text(quote, min(i + 5, 19), 20)
        text_color = (TEAL if (i // 4) % 2 == 0 else PALE) if i < 20 else WHITE
        d.text((43, 66), f"{shown}", font=F_H2, fill=text_color)
        d.text((43, 101), "DATA  ·  SPATIAL THINKING  ·  CURIOSITY", font=F_TINY, fill=TEAL)
        frames.append(im)
    save_gif(frames, "animated-quote.gif")


def make_projects_heading() -> None:
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 82)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((18, 12, 882, 70), radius=12, fill=PANEL, outline=BORDER, width=1)
        d.text((35, 20), "FEATURED PROJECTS", font=F_H2, fill=WHITE)
        # Highlight the professional domains in a slow, restrained digital pulse.
        colors = [CYAN, TEAL, PALE, (121, 199, 222)]
        labels = ["GIS", "SPATIAL DATA", "DATA ENGINEERING", "BUSINESS INTELLIGENCE"]
        x = 282
        for idx, label in enumerate(labels):
            color = colors[idx] if ((i // 6) % len(labels)) == idx else MUTED
            d.text((x, 27), label, font=load_font(11, True), fill=color)
            x += text_width(d, label, load_font(11, True)) + 15
        frames.append(im)
    save_gif(frames, "animated-projects-heading.gif")


def make_project_card(filename: str, number: str, title: str, description: str, stack: str) -> None:
    frames = []
    for i in range(FRAMES):
        im = base_image(435, 126)
        d = ImageDraw.Draw(im)
        pulse = 0.5 + 0.5 * math.sin((i / FRAMES) * math.tau)
        border = tuple(int(BORDER[j] * (1 - pulse * 0.55) + TEAL[j] * (pulse * 0.55)) for j in range(3))
        d.rounded_rectangle((10, 10, 425, 116), radius=13, fill=PANEL, outline=border, width=2)
        d.rounded_rectangle((11, 11, 17, 115), radius=3, fill=TEAL)
        d.text((30, 23), f"{number}  /  {title}", font=F_H3, fill=WHITE)
        d.text((30, 54), description[:56], font=F_SMALL, fill=MUTED)
        d.text((30, 82), stack[:52], font=F_TINY, fill=PALE)
        frames.append(im)
    save_gif(frames, filename)


def make_additional_projects() -> None:
    """A compact heading panel; project names stay as readable, clickable README text."""
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 92)
        d = ImageDraw.Draw(im)
        pulse = 0.18 + 0.12 * (0.5 + 0.5 * math.sin(i / FRAMES * math.tau))
        border = tuple(int(BORDER[j] * (1 - pulse) + TEAL[j] * pulse) for j in range(3))
        d.rounded_rectangle((18, 10, 882, 82), radius=13, fill=PANEL, outline=border, width=2)
        d.text((38, 21), "ADDITIONAL PUBLIC PROJECTS", font=load_font(20, True), fill=WHITE)
        d.text((40, 55), "POWER BI  ·  SQL  ·  PYTHON  ·  DATA ANALYSIS", font=load_font(11, True), fill=TEAL)
        frames.append(im)
    save_gif(frames, "animated-additional-projects.gif")


def make_connect_button(filename: str, label: str, sublabel: str) -> None:
    frames = []
    for i in range(FRAMES):
        im = base_image(280, 76)
        d = ImageDraw.Draw(im)
        pulse = 0.5 + 0.5 * math.sin(i / FRAMES * math.tau)
        outline = tuple(int(BORDER[j] * (1 - pulse * 0.5) + TEAL[j] * pulse * 0.5) for j in range(3))
        d.rounded_rectangle((7, 7, 273, 69), radius=12, fill=PANEL, outline=outline, width=2)
        d.text((24, 15), label, font=load_font(17, True), fill=WHITE)
        d.text((24, 43), sublabel, font=load_font(11, True), fill=PALE)
        frames.append(im)
    save_gif(frames, filename)


def make_certifications() -> None:
    credentials = [
        ("Python Institute — PCEP", "Certified Entry-Level Python Programmer"),
        ("Python Institute — PCAP", "Certified Associate Python Programmer"),
        ("GIS Akademie Hamburg", "GIS & Geospatial Specialist"),
        ("BBQ Online-Akademie", "Python Full-Stack Developer & Data Analyst"),
    ]
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 230)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((22, 13, 878, 217), radius=14, fill=PANEL, outline=BORDER, width=1)
        d.text((43, 26), "CERTIFICATIONS  /  PROFESSIONAL DEVELOPMENT", font=F_H3, fill=CYAN)
        active = (i // 9) % len(credentials)
        for idx, (name, desc) in enumerate(credentials):
            y = 57 + idx * 38
            if idx == active:
                d.text((45, y), name, font=load_font(17, True), fill=WHITE)
                d.text((45, y + 20), desc, font=load_font(13, True), fill=PALE)
            else:
                d.text((45, y + 2), name, font=load_font(13, True), fill=MUTED)
                d.text((45, y + 21), desc, font=F_SMALL, fill=DIM)
        frames.append(im)
    save_gif(frames, "animated-certifications.gif")


def make_connect_heading() -> None:
    frames = []
    for i in range(FRAMES):
        im = base_image(900, 80)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((18, 11, 882, 69), radius=12, fill=PANEL, outline=BORDER, width=1)
        centered(d, 450, 21, "CONNECT  /  PROFESSIONAL CONTACT", load_font(22, True), WHITE)
        centered(d, 450, 49, "GITHUB  ·  LINKEDIN  ·  EMAIL", load_font(12, True), TEAL if (i // 5) % 2 == 0 else PALE)
        frames.append(im)
    save_gif(frames, "animated-connect-heading.gif")


def make_footer() -> None:
    frames = []
    phrase = "THANK YOU FOR VISITING MY GITHUB PROFILE"
    for i in range(FRAMES):
        im = base_image(900, 112)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((22, 12, 878, 100), radius=14, fill=PANEL, outline=BORDER, width=1)
        shown = type_text(phrase, min(i + 5, 18), 19)
        color = WHITE if i >= 19 else PALE
        centered(d, 450, 40, shown, load_font(22, True), color)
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
    make_project_card("animated-project-hamburg-mobility.gif", "01", "Hamburg Mobility & Urban Data", "Geospatial mobility and urban data platform", "Python · GeoPandas · PostGIS · Streamlit")
    make_project_card("animated-project-gis-tidal-zones.gif", "02", "GIS Tidal Zones Analysis", "Coastal and tidal-zone spatial analysis", "QGIS · Spatial Analysis · Geodata")
    make_project_card("animated-project-adventureworks.gif", "03", "AdventureWorks Analytics", "Sales performance and profitability analysis", "SQL · Python · Power BI · DAX")
    make_project_card("animated-project-telco-churn.gif", "04", "Telco Customer Churn Analytics", "Customer behaviour, churn factors and insights", "SQL Server · Python · Power BI · DAX")
    make_additional_projects()
    make_certifications()
    make_connect_heading()
    make_connect_button("animated-connect-github.gif", "GITHUB", "github.com/AramMehraban")
    make_connect_button("animated-connect-linkedin.gif", "LINKEDIN", "linkedin.com/in/AramMehraban")
    make_connect_button("animated-connect-email.gif", "EMAIL", "contact@arammehraban.de")
    make_footer()
    print("[SUCCESS] All animated profile assets generated.")


if __name__ == "__main__":
    main()
