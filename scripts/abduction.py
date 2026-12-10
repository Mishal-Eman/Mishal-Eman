"""Fills abduction_template.svg with your real GitHub contribution calendar."""
import json, os, sys, urllib.request
from pathlib import Path

USER = os.environ.get("GH_USER", "Mishal-Eman")
HERE = Path(__file__).resolve().parent
QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{contributionLevel weekday}}}}}}"""
LEVELS = ["FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]
THEMES = {  # empty square colour, then the four contribution colours
    "dark": ("#1d2740", ["#7a4a68", "#b86c92", "#f2a8cd", "#ffd9ec"]),
    "light": ("#ecdfd3", ["#f2b8d4", "#e07fae", "#c24b86", "#8c2358"]),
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
    return body["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def draw(cal, mode):
    empty, shades = THEMES[mode]
    fill = dict(zip(LEVELS, shades))
    cells = []
    for w, week in enumerate(cal["weeks"]):
        for day in week["contributionDays"]:
            pos = f'x="{76 + w * 13}" y="{136 + day["weekday"] * 13}" width="10" height="10" rx="2"'
            cells.append(f'<rect {pos} fill="{empty}"/>')
            level = day["contributionLevel"]
            if level in fill:  # only real contributions get beamed up
                cells.append(f'<rect {pos} fill="{fill[level]}" class="c" style="animation-delay:{w * 0.15:.2f}s"/>')
    template = (HERE / f"abduction_{mode}.svg").read_text()
    return template.replace("{{SQUARES}}", "".join(cells)).replace("{{COUNT}}", str(cal["totalContributions"]))


if __name__ == "__main__":
    calendar = fetch()
    for mode in THEMES:
        (HERE.parent / "assets" / mode / "abduction.svg").write_text(draw(calendar, mode))
