#!/usr/bin/env python3
"""Static site generator for Stablecoin Rulebook.
Usage: pip install -r requirements.txt && python build.py   ->  writes ./public
No external requests: system fonts only, self-made favicon.
"""
import html, json, re, shutil, hashlib, datetime as dt
from pathlib import Path
from email.utils import format_datetime
import markdown

SITE = 'https://stablecoinrulebook.com'
NAME = 'Stablecoin Rulebook'
TAGLINE = 'Stablecoin rules by country, Asia first: official sources, plain English, every change dated.'
PUBLISHER = 'Rulebook Research'
DISCLOSURE = 'The publisher holds crypto assets. This site explains laws and does not recommend or promote any token.'
ROOT = Path(__file__).parent
OUT = ROOT / 'public'
KST = dt.timezone(dt.timedelta(hours=9))
YEAR = 2026
CSS_VER = hashlib.sha256((ROOT / 'static' / 'style.css').read_bytes()).hexdigest()[:10]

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

# Favicon: a serif 'S' monogram on the accent colour, drawn as a path (Liberation Serif Bold).
# The multi-size .ico (16/32/48) lives in static/favicon.ico and is copied into public/.
FAVICON = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">
  <rect width="32" height="32" fill="#7b2230"/>
  <path fill="#fbf9f4" d="M8.46 19.71H9.87L10.59 23.15Q11.26 23.93 12.62 24.46Q13.98 24.99 15.43 24.99Q20.02 24.99 20.02 21.21Q20.02 20.03 19.15 19.21Q18.28 18.4 16.41 17.76Q13.66 16.85 12.45 16.28Q11.24 15.71 10.41 14.94Q9.58 14.18 9.09 13.08Q8.59 11.99 8.59 10.39Q8.59 7.56 10.52 6.08Q12.44 4.6 16.15 4.6Q18.84 4.6 22.1 5.29V10.39H20.68L19.96 7.45Q18.33 6.26 16.15 6.26Q14.19 6.26 13.13 6.99Q12.07 7.72 12.07 9.22Q12.07 10.29 12.95 11.05Q13.83 11.81 15.7 12.4Q19.37 13.6 20.73 14.49Q22.1 15.38 22.82 16.69Q23.54 18 23.54 19.77Q23.54 26.6 15.5 26.6Q13.66 26.6 11.75 26.29Q9.84 25.98 8.46 25.46Z"/>
