#!/usr/bin/env python3
"""Build the Wellness Retreats, Spas & Events Radar static site.

Usage:  python3 build_site.py [path/to/master-list.json]
Default data: /workspace/wellness-radar/master-list.json (falls back to ./data/master-list.json).
Writes site/index.html, site/listings/<id>.html, site/img/listings/*.webp, site/robots.txt.
Photo choices and credits: photos/photos.json (candidates in cand/, made by photos/harvest.py and photos/extra.py).
Look and feel copied from the moto trips / Legendary Roads site (overview toggle + road detail pages). No voting.
Never invents facts: missing values are shown as "Not listed"; descriptions are labeled as operator descriptions.
"""
import json, html, os, re, sys, shutil, datetime, calendar
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = HERE  # repo root is the published site (Render publish path ./, like moto-trips-2027)
def data_path():
    if len(sys.argv) > 1: return sys.argv[1]
    for p in ('/workspace/wellness-radar/master-list.json', os.path.join(HERE, 'data', 'master-list.json')):
        if os.path.exists(p): return p
    sys.exit('master-list.json not found')

E = lambda s: html.escape(str(s if s is not None else ''), quote=True)
def val(s):
    s = (s or '').strip()
    return s if s else 'Not listed'

CATS = [
    ('Retreats', 'retreats', 'Retreats'),
    ('Spas & Bathhouses', 'spas', 'Spas & Bathhouses'),
    ('Parties, Dances & Events', 'events', 'Events'),
]
CAT_SLUG = {c[0]: c[1] for c in CATS}
CAT_SHORT = {c[0]: c[2] for c in CATS}

MONTHS = {m: i for i, m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'], 1)}
MFULL = list(calendar.month_name)

def parse_ranges(dates):
    """Return list of (start_date, end_date, label) for explicit 2027 day ranges in the dates string. Conservative: only patterns it fully understands."""
    out = []
    if '2027' not in dates: return out
    # strip parenthetical notes
    s = re.sub(r'\([^)]*\)', '', dates)
    for part in re.split(r'\s*(?:&|,|;)\s*', s):
        p = part.replace('2027', '').strip()
        m = re.match(r'^([A-Z][a-z]{2})[a-z]*\.?\s+(\d{1,2})\s*[–-]\s*(?:([A-Z][a-z]{2})[a-z]*\.?\s+)?(\d{1,2})$', p)
        if m:
            m1 = MONTHS.get(m.group(1)); m2 = MONTHS.get(m.group(3)) if m.group(3) else m1
            if m1 and m2:
                out.append((datetime.date(2027, m1, int(m.group(2))), datetime.date(2027, m2, int(m.group(4))), part.strip()))
            continue
        m = re.match(r'^([A-Z][a-z]{2})[a-z]*\.?\s+(\d{1,2})$', p)
        if m and MONTHS.get(m.group(1)):
            d = datetime.date(2027, MONTHS[m.group(1)], int(m.group(2))); out.append((d, d, part.strip()))
    return out

def fmt_date(d):
    return d.strftime('%b ') + str(d.day) + d.strftime(', %Y')

def placeholder(path, name, cat):
    W, H = 800, 500
    im = Image.new('RGB', (W, H), '#e9dfcf'); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(238 - 18*t), int(228 - 22*t), int(212 - 24*t)))
    d.rounded_rectangle([28, 28, W-28, H-28], radius=22, outline='#b9a88f', width=3)
    try:
        f1 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 40)
        f2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 26)
    except Exception:
        f1 = f2 = ImageFont.load_default()
    d.text((W/2, 200), 'Photo not available', font=f1, fill='#5e2a16', anchor='mm')
    # wrap name
    words, lines, cur = name.split(), [], ''
    for w in words:
        if len(cur + ' ' + w) > 40: lines.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    lines.append(cur)
    for i, ln in enumerate(lines[:3]):
        d.text((W/2, 262 + i*36), ln, font=f2, fill='#3a3631', anchor='mm')
    im.save(path, 'WEBP', quality=80, method=6)

