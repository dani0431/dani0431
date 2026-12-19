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

BG = "#0A0E19"
PANEL = "#0D1322"
CYAN = "#00F7FF"
VIOLET = "#8B5CF6"
MAGENTA = "#FF3CAC"
GREEN = "#3DFFA2"
TEXT = "#E6F1FF"
DIM = "#7D8DA6"
LINE = "#1C2742"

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
  <feGaussianBlur stdDeviation="4" result="b"/>
  <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<filter id="softglow" x="-50%" y="-50%" width="200%" height="200%">
  <feGaussianBlur stdDeviation="2" result="b"/>
  <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#00F7FF" stop-opacity="0.9"/>
  <stop offset="0.5" stop-color="#8B5CF6" stop-opacity="0.5"/>
  <stop offset="1" stop-color="#FF3CAC" stop-opacity="0.8"/>
</linearGradient>
<linearGradient id="brand" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#00F7FF"/>
  <stop offset="0.55" stop-color="#8B5CF6"/>
  <stop offset="1" stop-color="#FF3CAC"/>
</linearGradient>
<pattern id="grid" width="36" height="36" patternUnits="userSpaceOnUse">
  <path d="M36 0H0V36" fill="none" stroke="#1A2440" stroke-width="1"/>
</pattern>
"""


def panel(w: int, h: int, rx: int = 18, grid: bool = True) -> str:
    out = f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{rx}" fill="{BG}"/>'
    if grid:
        out += f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{rx}" fill="url(#grid)" opacity="0.55"/>'
    out += f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{rx}" fill="none" stroke="url(#edge)" stroke-width="1.5"/>'
    return out


def hud_corners(w: int, h: int, pad: int = 14, size: int = 22, color: str = CYAN) -> str:
    p, s = pad, size
    d = (
        f"M{p} {p + s}V{p}H{p + s} M{w - p - s} {p}H{w - p}V{p + s} "
        f"M{w - p} {h - p - s}V{h - p}H{w - p - s} M{p + s} {h - p}H{p}V{h - p - s}"
    )
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2" opacity="0.8"/>'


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
                color = CYAN if rnd.random() < 0.55 else VIOLET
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
        color = [CYAN, VIOLET, MAGENTA][p % 3]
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
        color = [CYAN, VIOLET, MAGENTA][c % 3] if c not in (0, cols - 1) else CYAN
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
    for text, color, dot in [("SYSTEM ONLINE", GREEN, True), ("LLMs · RAG · VISION · NLP", CYAN, False), ("ISLAMABAD · PK", VIOLET, False)]:
        c, cw = chip(x, 252, text, color, dot=dot)
        chips.append(c)
        x += cw + 12

    body = f"""
<defs>{GLOW}
  <radialGradient id="aura1" cx="0.15" cy="0.1" r="0.7"><stop offset="0" stop-color="#8B5CF6" stop-opacity="0.35"/><stop offset="1" stop-color="#8B5CF6" stop-opacity="0"/></radialGradient>
  <radialGradient id="aura2" cx="0.85" cy="0.9" r="0.6"><stop offset="0" stop-color="#00F7FF" stop-opacity="0.22"/><stop offset="1" stop-color="#00F7FF" stop-opacity="0"/></radialGradient>
  <linearGradient id="textfade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#0A0E19" stop-opacity="0.9"/><stop offset="0.5" stop-color="#0A0E19" stop-opacity="0.6"/><stop offset="0.66" stop-color="#0A0E19" stop-opacity="0"/></linearGradient>
  <linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#00F7FF" stop-opacity="0"/><stop offset="1" stop-color="#00F7FF" stop-opacity="0.09"/></linearGradient>
  <clipPath id="card"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18"/></clipPath>
  <linearGradient id="fadeL" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0.12"/><stop offset="0.55" stop-color="#fff" stop-opacity="0.3"/><stop offset="0.74" stop-color="#fff" stop-opacity="1"/></linearGradient>
  <mask id="netmask"><rect width="{w}" height="{h}" fill="url(#fadeL)"/></mask>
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
  .shine {{ animation: shine 6s ease-in-out infinite }}
  @keyframes shine {{ 0%,100% {{ opacity: 1 }} 50% {{ opacity: .78 }} }}
