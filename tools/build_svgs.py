"""Builds the animated SVG panels used by README.md into ../assets.

Run:  python tools/build_svgs.py

GitHub shows README images as plain <img>, so everything here is self-contained SVG: CSS keyframes
and SMIL animation only, no scripts, no web fonts (system font stacks), no external files.
"""

from __future__ import annotations

import math
import random
import textwrap
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets"

BG = "#0F1115"
PANEL = "#161920"
GOLD = "#C9A96E"  # champagne gold (primary accent)
STEEL = "#8FA3BF"  # soft steel blue
SAGE = "#9FB5A8"  # muted sage
GREEN = "#8DBF9A"
TEXT = "#EEEAE3"
DIM = "#8C929C"
LINE = "#262A33"

MONO = "'JetBrains Mono','Fira Code','Cascadia Code',Consolas,'Courier New',monospace"
SANS = "'Segoe UI','Inter','Helvetica Neue',Helvetica,Arial,sans-serif"
MONO_W = 0.6  # character width of the monospace stack, in em


def e(s: str) -> str:
    return escape(s, quote=True)


def svg(w: int, h: int, body: str, label: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{e(label)}">\n{body}\n</svg>\n'
    )


GLOW = """
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
  <feGaussianBlur stdDeviation="2.2" result="b"/>
  <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<filter id="softglow" x="-50%" y="-50%" width="200%" height="200%">
  <feGaussianBlur stdDeviation="1.1" result="b"/>
  <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#C9A96E" stop-opacity="0.9"/>
  <stop offset="0.5" stop-color="#8FA3BF" stop-opacity="0.5"/>
  <stop offset="1" stop-color="#9FB5A8" stop-opacity="0.8"/>
</linearGradient>
<linearGradient id="brand" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#C9A96E"/>
  <stop offset="0.55" stop-color="#8FA3BF"/>
  <stop offset="1" stop-color="#9FB5A8"/>
</linearGradient>
<pattern id="grid" width="36" height="36" patternUnits="userSpaceOnUse">
  <path d="M36 0H0V36" fill="none" stroke="#1D2027" stroke-width="1"/>
</pattern>
"""


