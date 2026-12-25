"""Checks content pages in pages/ before they are built (python tools/lint_pages.py [files...]).

Every page in pages/<section>/<slug>.html starts with a meta block, then an HTML body fragment that the build
wraps in the shared layout (header, breadcrumb, h1, table of contents, download box, related pages, footer).
Exit code 1 when any page has errors; warnings are printed but do not fail.
"""
from html.parser import HTMLParser
from pathlib import Path
import re, sys

ROOT = Path(__file__).resolve().parent.parent
GUIDES = ['host-minecraft-server-with-friends', 'minecraft-server-without-port-forwarding', 'keep-minecraft-server-online',
          'take-turns-hosting-minecraft-server', 'modded-minecraft-server-with-friends', 'minecraft-java-bedrock-crossplay',
          'minecraft-server-backups', 'playit-gg-minecraft-server', 'transfer-minecraft-server-to-another-pc',
          'play-minecraft-lan-over-internet', 'fabric-server-setup']
COMPARE = ['aternos-alternative', 'realms-alternative', 'e4mc-essential-alternative', 'minecraft-server-managers',
           'minehut-alternative', 'feather-client-alternative', 'exaroton-alternative']
TOOLS = ['minecraft-ram-calculator', 'jvm-flags-generator', 'server-properties-generator']
PATHS = {'/', '/download', '/join', '/features', '/guides/', '/tools/', '/premium', '/terms', '/privacy', '/refunds'} | {f'/guides/{s}' for s in GUIDES} | {f'/compare/{s}' for s in COMPARE} | {f'/tools/{s}' for s in TOOLS}
ASSETS = {'app0.webp', 'app1.webp', 'app2.webp', 'shot-group.webp', 'shot-waiting.webp', 'shot-sending.webp',
          'shot-library.webp', 'shot-console.webp', 'home.webp', 'appearance.webp', 'setup.webp', 'backups.webp', 'seed.png'}
META_KEYS = ['title', 'description', 'h1', 'lede', 'kind', 'updated', 'primary', 'related']
TAGS = {'p', 'h2', 'h3', 'ul', 'ol', 'li', 'a', 'strong', 'em', 'code', 'kbd', 'br', 'table', 'thead', 'tbody', 'tr',
        'th', 'td', 'figure', 'img', 'figcaption', 'aside', 'details', 'summary', 'section', 'div', 'span', 'blockquote', 'small', 'sup'}
CLASSES = {'note', 'warn', 'steps', 'table-wrap', 'yes', 'no', 'meh', 'sources', 'verdict', 'quick'}
AI_WORDS = ['delve', 'seamless', 'robust', 'leverage', 'vibrant', 'testament', 'game-changer', 'game changer', 'unlock',
            'elevate', 'effortless', 'hassle-free', 'look no further', "in today's", 'whether you\'re', 'dive in',
            'deep dive', 'landscape', 'crucial', 'pivotal', 'embark', 'empower', 'supercharge', 'journey', 'ultimate',
            'navigate the', 'tapestry', 'boasts', 'it\'s worth noting', 'in conclusion', 'furthermore', 'moreover']


def parse_meta(text):
    m = re.match(r'\s*<!--meta\n(.*?)\n-->\n', text, re.S)
    if not m:
        return None, text
    meta = {}
    for line in m[1].splitlines():
        if line.strip():
            k, _, v = line.partition(':')
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