CSS_BASE = r'''
:root{--ink:#1d1b19;--mute:#5f5a54;--line:#e6e0d8;--bg:#faf7f2;--card:#fff;--accent:#8a3a1f;--accent2:#5e2a16;--sand:#f1e9dc;--ok:#2f6b3a;--okbg:#eaf0e1;--open:#8a5a12;--openbg:#f7eedc;--warn:#b4381e;--warnbg:#fbece7}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:var(--ink);background:var(--bg)}
a{color:var(--accent2)}
.hero{display:none}.hero[data-view="retreats"]{display:flex}
.hero{position:relative;min-height:60vh;display:flex;align-items:flex-end;color:#fff;overflow:hidden;background:#241b17}
.hero-photos{position:absolute;inset:0;display:grid;grid-template-columns:repeat(5,1fr)}
.hero-photos div{background-size:cover;background-position:center}
.hero::before{content:"";position:absolute;inset:0;z-index:1;background:linear-gradient(180deg,rgba(0,0,0,.22) 0%,rgba(0,0,0,.78) 100%)}
.hero .in{position:relative;z-index:2;max-width:1040px;margin:0 auto;padding:72px 20px 36px;width:100%}
.eyebrow{font-size:13px;letter-spacing:.12em;text-transform:uppercase;opacity:.92}
h1{font-size:clamp(30px,6.4vw,54px);line-height:1.08;margin:8px 0 12px}
.hero p{margin:0;font-size:18px;max-width:38em}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}
.chip{background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.35);border-radius:999px;padding:6px 12px;font-size:14px}
nav{position:sticky;top:0;z-index:5;background:rgba(250,247,242,.95);backdrop-filter:blur(6px);border-bottom:1px solid var(--line)}
nav .in{max-width:1040px;margin:0 auto;display:flex;gap:4px;overflow-x:auto;padding:0 12px}
nav a{white-space:nowrap;padding:12px 10px;font-size:14px;text-decoration:none;color:var(--mute)}
nav a:hover{color:var(--accent)}
main{max-width:1040px;margin:0 auto;padding:8px 20px 56px}
section{padding-top:36px;scroll-margin-top:56px}
h2{font-size:26px;margin:0 0 14px}
h3{font-size:17px;margin:0 0 6px}
p{margin:0 0 10px}
.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px}
.big{font-size:28px;font-weight:700;line-height:1.1}
.lab{font-size:13px;color:var(--mute);margin-top:4px}
.note{background:var(--sand);border-left:4px solid var(--accent);border-radius:8px;padding:12px 14px;margin:14px 0;font-size:15px}
.trips{display:grid;gap:16px;grid-template-columns:repeat(2,1fr)}
.trip{background:var(--card);border:1px solid var(--line);border-radius:16px;overflow:hidden;display:flex;flex-direction:column}
.trip .ph{display:block;position:relative}
.trip .ph img{width:100%;height:220px;object-fit:cover;display:block}
.trip .body{padding:16px 16px 18px;display:flex;flex-direction:column;flex:1}
.trip .body p.focus{flex:1}
.trip h3 a{color:var(--ink);text-decoration:none}
.trip h3 a:hover{color:var(--accent)}
.meta{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:4px 0 8px}
.price{display:inline-block;font-size:12.5px;font-weight:650;background:var(--sand);color:var(--accent2);border-radius:999px;padding:4px 10px}
.price.na{color:var(--mute);font-weight:500}
.tag{display:inline-block;font-size:11px;letter-spacing:.08em;text-transform:uppercase;font-weight:700;border-radius:999px;padding:4px 9px}
.tag.locked{background:var(--okbg);color:var(--ok)}
.tag.open{background:var(--openbg);color:var(--open)}
.tag.new{background:#e6eef7;color:#1f4e79}
.btn{display:inline-block;background:var(--accent);color:#fff;text-decoration:none;padding:10px 16px;border-radius:10px;font-weight:600;margin-top:10px;margin-right:8px;align-self:flex-start}
.btn:hover{background:var(--accent2)}
.btn.ghost{background:transparent;color:var(--accent2);border:1px solid var(--line)}
.tw{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:0 -4px;padding:0 4px}
table.lst{width:100%;min-width:760px;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:12px;overflow:hidden;font-size:14.5px}
table.lst th,table.lst td{padding:10px 12px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}
table.lst th{background:var(--sand);font-size:12.5px;text-transform:uppercase;letter-spacing:.06em}
.small{font-size:13px;color:var(--mute)}
footer{background:#241b17;color:#e9e1d6;padding:34px 20px;text-align:center;font-size:14px}
footer .q{font-size:20px;font-weight:700;color:#fff;margin-bottom:8px}
footer a{color:#f2c9bd}
footer .src{max-width:1040px;margin:18px auto 0;text-align:left;font-size:12.5px;opacity:.9}
.viewbar{background:var(--bg);border-bottom:1px solid var(--line)}
.viewbar .in{max-width:1040px;margin:0 auto;padding:14px 20px 12px;display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.viewbar .vl{font-size:13px;letter-spacing:.1em;text-transform:uppercase;color:var(--mute);font-weight:600}
.segtoggle{display:inline-flex;background:var(--sand);border:1px solid var(--line);border-radius:999px;padding:4px;gap:2px}
.segtoggle a{display:inline-block;padding:9px 20px;border-radius:999px;text-decoration:none;font-weight:650;font-size:15px;color:var(--accent2);white-space:nowrap}
.segtoggle a[aria-selected="true"]{background:var(--accent);color:#fff;box-shadow:0 1px 2px rgba(0,0,0,.15)}
.segtoggle a:focus-visible{outline:3px solid #d9a58f;outline-offset:2px}
.view{display:none}
.view.active{display:block}
.tl{display:grid;gap:12px;grid-template-columns:repeat(4,1fr)}
.tlm{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 14px}
.tlm h3{font-size:15px;margin:0 0 6px}
.tlm ul{list-style:none;margin:0;padding:0}
.tlm li{font-size:13.5px;margin:6px 0;padding-left:12px;border-left:3px solid var(--line)}
.tlm li.c-retreats{border-color:#8a3a1f}.tlm li.c-spas{border-color:#2b6f8a}.tlm li.c-events{border-color:#6b3f8f}
.tlm li .d{display:block;color:var(--mute);font-size:12.5px}
.tlm.empty{opacity:.6}
.legend2{display:flex;gap:16px;flex-wrap:wrap;font-size:13.5px;margin:0 0 12px}
.legend2 span::before{content:"";display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px;background:var(--c)}
@media (max-width:900px){.trips{grid-template-columns:1fr}.hero{min-height:54vh}.tl{grid-template-columns:repeat(2,1fr)}}
@media (max-width:520px){main{padding:4px 16px 48px}.hero-photos{grid-template-columns:1fr 1fr}.hero-photos div:nth-child(5){display:none}.trip .ph img{height:190px}.viewbar .in{padding:12px 16px 10px}.segtoggle{width:100%}.segtoggle a{flex:1;text-align:center;padding:10px 6px;font-size:14px}.viewbar .vl{display:none}.tl{grid-template-columns:1fr}}
@media print{nav,.btn,.viewbar{display:none}.view{display:block}}
'''

