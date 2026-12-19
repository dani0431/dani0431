"""Builds the themed GitHub stats panels (assets/stats-overview.svg, assets/stats-activity.svg).

Run:  GITHUB_TOKEN=<token> python tools/build_stats.py

The .github/workflows/stats.yml Action runs this every day with the repository's own token, so
the numbers stay current. Only public repositories are read for languages and commit hours.
The brain network is drawn from a fixed seed, so a run only changes the files when the numbers do.
"""

from __future__ import annotations

import json
import math
import os
import random
import urllib.request
from datetime import date, datetime, timedelta, timezone

from build_svgs import (
    BG, DIM, GLOW, GOLD, LINE, MONO, OUT, SAGE, SANS, STEEL, TEXT, border_trace, e, hud_corners, panel, svg,
)

LOGIN = os.environ.get("PROFILE_LOGIN", "dani0431")
UTC_OFFSET = 5  # Pakistan Standard Time
HOT = "#E6C687"  # warm gold for firing neurons
SOFT = "#B4B8BF"
LANG_COLORS = [GOLD, STEEL, SAGE, "#B9968F", "#D8CBB0", "#6F7D91", "#A3A27A", "#8C929C"]


# ------------------------------------------------------------------------------------------- data
def gql(query: str, variables: dict | None = None) -> dict:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("Set GITHUB_TOKEN to read the GitHub API.")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-stats-builder"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.load(r)
    if out.get("errors"):
        raise SystemExit(f"GitHub API error: {out['errors']}")
    return out["data"]


def fetch() -> dict:
    u = gql(
        """query($login:String!){ user(login:$login){
          id
          repositories(ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false, first:100){
            totalCount
            nodes{ name stargazerCount defaultBranchRef{ name }
                   languages(first:10, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name } } } } }
          pullRequests{ totalCount }
          issues{ totalCount }
          contributionsCollection{ totalCommitContributions restrictedContributionsCount contributionYears }
          repositoriesContributedTo(first:1, includeUserRepositories:false,
            contributionTypes:[COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]){ totalCount }
        } }""",
        {"login": LOGIN},
    )["user"]
    repos = u["repositories"]["nodes"]

    # every contribution day since the first year with activity
    years = sorted(u["contributionsCollection"]["contributionYears"]) or [date.today().year]
    parts = []
    for y in years:
        parts.append(
            f'y{y}: contributionsCollection(from:"{y}-01-01T00:00:00Z", to:"{y}-12-31T23:59:59Z")'
            "{ contributionCalendar{ weeks{ contributionDays{ date contributionCount } } } }"
        )
    cal = gql(f'query{{ user(login:"{LOGIN}"){{ {" ".join(parts)} }} }}')["user"]
    days = {}
    for y in years:
        for w in cal[f"y{y}"]["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                days[d["date"]] = d["contributionCount"]

    # commit timestamps on the default branch of each public repo
    hours = [0] * 24
    with_branch = [r for r in repos if r["defaultBranchRef"]]
    if with_branch:
        parts = [
            f'r{i}: repository(owner:"{LOGIN}", name:{json.dumps(r["name"])}){{ defaultBranchRef{{ target{{ '
            f'... on Commit{{ history(first:100, author:{{id:"{u["id"]}"}}){{ nodes{{ authoredDate }} }} }} }} }} }}'
            for i, r in enumerate(with_branch)
        ]
        hist = gql("query{ " + " ".join(parts) + " }")
        for i in range(len(with_branch)):
            node = (hist.get(f"r{i}") or {}).get("defaultBranchRef") or {}
            for c in ((node.get("target") or {}).get("history") or {}).get("nodes", []):
                t = datetime.fromisoformat(c["authoredDate"].replace("Z", "+00:00"))
                hours[(t + timedelta(hours=UTC_OFFSET)).hour] += 1

    langs: dict[str, int] = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            langs[edge["node"]["name"]] = langs.get(edge["node"]["name"], 0) + edge["size"]

    cc = u["contributionsCollection"]
    return {
        "repos": u["repositories"]["totalCount"],
        "stars": sum(r["stargazerCount"] for r in repos),
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": u["pullRequests"]["totalCount"],
        "issues": u["issues"]["totalCount"],
        "contributed": u["repositoriesContributedTo"]["totalCount"],
        "days": days,
        "langs": sorted(langs.items(), key=lambda kv: -kv[1]),
        "hours": hours,
    }


def streaks(days: dict[str, int]) -> dict:
    today = datetime.now(timezone(timedelta(hours=UTC_OFFSET))).date()
    seq = sorted((date.fromisoformat(k), v) for k, v in days.items() if date.fromisoformat(k) <= today)
    total = sum(v for _, v in seq)
    first = next((d for d, v in seq if v), None)

    longest, run, run_start, best = 0, 0, None, (None, None)
    for d, v in seq:
        if v:
            run_start = d if run == 0 else run_start
            run += 1
            if run > longest:
                longest, best = run, (run_start, d)
        else:
            run = 0

    current, cur_range = 0, (None, None)
    counts = dict(seq)
    d = today if counts.get(today) else today - timedelta(days=1)
    end = d
    while counts.get(d):
        current += 1
        d -= timedelta(days=1)
    if current:
        cur_range = (d + timedelta(days=1), end)
    return {"total": total, "first": first, "current": current, "cur_range": cur_range,
            "longest": longest, "best": best}


def fmt_range(r: tuple) -> str:
    a, b = r
    if not a:
        return "—"
    f = lambda d: d.strftime("%b %-d") if os.name != "nt" else d.strftime("%b %#d")
    return f(a) if a == b else f"{f(a)} – {f(b)}"


# ------------------------------------------------------------------------------------------ brain
# Side view of a brain facing left, in a 100 × 68 unit box: frontal lobe on the left, the
# cerebellum as the bump at the back bottom.
OUTLINE = [
    (14, 50), (8, 42), (5, 32), (7, 22), (13, 13), (22, 7), (33, 3), (45, 1), (57, 1), (68, 3),
    (78, 8), (87, 15), (93, 24), (96, 34), (95, 43), (91, 50), (93, 55), (90, 61), (83, 65),
    (74, 66), (67, 63), (62, 60), (55, 61), (47, 64), (38, 65), (29, 63), (22, 59), (17, 55),
]


def chaikin(pts, rounds=3):
    for _ in range(rounds):
        out = []
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            out += [(0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]),
                    (0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1])]
        pts = out
    return pts


