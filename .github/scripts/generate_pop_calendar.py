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
    pad_y = 36
    width = pad_x * 2 + len(weeks) * step - gap
    height = pad_y + 7 * step - gap + 18

    rects = []
    for w_idx, week in enumerate(weeks):
        for d_idx, day in enumerate(week["contributionDays"]):
            x = pad_x + w_idx * step
            y = pad_y + d_idx * step
            count = day["contributionCount"]
            level = day["contributionLevel"]
            color = LEVEL_COLORS.get(level, "#161b22")
            date = day["date"]

            if count > 0:
                delay = round(((w_idx * 7 + d_idx) * 37 % 40) * 0.12, 2)
                dur = round(2.2 + ((w_idx + d_idx) % 5) * 0.35, 2)
                style = f'style="animation: pop {dur}s ease-in-out {delay}s infinite;"'
                cls = 'class="active"'
            else:
                style = ""
                cls = ""

            rects.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" '
                f'fill="{color}" {cls} {style}>'
                f"<title>{date}: {count} contributions</title></rect>"
            )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="{USERNAME} contribution calendar">
  <style>
    .bg {{ fill: #0d1117; stroke: #30363d; stroke-width: 1; }}
    .title {{ fill: #c9d1d9; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; font-size: 13px; font-weight: 600; }}
    .accent {{ fill: #39d353; }}
    .active {{ transform-box: fill-box; transform-origin: center; }}
    @keyframes pop {{
      0%, 100% {{ transform: scale(1); opacity: 0.9; }}
      50% {{ transform: scale(1.22); opacity: 1; }}
    }}
  </style>
  <rect class="bg" x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="10" />
  <text class="title" x="{pad_x}" y="22">
    <tspan class="accent">{total}</tspan> contributions in the last year
  </text>
  {"".join(rects)}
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
