"""Render assets/stats.svg and assets/pizza.svg from the GitHub GraphQL API."""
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
      totalPullRequestContributions
      totalPullRequestReviewContributions
      totalIssueContributions
      totalRepositoryContributions
      restrictedContributionsCount
      commitContributionsByRepository(maxRepositories: 6) {
        repository { name }
        contributions { totalCount }
      }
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
        ("public repos", user["repositories"]["totalCount"]),
        ("public commits (12mo)", contrib["totalCommitContributions"]),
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
        f'<text x="90" y="27" font-size="13" fill="#8b949e">{USER}@workbench:~$ git summary --12mo</text>',
        '<text x="30" y="68" font-size="12" fill="#58a6ff">## NUMBERS</text>',
    ]
    for i, (label, value) in enumerate(rows):
        y = 94 + i * 26
        out.append(f'<text x="30" y="{y}" font-size="13" fill="#8b949e">{escape(label)}</text>')
        out.append(f'<text x="330" y="{y}" font-size="13" fill="#e6edf3" text-anchor="end" font-weight="bold">{value:,}</text>')

    out.append('<text x="430" y="68" font-size="12" fill="#58a6ff">## LANGUAGES (by bytes)</text>')
    for i, (name, frac, color) in enumerate(top_languages(repos)):
        y = 94 + i * 26
        out.append(f'<text x="430" y="{y}" font-size="13" fill="#e6edf3">{escape(name)}</text>')
        out.append(f'<rect x="570" y="{y - 11}" width="160" height="10" rx="5" fill="#21262d"/>')
        out.append(f'<rect x="570" y="{y - 11}" width="{max(frac * 160, 4):.0f}" height="10" rx="5" fill="{color}"/>')
        out.append(f'<text x="790" y="{y}" font-size="12" fill="#8b949e" text-anchor="end">{frac * 100:.0f}%</text>')

    out.append(f'<text x="30" y="258" font-size="12" fill="#58a6ff">## ACTIVITY (daily, last 26 weeks, {sum(recent):,} contributions)</text>')
    bar_w = 760 / len(recent)
    for i, count in enumerate(recent):
        h = 6 + 56 * count / peak if count else 3
        shade = "#238636" if count else "#21262d"
        out.append(f'<rect x="{30 + i * bar_w:.1f}" y="{328 - h:.0f}" width="{bar_w - 1.5:.1f}" height="{h:.0f}" rx="1.5" fill="{shade}"/>')

    out.append("</svg>")
    return "\n".join(out)


def render_pizza(user):
    c = user["contributionsCollection"]
    slices = [
        ("Private repos", c["restrictedContributionsCount"], "#f78166"),
        ("Public commits", c["totalCommitContributions"], "#3fb950"),
        ("Repos created", c["totalRepositoryContributions"], "#58a6ff"),
        ("Pull requests", c["totalPullRequestContributions"], "#d2a8ff"),
        ("Code reviews", c["totalPullRequestReviewContributions"], "#ffa657"),
        ("Issues", c["totalIssueContributions"], "#e3b341"),
    ]
    total = sum(v for _, v, _ in slices) or 1
    radius, circ, cx, cy = 85, 2 * 3.14159265 * 85, 180, 195

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="820" height="380" viewBox="0 0 820 380" '
        'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace">',
        '<rect width="820" height="380" rx="12" fill="#0d1117" stroke="#30363d"/>',
        '<text x="30" y="38" font-size="15" fill="#e6edf3" font-weight="bold">THE CONTRIBUTION PIZZA</text>',
        '<text x="30" y="58" font-size="12" fill="#8b949e">every slice of the last 12 months</text>',
        f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="#161b22" stroke-width="40"/>',
    ]
    offset = 0.0
    for _, value, color in slices:
        if not value:
            continue
        length = value / total * circ
        out.append(
            f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="{color}" stroke-width="40" '
            f'stroke-dasharray="{max(length - 2, 1):.2f} {circ:.2f}" stroke-dashoffset="{-offset:.2f}" '
            f'transform="rotate(-90 {cx} {cy})"/>'
        )
        offset += length
    out.append(f'<text x="{cx}" y="{cy + 2}" font-size="30" fill="#e6edf3" text-anchor="middle" font-weight="bold">{total:,}</text>')
    out.append(f'<text x="{cx}" y="{cy + 22}" font-size="11" fill="#8b949e" text-anchor="middle">contributions</text>')

    for i, (label, value, color) in enumerate(slices):
        y = 100 + i * 34
        out.append(f'<rect x="340" y="{y - 11}" width="14" height="14" rx="3" fill="{color}"/>')
        out.append(f'<text x="364" y="{y}" font-size="13" fill="#e6edf3">{escape(label)}</text>')
        note = " · the secret kitchen" if i == 0 else ""
        out.append(f'<text x="364" y="{y + 15}" font-size="11" fill="#8b949e">{value / total * 100:.1f}%{note}</text>')
        out.append(f'<text x="580" y="{y}" font-size="14" fill="#e6edf3" text-anchor="end" font-weight="bold">{value:,}</text>')

    out.append('<text x="620" y="100" font-size="12" fill="#58a6ff">TOP PUBLIC TOPPINGS</text>')
    repos = c["commitContributionsByRepository"][:5]
    top = max((r["contributions"]["totalCount"] for r in repos), default=1) or 1
    for i, repo in enumerate(repos):
        y = 128 + i * 44
        n = repo["contributions"]["totalCount"]
        name = escape(repo["repository"]["name"][:22])
        out.append(f'<text x="620" y="{y}" font-size="12" fill="#e6edf3">{name}</text>')
        out.append(f'<text x="790" y="{y}" font-size="12" fill="#8b949e" text-anchor="end">{n}</text>')
        out.append(f'<rect x="620" y="{y + 7}" width="170" height="6" rx="3" fill="#21262d"/>')
        out.append(f'<rect x="620" y="{y + 7}" width="{max(170 * n / top, 4):.0f}" height="6" rx="3" fill="#3fb950"/>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    data = fetch()
    with open("assets/stats.svg", "w") as f:
        f.write(render(data))
    with open("assets/pizza.svg", "w") as f:
        f.write(render_pizza(data))