def inside(pt, poly) -> bool:
    x, y = pt
    hit = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def brain(x0: float, y0: float, scale: float, uid: str, seed: int = 11, animate: bool = True) -> str:
    """An original brain-shaped node network: steel-blue mesh, warm gold neurons firing inside."""
    rnd = random.Random(seed)
    poly = chaikin(OUTLINE)

    # rim nodes, evenly spaced along the outline
    rim, acc, step = [], 0.0, 2.9
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]
        seg = math.dist(p, q)
        while acc <= seg:
            t = acc / seg
            rim.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            acc += step
        acc -= seg

    # interior nodes by dart throwing
    pts = list(rim)
    d_min = 4.6
    for _ in range(9000):
        c = (rnd.uniform(4, 97), rnd.uniform(0, 67))
        if inside(c, poly) and all(math.dist(c, p) > d_min for p in pts):
            pts.append(c)
    n_rim = len(rim)

    # brain stem: two strands curving down from under the cerebrum
    stem = []
    for k in range(8):
        t = k / 7
        cx = 63 - 5 * t + rnd.uniform(-0.6, 0.6)
        cy = 61 + 22 * t
        stem += [(cx - 1.8, cy), (cx + 1.8, cy + 1.4)]
    s0 = len(pts)
    pts += stem

    # edges: nearest neighbours whose midpoint stays inside the brain
    edges = set()
    for i in range(s0):
        near = sorted((math.dist(pts[i], pts[j]), j) for j in range(s0) if j != i)[:4]
        for dist, j in near:
            mid = ((pts[i][0] + pts[j][0]) / 2, (pts[i][1] + pts[j][1]) / 2)
            if dist < 8.5 and (inside(mid, poly) or (i < n_rim and j < n_rim and dist < 3.5)):
                edges.add((min(i, j), max(i, j)))
    for i in range(n_rim):
        edges.add((min(i, (i + 1) % n_rim), max(i, (i + 1) % n_rim)))
    for k in range(0, len(stem) - 2, 2):
        a = s0 + k
        edges |= {(a, a + 1), (a, a + 2), (a + 1, a + 3), (a + 1, a + 2)}
    top = min(range(n_rim), key=lambda i: math.dist(rim[i], (62, 60.5)))
    edges |= {(top, s0), (top, s0 + 1)}

    # hubs: spread-out interior nodes that glow
    interior = [i for i in range(n_rim, s0) if min(math.dist(pts[i], r) for r in rim) > 6]
    hubs = [rnd.choice(interior)]
    while len(hubs) < 8:
        hubs.append(max(interior, key=lambda i: min(math.dist(pts[i], pts[h]) for h in hubs)))
    warm = [
        min(1.0, sum(math.exp(-(math.dist(p, pts[h]) ** 2) / 150) for h in hubs)) for p in pts
    ]

    def mix(t: float) -> str:
        a, b = STEEL.lstrip("#"), HOT.lstrip("#")
        ch = [round(int(a[k:k + 2], 16) * (1 - t) + int(b[k:k + 2], 16) * t) for k in (0, 2, 4)]
        return "#" + "".join(f"{c:02X}" for c in ch)

    X = lambda p: f"{x0 + p[0] * scale:.1f}"
    Y = lambda p: f"{y0 + p[1] * scale:.1f}"
    out = [f'<radialGradient id="{uid}hub"><stop offset="0" stop-color="{HOT}" stop-opacity="0.85"/>'
           f'<stop offset="0.35" stop-color="{GOLD}" stop-opacity="0.35"/>'
           f'<stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>']

    # ambient warm haze behind the core
    cx = sum(pts[h][0] for h in hubs) / len(hubs)
    cy = sum(pts[h][1] for h in hubs) / len(hubs)
    out.append(f'<ellipse cx="{X((cx, cy))}" cy="{Y((cx, cy))}" rx="{34 * scale:.0f}" ry="{22 * scale:.0f}" '
               f'fill="url(#{uid}hub)" opacity="0.35"/>')

    for i, j in sorted(edges):
        t = (warm[i] + warm[j]) / 2
        out.append(f'<line x1="{X(pts[i])}" y1="{Y(pts[i])}" x2="{X(pts[j])}" y2="{Y(pts[j])}" '
                   f'stroke="{mix(t)}" stroke-opacity="{0.28 + 0.4 * t:.2f}" stroke-width="{0.7 + 0.5 * t:.1f}"/>')
    tw = random.Random(seed + 1000)
    for i, p in enumerate(pts):
        r = (1.25 if i < n_rim else 1.5) * scale / 3.4
        twinkle = ""
        if animate and tw.random() < 0.28:
            d = tw.uniform(2.5, 5.5)
            twinkle = (f'<animate attributeName="fill" values="{BG};{mix(min(1, warm[i] + 0.5))};{BG}" dur="{d:.1f}s" '
                       f'begin="-{tw.uniform(0, d):.1f}s" repeatCount="indefinite"/>')
        out.append(f'<circle cx="{X(p)}" cy="{Y(p)}" r="{r:.1f}" fill="{BG}" stroke="{mix(warm[i])}" '
                   f'stroke-width="0.9" stroke-opacity="{0.6 + 0.4 * warm[i]:.2f}">{twinkle}</circle>')

    for k, h in enumerate(hubs):
        p = pts[h]
        pulse = (f'<animate attributeName="opacity" values="0.35;1;0.35" dur="3.2s" begin="{k * 0.4:.1f}s" '
                 f'repeatCount="indefinite"/>') if animate else ""
        out.append(f'<circle cx="{X(p)}" cy="{Y(p)}" r="{6.5 * scale:.0f}" fill="url(#{uid}hub)" opacity="0.7">{pulse}</circle>')
        out.append(f'<circle cx="{X(p)}" cy="{Y(p)}" r="{0.95 * scale:.1f}" fill="{HOT}"/>')

    if animate:
        nbr: dict[int, list[int]] = {}
        for i, j in edges:
            nbr.setdefault(i, []).append(j)
            nbr.setdefault(j, []).append(i)
        for k in range(14):
            cur = hubs[k % len(hubs)]
            path, seen = [cur], {cur}
            for _ in range(7):
                options = [n for n in nbr.get(cur, []) if n not in seen and n < s0]
                if not options:
                    break
                cur = rnd.choice(options)
                path.append(cur)
                seen.add(cur)
            if len(path) < 3:
                continue
            d = "M" + " L".join(f"{X(pts[i])} {Y(pts[i])}" for i in path)
            dur = 0.45 * (len(path) - 1)
            out.append(
                f'<circle r="{0.75 * scale:.1f}" fill="{HOT}" filter="url(#softglow)" opacity="0">'
                f'<animateMotion dur="{dur:.1f}s" begin="{k * 0.55:.2f}s" repeatCount="indefinite" path="{d}"/>'
                f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.15;0.8;1" dur="{dur:.1f}s" '
                f'begin="{k * 0.55:.2f}s" repeatCount="indefinite"/></circle>'
            )
    return "\n".join(out)