DETAIL_CSS = r'''
:root{--ink:#1d1b19;--mute:#5f5a54;--line:#e6e0d8;--bg:#faf7f2;--card:#fff;--accent:#8a3a1f;--accent2:#5e2a16;--sand:#f1e9dc}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;color:var(--ink);background:var(--bg)}
a{color:var(--accent2)}
.hero{position:relative;min-height:62vh;display:flex;align-items:flex-end;color:#fff;background:#241b17;overflow:hidden}
.hero>img.bg{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.hero::before{content:"";position:absolute;inset:0;z-index:1;background:linear-gradient(180deg,rgba(0,0,0,.25) 0%,rgba(0,0,0,.72) 100%)}
.hero .in{position:relative;z-index:2;max-width:860px;margin:0 auto;padding:72px 20px 36px;width:100%}
.eyebrow{font-size:13px;letter-spacing:.12em;text-transform:uppercase;opacity:.9}
h1{font-size:clamp(30px,7vw,52px);line-height:1.08;margin:8px 0 12px}
.hero p{margin:0;font-size:18px;max-width:36em}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:18px}
.chip{background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.35);border-radius:999px;padding:6px 12px;font-size:14px}
.credit{max-width:860px;margin:6px auto 0;padding:0 20px;font-size:11.5px;color:var(--mute)}
.credit a{color:var(--mute)}
nav{position:sticky;top:0;z-index:500;background:rgba(250,247,242,.94);backdrop-filter:blur(6px);border-bottom:1px solid var(--line);margin-top:8px}
nav .in{max-width:860px;margin:0 auto;display:flex;gap:4px;overflow-x:auto;padding:0 12px}
nav a{white-space:nowrap;padding:12px 10px;font-size:14px;text-decoration:none;color:var(--mute)}
nav a:hover{color:var(--accent)}
nav a.home{font-weight:700;color:var(--accent2)}
main{max-width:860px;margin:0 auto;padding:8px 20px 56px}
section{padding-top:36px;scroll-margin-top:52px}
h2{font-size:26px;margin:0 0 14px}
p{margin:0 0 10px}
.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(180px,1fr))}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px}
.big{font-size:24px;font-weight:700;line-height:1.15}
.big.sm{font-size:18px}
.lab{font-size:13px;color:var(--mute);margin-top:4px}
.note{background:var(--sand);border-left:4px solid var(--accent);border-radius:8px;padding:12px 14px;margin:14px 0;font-size:15px}
dl.kv{display:grid;grid-template-columns:170px 1fr;gap:8px 16px;margin:12px 0;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
dl.kv dt{font-weight:700;color:var(--accent2)}
dl.kv dd{margin:0}
@media(max-width:600px){dl.kv{grid-template-columns:1fr;gap:2px}dl.kv dd{margin-bottom:8px}}
.tag{display:inline-block;font-size:11px;letter-spacing:.08em;text-transform:uppercase;font-weight:700;border-radius:999px;padding:4px 9px;background:var(--sand);color:var(--accent2)}
.tag.new{background:#e6eef7;color:#1f4e79}
.btn{display:inline-block;background:var(--accent);color:#fff;text-decoration:none;padding:11px 18px;border-radius:10px;font-weight:600;margin-top:6px}
.btn:hover{background:var(--accent2)}
.dom{font-size:14px;color:var(--mute);margin-left:10px}
.pn{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-top:36px;padding-top:16px;border-top:1px solid var(--line)}
footer{background:#241b17;color:#e9e1d6;padding:34px 20px;text-align:center;font-size:14px}
footer .q{font-size:20px;font-weight:700;color:#fff;margin-bottom:8px}
footer a{color:#f2c9bd}
footer .src{max-width:860px;margin:14px auto 0;font-size:12.5px;opacity:.9}
.small{font-size:13px;color:var(--mute)}
@media (max-width:520px){main{padding:4px 16px 48px}.hero{min-height:56vh}}
'''

