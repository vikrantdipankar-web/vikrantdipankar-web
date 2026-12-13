#!/usr/bin/env python3
"""
Builds animated SVG profile cards from your PUBLIC GitHub data.
Standard library only. Run:  python generate.py            (cards only)
                             python generate.py --readme   (cards + README_generated.md)
"""
import re, html, math, os, sys, json, datetime as dt, urllib.request

# ───────────────────────── 1. EDIT THIS PART ─────────────────────────
USER      = "vikrantdipankar-web"
FIRST     = "Dipankar"
LAST      = "Vikrant"
SKILLS    = "Python / FastAPI / AI Integration"
TAGLINE   = "Backend developer building APIs and AI-powered apps."
EMAIL     = "dipankarvikrant.anshu012@gmail.com"
LINKEDIN  = "linkedin.com/in/dipankar-vikrant"
OPEN_TO   = "Open to backend / Python developer roles"
# Extra tools to show next to your languages (name, colour, 2-letter code, small note)
EXTRA_TOOLS = [("FastAPI", "#10b8a6", "Fa", "API layer of TaskFlow"),
               ("Streamlit", "#ff4b4b", "St", "UI layer of RouteAI")]
# Better descriptions than the ones on GitHub (repo name -> text)
DESC = {
    "taskflow": "Full-stack AI-assisted task manager. FastAPI + SQLAlchemy backend, vanilla-JS dashboard, 32 pytest tests. Capstone scored 10/10.",
    "RouteAI":  "Smart router that sends each request to the best of 4 AI providers (Groq, Cohere, Hugging Face, Pollinations) via Streamlit.",
}
OUT = os.environ.get("OUT_DIR", "assets")
# ──────────────────────────────────────────────────────────────────────

RAW = f"https://raw.githubusercontent.com/{USER}/{USER}/main/assets/"
BG, LINE, TXT, MUT, IND, PINK = "#070a15", "#1b2542", "#e8eefc", "#6f7e9e", "#7482ff", "#d98ca0"
MONO = "'JetBrains Mono','SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
LANG = {"Python": ("#4b8bbe", "Py"), "JavaScript": ("#f7df1e", "JS"), "TypeScript": ("#3b82f6", "TS"),
        "HTML": ("#e34c26", "H5"), "CSS": ("#a855f7", "C3"), "Java": ("#e76f00", "Jv"),
        "C++": ("#659ad2", "C+"), "Jupyter Notebook": ("#f37626", "Nb")}
esc = lambda s: html.escape(str(s), quote=True)


# ───────────────────────── 2. LIVE DATA ─────────────────────────
def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (profile-cards)"})
    return urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")

def strip(s):
    return html.unescape(re.sub(r"<[^>]+>", " ", s)).strip()

def fetch_repos():
    repos, page = [], 1
    while page <= 4:
        t = get(f"https://github.com/{USER}?tab=repositories&page={page}")
        blocks = re.split(r'<li[^>]*itemprop="owns"', t)[1:]
        for b in blocks:
            n = re.search(r'itemprop="name codeRepository"[^>]*>\s*([^<]+?)\s*<', b)
            if not n: continue
            l = re.search(r'itemprop="programmingLanguage">([^<]+)<', b)
            d = re.search(r'itemprop="description"[^>]*>(.*?)</p>', b, re.S)
            s = re.search(r'/stargazers"[^>]*>(.*?)</a>', b, re.S)
            u = re.search(r'datetime="([^"]+)"', b)
            stars = 0
            if s:
                m = re.search(r"[\d,]+", strip(s.group(1)))
                stars = int(m.group(0).replace(",", "")) if m else 0
            repos.append(dict(name=n.group(1), lang=l.group(1) if l else None,
                              desc=strip(d.group(1)) if d else "", stars=stars,
                              pushed=(u.group(1)[:10] if u else "")))
        if len(blocks) < 30: break
        page += 1
    return repos

def fetch_followers():
    try:
        t = get(f"https://github.com/{USER}?tab=followers")
        m = re.search(r"([\d,]+)\s*</span>\s*followers", t) or re.search(r'followers\s*<span[^>]*>\s*([\d,]+)', t)
        return int(m.group(1).replace(",", "")) if m else 0
    except Exception:
        return 0

