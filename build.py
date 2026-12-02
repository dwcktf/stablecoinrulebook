#!/usr/bin/env python3
"""Static site generator for Stablecoin Rulebook.
Usage: pip install -r requirements.txt && python build.py   ->  writes ./public
"""
import html, re, shutil, datetime as dt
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

COUNTRIES = [
    ('korea', 'Korea', 'Korea', 'Financial Services Commission (FSC); National Assembly'),
    ('united-states', 'United States', 'United States', 'Office of the Comptroller of the Currency (OCC); US Treasury; Congress'),
    ('european-union', 'European Union', 'European Union', 'European Securities and Markets Authority (ESMA); European Banking Authority; national authorities'),
    ('hong-kong', 'Hong Kong', 'Hong Kong', 'Hong Kong Monetary Authority (HKMA)'),
    ('singapore', 'Singapore', 'Singapore', 'Monetary Authority of Singapore (MAS)'),
    ('japan', 'Japan', 'Japan', 'Financial Services Agency (FSA)'),
]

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

def md(text):
    return markdown.markdown(text, extensions=['tables', 'footnotes', 'sane_lists', 'attr_list'],
                             extension_configs={'footnotes': {'BACKLINK_TITLE': 'Back to text'}},
                             output_format='html5')

def esc(s): return html.escape(s, quote=True)

def nice_date(s):
    d = dt.date.fromisoformat(s)
    return f'{d.day} {d.strftime("%B %Y")}'

def page(title, desc, path, body, kind='website', extra_head=''):
    url = SITE + path
    full_title = title if title == NAME else f'{title} | {NAME}'
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{kind}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="{NAME}">
<link rel="alternate" type="application/rss+xml" title="{NAME}" href="{SITE}/rss.xml">
<link rel="stylesheet" href="/style.css">
{extra_head}</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="wrap">
    <a class="brand" href="/">{NAME}</a>
    <nav aria-label="Main">
      <a href="/countries/">Countries</a>
      <a href="/stablecoin-rules-compared/">Compare</a>
      <a href="/about/">About</a>
    </nav>
  </div>
</header>
<main id="main" class="wrap">
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p>Published by {PUBLISHER}. {DISCLOSURE} Information only, not legal, tax or investment advice. No affiliate links.</p>
    <p><a href="/about/">About</a> · <a href="/contact/">Contact</a> · <a href="/disclaimer/">Disclaimer</a> · <a href="/privacy/">Privacy</a> · <a href="/rss.xml">RSS</a></p>
  </div>
