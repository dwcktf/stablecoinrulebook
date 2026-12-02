#!/usr/bin/env python3
"""Static site generator for Stablecoin Rulebook.
Usage: pip install -r requirements.txt && python build.py   ->  writes ./public
No external requests: system fonts only, self-made inline SVG mark and favicon.
"""
import html, json, re, shutil, datetime as dt
from pathlib import Path
from email.utils import format_datetime
import markdown

SITE = 'https://stablecoinrulebook.com'
NAME = 'Stablecoin Rulebook'
TAGLINE = 'Stablecoin and crypto rules, country by country, from official sources.'
PUBLISHER = 'Rulebook Research'
DISCLOSURE = 'The publisher holds crypto assets. This site explains laws and does not recommend or promote any token.'
ROOT = Path(__file__).parent
OUT = ROOT / 'public'
KST = dt.timezone(dt.timedelta(hours=9))
YEAR = 2026

COUNTRIES = [
    ('korea', 'Korea', 'Korea', 'Financial Services Commission (FSC); National Assembly'),
    ('united-states', 'United States', 'United States', 'Office of the Comptroller of the Currency (OCC); US Treasury; Congress'),
    ('european-union', 'European Union', 'European Union', 'European Securities and Markets Authority (ESMA); European Banking Authority; national authorities'),
    ('hong-kong', 'Hong Kong', 'Hong Kong', 'Hong Kong Monetary Authority (HKMA)'),
    ('singapore', 'Singapore', 'Singapore', 'Monetary Authority of Singapore (MAS)'),
    ('japan', 'Japan', 'Japan', 'Financial Services Agency (FSA)'),
]

# Status badges. Each line restates a fact from the matching post; update it when the post changes.
BADGES = {'in-force': 'In force', 'pending': 'Pending', 'proposed': 'Proposed', 'consultation': 'Consultation'}
COUNTRY_STATUS = {
    'korea': ('proposed', 'Government bill introduced 26 Nov 2026. Nothing applies yet.'),
    'united-states': ('pending', 'GENIUS Act signed 18 Jul 2025, takes effect 18 Jan 2027. The CLARITY Act is still a bill.'),
    'european-union': ('in-force', 'MiCA applies. ESMA opinion of 8 Oct 2026 on non-compliant stablecoins.'),
    'hong-kong': ('in-force', 'Stablecoins Ordinance in force since 1 Aug 2025. First two licences granted 10 Apr 2026.'),
    'singapore': ('consultation', 'Draft Payment Services Act amendments published 1 Sep 2026. Comments closed 16 Oct 2026.'),
    'japan': ('pending', 'Act No. 64 of 2026 passed. Crypto provisions start by Cabinet Order, no later than 22 Jul 2027.'),
}
POST_STATUS = {
    'korea-digital-asset-framework-bill-explained': 'proposed',
    'korea-won-stablecoin-rules-bank-majority': 'proposed',
    'genius-act-explained-us-payment-stablecoin-rules': 'pending',
    'mica-stablecoin-rules-eu-esma-opinion': 'in-force',
    'hong-kong-stablecoins-ordinance-first-licences': 'in-force',
    'singapore-stablecoin-framework-mas-consultation': 'consultation',
    'japan-crypto-securities-law-stablecoins-payment-services-act': 'pending',
    'clarity-act-status-senate-vote-3-january-2027': 'proposed',
}

# Self-made mark: a ruled page (rounded square with three rule lines and a margin line). No third-party artwork.
MARK = ('<svg class="mark" viewBox="0 0 32 32" width="30" height="30" aria-hidden="true" focusable="false">'
        '<rect width="32" height="32" rx="7" fill="#0f5257"/>'
        '<rect x="9" y="8" width="2.5" height="16" rx="1" fill="#e8b04a"/>'
        '<rect x="14" y="9" width="10" height="2.5" rx="1.25" fill="#fff"/>'
        '<rect x="14" y="14.75" width="10" height="2.5" rx="1.25" fill="#fff"/>'
        '<rect x="14" y="20.5" width="6.5" height="2.5" rx="1.25" fill="#fff"/></svg>')
FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
           '<rect width="32" height="32" rx="7" fill="#0f5257"/>'
           '<rect x="9" y="8" width="2.5" height="16" rx="1" fill="#e8b04a"/>'
           '<rect x="14" y="9" width="10" height="2.5" rx="1.25" fill="#fff"/>'
           '<rect x="14" y="14.75" width="10" height="2.5" rx="1.25" fill="#fff"/>'
           '<rect x="14" y="20.5" width="6.5" height="2.5" rx="1.25" fill="#fff"/></svg>\n')