def fetch_calendar():
    t = get(f"https://github.com/users/{USER}/contributions")
    cells = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', t)
    if not cells:
        cells = [(d, l) for l, d in re.findall(r'data-level="(\d)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', t)]
    tips = re.findall(r"<tool-tip[^>]*>([^<]+)</tool-tip>", t)
    days = []
    for i, (d, lv) in enumerate(cells):
        cnt = 0
        if i < len(tips):
            m = re.match(r"(\d+)\s+contribution", tips[i].strip())
            cnt = int(m.group(1)) if m else 0
        days.append((dt.date.fromisoformat(d), int(lv), cnt))
    days.sort()
    tm = re.search(r"([\d,]+)\s*contributions?\s*in the last year", re.sub(r"\s+", " ", t))
    total = int(tm.group(1).replace(",", "")) if tm else sum(c for _, _, c in days)
    return days, total


# ───────────────────────── 3. SVG HELPERS ─────────────────────────
def kt(delay, dur_in, cycle, tail=0.9):
    a, b, c = delay / cycle, (delay + dur_in) / cycle, (cycle - tail) / cycle
    return f"0;{a:.4f};{b:.4f};{c:.4f};1"

def reveal(inner, delay, cycle, dur_in=0.8, rise=10, tail=0.9):
    k = kt(delay, dur_in, cycle, tail)
    return (f'<g><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="{k}" dur="{cycle}s" repeatCount="indefinite"/>'
            f'<animateTransform attributeName="transform" type="translate" values="0 {rise};0 {rise};0 0;0 0;0 {rise}" '
            f'keyTimes="{k}" dur="{cycle}s" repeatCount="indefinite"/>{inner}</g>')

def wrap(h, label, body, title=None, defs=""):
    t = f'<text x="40" y="78" class="h">{esc(title)}</text>' if title else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1000 {h}" width="1000" height="{h}" role="img" aria-label="{esc(title or label)}">
