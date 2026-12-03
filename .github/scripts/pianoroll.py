import sys
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))

from activity import (
    BG, DIM, INK, INK2, META, OUT, PAD, RULE, SANS, STROKE, W,
    Metric, fmt, load, stats, woff2,
)

ROW_H = 15
KEY_W = 42
LEVELS = ["#2F3432", "#5E6360", "#A9A59F", "#F4F2EE"]
DAY_LETTERS = ["S", "M", "T", "W", "T", "F", "S"]


def best_streak_range(days):
    best = (0, -1, -1)
    start = None
    for i, (_, c) in enumerate(days):
        if c > 0:
            if start is None:
                start = i
            if i - start + 1 > best[0]:
                best = (i - start + 1, start, i)
        else:
            start = None
    return best


def level(c, cuts):
    if c <= cuts[0]:
        return 0
    if c <= cuts[1]:
        return 1
    if c <= cuts[2]:
        return 2
    return 3


def render(data):
    days = data["days"]
    total = data["total"]
    active, streak = stats(days)
    s_len, s_from, s_to = best_streak_range(days)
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
    summary = f"{fmt(total)} contributions · {fmt(active)} active days"
    loop_label = f"Best streak · {fmt(s_len)} days"
    months = "JanFebMarAprMayJunJulAugSepOctNovDec"
    text = ("Activity" + period + summary + loop_label + months + "SMTWF" + "Velocity Tracks"
            + "".join(n for n, _ in tracks) + "0123456789%·—, ")
    font = woff2(text)
    m400 = Metric(400)

    pad_days = first.weekday() + 1 if first.weekday() != 6 else 0
    cells = [None] * pad_days + days
    n_weeks = (len(cells) + 6) // 7

    nz = sorted(c for _, c in days if c > 0) or [1]
    q = lambda p: nz[min(len(nz) - 1, int(len(nz) * p))]
    cuts = (0, q(0.4), q(0.75))

    gx0 = PAD + KEY_W + 14
    gx1 = W - PAD
    cw = (gx1 - gx0) / n_weeks

    parts = []
    y = 62
    parts.append(f'<text class="sec" x="{PAD}" y="{y}">Activity</text>')
    y += 32
    parts.append(f'<text class="title" x="{PAD}" y="{y}">{escape(period)}</text>')
    parts.append(f'<text class="meta" x="{W - PAD}" y="{y}" text-anchor="end">{escape(summary)}</text>')

    loop_y = y + 24
    ruler_y = loop_y + 18
    ruler_h = 22
    grid_y = ruler_y + ruler_h + 6
    grid_h = ROW_H * 7
    vel_y = grid_y + grid_h + 16
    vel_h = 46

    parts.append(f'<rect x="{gx0}" y="{ruler_y}" width="{gx1 - gx0}" height="{ruler_h}" rx="4" fill="#0E1210"/>')

    def x_of_index(i):
        k = i + pad_days
        return gx0 + (k // 7) * cw

    if s_len > 1:
        lx0 = x_of_index(s_from)
        lx1 = x_of_index(s_to) + cw
        parts.append(f'<rect x="{lx0:.2f}" y="{loop_y}" width="{lx1 - lx0:.2f}" height="10" rx="2" fill="{INK2}" fill-opacity=".22" stroke="{INK2}" stroke-opacity=".55" stroke-width=".8"/>')
        parts.append(f'<rect x="{lx0:.2f}" y="{grid_y}" width="{lx1 - lx0:.2f}" height="{grid_h}" fill="{INK}" fill-opacity=".04"/>')
        parts.append(f'<rect x="{lx0 - .25:.2f}" y="{ruler_y}" width=".5" height="{grid_y + grid_h - ruler_y}" fill="{INK2}" fill-opacity=".35"/>')
        parts.append(f'<rect x="{lx1 - .25:.2f}" y="{ruler_y}" width=".5" height="{grid_y + grid_h - ruler_y}" fill="{INK2}" fill-opacity=".35"/>')
        lw = m400.width(loop_label, 11)
        if lx1 + 8 + lw < gx1:
            parts.append(f'<text class="loop" x="{lx1 + 8:.2f}" y="{loop_y + 9}">{escape(loop_label)}</text>')
        else:
            parts.append(f'<text class="loop" x="{lx0 - 8:.2f}" y="{loop_y + 9}" text-anchor="end">{escape(loop_label)}</text>')

    prev = None
    month_marks = []
    for w in range(n_weeks):
        d = first - timedelta(days=pad_days) + timedelta(days=7 * w)
        probe = d + timedelta(days=6)
        if prev is not None and probe.month != prev and w < n_weeks - 3:
            month_marks.append((w, probe.strftime("%b")))
        prev = probe.month
    for w, label in month_marks:
        mx = gx0 + w * cw
        parts.append(f'<rect x="{mx:.2f}" y="{ruler_y + 4}" width="1" height="{ruler_h - 8}" fill="#2C322F"/>')
        parts.append(f'<text class="ruler" x="{mx + 5:.2f}" y="{ruler_y + 15}">{label}</text>')

    for r in range(7):
        ry = grid_y + r * ROW_H
        shade = "#0D100F" if r % 2 == 0 else "#0A0C0B"
        parts.append(f'<rect x="{gx0}" y="{ry}" width="{gx1 - gx0}" height="{ROW_H}" fill="{shade}"/>')
    for w in range(n_weeks + 1):
        vx = gx0 + w * cw
        strong = any(m == w for m, _ in month_marks)
        parts.append(f'<rect x="{vx - .25:.2f}" y="{grid_y}" width=".5" height="{grid_h}" fill="{"#2A302D" if strong else "#151917"}"/>')

    kx = PAD
    for r in range(7):
        ry = grid_y + r * ROW_H
        parts.append(f'<rect x="{kx}" y="{ry + .5}" width="{KEY_W}" height="{ROW_H - 1}" rx="2" fill="#E4E1DB"/>')
        parts.append(f'<text class="key" x="{kx + KEY_W - 6}" y="{ry + ROW_H / 2 + 3}" text-anchor="end">{DAY_LETTERS[r]}</text>')
    for r in (1, 2, 4, 5, 6):
        by = grid_y + r * ROW_H - 4
        parts.append(f'<rect x="{kx}" y="{by}" width="{KEY_W * .58:.2f}" height="8" rx="1.5" fill="#0B0D0C"/>')

    notes = []
    for k, cell in enumerate(cells):
        if cell is None:
            continue
        _, c = cell
        if c <= 0:
            continue
        w, r = divmod(k, 7)
        nx = gx0 + w * cw + 1
        ny = grid_y + r * ROW_H + 2.5
        nw = cw - 2
        nh = ROW_H - 5
        lv = level(c, cuts)
        fill = LEVELS[lv]
        notes.append(f'<rect x="{nx:.2f}" y="{ny:.2f}" width="{nw:.2f}" height="{nh}" rx="2" fill="{fill}"/>')
        if lv >= 2:
            notes.append(f'<rect x="{nx:.2f}" y="{ny:.2f}" width="1.6" height="{nh}" rx=".8" fill="#FFFFFF" fill-opacity=".55"/>')
    parts.append('<g>' + "".join(notes) + "</g>")

    weeks = []
    for w in range(n_weeks):
        chunk = [c for c in cells[w * 7:(w + 1) * 7] if c is not None]
        weeks.append(sum(c for _, c in chunk))
    vpeak = max(weeks) or 1
    parts.append(f'<rect x="{gx0}" y="{vel_y}" width="{gx1 - gx0}" height="{vel_h}" fill="#0A0C0B"/>')
    parts.append(f'<rect x="{gx0}" y="{vel_y + vel_h - .5}" width="{gx1 - gx0}" height=".5" fill="#2A302D"/>')
    parts.append(f'<text class="lane" x="{PAD}" y="{vel_y + vel_h / 2 + 4}">Velocity</text>')
    for w, v in enumerate(weeks):
        if v <= 0:
            continue
        vx = gx0 + w * cw + cw / 2
        vh = (vel_h - 8) * (v / vpeak)
        top_y = vel_y + vel_h - vh
        col = INK if w == n_weeks - 1 else (INK2 if v >= vpeak * .6 else "#6E7370")
        parts.append(f'<rect x="{vx - .5:.2f}" y="{top_y:.2f}" width="1" height="{vh:.2f}" fill="{col}"/>')
        parts.append(f'<rect x="{vx - 2.5:.2f}" y="{top_y - 1:.2f}" width="5" height="3" rx="1" fill="{col}"/>')

    last_k = len(cells) - 1
    pw, pr = divmod(last_k, 7)
    px = gx0 + pw * cw + cw / 2
    play_top = ruler_y
    play_bot = vel_y + vel_h
    parts.append('<g class="head">')
    parts.append(f'<rect x="{px - .5:.2f}" y="{play_top + ruler_h}" width="1" height="{play_bot - play_top - ruler_h:.2f}" fill="{INK}" fill-opacity=".85"/>')
    parts.append(f'<path d="M{px - 5:.2f} {play_top + 7}h10v6l-5 5l-5 -5z" fill="{INK}"/>')
    parts.append("</g>")
    parts.append(f'<g clip-path="url(#lane)"><rect class="wipe" x="{gx0}" y="{grid_y}" width="{gx1 - gx0 + 2:.2f}" height="{vel_y + vel_h - grid_y:.2f}" fill="{BG}"/></g>')

    ty = vel_y + vel_h + 46
    parts.append(f'<rect x="{PAD}" y="{ty - 26}" width="{W - PAD - PAD}" height="1" fill="{RULE}"/>')
    parts.append(f'<text class="lane" x="{PAD}" y="{ty + 6}">Tracks</text>')
    m500 = Metric(500)
    widths = [m500.width(name, 13) + 6 + m400.width(f"{round(share * 100)}%", 12) for name, share in tracks]
    gap = max(14.0, ((gx1 - gx0) - sum(widths)) / max(1, len(tracks) - 1))
    maxshare = max(s for _, s in tracks)
    x = gx0
    for i, ((name, share), w) in enumerate(zip(tracks, widths)):
        parts.append(f'<text class="trk" x="{x:.2f}" y="{ty}">{escape(name)}<tspan class="pct" dx="6">{round(share * 100)}%</tspan></text>')
        parts.append(f'<rect x="{x:.2f}" y="{ty + 10}" width="{w:.2f}" height="3" rx="1.5" fill="#1C211F"/>')
        parts.append(f'<rect class="meter" style="animation-delay:{2.6 + i * .08:.2f}s;transform-origin:{x:.2f}px 0" x="{x:.2f}" y="{ty + 10}" width="{w * share / maxshare:.2f}" height="3" rx="1.5" fill="{INK if i == 0 else INK2 if i < 3 else "#6E7370"}"/>')
        x += w + gap
    H = ty + 44

    span = gx1 - gx0 + 2
    head_from = gx0 - px
    css = f"""
text{{text-rendering:geometricPrecision;}}
@font-face{{font-family:'GeistV';font-weight:100 900;src:url(data:font/woff2;base64,{font}) format('woff2');}}
text{{font-family:'GeistV',{SANS};font-variant-numeric:tabular-nums lining-nums;}}
.sec{{font-size:14px;font-weight:500;fill:{INK2};letter-spacing:-.1px;}}
.title{{font-size:17px;font-weight:500;fill:{INK};letter-spacing:-.2px;}}
.meta{{font-size:13px;font-weight:400;fill:{DIM};}}
.ruler{{font-size:10.5px;font-weight:400;fill:{META};}}
.loop{{font-size:11px;font-weight:500;fill:{INK2};}}
.key{{font-size:8px;font-weight:600;fill:#6B6F6C;}}
.lane{{font-size:11.5px;font-weight:400;fill:{META};}}
.trk{{font-size:13px;font-weight:500;fill:{INK2};}}
.pct{{font-size:12px;font-weight:400;fill:{META};}}
.trk .pct{{font-weight:400;}}
.wipe{{transform-box:view-box;animation:wipe 2.6s cubic-bezier(.45,.05,.35,1) .2s both;}}
.head{{transform-box:view-box;animation:head 2.6s cubic-bezier(.45,.05,.35,1) .2s both;}}
.meter{{transform-box:view-box;animation:meter .8s ease-out both;}}
@keyframes wipe{{from{{transform:translateX(0)}}to{{transform:translateX({span:.2f}px)}}}}
@keyframes head{{from{{transform:translateX({head_from:.2f}px)}}to{{transform:translateX(0)}}}}
@keyframes meter{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.wipe{{display:none}}}}
"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" role="img" aria-label="{fmt(total)} contributions from {escape(period)}, {fmt(active)} active days, best streak {fmt(streak)} days">
<defs>
<radialGradient id="tint" cx="{W}" cy="0" r="560" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{INK}" stop-opacity=".045"/><stop offset="1" stop-color="{INK}" stop-opacity="0"/></radialGradient>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>
<clipPath id="lane"><rect x="{gx0}" y="0" width="{gx1 - gx0 + 2}" height="{H}"/></clipPath>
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
