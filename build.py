"""Builds the site two ways.

1. Standalone previews next to the sources (index.html, download.html): every asset embedded,
   so they open straight from disk.
2. dist/: the version that goes on https://seedhost.org. Assets are separate files with a
   content hash in the name (cached for a year), pages use clean URLs (/download, /guides/...), and
   the folder carries .htaccess, robots.txt, sitemap.xml, llms.txt, favicon.ico, the IndexNow key and a 404 page.

Content pages (guides, comparisons, features) live in pages/ as a meta block plus an HTML fragment;
see tools/lint_pages.py. The build wraps them in the shared layout and adds structured data.

python build.py              build everything (fails on any broken internal link)
python build.py --draft      same, but only warns about links to pages that don't exist yet
"""
from pathlib import Path
from datetime import date
from html import escape, unescape
import base64, hashlib, io, json, os, re, shutil, sys
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent / 'tools'))
from lint_pages import lint, parse_meta  # noqa: E402

root = Path(__file__).resolve().parent
SITE = 'https://seedhost.org'
REPO = 'https://github.com/seedhost/seedhost'
INDEXNOW_KEY = '4e78e659520d9471f87377fe65610b67'
DRAFT = '--draft' in sys.argv
MIME = {'.webp': 'image/webp', '.avif': 'image/avif', '.json': 'application/json', '.js': 'text/javascript', '.png': 'image/png', '.jpg': 'image/jpeg', '.woff2': 'font/woff2', '.mp4': 'video/mp4'}
TEXT = {'.css', '.svg', '.js'}
# @@name.js:file@@ links a script as its own file; @@name.js@@ puts it in the page.
ASSET = r'@@([a-z0-9.-]+\.(?:webp|avif|png|jpg|woff2|mp4|json|js(?=:file)))(?::file)?@@'
PAGES = [('home.html', 'index.html', '/'), ('get.html', 'download.html', '/download')]
GUIDE_ORDER = ['host-minecraft-server-with-friends', 'minecraft-server-without-port-forwarding',
               'take-turns-hosting-minecraft-server', 'keep-minecraft-server-online',
               'modded-minecraft-server-with-friends', 'minecraft-java-bedrock-crossplay', 'minecraft-server-backups',
               'playit-gg-minecraft-server', 'play-minecraft-lan-over-internet', 'fabric-server-setup',
               'transfer-minecraft-server-to-another-pc']
COMPARE_ORDER = ['aternos-alternative', 'minehut-alternative', 'exaroton-alternative', 'realms-alternative',
                 'e4mc-essential-alternative', 'feather-client-alternative', 'minecraft-server-managers']
TODAY = date.today().isoformat()


def compact_css(text):
    text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
    text = re.sub(r'\s+', ' ', text)
    return text.replace('{ ', '{').replace(' }', '}').replace('; ', ';').replace(': ', ':')


def include(match):
    p = root / match[1]
    if p.suffix not in TEXT:
        return match[0]
    text = p.read_text(encoding='utf8')
    if p.suffix == '.js':
        return re.sub(r'^\s*//.*\n', '', text, flags=re.M)
    return compact_css(text) if p.suffix == '.css' else text


def used_icons(page):
    """Drop the icons.svg symbols a page never shows."""
    return re.sub(r'<symbol id="([^"]+)".*?</symbol>\n?', lambda m: m[0] if f'href="#{m[1]}"' in page else '', page, flags=re.S)


def check(name, page):
    assert '@@' not in page, (name, re.findall(r'@@[^@]{0,40}@@', page)[:3])


def ld(*objs):
    """JSON-LD script tags (</ is escaped so text can never close the script)."""
    return ''.join('<script type="application/ld+json">' + json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
                   + '</script>' for o in objs)


def text_of(html):
    return re.sub(r'\s+', ' ', unescape(re.sub(r'<[^>]+>', ' ', html))).strip()


ORG = {'@type': 'Organization', '@id': SITE + '/#org', 'name': 'SeedHost', 'alternateName': 'Seed Hosting', 'url': SITE + '/', 'sameAs': [REPO]}