def panel(w: int, h: int, rx: int = 18, grid: bool = True) -> str:
    out = f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{rx}" fill="{BG}"/>'
    if grid:
        out += f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{rx}" fill="url(#grid)" opacity="0.55"/>'
    out += f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{rx}" fill="none" stroke="url(#edge)" stroke-width="1.5"/>'
    return out


def hud_corners(w: int, h: int, pad: int = 14, size: int = 22, color: str = GOLD) -> str:
    p, s = pad, size
    d = (
        f"M{p} {p + s}V{p}H{p + s} M{w - p - s} {p}H{w - p}V{p + s} "
        f"M{w - p} {h - p - s}V{h - p}H{w - p - s} M{p + s} {h - p}H{p}V{h - p - s}"
    )
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2" opacity="0.8"/>'


def border_trace(w: float, h: float, rx: float = 18, color: str = GOLD, dur: float = 9, seg: float = 12,
                 delay: float = 0, width: float = 2, inset: float = 1) -> str:
    """A short glowing segment of light that travels around a rounded border."""
    return (
        f'<rect x="{inset}" y="{inset}" width="{w - 2 * inset}" height="{h - 2 * inset}" rx="{rx}" fill="none" '
        f'stroke="{color}" stroke-width="{width}" stroke-linecap="round" pathLength="100" '
        f'stroke-dasharray="{seg} {100 - seg}" filter="url(#softglow)" opacity="0.9">'
        f'<animate attributeName="stroke-dashoffset" values="0;-100" dur="{dur}s" begin="-{delay}s" '
        f'repeatCount="indefinite"/></rect>'
    )


def dust(x0: float, x1: float, y0: float, y1: float, n: int, seed: int, color: str = GOLD) -> str:
    """Tiny motes drifting upward and fading, like dust in a beam of light."""
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        dur = rnd.uniform(6, 11)
        rise = rnd.uniform(30, 70)
        start = rnd.uniform(0, dur)
        out.append(
            f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.uniform(0.8, 1.8):.1f}" fill="{color}" opacity="0">'
            f'<animate attributeName="cy" values="{y:.0f};{y - rise:.0f}" dur="{dur:.1f}s" begin="-{start:.1f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;0.75;0" dur="{dur:.1f}s" begin="-{start:.1f}s" repeatCount="indefinite"/></circle>'
        )
    return "".join(out)


def wipe(cid: str, x: float, y: float, w: float, h: float, dur: float, begin: float) -> str:
    """A clip path whose window opens left to right once, to write text in."""
    return (
        f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="0" height="{h}">'
        f'<animate attributeName="width" values="0;{w}" dur="{dur}s" begin="{begin}s" fill="freeze" '
        f'calcMode="spline" keyTimes="0;1" keySplines="0.45 0 0.2 1"/></rect></clipPath>'
    )


def neural_bg(
    x0: float, x1: float, y0: float, y1: float, layers: list[int], seed: int,
    edge_op: float = 1.0, pulses: int = 12, node_r: float = 4.2,
) -> str:
    """A layered neural network (input -> hidden -> output) with weighted links, nodes that fire
    in turn and signals propagating forward layer by layer."""
    rnd = random.Random(seed)
    cols = len(layers)
    pos = []
    for c, n in enumerate(layers):
        x = x0 + (x1 - x0) * c / (cols - 1)
        pos.append([(x + rnd.uniform(-6, 6), y0 + (y1 - y0) * (i + 0.5) / n + rnd.uniform(-5, 5)) for i in range(n)])
    links = []
    for c in range(cols - 1):
        for ax, ay in pos[c]:
            for bx, by in pos[c + 1]:
                wgt = rnd.random()
                if wgt < 0.3:
                    continue
                color = GOLD if rnd.random() < 0.55 else STEEL
                links.append(
                    f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{color}" '
                    f'stroke-opacity="{(0.04 + 0.2 * wgt) * edge_op:.3f}" stroke-width="{0.5 + 0.9 * wgt:.2f}"/>'
                )
    seg = 0.6
    cycle = (cols - 1) * seg + 1.6
    sig = []
    for p in range(pulses):
        idx = rnd.randrange(len(pos[0]))
        offset = rnd.uniform(0, cycle)
        color = [GOLD, STEEL, SAGE][p % 3]
        for c in range(cols - 1):
            nxt = rnd.randrange(len(pos[c + 1]))
            (ax, ay), (bx, by) = pos[c][idx], pos[c + 1][nxt]
            k0 = max(c * seg / cycle, 0.001)
            k1 = (c + 1) * seg / cycle
            sig.append(
                f'<circle r="2.3" fill="{color}" filter="url(#softglow)">'
                f'<animateMotion path="M{ax:.1f} {ay:.1f}L{bx:.1f} {by:.1f}" dur="{cycle:.2f}s" begin="-{offset:.2f}s" '
                f'repeatCount="indefinite" calcMode="linear" keyPoints="0;0;1;1" keyTimes="0;{k0:.3f};{k1:.3f};1"/>'
                f'<animate attributeName="opacity" dur="{cycle:.2f}s" begin="-{offset:.2f}s" repeatCount="indefinite" '
                f'values="0;0;1;1;0;0" keyTimes="0;{k0:.3f};{k0 + 0.002:.3f};{k1:.3f};{k1 + 0.002:.3f};1"/></circle>'
            )
            idx = nxt
    nodes = []
    for c, col in enumerate(pos):
        color = [GOLD, STEEL, SAGE][c % 3] if c not in (0, cols - 1) else GOLD
        for i, (x, y) in enumerate(col):
            nodes.append(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{node_r}" fill="{BG}" stroke="{color}" stroke-opacity="{0.55 * edge_op + 0.2:.2f}" stroke-width="1.3"/>'
                f'<circle class="fire" cx="{x:.1f}" cy="{y:.1f}" r="{node_r * 0.55:.1f}" fill="{color}" '
                f'style="animation-delay:{c * 0.35 + rnd.uniform(0, 0.25) - cycle:.2f}s;animation-duration:{cycle:.2f}s"/>'
            )
    style = (
        "<style>.fire { animation: fire 4s ease-in-out infinite; opacity: .25 }"
        "@keyframes fire { 0%,100% { opacity: .2 } 12% { opacity: 1 } 30% { opacity: .25 } }</style>"
    )
    return style + "".join(links) + "".join(sig) + "".join(nodes)


def chip(x: float, y: float, text: str, color: str, size: int = 13, dot: bool = False) -> tuple[str, float]:
    w = len(text) * size * MONO_W + 28 + (14 if dot else 0)
    out = (
        f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{size + 16}" rx="{(size + 16) / 2}" '
        f'fill="{color}" fill-opacity="0.08" stroke="{color}" stroke-opacity="0.55"/>'
    )
    tx = x + 14
    if dot:
        out += f'<circle class="blink" cx="{x + 15}" cy="{y + (size + 16) / 2}" r="4" fill="{color}" filter="url(#softglow)"/>'
        tx += 12
    out += (
        f'<text x="{tx}" y="{y + (size + 16) / 2 + size * 0.36}" font-family="{MONO}" font-size="{size}" '
        f'fill="{color}" letter-spacing="0.5">{e(text)}</text>'
    )
    return out, w


# ---------------------------------------------------------------------------------------------- header
def header() -> str:
    w, h = 1200, 320
    net = neural_bg(70, 1150, 40, 292, [4, 7, 9, 10, 10, 9, 10, 7, 4], seed=7, pulses=18)

    chips = []
    x = 60
    for text, color, dot in [("SYSTEM ONLINE", GREEN, True), ("LLMs · RAG · VISION · NLP", GOLD, False), ("ISLAMABAD · PK", STEEL, False)]:
        c, cw = chip(x, 252, text, color, dot=dot)
        chips.append(c)
        x += cw + 12

    body = f"""
<defs>{GLOW}
  <radialGradient id="aura1" cx="0.15" cy="0.1" r="0.7"><stop offset="0" stop-color="#8FA3BF" stop-opacity="0.35"/><stop offset="1" stop-color="#8FA3BF" stop-opacity="0"/></radialGradient>
  <radialGradient id="aura2" cx="0.85" cy="0.9" r="0.6"><stop offset="0" stop-color="#C9A96E" stop-opacity="0.22"/><stop offset="1" stop-color="#C9A96E" stop-opacity="0"/></radialGradient>
  <linearGradient id="textfade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0F1115" stop-opacity="0.9"/><stop offset="0.5" stop-color="#0F1115" stop-opacity="0.6"/><stop offset="0.66" stop-color="#0F1115" stop-opacity="0"/></linearGradient>
  <linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#C9A96E" stop-opacity="0"/><stop offset="1" stop-color="#C9A96E" stop-opacity="0.09"/></linearGradient>
  <clipPath id="card"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18"/></clipPath>
  <linearGradient id="fadeL" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0.12"/><stop offset="0.55" stop-color="#fff" stop-opacity="0.3"/><stop offset="0.74" stop-color="#fff" stop-opacity="1"/></linearGradient>
  <mask id="netmask"><rect width="{w}" height="{h}" fill="url(#fadeL)"/></mask>
  {wipe("namewipe", 50, 100, 680, 80, 1.4, 0.4)}
  {wipe("tagwipe", 56, 204, 660, 32, 1.8, 1.5)}
  <linearGradient id="glint" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/><stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.9"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>
</defs>
<style>
  .flow {{ stroke-dasharray: 4 9; animation: flow 3s linear infinite; opacity: .7 }}
  @keyframes flow {{ to {{ stroke-dashoffset: -26 }} }}
  .pulse {{ animation: pulse 2.6s ease-in-out infinite }}
  @keyframes pulse {{ 0%,100% {{ transform: scale(1); opacity:.9 }} 50% {{ transform: scale(1.7); opacity:.45 }} }}
  .blink {{ animation: blink 1.2s steps(2,start) infinite }}
  @keyframes blink {{ to {{ visibility: hidden }} }}
  .scan {{ animation: scan 5s linear infinite }}
  @keyframes scan {{ from {{ transform: translateY(-90px) }} to {{ transform: translateY({h}px) }} }}
  .rise {{ opacity: 0; animation: rise .9s ease-out forwards }}
  @keyframes rise {{ from {{ opacity:0; transform: translateY(12px) }} to {{ opacity:1; transform: none }} }}
  .grow {{ transform-box: fill-box; transform-origin: left; transform: scaleX(0); animation: grow .9s cubic-bezier(.4,0,.2,1) forwards }}
  @keyframes grow {{ to {{ transform: scaleX(1) }} }}
  .corners {{ animation: corners 4s ease-in-out infinite }}
  @keyframes corners {{ 0%,100% {{ opacity: 1 }} 50% {{ opacity: .45 }} }}
</style>
{panel(w, h, grid=False)}
<g clip-path="url(#card)">
  <rect width="{w}" height="{h}" fill="url(#aura1)"/>
  <rect width="{w}" height="{h}" fill="url(#aura2)"/>
  <g mask="url(#netmask)">{net}</g>
  <rect class="scan" x="0" y="0" width="{w}" height="90" fill="url(#scan)"/>
  {dust(560, 1180, 40, 320, 34, seed=5)}
</g>
<g class="corners">{hud_corners(w, h)}</g>
{border_trace(w, h, dur=11, seg=9)}
<text x="{w - 40}" y="30" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}" letter-spacing="1">input → hidden layers → output</text>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18" fill="url(#textfade)"/>
<g class="rise" style="animation-delay:.1s">
  <text x="60" y="88" font-family="{MONO}" font-size="15" fill="{GOLD}" letter-spacing="4">&lt;/&gt; AGENTIC AI ENGINEER</text>
</g>
<g clip-path="url(#namewipe)">
  <text x="58" y="164" font-family="{SANS}" font-weight="800" font-size="58" fill="{TEXT}" textLength="640" lengthAdjust="spacingAndGlyphs">MOHAMMAD DANIYAL</text>
</g>
<rect x="56" y="112" width="3" height="60" rx="1.5" fill="{GOLD}" opacity="0">
  <animate attributeName="x" values="56;704" dur="1.4s" begin="0.4s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.45 0 0.2 1"/>
  <animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.05;0.85;1" dur="1.9s" begin="0.4s" fill="freeze"/>
</rect>
<rect class="grow" style="animation-delay:1.5s" x="60" y="186" width="56" height="3" rx="1.5" fill="{GOLD}"/>
<rect class="grow" style="animation-delay:1.75s" x="122" y="186" width="18" height="3" rx="1.5" fill="{STEEL}"/>
<rect y="185" width="22" height="5" fill="url(#glint)" opacity="0.8">
  <animate attributeName="x" values="50;130;130" keyTimes="0;0.4;1" dur="4s" begin="2.6s" repeatCount="indefinite"/>
</rect>
<g clip-path="url(#tagwipe)">
  <text x="60" y="226" font-family="{SANS}" font-size="19" fill="#B4B8BF">Designing autonomous multi-agent systems that plan, reason &amp; act.</text>
</g>
<g class="rise" style="animation-delay:2.3s">{''.join(chips)}</g>
"""
    return svg(w, h, body, "Mohammad Daniyal — Agentic AI Engineer")


# --------------------------------------------------------------------------------------------- network
def network() -> str:
    w, h = 1200, 480
    cx, cy = 600, 255
    agents = [
        ("PLANNER", "LangGraph · task graphs", GOLD),
        ("RAG / MEMORY", "vector search · retrieval", STEEL),
        ("VISION", "OpenCV · CNNs · CV", SAGE),
        ("LANGUAGE", "NLP · Transformers", GOLD),
        ("GENERATOR", "LLMs · GenAI · multimodal", STEEL),
        ("CODER", "Python · C++ · TypeScript", SAGE),
        ("TOOLS", "FastAPI · REST · SQL", GOLD),
        ("CRITIC", "evals · checks · review", STEEL),
    ]
    edges, packets, boxes = [], [], []
    for k, (name, sub, color) in enumerate(agents):
        a = math.radians(-67.5 + 45 * k)
        x, y = cx + 430 * math.cos(a), cy + 170 * math.sin(a)
        path = f"M{cx} {cy}L{x:.1f} {y:.1f}"
        back = f"M{x:.1f} {y:.1f}L{cx} {cy}"
        edges.append(f'<path class="flow" d="{path}" stroke="{color}" stroke-opacity="0.45" stroke-width="1.4" fill="none"/>')
        packets.append(
            f'<circle r="3.2" fill="{color}" filter="url(#softglow)"><animateMotion dur="2.8s" begin="-{k * 0.35:.2f}s" repeatCount="indefinite" path="{path}"/></circle>'
            f'<circle r="2.4" fill="{TEXT}" opacity="0.8"><animateMotion dur="3.4s" begin="-{k * 0.5:.2f}s" repeatCount="indefinite" path="{back}"/></circle>'
        )
        bw, bh = 218, 60
        bx, by = x - bw / 2, y - bh / 2
        boxes.append(
            f'<g class="node" style="animation-delay:-{k * 0.4:.1f}s">'
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw}" height="{bh}" rx="12" fill="{PANEL}" stroke="{color}" stroke-opacity="0.75"/>'
            f'<circle cx="{bx + 22:.1f}" cy="{y:.1f}" r="6" fill="{color}" filter="url(#glow)"/>'
            f'<text x="{bx + 40:.1f}" y="{y - 4:.1f}" font-family="{SANS}" font-weight="700" font-size="15" fill="{TEXT}" letter-spacing="1">{e(name)}</text>'
            f'<text x="{bx + 40:.1f}" y="{y + 15:.1f}" font-family="{MONO}" font-size="11.5" fill="{DIM}">{e(sub)}</text>'
            f"</g>"
        )

    body = f"""
<defs>{GLOW}
  <radialGradient id="core" cx="0.4" cy="0.35" r="0.8"><stop offset="0" stop-color="#2A2620"/><stop offset="1" stop-color="#111318"/></radialGradient>
  <clipPath id="sg"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18"/></clipPath>
  <radialGradient id="halo" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#8FA3BF" stop-opacity="0.35"/><stop offset="1" stop-color="#8FA3BF" stop-opacity="0"/></radialGradient>
</defs>
<style>
  .flow {{ stroke-dasharray: 5 8; animation: flow 2.4s linear infinite }}
  @keyframes flow {{ to {{ stroke-dashoffset: -26 }} }}
  .node {{ animation: breathe 4s ease-in-out infinite }}
  @keyframes breathe {{ 0%,100% {{ opacity: 1 }} 50% {{ opacity: .82 }} }}
  .halo {{ animation: halo 3s ease-in-out infinite; transform-origin: {cx}px {cy}px }}
  @keyframes halo {{ 0%,100% {{ transform: scale(1); opacity: .9 }} 50% {{ transform: scale(1.18); opacity: .5 }} }}
</style>
{panel(w, h, grid=False)}
<g clip-path="url(#sg)" opacity="0.45">{neural_bg(40, 1160, 70, 450, [5, 8, 9, 9, 9, 9, 8, 5], seed=21, edge_op=0.7, pulses=8, node_r=3.2)}</g>
{hud_corners(w, h)}
{border_trace(w, h, dur=12, seg=8)}
<text x="40" y="46" font-family="{MONO}" font-size="14" fill="{GOLD}" letter-spacing="3">// MULTI-AGENT SKILL GRAPH</text>
<text x="{w - 40}" y="46" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}">1 orchestrator · 8 specialist agents</text>
{''.join(edges)}
{''.join(packets)}
<circle class="halo" cx="{cx}" cy="{cy}" r="120" fill="url(#halo)"/>
<circle cx="{cx}" cy="{cy}" r="98" fill="none" stroke="{STEEL}" stroke-opacity="0.6" stroke-dasharray="3 9" stroke-width="2">
  <animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="24s" repeatCount="indefinite"/></circle>
<circle cx="{cx}" cy="{cy}" r="82" fill="none" stroke="{GOLD}" stroke-opacity="0.7" stroke-dasharray="40 14 6 14" stroke-width="2">
  <animateTransform attributeName="transform" type="rotate" from="360 {cx} {cy}" to="0 {cx} {cy}" dur="14s" repeatCount="indefinite"/></circle>
<circle cx="{cx}" cy="{cy}" r="66" fill="url(#core)" stroke="url(#edge)" stroke-width="2" filter="url(#softglow)"/>
<text x="{cx}" y="{cy - 4}" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="14" fill="{TEXT}" letter-spacing="2">ORCHESTRATOR</text>
<text x="{cx}" y="{cy + 18}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{GOLD}" letter-spacing="2">LLM CORE</text>
{''.join(boxes)}
"""
    return svg(w, h, body, "Skill graph: an LLM orchestrator connected to planner, RAG, vision, language, generator, coder, tools and critic agents")