<defs>
<pattern id="g" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="#121a32" stroke-width="0.7"/></pattern>
<style>text{{font-family:{MONO}}}.eb{{font-size:10px;letter-spacing:3px;fill:{MUT}}}.h{{font-size:22px;fill:{TXT};font-weight:700}}.sm{{font-size:11px;fill:{MUT}}}.nm{{font-size:12px;fill:{TXT};font-weight:600}}</style>
{defs}
</defs>
<rect width="1000" height="{h}" rx="14" fill="{BG}"/>
<rect width="1000" height="{h}" rx="14" fill="url(#g)"/>
<rect x=".5" y=".5" width="999" height="{h-1}" rx="14" fill="none" stroke="{LINE}"/>
<text x="40" y="40" class="eb">{esc(label)}</text>
{t}
{body}
<text x="960" y="{h-18}" class="eb" text-anchor="end" opacity=".6">@{esc(USER)}</text>
</svg>'''

def trim(s, n):
    return s if len(s) <= n else s[: n - 1] + "…"

def lang_style(l):
    if l in LANG: return LANG[l]
    return ("#94a3b8", (l or "··")[:2])


# ───────────────────────── 4. CARDS ─────────────────────────
def card_hero(stats, portrait):
    C = 12
    cols, rows, cw, ch = portrait["cols"], portrait["rows"], portrait["cw"], portrait["ch"]
    cx, cy = 790, 196
    ox, oy = cx - cols * cw / 2 + cw / 2, cy - rows * ch / 2 + ch * 0.8
    asc = []
    for r, line in enumerate(portrait["data"]):
        for c, chr_ in enumerate(line):
            if chr_ != " ":
                asc.append(f'<text x="{ox + c * cw:.1f}" y="{oy + r * ch:.1f}">{esc(chr_)}</text>')
    H = rows * ch + 8
    top = cy - rows * ch / 2 - 4
    k = kt(0.4, 1.9, C, tail=1.2)
    k2 = f"0;{0.4/C:.4f};{2.3/C:.4f};{2.34/C:.4f};1"
    defs = (f'<clipPath id="rv"><rect x="{cx-190}" y="{top:.1f}" width="380" height="{H:.1f}">'
            f'<animate attributeName="height" values="0;0;{H:.1f};{H:.1f};0" keyTimes="{k}" dur="{C}s" repeatCount="indefinite"/></rect></clipPath>')
    ring = (f'<g transform="translate({cx} {cy})" fill="none">'
            f'<circle r="176" stroke="{IND}" stroke-opacity=".30" stroke-dasharray="2 9"><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="70s" repeatCount="indefinite"/></circle>'
            f'<circle r="196" stroke="{PINK}" stroke-opacity=".18" stroke-dasharray="1 8"><animateTransform attributeName="transform" type="rotate" from="360" to="0" dur="110s" repeatCount="indefinite"/></circle>'
            f'<circle r="150" stroke="{IND}" stroke-opacity=".12"/></g>')
    scan = (f'<rect x="{cx-170}" y="{top:.1f}" width="340" height="2" fill="{IND}" opacity="0">'
            f'<animate attributeName="y" values="{top:.1f};{top:.1f};{top+H:.1f};{top+H:.1f};{top:.1f}" keyTimes="{k}" dur="{C}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="{k2}" dur="{C}s" repeatCount="indefinite"/></rect>')
    portrait_g = (f'<g clip-path="url(#rv)" fill="{PINK}" text-anchor="middle" style="font-size:{portrait.get('font', 11)}px;font-weight:700">{"".join(asc)}</g>')
    size = 82
    def line(txt, y):
        w = len(txt) * size * 0.6
        shadow = "".join(f'<text x="{48+i*1.7:.1f}" y="{y+i*1.7:.1f}" font-size="{size}" font-weight="800" fill="#27316b" opacity="{0.9-i*0.12:.2f}" textLength="{w:.0f}" lengthAdjust="spacingAndGlyphs">{esc(txt)}</text>' for i in range(5, 0, -1))
        return shadow + f'<text x="48" y="{y}" font-size="{size}" font-weight="800" fill="#ffffff" textLength="{w:.0f}" lengthAdjust="spacingAndGlyphs">{esc(txt)}</text>'
    name = reveal(line(FIRST, 150) + line(LAST, 236), 0.9, C, 0.9, 14, 1.2)
    tw = len(TAGLINE) * 7.5
    sub = reveal(f'<text x="50" y="284" font-size="15" font-weight="700" fill="#2dd4bf" letter-spacing="1">{esc(SKILLS)}</text>'
                 f'<text x="50" y="308" font-size="12.5" fill="#8aa0c0" textLength="{tw:.0f}" lengthAdjust="spacingAndGlyphs">{esc(TAGLINE)}</text>'
                 f'<rect x="{50+tw+6:.0f}" y="297" width="7" height="13" fill="#2dd4bf"><animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/></rect>',
                 1.6, C, 0.8, 8, 1.2)
    st = []
    for i, (lab, val) in enumerate(stats):
        x = 52 + i * 230
        st.append(reveal(f'<text x="{x}" y="372" class="eb">{esc(lab)}</text><text x="{x}" y="410" font-size="30" font-weight="700" fill="{TXT}">{esc(val)}</text>', 2.0 + i * 0.18, C, 0.6, 8, 1.2))
    top_bar = (f'<circle cx="52" cy="40" r="3.5" fill="#34d399"><animate attributeName="opacity" values="1;.25;1" dur="1.6s" repeatCount="indefinite"/></circle>'
               f'<text x="64" y="44" class="eb">PROFILE · {esc(USER.upper())} · LIVE</text>'
               f'<text x="948" y="44" class="eb" text-anchor="end">github.com/{esc(USER)}</text>')
    body = (top_bar + ring + portrait_g + scan + name + sub +
            f'<line x1="52" y1="342" x2="948" y2="342" stroke="{LINE}"/>' + "".join(st))
    return wrap_hero(body, defs)

def wrap_hero(body, defs):
    h = 440
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 1000 {h}" width="1000" height="{h}" role="img" aria-label="{esc(FIRST)} {esc(LAST)} profile">
<defs>
<pattern id="g" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke="#121a32" stroke-width="0.7"/></pattern>
<radialGradient id="glow" cx="0.79" cy="0.5" r="0.5"><stop offset="0" stop-color="{IND}" stop-opacity="0.16"/><stop offset="1" stop-color="{IND}" stop-opacity="0"/></radialGradient>
<style>text{{font-family:{MONO}}}.eb{{font-size:10px;letter-spacing:3px;fill:{MUT}}}</style>
{defs}
</defs>
<rect width="1000" height="{h}" rx="14" fill="{BG}"/><rect width="1000" height="{h}" rx="14" fill="url(#g)"/><rect width="1000" height="{h}" rx="14" fill="url(#glow)"/>
<rect x=".5" y=".5" width="999" height="{h-1}" rx="14" fill="none" stroke="{LINE}"/>
{body}
</svg>'''


