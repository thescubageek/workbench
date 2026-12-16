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

board: stdin is {"now", "self_session", "workspaces": [...] | null | {"error"}, "items":
{"<rank>": {"pr", "jira", "plan"}}}. Each source may be null or {"error"}. Any other
workspaces value exits 2.
An item's workspace is the one whose id equals launch.workspace_id when it has a launch.
Without one, it is the one workspace whose branch equals refs.branch, or with no refs.branch
the one whose branch starts with "<refs.ticket>/". Archived and failed workspaces never match
by branch. Zero or several matches give no workspace. The item's chats are its workspace's
chats without the self_session chat.
Per item, the first rule that holds sets the state:
  1 out of scope  the rank is not in facts.items and workspaces is not a list: keep the old
                  state and where
  2 done          pr.merged is true, or jira.status lowercased is done, closed or resolved,
                  or plan.open is 0 and plan.done is above 0, or the old state is done and
                  the rank is not in facts.items
  3 failed read   a source or workspaces is {"error"}: keep the old state and where, and print
                  `digest-state: item <rank>: <source> read failed` on stderr, exit 0
  4 failed        the item has a launch, and its workspace is absent, or in state failed, or
                  the launch.chat_id chat is in state error
  5 running       one of the item's chats is running
  6 your-turn     one of the item's chats is idle or waiting_for_user
  7 not-started
Rules 4 to 7 need workspaces as a list. where is the workspace's name when workspaces is a
list, else the old where. Each new where is scanned for PHI. A match exits 1 with
`PHI pattern in items[<i>].where` and writes nothing. The new state and where are written to
the state file. stdout is the state file's board with updated = facts.now and state and where
on each Today row, as sorted JSON.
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
    live = [w for w in workspaces if isinstance(w, dict)]
    launch = item.get('launch')
    refs = item.get('refs') or {}
    if isinstance(launch, dict):
        found = [w for w in live if w.get('id') == launch.get('workspace_id')]
    else:
        live = [w for w in live if w.get('state') not in ('archived', 'failed')]
        branch, ticket = refs.get('branch'), refs.get('ticket')
        if branch is not None:
            found = [w for w in live if w.get('branch') == branch]
        elif isinstance(ticket, str) and ticket:
            found = [w for w in live if isinstance(w.get('branch'), str)
                     and w['branch'].startswith(f"{ticket}/")]
        else:
            found = []
    return found[0] if len(found) == 1 else None


def is_error(value):
    return isinstance(value, dict) and 'error' in value


def next_state(item, src, in_scope, workspaces, self_session, warnings):
    old = (item.get('state'), item.get('where'))
    listed = isinstance(workspaces, list)
    if not in_scope and not listed:
        return old
    ws = workspace_of(item, workspaces) if listed else None
    where = (ws or {}).get('name') if listed else item.get('where')
    if is_done(src) or (old[0] == 'done' and not in_scope):
        return 'done', where
    failed = [k for k in ('pr', 'jira', 'plan') if is_error(src.get(k))]
    if is_error(workspaces):
        failed.append('workspaces')
    if failed:
        warnings += [f"digest-state: item {item.get('rank')}: {source} read failed"
                     for source in failed]
        return old
    if not listed:
        return 'not-started', where
    chats = [c for c in (ws or {}).get('chats') or []
             if isinstance(c, dict) and (self_session is None or c.get('id') != self_session)]
    launch = item.get('launch')
    if isinstance(launch, dict):
        launch_chat = [c for c in chats if c.get('id') == launch.get('chat_id')]
        if ws is None or ws.get('state') == 'failed' \
                or any(c.get('state') == 'error' for c in launch_chat):
            return 'failed', where
    states = [c.get('state') for c in chats]
    if 'running' in states:
        return 'running', where
    if 'idle' in states or 'waiting_for_user' in states:
        return 'your-turn', where
    return 'not-started', where


def cmd_board(path):
    state = read_state(path)
    facts = read_stdin()
    if not isinstance(facts, dict) or not isinstance(facts.get('items', {}), dict):
        fail("facts are not the expected shape")
    sources = facts.get('items') or {}
    workspaces = facts.get('workspaces')
    if not (workspaces is None or isinstance(workspaces, list) or is_error(workspaces)):
        fail("facts are not the expected shape")
    renderer = load_renderer()
    pats = renderer.phi_patterns()
    by_rank = {}
    warnings = []
    for i, item in enumerate(state['items']):
        key = str(item.get('rank'))
        src = sources.get(key) or {}
        item['state'], item['where'] = next_state(item, src, key in sources, workspaces,
                                                  facts.get('self_session'), warnings)
        if isinstance(item['where'], str) and renderer.matches(item['where'], pats):
            print(f"digest-state: PHI pattern in items[{i}].where", file=sys.stderr)
            sys.exit(1)
        by_rank[item.get('rank')] = item
    board = dict(state['board'], updated=facts.get('now'))
    rows = []
    for row in board.get('today') or []:
        item = by_rank.get(row.get('rank')) or {}
        rows.append(dict(row, state=item.get('state'), where=item.get('where')))
    board['today'] = rows
    out = json.dumps(board, sort_keys=True)
    write_state(path, state)
    for line in warnings:
        print(line, file=sys.stderr)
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
