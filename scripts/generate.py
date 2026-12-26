# ============================================================
# AramMehraban | Dynamic GitHub Profile Generator
# GIS • Geospatial Analytics • Data Analytics • Python • SQL • BI Reporting • Power BI
#
# File location:
# AramMehraban/AramMehraban/generate.py
#
# Output:
# assets/*.svg
#
# Requirements:
# pip install -r requirements.txt
# ============================================================

from __future__ import annotations

import html
import math
import os
import sys
import textwrap
import xml.etree.ElementTree as ET

from datetime import date, datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

import requests
from PIL import Image, ImageFilter


# ============================================================
# 1. PROFILE CONFIGURATION
# ============================================================

USERNAME = os.getenv("GITHUB_USERNAME", "AramMehraban").strip()

DISPLAY_NAME = "Aram Mehraban"

TAGLINE = (
    "GIS & Geospatial Analytics  •  "
    "Data Analytics  •  Python  •  SQL  •  Business Intelligence"
)

GITHUB_URL = f"https://github.com/{USERNAME}"

PORTFOLIO_URL = "https://www.arammehraban.de"

# Add the verified LinkedIn URL later.
LINKEDIN_URL = os.getenv("LINKEDIN_URL", "").strip()

EMAIL = os.getenv(
    "PROFILE_EMAIL",
    "contact@arammehraban.de"
).strip()


ROOT_DIR = Path(__file__).resolve().parent.parent

ASSETS_DIR = ROOT_DIR / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

API_BASE = "https://api.github.com"

API_TIMEOUT = 20

# Optional GitHub token:
# PROFILE_TOKEN is preferred for GraphQL contribution access.
# GITHUB_TOKEN can be used as a fallback.
TOKEN = os.getenv("PROFILE_TOKEN") or os.getenv("GITHUB_TOKEN")

HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": f"{USERNAME}-profile-generator",
    "X-GitHub-Api-Version": "2022-11-28",
}

if TOKEN:
    HEADERS["Authorization"] = f"Bearer {TOKEN}"

SESSION = requests.Session()
SESSION.headers.update(HEADERS)


# ============================================================
# 2. PROFILE CONTENT
# ============================================================

# These projects represent the GIS and Data Analytics portfolio.
# Repository links are added separately in README.md.



PROJECTS = [
    (
        "hamburg-mobility",
        "Hamburg Mobility & Urban Data Platform",
        "Python • GeoPandas • PostgreSQL • PostGIS • Streamlit",
        "End-to-end geospatial mobility and urban data platform",
    ),
    (
        "hamburg-green-space",
        "Hamburg Green Space Analytics",
        "QGIS • GeoPandas • Spatial SQL",
        "Urban green space analysis and geospatial workflows",
    ),
    (
        "adventureworks-analytics",
        "AdventureWorks Sales & Profitability",
        "SQL Server • Python • Power BI • DAX • Excel",
        "End-to-end sales and profitability analytics",
    ),
    (
        "telco-customer-churn",
        "Telco Customer Churn Analytics",
        "Python • SQL • Streamlit • Pandas • Plotly",
        "Customer churn analysis, risk factors and revenue impact",
    ),
]




# Skills and technologies used in the profile.

TECH_STACK = [
    # GIS & Geospatial
    "QGIS",
    "ArcGIS Pro",
    "ArcGIS Desktop 10.8",
    "ArcGIS Online",

    # Geospatial Python
    "GeoPandas",
    "Shapely",
    "Rasterio",
    "ArcPy",

    # Programming & Data
    "Python",
    "SQL",
    "Pandas",
    "NumPy",

    # Databases
    "PostgreSQL",
    "PostGIS",
    "Spatial SQL",

    # Business Intelligence
    "Power BI",
    "Power Query",
    "DAX",
    "Excel",
    "Tableau",

    # Development
    "Streamlit",
    "Git",
    "GitHub Actions",
    "VS Code",
    "Linux",
]


# Certifications and completed training.
CERTIFICATIONS = [
    (
        "Python Institute — PCEP",
        "Certified Entry-Level Python Programmer",
    ),
    (
        "Python Institute — PCAP",
        "Certified Associate Python Programmer",
    ),
    (
        "GIS Akademie Hamburg",
        "GIS & Geospatial Specialist",
    ),
    (
        "BBQ Online-Akademie",
        "Python Full-Stack Developer & Data Analyst",
    ),
]


# Original short quotes related to GIS, data and programming.
# One quote is selected per day.
DEV_QUOTES = [
    (
        "Behind every good map is data, analysis and curiosity.",
        "Geospatial Mindset",
    ),
    (
        "Coordinates tell you where. Analysis helps explain why.",
        "GIS & Data Analytics",
    ),
    (
        "SQL joins tables. Spatial joins connect the world.",
        "Database Humor",
    ),
    (
        "I don't get lost. I just need a better coordinate system.",
        "GIS Humor",
    ),
    (
        "First clean the data. Then trust the insights.",
        "Data Analyst Mindset",
    ),
    (
        "A good map tells a story. A good analysis explains it.",
        "Geospatial Intelligence",
    ),
    (
        "SELECT insight FROM data WHERE quality = 'validated';",
        "SQL Philosophy",
    ),
    (
        "Measure twice, reproject once.",
        "GIS Developer Wisdom",
    ),
    (
        "Turning raw data into insights, one query at a time.",
        "Data-Driven Thinking",
    ),
    (
        "Not every pattern is visible. Sometimes you need a spatial query.",
        "Spatial Analytics",
    ),
    (
        "From coordinates to conclusions — that's the power of GIS.",
        "Geospatial Analytics",
    ),
    (
        "Keep calm and check your CRS.",
        "QGIS Survival Guide",
    ),
]


# ============================================================
# 3. COLOR THEMES
# ============================================================