def faq_ld(html):
    """FAQPage data from <details><summary>Q</summary>answer</details> items after the FAQ heading."""
    m = re.search(r'<h2[^>]*id="faq"[^>]*>(.*)', html, re.S)
    part = m[1] if m else ''
    if not m:  # the home page keeps its FAQ in a section
        s = re.search(r'<section[^>]*id="faq".*?</section>', html, re.S)
        part = s[0] if s else ''
    qa = re.findall(r'<details>\s*<summary>(.*?)</summary>(.*?)</details>', part, re.S)
    if not qa:
        return None
    return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': text_of(q), 'acceptedAnswer': {'@type': 'Answer', 'text': text_of(a)}} for q, a in qa]}


def crumbs_ld(items):
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': SITE + u} for i, (n, u) in enumerate(items)]}


# ---------- Content pages (pages/) ----------
content = {}  # url path -> page record
for f in sorted((root / 'pages').rglob('*.html')):
    errors, warnings, stats = lint(f)
    if errors:
        raise SystemExit(f'{f.relative_to(root)} fails lint:\n  ' + '\n  '.join(errors))
    meta, body = parse_meta(f.read_text(encoding='utf8'))
    rel = f.relative_to(root / 'pages').with_suffix('').as_posix()
    content['/' + rel] = {'path': '/' + rel, 'file': rel + '.html', 'meta': meta, 'body': body, 'words': stats['words'],
                          'section': rel.split('/')[0] if '/' in rel else None}


def ordered(section, order):
    found = [content[f'/{section}/{s}'] for s in order if f'/{section}/{s}' in content]
    extra = [p for k, p in content.items() if p['section'] == section and p not in found]
    return found + extra


TOOL_PAGES = [
    ('web-tools/join.html', '/join', 'join.html'),
    ('web-tools/ram.html', '/tools/minecraft-ram-calculator', 'tools/minecraft-ram-calculator.html'),
    ('web-tools/jvm.html', '/tools/jvm-flags-generator', 'tools/jvm-flags-generator.html'),
    ('web-tools/props.html', '/tools/server-properties-generator', 'tools/server-properties-generator.html'),
]


def parse_tool(text):
    m = re.match(r'\s*<!--tool\n(.*?)\n-->\n', text, re.S)
    assert m, 'missing <!--tool ... --> block'
    meta = {}
    for line in m[1].splitlines():
        if line.strip():
            k, _, v = line.partition(':')
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


tools_meta = {}
for src, url_path, out_file in TOOL_PAGES:
    tm, tb = parse_tool((root / src).read_text(encoding='utf8'))
    tools_meta[url_path] = {'path': url_path, 'file': out_file, 'meta': tm, 'body': tb}


guides, compares = ordered('guides', GUIDE_ORDER), ordered('compare', COMPARE_ORDER)
TITLES = {'/': 'SeedHost home', '/download': 'Download SeedHost', '/guides/': 'Minecraft server guides',
          '/tools/': 'Free Minecraft server tools',
          **{p: c['meta']['h1'] for p, c in content.items()},
          **{p: t['meta']['h1'] for p, t in tools_meta.items()}}
DESCS = {'/download': 'Free for Windows x64 and Linux x64. Install in a minute and set up your first world.',
         '/guides/': 'Step-by-step guides for hosting Minecraft with friends on your own PCs.',
         '/tools/': 'Free Minecraft server calculators and config generators: RAM calculator, Aikar JVM flags, and server.properties builder.',
         **{p: c['meta']['description'] for p, c in content.items()},
         **{p: t['meta']['description'] for p, t in tools_meta.items()}}

HEADER = ('<div class="top"><header class="wrap"><a class="brand" href="/" aria-label="SeedHost home"><img src="@@seed.png@@" alt="" width="36" height="36"><svg class="brand-word" viewBox="0 0 180 32" aria-hidden="true"><use href="#seed-wordmark"/></svg></a>'
          '<nav id="nav" aria-label="Main"><a href="/guides/">Guides</a><a href="/tools/">Tools</a><a href="/features">Features</a><a href="/#faq">FAQ</a><a href="https://community.seedhost.org">Community</a></nav>'
          '<div class="row actions"><a class="ghlink" href="https://github.com/seedhost/seedhost" aria-label="GitHub"><svg><use href="#gh"/></svg><span>Star on GitHub</span></a>'
          '<a class="btn small" href="/download"><svg><use href="#down"/></svg>Download</a>'
          '<button class="menu" aria-controls="nav" aria-expanded="false" aria-label="Menu"><svg viewBox="0 0 24 24"><path d="M3 6h18M3 12h18M3 18h18"/></svg></button></div></header></div>')
