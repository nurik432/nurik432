"""Builds the profile card (assets/*.svg) from public GitHub data. Standard library only."""

import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from xml.etree import ElementTree

from light_board import GRID, LETTER_STEP, RINGS, board, ramp, word

LOGIN = "nurik432"
ASSETS = Path(__file__).resolve().parent.parent / "assets"

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    contributionsCollection { contributionCalendar { totalContributions } }
    repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 20) { edges { size node { name color } } }
      }
    }
  }
}
"""

NAME = ("NURULLOKHON", "KAZYKHANOV")
ROLE = "Full-stack developer"
PITCH = "Working systems for transport, farms and pharmacies"
FACTS = [
    ("Languages", "TypeScript, JavaScript, Python, SQL"),
    ("Frontend", "React, Next.js, Tailwind CSS"),
    ("Backend", "Node.js, Express, Supabase"),
    ("Data", "PostgreSQL, SQLite, Prisma, Drizzle"),
    ("Studied at", "Reshetnev University"),
]

THEMES = {
    "dark": {
        "bg": "#131728", "border": "#2b3150", "text": "#f4f1ea", "muted": "#a3a9c2", "off": "#2b3150",
        "ramp": ["#fff3cf", "#ffc24a", "#ff8a3c", "#e4525a", "#8c3a6b"],
    },
    "light": {
        "bg": "#f7f8fc", "border": "#d5d9e8", "text": "#1a1f36", "muted": "#596080", "off": "#d5d9e8",
        "ramp": ["#ffb703", "#fb8b1e", "#ee6338", "#cf3f58", "#7d3468"],
    },
}

PAD = 32
LAMP = 20
NAME_LAMP = 6
NAME_COLS = (len(NAME[0]) - 1) * LETTER_STEP + 5
NARROW_SCALE = 1.13
TEXT_WIDTH = NAME_COLS * NAME_LAMP
BAR_LAMPS = 48
TOP_LANGUAGES = 3


def fetch_user(token):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-card"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if payload.get("errors") or not (payload.get("data") or {}).get("user"):
        raise RuntimeError(f"GitHub API error: {payload.get('errors')}")
    return payload["data"]["user"]


def summarise(user):
    repos = user["repositories"]
    sizes, colors = {}, {}
    for repo in repos["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            sizes[name] = sizes.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"] or "#8b949e"
    total = sum(sizes.values()) or 1
    ranked = sorted(sizes, key=sizes.get, reverse=True)[:TOP_LANGUAGES]
    created = datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))
    return {
        "years": (datetime.now(timezone.utc) - created).days // 365,
        "repos": repos["totalCount"],
        "stars": sum(repo["stargazerCount"] for repo in repos["nodes"]),
        "contributions": user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
        "languages": [(name, colors[name], sizes[name] / total) for name in ranked],
    }


def lamp(x, y, radius, color):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius:.1f}" fill="{color}"/>'


def text(x, y, css, string):
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{css}">{escape(string)}</text>'


def draw_board(left, top, theme):
    """The N board, grouped by distance so the light can spread outwards."""
    rings = [[] for _ in range(RINGS)]
    for col, row, radius, color, ring in board(theme):
        rings[ring].append(lamp(left + (col + 0.5) * LAMP, top + (row + 0.5) * LAMP, radius * LAMP, color))
    return "".join(f'<g class="lit" style="animation-delay:{index * 70}ms">{"".join(lamps)}</g>'
                   for index, lamps in enumerate(rings) if lamps)


def draw_name(left, top, theme):
    parts = []
    for line, string in enumerate(NAME):
        for col, row in word(string):
            color = ramp(theme["ramp"], 0.12 + 0.75 * col / NAME_COLS)
            parts.append(lamp(left + (col + 0.5) * NAME_LAMP, top + (row + line * 9 + 0.5) * NAME_LAMP,
                              NAME_LAMP * 0.45, color))
    return f'<g class="lit" style="animation-delay:500ms">{"".join(parts)}</g>'


def draw_languages(left, y, languages, theme, scale):
    """Share of code as a row of lamps; whatever is left over stays unlit."""
    pitch = TEXT_WIDTH / BAR_LAMPS
    colors = [ramp(theme["ramp"], position) for position in (0.25, 0.7, 1)]
    lamps = [color for color, (_, _, share) in zip(colors, languages)
             for _ in range(max(round(share * BAR_LAMPS), 1))][:BAR_LAMPS]
    lamps += [theme["off"]] * (BAR_LAMPS - len(lamps))
    parts = [lamp(left + (index + 0.5) * pitch, y, pitch * 0.36, color) for index, color in enumerate(lamps)]
    for index, (color, (name, _, share)) in enumerate(zip(colors, languages)):
        x = left + index * TEXT_WIDTH / TOP_LANGUAGES
        parts += [lamp(x + 5, y + 24 * scale, 4.5, color), text(x + 16, y + 28.5 * scale, "small", f"{name} {share:.0%}")]
    return "".join(parts)


def draw_details(left, top, stats, theme, scale):
    y = top + 16 * NAME_LAMP + 36 * scale
    parts = [draw_name(left, top, theme), text(left, y, "role", ROLE), text(left, y + 23 * scale, "pitch", PITCH)]
    y += 33 * scale
    for label, value in FACTS:
        y += 23 * scale
        parts += [text(left, y, "label", label), text(left + 96 * scale, y, "value", value)]
    y += 30 * scale
    parts.append(draw_languages(left, y, stats["languages"], theme, scale))
    y += 58 * scale
    summary = (f"{stats['repos']} public repositories, {stats['contributions']} contributions "
               f"in the last year")
    parts.append(text(left, y, "small", summary))
    return "".join(parts), y


def styles(theme, scale):
    return f"""