THEMES = {
    "dark": {
        "suffix": "",
        "bg": "#0b1220",
        "card_bg": "#111c2c",
        "badge_bg": "#102c3b",
        "avatar_bg": "#101d2d",
        "border": "#263b50",
        "text_main": "#e6edf3",
        "text_muted": "#91a4b7",
        "grid_empty": "#17283a",

        "palette": [
            "#123b50",
            "#087e8b",
            "#22b8cf",
            "#45d6c5",
            "#8be9d0",
        ],

        "accent_primary": "#22b8cf",
        "accent_secondary": "#45d6c5",
        "accent_tertiary": "#8be9d0",

        "avatar_ramp": [
            (8, 24, 39),
            (10, 73, 92),
            (15, 126, 139),
            (34, 184, 207),
            (69, 214, 197),
            (175, 245, 220),
        ],
    },

    "light": {
        "suffix": "-light",
        "bg": "#ffffff",
        "card_bg": "#f6f8fa",
        "badge_bg": "#e8f7fa",
        "avatar_bg": "#eef7fa",
        "border": "#d0dce5",
        "text_main": "#17212b",
        "text_muted": "#596b7b",
        "grid_empty": "#e8eef3",

        "palette": [
            "#d0edf2",
            "#8bd4df",
            "#299bad",
            "#087e8b",
            "#126477",
        ],

        "accent_primary": "#087e8b",
        "accent_secondary": "#299bad",
        "accent_tertiary": "#126477",

        "avatar_ramp": [
            (17, 39, 55),
            (16, 86, 105),
            (21, 132, 148),
            (41, 155, 173),
            (94, 197, 194),
            (211, 245, 229),
        ],
    },
}


# ============================================================
# 4. GENERAL HELPERS
# ============================================================

def esc(value: Any) -> str:
    """Escape text before inserting it into SVG/XML."""
    return html.escape(str(value), quote=True)


def save_svg(filename: str, content: str) -> None:
    """
    Validate the SVG as XML and save it into assets/.

    Invalid SVG files are not silently written.
    """

    cleaned = "\n".join(
    line.rstrip() for line in content.strip().splitlines()
    )

    try:
        ET.fromstring(cleaned)
    except ET.ParseError as exc:
        raise ValueError(
            f"Invalid SVG generated: {filename}: {exc}"
        ) from exc

    output_path = ASSETS_DIR / filename

    output_path.write_text(
        cleaned + "\n",
        encoding="utf-8",
    )

    print(f"[OK] Generated: {output_path.relative_to(ROOT_DIR)}")


def api_get_json(
    url: str,
    params: dict[str, Any] | None = None,
) -> Any:
    """Send a GET request to GitHub API and return JSON."""

    response = SESSION.get(
        url,
        params=params,
        timeout=API_TIMEOUT,
    )

    response.raise_for_status()

    return response.json()


# ============================================================
# 5. GITHUB REST API STATISTICS
# ============================================================

def build_language_percentages(
    language_values: dict[str, int],
    max_languages: int = 5,
) -> list[tuple[str, int]]:
    """
    Convert language byte counts into percentages.

    Keeps the five leading languages and groups the rest
    into Other. Uses a largest-remainder calculation so
    the final percentages add up to exactly 100.
    """

    ranked = sorted(
        [
            (name, value)
            for name, value in language_values.items()
            if value > 0
        ],
        key=lambda item: item[1],
        reverse=True,
    )

    if not ranked:
        return []

    if len(ranked) > max_languages:
        main_languages = ranked[:max_languages]
        other_value = sum(
            value for _, value in ranked[max_languages:]
        )

        ranked = main_languages + [("Other", other_value)]

    total = sum(value for _, value in ranked)

    if total <= 0:
        return []

    raw_percentages = [
        (name, value / total * 100)
        for name, value in ranked
    ]

    percentages = [
        int(math.floor(value))
        for _, value in raw_percentages
    ]

    remainder = 100 - sum(percentages)

    order = sorted(
        range(len(raw_percentages)),
        key=lambda i: (
            raw_percentages[i][1] - percentages[i]
        ),
        reverse=True,
    )

    for index in order[:remainder]:
        percentages[index] += 1

    result = [
        (raw_percentages[i][0], percentages[i])
        for i in range(len(raw_percentages))
    ]

    return sorted(
        result,
        key=lambda item: item[1],
        reverse=True,
    )


def fetch_github_stats() -> dict[str, Any] | None:
    """
    Fetch public GitHub profile and repository statistics.

    Language byte counts are collected from up to 30
    recently updated, non-fork public repositories.
    """

    print("\n[INFO] Fetching GitHub profile statistics...")

    try:
        user = api_get_json(
            f"{API_BASE}/users/{USERNAME}"
        )

        repos: list[dict[str, Any]] = []

        # Fetch multiple pages rather than assuming
        # that the account has fewer than 100 repositories.
        for page in range(1, 11):
            page_repos = api_get_json(
                f"{API_BASE}/users/{USERNAME}/repos",
                params={
                    "per_page": 100,
                    "page": page,
                    "type": "owner",
                    "sort": "updated",
                    "direction": "desc",
                },
            )

            if not isinstance(page_repos, list):
                raise ValueError(
                    "Unexpected response from GitHub repositories API."
                )

            repos.extend(page_repos)

            if len(page_repos) < 100:
                break

        # Exclude forked repositories from portfolio calculations.
        own_repos = [
            repo for repo in repos
            if not repo.get("fork", False)
        ]

        total_stars = sum(
            int(repo.get("stargazers_count", 0))
            for repo in own_repos
        )

        total_forks = sum(
            int(repo.get("forks_count", 0))
            for repo in own_repos
        )

        # ----------------------------------------------------
        # Language byte counts
        # ----------------------------------------------------

        language_bytes: dict[str, int] = {}

        sample_repos = own_repos[:30]

        print(
            f"[INFO] Checking language statistics for "
            f"{len(sample_repos)} repositories..."
        )

        for repo in sample_repos:
            languages_url = repo.get("languages_url")

            if not languages_url:
                continue

            try:
                language_data = api_get_json(languages_url)

                if not isinstance(language_data, dict):
                    continue

                for language, byte_count in language_data.items():
                    language_bytes[language] = (
                        language_bytes.get(language, 0)
                        + int(byte_count)
                    )

            except requests.RequestException as exc:
                print(
                    f"[WARN] Could not fetch languages for "
                    f"{repo.get('name', 'unknown')}: {exc}"
                )

        if language_bytes:
            languages = build_language_percentages(
                language_bytes
            )

            lang_mode = (
                "CODE VOLUME • UP TO 30 RECENT REPOS"
            )

        else:
            # Fallback: count the primary language of repositories.
            # This is not a byte-count calculation.
            repo_language_counts: dict[str, int] = {}

            for repo in own_repos:
                language = repo.get("language")

                if language:
                    repo_language_counts[language] = (
                        repo_language_counts.get(language, 0) + 1
                    )

            languages = build_language_percentages(
                repo_language_counts
            )

            lang_mode = "BY REPOSITORY COUNT"

        stats = {
            "public_repos": int(user.get("public_repos", 0)),
            "followers": int(user.get("followers", 0)),
            "stars": total_stars,
            "forks": total_forks,
            "languages": languages,
            "lang_mode": lang_mode,
            "avatar_url": user.get("avatar_url"),
            "bio": user.get("bio") or "",
        }

        print("[OK] GitHub REST statistics received.")

        return stats

    except (
        requests.RequestException,
        ValueError,
        TypeError,
        KeyError,
    ) as exc:

        print(
            f"[ERROR] Could not retrieve GitHub statistics: {exc}"
        )

        return None


