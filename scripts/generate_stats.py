"""Render assets/stats.svg: a model-card style stats panel from the GitHub GraphQL API."""
import json
import os
import urllib.request
from html import escape

USER = "shushantbk16"
QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        forkCount
        languages(first: 6, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount } }
      }
    }
  }
}
"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(req) as resp:
        payload = json.load(resp)
    if "errors" in payload:
        raise SystemExit(payload["errors"])
    return payload["data"]["user"]


def top_languages(repos, n=5):
    totals, colors = {}, {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            totals[name] = totals.get(name, 0) + edge["size"]
            colors[name] = edge["node"]["color"] or "#8b949e"
    grand = sum(totals.values()) or 1
    ranked = sorted(totals.items(), key=lambda kv: -kv[1])[:n]
    return [(name, size / grand, colors[name]) for name, size in ranked]


def render(user):
    repos = user["repositories"]["nodes"]
    contrib = user["contributionsCollection"]
    cal = contrib["contributionCalendar"]
    stars = sum(r["stargazerCount"] for r in repos)
    days = [d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]]
    recent = days[-182:]
    peak = max(recent) or 1

    rows = [
        ("params (public repos)", user["repositories"]["totalCount"]),
        ("training steps (commits, 12mo)", contrib["totalCommitContributions"]),
        ("languages in the mix", len({e["node"]["name"] for r in repos for e in r["languages"]["edges"]})),
        ("stars", stars),
        ("followers", user["followers"]["totalCount"]),
    ]

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="820" height="360" viewBox="0 0 820 360" '
        'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">',
        '<rect width="820" height="360" rx="12" fill="#0d1117" stroke="#30363d"/>',
        '<circle cx="24" cy="22" r="6" fill="#ff5f56"/><circle cx="44" cy="22" r="6" fill="#ffbd2e"/>'
        '<circle cx="64" cy="22" r="6" fill="#27c93f"/>',
        f'<text x="90" y="27" font-size="13" fill="#8b949e">{USER}@model-card:~$ ./eval --last 12mo</text>',
        '<text x="30" y="68" font-size="12" fill="#58a6ff">## TRAINING LOG</text>',
    ]
    for i, (label, value) in enumerate(rows):
        y = 94 + i * 26
        out.append(f'<text x="30" y="{y}" font-size="13" fill="#8b949e">{escape(label)}</text>')
        out.append(f'<text x="330" y="{y}" font-size="13" fill="#e6edf3" text-anchor="end" font-weight="bold">{value:,}</text>')

    out.append('<text x="430" y="68" font-size="12" fill="#58a6ff">## DATA MIXTURE (by bytes)</text>')
    for i, (name, frac, color) in enumerate(top_languages(repos)):
        y = 94 + i * 26
        out.append(f'<text x="430" y="{y}" font-size="13" fill="#e6edf3">{escape(name)}</text>')
        out.append(f'<rect x="540" y="{y - 11}" width="190" height="10" rx="5" fill="#21262d"/>')
        out.append(f'<rect x="540" y="{y - 11}" width="{max(frac * 190, 4):.0f}" height="10" rx="5" fill="{color}"/>')
        out.append(f'<text x="790" y="{y}" font-size="12" fill="#8b949e" text-anchor="end">{frac * 100:.0f}%</text>')

    out.append(f'<text x="30" y="258" font-size="12" fill="#58a6ff">## LOSS CURVE (daily activity, last 26 weeks, {sum(recent):,} contributions)</text>')
    bar_w = 760 / len(recent)
    for i, count in enumerate(recent):
        h = 6 + 56 * count / peak if count else 3
        shade = "#238636" if count else "#21262d"
        out.append(f'<rect x="{30 + i * bar_w:.1f}" y="{328 - h:.0f}" width="{bar_w - 1.5:.1f}" height="{h:.0f}" rx="1.5" fill="{shade}"/>')

    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    with open("assets/stats.svg", "w") as f:
        f.write(render(fetch()))
