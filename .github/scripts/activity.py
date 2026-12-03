import base64
import io
import json
import math
import os
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[2]
FONT = ROOT / ".github" / "fonts" / "Geist.ttf"
OUT = ROOT / "assets" / "activity.svg"

W = 900
PAD = 48
COL = 178
BG = "#080A09"
STROKE = "#1B1F1D"
INK = "#F4F2EE"
INK2 = "#C9C5BE"
DIM = "#9A9E9B"
META = "#7E8380"
RULE = "#232926"
WAVE = "#5C625F"
SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"
LANG_TONES = ["#F4F2EE", "#B9B5AE", "#8E928F", "#696E6B", "#4A4F4C", "#343836"]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      nodes {
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}
"""


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    if "errors" in data:
        raise SystemExit(json.dumps(data["errors"]))
    user = data["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    sizes = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            sizes[name] = sizes.get(name, 0) + edge["size"]
    return {"total": cal["totalContributions"], "days": days, "languages": sizes}


def load():
    if len(sys.argv) > 1:
        return json.loads(Path(sys.argv[1]).read_text())
    login = os.environ["GH_LOGIN"]
    token = os.environ["GH_TOKEN"]
    return fetch(login, token)


def woff2(text):
    font = TTFont(FONT)
    opts = Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt", "tnum", "lnum"]
    opts.name_IDs = []
    opts.notdef_outline = True
    sub = Subsetter(options=opts)
    sub.populate(text=text + " ")
    sub.subset(font)
    font.flavor = "woff2"
    buf = io.BytesIO()
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


class Metric:
    def __init__(self, weight):
        font = instancer.instantiateVariableFont(TTFont(FONT), {"wght": weight})
        self.cmap = font.getBestCmap()
        self.hmtx = font["hmtx"].metrics
        self.upm = font["head"].unitsPerEm

    def width(self, text, size, track=0.0):
        return sum(self.hmtx[self.cmap[ord(c)]][0] for c in text) * size / self.upm + track * len(text)


def stats(days):
    counts = [c for _, c in days]
    active = sum(1 for c in counts if c > 0)
    best = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        best = max(best, run)
    return active, best


def weeks_of(days):
    weeks = []
    for i in range(0, len(days), 7):
        chunk = days[i:i + 7]
        weeks.append((chunk[0][0], sum(c for _, c in chunk)))
    return weeks


def fmt(n):
    return f"{n:,}"


def render(data):
    days = data["days"]
    total = data["total"]
    active, streak = stats(days)
    weeks = weeks_of(days)
    langs = sorted(data["languages"].items(), key=lambda kv: kv[1], reverse=True)
    lang_total = sum(v for _, v in langs) or 1
    top = langs[:5]
    rest = sum(v for _, v in langs[5:])
    shares = [(n, v / lang_total) for n, v in top]
    if rest:
        shares.append(("Other", rest / lang_total))

    first = date.fromisoformat(days[0][0])
    last = date.fromisoformat(days[-1][0])
    period = f"{first.strftime('%b %Y')} — {last.strftime('%b %Y')}"

    stat_items = [
        (fmt(total), "contributions"),
        (fmt(active), "active days"),
        (fmt(streak), "day best streak"),
    ]
    lang_labels = [f"{n}  {round(s * 100)}%" for n, s in shares]
    months = "JanFebMarAprMayJunJulAugSepOctNovDec"
    text = "Activity" + period + "".join(a + b for a, b in stat_items) + "".join(lang_labels) + months + "0123456789,%—"
    font = woff2(text)
    m250 = Metric(250)
    m400 = Metric(400)

    parts = []
    y = 62
    parts.append(f'<text class="sec" x="{PAD}" y="{y}">Activity</text>')
    parts.append(f'<text class="meta" x="{W - PAD}" y="{y}" text-anchor="end">{escape(period)}</text>')

    sy = y + 6
    sx = COL
    for i, (num, label) in enumerate(stat_items):
        parts.append(f'<g class="fade" style="animation-delay:{0.1 + i * 0.1:.2f}s">')
        parts.append(f'<text class="big" x="{sx - 2}" y="{sy}">{num}</text>')
        nw = m250.width(num, 34, -1.2)
        parts.append(f'<text class="lab" x="{sx + nw + 10:.2f}" y="{sy}">{escape(label)}</text>')
        parts.append("</g>")
        sx += nw + 10 + m400.width(label, 13) + 44

    wave_top = sy + 34
    wave_h = 96
    mid = wave_top + wave_h / 2
    x0, x1 = COL, W - PAD
    n = len(weeks)
    step = (x1 - x0) / n
    bw = max(2.0, min(4.0, step * 0.42))
    peak = max((c for _, c in weeks), default=1) or 1
    parts.append(f'<rect x="{x0}" y="{mid - .25}" width="{x1 - x0}" height=".5" fill="{RULE}"/>')
    for i, (start, count) in enumerate(weeks):
        cx = x0 + step * (i + 0.5)
        h = 0 if count == 0 else max(3.0, (wave_h - 6) * math.sqrt(count / peak))
        color = INK if i == n - 1 else (INK2 if count >= peak * 0.6 else WAVE)
        if h:
            parts.append(
                f'<rect class="bar" style="animation-delay:{0.3 + i * 0.018:.3f}s;transform-origin:{cx:.2f}px {mid:.2f}px" '
                f'x="{cx - bw / 2:.2f}" y="{mid - h / 2:.2f}" width="{bw:.2f}" height="{h:.2f}" rx="{bw / 2:.2f}" fill="{color}"/>'
            )
        else:
            parts.append(f'<circle cx="{cx:.2f}" cy="{mid}" r="1" fill="{RULE}"/>')
    month_y = wave_top + wave_h + 20
    prev = None
    for i, (start, _) in enumerate(weeks):
        d = date.fromisoformat(start)
        probe = d + timedelta(days=6)
        if prev is not None and probe.month != prev and i < n - 1:
            label = probe.strftime("%b")
            parts.append(f'<text class="meta" x="{x0 + step * i:.2f}" y="{month_y}">{label}</text>')
        prev = probe.month

    ly = month_y + 44
    parts.append(f'<rect x="{COL}" y="{ly - 26}" width="{W - PAD - COL}" height="1" fill="{RULE}"/>')
    lx = COL
    span = W - PAD - COL
    gap = 3
    usable = span - gap * (len(shares) - 1)
    for i, (name, share) in enumerate(shares):
        w = max(2.0, usable * share)
        parts.append(f'<rect class="fade" style="animation-delay:{0.9 + i * 0.06:.2f}s" x="{lx:.2f}" y="{ly}" width="{w:.2f}" height="4" rx="2" fill="{LANG_TONES[i % len(LANG_TONES)]}"/>')
        lx += w + gap
    tx = COL
    ty = ly + 28
    for i, label in enumerate(lang_labels):
        name, pct = label.split("  ")
        parts.append(f'<rect x="{tx:.2f}" y="{ty - 8}" width="8" height="8" rx="2" fill="{LANG_TONES[i % len(LANG_TONES)]}"/>')
        parts.append(f'<text class="lang" x="{tx + 14:.2f}" y="{ty}">{escape(name)}<tspan class="pct" dx="6">{escape(pct)}</tspan></text>')
        tx += 14 + m400.width(name, 13) + 6 + m400.width(pct, 13) + 26
    H = ty + 40

    css = f"""