def domain(u):
    return re.sub(r'^www\.', '', re.sub(r'^https?://', '', u).split('/')[0])

def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{MFULL[d.month]} {d.day}, {d.year}"

def main():
    dp = data_path()
    data = json.load(open(dp))
    items = data['items']
    updated = data.get('lastUpdated', '')
    photos = json.load(open(os.path.join(HERE, 'photos', 'photos.json')))
    os.makedirs(os.path.join(SITE, 'img', 'listings'), exist_ok=True)
    os.makedirs(os.path.join(SITE, 'listings'), exist_ok=True)
    # remove stale detail pages
    for f in os.listdir(os.path.join(SITE, 'listings')):
        os.remove(os.path.join(SITE, 'listings', f))

    imginfo = {}
    for it in items:
        k = it['id']; p = photos.get(k, {"placeholder": True, "note": "No photo chosen yet."})
        dst = os.path.join(SITE, 'img', 'listings', k + '.webp')
        if p.get('placeholder') or not os.path.exists(os.path.join(HERE, 'cand', p.get('cand', '') + '.webp')):
            placeholder(dst, it['name'], it['category'])
            imginfo[k] = dict(placeholder=True, alt=f"Photo not available: {it['name']}", credit='', source='', caption='', note=p.get('note', ''))
        else:
            shutil.copyfile(os.path.join(HERE, 'cand', p['cand'] + '.webp'), dst)
            imginfo[k] = dict(placeholder=False, alt=p['alt'], credit=p['credit'], source=p.get('source', ''), caption=p.get('caption', ''), note='')

    bycat = {c[0]: [i for i in items if i['category'] == c[0]] for c in CATS}
    unknown = [i for i in items if i['category'] not in CAT_SLUG]
    if unknown: print('WARNING unknown categories:', [i['id'] for i in unknown])

    def price_chip(it):
        pr = val(it.get('priceRange'))
        return f'<span class="price{" na" if pr in ("Not listed",) else ""}">{E(pr)}</span>'

    def card(it):
        k = it['id']; im = imginfo[k]; slug = CAT_SLUG[it['category']]
        tags = f'<span class="tag locked">{E(CAT_SHORT[it["category"]])}</span>'
        if it.get('status') == 'New': tags += ' <span class="tag new">New this week</span>'
        cap = f'<div class="lab">{E(im["caption"])}</div>' if im['caption'] else ''
        return f'''    <article class="trip">
      <a class="ph" href="listings/{k}.html"><img src="img/listings/{k}.webp" alt="{E(im['alt'])}" loading="lazy"></a>
      <div class="body">
        <div>{tags}</div>
        <h3 style="margin-top:8px"><a href="listings/{k}.html">{E(it['name'])}</a></h3>
        <div class="lab">{E(val(it.get('location')))}</div>
        <div class="lab">Dates: {E(val(it.get('dates')))}</div>
        <div class="meta">{price_chip(it)}</div>
        <p class="focus">{E(val(it.get('focus')))}</p>{cap}
        <a class="btn" href="listings/{k}.html">Open the {E(it['name'])} page</a>
      </div>
    </article>'''

    # hero photos per view: first 5 non-placeholder
    def hero_tiles(cat):
        ids = [i['id'] for i in bycat[cat] if not imginfo[i['id']]['placeholder']][:5]
        while len(ids) < 5: ids.append(ids[len(ids) % max(1, len(ids))] if ids else None)
        return '\n'.join(f'    <div style="background-image:url(img/listings/{i}.webp)"></div>' for i in ids if i)

    regions = sorted({i.get('region', '') for i in items if i.get('region')})
    n_new = sum(1 for i in items if i.get('status') == 'New')

    heroes = []
    blurbs = {
        'Retreats': 'Longevity, wellness and meditation retreats, from nearby Oklahoma lodges to destination resorts.',
        'Spas & Bathhouses': 'Thermal spas, hot springs and social bathhouses, from Oklahoma-drivable Colorado to Iceland and New York.',
        'Parties, Dances & Events': 'Sober morning dance parties, sauna socials, ecstatic dance festivals and longevity summits.',
    }
    for cat, slug, short in CATS:
        chips = ''.join(f'<span class="chip">{E(i["name"])}</span>' for i in bycat[cat][:5])
        heroes.append(f'''<header class="hero hero-{slug}" data-view="{slug}">
  <div class="hero-photos" aria-hidden="true">
{hero_tiles(cat)}
  </div>
  <div class="in">
    <div class="eyebrow">Wellness radar · {E(short)} · {len(bycat[cat])} listings</div>
    <h1>Wellness Retreats, Spas &amp; Events</h1>
    <p>{E(blurbs[cat])}</p>
    <div class="chips">{chips}</div>
  </div>
</header>''')

    tabs = '\n      '.join(
        f'<a href="#{slug}" id="tab-{slug}" role="tab" aria-selected="{"true" if n == 0 else "false"}" aria-controls="view-{slug}" data-view="{slug}">{E(short)} ({len(bycat[cat])})</a>'
        for n, (cat, slug, short) in enumerate(CATS))

    # timeline
    per_month = {m: [] for m in range(1, 13)}
    dated_ids = set(); undated = []
    for it in items:
        rs = parse_ranges(it.get('dates', ''))
        if not rs:
            undated.append(it); continue
        dated_ids.add(it['id'])
        for a, b, lab in rs:
            for m in range(a.month, b.month + 1):
                per_month[m].append((a, it, lab))
    months_html = []
    for m in range(1, 13):
        lis = []
        for a, it, lab in sorted(per_month[m], key=lambda x: x[0]):
            rng = it['dates']
            lis.append(f'<li class="c-{CAT_SLUG[it["category"]]}"><a href="listings/{it["id"]}.html">{E(it["name"])}</a><span class="d">{E(rng)}</span></li>')
        months_html.append(f'<div class="tlm{"" if lis else " empty"}"><h3>{MFULL[m]} 2027</h3><ul>{"".join(lis) if lis else "<li class=small>No dated listings</li>"}</ul></div>')
    undated_html = '; '.join(f'<a href="listings/{i["id"]}.html">{E(i["name"])}</a> ({E(val(i.get("dates")))})' for i in undated)

    views = []
    for cat, slug, short in CATS:
        rows = '\n'.join(
            f'<tr><td><a href="listings/{i["id"]}.html">{E(i["name"])}</a></td><td>{E(val(i.get("location")))}</td><td>{E(val(i.get("dates")))}</td><td>{E(val(i.get("priceRange")))}</td><td>{E(val(i.get("region")))}</td></tr>'
            for i in bycat[cat])
        credits = '; '.join(sorted({f'{i["name"]}: {imginfo[i["id"]]["credit"]}' for i in bycat[cat] if not imginfo[i["id"]]['placeholder']}))
        ph = [i['name'] for i in bycat[cat] if imginfo[i['id']]['placeholder']]
        views.append(f'''<div id="view-{slug}" class="view" data-view="{slug}">
<section id="{slug}-list">
  <h2>{E(cat if cat != "Parties, Dances & Events" else "Parties, dances & events")}</h2>
  <div class="trips">
{chr(10).join(card(i) for i in bycat[cat])}
  </div>
  <p class="small" style="margin-top:12px">Photos: {E(credits)}.{(" Placeholder shown for: " + E(", ".join(ph)) + ".") if ph else ""}</p>
</section>
<section id="{slug}-table">
  <h2>At a glance: {E(short.lower())}</h2>
  <div class="tw"><table class="lst"><thead><tr><th>Name</th><th>Location</th><th>Dates</th><th>Price</th><th>Region</th></tr></thead><tbody>
{rows}
  </tbody></table></div>
</section>
</div>''')

    nav = ''.join(f'<a href="#{slug}">{E(short)}</a>' for cat, slug, short in CATS) + '<a href="#timeline">2027 timeline</a><a href="#about">About this list</a>'

    js = r'''<script>
/* Category switch: Retreats | Spas & Bathhouses | Events. View chosen by hash (#spas, #events, or #spas-list etc.), default Retreats. */
(function(){
  var views=['retreats','spas','events'];
  function wanted(){
    var h=(location.hash||'').replace('#','');
    for(var i=0;i<views.length;i++){ if(h===views[i]||h.indexOf(views[i]+'-')===0) return views[i]; }
    var q=new URLSearchParams(location.search).get('view');
    return views.indexOf(q)>=0?q:'retreats';
  }
  function apply(scroll){
    var v=wanted();
    views.forEach(function(s){
      var on=s===v;
      document.querySelectorAll('[data-view="'+s+'"]').forEach(function(el){
        if(el.classList.contains('hero')||el.classList.contains('view')) el.style.display=on?(el.classList.contains('hero')?'flex':'block'):'none';
      });
      document.getElementById('tab-'+s).setAttribute('aria-selected',String(on));
    });
    if(scroll){
      var h=location.hash;
      if(h&&views.indexOf(h.replace('#',''))<0){var el=null;try{el=document.querySelector(h)}catch(e){}if(el){el.scrollIntoView();return;}}
      window.scrollTo(0,0);
    }
  }
  document.querySelectorAll('.segtoggle a').forEach(function(a){
    a.addEventListener('click',function(e){e.preventDefault();history.pushState(null,'',location.pathname+'#'+a.getAttribute('data-view'));apply(true);});
  });
  window.addEventListener('hashchange',function(){apply(true)});
  window.addEventListener('popstate',function(){apply(true)});
  apply(false);
  if(location.hash){var el=null;try{el=document.querySelector(location.hash)}catch(e){}if(el&&views.indexOf(location.hash.replace('#',''))<0)setTimeout(function(){el.scrollIntoView()},50);}
})();
</script>'''

    index = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Wellness Retreats, Spas &amp; Events Radar</title>