def card_ideas(langs):
    C, cells = 10, []
    top3 = langs[:3]
    for i, (name, n, pct) in enumerate(top3):
        x = 60 + i * 310
        col = lang_style(name)[0]
        inner = (f'<text x="{x}" y="140" font-size="22" font-weight="700" fill="{IND}">0{i+1}</text>'
                 f'<text x="{x}" y="176" font-size="19" font-weight="700" fill="{TXT}">{esc(name)}</text>'
                 f'<text x="{x}" y="198" class="sm">{pct}% of public repos · {n} repo{"s" if n != 1 else ""}</text>'
                 f'<rect x="{x}" y="212" width="220" height="2" fill="{LINE}"/>'
                 f'<rect x="{x}" y="212" width="{max(8, pct*2.2):.0f}" height="2" fill="{col}"><animate attributeName="width" values="0;0;{max(8, pct*2.2):.0f};{max(8, pct*2.2):.0f};0" keyTimes="{kt(0.9+i*0.35, 1.0, C)}" dur="{C}s" repeatCount="indefinite"/></rect>')
        cells.append(reveal(inner, 0.5 + i * 0.35, C, 0.8, 12))
    return wrap(250, "FOCUS · IDEAS TAKING SHAPE", "".join(cells), "Ideas taking shape")


def card_tools(langs):
    C = 12
    tiles = [(n, lang_style(n)[0], lang_style(n)[1], f"{pct}% of public repos", pct) for n, _, pct in langs[:3]]
    tiles += [(n, c, code, note, None) for n, c, code, note in EXTRA_TOOLS]
    tiles = tiles[:5]
    out = []
    for i, (name, col, code, note, pct) in enumerate(tiles):
        x = 40 + i * 186
        inner = (f'<rect x="{x}" y="112" width="34" height="34" rx="8" fill="{col}" fill-opacity=".16" stroke="{col}" stroke-opacity=".7"/>'
                 f'<text x="{x+17}" y="134" font-size="13" font-weight="800" fill="{col}" text-anchor="middle">{esc(code)}</text>'
                 f'<text x="{x+46}" y="134" font-size="16" font-weight="700" fill="{TXT}">{esc(name)}</text>'
                 f'<text x="{x}" y="176" class="sm">{esc(note)}</text>'
                 f'<rect x="{x}" y="190" width="150" height="3" rx="1.5" fill="{LINE}"/>')
        w = 150 * (pct / 100) if pct is not None else 60
        inner += (f'<rect x="{x}" y="190" width="{max(10, w):.0f}" height="3" rx="1.5" fill="{col}"><animate attributeName="width" values="0;0;{max(10, w):.0f};{max(10, w):.0f};0" '
                  f'keyTimes="{kt(0.9+i*0.25, 1.0, C)}" dur="{C}s" repeatCount="indefinite"/></rect>')
        out.append(reveal(inner, 0.4 + i * 0.25, C, 0.7, 12))
    return wrap(270, "STACK · TOOLS", "".join(out), "The tools behind the work")