# ----------------------------------------------------------------------------------------------- cards
def card(i: int, title: str, status: str, status_color: str, desc: str, tags: list[str], cta: str) -> str:
    w, h = 600, 300
    lines = textwrap.wrap(desc, 60)[:3]
    desc_svg = "".join(
        f'<text x="34" y="{138 + n * 25}" font-family="{SANS}" font-size="16" fill="#B4B8BF">{e(line)}</text>'
        for n, line in enumerate(lines)
    )
    tag_svg, x = [], 34
    for t, color in zip(tags, [GOLD, STEEL, SAGE, GOLD, STEEL]):
        c, tw = chip(x, 236, t, color, size=12)
        tag_svg.append(c)
        x += tw + 8
    st, sw = chip(0, 0, status, status_color, size=11, dot=True)
    body = f"""
<defs>{GLOW}
  <linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#C9A96E" stop-opacity="0"/><stop offset="0.5" stop-color="#C9A96E" stop-opacity="0.95"/><stop offset="1" stop-color="#C9A96E" stop-opacity="0"/></linearGradient>
  <radialGradient id="aura" cx="0.95" cy="0" r="0.8"><stop offset="0" stop-color="#8FA3BF" stop-opacity="0.28"/><stop offset="1" stop-color="#8FA3BF" stop-opacity="0"/></radialGradient>
  <clipPath id="c"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18"/></clipPath>
  <linearGradient id="fadeR" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0.12"/><stop offset="0.6" stop-color="#fff" stop-opacity="0.3"/><stop offset="1" stop-color="#fff" stop-opacity="0.75"/></linearGradient>
  <mask id="nm"><rect width="{w}" height="{h}" fill="url(#fadeR)"/></mask>
</defs>
<style>
  .blink {{ animation: blink 1.2s steps(2,start) infinite }}
  @keyframes blink {{ to {{ visibility: hidden }} }}
  .rise {{ opacity: 0; animation: rise .8s ease-out forwards }}
  @keyframes rise {{ from {{ opacity:0; transform: translateY(10px) }} to {{ opacity:1; transform: none }} }}
  .nudge {{ animation: nudge 2.2s ease-in-out infinite }}
  @keyframes nudge {{ 0%,100% {{ transform: none }} 50% {{ transform: translate(3px,-3px) }} }}
  .float {{ animation: float 7s ease-in-out infinite }}
  @keyframes float {{ 0%,100% {{ transform: none }} 50% {{ transform: translateY(-6px) }} }}
</style>
{panel(w, h, grid=False)}
<g clip-path="url(#c)">
  <rect width="{w}" height="{h}" fill="url(#aura)"/>
  <g mask="url(#nm)">{neural_bg(40, 570, 26, 280, [3, 5, 6, 6, 5, 3], seed=100 + i, edge_op=0.8, pulses=5, node_r=3.4)}</g>
  <rect y="0" width="160" height="2.5" fill="url(#sweep)">
    <animate attributeName="x" values="-170;{w + 10}" dur="3.6s" begin="-{i * 0.7:.1f}s" repeatCount="indefinite"/></rect>
  <rect y="{h - 3}" width="160" height="2.5" fill="url(#sweep)">
    <animate attributeName="x" values="{w + 10};-170" dur="4.2s" begin="-{i * 0.9:.1f}s" repeatCount="indefinite"/></rect>
</g>
{border_trace(w, h, dur=10, seg=10, delay=i * 1.7)}
<text class="float" x="{w - 30}" y="92" text-anchor="end" font-family="{SANS}" font-weight="800" font-size="84" fill="{TEXT}" fill-opacity="0.05">{i:02d}</text>
<polygon points="44,38 56,45 56,59 44,66 32,59 32,45" fill="none" stroke="{GOLD}" stroke-width="2" filter="url(#softglow)">
  <animateTransform attributeName="transform" type="rotate" values="0 44 52;360 44 52" dur="14s" repeatCount="indefinite"/></polygon>
<circle cx="44" cy="52" r="3.5" fill="{GOLD}"><animate attributeName="r" values="3.5;5;3.5" dur="2.4s" repeatCount="indefinite"/></circle>
<text x="70" y="57" font-family="{MONO}" font-size="12" fill="{DIM}" letter-spacing="2">PROJECT_{i:02d}</text>
<g transform="translate({w - 34 - sw:.0f} 36)">{st}</g>
<g class="rise" style="animation-delay:.15s"><text x="34" y="104" font-family="{SANS}" font-weight="800" font-size="25" fill="{TEXT}" letter-spacing="0.5">{e(title)}</text></g>
<g class="rise" style="animation-delay:.35s">{desc_svg}</g>
<g class="rise" style="animation-delay:.55s">{''.join(tag_svg)}</g>
<text x="{w - 48}" y="{h - 26}" text-anchor="end" font-family="{MONO}" font-size="13" fill="{GOLD}" letter-spacing="1">{e(cta)}</text>
<g class="nudge"><text x="{w - 32}" y="{h - 26}" text-anchor="end" font-family="{MONO}" font-size="13" fill="{GOLD}">↗</text></g>
"""
    return svg(w, h, body, f"{title}: {desc}")