text{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif;font-size:{14.5 * scale:.1f}px}}
.role{{fill:{theme['text']};font-size:{20 * scale:.1f}px;font-weight:600}}.pitch{{fill:{theme['muted']};font-size:{15 * scale:.1f}px}}
.label{{fill:{theme['muted']}}}.value{{fill:{theme['text']}}}.small{{fill:{theme['muted']};font-size:{13 * scale:.1f}px}}
.lit{{animation:light .7s ease-out backwards}}
@keyframes light{{from{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.lit{{animation:none}}}}
"""


def render(stats, theme, narrow):
    board_size = GRID * LAMP
    scale = NARROW_SCALE if narrow else 1
    if narrow:
        width = TEXT_WIDTH + 2 * PAD
        board_x, board_y = (width - board_size) / 2, PAD - 8
        details_x, details_y = PAD, board_y + board_size + 24
    else:
        width = board_size + TEXT_WIDTH + 3 * PAD + 12
        board_x, details_x, details_y = PAD, board_size + 2 * PAD + 12, PAD + 4
    details, bottom = draw_details(details_x, details_y, stats, theme, scale)
    height = bottom + PAD
    if not narrow:
        board_y = (height - board_size) / 2
    label = (f"Nurullokhon Kazykhanov, {ROLE.lower()}. {PITCH}. "
             f"{stats['repos']} public repositories, {stats['contributions']} contributions in the last year.")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {height:.0f}" '
           f'width="{width:.0f}" height="{height:.0f}" role="img" aria-label="{escape(label)}">'
           f"<style>{styles(theme, scale)}</style>"
           f'<rect x=".5" y=".5" width="{width - 1:.0f}" height="{height - 1:.0f}" rx="14" '
           f'fill="{theme["bg"]}" stroke="{theme["border"]}"/>'
           f"{draw_board(board_x, board_y, theme)}{details}</svg>\n")
    ElementTree.fromstring(svg)
    return svg


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    stats = summarise(fetch_user(token))
    ASSETS.mkdir(exist_ok=True)
    for name, theme in THEMES.items():
        for suffix, narrow in (("", False), ("-mobile", True)):
            path = ASSETS / f"{name}{suffix}.svg"
            path.write_text(render(stats, theme, narrow), encoding="utf-8", newline="\n")
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
