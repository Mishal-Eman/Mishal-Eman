"""Redraws the live cards (terminal, activity, languages, stats, UFO) from your real GitHub data."""
import datetime as dt, json, math, os, sys, urllib.request
from html import escape
from pathlib import Path

USER = os.environ.get("GH_USER", "Mishal-Eman")
HERE = Path(__file__).resolve().parent
QUERY = """query($login:String!){user(login:$login){
followers{totalCount}
repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC){totalCount nodes{name isFork primaryLanguage{name}}}
contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionCount contributionLevel}}}}}}"""
LEVELS = ["FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
THEMES = {
    "dark": dict(card="#13263f", edge="#4a5a78", text="#f3e6d8", muted="#9fb0cc", head="#d9b371", accent="#f2a8cd", grid="#2a3e60",
                 series=["#d9689b", "#b08a2e", "#4f8fd0", "#3f9e72", "#9a7ad8"], empty="#161b22", cells=["#7a4a68", "#b86c92", "#f2a8cd", "#ffd9ec"]),
    "light": dict(card="#fbf4ec", edge="#d8c3ae", text="#13263f", muted="#6b6f80", head="#6b1220", accent="#a8306a", grid="#ead9c9",
                  series=["#c4457f", "#a87a14", "#2f74b5", "#27855a", "#7a58bd"], empty="#ebedf0", cells=["#f2b8d4", "#e07fae", "#c24b86", "#8c2358"]),
}


def fetch():
    if len(sys.argv) > 1:  # local test data
        return json.loads(Path(sys.argv[1]).read_text())
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        sys.exit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]


def card(w, h, t, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">'
            f'{body}</svg>\n')


def text(x, y, s, fill, size=13, anchor="start", bold=False):
    weight = ' font-weight="700"' if bold else ""
    return f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{weight}>{escape(str(s))}</text>'


def longest_streak(days):
    best = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        best = max(best, run)
    return best


def terminal(user, mode, t):
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    N = 72  # characters per line

    def line(y, parts):
        spans = "".join(f'<tspan fill="{c}">{escape(s)}</tspan>' for s, c in parts)
        length = sum(len(s) for s, _ in parts) * 7.5
        return f'<text x="264" y="{y}" font-family="{MONO}" font-size="12.5" xml:space="preserve" textLength="{length:.0f}" lengthAdjust="spacingAndGlyphs">{spans}</text>'

    def head(title):
        return [(title + " ", t["head"]), ("─" * (N - len(title) - 1), t["edge"])]

    def row(key, value):
        dots = "." * max(2, N - len(key) - len(value) - 5)
        return [(". ", t["muted"]), (key, t["accent"]), (": ", t["muted"]), (dots + " ", t["edge"]), (value, t["text"])]

    lines = [head("mishal@mothership"),
             row("Role", "Developer, UX/UI designer"), row("Studying", "Informatics, UM Surabaya"), row("Building", "CoderTutor"),
             None,
             row("Languages.Code", "JavaScript, TypeScript, Python"), row("Languages.Real", "English, Urdu, basic Bahasa"),
             row("Stack", "React, Node.js, Express, MongoDB"), row("Design", "Figma, Canva, user research"), row("Curious", "HCI, AI, EdTech, accessibility"),
             None, head("- Contact"),
             row("Email", "mishaleman.me@gmail.com"), row("Portfolio", "mishaleman.vercel.app"),
             None, head("- GitHub Stats"),
             row("Public repos", str(user["repositories"]["totalCount"])), row("Followers", str(user["followers"]["totalCount"])),
             row("Contributions (1 year)", str(cal["totalContributions"])), row("Longest streak", f"{longest_streak(days)} days")]
    body = (HERE / f"alien_{mode}.part").read_text()
    body += "".join(line(30 + i * 17, parts) for i, parts in enumerate(lines) if parts)
    return card(840, 372, t, body, f"Mishal Eman: developer and UX/UI designer. {cal['totalContributions']} contributions in the last year.")