# ============================================================
# 6. GITHUB GRAPHQL CONTRIBUTIONS
# ============================================================

CALENDAR_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
"""


def fetch_contributions() -> dict[str, Any] | None:
    """
    Fetch contribution calendar data through GraphQL.

    A token is required for this request.
    If no token is available, the generator will still
    create the rest of the profile.
    """

    if not TOKEN:
        print(
            "[WARN] No GitHub token configured. "
            "Contribution calendar will show as unavailable."
        )

        return None

    print("[INFO] Fetching GitHub contribution calendar...")

    try:
        response = SESSION.post(
            "https://api.github.com/graphql",
            json={
                "query": CALENDAR_QUERY,
                "variables": {
                    "login": USERNAME,
                },
            },
            timeout=API_TIMEOUT,
        )

        response.raise_for_status()

        body = response.json()

        if body.get("errors"):
            raise RuntimeError(body["errors"])

        user = body.get("data", {}).get("user")

        if not user:
            raise RuntimeError(
                "GitHub GraphQL did not return the requested user."
            )

        contributions = user.get("contributionsCollection")

        if not contributions:
            raise RuntimeError(
                "Contribution data is not available."
            )

        print("[OK] Contribution calendar received.")

        return contributions

    except (
        requests.RequestException,
        RuntimeError,
        ValueError,
        TypeError,
        KeyError,
    ) as exc:

        print(
            f"[WARN] GraphQL contribution request failed: {exc}"
        )

        return None


def compute_streaks(
    days: list[dict[str, Any]],
) -> tuple[int, int]:

    if not days:
        return 0, 0

    longest = 0
    run = 0

    for day in days:
        if int(day.get("contributionCount", 0)) > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0

    today_utc = datetime.now(timezone.utc).date()
    last_day = date.fromisoformat(days[-1]["date"])

    if (today_utc - last_day).days > 1:
        return 0, longest

    eligible_days = days

    # اگر امروز Contribution نداشته‌ایم،
    # streak می‌تواند تا روز گذشته ادامه داشته باشد.
    if (
        last_day == today_utc
        and int(days[-1].get("contributionCount", 0)) == 0
    ):
        eligible_days = days[:-1]

    current = 0

    for day in reversed(eligible_days):
        if int(day.get("contributionCount", 0)) <= 0:
            break

        current += 1

    return current, longest


# ============================================================
# 7. GITHUB AVATAR PIXEL ART
# ============================================================

def fetch_avatar_luminance(
    avatar_url: str | None,
    size: int = 40,
) -> list[list[float]] | None:
    """
    Download the GitHub avatar and convert it into
    a grayscale pixel grid.
    """

    if not avatar_url:
        avatar_url = f"https://github.com/{USERNAME}.png?size=400"

    try:
        response = SESSION.get(
            avatar_url,
            timeout=API_TIMEOUT,
        )

        response.raise_for_status()

        image = Image.open(
            BytesIO(response.content)
        ).convert("L")

        image = image.filter(
            ImageFilter.UnsharpMask(
                radius=2,
                percent=140,
                threshold=3,
            )
        )

        image = image.resize(
            (size, size),
            Image.Resampling.LANCZOS,
        )

        grid = []

        for row in range(size):
            values = []

            for column in range(size):
                luminance = (
                    image.getpixel((column, row)) / 255.0
                )

                values.append(luminance ** 1.35)

            grid.append(values)

        return grid

    except Exception as exc:
        print(f"[WARN] Avatar processing failed: {exc}")

        return None


def map_avatar_colors(
    luminance_grid: list[list[float]] | None,
    ramp: list[tuple[int, int, int]],
) -> list[list[tuple[int, int, int]]] | None:

    if not luminance_grid:
        return None

    output = []

    for row in luminance_grid:
        color_row = []

        for luminance in row:
            position = luminance * (len(ramp) - 1)

            index = min(
                int(position),
                len(ramp) - 2,
            )

            fraction = position - index

            r1, g1, b1 = ramp[index]
            r2, g2, b2 = ramp[index + 1]

            color = (
                int(r1 + (r2 - r1) * fraction),
                int(g1 + (g2 - g1) * fraction),
                int(b1 + (b2 - b1) * fraction),
            )

            color_row.append(color)

        output.append(color_row)

    return output


# ============================================================
# 8. HEADER SVG
# ============================================================

def gen_header(
    theme: dict[str, Any],
    luminance_grid: list[list[float]] | None,
) -> None:

    avatar_grid = map_avatar_colors(
        luminance_grid,
        theme["avatar_ramp"],
    )

    avatar_cells = []

    if avatar_grid:
        for row_index, row in enumerate(avatar_grid):

            for column_index, color in enumerate(row):

                red, green, blue = color

                x = 32 + column_index * 4
                y = 32 + row_index * 4

                avatar_cells.append(
                    f"""
                    <rect
                        x="{x}"
                        y="{y}"
                        width="3.5"
                        height="3.5"
                        rx="0.7"
                        fill="rgb({red},{green},{blue})"
                    />
                    """
                )

    else:
        initials = "".join(
            word[0]
            for word in DISPLAY_NAME.split()
            if word
        )[:2]

        avatar_cells.append(
            f"""
            <text
                x="112"
                y="128"
                text-anchor="middle"
                fill="{theme['accent_primary']}"
                font-size="54"
                font-family="monospace"
                font-weight="bold"
            >{esc(initials)}</text>
            """
        )

    sparkles_data = [
        (770, 34, 10, theme["accent_primary"]),
        (810, 70, 7, theme["accent_secondary"]),
        (748, 146, 8, theme["accent_tertiary"]),
        (635, 35, 7, theme["accent_secondary"]),
        (485, 174, 6, theme["accent_primary"]),
        (220, 32, 7, theme["accent_tertiary"]),
    ]

    sparkles = []

    for x, y, size, color in sparkles_data:

        sparkles.append(
            f"""
            <g opacity="0.85">
                <circle
                    cx="{x}"
                    cy="{y}"
                    r="{size}"
                    fill="{color}"
                    opacity="0.18"
                />
                <path
                    d="
                    M {x},{y-size}
                    Q {x},{y} {x+size},{y}
                    Q {x},{y} {x},{y+size}
                    Q {x},{y} {x-size},{y}
                    Q {x},{y} {x},{y-size}
                    Z
                    "
                    fill="{color}"
                />
            </g>
            """
        )

    title = f"{DISPLAY_NAME}  /  @{USERNAME}"

    svg = f"""
    <svg
        width="900"
        height="220"
        viewBox="0 0 900 220"
        xmlns="http://www.w3.org/2000/svg"
    >

        <defs>
            <linearGradient id="headerGradient">
                <stop offset="0%" stop-color="{theme['accent_primary']}"/>
                <stop offset="100%" stop-color="{theme['accent_tertiary']}"/>
            </linearGradient>

            <linearGradient id="avatarBorder">
                <stop offset="0%" stop-color="{theme['accent_primary']}"/>
                <stop offset="100%" stop-color="{theme['accent_secondary']}"/>
            </linearGradient>
        </defs>

        <rect
            width="900"
            height="220"
            rx="16"
            fill="{theme['bg']}"
            stroke="{theme['border']}"
            stroke-width="1.5"
        />

        <rect
            x="22"
            y="22"
            width="180"
            height="180"
            rx="14"
            fill="{theme['avatar_bg']}"
            stroke="url(#avatarBorder)"
            stroke-width="2"
        />

        <clipPath id="avatarClip">
            <rect
                x="26"
                y="26"
                width="172"
                height="172"
                rx="10"
            />
        </clipPath>

        <g clip-path="url(#avatarClip)">
            {''.join(avatar_cells)}
        </g>

        {''.join(sparkles)}

        <text
            x="232"
            y="83"
            fill="{theme['text_main']}"
            font-family="Segoe UI, Arial, sans-serif"
            font-size="36"
            font-weight="800"
        >{esc(title)}</text>

        <text
            x="234"
            y="119"
            fill="{theme['accent_primary']}"
            font-family="monospace"
            font-size="13"
            font-weight="bold"
        >GIS + DATA ANALYTICS</text>

        <text
            x="234"
            y="145"
            fill="{theme['text_muted']}"
            font-family="monospace"
            font-size="11.5"
        >{esc(TAGLINE)}</text>

        <rect
            x="234"
            y="163"
            width="380"
            height="29"
            rx="7"
            fill="{theme['badge_bg']}"
            stroke="{theme['accent_primary']}"
        />

        <circle
            cx="250"
            cy="177"
            r="4"
            fill="{theme['accent_secondary']}"
        />

        <text
            x="264"
            y="181"
            fill="{theme['text_main']}"
            font-family="monospace"
            font-size="11.5"
            font-weight="bold"
        >OPEN TO GIS &amp; DATA ANALYTICS OPPORTUNITIES</text>

    </svg>
    """

    save_svg(
        f"01-header{theme['suffix']}.svg",
        svg,
    )


# ============================================================
# 9. PROFESSIONAL FOCUS CARD
# ============================================================

def gen_focus(theme: dict[str, Any]) -> None:

    lines = [
        (
            "Geospatial:",
            "QGIS, ArcGIS Pro, GeoPandas, ArcPy",
            theme["palette"][2],
        ),
        (
            "Data:",
            "Python, Pandas, NumPy, SQL, Data Analytics",
            theme["palette"][3],
        ),
        (
            "BI & Databases:",
            "Power BI, DAX, PostgreSQL, PostGIS",
            theme["palette"][4],
        ),
    ]

    rows = []

    for index, (label, value, color) in enumerate(lines):

        y = 59 + index * 29

        rows.append(
            f"""
            <circle
                cx="32"
                cy="{y-4}"
                r="4"
                fill="{color}"
            />

            <text
                x="47"
                y="{y}"
                fill="{theme['accent_primary']}"
                font-family="monospace"
                font-size="12"
                font-weight="bold"
            >{esc(label)}</text>

            <text
                x="170"
                y="{y}"
                fill="{theme['text_main']}"
                font-family="monospace"
                font-size="12"
            >{esc(value)}</text>
            """
        )

    svg = f"""
    <svg
        width="900"
        height="145"
        viewBox="0 0 900 145"
        xmlns="http://www.w3.org/2000/svg"
    >
        <rect
            width="900"
            height="145"
            rx="14"
            fill="{theme['bg']}"
            stroke="{theme['border']}"
        />

        <text
            x="27"
            y="30"
            fill="{theme['accent_primary']}"
            font-family="monospace"
            font-size="13"
            font-weight="bold"
        >// PROFESSIONAL FOCUS</text>

        {''.join(rows)}
    </svg>
    """

    save_svg(
        f"02-focus{theme['suffix']}.svg",
        svg,
    )


# ============================================================
# 10. DATA WORKFLOW CARD
# ============================================================

def gen_workflow(theme: dict[str, Any]) -> None:

    workflow = [
        (
            "01",
            "DATA SOURCES",
            "APIs • CSV • Open Data • PostgreSQL",
        ),
        (
            "02",
            "DATA PREPARATION",
            "Python • Pandas • SQL • Data Cleaning",
        ),
        (
            "03",
            "SPATIAL ANALYSIS",
            "QGIS • ArcGIS Pro • GeoPandas • PostGIS",
        ),
        (
            "04",
            "VISUALIZATION",
            "Power BI • Tableau • Streamlit • Maps",
        ),
    ]

    rows = []

    for index, (number, title, description) in enumerate(workflow):

        y = 59 + index * 29

        color = theme["palette"][
            (index % (len(theme["palette"]) - 1)) + 1
        ]

        rows.append(
            f"""
            <rect
                x="28"
                y="{y-14}"
                width="34"
                height="21"
                rx="5"
                fill="{theme['card_bg']}"
                stroke="{color}"
            />

            <text
                x="45"
                y="{y}"
                text-anchor="middle"
                fill="{color}"
                font-family="monospace"
                font-size="10.5"
                font-weight="bold"
            >{esc(number)}</text>

            <text
                x="77"
                y="{y}"
                fill="{theme['accent_primary']}"
                font-family="monospace"
                font-size="11.5"
                font-weight="bold"
            >{esc(title)}</text>

            <text
                x="252"
                y="{y}"
                fill="{theme['text_main']}"
                font-family="monospace"
                font-size="11.5"
            >{esc(description)}</text>
            """
        )

    svg = f"""
    <svg
        width="900"
        height="190"
        viewBox="0 0 900 190"
        xmlns="http://www.w3.org/2000/svg"
    >
        <rect
            width="900"
            height="190"
            rx="14"
            fill="{theme['bg']}"
            stroke="{theme['border']}"
        />

        <text
            x="27"
            y="30"
            fill="{theme['accent_primary']}"
            font-family="monospace"
            font-size="13"
            font-weight="bold"
        >// DATA-TO-INSIGHT WORKFLOW</text>

        {''.join(rows)}
    </svg>
    """

    save_svg(
        f"03-workflow{theme['suffix']}.svg",
        svg,
    )


# ============================================================
# 11. TECH STACK CARD
# ============================================================

def gen_stack(theme: dict[str, Any]) -> None:

    boxes = []

    columns = 5
    box_width = 158
    box_height = 26
    horizontal_gap = 16
    vertical_gap = 35

    for index, tool in enumerate(TECH_STACK):

        row, column = divmod(index, columns)

        x = 27 + column * (box_width + horizontal_gap)
        y = 49 + row * vertical_gap

        color = theme["palette"][
            (index % (len(theme["palette"]) - 1)) + 1
        ]

        boxes.append(
            f"""
            <rect
                x="{x}"
                y="{y}"
                width="{box_width}"
                height="{box_height}"
                rx="6"
                fill="{theme['card_bg']}"
                stroke="{color}"
                stroke-width="1"
            />

            <circle
                cx="{x+14}"
                cy="{y+13}"
                r="4"
                fill="{color}"
            />

            <text
                x="{x+26}"
                y="{y+17}"
                fill="{theme['text_main']}"
                font-family="monospace"
                font-size="11.5"
            >{esc(tool)}</text>
            """
        )

    row_count = math.ceil(len(TECH_STACK) / columns)
    height = 50 + row_count * vertical_gap + 18

    svg = f"""
    <svg
        width="900"
        height="{height}"
        viewBox="0 0 900 {height}"
        xmlns="http://www.w3.org/2000/svg"
    >
        <rect
            width="900"
            height="{height}"
            rx="14"
            fill="{theme['bg']}"
            stroke="{theme['border']}"
        />

        <text
            x="27"
            y="29"
            fill="{theme['accent_primary']}"
            font-family="monospace"
            font-size="13"
            font-weight="bold"
        >// TECHNOLOGY STACK</text>

        {''.join(boxes)}
    </svg>
    """

    save_svg(
        f"04-stack{theme['suffix']}.svg",
        svg,
    )


# ============================================================
# 12. GITHUB STATISTICS CARD
# ============================================================

def gen_stats(
    theme: dict[str, Any],
    stats: dict[str, Any],
    contributions: dict[str, Any] | None,
) -> None:

    commits = None
    prs = None
    issues = None

    if contributions:
        commits = int(
            contributions.get("totalCommitContributions", 0)
        )

        prs = int(
            contributions.get("totalPullRequestContributions", 0)
        )

        issues = int(
            contributions.get("totalIssueContributions", 0)
        )

    metrics = [
        ("Public Repos", stats["public_repos"]),
        ("Followers", stats["followers"]),
        ("Stars", stats["stars"]),
        ("Forks", stats["forks"]),
        ("Commits", commits),
        ("Pull Requests", prs),
    ]

    numeric_values = [
        value
        for _, value in metrics
        if value is not None
    ]

    max_value = max(numeric_values + [1])

    items = []

    for index, (label, value) in enumerate(metrics):

        x = 37 + index * 145

        if value is None:
            display_value = "N/A"
            bar_height = 0
        else:
            display_value = f"{value:,}"

            if value > 0:
                ratio = (
                    math.log1p(value)
                    / math.log1p(max_value)
                )

                bar_height = 12 + ratio * 67

            else:
                bar_height = 5

        color = theme["palette"][
            (index % (len(theme["palette"]) - 1)) + 1
        ]

        bar_y = 135 - bar_height

        items.append(
            f"""
            <rect
                x="{x}"
                y="{bar_y:.1f}"
                width="66"
                height="{bar_height:.1f}"
                rx="5"
                fill="{color}"
                opacity="0.92"
            />

            <text
                x="{x+33}"
                y="158"
                text-anchor="middle"
                fill="{theme['text_main']}"
                font-family="monospace"
                font-size="14"
                font-weight="bold"
            >{esc(display_value)}</text>

            <text
                x="{x+33}"
                y="178"
                text-anchor="middle"
                fill="{theme['text_muted']}"
                font-family="monospace"
                font-size="10.5"
            >{esc(label)}</text>
            """
        )

    svg = f"""
    <svg
        width="900"
        height="200"
        viewBox="0 0 900 200"
        xmlns="http://www.w3.org/2000/svg"
    >
        <rect
            width="900"
            height="200"
            rx="14"
            fill="{theme['bg']}"
            stroke="{theme['border']}"
        />

        <text
            x="27"
            y="30"
            fill="{theme['accent_primary']}"
            font-family="monospace"
            font-size="13"
            font-weight="bold"
        >// GITHUB STATISTICS</text>

        <text
            x="870"
            y="30"
            text-anchor="end"
            fill="{theme['text_muted']}"
            font-family="monospace"
            font-size="10.5"
        >LIVE API DATA</text>

        <line
            x1="25"
            y1="135"
            x2="875"
            y2="135"
            stroke="{theme['border']}"
        />

        {''.join(items)}
    </svg>
    """

    save_svg(
        f"05-stats{theme['suffix']}.svg",
        svg,
    )


# ============================================================
# 13. PROGRAMMING LANGUAGES CARD
# ============================================================

def gen_languages(
    theme: dict[str, Any],
    stats: dict[str, Any],
) -> None:

    languages = stats.get("languages", [])

    color_order = [
        theme["accent_primary"],
        theme["accent_secondary"],
        theme["accent_tertiary"],
        theme["palette"][1],
        theme["palette"][2],
        theme["palette"][3],
    ]

    grid_colors = []

    legend = []

    if languages:

        for index, (name, percentage) in enumerate(languages):

            color = color_order[
                index % len(color_order)
            ]

            grid_colors.extend(
                [color] * percentage
            )

            legend_x = 345 + (index % 2) * 265
            legend_y = 61 + (index // 2) * 27

            legend.append(
                f"""
                <rect
                    x="{legend_x}"
                    y="{legend_y-10}"
                    width="12"
                    height="12"
                    rx="3"
                    fill="{color}"
                />

                <text
                    x="{legend_x+21}"
                    y="{legend_y}"
                    fill="{theme['text_main']}"
                    font-family="monospace"
                    font-size="11.5"
                >{esc(name)} — {percentage}%</text>
                """
            )

    grid_colors = (
        grid_colors + [theme["grid_empty"]] * 100
    )[:100]

    squares = []

    for index, color in enumerate(grid_colors):

        x = 27 + (index % 20) * 14
        y = 53 + (index // 20) * 14

        squares.append(
            f"""
            <rect
                x="{x}"
                y="{y}"
                width="11"
                height="11"
                rx="2"
                fill="{color}"
            />
            """
        )

    if not languages:
        legend.append(
            f"""
            <text
                x="345"
                y="83"
                fill="{theme['text_muted']}"
                font-family="monospace"
                font-size="12"
            >No public language data available yet.</text>
            """
        )

    svg = f"""
    <svg
        width="900"
        height="145"
        viewBox="0 0 900 145"
        xmlns="http://www.w3.org/2000/svg"
    >
        <rect
            width="900"
            height="145"
            rx="14"
            fill="{theme['bg']}"
            stroke="{theme['border']}"
        />

        <text
            x="27"
            y="29"
            fill="{theme['accent_primary']}"
            font-family="monospace"
            font-size="13"
            font-weight="bold"
        >// PROGRAMMING LANGUAGES</text>

        {''.join(squares)}

        {''.join(legend)}

        <text
            x="27"
            y="132"
            fill="{theme['text_muted']}"
            font-family="monospace"
            font-size="9.5"
        >{esc(stats['lang_mode'])}</text>
    </svg>
    """

    save_svg(
        f"06-languages{theme['suffix']}.svg",
        svg,
    )


# ============================================================
# 14. CONTRIBUTION CALENDAR & STREAK
# ============================================================

def gen_streak(
    theme: dict[str, Any],
    contributions: dict[str, Any] | None,
) -> None:

    if not contributions:

        svg = f"""
        <svg
            width="900"
            height="175"
            viewBox="0 0 900 175"
            xmlns="http://www.w3.org/2000/svg"
        >
            <rect
                width="900"
                height="175"
                rx="14"
                fill="{theme['bg']}"
                stroke="{theme['border']}"
            />

            <text
                x="27"
                y="30"
                fill="{theme['accent_primary']}"
                font-family="monospace"
                font-size="13"
                font-weight="bold"
            >// CONTRIBUTION CALENDAR</text>

            <text
                x="27"
                y="83"
                fill="{theme['text_main']}"
                font-family="monospace"
                font-size="13"
            >Contribution data is currently unavailable.</text>

            <text
                x="27"
                y="108"
                fill="{theme['text_muted']}"
                font-family="monospace"
                font-size="11"
            >Configure PROFILE_TOKEN with suitable GitHub access to enable GraphQL contribution data.</text>
        </svg>
        """

        save_svg(
            f"07-streak{theme['suffix']}.svg",
            svg,
        )

        return

    calendar = contributions.get(
        "contributionCalendar",
        {},
    )

    weeks = calendar.get("weeks", [])

    days = [
        day
        for week in weeks
        for day in week.get("contributionDays", [])
    ]

    current, longest = compute_streaks(days)

    level_colors = {
        "NONE": theme["grid_empty"],
        "FIRST_QUARTILE": theme["palette"][0],
        "SECOND_QUARTILE": theme["palette"][1],
        "THIRD_QUARTILE": theme["palette"][2],
        "FOURTH_QUARTILE": theme["palette"][4],
    }

    cells = []

    for week_index, week in enumerate(weeks):

        for day in week.get("contributionDays", []):

            weekday = (
                date.fromisoformat(day["date"]).isoweekday() % 7
            )

            x = 25 + week_index * 15
            y = 49 + weekday * 14

            level = day.get(
                "contributionLevel",
                "NONE",
            )

            color = level_colors.get(
                level,
                theme["grid_empty"],
            )

            cells.append(
                f"""
                <rect
                    x="{x}"
                    y="{y}"
                    width="11"
                    height="11"
                    rx="2"
                    fill="{color}"
                />
                """
            )

    total_contributions = int(
        calendar.get("totalContributions", 0)
    )

    total_commits = int(
        contributions.get("totalCommitContributions", 0)
    )

    summary = (
        f"{total_contributions:,} contributions"
        f"  •  {total_commits:,} commits"
        f"  •  Current streak: {current} days"
        f"  •  Longest: {longest} days"
    )

    svg = f"""
    <svg
        width="900"
        height="178"
        viewBox="0 0 900 178"
        xmlns="http://www.w3.org/2000/svg"
    >
        <rect
            width="900"
            height="178"
            rx="14"
            fill="{theme['bg']}"
            stroke="{theme['border']}"
        />

        <text
            x="27"
            y="29"
            fill="{theme['accent_primary']}"
            font-family="monospace"
            font-size="13"
            font-weight="bold"
        >// CONTRIBUTION CALENDAR</text>

        <text
            x="870"
            y="29"
            text-anchor="end"
            fill="{theme['text_muted']}"
            font-family="monospace"
            font-size="10.5"
        >LAST 12 MONTHS</text>

        {''.join(cells)}

        <text
            x="27"
            y="164"
            fill="{theme['text_main']}"
            font-family="monospace"
            font-size="10.5"
        >{esc(summary)}</text>
    </svg>
    """

    save_svg(
        f"07-streak{theme['suffix']}.svg",
        svg,
    )


# ============================================================
# 15. DAILY GIS & PROGRAMMING QUOTE
# ============================================================

def gen_coffee_quote(theme: dict[str, Any]) -> None:

    today = datetime.now(timezone.utc).date()

    quote_index = today.toordinal() % len(DEV_QUOTES)

    quote, author = DEV_QUOTES[quote_index]

    wrapped = textwrap.wrap(
        quote,
        width=88,
    )

    wrapped = wrapped[:2]

    quote_lines = []

    for index, line in enumerate(wrapped):

        y = 62 + index * 21

        quote_lines.append(
            f"""
            <text
                x="28"
                y="{y}"
                fill="{theme['text_main']}"
                font-family="monospace"
                font-size="12"
                font-style="italic"
            >&quot;{esc(line)}&quot;</text>
            """
        )

    author_y = 62 + len(wrapped) * 21 + 5

    svg = f"""
    <svg
        width="900"
        height="125"
        viewBox="0 0 900 125"
        xmlns="http://www.w3.org/2000/svg"
    >
        <rect
            width="900"
            height="125"
            rx="14"
            fill="{theme['bg']}"
            stroke="{theme['border']}"
        />

        <text
            x="27"
            y="29"
            fill="{theme['accent_primary']}"
            font-family="monospace"
            font-size="13"
            font-weight="bold"
        >// DAILY GIS &amp; DEVELOPER THOUGHT</text>

        {''.join(quote_lines)}

        <text
            x="28"
            y="{author_y}"
            fill="{theme['text_muted']}"
            font-family="monospace"
            font-size="10.5"
        >— {esc(author)}</text>

        <g transform="translate(815, 35)">

            <path
                d="M 12,15 Q 6,7 13,0"
                stroke="{theme['accent_secondary']}"
                stroke-width="2"
                fill="none"
                stroke-linecap="round"
            />

            <path
                d="M 28,15 Q 22,7 29,0"
                stroke="{theme['accent_secondary']}"
                stroke-width="2"
                fill="none"
                stroke-linecap="round"
            />

            <rect
                x="4"
                y="20"
                width="40"
                height="34"
                rx="7"
                fill="{theme['card_bg']}"
                stroke="{theme['accent_primary']}"
                stroke-width="2"
            />

            <path
                d="M 44,28 Q 57,28 57,38 Q 57,48 44,48"
                stroke="{theme['accent_primary']}"
                stroke-width="2"
                fill="none"
            />

            <rect
                x="9"
                y="58"
                width="52"
                height="5"
                rx="2"
                fill="{theme['accent_secondary']}"
            />
        </g>
    </svg>
    """

    save_svg(
        f"08-quote{theme['suffix']}.svg",
        svg,
    )


# ============================================================
# 16. FEATURED PROJECTS
# ============================================================

def gen_projects(theme: dict[str, Any]) -> None:

    heading_svg = f"""
    <svg
        width="900"
        height="48"
        viewBox="0 0 900 48"
        xmlns="http://www.w3.org/2000/svg"
    >
        <rect
            width="900"
            height="48"
            rx="12"
            fill="{theme['bg']}"
            stroke="{theme['border']}"
        />

        <text
            x="27"
            y="30"
            fill="{theme['accent_primary']}"
            font-family="monospace"
            font-size="13"
            font-weight="bold"
        >// FEATURED PROJECTS</text>
    </svg>
    """

    save_svg(
        f"09-projects{theme['suffix']}.svg",
        heading_svg,
    )

    for index, (
        slug,
        name,
        stack,
        description,
    ) in enumerate(PROJECTS):

        accent = theme["palette"][
            (index % (len(theme["palette"]) - 1)) + 1
        ]

        svg = f"""
        <svg
            width="435"
            height="94"
            viewBox="0 0 435 94"
            xmlns="http://www.w3.org/2000/svg"
        >
            <rect
                x="0.5"
                y="0.5"
                width="434"
                height="93"
                rx="11"
                fill="{theme['bg']}"
                stroke="{theme['border']}"
            />

            <rect
                x="1"
                y="1"
                width="6"
                height="92"
                rx="3"
                fill="{accent}"
            />

            <text
                x="20"
                y="26"
                fill="{theme['text_main']}"
                font-family="monospace"
                font-size="13"
                font-weight="bold"
            >{esc(name)}</text>

            <text
                x="20"
                y="49"
                fill="{theme['text_muted']}"
                font-family="monospace"
                font-size="10.5"
            >{esc(description)}</text>

            <text
                x="20"
                y="73"
                fill="{theme['accent_primary']}"
                font-family="monospace"
                font-size="10.5"
            >{esc(stack)}</text>
        </svg>
        """

        save_svg(
            f"09-project-{slug}{theme['suffix']}.svg",
            svg,
        )


# ============================================================
# 17. CERTIFICATIONS CARD
# ============================================================

def gen_certifications(theme: dict[str, Any]) -> None:

    items = []

    for index, (name, description) in enumerate(CERTIFICATIONS):

        row, column = divmod(index, 2)

        x = 27 + column * 435
        y = 53 + row * 42

        color = theme["palette"][
            (index % (len(theme["palette"]) - 1)) + 1
        ]

        items.append(
            f"""
            <circle
                cx="{x+5}"
                cy="{y-4}"
                r="4"
                fill="{color}"
            />

            <text
                x="{x+18}"
                y="{y}"
                fill="{theme['text_main']}"
                font-family="monospace"
                font-size="11.5"
                font-weight="bold"
            >{esc(name)}</text>

            <text
                x="{x+18}"
                y="{y+17}"
                fill="{theme['text_muted']}"
                font-family="monospace"
                font-size="10"
            >{esc(description)}</text>
            """
        )

    svg = f"""
    <svg
        width="900"
        height="150"
        viewBox="0 0 900 150"
        xmlns="http://www.w3.org/2000/svg"
    >
        <rect
            width="900"
            height="150"
            rx="14"
            fill="{theme['bg']}"
            stroke="{theme['border']}"
        />

        <text
            x="27"
            y="29"
            fill="{theme['accent_primary']}"
            font-family="monospace"
            font-size="13"
            font-weight="bold"
        >// CERTIFICATIONS &amp; PROFESSIONAL TRAINING</text>

        {''.join(items)}
    </svg>
    """

    save_svg(
        f"10-certifications{theme['suffix']}.svg",
        svg,
    )


# ============================================================
# 18. SOCIAL LINKS
# ============================================================


def get_profile_links(
    theme: dict[str, Any]
) -> list[tuple[str, str, str, str]]:

    links = [
        (
            "github",
            "GitHub • @AramMehraban",
            GITHUB_URL,
            theme["accent_primary"],
        ),
        (
            "portfolio",
            "Portfolio • Website",
            PORTFOLIO_URL,
            theme["accent_secondary"],
        ),
    ]

    if LINKEDIN_URL:
        links.append(
            (
                "linkedin",
                "LinkedIn • Connect",
                LINKEDIN_URL,
                theme["accent_tertiary"],
            )
        )

    if EMAIL:
        links.append(
            (
                "email",
                "Email • Contact",
                f"mailto:{EMAIL}",
                theme["accent_primary"],
            )
        )

    return links



def gen_links(theme: dict[str, Any]) -> None:

    for key, label, _url, border_color in get_profile_links(theme):

        width = max(
            170,
            int(len(label) * 7.7 + 34),
        )

        svg = f"""
        <svg
            width="{width}"
            height="40"
            viewBox="0 0 {width} 40"
            xmlns="http://www.w3.org/2000/svg"
        >
            <rect
                x="1"
                y="1"
                width="{width-2}"
                height="38"
                rx="8"
                fill="{theme['bg']}"
                stroke="{border_color}"
                stroke-width="1.4"
            />

            <text
                x="{width/2}"
                y="25"
                text-anchor="middle"
                fill="{theme['text_main']}"
                font-family="monospace"
                font-size="11.5"
                font-weight="bold"
            >{esc(label)}</text>
        </svg>
        """

        save_svg(
            f"10-link-{key}{theme['suffix']}.svg",
            svg,
        )


# ============================================================
# 19. FOOTER
# ============================================================

def gen_footer(theme: dict[str, Any]) -> None:

    updated = datetime.now(
        timezone.utc
    ).strftime("%Y-%m-%d %H:%M UTC")

    bars = []

    for index in range(18):

        x = 27 + index * 13

        color = theme["palette"][
            (index % (len(theme["palette"]) - 1)) + 1
        ]

        bars.append(
            f"""
            <rect
                x="{x}"
                y="27"
                width="9"
                height="9"
                rx="2"
                fill="{color}"
            />
            """
        )

    svg = f"""
    <svg
        width="900"
        height="86"
        viewBox="0 0 900 86"
        xmlns="http://www.w3.org/2000/svg"
    >
        <rect
            width="900"
            height="86"
            rx="14"
            fill="{theme['bg']}"
            stroke="{theme['border']}"
        />

        <text
            x="27"
            y="27"
            fill="{theme['text_main']}"
            font-family="monospace"
            font-size="11.5"
        >$ python generate.py</text>

        {''.join(bars)}

        <text
            x="27"
            y="59"
            fill="{theme['accent_primary']}"
            font-family="monospace"
            font-size="11.5"
            font-weight="bold"
        >PROFILE BUILD: SUCCESS</text>

        <text
            x="873"
            y="59"
            text-anchor="end"
            fill="{theme['text_muted']}"
            font-family="monospace"
            font-size="10"
        >Updated: {esc(updated)}</text>
    </svg>
    """

    save_svg(
        f"12-footer{theme['suffix']}.svg",
        svg,
    )


# ============================================================
# 20. MAIN GENERATOR
# ============================================================

def main() -> int:

    print("=" * 60)
    print(" AramMehraban | GitHub Profile ")
    print(" GIS • Geospatial Analytics • Data Analytics • Python • SQL • PowerBI • Business Intelligence ")
    print("=" * 60)

    # 1. Fetch real public GitHub statistics.
    stats = fetch_github_stats()

    if stats is None:
        print(
            "\n[ERROR] Profile generation stopped because "
            "GitHub profile data could not be retrieved."
        )

        return 1

    # 2. Fetch contribution calendar if a token is available.
    contributions = fetch_contributions()

    # 3. Convert the real GitHub avatar into pixel art.
    luminance_grid = fetch_avatar_luminance(
        stats.get("avatar_url"),
        size=40,
    )

    # 4. Generate dark and light SVG assets.
    for theme_name, theme in THEMES.items():

        print(f"\n[INFO] Generating {theme_name.upper()} theme...")

        gen_header(theme, luminance_grid)

        gen_focus(theme)

        gen_workflow(theme)

        gen_stack(theme)

        gen_stats(
            theme,
            stats,
            contributions,
        )

        gen_languages(
            theme,
            stats,
        )

        gen_streak(
            theme,
            contributions,
        )

        gen_coffee_quote(theme)

        gen_projects(theme)

        gen_certifications(theme)

        gen_links(theme)

        gen_footer(theme)

    print("\n" + "=" * 60)
    print("[SUCCESS] GitHub profile assets generated.")
    print(f"[INFO] Output directory: {ASSETS_DIR}")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())