FOOTER = ('<footer class="wrap bottom"><a class="brand" href="/" aria-label="SeedHost home"><img src="@@seed.png@@" alt="" width="36" height="36"><svg class="brand-word" viewBox="0 0 180 32" aria-hidden="true"><use href="#seed-wordmark"/></svg></a><div class="row">'
          '<a href="/download">Download</a><a href="/guides/">Guides</a><a href="/tools/">Tools</a><a href="/features">Features</a>'
          '<a href="https://github.com/seedhost/seedhost">GitHub</a><a href="https://community.seedhost.org">Community</a><a href="https://github.com/seedhost/seedhost/issues">Get help</a>'
          '<a href="/premium">Premium</a><a href="/terms">Terms</a><a href="/privacy">Privacy</a><a href="/refunds">Refunds</a></div>'
          '<p>Not an official Minecraft product. Not approved by or associated with Mojang or Microsoft.</p></footer>')
MENU_JS = ("<script>const n=document.getElementById('nav'),b=document.querySelector('.menu');"
           "const set=v=>{n.classList.toggle('open',v);b.setAttribute('aria-expanded',String(v))};"
           "b.onclick=()=>set(!n.classList.contains('open'));document.addEventListener('click',e=>{if(!e.target.closest('.menu'))set(false)});"
           "document.addEventListener('keydown',e=>{if(e.key==='Escape'&&n.classList.contains('open')){set(false);b.focus()}});</script>")
GETBOX = ('<section class="getbox" aria-labelledby="get-title"><div><h2 id="get-title">Try SeedHost free</h2>'
          '<p>Run your server on your own PC, add a public address without port forwarding and let friends take over hosting. '
          'Windows and Linux x64, open source.</p></div><div class="row"><a class="btn" href="/download"><svg><use href="#down"/></svg>Download free</a>'
          '<a class="plain" href="/features">See all features</a></div></section>')


def head(title, desc, path, og_type, extra_ld, extra_css=''):
    return ('<!doctype html>\n<html lang="en"><head>\n<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<title>{escape(title)}</title>\n<meta name="description" content="{escape(desc)}">\n'
            '<meta name="theme-color" content="#16151f"><meta name="robots" content="max-image-preview:large">'
            f'<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(desc)}">'
            f'<meta property="og:type" content="{og_type}">\n<link rel="icon" href="@@seed.png@@"><link rel="apple-touch-icon" href="@@seed.png@@">\n'
            f'<style>@@base.css@@ @@site.css@@\n@@article.css@@{extra_css}</style>' + ld(*extra_ld) + '</head><body>\n@@icons.svg@@\n')


def human(d):
    y, m, dd = d.split('-')
    return f"{['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][int(m)-1]} {int(dd)}, {y}"


def cards(paths):
    out = []
    for p in paths:
        if p in TITLES:
            out.append(f'<a href="{p}"><b>{escape(TITLES[p])}</b><span>{escape(DESCS.get(p, ""))}</span></a>')
    return '<div class="cards">' + ''.join(out) + '</div>'


def render_content(c):
    m, body, path = c['meta'], c['body'], c['path']
    toc = ''.join(f'<a href="#{i}">{t}</a>' for i, t in re.findall(r'<h2[^>]*id="([^"]+)"[^>]*>(.*?)</h2>', body, re.S))
    section = c['section']
    trail = [('Home', '/')] + ([('Guides', '/guides/')] if section else []) + [(m['h1'], path)]
    crumbs = '<i>/</i>'.join([f'<a href="{u}">{escape(n)}</a>' for n, u in trail[:-1]] + [f'<span aria-current="page">{escape(trail[-1][0])}</span>'])
    article = {'@context': 'https://schema.org', '@type': 'Article' if m['kind'] != 'page' else 'WebPage',
               'headline': m['h1'], 'description': m['description'], 'url': SITE + path, 'mainEntityOfPage': SITE + path,
               'dateModified': m['updated'], 'datePublished': m.get('published', m['updated']),
               'author': ORG, 'publisher': ORG, 'image': SITE + '@@og.jpg@@', 'inLanguage': 'en',
               'about': {'@type': 'SoftwareApplication', 'name': 'SeedHost', 'url': SITE + '/'}}
    data = [article, crumbs_ld(trail)] + ([faq_ld(body)] if faq_ld(body) else [])
    related = [p.strip() for p in m['related'].split(',') if p.strip()]
    minutes = max(1, round(c['words'] / 220))
    html = (head(m['title'], m['description'], path, 'article' if m['kind'] != 'page' else 'website', data) + HEADER +
            f'<main class="wrap"><nav class="crumbs" aria-label="Breadcrumb">{crumbs}</nav>'
            f'<div class="dochead"><h1>{escape(m["h1"])}</h1><p class="lede">{escape(m["lede"])}</p>'
            f'<div class="meta"><span>Updated <time datetime="{m["updated"]}">{human(m["updated"])}</time></span><span>{minutes} min read</span></div></div>'
            f'<div class="doc"><details class="toc-m"><summary>On this page</summary><nav aria-label="On this page">{toc}</nav></details>'
            f'<article class="prose">{body}</article><nav class="toc" aria-label="Contents">{toc and "<b>On this page</b>" + toc}</nav></div>'
            + GETBOX + f'<section class="related" aria-labelledby="more"><h2 id="more">Keep reading</h2>{cards(related)}</section></main>'
            + FOOTER + MENU_JS + '</body></html>')
    return html


