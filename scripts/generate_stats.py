"""Generate dark/light GitHub Stats & Most Used Languages SVGs for Chaerlyn05.

Uses the GitHub GraphQL API directly so the profile never breaks when public
third-party Vercel instances are paused or rate-limited.
"""

from __future__ import annotations

import html
import json
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("STATS_USERNAME", "Chaerlyn05")
EXCLUDED_LANG_REPOS = {"Eby"}
OUT_DIR = Path(os.environ.get("STATS_OUT_DIR", "assets"))

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    repositories(first: 100, privacy: PUBLIC, ownerAffiliations: OWNER) {
      totalCount
      nodes {
        name
        isFork
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    pullRequests {
      totalCount
    }
    followers {
      totalCount
    }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar {
        totalContributions
      }
    }
  }
}
"""

THEMES = {
    "dark": {
        "bg": "#0a0608",
        "border": "#4a1525",
        "title": "#fb7185",
        "icon": "#e11d48",
        "text": "#f8ecee",
        "muted": "#b8969e",
        "track": "#261018",
        "ring_a": "#6b0f1a",
        "ring_b": "#ff2a55",
        "corner": "#d4af37",
    },
    "light": {
        "bg": "#fff8f8",
        "border": "#e8c4cc",
        "title": "#be123c",
        "icon": "#881337",
        "text": "#261018",
        "muted": "#6e4752",
        "track": "#f5dfe4",
        "ring_a": "#881337",
        "ring_b": "#e11d48",
        "corner": "#b89122",
    },
}

FALLBACK_COLORS = {
    "Rust": "#dea584",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "CSS": "#663399",
    "HTML": "#e34c26",
    "C++": "#f34b7d",
    "C": "#555555",
    "Python": "#3572A5",
    "Jupyter Notebook": "#DA5B0B",
    "Batchfile": "#C1F12E",
}


def fetch_user_data() -> dict:
    json_input = os.environ.get("STATS_DATA_FILE")
    if json_input and Path(json_input).exists():
        raw = json.loads(Path(json_input).read_text(encoding="utf-8"))
        return raw["data"]["user"] if "data" in raw else raw

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN or STATS_DATA_FILE is required")

    payload = json.dumps(
        {"query": GRAPHQL_QUERY, "variables": {"login": USERNAME}}
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Chaerlyn05-stats-generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if data.get("errors"):
        raise SystemExit(f"GraphQL errors: {data['errors']}")
    return data["data"]["user"]


def compute_stats(user: dict) -> tuple[dict, list[tuple[str, float, str]]]:
    repos = user["repositories"]["nodes"]
    public_repos = user["repositories"]["totalCount"]
    commits = user["contributionsCollection"]["totalCommitContributions"]
    prs = user["pullRequests"]["totalCount"]
    followers = user.get("followers", {}).get("totalCount", 0)
    contrib_year = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    lang_bytes: dict[str, int] = {}
    lang_colors: dict[str, str] = {}
    for r in repos:
        if r.get("isFork") or r["name"] in EXCLUDED_LANG_REPOS:
            continue
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            size = int(edge["size"])
            if size <= 0:
                continue
            lang_bytes[name] = lang_bytes.get(name, 0) + size
            if edge["node"].get("color"):
                lang_colors[name] = edge["node"]["color"]

    total_bytes = sum(lang_bytes.values()) or 1
    ranked = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)
    top_langs = [
        (
            name,
            (size / total_bytes) * 100.0,
            lang_colors.get(name) or FALLBACK_COLORS.get(name, "#8b949e"),
        )
        for name, size in ranked[:8]
    ]
    top_lang_name = top_langs[0][0] if top_langs else "-"

    summary = {
        "title": f"{USERNAME}'s GitHub Stats",
        "repos": public_repos,
        "commits": commits,
        "prs": prs,
        "followers": followers,
        "top_lang": top_lang_name,
        "contrib_year": contrib_year,
    }
    return summary, top_langs


def render_stats_svg(summary: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    rows = [
        ("Public Repositories:", summary["repos"], "M2 2.5A2.5 2.5 0 014.5 0h8.75a.75.75 0 01.75.75v12.5a.75.75 0 01-.75.75h-2.5a.75.75 0 110-1.5h1.75v-2h-8a1 1 0 00-.714 1.7.75.75 0 01-1.072 1.05A2.495 2.495 0 012 11.5v-9zm10.5-1V9h-8c-.356 0-.694.074-1 .208V2.5a1 1 0 011-1h8z"),
        ("Total Commits (last year):", summary["commits"], "M1.643 3.143L.427 1.927A.25.25 0 000 2.104V5.75c0 .138.112.25.25.25h3.646a.25.25 0 00.177-.427L2.715 4.215a6.5 6.5 0 11-1.18 4.458.75.75 0 10-1.493.154 8.001 8.001 0 101.6-5.684zM7.75 4a.75.75 0 01.75.75v2.992l2.028.812a.75.75 0 01-.557 1.392l-2.5-1A.75.75 0 017 8.25v-3.5A.75.75 0 017.75 4z"),
        ("Total PRs:", summary["prs"], "M7.177 3.073L9.573.677A.25.25 0 0110 .854v4.792a.25.25 0 01-.427.177L7.177 3.427a.25.25 0 010-.354zM3.75 2.5a.75.75 0 100 1.5.75.75 0 000-1.5zm-2.25.75a2.25 2.25 0 113 2.122v5.256a2.251 2.251 0 11-1.5 0V5.372A2.25 2.25 0 011.5 3.25zM11 2.5h-1V4h1a1 1 0 011 1v5.628a2.251 2.251 0 101.5 0V5A2.5 2.5 0 0011 2.5zm1 10.25a.75.75 0 111.5 0 .75.75 0 01-1.5 0zM3.75 12a.75.75 0 100 1.5.75.75 0 000-1.5z"),
        ("Followers:", summary["followers"], "M2 5.5a3.5 3.5 0 115.898 2.549 5.507 5.507 0 013.034 4.084.75.75 0 11-1.482.235 4.001 4.001 0 00-7.9 0 .75.75 0 01-1.482-.236A5.507 5.507 0 013.102 8.05 3.49 3.49 0 012 5.5zM11 4a.75.75 0 100 1.5 1.5 1.5 0 01.666 2.844.75.75 0 00-.416.672v.352a.75.75 0 00.574.73c1.2.289 2.162 1.2 2.522 2.372a.75.75 0 101.434-.44 5.01 5.01 0 00-2.56-3.012A3 3 0 0011 4z"),
        ("Top Language:", summary["top_lang"], "M4.72 3.22a.75.75 0 011.06 1.06L2.06 8l3.72 3.72a.75.75 0 11-1.06 1.06L.47 8.53a.75.75 0 010-1.06l4.25-4.25zm6.56 0a.75.75 0 10-1.06 1.06L13.94 8l-3.72 3.72a.75.75 0 101.06 1.06l4.25-4.25a.75.75 0 000-1.06l-4.25-4.25z"),
    ]

    row_svg = []
    for idx, (label, value, icon_path) in enumerate(rows):
        y = 58 + idx * 26
        row_svg.append(
            f'<g transform="translate(24, {y})">'
            f'<svg width="15" height="15" viewBox="0 0 16 16" y="-12" fill="{t["icon"]}"><path d="{icon_path}"/></svg>'
            f'<text x="24" y="0" class="stat-label">{html.escape(label)}</text>'
            f'<text x="246" y="0" class="stat-value" text-anchor="end">{value}</text>'
            f"</g>"
        )

    # Ring progress scaled cleanly against 100 contributions (capped 0..100%)
    circumference = 2 * 3.14159265 * 40
    pct = min(max(summary["contrib_year"] / 100.0, 0.08), 1.0)
    dash_offset = circumference * (1.0 - pct)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="440" height="195" viewBox="0 0 440 195" role="img" aria-label="{html.escape(summary['title'])}">
  <title>{html.escape(summary['title'])}</title>
  <defs>
    <linearGradient id="ring-grad-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['ring_a']}" />
      <stop offset="100%" stop-color="{t['ring_b']}" />
    </linearGradient>
  </defs>
  <style>
    .title {{ font: 600 16px 'Segoe UI', Ubuntu, Sans-Serif; fill: {t['title']}; }}
    .stat-label {{ font: 600 13px 'Segoe UI', Ubuntu, Sans-Serif; fill: {t['text']}; }}
    .stat-value {{ font: 700 13px 'Segoe UI', Ubuntu, Sans-Serif; fill: {t['text']}; }}
    .ring-num {{ font: 800 24px 'Segoe UI', Ubuntu, Sans-Serif; fill: {t['text']}; }}
    .ring-sub {{ font: 500 10.5px 'Segoe UI', Ubuntu, Sans-Serif; fill: {t['muted']}; }}
  </style>
  <rect x="0.5" y="0.5" rx="6" width="439" height="194" fill="{t['bg']}" stroke="{t['border']}" />
  <g stroke="{t['corner']}" stroke-width="1.5" fill="none" opacity="0.85">
    <path d="M1 15 L1 1 L15 1" />
    <path d="M425 1 L439 1 L439 15" />
    <path d="M1 180 L1 194 L15 194" />
    <path d="M425 194 L439 194 L439 180" />
  </g>
  <text x="24" y="34" class="title">{html.escape(summary['title'])}</text>
  {''.join(row_svg)}
  <g transform="translate(362, 108)">
    <circle r="40" cx="0" cy="0" fill="none" stroke="{t['track']}" stroke-width="6.5" />
    <circle r="40" cx="0" cy="0" fill="none" stroke="url(#ring-grad-{theme_name})" stroke-width="6.5"
      stroke-linecap="round" stroke-dasharray="{circumference:.2f}" stroke-dashoffset="{dash_offset:.2f}"
      transform="rotate(-90)" />
    <text x="0" y="2" text-anchor="middle" class="ring-num">{summary['contrib_year']}</text>
    <text x="0" y="18" text-anchor="middle" class="ring-sub">contrib / yr</text>
  </g>
</svg>
"""