<meta name="description" content="A running list of wellness and longevity retreats, thermal spas and bathhouses, and sober wellness parties, dances and events, checked weekly.">
<style>{CSS_BASE}</style>
</head>
<body>

{chr(10).join(heroes)}

<div class="viewbar" id="viewbar">
  <div class="in">
    <span class="vl" id="viewbar-label">Show</span>
    <div class="segtoggle" role="tablist" aria-labelledby="viewbar-label">
      {tabs}
    </div>
  </div>
</div>

<nav><div class="in">{nav}</div></nav>

<main>
<section id="glance">
  <h2>At a glance</h2>
  <div class="grid">
    <div class="card"><div class="big">{len(items)} listings</div><div class="lab">On the master list, last updated {E(long_date(updated)) if updated else "Not listed"}</div></div>
    <div class="card"><div class="big">{len(bycat["Retreats"])} retreats</div><div class="lab">Wellness, longevity and meditation retreats</div></div>
    <div class="card"><div class="big">{len(bycat["Spas & Bathhouses"])} spas</div><div class="lab">Thermal spas, hot springs and bathhouses</div></div>
    <div class="card"><div class="big">{len(bycat["Parties, Dances & Events"])} events</div><div class="lab">Parties, dances, festivals and summits</div></div>
  </div>
  <div class="note"><strong>Nothing here is booked.</strong> This is a research list for family and friends. Dates, prices and descriptions come from operator or press listings as recorded on the master list and can change. Descriptions are the operators' own descriptions, not verified health claims. Check the official site before planning. {n_new} listings were added in the latest weekly check.</div>