def render_tool(t):
    m, body, path = t['meta'], t['body'], t['path']
    is_subtool = path.startswith('/tools/')
    trail = [('Home', '/')] + ([('Tools', '/tools/')] if is_subtool else []) + [(m['h1'], path)]
    crumbs = '<i>/</i>'.join([f'<a href="{u}">{escape(n)}</a>' for n, u in trail[:-1]] + [f'<span aria-current="page">{escape(trail[-1][0])}</span>'])
    app_ld = {'@context': 'https://schema.org', '@type': 'WebApplication' if is_subtool else 'WebPage',
              'name': m['h1'], 'description': m['description'], 'url': SITE + path,
              'applicationCategory': 'UtilitiesApplication', 'operatingSystem': 'Any',
              'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'},
              'publisher': ORG, 'inLanguage': 'en'}
    data = [app_ld, crumbs_ld(trail)] + ([faq_ld(body)] if faq_ld(body) else [])
    related = [p.strip() for p in m['related'].split(',') if p.strip()]
    html = (head(m['title'], m['description'], path, 'website', data, '\n@@tools.css@@') + HEADER +
            f'<main class="wrap"><nav class="crumbs" aria-label="Breadcrumb">{crumbs}</nav>'
            f'<div class="dochead"><h1>{escape(m["h1"])}</h1><p class="lede">{escape(m["lede"])}</p></div>'
            f'{body}' + GETBOX +
            f'<section class="related" aria-labelledby="more"><h2 id="more">Related tools &amp; guides</h2>{cards(related)}</section></main>'
            + FOOTER + MENU_JS + '</body></html>')
    return html


def render_tools_hub():
    trail = [('Home', '/'), ('Tools', '/tools/')]
    tool_list = [p for _, p, _ in TOOL_PAGES if p.startswith('/tools/')]
    items = [{'@type': 'ListItem', 'position': i + 1, 'url': SITE + p, 'name': TITLES[p]} for i, p in enumerate(tool_list)]
    data = [{'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': 'Free Minecraft server tools', 'url': SITE + '/tools/',
             'description': DESCS['/tools/'], 'publisher': ORG, 'mainEntity': {'@type': 'ItemList', 'itemListElement': items}}, crumbs_ld(trail)]
    html = (head('Free Minecraft Server Tools & Calculators | SeedHost', DESCS['/tools/'], '/tools/', 'website', data) + HEADER +
            '<main class="wrap"><nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a><i>/</i><span aria-current="page">Tools</span></nav>'
            '<div class="dochead"><h1>Free Minecraft server tools</h1><p class="lede">Browser-based calculators and config builders using the same hardware-aware formulas built into SeedHost. No account, no ads.</p></div>'
            '<div class="hub"><h2 id="calculators">Calculators &amp; generators</h2>' + cards(tool_list) +
            '<h2 id="sharing">Hosting with friends</h2>' + cards(['/join', '/guides/host-minecraft-server-with-friends', '/guides/take-turns-hosting-minecraft-server']) +
            '</div>' + GETBOX + '</main>' + FOOTER + MENU_JS + '</body></html>')
    return html