</style>
{panel(w, h, grid=False)}
<g clip-path="url(#card)">
  <rect width="{w}" height="{h}" fill="url(#aura1)"/>
  <rect width="{w}" height="{h}" fill="url(#aura2)"/>
  <g mask="url(#netmask)">{net}</g>
  <rect class="scan" x="0" y="0" width="{w}" height="90" fill="url(#scan)"/>
</g>
{hud_corners(w, h)}
<text x="{w - 40}" y="30" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}" letter-spacing="1">input → hidden layers → output</text>
<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18" fill="url(#textfade)"/>
<g class="rise" style="animation-delay:.1s">
  <text x="60" y="88" font-family="{MONO}" font-size="15" fill="{CYAN}" letter-spacing="4">&lt;/&gt; AGENTIC AI ENGINEER</text>
</g>
<g class="rise" style="animation-delay:.3s">
  <text x="58" y="164" font-family="{SANS}" font-weight="800" font-size="58" fill="{TEXT}" textLength="640" lengthAdjust="spacingAndGlyphs">MOHAMMAD DANIYAL</text>
</g>
<g class="rise" style="animation-delay:.5s">
  <rect x="60" y="186" width="56" height="3" rx="1.5" fill="{CYAN}"/>
  <rect x="122" y="186" width="18" height="3" rx="1.5" fill="{VIOLET}"/>
</g>
<g class="rise" style="animation-delay:.7s">
  <text x="60" y="226" font-family="{SANS}" font-size="19" fill="#A9B6CC">Designing autonomous multi-agent systems that plan, reason &amp; act.</text>
</g>
<g class="rise" style="animation-delay:.9s">{''.join(chips)}</g>
"""
    return svg(w, h, body, "Mohammad Daniyal — Agentic AI Engineer")


# -------------------------------------------------------------------------------------------- terminal
def terminal() -> str:
    w, h = 1200, 420
    cycle = 18.0
    lines = [
        [("$ ", GREEN), ("python", TEXT), (" -m daniyal.agents run ", DIM), ('--goal "ship intelligent products"', CYAN)],
        [("[orchestrator] ", VIOLET), ("▸ decomposing goal into 6 sub-tasks", TEXT), (" ......... ", DIM), ("ok", GREEN)],
        [("[planner]      ", CYAN), ("▸ drafting a LangGraph task graph", TEXT), (" ............ ", DIM), ("✓", GREEN)],
        [("[rag-memory]   ", MAGENTA), ("▸ retrieving context from vector store", TEXT), (" ....... ", DIM), ("✓", GREEN)],
        [("[vision]       ", CYAN), ("▸ reading images & floor plans", TEXT), (" ............... ", DIM), ("✓", GREEN)],
        [("[coder]        ", VIOLET), ("▸ FastAPI + Next.js + three.js", TEXT), (" ............... ", DIM), ("✓", GREEN)],
        [("[critic]       ", MAGENTA), ("▸ evaluating output against the goal", TEXT), (" ......... ", DIM), ("✓", GREEN)],
        [("✔ ", GREEN), ("mission complete", GREEN), ("  ·  ", DIM), ("human in the loop: ", DIM), ("approved", CYAN)],
    ]
    size = 17
    cw = size * MONO_W
    y0, step = 104, 36
    out = []
    clips = []
    t = 0.6
    for i, parts in enumerate(lines):
        y = y0 + i * step
        n = sum(len(p) for p, _ in parts)
        full = n * cw + 20
        dur = 1.4 if i == 0 else 0.9
        k0, k1 = t / cycle, (t + dur) / cycle
        clips.append(
            f'<clipPath id="l{i}"><rect x="36" y="{y - size - 4}" height="{size + 12}" width="0">'
            f'<animate attributeName="width" dur="{cycle}s" repeatCount="indefinite" calcMode="linear" '
            f'values="0;0;{full:.0f};{full:.0f};0" keyTimes="0;{k0:.3f};{k1:.3f};0.95;1"/></rect></clipPath>'
        )
        spans = "".join(f'<tspan fill="{c}">{e(p)}</tspan>' for p, c in parts)
        out.append(
            f'<text x="40" y="{y}" font-family="{MONO}" font-size="{size}" xml:space="preserve" '
            f'clip-path="url(#l{i})">{spans}</text>'
        )
        t += dur + (0.5 if i == 0 else 0.35)
    last_y = y0 + (len(lines) - 1) * step
    last_n = sum(len(p) for p, _ in lines[-1])
    kc = t / cycle
    cursor = (
        f'<rect x="{40 + last_n * cw + 6:.0f}" y="{last_y - size + 2}" width="10" height="{size + 2}" fill="{CYAN}" opacity="0">'
        f'<animate attributeName="opacity" dur="{cycle}s" repeatCount="indefinite" '
        f'values="0;0;1;0;1;0;1;0;1;0;0" keyTimes="0;{kc:.3f};{kc + 0.03:.3f};{kc + 0.07:.3f};{kc + 0.11:.3f};{kc + 0.15:.3f};'
        f'{kc + 0.19:.3f};{kc + 0.23:.3f};{min(kc + 0.27, 0.93):.3f};0.95;1"/></rect>'
    )
    # live side meter: agent load bars
    bars = []
    for i in range(6):
        x = 1010 + i * 26
        hgt = 40 + (i * 37) % 60
        bars.append(
            f'<rect x="{x}" y="{330 - hgt}" width="14" height="{hgt}" rx="3" fill="url(#bar)">'
            f'<animate attributeName="height" values="{hgt};{hgt * 0.4:.0f};{hgt}" dur="{1.6 + i * 0.3:.1f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="y" values="{330 - hgt};{330 - hgt * 0.4:.0f};{330 - hgt}" dur="{1.6 + i * 0.3:.1f}s" repeatCount="indefinite"/></rect>'
        )

    body = f"""
<defs>{GLOW}
  {''.join(clips)}
  <linearGradient id="bar" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#8B5CF6"/><stop offset="1" stop-color="#00F7FF"/></linearGradient>
</defs>
{panel(w, h, grid=False)}
<rect x="1" y="1" width="{w - 2}" height="50" rx="18" fill="{PANEL}"/>
<rect x="1" y="34" width="{w - 2}" height="17" fill="{PANEL}"/>
<line x1="1" y1="51" x2="{w - 1}" y2="51" stroke="{LINE}"/>
<circle cx="32" cy="26" r="7" fill="#FF5F57"/><circle cx="56" cy="26" r="7" fill="#FEBC2E"/><circle cx="80" cy="26" r="7" fill="#28C840"/>
<text x="{w / 2}" y="31" text-anchor="middle" font-family="{MONO}" font-size="14" fill="{DIM}">agent-runtime — orchestrator.py</text>
<text x="{w - 32}" y="31" text-anchor="end" font-family="{MONO}" font-size="12" fill="{GREEN}">● live</text>
{''.join(out)}
{cursor}
<g opacity="0.95">
  <text x="1010" y="160" font-family="{MONO}" font-size="12" fill="{DIM}" letter-spacing="1">AGENT LOAD</text>
  <line x1="1006" y1="334" x2="1166" y2="334" stroke="{LINE}"/>
  {''.join(bars)}
  <text x="1010" y="356" font-family="{MONO}" font-size="11" fill="{DIM}">pln rag vis cod crt gen</text>
</g>
"""
    return svg(w, h, body, "Agent runtime: an orchestrator coordinating planner, RAG, vision, coder and critic agents")


# --------------------------------------------------------------------------------------------- network
def network() -> str:
    w, h = 1200, 480
    cx, cy = 600, 255
    agents = [
        ("PLANNER", "LangGraph · task graphs", CYAN),
        ("RAG / MEMORY", "vector search · retrieval", VIOLET),
        ("VISION", "OpenCV · CNNs · CV", MAGENTA),
        ("LANGUAGE", "NLP · Transformers", CYAN),
        ("GENERATOR", "LLMs · GenAI · multimodal", VIOLET),
        ("CODER", "Python · C++ · TypeScript", MAGENTA),
        ("TOOLS", "FastAPI · REST · SQL", CYAN),
        ("CRITIC", "evals · checks · review", VIOLET),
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
  <radialGradient id="core" cx="0.4" cy="0.35" r="0.8"><stop offset="0" stop-color="#2A1B5E"/><stop offset="1" stop-color="#0B0F1D"/></radialGradient>
  <clipPath id="sg"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18"/></clipPath>
  <radialGradient id="halo" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#8B5CF6" stop-opacity="0.35"/><stop offset="1" stop-color="#8B5CF6" stop-opacity="0"/></radialGradient>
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
<text x="40" y="46" font-family="{MONO}" font-size="14" fill="{CYAN}" letter-spacing="3">// MULTI-AGENT SKILL GRAPH</text>
<text x="{w - 40}" y="46" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}">1 orchestrator · 8 specialist agents</text>
{''.join(edges)}
{''.join(packets)}
<circle class="halo" cx="{cx}" cy="{cy}" r="120" fill="url(#halo)"/>
<circle cx="{cx}" cy="{cy}" r="98" fill="none" stroke="{VIOLET}" stroke-opacity="0.6" stroke-dasharray="3 9" stroke-width="2">
  <animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="24s" repeatCount="indefinite"/></circle>
<circle cx="{cx}" cy="{cy}" r="82" fill="none" stroke="{CYAN}" stroke-opacity="0.7" stroke-dasharray="40 14 6 14" stroke-width="2">
  <animateTransform attributeName="transform" type="rotate" from="360 {cx} {cy}" to="0 {cx} {cy}" dur="14s" repeatCount="indefinite"/></circle>
<circle cx="{cx}" cy="{cy}" r="66" fill="url(#core)" stroke="url(#edge)" stroke-width="2" filter="url(#softglow)"/>
<text x="{cx}" y="{cy - 4}" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="14" fill="{TEXT}" letter-spacing="2">ORCHESTRATOR</text>
<text x="{cx}" y="{cy + 18}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{CYAN}" letter-spacing="2">LLM CORE</text>
{''.join(boxes)}
"""
    return svg(w, h, body, "Skill graph: an LLM orchestrator connected to planner, RAG, vision, language, generator, coder, tools and critic agents")


# ----------------------------------------------------------------------------------------------- cards
def card(i: int, title: str, status: str, status_color: str, desc: str, tags: list[str], cta: str) -> str:
    w, h = 600, 300
    lines = textwrap.wrap(desc, 60)[:3]
    desc_svg = "".join(
        f'<text x="34" y="{138 + n * 25}" font-family="{SANS}" font-size="16" fill="#A9B6CC">{e(line)}</text>'
        for n, line in enumerate(lines)
    )
    tag_svg, x = [], 34
    for t, color in zip(tags, [CYAN, VIOLET, MAGENTA, CYAN, VIOLET]):
        c, tw = chip(x, 236, t, color, size=12)
        tag_svg.append(c)
        x += tw + 8
    st, sw = chip(0, 0, status, status_color, size=11, dot=True)
    body = f"""
<defs>{GLOW}
  <linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#00F7FF" stop-opacity="0"/><stop offset="0.5" stop-color="#00F7FF" stop-opacity="0.95"/><stop offset="1" stop-color="#00F7FF" stop-opacity="0"/></linearGradient>
  <radialGradient id="aura" cx="0.95" cy="0" r="0.8"><stop offset="0" stop-color="#8B5CF6" stop-opacity="0.28"/><stop offset="1" stop-color="#8B5CF6" stop-opacity="0"/></radialGradient>
  <clipPath id="c"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18"/></clipPath>
  <linearGradient id="fadeR" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0.12"/><stop offset="0.6" stop-color="#fff" stop-opacity="0.3"/><stop offset="1" stop-color="#fff" stop-opacity="0.75"/></linearGradient>
  <mask id="nm"><rect width="{w}" height="{h}" fill="url(#fadeR)"/></mask>
</defs>
<style>
  .blink {{ animation: blink 1.2s steps(2,start) infinite }}
  @keyframes blink {{ to {{ visibility: hidden }} }}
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
<text x="{w - 30}" y="92" text-anchor="end" font-family="{SANS}" font-weight="800" font-size="84" fill="{TEXT}" fill-opacity="0.05">{i:02d}</text>
<polygon points="44,38 56,45 56,59 44,66 32,59 32,45" fill="none" stroke="{CYAN}" stroke-width="2" filter="url(#softglow)"/>
<circle cx="44" cy="52" r="3.5" fill="{CYAN}"/>
<text x="70" y="57" font-family="{MONO}" font-size="12" fill="{DIM}" letter-spacing="2">PROJECT_{i:02d}</text>
<g transform="translate({w - 34 - sw:.0f} 36)">{st}</g>
<text x="34" y="104" font-family="{SANS}" font-weight="800" font-size="25" fill="{TEXT}" letter-spacing="0.5">{e(title)}</text>
{desc_svg}
{''.join(tag_svg)}
<text x="{w - 32}" y="{h - 26}" text-anchor="end" font-family="{MONO}" font-size="13" fill="{CYAN}" letter-spacing="1">{e(cta)} ↗</text>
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
  <linearGradient id="ln" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#00F7FF" stop-opacity="0.8"/><stop offset="0.6" stop-color="#8B5CF6" stop-opacity="0.4"/><stop offset="1" stop-color="#8B5CF6" stop-opacity="0"/></linearGradient>
  <linearGradient id="gl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/><stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0.9"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>
</defs>
<polygon points="34,22 50,31 50,49 34,58 18,49 18,31" fill="{VIOLET}" fill-opacity="0.12" stroke="{CYAN}" stroke-width="2" filter="url(#softglow)"/>
<text x="34" y="45" text-anchor="middle" font-family="{MONO}" font-weight="700" font-size="13" fill="{CYAN}">{num:02d}</text>
<text x="68" y="48" font-family="{MONO}" font-size="18" fill="{VIOLET}">//</text>
<text x="{tx}" y="48" font-family="{MONO}" font-weight="700" font-size="{size}" fill="{TEXT}" letter-spacing="3">{e(title)}</text>
<rect x="{line_x:.0f}" y="40" width="{w - line_x - 20:.0f}" height="1.5" fill="url(#ln)"/>
<rect y="39" width="90" height="3.5" fill="url(#gl)" opacity="0.8">
  <animate attributeName="x" values="{line_x:.0f};{w - 120}" dur="3.2s" begin="-{num * 0.6:.1f}s" repeatCount="indefinite"/></rect>
<text x="{w - 20}" y="66" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}">{e(note)}</text>
"""
    return svg(w, h, body, title)


def footer() -> str:
    w, h = 1200, 150
    waves = []
    for k, (color, amp, per, dur) in enumerate([(CYAN, 18, 220, 6), (VIOLET, 26, 300, 8), (MAGENTA, 12, 160, 5)]):
        pts = " ".join(f"{x},{90 + amp * math.sin((x / per) * 2 * math.pi + k):.1f}" for x in range(-400, w + 401, 10))
        waves.append(
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-opacity="0.55" stroke-width="1.6">'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;{-per} 0" dur="{dur}s" repeatCount="indefinite"/></polyline>'
        )
    body = f"""
<defs>{GLOW}<clipPath id="c"><rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="18"/></clipPath></defs>
<style>.blink {{ animation: blink 1.1s steps(2,start) infinite }} @keyframes blink {{ to {{ visibility: hidden }} }}</style>
{panel(w, h, grid=False)}
<g clip-path="url(#c)" filter="url(#softglow)">{''.join(waves)}</g>
<text x="{w / 2}" y="44" text-anchor="middle" font-family="{MONO}" font-size="15" fill="{TEXT}" letter-spacing="4">// END OF TRANSMISSION</text>
<rect class="blink" x="{w / 2 + 196}" y="31" width="10" height="17" fill="{CYAN}"/>
<text x="{w / 2}" y="134" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{DIM}" letter-spacing="2">thanks for visiting · let's build something intelligent</text>
"""
    return svg(w, h, body, "End of transmission — thanks for visiting")


def pill(label: str, value: str, color: str, icon: str) -> str:
    """A slim dark status pill: icon, dim label, coloured value."""
    size = 13
    lw = len(label) * size * MONO_W
    vw = len(value) * size * MONO_W
    w = int(18 + 18 + 10 + lw + 14 + vw + 18)
    h = 36
    vx = 46 + lw + 14
    icons = {
        "globe": f'<circle cx="27" cy="18" r="7" fill="none" stroke="{color}" stroke-width="1.6"/><path d="M20 18H34M27 11C23.5 15 23.5 21 27 25M27 11C30.5 15 30.5 21 27 25" fill="none" stroke="{color}" stroke-width="1.3"/>',
        "pin": f'<path d="M27 26C27 26 21.5 20.5 21.5 16.5A5.5 5.5 0 0 1 32.5 16.5C32.5 20.5 27 26 27 26Z" fill="none" stroke="{color}" stroke-width="1.6"/><circle cx="27" cy="16.5" r="2" fill="{color}"/>',
        "chip": f'<rect x="21" y="12" width="12" height="12" rx="2" fill="none" stroke="{color}" stroke-width="1.6"/><path d="M24 9V12M30 9V12M24 24V27M30 24V27M18 15H21M18 21H21M33 15H36M33 21H36" stroke="{color}" stroke-width="1.3"/>',
    }
    body = f"""
<rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="{h / 2}" fill="{BG}" stroke="{color}" stroke-opacity="0.6" stroke-width="1.5"/>
{icons[icon]}
<text x="46" y="{h / 2 + 4.6}" font-family="{MONO}" font-size="{size}" fill="{DIM}" letter-spacing="0">{e(label)}</text>
<line x1="{46 + lw + 7:.0f}" y1="11" x2="{46 + lw + 7:.0f}" y2="25" stroke="{LINE}" stroke-width="1.5"/>
<text x="{vx:.0f}" y="{h / 2 + 4.6}" font-family="{MONO}" font-size="{size}" font-weight="700" fill="{color}">{e(value)}</text>
"""
    return svg(w, h, body, f"{label}: {value}")


PILLS = [
    ("portfolio", "PORTFOLIO", "mohammad-daniyal.vercel.app ↗", CYAN, "globe"),
    ("focus", "FOCUS", "Agentic AI · LLMs", VIOLET, "chip"),
    ("location", "BASED IN", "Islamabad, PK", MAGENTA, "pin"),
]

CARDS = [
    ("AI HOME PLANNER", "PRIVATE · DEMO ON REQUEST", VIOLET,
     "Twenty specialist LangGraph agents draft furnished CAD plans, elevations, MEP layouts and a walkable 3D home, then check it and export PDF & DXF.",
     ["LangGraph", "FastAPI", "Next.js", "three.js"], "PORTFOLIO"),
    ("AI-TECH BUSINESS ANALYZER", "LIVE", GREEN,
     "Upload sales, expenses, marketing and stock files to get interactive dashboards, AI-written insights and PDF / Excel reports.",
     ["Python", "PostgreSQL", "React", "LLM"], "LIVE DEMO"),
    ("BUSINESS ANALYSIS DASHBOARD", "OPEN SOURCE", CYAN,
     "Profiles any CSV or Excel file, sends a compact summary (never the raw data) to Claude for structured insights and charts it with Plotly.",
     ["Python", "Plotly", "Claude API"], "VIEW REPO"),
    ("MUSHROOM CLASSIFIER", "OPEN SOURCE", CYAN,
     "Machine-learning web app that helps foragers tell edible from poisonous mushrooms by their physical characteristics.",
     ["Python", "Machine Learning", "Jupyter"], "VIEW REPO"),
    ("REAL-TIME SIGNAL BOT", "OPEN SOURCE", CYAN,
     "Live WebSocket candle feed, a multi-indicator technical-analysis engine and UP / DOWN / WAIT signals with confidence on a live dashboard.",
     ["WebSockets", "Real-time", "Dashboard"], "VIEW REPO"),
    ("EXPLORE MORE", "ONLINE", GREEN,
     "Portfolio, case studies and new experiments in agentic AI, computer vision and generative models.",
     ["Portfolio", "Agentic AI", "Research"], "OPEN PORTFOLIO"),
]

SECTIONS = [
    ("identity", "IDENTITY", "whoami"),
    ("runtime", "AGENT_RUNTIME", "orchestrator.py · live"),
    ("skills", "SKILL_GRAPH", "how I build AI systems"),
    ("stack", "TECH_STACK", "tools of the trade"),
    ("projects", "MISSIONS", "selected projects"),
    ("telemetry", "TELEMETRY", "github stats · auto-updated"),
    ("activity", "ACTIVITY_STREAM", "contribution graph"),
]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "header.svg").write_text(header(), encoding="utf-8")
    (OUT / "agent-terminal.svg").write_text(terminal(), encoding="utf-8")
    (OUT / "skill-graph.svg").write_text(network(), encoding="utf-8")
    (OUT / "footer.svg").write_text(footer(), encoding="utf-8")
    for n, (slug, title, note) in enumerate(SECTIONS, 1):
        (OUT / f"section-{slug}.svg").write_text(section(n, title, note), encoding="utf-8")
    for slug, *args in PILLS:
        (OUT / f"pill-{slug}.svg").write_text(pill(*args), encoding="utf-8")
    for n, c in enumerate(CARDS, 1):
        (OUT / f"project-{n}.svg").write_text(card(n, *c), encoding="utf-8")
    print("wrote", len(list(OUT.glob("*.svg"))), "SVGs to", OUT)


if __name__ == "__main__":
    main()