def card_universe(repos, stars):
    C = 14
    nodes = [r for r in repos if r["name"] != USER][:6]
    cx, cy, rx, ry = 500, 252, 330, 112
    body, defs = [], ""
    n = max(1, len(nodes))
    pos = []
    for i in range(n):
        a = -math.pi / 2 + i * 2 * math.pi / n
        pos.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    for i, (x, y) in enumerate(pos):
        body.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="{IND}" stroke-opacity=".35" stroke-dasharray="3 7">'
                    f'<animate attributeName="stroke-dashoffset" from="20" to="0" dur="2.4s" repeatCount="indefinite"/></line>')
    body.append(f'<circle cx="{cx}" cy="{cy}" r="44" fill="{IND}" fill-opacity=".14" stroke="{IND}" stroke-opacity=".6"/>'
                f'<circle cx="{cx}" cy="{cy}" r="44" fill="none" stroke="{IND}"><animate attributeName="r" values="44;78" dur="3.2s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values=".55;0" dur="3.2s" repeatCount="indefinite"/></circle>'
                f'<circle cx="{cx}" cy="{cy}" r="9" fill="{IND}"/>'
                f'<text x="{cx}" y="{cy+66}" class="nm" text-anchor="middle">{esc(trim(USER, 26))}</text>'
                f'<text x="{cx}" y="{cy+82}" class="sm" text-anchor="middle">{len(repos)} repos · {stars} stars</text>')
    for i, ((x, y), r) in enumerate(zip(pos, nodes)):
        col = lang_style(r["lang"])[0]
        inner = (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="19" fill="{col}" fill-opacity=".16" stroke="{col}" stroke-opacity=".8"/>'
                 f'<circle cx="{x:.1f}" cy="{y:.1f}" r="19" fill="none" stroke="{col}"><animate attributeName="r" values="19;32" dur="{3+i*.4:.1f}s" repeatCount="indefinite"/>'
                 f'<animate attributeName="opacity" values=".5;0" dur="{3+i*.4:.1f}s" repeatCount="indefinite"/></circle>'
                 f'<rect x="{x-5:.1f}" y="{y-5:.1f}" width="10" height="10" rx="2.5" fill="{col}"/>'
                 f'<text x="{x:.1f}" y="{y+38:.1f}" class="nm" text-anchor="middle">{esc(trim(r["name"], 24))}</text>'
                 f'<text x="{x:.1f}" y="{y+53:.1f}" class="sm" text-anchor="middle">{esc(r["lang"] or "repo")} · {r["stars"]} star{"s" if r["stars"] != 1 else ""}</text>')
        float_g = (f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -5;0 0" dur="{4+i*.7:.1f}s" repeatCount="indefinite"/>{inner}</g>')
        body.append(reveal(float_g, 0.5 + i * 0.3, C, 0.7, 10))
    return wrap(430, "PROJECTS · CONSTELLATION", "".join(body), "A universe of work")


def card_timeline(repos):
    C = 12
    items = [r for r in repos if r["name"] != USER]
    items = sorted(items, key=lambda r: r["pushed"])[-5:]
    prof = next((r for r in repos if r["name"] == USER), None)
    seq = ([prof] if prof else []) + items
    n = len(seq)
    x0, x1, y = 110, 890, 140
    L = x1 - x0
    body = [f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{LINE}" stroke-width="2"/>',
            f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{IND}" stroke-width="2" stroke-dasharray="{L}" stroke-dashoffset="0">'
            f'<animate attributeName="stroke-dashoffset" values="{L};{L};0;0;{L}" keyTimes="{kt(0.3, 2.2, C)}" dur="{C}s" repeatCount="indefinite"/></line>',
            f'<circle r="4" fill="#fff" cy="{y}"><animateMotion path="M{x0} 0 L{x1} 0" dur="5s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;1;0" dur="5s" repeatCount="indefinite"/></circle>']
    for i, r in enumerate(seq):
        x = x0 + (L * i / max(1, n - 1))
        col = lang_style(r["lang"])[0] if r["lang"] else IND
        try:
            date = dt.date.fromisoformat(r["pushed"]).strftime("%b %d").upper()
        except Exception:
            date = ""
        inner = (f'<g transform="translate({x:.1f} {y})"><circle r="11" fill="{col}" fill-opacity=".18" stroke="{col}"/><circle r="4" fill="{col}"/>'
                 f'<circle r="11" fill="none" stroke="{col}"><animate attributeName="r" values="11;22" dur="3s" begin="{i*.5:.1f}s" repeatCount="indefinite"/><animate attributeName="opacity" values=".6;0" dur="3s" begin="{i*.5:.1f}s" repeatCount="indefinite"/></circle></g>'
                 f'<text x="{x:.1f}" y="{y-26}" class="sm" text-anchor="middle" letter-spacing="2">{esc(date)}</text>'
                 f'<text x="{x:.1f}" y="{y+40}" class="nm" text-anchor="middle">{esc(trim(r["name"], 20))}</text>'
                 f'<text x="{x:.1f}" y="{y+56}" class="sm" text-anchor="middle">{esc(r["lang"] or "profile")}</text>')
        body.append(reveal(inner, 0.8 + i * 0.45, C, 0.6, 10))
    body.append(f'<text x="40" y="232" class="sm">Featured repositories · follow the line from first signal to latest work</text>')
    return wrap(260, "TIMELINE · WORK IN ORDER", "".join(body), "Where the work went next")


def card_momentum(stats):
    C = 12
    out = [f'<line x1="70" y1="190" x2="900" y2="190" stroke="{LINE}" stroke-dasharray="2 8"/>']
    for i, (lab, val) in enumerate(stats):
        x = 70 + i * 230
        inner = (f'<text x="{x}" y="140" font-size="46" font-weight="800" fill="{TXT}">{esc(val)}</text>'
                 f'<text x="{x}" y="164" class="eb">{esc(lab)}</text>'
                 f'<circle cx="{x+4}" cy="190" r="5" fill="{IND}"/>'
                 f'<circle cx="{x+4}" cy="190" r="5" fill="none" stroke="{IND}"><animate attributeName="r" values="5;16" dur="2.6s" begin="{i*.4:.1f}s" repeatCount="indefinite"/><animate attributeName="opacity" values=".7;0" dur="2.6s" begin="{i*.4:.1f}s" repeatCount="indefinite"/></circle>')
        out.append(reveal(inner, 0.4 + i * 0.25, C, 0.7, 14))
    return wrap(236, "PROFILE · SCORE", "".join(out), "Momentum, made visible")


def card_trace(days, total):
    C = 12
    pitch, x0, y0 = 17.2, 50, 128
    first = days[0][0]
    sun = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    colors = ["#182039", "#39448f", "#5563d4", "#7f8cff", "#c3caff"]
    radii = [2.0, 3.4, 4.6, 5.6, 6.6]
    weeks = {}
    for d, lv, cnt in days:
        w = (d - sun).days // 7
        dow = (d.weekday() + 1) % 7
        weeks.setdefault(w, []).append((dow, lv, cnt, d))
    active = [(d, lv, cnt) for d, lv, cnt in days if cnt > 0 or lv > 0]
    # streak (today may still be empty)
    byd = {d: (lv, cnt) for d, lv, cnt in days}
    cur = days[-1][0]
    if byd[cur][0] == 0 and byd[cur][1] == 0: cur -= dt.timedelta(days=1)
    streak = 0
    while cur in byd and (byd[cur][0] > 0 or byd[cur][1] > 0):
        streak += 1; cur -= dt.timedelta(days=1)
    body, months, seen = [], [], set()
    nweeks = max(weeks) + 1
    for w in sorted(weeks):
        cells = []
        for dow, lv, cnt, d in weeks[w]:
            x, y = x0 + w * pitch, y0 + dow * pitch
            r = radii[lv]
            pulse = ""
            if lv > 0:
                pulse = f'<animate attributeName="r" values="{r};{r*1.4:.1f};{r}" dur="{2.4+(w%5)*.3:.1f}s" repeatCount="indefinite"/>'
            cells.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{colors[lv]}">{pulse}</circle>')
            if d.day <= 7 and (d.year, d.month) not in seen and dow == 0:
                seen.add((d.year, d.month)); months.append((x, d.strftime("%b").upper()))
        body.append(reveal("".join(cells), 0.2 + w * 0.035, C, 0.5, 0, 1.0))
    for x, m in months:
        body.append(f'<text x="{x:.1f}" y="{y0-16}" class="sm" letter-spacing="1.5">{m}</text>')
    if active:
        d, lv, cnt = active[-1]
        w = (d - sun).days // 7; dow = (d.weekday() + 1) % 7
        x, y = x0 + w * pitch, y0 + dow * pitch
        body.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="none" stroke="#fff"><animate attributeName="r" values="6;20" dur="2s" repeatCount="indefinite"/><animate attributeName="opacity" values=".9;0" dur="2s" repeatCount="indefinite"/></circle>'
                    f'<text x="{x-14:.1f}" y="{y+4:.1f}" class="sm" text-anchor="end">latest</text>')
    lg = "".join(f'<circle cx="{820+i*18}" cy="278" r="{radii[i]}" fill="{colors[i]}"/>' for i in range(5))
    body.append(f'<text x="40" y="282" class="sm">{streak} day current streak · {len(active)} active days · {total} contributions in the last year</text>'
                f'<text x="796" y="282" class="sm" text-anchor="end">less</text>{lg}<text x="920" y="282" class="sm">more</text>')
    return wrap(316, "ACTIVITY · EVERY DAY LEAVES A TRACE", "".join(body), "Every day leaves a trace"), streak, len(active)


