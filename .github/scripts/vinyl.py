import math
import sys
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))

from activity import (
    BG, COL, DIM, INK, INK2, META, OUT, PAD, RULE, SANS, STROKE, W,
    Metric, fmt, load, stats, woff2,
)

R_DISC = 125
R_OUT = 114
R_IN = 52
R_LABEL = 44
TURNS = 6.25


def spiral_point(cx, cy, t, r_out=R_OUT, r_in=R_IN):
    r = r_out - t * (r_out - r_in)
    a = t * TURNS * 2 * math.pi - math.pi / 2
    return r, a, cx + r * math.cos(a), cy + r * math.sin(a)


def render(data):
    days = data["days"]
    total = data["total"]
    active, streak = stats(days)
    langs = sorted(data["languages"].items(), key=lambda kv: kv[1], reverse=True)
    lang_total = sum(v for _, v in langs) or 1
    top = langs[:5]
    rest = sum(v for _, v in langs[5:])
    tracks = [(n, v / lang_total) for n, v in top]
    if rest:
        tracks.append(("Other", rest / lang_total))

    first = date.fromisoformat(days[0][0])
    last = date.fromisoformat(days[-1][0])
    period = f"{first.strftime('%b %Y')} — {last.strftime('%b %Y')}"
    credits = f"{fmt(active)} active days · {fmt(streak)}-day best streak"
    subtitle = "Side A · Languages"
    caption = "One groove mark per day, from the edge inward"
    text = ("Activity" + period + credits + subtitle + caption + fmt(total) + "contributions"
            + "".join(n for n, _ in tracks) + "AB0123456789%·—,")
    font = woff2(text)
    m400 = Metric(400)
    m500 = Metric(500)

    top_y = 40
    cx = COL + R_DISC
    cy = top_y + R_DISC
    n = len(days)
    peak = max((c for _, c in days), default=1) or 1

    groove = []
    steps = int(TURNS * 160)
    for k in range(steps + 1):
        _, _, x, y = spiral_point(cx, cy, k / steps)
        groove.append(f"{x:.2f},{y:.2f}")

    ticks = []
    for i, (_, c) in enumerate(days):
        if c <= 0:
            continue
        t = (i + 0.5) / n
        r, a, _, _ = spiral_point(cx, cy, t)
        length = 1.6 + 6.0 * math.sqrt(c / peak)
        r0, r1 = r - length / 2, r + length / 2
        x0, y0 = cx + r0 * math.cos(a), cy + r0 * math.sin(a)
        x1, y1 = cx + r1 * math.cos(a), cy + r1 * math.sin(a)
        strong = c >= peak * 0.45
        color = INK if i == n - 1 else (INK2 if strong else "#6E7370")
        width = 1.5 if strong else 1.1
        ticks.append(f'<line x1="{x0:.2f}" y1="{y0:.2f}" x2="{x1:.2f}" y2="{y1:.2f}" stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>')

    _, a_now, sx, sy = spiral_point(cx, cy, (n - 0.5) / n)
    pivot_x, pivot_y = cx + R_DISC + 34, cy - R_DISC + 26
    elbow_x, elbow_y = sx + 30 + (pivot_x - sx - 30) * .18, sy - 6 + (pivot_y - sy + 6) * .18

    parts = []
    parts.append(f'<text class="sec" x="{PAD}" y="62">Activity</text>')

    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{R_DISC}" fill="#050606" stroke="#1F2422"/>')
    parts.append('<g class="spin">')
    for r in (R_DISC - 3, R_DISC - 6, R_DISC - 8.5):
        parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" stroke="#151917" stroke-width=".6"/>')
    parts.append(f'<polyline points="{" ".join(groove)}" stroke="#1A1F1D" stroke-width=".7"/>')
    parts.extend(ticks)
    parts.append("</g>")
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{R_DISC}" fill="url(#sheen)" clip-path="url(#disc)"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{R_LABEL + 4}" fill="#050606"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{R_LABEL}" fill="#121614" stroke="#262C29"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{R_LABEL - 6}" stroke="#1E2321" stroke-width=".6"/>')
    num = fmt(total)
    parts.append(f'<text class="lnum" x="{cx}" y="{cy + 1}" text-anchor="middle">{num}</text>')
    parts.append(f'<text class="lsub" x="{cx}" y="{cy + 16}" text-anchor="middle">contributions</text>')

    parts.append('<g class="arm">')
    parts.append(f'<circle cx="{pivot_x}" cy="{pivot_y}" r="9" fill="#0E1210" stroke="#2C322F"/>')
    parts.append(f'<circle cx="{pivot_x}" cy="{pivot_y}" r="3" fill="#3A403D"/>')
    parts.append(f'<polyline points="{pivot_x},{pivot_y} {elbow_x},{elbow_y} {sx + 9:.2f},{sy:.2f}" stroke="#8E928F" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"/>')
    ang = math.degrees(math.atan2(sy - elbow_y, sx + 9 - elbow_x))
    parts.append(f'<rect x="{sx - 2:.2f}" y="{sy - 3.5:.2f}" width="15" height="7" rx="1.5" fill="#B9B5AE" transform="rotate({ang + 180:.1f} {sx + 5.5:.2f} {sy:.2f})"/>')
    parts.append(f'<circle cx="{sx:.2f}" cy="{sy:.2f}" r="1.6" fill="{INK}"/>')
    parts.append("</g>")

    parts.append(f'<text class="cap" x="{COL}" y="{cy + R_DISC + 28}">{escape(caption)}</text>')

    tx = COL + 2 * R_DISC + 64
    rx = W - PAD
    y = top_y + 28
    parts.append(f'<text class="title" x="{tx}" y="{y}">{escape(period)}</text>')
    parts.append(f'<text class="sub" x="{tx}" y="{y + 22}">{escape(subtitle)}</text>')
    y += 62
    parts.append(f'<rect x="{tx}" y="{y - 22}" width="{rx - tx}" height="1" fill="{RULE}"/>')
    for i, (name, share) in enumerate(tracks):
        label = f"A{i + 1}"
        pct = f"{round(share * 100)}%"
        parts.append(f'<g class="fade" style="animation-delay:{0.5 + i * 0.08:.2f}s">')
        parts.append(f'<text class="no" x="{tx}" y="{y}">{label}</text>')
        parts.append(f'<text class="trk" x="{tx + 34}" y="{y}">{escape(name)}</text>')
        parts.append(f'<text class="pct" x="{rx}" y="{y}" text-anchor="end">{pct}</text>')
        lx0 = tx + 34 + m500.width(name, 14) + 10
        lx1 = rx - m400.width(pct, 13) - 10
        parts.append(f'<line x1="{lx0:.2f}" y1="{y - 4}" x2="{lx1:.2f}" y2="{y - 4}" stroke="#2C322F" stroke-dasharray="1 4" stroke-linecap="round"/>')
        parts.append("</g>")
        y += 28
    parts.append(f'<rect x="{tx}" y="{y - 12}" width="{rx - tx}" height="1" fill="{RULE}"/>')
    parts.append(f'<text class="cred" x="{tx}" y="{y + 16}">{escape(credits)}</text>')

    H = max(cy + R_DISC + 52, y + 50)

    css = f"""
text{{text-rendering:geometricPrecision;}}
@font-face{{font-family:'GeistV';font-weight:100 900;src:url(data:font/woff2;base64,{font}) format('woff2');}}
text{{font-family:'GeistV',{SANS};font-variant-numeric:tabular-nums lining-nums;}}
.sec{{font-size:14px;font-weight:500;fill:{INK2};letter-spacing:-.1px;}}
.title{{font-size:17px;font-weight:500;fill:{INK};letter-spacing:-.2px;}}
.sub{{font-size:12.5px;font-weight:400;fill:{META};}}
.no{{font-size:12.5px;font-weight:400;fill:{META};}}
.trk{{font-size:14px;font-weight:500;fill:{INK2};}}
.pct{{font-size:13px;font-weight:400;fill:{DIM};}}
.cred{{font-size:13px;font-weight:400;fill:{DIM};}}
.cap{{font-size:11.5px;font-weight:400;fill:{META};}}
.lnum{{font-size:21px;font-weight:300;fill:{INK};letter-spacing:-.6px;font-variant-numeric:normal;}}
.lsub{{font-size:8.5px;font-weight:400;fill:{META};letter-spacing:.3px;}}
.spin{{transform-box:view-box;transform-origin:{cx}px {cy}px;animation:spin 3.2s cubic-bezier(.15,.6,.25,1) both;}}
.arm{{transform-box:view-box;transform-origin:{pivot_x}px {pivot_y}px;animation:arm 1.4s cubic-bezier(.3,.7,.3,1) 1.9s both;}}
.fade{{animation:fade .9s ease-out both;}}
@keyframes spin{{from{{transform:rotate(-540deg)}}to{{transform:rotate(0)}}}}
@keyframes arm{{from{{transform:rotate(-24deg)}}to{{transform:rotate(0)}}}}
@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" role="img" aria-label="{fmt(total)} contributions from {escape(period)}, {fmt(active)} active days, best streak {fmt(streak)} days">
<defs>
<radialGradient id="tint" cx="{W}" cy="0" r="560" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{INK}" stop-opacity=".045"/><stop offset="1" stop-color="{INK}" stop-opacity="0"/></radialGradient>
<linearGradient id="sheen" x1="{cx - R_DISC}" y1="{cy - R_DISC}" x2="{cx + R_DISC}" y2="{cy + R_DISC}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/><stop offset=".3" stop-color="#FFFFFF" stop-opacity=".055"/><stop offset=".38" stop-color="#FFFFFF" stop-opacity="0"/>
<stop offset=".62" stop-color="#FFFFFF" stop-opacity="0"/><stop offset=".7" stop-color="#FFFFFF" stop-opacity=".04"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/>
</linearGradient>
<clipPath id="disc"><circle cx="{cx}" cy="{cy}" r="{R_DISC}"/></clipPath>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>
</defs>
<style>{css}</style>
<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="{BG}"/><rect width="{W}" height="{H}" fill="url(#tint)"/></g>
{''.join(parts)}
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" stroke="{STROKE}"/>
</svg>
"""


def main():
    data = load()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render(data), encoding="utf-8")


if __name__ == "__main__":
    main()
