#!/usr/bin/env python3
"""artifact-render.py <view> <json-file|-> --slug <text> [--root <dir>] — write a view's page.
   artifact-render.py mockup <mockup.html> --slug <text> [--root <dir>] — write a mockup's page.

exit 0  the page directory name on stdout; the page is <root>/.context/artifacts/<name>/index.html
exit 1  input refused: not valid JSON, schema, size, or a PHI pattern in a digest or its
        --slug; one stderr line, never the value
exit 2  cannot run: usage, unknown view, missing or malformed template, unreadable input, or
        fewer than two PHI patterns in daily-digest/sources.md
"""
import argparse
import base64
import html
import json
import mimetypes
import os
import re
import sys
import unicodedata
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

LIMIT = 8 * 1024 * 1024
MARKER = '/*WB-DATA*/'
REMOVED = '/*WB-REMOVED*/'
ALLOWED_HOSTS = {'esm.sh', 'fonts.googleapis.com', 'fonts.gstatic.com'}
ATTR = re.compile(r'[\s/]*([^\s"\'>/=]+)(?:\s*=\s*("[^"]*"|\'[^\']*\'|[^\s>]+))?')
HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(HERE, 'artifact-templates')
SOURCES = os.path.join(HERE, '..', 'skills', 'daily-digest', 'sources.md')


def obj(**keys):
    return {'type': 'object', 'keys': keys}


def lst(items):
    return {'type': 'list', 'items': items}


def enum(*values):
    return {'type': 'enum', 'values': values}


def null(spec):
    spec = {'type': spec} if isinstance(spec, str) else spec
    return dict(spec, nullable=True)


VIEWS = {
    'dashboard': obj(
        plan='str',
        current_phase=null('str'),
        phases=lst(obj(heading='str', tasks=lst(obj(
            id='str', done='bool', text='str', completed=null('str'))))),
        counts=obj(done='int', open='int'),
        docs=obj(research=null('str'), design=null('str'), tasks=null('str')),
        intent=obj(goal=null('str'), statements=lst(obj(
            id='str', text='str', verdict=null(enum('PASS', 'FAIL', 'DEFERRED')),
            verdict_date=null('str')))),
        journal=lst(obj(time=null('str'), label='str', state=null(enum('open', 'closed')))),
    ),
    'directions': obj(
        topic='str',
        chosen='str',
        directions=lst(obj(
            name='str', shape='str', precedent='str', buys='str', costs='str', fails_if='str')),
    ),
    'validation': obj(
        plan='str',
        status=enum('PASSED', 'PASSED WITH ISSUES', 'FAILED'),
        intent_verdicts=lst(obj(
            id='str', statement='str', verdict=enum('PASS', 'FAIL', 'DEFERRED'), evidence='str')),
        issues=lst(obj(severity=enum('critical', 'non-critical', 'risk'), summary='str')),
    ),
    'findings': obj(
        target='str',
        findings=lst(obj(
            verdict=enum('CONFIRMED', 'PLAUSIBLE'), file='str', line='int_or_str',
            summary='str', failure_scenario='str', category='str')),
        clear=lst('str'),
    ),
    'digest': obj(
        date='str',
        updated='str',
        pulse='str',
        first_move='str',
        today=lst(obj(
            rank='int', item='str', complexity='str', model='str', effort='str',
            fan_out='str', bucket='str',
            state=enum('not-started', 'running', 'your-turn', 'done', 'failed'),
            where=null('str'))),
        progress=lst('str'),
        needs_review=lst('str'),
        blocked=lst('str'),
        waves=lst('str'),
    ),
}

SCALARS = {
    'str': (lambda v: isinstance(v, str), 'expected a string'),
    'int': (lambda v: isinstance(v, int) and not isinstance(v, bool), 'expected an integer'),
    'bool': (lambda v: isinstance(v, bool), 'expected a boolean'),
    'int_or_str': (lambda v: isinstance(v, str) or (isinstance(v, int) and not isinstance(v, bool)),
                   'expected an integer or a string'),
}


class Refused(Exception):
    pass