GH = "M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"

def card_cta():
    C = 12
    rows = [("GITHUB", f"@{USER}"), ("EMAIL", EMAIL), ("LINKEDIN", LINKEDIN)]
    out = [f'<g transform="translate(40 96) scale(1.6)" fill="{TXT}"><path d="{GH}"/></g>']
    for i, (a, b) in enumerate(rows):
        y = 150 + i * 34
        out.append(reveal(f'<text x="40" y="{y}" class="eb">{a}</text><text x="150" y="{y}" font-size="14" fill="{TXT}">{esc(b)}</text>', 0.5 + i * 0.3, C, 0.7, 10))
    out.append(f'<circle cx="46" cy="252" r="4" fill="#34d399"><animate attributeName="opacity" values="1;.2;1" dur="1.4s" repeatCount="indefinite"/></circle>'
               f'<text x="60" y="256" font-size="13" fill="#34d399">{esc(OPEN_TO)}</text>')
    rip = "".join(f'<circle cx="830" cy="150" r="40" fill="none" stroke="{IND}"><animate attributeName="r" values="40;118" dur="4.5s" begin="{i*1.5}s" repeatCount="indefinite"/>'
                  f'<animate attributeName="opacity" values=".55;0" dur="4.5s" begin="{i*1.5}s" repeatCount="indefinite"/></circle>' for i in range(3))
    out.append(rip + f'<circle cx="830" cy="150" r="40" fill="{IND}" fill-opacity=".18" stroke="{IND}"/>'
               f'<circle cx="830" cy="150" r="12" fill="{IND}"><animate attributeName="r" values="12;16;12" dur="2.4s" repeatCount="indefinite"/></circle>')
    return wrap(290, "CONTACT · NEXT CHAPTER", "".join(out), "Build the next chapter")


