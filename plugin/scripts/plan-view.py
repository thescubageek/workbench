#!/usr/bin/env python3
"""plan-view.py <plan-dir> — print a plan's dashboard as JSON.

exit 0  dashboard JSON on stdout
exit 2  one stderr line: the directory or its tasks.md is missing

Task lines and current_phase are read exactly as hooks/wb-prime.sh reads them, so the
counts here equal the counts the hook prints. test-plan-view holds the two to parity.
"""
import json
import os
import re
import sys

TASK = re.compile(r'^- \[( |x)\] \*\*([A-Z0-9-]*[0-9][A-Z0-9-]*)\*\*(.*)$')
PHASE = re.compile(r'^## (?:Phase [0-9]+:|Planning Phase\b)')
COMPLETED = re.compile(r'\s*\(completed ([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2})\)\s*$')
SEPARATOR = re.compile(r'^(?:—|-|:)\s*')


def fail(msg):
    print(f"plan-view: {msg}", file=sys.stderr)
    sys.exit(2)


def current_phase(lines):
    for line in lines[:30]:
        if line.startswith('current_phase:'):
            return line[len('current_phase:'):].strip()
    return None


def finish(task, parts):
    text = ' '.join(p for p in parts if p)
    m = COMPLETED.search(text)
    if m:
        task['completed'] = m.group(1)
        text = text[:m.start()].rstrip()
    task['text'] = text


def parse(lines):
    ungrouped = {'heading': 'Ungrouped', 'tasks': []}
    phases = []
    current = ungrouped
    counts = {'done': 0, 'open': 0}
    task = None
    parts = []
    for line in lines:
        m = TASK.match(line)
        if task is not None:
            stripped = line.strip()
            if not m and line.startswith('  ') and stripped and not stripped.startswith('- '):
                parts.append(stripped)
                continue
            finish(task, parts)
            task = None
        if m:
            done = m.group(1) == 'x'
            counts['done' if done else 'open'] += 1
            task = {'id': m.group(2), 'done': done, 'text': '', 'completed': None}
            parts = [SEPARATOR.sub('', m.group(3).strip()).strip()]
            current['tasks'].append(task)
        elif PHASE.match(line):
            current = {'heading': line[3:].strip(), 'tasks': []}
            phases.append(current)
    if task is not None:
        finish(task, parts)
    if ungrouped['tasks']:
        phases.insert(0, ungrouped)
    return phases, counts


def main(argv):
    if len(argv) != 2:
        fail("usage: plan-view.py <plan-dir>")
    plan_dir = argv[1]
    if not os.path.isdir(plan_dir):
        fail(f"no such plan directory: {plan_dir}")
    tasks_path = os.path.join(plan_dir, 'tasks.md')
    if not os.path.isfile(tasks_path):
        fail(f"no tasks.md in {plan_dir}")
    with open(tasks_path, encoding='utf-8', errors='replace') as f:
        lines = f.read().split('\n')
    phases, counts = parse(lines)
    out = {
        'plan': os.path.basename(os.path.normpath(os.path.abspath(plan_dir))),
        'current_phase': current_phase(lines),
        'phases': phases,
        'counts': counts,
    }
    sys.stdout.write(json.dumps(out, ensure_ascii=False) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