def activity(user, t):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    step = 10 ** max(0, len(str(max(totals + [1]))) - 1)
    top = max(4, math.ceil(max(totals + [1]) / step) * step)
    X = lambda i: 56 + i * 756 / max(1, len(totals) - 1)
    Y = lambda v: 188 - v / top * 128
    body = text(24, 32, f"{cal['totalContributions']} contributions in the last year", t["head"], 15, bold=True)
    body += text(816, 32, "per week", t["muted"], 11, "end")
    for v in (0, top // 2, top):
        body += f'<path d="M56 {Y(v):.1f}H812" stroke="{t["grid"]}"/>' + text(46, Y(v) + 4, v, t["muted"], 11, "end")
    last = None
    for i, w in enumerate(weeks):
        month = w["contributionDays"][0]["date"][:7]
        if month != last and i and X(i) < 790:
            body += text(f"{X(i):.0f}", 208, dt.date.fromisoformat(month + "-01").strftime("%b"), t["muted"], 11)
        last = month
    path = "M" + "L".join(f"{X(i):.1f} {Y(v):.1f}" for i, v in enumerate(totals))
    body += f'<path d="{path}L812 188L56 188Z" fill="{t["series"][0]}" opacity=".22"/>'
    body += f'<path d="{path}" fill="none" stroke="{t["series"][0]}" stroke-width="2" stroke-linejoin="round"/>'
    return card(840, 224, t, body, f"Weekly contributions, {cal['totalContributions']} in the last year")


def languages(user, t):
    counts = {}
    for repo in user["repositories"]["nodes"]:
        lang = repo["primaryLanguage"]
        if lang and not repo["isFork"] and repo["name"].lower() != USER.lower():  # skip forks and this profile repo
            counts[lang["name"]] = counts.get(lang["name"], 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    if len(ranked) > 5:
        ranked = ranked[:4] + [("Other", sum(v for _, v in ranked[4:]))]
    total = sum(v for _, v in ranked) or 1
    body = text(24, 32, "Top languages by repo", t["head"], 15, bold=True)
    r, circ, off = 54, 2 * math.pi * 54, 0
    for i, (name, v) in enumerate(ranked):
        arc = circ * v / total
        gap = 2 if len(ranked) > 1 else 0
        body += (f'<circle cx="314" cy="128" r="{r}" fill="none" stroke="{t["series"][i]}" stroke-width="24" '
                 f'stroke-dasharray="{max(1, arc - gap):.1f} {circ:.1f}" stroke-dashoffset="{-off:.1f}" transform="rotate(-90 314 128)"/>')
        off += arc
        y = 70 + i * 26
        body += f'<rect x="24" y="{y - 10}" width="11" height="11" rx="2" fill="{t["series"][i]}"/>' + text(44, y, name, t["text"]) + text(205, y, v, t["muted"], 13, "end")
    body += text(314, 133, total, t["text"], 18, "middle", True)
    return card(414, 216, t, body, "Top languages: " + ", ".join(f"{n} {v} repos" for n, v in ranked))


def stats(user, t):
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    rows = [("Contributions (year)", cal["totalContributions"]), ("Active days", sum(1 for d in days if d["contributionCount"])),
            ("Longest streak", f"{longest_streak(days)} days"), ("Best day", max((d["contributionCount"] for d in days), default=0)),
            ("Public repos", user["repositories"]["totalCount"])]
    body = text(24, 32, "Stats", t["head"], 15, bold=True)
    for i, (k, v) in enumerate(rows):
        y = 68 + i * 29
        body += f'<circle cx="29" cy="{y - 4}" r="4" fill="{t["accent"]}"/>' + text(44, y, k, t["text"]) + text(390, y, v, t["accent"], 14, "end", True)
    return card(414, 216, t, body, ". ".join(f"{k}: {v}" for k, v in rows))


def abduction(user, mode, t):
    cal = user["contributionsCollection"]["contributionCalendar"]
    fill = dict(zip(LEVELS, t["cells"]))
    cells = []
    for w, week in enumerate(cal["weeks"]):
        for day in week["contributionDays"]:
            pos = f'x="{76 + w * 13}" y="{136 + day["weekday"] * 13}" width="10" height="10" rx="2"'
            cells.append(f'<rect {pos} fill="{t["empty"]}"/>')
            level = day["contributionLevel"]
            if level in fill:  # only real contributions get beamed up
                cells.append(f'<rect {pos} fill="{fill[level]}" class="c" style="animation-delay:{w * 0.15:.2f}s"/>')
    template = (HERE / f"abduction_{mode}.svg").read_text()
    return template.replace("{{SQUARES}}", "".join(cells)).replace("{{COUNT}}", str(cal["totalContributions"]))


if __name__ == "__main__":
    data = fetch()
    for mode, theme in THEMES.items():
        out = HERE.parent / "assets" / mode
        for name, svg in [("terminal", terminal(data, mode, theme)), ("activity", activity(data, theme)), ("languages", languages(data, theme)),
                          ("stats", stats(data, theme)), ("abduction", abduction(data, mode, theme))]:
            (out / f"{name}.svg").write_text(svg)