# --------------------------------------------------------------------------------------- section/footer
def section(num: int, title: str, note: str) -> str:
    w, h = 1200, 74
    size = 22
    tx = 118
    line_x = tx + len(title) * (size * MONO_W + 3) + 24
    body = f"""
<defs>{GLOW}
  <linearGradient id="ln" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#C9A96E" stop-opacity="0.8"/><stop offset="0.6" stop-color="#8FA3BF" stop-opacity="0.4"/><stop offset="1" stop-color="#8FA3BF" stop-opacity="0"/></linearGradient>
  <linearGradient id="gl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/><stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.9"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>
</defs>
<polygon points="34,22 50,31 50,49 34,58 18,49 18,31" fill="{STEEL}" fill-opacity="0.12" stroke="{GOLD}" stroke-opacity="0.45" stroke-width="2"/>
<polygon points="34,22 50,31 50,49 34,58 18,49 18,31" fill="none" stroke="{GOLD}" stroke-width="2.4" stroke-linecap="round" pathLength="100" stroke-dasharray="30 70" filter="url(#softglow)">
  <animate attributeName="stroke-dashoffset" values="0;-100" dur="3.5s" begin="-{num * 0.5:.1f}s" repeatCount="indefinite"/></polygon>
<text x="34" y="45" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="13" fill="{GOLD}">{num:02d}</text>
<text x="68" y="48" font-family="{MONO}" font-size="18" fill="{STEEL}">//</text>
<clipPath id="tw"><rect x="{tx - 4}" y="20" width="0" height="40"><animate attributeName="width" values="0;{line_x - tx:.0f}" dur="1s" begin="0.2s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.45 0 0.2 1"/></rect></clipPath>
<text x="{tx}" y="48" clip-path="url(#tw)" font-family="{MONO}" font-weight="700" font-size="{size}" fill="{TEXT}" letter-spacing="3">{e(title)}</text>
<rect x="{line_x:.0f}" y="40" width="{w - line_x - 20:.0f}" height="1.5" fill="url(#ln)"/>
<rect y="39" width="90" height="3.5" fill="url(#gl)" opacity="0.8">
  <animate attributeName="x" values="{line_x:.0f};{w - 120}" dur="3.2s" begin="-{num * 0.6:.1f}s" repeatCount="indefinite"/></rect>
<text x="{w - 20}" y="66" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}">{e(note)}</text>
"""
    return svg(w, h, body, title)