text{{text-rendering:geometricPrecision;}}
@font-face{{font-family:'GeistV';font-weight:100 900;src:url(data:font/woff2;base64,{font}) format('woff2');}}
text{{font-family:'GeistV',{SANS};font-variant-numeric:tabular-nums lining-nums;}}
.sec{{font-size:14px;font-weight:500;fill:{INK2};letter-spacing:-.1px;}}
.meta{{font-size:12px;font-weight:400;fill:{META};}}
.big{{font-size:34px;font-weight:250;fill:{INK};letter-spacing:-1.2px;font-variant-numeric:normal;}}
.lab{{font-size:13px;font-weight:400;fill:{DIM};}}
.lang{{font-size:13px;font-weight:500;fill:{INK2};}}
.pct{{font-weight:400;fill:{META};}}
.fade{{animation:fade .9s ease-out both;}}
.bar{{animation:grow .7s cubic-bezier(.2,.7,.2,1) both;transform-box:view-box;}}
@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes grow{{from{{transform:scaleY(0)}}to{{transform:scaleY(1)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" role="img" aria-label="{fmt(total)} contributions in the last year, {fmt(active)} active days, best streak {fmt(streak)} days">
<defs>
<radialGradient id="tint" cx="{W}" cy="0" r="560" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{INK}" stop-opacity=".045"/><stop offset="1" stop-color="{INK}" stop-opacity="0"/></radialGradient>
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