</section>

{chr(10).join(views)}

<section id="timeline">
  <h2>2027 timeline</h2>
  <p>Listings with specific 2027 dates, placed in each month they run. A listing that spans months appears in each one.</p>
  <div class="legend2"><span style="--c:#8a3a1f">Retreats</span><span style="--c:#2b6f8a">Spas &amp; Bathhouses</span><span style="--c:#6b3f8f">Events</span></div>
  <div class="tl">
    {chr(10).join(months_html)}
  </div>
  <p class="small" style="margin-top:12px">Year-round, weekly, season-only or undated listings not placed on the timeline: {undated_html}.</p>
</section>

<section id="about">
  <h2>About this list</h2>
  <p>Last updated {E(long_date(updated)) if updated else "Not listed"}. Listings are checked weekly for new retreats, spas and events.</p>
  <p class="small">Regions on the list: {E(", ".join(regions))}. Prices are shown as published; "Not listed" means no price was recorded.</p>
</section>
</main>

<footer>
  <div class="q">Questions: ask Jay</div>
  <div>Last updated {E(long_date(updated)) if updated else "Not listed"}. Listings are checked weekly. Details can change; nothing here is booked.</div>
  <div class="src">Shared with family and friends. Dates, prices and descriptions are from operator or press listings; descriptions are operator descriptions, not verified health claims.</div>
