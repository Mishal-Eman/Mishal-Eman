"""Fills abduction_template.svg with your real GitHub contribution calendar."""
import json, os, sys, urllib.request
from pathlib import Path

USER = os.environ.get("GH_USER", "Mishal-Eman")
HERE = Path(__file__).resolve().parent
QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{contributionLevel weekday}}}}}}"""
FILL = {"FIRST_QUARTILE": "#9a7440", "SECOND_QUARTILE": "#c29a58",
        "THIRD_QUARTILE": "#d9b371", "FOURTH_QUARTILE": "#f6dfae"}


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


def draw(cal):
    cells = []
    for w, week in enumerate(cal["weeks"]):
        for day in week["contributionDays"]:
            pos = f'x="{76 + w * 13}" y="{156 + day["weekday"] * 13}" width="10" height="10" rx="2"'
            cells.append(f'<rect {pos} fill="#243a5c"/>')
            level = day["contributionLevel"]
            if level in FILL:  # only real contributions get beamed up
                cells.append(f'<rect {pos} fill="{FILL[level]}" class="c" style="animation-delay:{w * 0.15:.2f}s"/>')
    template = (HERE / "abduction_template.svg").read_text()
    return template.replace("{{SQUARES}}", "".join(cells)).replace("{{COUNT}}", str(cal["totalContributions"]))


if __name__ == "__main__":
    (HERE.parent / "assets" / "abduction.svg").write_text(draw(fetch()))