class Walk(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.errors, self.ids, self.text, self.links, self.h2, self.faq = [], [], [], [], [], 0
        self.stack, self.in_faq = [], False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in TAGS:
            self.errors.append(f'tag <{tag}> is not allowed')
        for k in a:
            if k.startswith('on') or k == 'style':
                self.errors.append(f'attribute {k} on <{tag}> is not allowed')
        for c in (a.get('class') or '').split():
            if c not in CLASSES:
                self.errors.append(f'class "{c}" is not in the allowed list {sorted(CLASSES)}')
        if 'id' in a:
            if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', a['id']):
                self.errors.append(f'id "{a["id"]}" must be lower-case-with-dashes')
            if a['id'] in self.ids:
                self.errors.append(f'duplicate id "{a["id"]}"')
            self.ids.append(a['id'])
        if tag == 'h2':
            if 'id' not in a:
                self.errors.append('every <h2> needs an id')
            self.in_faq = a.get('id') == 'faq'
            self.h2.append(a.get('id'))
        if tag == 'summary' and self.in_faq:
            self.faq += 1
        if tag == 'a':
            href = a.get('href', '')
            self.links.append(href)
            if href.startswith('/'):
                path = href.split('#')[0] or '/'
                if path not in PATHS:
                    self.errors.append(f'internal link {href} is not a known page {sorted(PATHS)}')
            elif href.startswith('#'):
                pass
            elif not href.startswith('https://'):
                self.errors.append(f'link {href!r} must be https:// or a root-relative site path')
        if tag == 'img':
            src = a.get('src', '')
            m = re.fullmatch(r'@@([a-z0-9.-]+)@@', src)
            if not m or m[1] not in ASSETS:
                self.errors.append(f'img src {src!r} must be @@name@@ with one of {sorted(ASSETS)}')
            for k in ('alt', 'width', 'height'):
                if not a.get(k):
                    self.errors.append(f'img {src} needs {k}')
        if tag not in ('br', 'img'):
            self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in ('br', 'img'):
            return
        if not self.stack or self.stack[-1] != tag:
            self.errors.append(f'mismatched </{tag}> (open: {self.stack[-3:]})')
            if tag in self.stack:
                while self.stack and self.stack.pop() != tag:
                    pass
        else:
            self.stack.pop()

    def handle_data(self, data):
        self.text.append(data)


def lint(path):
    errors, warnings = [], []
    text = Path(path).read_text(encoding='utf8')
    meta, body = parse_meta(text)
    if meta is None:
        return ['missing <!--meta ... --> block at the very top'], [], {}
    for k in META_KEYS:
        if not meta.get(k):
            errors.append(f'meta "{k}" is missing or empty')
    t, d = meta.get('title', ''), meta.get('description', '')
    if len(t) > 65 or len(t) < 20:
        errors.append(f'title is {len(t)} chars (keep 20-65, ideally under 60)')
    elif len(t) > 60:
        warnings.append(f'title is {len(t)} chars; Google may cut it after ~60')
    if not 110 <= len(d) <= 160:
        errors.append(f'description is {len(d)} chars (keep 110-160)')
    if meta.get('kind') not in ('guide', 'compare', 'page'):
        errors.append('kind must be guide, compare or page')
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', meta.get('updated', '')):
        errors.append('updated must be YYYY-MM-DD')
    for p in [x.strip() for x in meta.get('related', '').split(',') if x.strip()]:
        if p not in PATHS:
            errors.append(f'related path {p} is not a known page')
    if re.search(r'<h1|<script|<style|<iframe|<form', body, re.I):
        errors.append('body must not contain h1, script, style, iframe or form')
    w = Walk()
    w.feed(body)
    w.close()
    errors += w.errors
    if w.stack:
        errors.append(f'unclosed tags: {w.stack}')
    words = len(re.findall(r"[A-Za-z0-9']+", ' '.join(w.text)))
    if len(w.h2) < 3:
        warnings.append(f'only {len(w.h2)} <h2> sections')
    if meta.get('kind') in ('guide', 'compare') and words < 800:
        warnings.append(f'only {words} words; guides and comparisons should be 900+')
    if 'faq' in w.h2 and w.faq < 3:
        warnings.append(f'FAQ has {w.faq} questions; aim for 4-6')
    internal = sum(1 for l in w.links if l.startswith('/'))
    if internal < 3:
        warnings.append(f'only {internal} internal links; link to /download and 2+ related pages')
    lower = ' '.join(w.text).lower()
    hits = [x for x in AI_WORDS if x in lower]
    if hits:
        warnings.append('AI-sounding words: ' + ', '.join(hits))
    dashes = body.count('\u2014')
    if dashes > 2:
        warnings.append(f'{dashes} em dashes; use commas, periods or parentheses instead')
    return errors, warnings, {'words': words, 'h2': len(w.h2), 'faq': w.faq, 'internal_links': internal}


if __name__ == '__main__':
    files = sys.argv[1:] or sorted(str(p) for p in (ROOT / 'pages').rglob('*.html'))
    bad = False
    for f in files:
        errors, warnings, stats = lint(f)
        p = Path(f).resolve()
        print(('FAIL ' if errors else 'ok   ') + str(p.relative_to(ROOT) if p.is_relative_to(ROOT) else f), stats)
        for e in errors:
            print('   error:', e)
        for x in warnings:
            print('   warn: ', x)
        bad |= bool(errors)
    sys.exit(1 if bad else 0)