def render_hub():
    trail = [('Home', '/'), ('Guides', '/guides/')]
    items = [{'@type': 'ListItem', 'position': i + 1, 'url': SITE + c['path'], 'name': c['meta']['h1']} for i, c in enumerate(guides + compares)]
    data = [{'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': 'Minecraft server guides', 'url': SITE + '/guides/',
             'description': DESCS['/guides/'], 'publisher': ORG, 'mainEntity': {'@type': 'ItemList', 'itemListElement': items}}, crumbs_ld(trail)]
    desc = 'Guides for hosting Minecraft with friends on your own PC: no port forwarding, taking turns hosting, mods, Bedrock crossplay, backups and keeping a server online.'
    html = (head('Minecraft Server Guides: Host with Friends | SeedHost', desc, '/guides/', 'website', data) + HEADER +
            '<main class="wrap"><nav class="crumbs" aria-label="Breadcrumb"><a href="/">Home</a><i>/</i><span aria-current="page">Guides</span></nav>'
            '<div class="dochead"><h1>Minecraft server guides</h1><p class="lede">How to host Minecraft with your friends on your own computers: '
            'getting a server online, letting people join without port forwarding, sharing hosting, mods, Bedrock players and backups.</p></div>'
            '<div class="hub"><h2 id="guides">Guides</h2>' + cards([c['path'] for c in guides]) +
            ('<h2 id="compare">Comparisons</h2>' + cards([c['path'] for c in compares]) if compares else '') +
            '</div>' + GETBOX + '</main>' + FOOTER + MENU_JS + '</body></html>')
    return html


# ---------- 1. Standalone previews ----------
licence = (root / 'OFL.txt').read_text(encoding='utf8').replace('--', '—')
embed = lambda m: 'data:' + MIME[(root / m[1]).suffix] + ';base64,' + base64.b64encode((root / m[1]).read_bytes()).decode()
for source, target, _ in PAGES:
    page = used_icons(re.sub(r'@@([a-z0-9.-]+)@@', include, (root / source).read_text(encoding='utf8')))
    page = re.sub(ASSET, embed, page).replace('@@LICENSE@@', licence)
    check(source, page)
    (root / target).write_text(page, encoding='utf8')
    print('Standalone', target, (root / target).stat().st_size, 'bytes')

# ---------- 2. Hosted build ----------
dist = root / 'dist'
shutil.rmtree(dist, ignore_errors=True)
(dist / 'assets').mkdir(parents=True)
published = {}


def publish(name, data=None):
    """Copy an asset into dist/assets under a content-hashed name; return its URL path."""
    if name not in published:
        data = (root / name).read_bytes() if data is None else data
        stem, ext = name.rsplit('.', 1)
        url = f'/assets/{stem}.{hashlib.sha256(data).hexdigest()[:10]}.{ext}'
        (dist / url[1:]).write_bytes(data)
        published[name] = url
    return published[name]


def smaller_webp(name):
    """Lossless WebP copy of a PNG when it is smaller (the hero landscape)."""
    buf = io.BytesIO()
    Image.open(root / name).save(buf, 'WEBP', lossless=True, method=6)
    return buf.getvalue() if buf.tell() < (root / name).stat().st_size else None


def link(m):
    return publish(m[1])


# Search crawlers need stable icon URLs, not rotating content hashes.
FAVICON = '/favicon.png'
TOUCH_ICON = '/apple-touch-icon.png'
shutil.copy(root / 'seed.png', dist / FAVICON[1:])
with Image.open(root / 'seed.png') as icon:
    icon.resize((180, 180), Image.Resampling.NEAREST).save(dist / TOUCH_ICON[1:])

og = publish('og.jpg')
font = publish('manrope.woff2')
notice = f'<!-- Manrope and Funnel Display fonts: SIL Open Font License 1.1, {publish("OFL.txt")} -->'
FONT_HEAD = f'<link rel="preload" href="{font}" as="font" type="font/woff2" crossorigin>'
HEADLINE_FONT = publish('funnel.woff2')  # only the home page uses it


def social(path, title):
    return (f'<link rel="canonical" href="{SITE}{path}">'
            f'<meta property="og:url" content="{SITE}{path}"><meta property="og:site_name" content="SeedHost">'
            f'<meta property="og:image" content="{SITE}{og}"><meta property="og:image:width" content="1200">'
            f'<meta property="og:image:height" content="630"><meta property="og:image:alt" content="{escape(title)}">'
            f'<meta name="twitter:card" content="summary_large_image">')