def check(value, spec, path, strict=False):
    spec = {'type': spec} if isinstance(spec, str) else spec
    if value is None:
        if spec.get('nullable'):
            return
        raise Refused(f"schema: {path}: must not be null")
    kind = spec['type']
    if kind in SCALARS:
        ok, reason = SCALARS[kind]
        if not ok(value):
            raise Refused(f"schema: {path}: {reason}")
    elif kind == 'enum':
        if not isinstance(value, str) or value not in spec['values']:
            raise Refused(f"schema: {path}: expected one of {', '.join(spec['values'])}")
    elif kind == 'list':
        if not isinstance(value, list):
            raise Refused(f"schema: {path}: expected a list")
        for i, item in enumerate(value):
            check(item, spec['items'], f"{path}[{i}]", strict)
    elif kind == 'object':
        if not isinstance(value, dict):
            raise Refused(f"schema: {path or '<root>'}: expected an object")
        if strict and value.keys() - spec['keys'].keys():
            raise Refused(f"schema: {path or '<root>'}: unexpected key")
        for key, sub in spec['keys'].items():
            where = f"{path}.{key}" if path else key
            if key not in value:
                raise Refused(f"schema: {where}: missing required key")
            check(value[key], sub, where, strict)


def phi_patterns():
    try:
        with open(SOURCES, encoding='utf-8') as f:
            src = f.read()
    except (OSError, ValueError):
        cannot_run("cannot read the PHI patterns: daily-digest/sources.md")
    block = re.search(r'```text\n(.*?)```', src, re.S)
    pats = []
    for line in (block.group(1).splitlines() if block else []):
        p = re.split(r'\s+# ', line, maxsplit=1)[0].strip()
        if p:
            pats.append(p)
    if len(pats) < 2:
        cannot_run("fewer than two PHI patterns in the first text block of daily-digest/sources.md")
    try:
        return [re.compile(p) for p in pats]
    except re.error:
        cannot_run("a PHI pattern in daily-digest/sources.md does not compile")


def matches(text, pats):
    text = unicodedata.normalize('NFKC', text)
    return any(p.search(text) for p in pats)


def scan(value, pats, path):
    if isinstance(value, str):
        if matches(value, pats):
            raise Refused(f"PHI pattern in {path or '<root>'}")
    elif isinstance(value, list):
        for i, item in enumerate(value):
            scan(item, pats, f"{path}[{i}]")
    elif isinstance(value, dict):
        if any(matches(key, pats) for key in value):
            raise Refused(f"PHI pattern in {path or '<root>'}")
        for key, item in value.items():
            scan(item, pats, f"{path}.{key}" if path else key)


def page_name(view, slug):
    slug = re.sub(r'[^a-z0-9]+', '-', slug.lower()).strip('-')
    if not slug:
        return None
    return f"wb-{view}-{slug}"[:64].rstrip('-')


def embed(data):
    text = json.dumps(data, ensure_ascii=False)
    return text.replace('<!--', '\\u003c!--').replace('</', '<\\/')


def cannot_run(msg):
    print(f"artifact-render: {msg}", file=sys.stderr)
    sys.exit(2)


def src_span(tag_text):
    pos = re.match(r'<[^\s/>]+', tag_text).end()
    while True:
        m = ATTR.match(tag_text, pos)
        if not m:
            return None
        if m.group(1).lower() == 'src' and m.group(2):
            return m.span(2)
        pos = m.end()