</footer>
</body>
</html>
'''

def write(path, content):
    p = OUT / path.strip('/') / 'index.html' if not path.endswith('.html') else OUT / path.strip('/')
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding='utf-8')

def post_list(posts):
    items = []
    for p in posts:
        items.append(f'<li><a href="/{p["slug"]}/">{esc(p["title"])}</a>'
                     f'<span class="meta"> · {esc(p.get("country",""))} · updated <time datetime="{p["updated"]}">{nice_date(p["updated"])}</time></span>'
                     f'<p>{esc(p["description"])}</p></li>')
    return '<ul class="posts">' + ''.join(items) + '</ul>'

def main():
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / 'static', OUT, dirs_exist_ok=True)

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

    urls = [('/', max(p['updated'] for p in posts))]

    for p in posts:
        art = {
            '@context': 'https://schema.org', '@type': 'Article', 'headline': p['title'],
            'description': p['description'], 'datePublished': p['date'], 'dateModified': p['updated'],
            'author': {'@type': 'Organization', 'name': PUBLISHER},
            'publisher': {'@type': 'Organization', 'name': PUBLISHER},
            'mainEntityOfPage': f'{SITE}/{p["slug"]}/',
        }
        import json
        ld = f'<script type="application/ld+json">{json.dumps(art)}</script>\n'
        body = (f'<article>\n<h1>{esc(p["title"])}</h1>\n'
                f'<p class="byline">By {PUBLISHER} · Published <time datetime="{p["date"]}">{nice_date(p["date"])}</time>'
                f' · Updated <time datetime="{p["updated"]}">{nice_date(p["updated"])}</time></p>\n'
                f'{md(p["body"])}\n'
                f'<p class="disclosure">{PUBLISHER} publishes this site. {DISCLOSURE} See the <a href="/disclaimer/">disclaimer</a>.</p>\n</article>')
        write(f'/{p["slug"]}/', page(p['title'], p['description'], f'/{p["slug"]}/', body, 'article', ld))
        urls.append((f'/{p["slug"]}/', p['updated']))

    for f in sorted((ROOT / 'content' / 'pages').glob('*.md')):
        fm, body = parse(f)
        slug = fm.get('slug', f.stem)
        write(f'/{slug}/', page(fm['title'], fm.get('description', ''), f'/{slug}/', f'<article>\n<h1>{esc(fm["title"])}</h1>\n{md(body)}\n</article>'))
        urls.append((f'/{slug}/', '2026-12-02'))

    # country hubs
    hub_items = []
    for slug, label, key, regulators in COUNTRIES:
        cp = [p for p in posts if p.get('country') == key]
        if not cp:
            continue  # no empty country pages
        upd = max(p['updated'] for p in cp)
        body = (f'<h1>{esc(label)}</h1>\n'
                f'<p class="lede">Our explainers on stablecoin and crypto rules in {esc(label)}, each linked to the official sources and dated. '
                f'Main authorities covered: {esc(regulators)}.</p>\n'
                f'<p class="meta">Last checked: <time datetime="{upd}">{nice_date(upd)}</time>. '
                f'For a side-by-side view, see <a href="/stablecoin-rules-compared/">stablecoin rules compared</a>.</p>\n'
                f'<h2>Explainers</h2>\n{post_list(cp)}')
        desc = f'Stablecoin and crypto rules in {label}: status, regulators and dated explainers linked to official sources.'
        write(f'/countries/{slug}/', page(f'{label}: stablecoin and crypto rules', desc, f'/countries/{slug}/', body))
        urls.append((f'/countries/{slug}/', upd))
        hub_items.append(f'<li><a href="/countries/{slug}/">{esc(label)}</a> <span class="meta">· {len(cp)} explainer{"s" if len(cp)!=1 else ""}</span></li>')
    countries_html = '<ul class="countries">' + ''.join(hub_items) + '</ul>'
    write('/countries/', page('Countries', 'Stablecoin and crypto rules by country.', '/countries/',
                              f'<h1>Countries</h1>\n<p class="lede">Pick a jurisdiction. Each page lists our dated explainers and the authorities they cover.</p>\n{countries_html}'))
    urls.append(('/countries/', max(p['updated'] for p in posts)))

    home = (f'<section class="hero"><h1>{NAME}</h1><p class="lede">{TAGLINE} '
            f'Plain-English explainers of what each law or proposal says, who the regulator is, and what happens next, with a link to the official text and the date we checked it.</p>'
            f'<p class="meta">No advice, no price talk, no exchange rankings, no affiliate links. Published by {PUBLISHER}. {DISCLOSURE}</p></section>\n'
            f'<h2>Countries</h2>\n{countries_html}\n'
            f'<p><a href="/stablecoin-rules-compared/">See all six jurisdictions side by side →</a></p>\n'
            f'<h2>Latest explainers</h2>\n{post_list(posts)}')
    write('/', page(NAME, TAGLINE, '/', home))

    write('/404.html', page('Page not found', 'Page not found.', '/404.html',
          '<h1>Page not found</h1><p>That page does not exist. Try the <a href="/">home page</a> or the <a href="/countries/">country list</a>.</p>'))

    # sitemap
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u, d in urls:
        sm.append(f'  <url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod></url>')
    sm.append('</urlset>')
    (OUT / 'sitemap.xml').write_text('\n'.join(sm) + '\n')

    # rss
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