def badge(key):
    return f'<span class="badge b-{key}">{BADGES[key]}</span>' if key else ''


def parse(path):
    t = path.read_text(encoding='utf-8')
    m = re.match(r'(?s)^---\n(.*?)\n---\n(.*)$', t)
    fm, body = {}, t
    if m:
        body = m.group(2)
        for line in m.group(1).split('\n'):
            if ':' in line:
                k, v = line.split(':', 1)
                v = v.strip()
                if len(v) >= 2 and v[0] == v[-1] == '"':
                    v = v[1:-1]
                fm[k.strip()] = v
    return fm, body


def enhance(h):
    h = h.replace('<table>', '<div class="table-wrap" tabindex="0" role="region" aria-label="Table (scrolls sideways on small screens)"><table>')
    h = h.replace('</table>', '</table></div>')
    h = re.sub(r'<blockquote>\s*<p><strong>Information only\.', '<blockquote class="notice"><p><strong>Information only.', h)
    h = re.sub(r'<blockquote>\s*<p><strong>What changed', '<blockquote class="watch"><p><strong>What changed', h)
    # an empty "Sources" heading sits right before the footnotes; keep it as the footnote title
    h = re.sub(r'<h2 id="sources">Sources</h2>\s*(<div class="footnote">)', r'\1<h2 id="sources">Sources</h2>', h)
    return h


def md(text):
    return enhance(markdown.markdown(text, extensions=['tables', 'footnotes', 'sane_lists', 'attr_list', 'toc'],
                                     extension_configs={'footnotes': {'BACKLINK_TITLE': 'Back to text'}},
                                     output_format='html5'))


def esc(s):
    return html.escape(s, quote=True)


def nice_date(s):
    d = dt.date.fromisoformat(s)
    return f'{d.day} {d.strftime("%B %Y")}'


def nav_link(href, label, current):
    cur = ' aria-current="page"' if current == href else ''
    return f'<a href="{href}"{cur}>{label}</a>'


def page(title, desc, path, body, kind='website', extra_head='', body_class=''):
    url = SITE + path
    full_title = title if title == NAME else f'{title} | {NAME}'
    section = '/' if path == '/' else ('/countries/' if path.startswith('/countries/') else
              '/stablecoin-rules-compared/' if path.startswith('/stablecoin-rules-compared/') else
              '/about/' if path.startswith('/about/') else '')
    nav = ''.join(nav_link(h, l, section) for h, l in
                  [('/', 'Home'), ('/countries/', 'Countries'), ('/stablecoin-rules-compared/', 'Compare'), ('/about/', 'About')])
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="#0f5257">
<meta property="og:type" content="{kind}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="{NAME}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="{SITE}/rss.xml">
<link rel="stylesheet" href="/style.css">
{extra_head}</head>
<body class="{body_class}">
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap bar">
    <a class="brand" href="/" aria-label="{NAME} home">{MARK}<span class="word">Stablecoin<b>Rulebook</b></span></a>
    <nav aria-label="Main">{nav}</nav>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <div class="foot-grid">
      <div>
        <p class="foot-brand">{MARK}<span class="word">Stablecoin<b>Rulebook</b></span></p>
        <p>{esc(TAGLINE)}</p>
      </div>
      <div>
        <p><strong>Disclosure.</strong> Published by {PUBLISHER}. {DISCLOSURE} Information only, not legal, tax or investment advice. No affiliate links, no ads, no tracking.</p>
      </div>
    </div>
    <p class="foot-links"><a href="/disclaimer/">Disclaimer</a><a href="/privacy/">Privacy</a><a href="/contact/">Contact</a><a href="/about/">About</a><a href="/rss.xml">RSS</a></p>
    <p class="copy">© {YEAR} {PUBLISHER}</p>
  </div>