</footer>

{js}
</body>
</html>
'''
    open(os.path.join(SITE, 'index.html'), 'w').write(index)

    # detail pages
    order = []
    for cat, slug, short in CATS: order += bycat[cat]
    for idx, it in enumerate(order):
        k = it['id']; im = imginfo[k]; slug = CAT_SLUG[it['category']]
        prev_ = order[idx-1] if idx > 0 else None
        next_ = order[idx+1] if idx < len(order)-1 else None
        credit = ''
        if im['placeholder']:
            credit = f'Photo not available.{" " + E(im["note"]) if im["note"] else ""}'
        else:
            src = f', <a href="{E(im["source"])}" rel="noopener noreferrer" target="_blank">source</a>' if im['source'] else ''
            credit = (E(im['caption']) + ' · ' if im['caption'] else '') + 'Photo: ' + E(im['credit']) + src
        newtag = ' <span class="tag new">New this week</span>' if it.get('status') == 'New' else ''
        chips = f'<span class="chip">{E(val(it.get("dates")))}</span><span class="chip">{E(val(it.get("priceRange")))}</span><span class="chip">{E(val(it.get("region")))}</span>'
        page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>{E(it['name'])} · Wellness Radar</title>
<meta name="description" content="{E(it['name'])}, {E(val(it.get('location')))}. From the Wellness Retreats, Spas &amp; Events Radar.">
<style>{DETAIL_CSS}</style>
</head>
<body>
<header class="hero">
  <img class="bg" src="../img/listings/{k}.webp" alt="{E(im['alt'])}">
  <div class="in">
    <div class="eyebrow">{E(it['category'])} · {E(val(it.get('location')))}</div>
    <h1>{E(it['name'])}</h1>
    <div class="chips">{chips}</div>
  </div>
</header>
<div class="credit">{credit}</div>
<nav><div class="in"><a class="home" href="../index.html#{slug}">All listings · {E(CAT_SHORT[it['category']])}</a><a href="#glance">At a glance</a><a href="#about">About</a><a href="#link">Official link</a></div></nav>

<main>

<section id="glance">
  <h2>At a glance</h2>
  <div class="grid">
    <div class="card"><div class="big sm">{E(val(it.get('location')))}</div><div class="lab">Location</div></div>
    <div class="card"><div class="big sm">{E(val(it.get('dates')))}</div><div class="lab">Dates</div></div>
    <div class="card"><div class="big sm">{E(val(it.get('priceRange')))}</div><div class="lab">Price</div></div>
    <div class="card"><div class="big sm">{E(val(it.get('region')))}</div><div class="lab">Region</div></div>
  </div>
  <p style="margin-top:12px"><span class="tag">{E(it['category'])}</span>{newtag}</p>
</section>

<section id="about">
  <h2>About</h2>
  <p>{E(val(it.get('focus')))}</p>
  <p class="small">Operator description, as recorded on the master list (added {E(val(it.get('dateAdded')))}). Not a verified health claim.</p>
  <dl class="kv">
    <dt>Location</dt><dd>{E(val(it.get('location')))}</dd>
    <dt>Dates</dt><dd>{E(val(it.get('dates')))}</dd>
    <dt>Price</dt><dd>{E(val(it.get('priceRange')))}</dd>
    <dt>Region</dt><dd>{E(val(it.get('region')))}</dd>
    <dt>Category</dt><dd>{E(it['category'])}</dd>
    <dt>Added to list</dt><dd>{E(val(it.get('dateAdded')))}</dd>
  </dl>
</section>

<section id="link">
  <h2>Official link</h2>
  <p><a class="btn" href="{E(it['url'])}" target="_blank" rel="noopener noreferrer">Visit {E(domain(it['url']))}</a><span class="dom">Opens in a new tab</span></p>
  <div class="note">Last updated {E(long_date(updated)) if updated else "Not listed"}. Listings are checked weekly. Dates, prices and availability can change; confirm on the official site. Nothing here is booked.</div>
</section>

<div class="pn"><a href="../index.html#{slug}">Back to {E(CAT_SHORT[it['category']])}</a>{f'<a href="{prev_["id"]}.html">← {E(prev_["name"])}</a>' if prev_ else ''}{f'<a href="{next_["id"]}.html">{E(next_["name"])} →</a>' if next_ else ''}</div>
</main>

<footer>
  <div class="q">Questions: ask Jay</div>
  <div><a href="../index.html#{slug}">Back to all listings · {E(CAT_SHORT[it['category']])}</a></div>
  <div class="src">Shared with family and friends. Last updated {E(long_date(updated)) if updated else "Not listed"}; listings are checked weekly. Descriptions are operator descriptions, not verified health claims.</div>
</footer>
</body>
</html>
'''
        open(os.path.join(SITE, 'listings', k + '.html'), 'w').write(page)

    open(os.path.join(SITE, 'robots.txt'), 'w').write('User-agent: *\nDisallow: /\n')
    phs = [k for k, v in imginfo.items() if v['placeholder']]
    print(f'built {len(items)} listings, {len(items)-len(phs)} photos, {len(phs)} placeholders: {phs}')
    print('timeline dated:', len(dated_ids), 'undated:', len(undated))
    for it in items:
        print(' ', it['id'], '|', it['dates'], '|', [(str(a), str(b)) for a, b, _ in parse_ranges(it['dates'])])

if __name__ == '__main__':
    main()