# ----------------------------------------------------------------------------------------- panels
def overview(s: dict) -> str:
    w, h = 1200, 430
    st = streaks(s["days"])
    rows = [
        ("Public repositories", s["repos"]),
        ("Stars earned", s["stars"]),
        ("Commits · last year", s["commits"]),
        ("Pull requests", s["prs"]),
        ("Issues opened", s["issues"]),
        ("Contributed to · last year", s["contributed"]),
    ]
    metric = []
    for k, (label, value) in enumerate(rows):
        y = 112 + k * 46
        metric.append(
            f'<g class="rise" style="animation-delay:{0.1 + k * 0.08:.2f}s">'
            f'<rect x="50" y="{y - 9}" width="6" height="6" rx="1" fill="{GOLD}" transform="rotate(45 53 {y - 6})"/>'
            f'<text x="70" y="{y}" font-family="{SANS}" font-size="17" fill="{SOFT}">{e(label)}</text>'
            f'<text x="364" y="{y + 1}" text-anchor="end" font-family="{SANS}" font-size="22" font-weight="700" fill="{TEXT}">{value:,}</text>'
            f'<line x1="50" y1="{y + 17}" x2="364" y2="{y + 17}" stroke="{LINE}" stroke-width="1"/></g>'
        )

    ring_r = 54
    circ = 2 * math.pi * ring_r
    frac = st["current"] / st["longest"] if st["longest"] else 0
    since = st["first"].strftime("%b %Y") if st["first"] else "—"
    right = f"""
<g class="rise" style="animation-delay:.3s">
  <circle cx="996" cy="150" r="{ring_r}" fill="none" stroke="{LINE}" stroke-width="7"/>
  <circle cx="996" cy="150" r="{ring_r}" fill="none" stroke="{GOLD}" stroke-width="7" stroke-linecap="round"
          stroke-dasharray="0 {circ:.1f}" transform="rotate(-90 996 150)">
    <animate attributeName="stroke-dasharray" values="0 {circ:.1f};{circ * frac:.1f} {circ:.1f}" dur="1.8s" begin="0.5s"
             fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.4 0 0.2 1"/></circle>
  <g><circle cx="996" cy="{150 - ring_r - 13}" r="2.6" fill="{HOT}" filter="url(#softglow)"/>
    <animateTransform attributeName="transform" type="rotate" values="0 996 150;360 996 150" dur="7s" repeatCount="indefinite"/></g>
  <text x="996" y="165" text-anchor="middle" font-family="{SANS}" font-size="44" font-weight="700" fill="{TEXT}">{st["current"]}</text>
  <text x="996" y="236" text-anchor="middle" font-family="{SANS}" font-size="17" font-weight="600" fill="{GOLD}">Current streak</text>
  <text x="996" y="258" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{DIM}">{e(fmt_range(st["cur_range"]))}</text>
</g>
<line x1="852" y1="290" x2="1140" y2="290" stroke="{LINE}" stroke-width="1"/>
<line x1="996" y1="306" x2="996" y2="380" stroke="{LINE}" stroke-width="1"/>
<g class="rise" style="animation-delay:.45s">
  <text x="924" y="336" text-anchor="middle" font-family="{SANS}" font-size="30" font-weight="700" fill="{TEXT}">{st["total"]:,}</text>
  <text x="924" y="360" text-anchor="middle" font-family="{SANS}" font-size="14" fill="{SOFT}">Total contributions</text>
  <text x="924" y="378" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{DIM}">since {e(since)}</text>
  <text x="1068" y="336" text-anchor="middle" font-family="{SANS}" font-size="30" font-weight="700" fill="{TEXT}">{st["longest"]}</text>
  <text x="1068" y="360" text-anchor="middle" font-family="{SANS}" font-size="14" fill="{SOFT}">Longest streak</text>
  <text x="1068" y="378" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{DIM}">{e(fmt_range(st["best"]))}</text>
</g>"""

    body = f"""
<defs>{GLOW}<clipPath id="card"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18"/></clipPath>
<radialGradient id="aura" cx="50%" cy="52%" r="38%"><stop offset="0" stop-color="{GOLD}" stop-opacity="0.10"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>
<clipPath id="brainzone"><rect x="404" y="60" width="412" height="350"/></clipPath>
<linearGradient id="vfade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="0.5" stop-color="#fff" stop-opacity="1"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<mask id="sweepmask"><rect x="404" y="60" width="412" height="350" fill="url(#vfade)"/></mask>
<linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{HOT}" stop-opacity="0"/><stop offset="0.5" stop-color="{HOT}" stop-opacity="0.16"/><stop offset="1" stop-color="{HOT}" stop-opacity="0"/></linearGradient></defs>
<style>
  .rise {{ opacity: 0; animation: rise .8s ease-out forwards; }}
  @keyframes rise {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}
  .vgrow {{ transform-box: fill-box; transform-origin: top; transform: scaleY(0); animation: vgrow 1s ease-out forwards; }}
  @keyframes vgrow {{ to {{ transform: scaleY(1); }} }}
  .aura {{ animation: aura 5s ease-in-out infinite; }}
  @keyframes aura {{ 0%,100% {{ opacity: 1; }} 50% {{ opacity: .55; }} }}
</style>
{panel(w, h, grid=False)}
<g clip-path="url(#card)"><rect class="aura" width="{w}" height="{h}" fill="url(#aura)"/></g>
{hud_corners(w, h)}
{border_trace(w, h, dur=12, seg=8)}
<text x="50" y="52" font-family="{MONO}" font-size="13" fill="{GOLD}" letter-spacing="3">// GITHUB_TELEMETRY</text>
<text x="{w - 50}" y="52" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}">auto-refreshed daily · @{e(LOGIN)}</text>
<g>{brain(424, 70, 3.55, "b1")}
  <animateTransform attributeName="transform" type="translate" values="0 0;0 -6;0 0" dur="7s" repeatCount="indefinite"
                    calcMode="spline" keyTimes="0;0.5;1" keySplines="0.45 0 0.55 1;0.45 0 0.55 1"/></g>
<g clip-path="url(#brainzone)" mask="url(#sweepmask)"><rect y="60" width="90" height="350" fill="url(#sweep)">
  <animate attributeName="x" values="330;830;830" keyTimes="0;0.6;1" dur="6s" begin="1s" repeatCount="indefinite"/></rect></g>
<line class="vgrow" style="animation-delay:.2s" x1="400" y1="96" x2="400" y2="390" stroke="{LINE}" stroke-width="1"/>
<line class="vgrow" style="animation-delay:.3s" x1="820" y1="96" x2="820" y2="390" stroke="{LINE}" stroke-width="1"/>
{''.join(metric)}
{right}
"""
    return svg(w, h, body, f"GitHub stats for @{LOGIN}: {st['total']} contributions, current streak {st['current']} days")