def analytics_tags():
    """Optional verification meta tags and cookie-free analytics from build env vars (hosted dist/ only)."""
    head_extra, body_extra = '', ''
    g = os.environ.get('GOOGLE_SITE_VERIFICATION', '').strip()
    if g and re.fullmatch(r'[A-Za-z0-9_-]{10,128}', g):
        head_extra += f'<meta name="google-site-verification" content="{g}">'
    b = os.environ.get('BING_SITE_VERIFICATION', '').strip()
    if b and re.fullmatch(r'[A-Fa-f0-9]{16,64}', b):
        head_extra += f'<meta name="msvalidate.01" content="{b}">'
    cf = os.environ.get('CF_BEACON_TOKEN', '').strip()
    if cf and re.fullmatch(r'[a-f0-9]{32}', cf):
        body_extra += f'<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon=\'{{"token":"{cf}"}}\'></script>'
    gc = os.environ.get('GOATCOUNTER_SITE', '').strip()
    if gc and re.fullmatch(r'[a-z0-9-]{2,63}', gc):
        body_extra += f'<script data-goatcounter="https://{gc}.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>'
    return head_extra, body_extra


HEAD_VERIFY, BODY_ANALYTICS = analytics_tags()


def finish(page, path, name):
    """Resolve includes and assets, add head tags, check and write a hosted page."""
    page = used_icons(re.sub(r'@@([a-z0-9.-]+)@@', include, page))
    page = page.replace('<link rel="icon" href="@@seed.png@@">',
                        f'<link rel="icon" href="{FAVICON}" type="image/png" sizes="256x256">')
    page = page.replace('<link rel="apple-touch-icon" href="@@seed.png@@">',
                        f'<link rel="apple-touch-icon" href="{TOUCH_ICON}" sizes="180x180">')
    page = re.sub(ASSET, link, page).replace('<!-- Manrope license: @@LICENSE@@ -->', notice)
    page = (page.replace('href="download.html"', 'href="/download"')
                .replace('href="index.html#', 'href="/#').replace('href="index.html"', 'href="/"'))
    head_tags = FONT_HEAD + (FONT_HEAD.replace(font, HEADLINE_FONT) if path == '/' else '') + HEAD_VERIFY
    if path:
        title = re.search(r'property="og:title" content="([^"]+)"', page)[1]
        head_tags += social(path, unescape(title))
    page = page.replace('<link rel="icon"', head_tags + '<link rel="icon"', 1)
    if BODY_ANALYTICS:
        page = page.replace('</body>', BODY_ANALYTICS + '</body>', 1)
    check(name, page)
    assert 'data:' not in page and 'index.html' not in page and 'download.html' not in page, name
    out = dist / (name if path is None else ('index.html' if path == '/' else path.strip('/') + ('/index.html' if path.endswith('/') else '.html')))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding='utf8')
    return page


# Structured data for the home and download pages.
SHOTS = [SITE + publish(n) for n in ('home.webp', 'setup.webp', 'backups.webp', 'appearance.webp')]
APP = {'@context': 'https://schema.org', '@type': 'SoftwareApplication', '@id': SITE + '/#app', 'name': 'SeedHost',
       'alternateName': 'SeedHost', 'url': SITE + '/', 'downloadUrl': SITE + '/download',
       'description': 'Free, open-source desktop app for running a Minecraft Java or Rust server on your own PC and taking turns hosting the same world with friends.',
       'applicationCategory': 'GameApplication', 'applicationSubCategory': 'Minecraft server manager',
       'operatingSystem': 'Windows 10, Windows 11, Linux (x64)', 'isAccessibleForFree': True,
       'license': 'https://opensource.org/licenses/MIT', 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'},
       'image': SITE + og, 'thumbnailUrl': SITE + FAVICON, 'screenshot': SHOTS, 'author': ORG, 'publisher': ORG, 'codeRepository': REPO,
       'releaseNotes': f'{REPO}/releases/latest'}
SITE_LD = {'@context': 'https://schema.org', '@type': 'WebSite', '@id': SITE + '/#site', 'name': 'SeedHost', 'alternateName': 'Seed Hosting', 'url': SITE + '/', 'publisher': ORG}
ORG_LD = {'@context': 'https://schema.org', **ORG, 'logo': SITE + FAVICON}

