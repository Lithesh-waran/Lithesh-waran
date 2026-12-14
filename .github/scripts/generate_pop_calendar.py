import json
import os
import urllib.request

GITHUB_TOKEN = os.environ["GITHUB_TOKEN"]
USERNAME = os.environ["USERNAME"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            contributionLevel
            date
          }
        }
      }
    }
  }
}
"""

LEVEL_COLORS = {
    "NONE": "#161b22",
    "FIRST_QUARTILE": "#0e4429",
    "SECOND_QUARTILE": "#006d32",
    "THIRD_QUARTILE": "#26a641",
    "FOURTH_QUARTILE": "#39d353",
}


def fetch_calendar():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode(),
        headers={
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "github-actions",
        },
    )
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode())
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def build_svg(calendar):
    total = calendar["totalContributions"]
    weeks = calendar["weeks"]

    cell = 11
    gap = 3
    step = cell + gap
    pad_x = 18
    pad_y = 38
    width = pad_x * 2 + len(weeks) * step - gap
    height = pad_y + 7 * step - gap + 18

    tiles = []
    for w_idx, week in enumerate(weeks):
        for d_idx, day in enumerate(week["contributionDays"]):
            x = pad_x + w_idx * step
            y = pad_y + d_idx * step
            count = day["contributionCount"]
            level = day["contributionLevel"]
            color = LEVEL_COLORS.get(level, "#161b22")
            date = day["date"]

            # Minesweeper-style staggered reveal + pop delay
            seed = (w_idx * 13 + d_idx * 29 + (w_idx ^ d_idx) * 7) % 53
            delay = round(seed * 0.08, 2)

            if count > 0:
                tiles.append(
                    f'<g class="cell">'
                    f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="#21262d" stroke="#30363d" stroke-width="1" />'
                    f'<rect class="reveal-active" x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{color}" '
                    f'style="animation: msPop 6s steps(4, end) {delay}s infinite;">'
                    f"<title>{date}: {count} contributions</title></rect>"
                    f"</g>"
                )
            else:
                tiles.append(
                    f'<g class="cell">'
                    f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="#21262d" stroke="#30363d" stroke-width="1" />'
                    f'<rect class="reveal-empty" x="{x}" y="{y}" width="{cell}" height="{cell}" fill="#161b22" '
                    f'style="animation: msEmpty 6s steps(2, end) {delay}s infinite;">'
                    f"<title>{date}: 0 contributions</title></rect>"
                    f"</g>"
                )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" shape-rendering="crispEdges" role="img" aria-label="{USERNAME} Minesweeper pixel contribution calendar">
  <style>
    .bg {{ fill: #0d1117; stroke: #30363d; stroke-width: 1; }}
    .title {{ fill: #c9d1d9; font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; font-size: 13px; font-weight: 700; letter-spacing: 0.5px; }}
    .accent {{ fill: #39d353; }}
    .reveal-active, .reveal-empty {{ transform-box: fill-box; transform-origin: center; opacity: 0; }}
    @keyframes msPop {{
      0%, 8% {{ opacity: 0; transform: scale(0.4); }}
      14% {{ opacity: 1; transform: scale(1.25); }}
      20%, 85% {{ opacity: 1; transform: scale(1); }}
      95%, 100% {{ opacity: 0; transform: scale(0.4); }}
    }}
    @keyframes msEmpty {{
      0%, 8% {{ opacity: 0; }}
      16%, 85% {{ opacity: 1; }}
      95%, 100% {{ opacity: 0; }}
    }}
  </style>
  <rect class="bg" x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" />
  <text class="title" x="{pad_x}" y="23">
    [<tspan class="accent">{total}</tspan>] CONTRIBUTIONS · MINESWEEPER PIXEL GRID
  </text>
  {"".join(tiles)}
</svg>
"""
    return svg


def main():
    os.makedirs("dist", exist_ok=True)
    calendar = fetch_calendar()
    svg = build_svg(calendar)
    with open("dist/contributions-pop.svg", "w", encoding="utf-8") as f:
        f.write(svg)


if __name__ == "__main__":
    main()