# ───────────────────────── 5. RUN ─────────────────────────
def main():
    os.makedirs(OUT, exist_ok=True)
    here = os.path.dirname(os.path.abspath(__file__))
    portrait = json.load(open(os.path.join(here, "portrait.json")))
    repos = fetch_repos()
    followers = fetch_followers()
    days, total = fetch_calendar()
    stars = sum(r["stars"] for r in repos)
    stats = [("REPOSITORIES", str(len(repos))), ("STARS", str(stars)), ("CONTRIBUTIONS", str(total)), ("FOLLOWERS", str(followers))]
    cnt = {}
    for r in repos:
        if r["lang"] and r["name"] != USER: cnt[r["lang"]] = cnt.get(r["lang"], 0) + 1
    tot = sum(cnt.values()) or 1
    langs = sorted(((k, v, round(v * 100 / tot)) for k, v in cnt.items()), key=lambda x: -x[1])
    trace, streak, active = card_trace(days, total)
    files = {"hero": card_hero(stats, portrait), "ideas": card_ideas(langs), "tools": card_tools(langs),
             "universe": card_universe(repos, stars), "timeline": card_timeline(repos),
             "momentum": card_momentum(stats), "trace": trace, "cta": card_cta()}
    for name, svg in files.items():
        open(os.path.join(OUT, f"{name}.svg"), "w", encoding="utf-8").write(svg)
        print(f"wrote {OUT}/{name}.svg ({len(svg)//1024} KB)")
    json.dump(dict(repos=repos, langs=langs, stats=stats, streak=streak, active=active, total=total),
              open(os.path.join(OUT, "data.json"), "w"), indent=1)
    print("streak", streak, "active", active, "langs", langs)

if __name__ == "__main__":
    main()
