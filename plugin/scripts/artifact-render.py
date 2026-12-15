#!/usr/bin/env python3
"""artifact-render.py <view> <json-file|-> --slug <text> [--root <dir>] — write a view's page.

exit 0  the page directory name on stdout; the page is <root>/.context/artifacts/<name>/index.html
exit 1  input refused: not valid JSON, schema or size; one stderr line, never the value
exit 2  cannot run: usage, unknown view, missing or malformed template, unreadable input
"""
import argparse
import json
import os
import re
import sys

LIMIT = 8 * 1024 * 1024
MARKER = '/*WB-DATA*/'
TEMPLATES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'artifact-templates')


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


def check(value, spec, path):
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
            check(item, spec['items'], f"{path}[{i}]")
    elif kind == 'object':
        if not isinstance(value, dict):
            raise Refused(f"schema: {path or '<root>'}: expected an object")
        for key, sub in spec['keys'].items():
            where = f"{path}.{key}" if path else key
            if key not in value:
                raise Refused(f"schema: {where}: missing required key")
            check(value[key], sub, where)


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


def main(argv):
    parser = argparse.ArgumentParser(prog='artifact-render.py')
    parser.add_argument('view')
    parser.add_argument('source')
    parser.add_argument('--slug', required=True)
    parser.add_argument('--root', default=os.getcwd())
    args = parser.parse_args(argv)

    if args.view not in VIEWS:
        cannot_run(f"unknown view: {args.view}")
    name = page_name(args.view, args.slug)
    if name is None:
        cannot_run("the slug is empty after normalization")
    try:
        with open(os.path.join(TEMPLATES, args.view + '.html'), encoding='utf-8') as f:
            template = f.read()
    except OSError:
        cannot_run(f"missing template for view: {args.view}")
    if template.count(MARKER) != 1:
        cannot_run(f"template for {args.view} must hold {MARKER} exactly once")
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
        check(data, VIEWS[args.view], '')
        body = template.replace(MARKER, embed(data)).encode('utf-8')
        if len(body) > LIMIT:
            raise Refused(f"size: the page is over {LIMIT} bytes")
    except Refused as e:
        print(f"artifact-render: {e}", file=sys.stderr)
        return 1

    page_dir = os.path.join(args.root, '.context', 'artifacts', name)
    os.makedirs(page_dir, exist_ok=True)
    with open(os.path.join(page_dir, 'index.html'), 'wb') as f:
        f.write(body)
    print(name)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
