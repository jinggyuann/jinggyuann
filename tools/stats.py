"""Draws assets/stats.svg. Run from the repo root.

    GH_TOKEN=... python3 tools/stats.py [login]

The first tile is live: total GitHub contributions, as anyone visiting the
profile sees them. Private work is counted because "Private contributions" is
switched on in the profile's contribution settings.

The other tiles are fixed numbers from the projects. Edit IMPACT when one changes.
"""
import datetime
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate as G

# (number, label). Labels fit up to about 16 letters.
IMPACT = [
    ("500", "CAMPERS TRACKED"),    # ICON Camp 2026 dashboard
    ("200+", "MEMBERS VERIFIED"),  # Whitehats verify bot
    ("100+", "JOBXY WORKERS"),     # Jobxy beta
]

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
    user(login: $login) {
        createdAt
        contributionsCollection(from: $from, to: $to) {
            contributionCalendar {
                totalContributions
            }
        }
    }
}
"""


def ask(login, start, end):
    body = json.dumps({"query": QUERY, "variables": {
        "login": login, "from": start.strftime("%Y-%m-%dT%H:%M:%SZ"), "to": end.strftime("%Y-%m-%dT%H:%M:%SZ")}})
    req = urllib.request.Request("https://api.github.com/graphql", data=body.encode(), headers={
        "Authorization": "bearer " + os.environ["GH_TOKEN"], "Content-Type": "application/json", "User-Agent": "profile-stats"})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    if data.get("errors") or not data.get("data", {}).get("user"):
        raise SystemExit("GitHub did not return the stats: %s" % json.dumps(data)[:300])
    return data["data"]["user"]


def main():
    login = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GITHUB_REPOSITORY_OWNER", "jinggyuann")
    now = datetime.datetime.utcnow()
    year_ago = now - datetime.timedelta(days=365)

    recent = ask(login, year_ago, now)
    calendar = recent["contributionsCollection"]["contributionCalendar"]
    past_year = calendar["totalContributions"]

    # GitHub answers one year at a time, so walk back to the year the account was made.
    total = past_year
    joined = datetime.datetime.strptime(recent["createdAt"], "%Y-%m-%dT%H:%M:%SZ")
    end = year_ago
    while end > joined:
        start = max(joined, end - datetime.timedelta(days=365))
        total += ask(login, start, end)["contributionsCollection"]["contributionCalendar"]["totalContributions"]
        end = start

    svg = G.stats([(total, "CONTRIBUTIONS")] + IMPACT)
    with open(os.path.join(ROOT, "assets", "stats.svg"), "w") as fh:
        fh.write(svg)
    print("total %d, past year %d" % (total, past_year))


if __name__ == "__main__":
    main()