def pill(label: str, value: str, color: str, icon: str) -> str:
    """A slim dark status pill: icon, dim label, coloured value."""
    size = 13
    lw = len(label) * size * MONO_W
    vw = len(value) * size * MONO_W
    w = int(18 + 18 + 10 + lw + 14 + vw + 18)
    h = 36
    vx = 46 + lw + 14
    icons = {
        "globe": f'<circle cx="27" cy="18" r="7" fill="none" stroke="{color}" stroke-width="1.6"/><path d="M20 18H34" stroke="{color}" stroke-width="1.3"/>'
                 f'<ellipse cx="27" cy="18" rx="3.5" ry="7" fill="none" stroke="{color}" stroke-width="1.3">'
                 f'<animate attributeName="rx" values="3.5;0.4;3.5" dur="3s" repeatCount="indefinite"/></ellipse>',
        "pin": f'<g><path d="M27 26C27 26 21.5 20.5 21.5 16.5A5.5 5.5 0 0 1 32.5 16.5C32.5 20.5 27 26 27 26Z" fill="none" stroke="{color}" stroke-width="1.6"/><circle cx="27" cy="16.5" r="2" fill="{color}"/>'
               f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -2.5;0 0;0 0" keyTimes="0;0.25;0.5;1" dur="2.2s" repeatCount="indefinite"/></g>'
               f'<ellipse cx="27" cy="28.5" rx="3" ry="0.9" fill="{color}" opacity="0.35"/>',
        "chip": f'<rect x="21" y="12" width="12" height="12" rx="2" fill="none" stroke="{color}" stroke-width="1.6"/><path d="M24 9V12M30 9V12M24 24V27M30 24V27M18 15H21M18 21H21M33 15H36M33 21H36" stroke="{color}" stroke-width="1.3"/>'
                f'<rect x="24.5" y="15.5" width="5" height="5" rx="1" fill="{color}"><animate attributeName="opacity" values="0.2;1;0.2" dur="1.8s" repeatCount="indefinite"/></rect>',
    }
    body = f"""
<defs><filter id="softglow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1.1" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
<rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="{h / 2}" fill="{BG}" stroke="{color}" stroke-opacity="0.45" stroke-width="1.5"/>
{border_trace(w, h, rx=h / 2 - 0.5, color=color, dur=6, seg=14, width=1.6, inset=1)}
{icons[icon]}
<text x="46" y="{h / 2 + 4.6}" font-family="{MONO}" font-size="{size}" fill="{DIM}" letter-spacing="0">{e(label)}</text>
<line x1="{46 + lw + 7:.0f}" y1="11" x2="{46 + lw + 7:.0f}" y2="25" stroke="{LINE}" stroke-width="1.5"/>
<text x="{vx:.0f}" y="{h / 2 + 4.6}" font-family="{MONO}" font-size="{size}" font-weight="700" fill="{color}">{e(value)}</text>
"""
    return svg(w, h, body, f"{label}: {value}")