def activity(s: dict) -> str:
    w, h = 1200, 320
    langs = s["langs"][:7]
    other = sum(v for _, v in s["langs"][7:])
    if other:
        langs.append(("Other", other))
    total = sum(v for _, v in langs) or 1

    bar, x = [], 50.0
    for k, (name, v) in enumerate(langs):
        bw = 510 * v / total
        bar.append(f'<rect x="{x:.1f}" y="84" width="{bw:.1f}" height="12" fill="{LANG_COLORS[k % len(LANG_COLORS)]}"/>')
        x += bw
    legend = []
    for k, (name, v) in enumerate(langs):
        col, row = divmod(k, 4)
        lx, ly = 50 + col * 262, 140 + row * 38
        legend.append(
            f'<g class="rise" style="animation-delay:{0.15 + k * 0.06:.2f}s">'
            f'<circle cx="{lx + 6}" cy="{ly - 5}" r="5" fill="{LANG_COLORS[k % len(LANG_COLORS)]}"/>'
            f'<text x="{lx + 20}" y="{ly}" font-family="{SANS}" font-size="15" fill="{TEXT}">{e(name)}</text>'
            f'<text x="{lx + 238}" y="{ly}" text-anchor="end" font-family="{MONO}" font-size="13" fill="{DIM}">{100 * v / total:.1f}%</text></g>'
        )

    hours = s["hours"]
    peak = max(hours) or 1
    cx0, cw, base, top = 660, 494, 262, 92
    slot = cw / 24
    bars = []
    for hr, n in enumerate(hours):
        bx = cx0 + hr * slot + slot * 0.2
        bw = slot * 0.6
        if n:
            bh = (base - top) * n / peak
            bars.append(f'<rect class="bar" style="animation-delay:{0.2 + hr * 0.03:.2f}s" x="{bx:.1f}" y="{base - bh:.1f}" '
                        f'width="{bw:.1f}" height="{bh:.1f}" rx="2" fill="url(#barfill)"/>')
        else:
            bars.append(f'<rect x="{bx:.1f}" y="{base - 2}" width="{bw:.1f}" height="2" rx="1" fill="{LINE}"/>')
    ticks = "".join(
        f'<text x="{cx0 + t * slot + slot / 2:.1f}" y="{base + 22}" text-anchor="middle" font-family="{MONO}" '
        f'font-size="11" fill="{DIM}">{t:02d}</text>' for t in (0, 6, 12, 18, 23)
    )
    busiest = max(range(24), key=lambda i: hours[i])
    peak_note = f"peak · {busiest:02d}:00" if any(hours) else "no public commits yet"

    body = f"""
<defs>{GLOW}<clipPath id="card"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18"/></clipPath>
<clipPath id="langbar"><rect x="50" y="84" width="0" height="12" rx="6"><animate attributeName="width" values="0;510" dur="1.6s" begin="0.3s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.4 0 0.2 1"/></rect></clipPath>
<linearGradient id="glint" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/><stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.7"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>
<linearGradient id="barfill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{HOT}"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0.35"/></linearGradient></defs>
<style>
  .rise {{ opacity: 0; animation: rise .8s ease-out forwards; }}
  @keyframes rise {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}
  .bar {{ transform-box: fill-box; transform-origin: bottom; transform: scaleY(0); animation: grow 1s ease-out forwards; }}
  @keyframes grow {{ to {{ transform: scaleY(1); }} }}
</style>
{panel(w, h, grid=False)}
<g clip-path="url(#card)" opacity="0.13">{brain(430, 34, 3.4, "b2", seed=23, animate=False)}</g>
{hud_corners(w, h)}
{border_trace(w, h, dur=12, seg=8, delay=6)}
<text x="50" y="52" font-family="{MONO}" font-size="13" fill="{GOLD}" letter-spacing="3">// LANGUAGES</text>
<text x="560" y="52" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}">public repos · by code size</text>
<g clip-path="url(#langbar)">{''.join(bar)}
  <rect y="84" width="60" height="12" fill="url(#glint)"><animate attributeName="x" values="-60;570;570" keyTimes="0;0.5;1" dur="5s" begin="2s" repeatCount="indefinite"/></rect></g>
{''.join(legend)}
<line x1="610" y1="80" x2="610" y2="280" stroke="{LINE}" stroke-width="1"/>
<text x="660" y="52" font-family="{MONO}" font-size="13" fill="{GOLD}" letter-spacing="3">// COMMIT_HOURS</text>
<text x="{w - 50}" y="52" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}">Pakistan time (UTC+5) · {peak_note}</text>
<line x1="{cx0}" y1="{base}" x2="{cx0 + cw}" y2="{base}" stroke="{LINE}" stroke-width="1"/>
<rect y="{base - 1}" width="50" height="2.5" fill="url(#glint)"><animate attributeName="x" values="{cx0 - 50};{cx0 + cw};{cx0 + cw}" keyTimes="0;0.55;1" dur="4.5s" begin="1.5s" repeatCount="indefinite"/></rect>
{''.join(bars)}
{ticks}
"""
    top_lang = langs[0][0] if langs else "—"
    return svg(w, h, body, f"Languages (top: {top_lang}) and commit hours for @{LOGIN}")


def main() -> None:
    s = fetch()
    OUT.mkdir(exist_ok=True)
    (OUT / "stats-overview.svg").write_text(overview(s), encoding="utf-8")
    (OUT / "stats-activity.svg").write_text(activity(s), encoding="utf-8")
    print("wrote stats-overview.svg and stats-activity.svg")


if __name__ == "__main__":
    main()