class MockupScan(HTMLParser):
    def __init__(self, text, base, root):
        super().__init__(convert_charrefs=False)
        self.text, self.base, self.root = text, base, root
        self.lines = [0] + [m.end() for m in re.finditer('\n', text)]
        self.edits, self.removed, self.body, self.script = [], [], None, None

    def at(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def local(self, ref, binary):
        path = os.path.realpath(os.path.join(self.base, unquote(urlsplit(ref).path)))
        if os.path.commonpath([path, self.root]) != self.root:
            return None
        try:
            with open(path, 'rb') as f:
                raw = f.read()
            return raw if binary else raw.decode('utf-8')
        except (OSError, ValueError):
            return None

    def handle_starttag(self, tag, attrs):
        start = self.at()
        end = start + len(self.get_starttag_text())
        attrs = dict(attrs)
        if tag == 'body' and self.body is None:
            self.body = end
        ref = attrs.get('href' if tag == 'link' else 'src')
        if tag not in ('link', 'script', 'img') or not ref or ref.lower().startswith('data:'):
            return
        external = bool(urlsplit(ref).scheme) or ref.startswith('//')
        if tag == 'img':
            if not external:
                raw = self.local(ref, True)
                if raw is None:
                    self.remove(ref, start, end)
                else:
                    ext = os.path.splitext(urlsplit(ref).path)[1].lower()
                    mime = 'image/svg+xml' if ext == '.svg' else (
                        mimetypes.guess_type('x' + ext)[0] or 'application/octet-stream')
                    url = f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"
                    span = src_span(self.get_starttag_text())
                    self.edits.append((start + span[0], start + span[1], f'"{url}"'))
            return
        if external and urlsplit(ref).hostname in ALLOWED_HOSTS:
            return
        if tag == 'script':
            self.script = (ref, start)
        elif external:
            self.remove(ref, start, end)
        elif 'stylesheet' in (attrs.get('rel') or '').lower().split():
            css = self.local(ref, False)
            if css is None:
                self.remove(ref, start, end)
            else:
                self.edits.append((start, end, f'<style>{css}</style>'))

    def handle_endtag(self, tag):
        if tag == 'script' and self.script:
            ref, start = self.script
            self.script = None
            self.remove(ref, start, self.text.index('>', self.at()) + 1)

    def remove(self, ref, start, end):
        self.removed.append(ref)
        self.edits.append((start, end, ''))

    def close(self):
        super().close()
        if self.script:
            ref, start = self.script
            self.script = None
            self.remove(ref, start, len(self.text))


def render_mockup(args, name):
    try:
        with open(os.path.join(TEMPLATES, 'mockup-banner.html'), encoding='utf-8') as f:
            fragment = f.read()
    except OSError:
        cannot_run("missing banner fragment: mockup-banner.html")
    if fragment.count(REMOVED) != 1:
        cannot_run(f"the banner fragment must hold {REMOVED} exactly once")
    try:
        with open(args.source, 'rb') as f:
            text = f.read().decode('utf-8')
    except (OSError, ValueError):
        cannot_run("cannot read the mockup")

    scan = MockupScan(text, os.path.dirname(os.path.abspath(args.source)), os.path.realpath(args.root))
    scan.feed(text)
    scan.close()
    edits = scan.edits
    if scan.removed:
        items = ''.join(f'<li>{html.escape(ref)}</li>' for ref in scan.removed)
        pos = scan.body or 0
        edits.append((pos, pos, fragment.replace(REMOVED, items)))
    for start, end, value in sorted(edits, key=lambda e: (e[0], e[1]), reverse=True):
        text = text[:start] + value + text[end:]
    body = text.encode('utf-8')
    if len(body) > LIMIT:
        print(f"artifact-render: size: the page is over {LIMIT} bytes", file=sys.stderr)
        return 1
    return write_page(args.root, name, body)


def write_page(root, name, body):
    page_dir = os.path.join(root, '.context', 'artifacts', name)
    os.makedirs(page_dir, exist_ok=True)
    with open(os.path.join(page_dir, 'index.html'), 'wb') as f:
        f.write(body)
    print(name)
    return 0


def main(argv):
    parser = argparse.ArgumentParser(prog='artifact-render.py')
    parser.add_argument('view')
    parser.add_argument('source')
    parser.add_argument('--slug', required=True)
    parser.add_argument('--root', default=os.getcwd())
    args = parser.parse_args(argv)

    if args.view != 'mockup' and args.view not in VIEWS:
        cannot_run(f"unknown view: {args.view}")
    name = page_name(args.view, args.slug)
    if name is None:
        cannot_run("the slug is empty after normalization")
    if args.view == 'mockup':
        return render_mockup(args, name)
    try:
        with open(os.path.join(TEMPLATES, args.view + '.html'), encoding='utf-8') as f:
            template = f.read()
    except OSError:
        cannot_run(f"missing template for view: {args.view}")
    if template.count(MARKER) != 1:
        cannot_run(f"template for {args.view} must hold {MARKER} exactly once")
    pats = phi_patterns() if args.view == 'digest' else None
    if pats is not None and (matches(args.slug, pats) or matches(name, pats)):
        print("artifact-render: PHI pattern in --slug", file=sys.stderr)
        return 1
    try:
        if args.source == '-':
            raw = sys.stdin.buffer.read()
        else:
            with open(args.source, 'rb') as f:
                raw = f.read()
    except OSError:
        cannot_run("cannot read the input")

    try:
        try:
            data = json.loads(raw.decode('utf-8'))
        except ValueError:
            raise Refused("not valid JSON")
        check(data, VIEWS[args.view], '', strict=args.view == 'digest')
        if pats is not None:
            scan(data, pats, '')
        body = template.replace(MARKER, embed(data)).encode('utf-8')
        if len(body) > LIMIT:
            raise Refused(f"size: the page is over {LIMIT} bytes")
    except Refused as e:
        print(f"artifact-render: {e}", file=sys.stderr)
        return 1

    return write_page(args.root, name, body)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
