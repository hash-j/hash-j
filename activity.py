"""Draws a year of contributions as 3D bars in SVG. Runs daily in GitHub Actions, standard library only."""
import datetime as dt, json, os, pathlib, urllib.request

USER = "hash-j"
OUT = pathlib.Path(__file__).parent / "assets"
FONT = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
# Each level is (top, front, side) so the bars look lit from above.
THEME = dict(bg=("#1a1411", "#0d0a09"), line="#3d2a1f", edge="#060403", muted="#c4b2a5", scan="#ff8a3d", wash=("#ec480b", .34),
             levels=[("#33261f", "#241a15", "#1a120e"), ("#8a3a10", "#64280a", "#481c06"), ("#cc5714", "#9a3f0d", "#702c08"),
                     ("#ff8a3d", "#dc5f17", "#a3430d"), ("#ffd0a6", "#ff9d59", "#dd6f27")])


def fetch():
    query = '{user(login:"%s"){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount weekday}}}}}}' % USER
    req = urllib.request.Request(
        "https://api.github.com/graphql", json.dumps({"query": query}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": USER})
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]


def level(count):
    return 0 if count == 0 else 1 if count <= 2 else 2 if count <= 5 else 3 if count <= 9 else 4


def draw(weeks, t):
    # Oblique projection: weeks run right, days come forward (down and left), bars rise up.
    width, height, x0, y0 = 840, 232, 66, 92
    sx, dx, dy, w, d = 14.2, -5.2, 11.5, 11.2, .8
    bars, months, last = [], [], None
    for i, week in enumerate(weeks):
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last and first.day <= 7 and i < len(weeks) - 2:
            months.append(f'<text x="{x0 + i * sx + 7 * dx:.0f}" y="{y0 + 7 * dy + 24:.0f}">{first:%b}</text>')
            last = first.month
    for day in range(7):  # back row first, so nearer bars cover farther ones
        for i, week in enumerate(weeks):
            for item in week["contributionDays"]:
                if item["weekday"] != day:
                    continue
                n = item["contributionCount"]
                top, front, side = t["levels"][level(n)]
                h = 3 if n == 0 else min(12 + n * 3.6, 58)
                x, y = x0 + i * sx + day * dx, y0 + day * dy
                fx, fy, ex, ey = x + dx * d, y + dy * d, dx * d, dy * d
                sides = (f'<path fill="{front}" d="M{fx:.1f} {fy - h:.1f}h{w}v{h:.1f}h-{w}z"/>'
                         f'<path fill="{side}" d="M{fx + w:.1f} {fy - h:.1f}l{-ex:.1f} {-ey:.1f}v{h:.1f}l{ex:.1f} {ey:.1f}z"/>')
                lid = f'fill="{top}" d="M{x:.1f} {y - h:.1f}h{w}l{ex:.1f} {ey:.1f}h-{w}z"/>'
                if n == 0:
                    bars.append(sides + "<path " + lid)
                else:
                    delay = f"animation-delay:{i / len(weeks) * 7 - 10:.2f}s"
                    bars.append(f'<g class="b" style="transform-origin:0 {fy:.1f}px;{delay}">{sides}</g>'
                                f'<path class="l" style="--h:{h * .8:.1f}px;{delay}" {lid}')
    span = len(weeks) * sx
    ax, ay = x0 - 4, y0 - 66
    return f'''<svg xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="none" viewBox="-10 -10 {width + 20} {height + 20}" width="{width + 20}" height="{height + 20}" role="img" aria-label="A year of GitHub contributions as 3D bars">
<style>
.b{{animation:grow 10s ease-out infinite}}
@keyframes grow{{0%,100%{{transform:scaleY(1)}}2%{{transform:scaleY(.2)}}12%{{transform:scaleY(1)}}}}
.l{{animation:lift 10s ease-out infinite}}
@keyframes lift{{0%,100%{{transform:translateY(0)}}2%{{transform:translateY(var(--h))}}12%{{transform:translateY(0)}}}}
.s{{animation:sweep 10s linear -10s infinite}}
@keyframes sweep{{0%{{transform:translateX(0);opacity:.55}}68%{{transform:translateX({span:.0f}px);opacity:.55}}71%,100%{{transform:translateX({span:.0f}px);opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.b,.l,.s{{animation:none}}.s{{opacity:0}}}}
text{{font:12px {FONT};fill:{t["muted"]}}}
</style>
<defs><linearGradient id="bg" x2="0" y2="1"><stop stop-color="{t["bg"][0]}"/><stop offset="1" stop-color="{t["bg"][1]}"/></linearGradient>
<radialGradient id="wash" cx=".95" cy=".1" r=".75"><stop stop-color="{t["wash"][0]}" stop-opacity="{t["wash"][1]}"/><stop offset="1" stop-color="{t["wash"][0]}" stop-opacity="0"/></radialGradient>
<linearGradient id="sc" x2="0" y2="1"><stop stop-color="{t["scan"]}" stop-opacity="0"/><stop offset="1" stop-color="{t["scan"]}" stop-opacity=".7"/></linearGradient></defs>
<rect x="-10" y="-10" width="{width + 20}" height="{height + 20}" fill="{t["bg"][1]}"/>
<rect x=".5" y="7" width="{width - 1}" height="{height - 8}" rx="12" fill="{t["edge"]}"/>
<rect x=".5" y=".5" width="{width - 1}" height="{height - 8}" rx="12" fill="url(#bg)" stroke="{t["line"]}"/>
<rect x="1" y="1" width="{width - 2}" height="{height - 9}" rx="11.5" fill="url(#wash)"/>
{"".join(bars)}
{"".join(months)}
<path class="s" fill="url(#sc)" d="M{ax} {ay}v66l{7 * dx:.1f} {7 * dy:.1f}v-66z"/>
</svg>
'''


if __name__ == "__main__":
    weeks = fetch()
    assert len(weeks) >= 52, "GitHub returned an incomplete year"
    (OUT / "activity.svg").write_text(draw(weeks, THEME), encoding="utf-8", newline="\n")