</svg>
'''


CHANGELOG = json.loads((ROOT / 'content' / 'changelog.json').read_text(encoding='utf-8'))


def changelog_table(slug):
    rows = []
    for e in CHANGELOG.get(slug, []):
        rows.append(f'<tr><th scope="row" data-l="Date"><time datetime="{e["date"]}">{nice_date(e["date"])}</time></th>'
                    f'<td data-l="What changed">{esc(e["what"])}</td>'
                    f'<td data-l="Official source"><a href="{esc(e["url"])}">{esc(e["src"])}</a></td>'
                    f'<td data-l="Checked" class="num"><time datetime="{e["checked"]}">{nice_date(e["checked"])}</time></td></tr>')
    return ('<div class="table-wrap" tabindex="0" role="region" aria-label="Changelog (scrolls sideways on small screens)">'
            '<table class="stand clog"><thead><tr><th>Date</th><th>What changed</th><th>Official source</th><th>Checked</th></tr></thead>'
            '<tbody>' + ''.join(rows) + '</tbody></table></div>')


def status(key):
    return f'<span class="status s-{key}">{BADGES[key]}</span>' if key else ''


def country_updated(posts, key):
    ups = [p['updated'] for p in posts if p.get('country') == key]
    slug = next((sl for sl, l, k, _ in COUNTRIES if k == key), None)
    ups += [e['checked'] for e in CHANGELOG.get(slug, [])]
    return max(ups) if ups else None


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


COUNTRIES_INDEX_DESC = 'Stablecoin and crypto rules by country, with the current status of each.'


def country_desc(label):
    return (f'Stablecoin and crypto rules in {label}: status, regulators and dated '
            'explainers linked to official sources.')


def ld_script(data):
    raw = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    parsed = json.loads(raw)
    if parsed != json.loads(json.dumps(parsed, ensure_ascii=False, separators=(',', ':'))):
        raise ValueError('JSON-LD failed to round-trip through json.loads')
    return f'<script type="application/ld+json">{raw}</script>\n'


def organization_ld():
    return {'@type': 'Organization', '@id': f'{SITE}/#organization',
            'name': PUBLISHER, 'url': f'{SITE}/'}


def website_ld():
    return {'@context': 'https://schema.org', '@graph': [
        {'@type': 'WebSite', 'name': NAME, 'url': f'{SITE}/',
         'description': TAGLINE, 'inLanguage': 'en',
         'publisher': {'@id': f'{SITE}/#organization'}},
        organization_ld(),
    ]}


def article_ld(p):
    url = f'{SITE}/{p["slug"]}/'
    return {
        '@context': 'https://schema.org',
        '@type': 'Article',
        'headline': p['title'],
        'description': p['description'],
        'datePublished': p['date'],
        'dateModified': p['updated'],
        'inLanguage': 'en',
        'author': {'@type': 'Organization', 'name': PUBLISHER},
        'publisher': {'@type': 'Organization', 'name': PUBLISHER, 'url': f'{SITE}/'},
        'mainEntityOfPage': {'@type': 'WebPage', '@id': url},
    }


def breadcrumb_ld(items):
    return {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'name': name, 'item': url}
            for i, (name, url) in enumerate(items, 1)
        ],
    }


def abs_md_links(text):
    return re.sub(r'\]\((/[^)]*)\)', lambda m: f']({SITE}{m.group(1)})', text)


def write_llms(posts, pages, available):
    summary = (f'{TAGLINE} Published by {PUBLISHER}. {DISCLOSURE} '
               'Information only; not legal, tax or investment advice.')
    lines = [f'# {NAME}', '', f'> {summary}', '']

    def item(title, url, desc):
        return f'- [{title}]({url}): {desc}'

    lines += ['## Site', '',
              item(NAME, f'{SITE}/', TAGLINE)]
    for pg in pages:
        lines.append(item(pg['title'], f'{SITE}/{pg["slug"]}/', pg['description']))
    lines.append(item('Countries', f'{SITE}/countries/', COUNTRIES_INDEX_DESC))
    lines += ['', '## Countries', '']
    for slug, label, key, _ in COUNTRIES:
        if slug in available:
            lines.append(item(label, f'{SITE}/countries/{slug}/', country_desc(label)))
    lines += ['', '## Articles', '']
    for p in posts:
        lines.append(item(p['title'], f'{SITE}/{p["slug"]}/', p['description']))
    lines.append('')
    (OUT / 'llms.txt').write_text('\n'.join(lines), encoding='utf-8')

    full = [f'# {NAME}', '', f'> {summary}', '',
            f'The sections below are the source text of each article and static page on {SITE}.',
            '']
    for p in posts:
        full += [f'# {p["title"]}', '',
                 f'- URL: {SITE}/{p["slug"]}/',
                 f'- Published: {p["date"]}',
                 f'- Last checked: {p["updated"]}']
        if p.get('country'):
            full.append(f'- Jurisdiction: {p["country"]}')
        full += ['', abs_md_links(p['body'].strip()), '', '---', '']
    for pg in pages:
        full += [f'# {pg["title"]}', '',
                 f'- URL: {SITE}/{pg["slug"]}/', '',
                 abs_md_links(pg['body'].strip()), '', '---', '']
    for slug, label, key, regulators in COUNTRIES:
        if slug not in available:
            continue
        st, note = COUNTRY_STATUS[slug]
        full += [f'# {label}', '',
                 f'- URL: {SITE}/countries/{slug}/',
                 f'- Status: {BADGES[st]}. {note}',
                 f'- Authorities covered: {regulators}', '',
                 'Articles:']
        for p in posts:
            if p.get('country') == key:
                full.append(f'- [{p["title"]}]({SITE}/{p["slug"]}/): {p["description"]}')
        full += ['', 'Changelog (official sources):']
        for e in CHANGELOG.get(slug, []):
            full.append(f'- {e["date"]}: {e["what"]} Source: {e["src"]}, {e["url"]} (checked {e["checked"]})')
        full += ['', '---', '']
    text = '\n'.join(full).strip() + '\n'
    (OUT / 'llms-full.txt').write_text(text, encoding='utf-8')


def nice_date(s):
    d = dt.date.fromisoformat(s)
    return f'{d.day} {d.strftime("%B %Y")}'


def nav_link(href, label, current):
    cur = ' aria-current="page"' if current == href else ''
    return f'<a href="{href}"{cur}>{label}</a>'


def page(title, desc, path, body, kind='website', extra_head='', body_class='', updated=None):
    url = SITE + path
    full_title = title if title == NAME else f'{title} | {NAME}'
    section = '/' if path == '/' else ('/countries/' if path.startswith('/countries/') else
              '/stablecoin-rules-compared/' if path.startswith('/stablecoin-rules-compared/') else
              '/about/' if path.startswith('/about/') else '')
    nav = ''.join(nav_link(h, l, section) for h, l in
                  [('/', 'Home'), ('/countries/', 'Countries'), ('/stablecoin-rules-compared/', 'Compare'), ('/about/', 'About')])
    upd = f'Last updated <time datetime="{updated}">{nice_date(updated)}</time>' if updated else ''
    title_tag = "h1" if body_class == "home" else "p"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="#fbf9f4">
<meta property="og:type" content="{kind}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="{NAME}">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="{SITE}/rss.xml">
<link rel="stylesheet" href="/style.css?v={CSS_VER}">
{extra_head}</head>
<body class="{body_class}">
<a class="skip" href="#main">Skip to content</a>
<header class="masthead">
  <div class="wrap">
    <p class="strap"><span>Published by {PUBLISHER}</span><span>{upd}</span></p>
    <{title_tag} class="title"><a href="/" aria-label="{NAME}, home">Stablecoin Rulebook</a></{title_tag}>
    <p class="sub">{TAGLINE}</p>
    <nav aria-label="Main">{nav}</nav>
  </div>
</header>
<main id="main">
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p class="foot-title">Stablecoin Rulebook</p>
    <p class="disc"><strong>Disclosure.</strong> Published by {PUBLISHER}. {DISCLOSURE} Information only; not legal, tax or investment advice. There are no affiliate links or ads on this site; it uses <a href="https://www.cloudflare.com/web-analytics/">Cloudflare Web Analytics</a> only for aggregate page-view counts.</p>
    <p class="foot-links"><a href="/disclaimer/">Disclaimer</a> <a href="/privacy/">Privacy</a> <a href="/contact/">Contact</a> <a href="/about/">About</a> <a href="/rss.xml">RSS</a></p>
    <p class="copy">© {YEAR} {PUBLISHER}</p>
  </div>
</footer>
</body>
</html>
"""


def write(path, content):
    p = OUT / path.strip('/') / 'index.html' if not path.endswith('.html') else OUT / path.strip('/')
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding='utf-8')


def article_list(posts):
    items = []
    for p in posts:
        items.append(
            f'<li><time class="when" datetime="{p["updated"]}">{nice_date(p["updated"])}</time>'
            f'<div class="what"><h3><a href="/{p["slug"]}/">{esc(p["title"])}</a></h3>'
            f'<p>{esc(p["description"])}</p>'
            f'<p class="tags">{esc(p.get("country", ""))} {status(POST_STATUS.get(p["slug"]))}</p></div></li>')
    return '<ol class="articles">' + ''.join(items) + '</ol>'


def stand_table(posts, available):
    rows = []
    for slug, label, key, _ in COUNTRIES:
        if slug not in available:
            continue
        st, note = COUNTRY_STATUS[slug]
        upd = country_updated(posts, key)
        rows.append(f'<tr><th scope="row" data-l="Jurisdiction"><a href="/countries/{slug}/">{esc(label)}</a></th>'
                    f'<td data-l="Status">{status(st)}</td><td data-l="Summary">{esc(note)}</td>'
                    f'<td data-l="Last checked" class="num"><time datetime="{upd}">{nice_date(upd)}</time></td></tr>')
    return ('<div class="table-wrap"><table class="stand"><thead><tr><th>Jurisdiction</th><th>Status</th><th>Summary</th>'
            '<th>Last checked</th></tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>')

def write_agent_card():
    summary = (f'{TAGLINE} Published by {PUBLISHER}. {DISCLOSURE} '
               'Information only; not legal, tax or investment advice.')
    card = {
        'name': NAME,
        'description': summary,
        'url': SITE,
        'provider': {'organization': PUBLISHER, 'url': SITE},
        'version': '1.0.0',
        'links': {
            'llms': f'{SITE}/llms.txt',
            'llms-full': f'{SITE}/llms-full.txt',
            'sitemap': f'{SITE}/sitemap.xml',
            'rss': f'{SITE}/rss.xml',
        },
    }
    raw = json.dumps(card, ensure_ascii=False, indent=2)
    json.loads(raw)
    dest = OUT / '.well-known'
    dest.mkdir(parents=True, exist_ok=True)
    (dest / 'agent-card.json').write_text(raw + '\n', encoding='utf-8')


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
    pg = lambda *a, **k: page(*a, updated=latest, **k)

    for p in posts:
        ld = ld_script(article_ld(p))
        wide = ' wide' if p['slug'] == 'stablecoin-rules-compared' else ''
        country = p.get('country', '')
        cslug = next((s for s, l, k, _ in COUNTRIES if k == country), None)
        crumb = (f'<a href="/countries/{cslug}/">{esc(country)}</a>' if cslug else
                 '<a href="/stablecoin-rules-compared/">Comparison</a>')
        body = (f'<article class="article{wide}">\n<header class="art-head wrap">'
                f'<p class="kicker"><a href="/">Home</a> / {crumb} {status(POST_STATUS.get(p["slug"]))}</p>'
                f'<h1>{esc(p["title"])}</h1>'
                f'<p class="dek">{esc(p["description"])}</p>'
                f'<p class="byline">By {PUBLISHER}. Published <time datetime="{p["date"]}">{nice_date(p["date"])}</time>. '
                f'Last checked <time datetime="{p["updated"]}">{nice_date(p["updated"])}</time>.</p>'
                f'</header>\n<div class="prose wrap">\n{md(p["body"])}\n'
                f'<p class="disclosure"><strong>Disclosure.</strong> {PUBLISHER} publishes this site. {DISCLOSURE} See the <a href="/disclaimer/">disclaimer</a>.</p>\n</div>\n</article>')
        write(f'/{p["slug"]}/', pg(p['title'], p['description'], f'/{p["slug"]}/', body, 'article', ld))
        urls.append((f'/{p["slug"]}/', p['updated']))

    pages = []
    for f in sorted((ROOT / 'content' / 'pages').glob('*.md')):
        fm, body = parse(f)
        slug = fm.get('slug', f.stem)
        desc = fm.get('description', '')
        if not desc:
            # fall back to the existing dek or the first sentence; do not invent claims
            first = re.split(r'(?<=\.)\s', body.strip(), maxsplit=1)[0]
            desc = first.replace('\n', ' ').strip()
        pages.append({'title': fm['title'], 'description': desc, 'slug': slug, 'body': body})
        b = (f'<article class="article"><header class="art-head wrap"><h1>{esc(fm["title"])}</h1></header>'
             f'<div class="prose wrap">{md(body)}</div></article>')
        write(f'/{slug}/', pg(fm['title'], desc, f'/{slug}/', b))
        urls.append((f'/{slug}/', fm.get('updated', '2026-12-02')))

    available = []
    for slug, label, key, regulators in COUNTRIES:
        cp = [p for p in posts if p.get('country') == key]
        if not cp:
            continue
        available.append(slug)
        upd = country_updated(posts, key)
        st, note = COUNTRY_STATUS[slug]
        body = (f'<section class="page-head"><div class="wrap">'
                f'<p class="kicker"><a href="/">Home</a> / <a href="/countries/">Countries</a></p>'
                f'<h1>{esc(label)}</h1>'
                f'<dl class="facts"><div><dt>Status</dt><dd>{status(st)} {esc(note)}</dd></div>'
                f'<div><dt>Authorities covered</dt><dd>{esc(regulators)}</dd></div>'
                f'<div><dt>Last checked</dt><dd><time datetime="{upd}">{nice_date(upd)}</time></dd></div></dl>'
                f'</div></section>'
                f'<section class="wrap section"><h2 class="rule-h">Articles</h2>{article_list(cp)}'
                f'<p class="more"><a href="/stablecoin-rules-compared/">Compare all six jurisdictions in one table</a></p></section>'
                f'<section class="wrap section"><h2 class="rule-h" id="changelog">Changelog (official sources)</h2>'
                f'<p class="legend">Each entry links an official source and shows the date we checked it. See also <a href="/in-force-today/">what is in force today</a>.</p>'
                f'{changelog_table(slug)}</section>')
        desc = country_desc(label)
        crumbs = breadcrumb_ld([
            (NAME, f'{SITE}/'),
            ('Countries', f'{SITE}/countries/'),
            (label, f'{SITE}/countries/{slug}/'),
        ])
        write(f'/countries/{slug}/', pg(f'{label}: stablecoin and crypto rules', desc, f'/countries/{slug}/', body,
                                       extra_head=ld_script(crumbs)))
        urls.append((f'/countries/{slug}/', upd))

    key_line = ('<p class="legend">Status key: ' + ' '.join(status(k) for k in BADGES) +
                '. <em>Pending</em> means a law has passed but its main rules have not started yet.</p>')
    crumbs = breadcrumb_ld([(NAME, f'{SITE}/'), ('Countries', f'{SITE}/countries/')])
    write('/countries/', pg('Countries', COUNTRIES_INDEX_DESC, '/countries/',
          f'<section class="page-head"><div class="wrap"><h1>Countries</h1><p class="dek">Where each jurisdiction stands, with a dated article for each.</p></div></section>'
          f'<section class="wrap section">{stand_table(posts, available)}{key_line}<p class="more"><a href="/in-force-today/">What\u2019s in force today</a>, one line per jurisdiction with official sources</p></section>',
          extra_head=ld_script(crumbs)))
    urls.append(('/countries/', latest))

    home = (f'<section class="wrap section lead">'
            f'<div class="note"><h2>Editor\u2019s note</h2>'
            f'<p>We are Rulebook Research, and this site follows how Korea, the United States, the European Union, Hong Kong, Japan and Singapore are writing rules for stablecoins and crypto-assets. '
            f'We start with Korea and the rest of Asia, read Korean-language sources directly, and explain them in plain English. '
            f'Every article is built from official texts such as statutes, bills and regulator releases, which we link and date, and every change to an article is recorded in its change log. '
            f'We do not give investment, tax or legal advice, and we do not rank or recommend any coin or company.</p></div></section>'
            f'<section class="wrap section"><h2 class="rule-h">Where things stand</h2>{stand_table(posts, available)}{key_line}</section>'
            f'<section class="wrap section"><h2 class="rule-h">Latest articles</h2>{article_list(posts)}'
            f'<p class="more"><a href="/in-force-today/">What\u2019s in force today</a> \u00b7 <a href="/stablecoin-rules-compared/">All six jurisdictions compared in one table</a></p></section>')
    write('/', pg(NAME, TAGLINE, '/', home, body_class='home', extra_head=ld_script(website_ld())))

    write('/404.html', pg('Page not found', 'Page not found.', '/404.html',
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
    write_llms(posts, pages, available)
    write_agent_card()
    print(f'built {len(posts)} posts, {len(urls)} URLs into {OUT}')


if __name__ == '__main__':
    main()