def render_langs_svg(top_langs: list[tuple[str, float, str]], theme_name: str) -> str:
    t = THEMES[theme_name]
    bar_w = 392
    # Normalize bar widths across top 8 displayed so bar fills 100%
    shown_sum = sum(p for _, p, _ in top_langs) or 1.0

    bar_rects = []
    cur_x = 0.0
    for name, pct, color in top_langs:
        seg_w = (pct / shown_sum) * bar_w
        bar_rects.append(
            f'<rect x="{cur_x:.2f}" y="0" width="{seg_w:.2f}" height="9" fill="{color}">'
            f"<title>{html.escape(name)}: {pct:.2f}%</title></rect>"
        )
        cur_x += seg_w

    legend_items = []
    for idx, (name, pct, color) in enumerate(top_langs):
        col = idx % 2
        row = idx // 2
        x = 24 + col * 202
        y = 92 + row * 24
        display = "Jupyter" if name == "Jupyter Notebook" else name
        legend_items.append(
            f'<g transform="translate({x}, {y})">'
            f'<circle cx="5" cy="-4" r="5" fill="{color}" />'
            f'<text x="16" y="0" class="lang-name">{html.escape(display)} '
            f'<tspan class="lang-pct">{pct:.2f}%</tspan></text>'
            f"</g>"
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="440" height="195" viewBox="0 0 440 195" role="img" aria-label="Most Used Languages">
  <title>Most Used Languages</title>
  <defs>
    <clipPath id="bar-clip-{theme_name}">
      <rect x="0" y="0" width="{bar_w}" height="9" rx="4.5" />
    </clipPath>
  </defs>
  <style>
    .title {{ font: 600 16px 'Segoe UI', Ubuntu, Sans-Serif; fill: {t['title']}; }}
    .lang-name {{ font: 600 12px 'Segoe UI', Ubuntu, Sans-Serif; fill: {t['text']}; }}
    .lang-pct {{ font: 400 12px 'Segoe UI', Ubuntu, Sans-Serif; fill: {t['muted']}; }}
  </style>
  <rect x="0.5" y="0.5" rx="6" width="439" height="194" fill="{t['bg']}" stroke="{t['border']}" />
  <g stroke="{t['corner']}" stroke-width="1.5" fill="none" opacity="0.85">
    <path d="M1 15 L1 1 L15 1" />
    <path d="M425 1 L439 1 L439 15" />
    <path d="M1 180 L1 194 L15 194" />
    <path d="M425 194 L439 194 L439 180" />
  </g>
  <text x="24" y="34" class="title">Most Used Languages</text>
  <g transform="translate(24, 54)" clip-path="url(#bar-clip-{theme_name})">
    <rect x="0" y="0" width="{bar_w}" height="9" fill="{t['track']}" />
    {''.join(bar_rects)}
  </g>
  {''.join(legend_items)}
</svg>
"""


def main() -> None:
    user = fetch_user_data()
    summary, top_langs = compute_stats(user)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    for theme_name in ("dark", "light"):
        (OUT_DIR / f"stats-{theme_name}.svg").write_text(
            render_stats_svg(summary, theme_name), encoding="utf-8"
        )
        (OUT_DIR / f"top-langs-{theme_name}.svg").write_text(
            render_langs_svg(top_langs, theme_name), encoding="utf-8"
        )

    print("Generated stats & top-langs SVGs:")
    print(f"  summary: {summary}")
    for name, pct, color in top_langs:
        print(f"  lang: {name} = {pct:.2f}% ({color})")


if __name__ == "__main__":
    main()