built = {}
for source, target, path in PAGES:
    page = (root / source).read_text(encoding='utf8')
    data = [APP, SITE_LD, ORG_LD] if path == '/' else [APP, crumbs_ld([('Home', '/'), ('Download', '/download')])]
    faq = faq_ld(page)
    if faq:
        data.append(faq)
    page = page.replace('</head>', ld(*data) + '</head>', 1).replace('<meta name="theme-color"', '<meta name="robots" content="max-image-preview:large"><meta name="theme-color"', 1)
    built[path] = finish(page, path, target)
finish((root / 'missing.html').read_text(encoding='utf8'), None, '404.html')
for c in content.values():
    built[c['path']] = finish(render_content(c), c['path'], c['file'])
for t in tools_meta.values():
    built[t['path']] = finish(render_tool(t), t['path'], t['file'])
built['/tools/'] = finish(render_tools_hub(), '/tools/', 'tools/index.html')
if guides or compares:
    built['/guides/'] = finish(render_hub(), '/guides/', 'guides/index.html')

# Every internal link must point at a page that exists.
known = set(built) | {'/download', '/', FAVICON, TOUCH_ICON}
broken = []
for path, page in built.items():
    for href in re.findall(r'href="(/[^"#?]*)', page):
        if href.startswith('/assets/') or href in known:
            continue
        broken.append(f'{path} -> {href}')
if broken:
    msg = 'Broken internal links:\n  ' + '\n  '.join(sorted(set(broken)))
    if DRAFT:
        print('WARNING', msg)
    else:
        raise SystemExit(msg)

# Browsers ask for /favicon.ico on their own; answer with the crisp pixel-art sprout icon.
if (root / 'seed.ico').exists():
    shutil.copy(root / 'seed.ico', dist / 'favicon.ico')
else:
    Image.open(root / 'seed.png').save(dist / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])
(dist / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n', encoding='utf8')
lastmod = {p: (content[p]['meta']['updated'] if p in content else tools_meta[p]['meta']['updated'] if p in tools_meta else TODAY) for p in built}
order = ['/', '/download', '/join', '/features', '/tools/', '/tools/minecraft-ram-calculator', '/tools/jvm-flags-generator', '/tools/server-properties-generator', '/guides/'] + [c['path'] for c in guides + compares]
urls = [p for p in order if p in built] + sorted(p for p in built if p not in order)
(dist / 'sitemap.xml').write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + ''.join(f'  <url><loc>{SITE}{p}</loc><lastmod>{lastmod[p]}</lastmod></url>\n' for p in urls)
    + '</urlset>\n', encoding='utf8')
# IndexNow (Bing, Yandex, Seznam, Naver): the key file proves we own the site; the deploy pings the sitemap's URLs.
(dist / f'{INDEXNOW_KEY}.txt').write_text(INDEXNOW_KEY, encoding='utf8')
# llms.txt: a plain summary for AI search tools (ChatGPT search, Perplexity, Claude...).
lines = ['# SeedHost', '',
         '> SeedHost is a free, open-source (MIT) desktop app for Windows x64 and Linux x64 that runs a Minecraft Java '
         'Edition or Rust server on your own PC and lets friends take turns hosting the same world. When the host stops, the next '
         'friend presses Start and gets the latest verified copy. It adds a public join address through playit.gg without '
         'port forwarding, installs Modrinth mods and modpacks, backs up while you play and can let Bedrock players join through Geyser. '
         'It does not rent out servers: your own computers run the server.', '',
         f'- Current version: see {REPO}/releases/latest. macOS is not supported yet.',
         '- Price: free. Optional paid add-ons (cloud storage, Agentic Server Engineer): ' + SITE + '/premium', '- Source code: ' + REPO, '- Download: ' + SITE + '/download', '',
         '## Pages', '']
for p in urls:
    if p in ('/',):
        continue
    lines.append(f'- [{TITLES.get(p, p)}]({SITE}{p}): {DESCS.get(p, "")}'.rstrip(': '))
lines += ['', '## Optional', '', f'- [Source code and issues]({REPO})', f'- [Release notes]({REPO}/releases/latest)', '']
(dist / 'llms.txt').write_text('\n'.join(lines), encoding='utf8')
shutil.copy(root / 'htaccess.txt', dist / '.htaccess')

total = 0
for f in sorted(dist.rglob('*')):
    if f.is_file():
        total += f.stat().st_size
        print(f'  {f.relative_to(dist).as_posix():48} {f.stat().st_size:>10,}')
print('Hosted build dist/', f'{total:,}', 'bytes,', len(built), 'pages')