</footer>
</body>
</html>
'''


def write(path, content):
    p = OUT / path.strip('/') / 'index.html' if not path.endswith('.html') else OUT / path.strip('/')
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding='utf-8')


def post_cards(posts):
    items = []
    for p in posts:
        items.append(
            f'<li class="card"><div class="card-top">{badge(POST_STATUS.get(p["slug"]))}'
            f'<span class="kicker">{esc(p.get("country", ""))}</span></div>'
            f'<h3><a href="/{p["slug"]}/">{esc(p["title"])}</a></h3>'
            f'<p>{esc(p["description"])}</p>'
            f'<p class="meta">Last checked <time datetime="{p["updated"]}">{nice_date(p["updated"])}</time></p></li>')
    return '<ul class="cards">' + ''.join(items) + '</ul>'


def country_board(available):
    rows = []
    for slug, label, key, _ in COUNTRIES:
        if slug not in available:
            continue
        st, note = COUNTRY_STATUS[slug]
        rows.append(f'<li class="ccard"><a href="/countries/{slug}/"><span class="cname">{esc(label)}</span>{badge(st)}'
                    f'<span class="cnote">{esc(note)}</span></a></li>')
    return '<ul class="board">' + ''.join(rows) + '</ul>'


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / 'static', OUT, dirs_exist_ok=True)
    (OUT / 'favicon.svg').write_text(FAVICON)

    posts = []
    for f in sorted((ROOT / 'content' / 'posts').glob('*.md')):
        fm, body = parse(f)
        if fm.get('draft', 'false').lower() == 'true':
            continue
        fm['body'] = body
        fm.setdefault('updated', fm['date'])
        fm['order'] = int(fm.get('order', 0))
        posts.append(fm)
    posts.sort(key=lambda p: (p['date'], p['order']), reverse=True)
    latest = max(p['updated'] for p in posts)
    urls = [('/', latest)]

    for p in posts:
        art = {'@context': 'https://schema.org', '@type': 'Article', 'headline': p['title'],
               'description': p['description'], 'datePublished': p['date'], 'dateModified': p['updated'],
               'author': {'@type': 'Organization', 'name': PUBLISHER},
               'publisher': {'@type': 'Organization', 'name': PUBLISHER},
               'mainEntityOfPage': f'{SITE}/{p["slug"]}/'}
        ld = f'<script type="application/ld+json">{json.dumps(art)}</script>\n'
        wide = ' wide' if p['slug'] == 'stablecoin-rules-compared' else ''
        country = p.get('country', '')
        cslug = next((s for s, l, k, _ in COUNTRIES if k == country), None)
        crumb = (f'<a href="/countries/{cslug}/">{esc(country)}</a>' if cslug else
                 '<a href="/stablecoin-rules-compared/">Comparison</a>')
        body = (f'<article class="article{wide}">\n<header class="art-head wrap">'
                f'<p class="crumbs"><a href="/">Home</a> <span aria-hidden="true">/</span> {crumb}</p>'
                f'<div class="art-badges">{badge(POST_STATUS.get(p["slug"]))}</div>'
                f'<h1>{esc(p["title"])}</h1>'
                f'<p class="dek">{esc(p["description"])}</p>'
                f'<p class="byline">By <strong>{PUBLISHER}</strong> · Published <time datetime="{p["date"]}">{nice_date(p["date"])}</time>'
                f' · <span class="checked">Last checked <time datetime="{p["updated"]}">{nice_date(p["updated"])}</time></span></p>'
                f'</header>\n<div class="prose wrap">\n{md(p["body"])}\n'
                f'<p class="disclosure"><strong>Disclosure.</strong> {PUBLISHER} publishes this site. {DISCLOSURE} See the <a href="/disclaimer/">disclaimer</a>.</p>\n</div>\n</article>')
        write(f'/{p["slug"]}/', page(p['title'], p['description'], f'/{p["slug"]}/', body, 'article', ld))
        urls.append((f'/{p["slug"]}/', p['updated']))

    for f in sorted((ROOT / 'content' / 'pages').glob('*.md')):
        fm, body = parse(f)
        slug = fm.get('slug', f.stem)
        b = (f'<article class="article"><header class="art-head wrap"><h1>{esc(fm["title"])}</h1></header>'
             f'<div class="prose wrap">{md(body)}</div></article>')
        write(f'/{slug}/', page(fm['title'], fm.get('description', ''), f'/{slug}/', b))
        urls.append((f'/{slug}/', '2026-12-02'))

    available = []
    for slug, label, key, regulators in COUNTRIES:
        cp = [p for p in posts if p.get('country') == key]
        if not cp:
            continue
        available.append(slug)
        upd = max(p['updated'] for p in cp)
        st, note = COUNTRY_STATUS[slug]
        body = (f'<section class="page-head"><div class="wrap">'
                f'<p class="crumbs"><a href="/">Home</a> <span aria-hidden="true">/</span> <a href="/countries/">Countries</a></p>'
                f'<h1>{esc(label)}</h1>'
                f'<div class="status-panel"><div class="sp-row"><span class="sp-label">Status</span>{badge(st)}</div>'
                f'<p class="sp-note">{esc(note)}</p>'
                f'<dl class="sp-facts"><div><dt>Authorities covered</dt><dd>{esc(regulators)}</dd></div>'
                f'<div><dt>Last checked</dt><dd><time datetime="{upd}">{nice_date(upd)}</time></dd></div>'
                f'<div><dt>Explainers</dt><dd>{len(cp)}</dd></div></dl></div>'
                f'</div></section>'
                f'<section class="wrap section"><h2>Explainers</h2>{post_cards(cp)}'
                f'<p class="more"><a href="/stablecoin-rules-compared/">Compare all six jurisdictions side by side →</a></p></section>')
        desc = f'Stablecoin and crypto rules in {label}: status, regulators and dated explainers linked to official sources.'
        write(f'/countries/{slug}/', page(f'{label}: stablecoin and crypto rules', desc, f'/countries/{slug}/', body))
        urls.append((f'/countries/{slug}/', upd))

    legend = ('<p class="legend"><span>Status key:</span> ' + ' '.join(badge(k) for k in BADGES) +
              ' <span class="legend-note">Pending means a law is passed but its main rules have not started yet.</span></p>')
    write('/countries/', page('Countries', 'Stablecoin and crypto rules by country, with the current status of each.', '/countries/',
          f'<section class="page-head"><div class="wrap"><h1>Countries</h1><p class="dek">Where each jurisdiction stands, and our dated explainers for it.</p></div></section>'
          f'<section class="wrap section">{legend}{country_board(available)}</section>'))
    urls.append(('/countries/', latest))

    home = (f'<section class="hero"><div class="wrap">'
            f'<p class="eyebrow">Regulation tracker · Last checked {nice_date(latest)}</p>'
            f'<h1>Stablecoin rules, country by country.</h1>'
            f'<p class="dek">Plain-English explainers of what each law or proposal says, who the regulator is and what happens next, '
            f'each with a link to the official text and the date we checked it.</p>'
            f'<p class="hero-cta"><a class="btn" href="/stablecoin-rules-compared/">Compare the rules</a>'
            f'<a class="btn ghost" href="/countries/">Browse countries</a></p>'
            f'<p class="hero-note">No advice · No price talk · No exchange rankings · No affiliate links</p>'
            f'</div></section>'
            f'<section class="wrap section"><h2>Where things stand</h2>{legend}{country_board(available)}</section>'
            f'<section class="wrap section"><h2>Latest explainers</h2>{post_cards(posts)}</section>')
    write('/', page(NAME, TAGLINE, '/', home, body_class='home'))

    write('/404.html', page('Page not found', 'Page not found.', '/404.html',
          '<section class="page-head"><div class="wrap"><h1>Page not found</h1><p class="dek">That page does not exist. '
          'Try the <a href="/">home page</a> or the <a href="/countries/">country list</a>.</p></div></section>'))

    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f'  <url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod></url>' for u, d in urls]
    sm.append('</urlset>')
    (OUT / 'sitemap.xml').write_text('\n'.join(sm) + '\n')

    items = []
    for p in posts:
        d = dt.datetime.fromisoformat(p['date']).replace(hour=21, tzinfo=KST)
        items.append(f'<item><title>{esc(p["title"])}</title><link>{SITE}/{p["slug"]}/</link>'
                     f'<guid isPermaLink="true">{SITE}/{p["slug"]}/</guid><pubDate>{format_datetime(d)}</pubDate>'
                     f'<description>{esc(p["description"])}</description></item>')
    rss = (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
           f'<title>{NAME}</title><link>{SITE}/</link><description>{esc(TAGLINE)}</description><language>en</language>'
           f'<atom:link href="{SITE}/rss.xml" rel="self" type="application/rss+xml"/>' + ''.join(items) + '</channel></rss>\n')
    (OUT / 'rss.xml').write_text(rss)
    print(f'built {len(posts)} posts, {len(urls)} URLs into {OUT}')


if __name__ == '__main__':
    main()