PILLS = [
    ("portfolio", "PORTFOLIO", "mohammad-daniyal.vercel.app ↗", GOLD, "globe"),
    ("focus", "FOCUS", "Agentic AI · LLMs", STEEL, "chip"),
    ("location", "BASED IN", "Islamabad, PK", SAGE, "pin"),
]

CARDS = [
    ("AI HOME PLANNER", "PRIVATE · DEMO ON REQUEST", STEEL,
     "Twenty specialist LangGraph agents draft furnished CAD plans, elevations, MEP layouts and a walkable 3D home, then check it and export PDF & DXF.",
     ["LangGraph", "FastAPI", "Next.js", "three.js"], "PORTFOLIO"),
    ("AI-TECH BUSINESS ANALYZER", "LIVE", GREEN,
     "Upload sales, expenses, marketing and stock files to get interactive dashboards, AI-written insights and PDF / Excel reports.",
     ["Python", "PostgreSQL", "React", "LLM"], "LIVE DEMO"),
    ("BUSINESS ANALYSIS DASHBOARD", "OPEN SOURCE", GOLD,
     "Profiles any CSV or Excel file, sends a compact summary (never the raw data) to Claude for structured insights and charts it with Plotly.",
     ["Python", "Plotly", "Claude API"], "VIEW REPO"),
    ("MUSHROOM CLASSIFIER", "OPEN SOURCE", GOLD,
     "Machine-learning web app that helps foragers tell edible from poisonous mushrooms by their physical characteristics.",
     ["Python", "Machine Learning", "Jupyter"], "VIEW REPO"),
    ("REAL-TIME SIGNAL BOT", "OPEN SOURCE", GOLD,
     "Live WebSocket candle feed, a multi-indicator technical-analysis engine and UP / DOWN / WAIT signals with confidence on a live dashboard.",
     ["WebSockets", "Real-time", "Dashboard"], "VIEW REPO"),
    ("EXPLORE MORE", "ONLINE", GREEN,
     "Portfolio, case studies and new experiments in agentic AI, computer vision and generative models.",
     ["Portfolio", "Agentic AI", "Research"], "OPEN PORTFOLIO"),
]

SECTIONS = [
    ("identity", "IDENTITY", "whoami"),
    ("skills", "SKILL_GRAPH", "how I build AI systems"),
    ("stack", "TECH_STACK", "tools of the trade"),
    ("projects", "MISSIONS", "selected projects"),
    ("telemetry", "TELEMETRY", "github stats · auto-updated"),
]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "header.svg").write_text(header(), encoding="utf-8")
    (OUT / "skill-graph.svg").write_text(network(), encoding="utf-8")
    for n, (slug, title, note) in enumerate(SECTIONS, 1):
        (OUT / f"section-{slug}.svg").write_text(section(n, title, note), encoding="utf-8")
    for slug, *args in PILLS:
        (OUT / f"pill-{slug}.svg").write_text(pill(*args), encoding="utf-8")
    for n, c in enumerate(CARDS, 1):
        (OUT / f"project-{n}.svg").write_text(card(n, *c), encoding="utf-8")
    print("wrote", len(list(OUT.glob("*.svg"))), "SVGs to", OUT)


if __name__ == "__main__":
    main()
