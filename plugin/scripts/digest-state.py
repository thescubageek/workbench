#!/usr/bin/env python3
"""digest-state.py — the daily-digest board's state file, and the board built from it.

digest-state.py init  <state-file>   stdin: init input   stdout: nothing
digest-state.py board <state-file>   stdin: facts        stdout: board JSON

exit 0  done
exit 1  refused input, a PHI pattern. One stderr line, `PHI pattern in <path>`, never the
        value, and nothing written
exit 2  cannot run: bad usage, a missing or unreadable state file, input that is not JSON or
        not the expected shape. One stderr line

Writes go to a temporary file in the same directory, then os.replace().

init: stdin is {"date", "board", "items": [{"rank", "command", "model", "effort", "refs"}]}.
The items ranks equal the board.today ranks. Every string and key is scanned for PHI with
artifact-render.py's patterns. Each item gets launch null, state "not-started", where null.
Over an existing state file, an item whose non-null command equals an old item's command keeps
that item's launch, state and where.

board: stdin is {"now", "self_session", "workspaces": [...] | null, "items": {"<rank>":
{"pr", "jira", "plan"}}}. Per item, the first rule that holds sets the state:
  done         pr.merged is true, or jira.status lowercased is done, closed or resolved, or
               plan.open is 0 and plan.done is above 0
  running      one of the item's chats is running
  your-turn    one of the item's chats is idle or waiting_for_user
  not-started
The item's workspace is the one workspace whose branch equals refs.branch; its chats are that
workspace's chats. where is that workspace's name when workspaces is a list, else the old
where. The new state and where are written to the state file. stdout is the state file's
board with updated = facts.now and state and where on each Today row, as sorted JSON.
"""
import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
RENDERER = os.path.join(HERE, 'artifact-render.py')
DONE_STATUSES = ('done', 'closed', 'resolved')


class Refused(Exception):
    pass


def fail(msg):
    print(f"digest-state: {msg}", file=sys.stderr)
    sys.exit(2)


def load_renderer():
    was = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location('artifact_render', RENDERER)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = was
    return mod


def scan(value, pats, path, matches):
    if isinstance(value, str):
        if matches(value, pats):
            raise Refused(f"PHI pattern in {path or '<root>'}")
    elif isinstance(value, list):
        for i, item in enumerate(value):
            scan(item, pats, f"{path}[{i}]", matches)
    elif isinstance(value, dict):
        if any(matches(key, pats) for key in value):
            raise Refused(f"PHI pattern in {path or '<root>'}")
        for key, item in value.items():
            scan(item, pats, f"{path}.{key}" if path else key, matches)


def read_stdin():
    try:
        return json.loads(sys.stdin.read())
    except ValueError:
        fail("stdin is not JSON")


def read_state(path):
    try:
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
    except (OSError, ValueError):
        fail(f"cannot read the state file: {path}")
    if not isinstance(data, dict) or not isinstance(data.get('items'), list) \
            or not isinstance(data.get('board'), dict):
        fail(f"the state file is not the expected shape: {path}")
    return data


def write_state(path, data):
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=parent, prefix='.digest-state.')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, sort_keys=True)
        os.replace(tmp, path)
    except OSError:
        if os.path.exists(tmp):
            os.unlink(tmp)
        fail(f"cannot write the state file: {path}")


def is_rank(value):
    return isinstance(value, int) and not isinstance(value, bool)


def cmd_init(path):
    data = read_stdin()
    if not isinstance(data, dict) or not isinstance(data.get('board'), dict) \
            or not isinstance(data['board'].get('today'), list) \
            or not isinstance(data.get('items'), list):
        fail("init input is not the expected shape")
    items = data['items']
    today = data['board']['today']
    if not all(isinstance(x, dict) and is_rank(x.get('rank')) for x in items + today):
        fail("init input is not the expected shape")
    if sorted(i['rank'] for i in items) != sorted(r['rank'] for r in today):
        fail("items ranks differ from board.today ranks")
    renderer = load_renderer()
    pats = renderer.phi_patterns()
    try:
        scan(data, pats, '', renderer.matches)
    except Refused as e:
        print(f"digest-state: {e}", file=sys.stderr)
        sys.exit(1)
    old = {}
    if os.path.exists(path):
        for it in read_state(path)['items']:
            if isinstance(it, dict) and it.get('command') is not None:
                old.setdefault(it['command'], it)
    out = []
    for it in items:
        new = {k: it.get(k) for k in ('rank', 'command', 'model', 'effort', 'refs')}
        new.update(launch=None, state='not-started', where=None)
        prev = old.get(it.get('command')) if it.get('command') is not None else None
        if prev:
            new.update(launch=prev.get('launch'), state=prev.get('state'),
                       where=prev.get('where'))
        out.append(new)
    write_state(path, {'date': data.get('date'), 'board': data['board'], 'items': out})


def is_done(src):
    pr, jira, plan = src.get('pr'), src.get('jira'), src.get('plan')
    if isinstance(pr, dict) and pr.get('merged') is True:
        return True
    if isinstance(jira, dict) and isinstance(jira.get('status'), str) \
            and jira['status'].lower() in DONE_STATUSES:
        return True
    if isinstance(plan, dict) and plan.get('open') == 0 \
            and isinstance(plan.get('done'), int) and plan['done'] > 0:
        return True
    return False


def workspace_of(item, workspaces):
    branch = (item.get('refs') or {}).get('branch')
    if branch is None:
        return None
    found = [w for w in workspaces if isinstance(w, dict) and w.get('branch') == branch]
    return found[0] if len(found) == 1 else None


def next_state(item, src, workspaces):
    listed = isinstance(workspaces, list)
    ws = workspace_of(item, workspaces) if listed else None
    where = (ws or {}).get('name') if listed else item.get('where')
    if is_done(src):
        return 'done', where
    if not listed:
        return 'not-started', where
    chats = [c.get('state') for c in (ws or {}).get('chats') or [] if isinstance(c, dict)]
    if 'running' in chats:
        return 'running', where
    if 'idle' in chats or 'waiting_for_user' in chats:
        return 'your-turn', where
    return 'not-started', where


def cmd_board(path):
    state = read_state(path)
    facts = read_stdin()
    if not isinstance(facts, dict) or not isinstance(facts.get('items', {}), dict):
        fail("facts are not the expected shape")
    sources = facts.get('items') or {}
    workspaces = facts.get('workspaces')
    by_rank = {}
    for item in state['items']:
        src = sources.get(str(item.get('rank'))) or {}
        item['state'], item['where'] = next_state(item, src, workspaces)
        by_rank[item.get('rank')] = item
    board = dict(state['board'], updated=facts.get('now'))
    rows = []
    for row in board.get('today') or []:
        item = by_rank.get(row.get('rank')) or {}
        rows.append(dict(row, state=item.get('state'), where=item.get('where')))
    board['today'] = rows
    out = json.dumps(board, sort_keys=True)
    write_state(path, state)
    print(out)


COMMANDS = {'init': cmd_init, 'board': cmd_board}


def main(argv):
    if len(argv) != 2 or argv[0] not in COMMANDS:
        fail("usage: digest-state.py init|board <state-file>")
    try:
        COMMANDS[argv[0]](argv[1])
    except Exception:
        fail("input is not the expected shape")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
