#!/usr/bin/env python3
"""digest-state.py — the daily-digest board's state file, and the board built from it.

digest-state.py init  <state-file>   stdin: init input   stdout: nothing
digest-state.py board <state-file>   stdin: facts        stdout: board JSON
digest-state.py plan  <state-file> --picks "<ranks>"
                                     stdin: launch input stdout: launches JSON
digest-state.py record <state-file>  stdin: launch results stdout: nothing
digest-state.py changes <state-file> stdin: facts        stdout: {"changed": [...]}
digest-state.py watch <state-file> --today <YYYY-MM-DD>
                                     stdout: {"wait", "reason"}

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

plan: --picks holds ranks separated by spaces, commas or both. A token that is not a positive
integer exits 2. stdin is {"models": [{"id", "efforts": [...]}], "self_session", "workspaces":
[{"id", "name", "branch", "state", "chats": [{"id", "state"}]}] | null | {"error"}}. A
workspaces value that is not a list matches nothing. plan reads the state file and writes
nothing. stdout is {"launches": [...]}, as sorted JSON, one entry per distinct pick in rank
order, each with rank, action, workspace_id, base_branch, name, title, message, model, effort
and reason. The item's workspaces are those board matches by branch or ticket prefix.
Per pick, the first rule that holds sets the action:
  1 skip           the rank is not an item: `not a listed rank`
  2 skip           command is null: `no launch command`
  3 skip           launch is set: `already launched in <launch.workspace_name>`, or
                   `PHI pattern` when that name matches one
  4 skip           the command, or the name of a workspace it would use or name, matches a
                   PHI pattern: `PHI pattern`, every other field null
  5 skip           two or more workspaces: `more than one workspace: <names>`
  6 skip           a chat in the one workspace, not self_session, is running:
                   `chat running in <name>`
  7 skip           an earlier pick targets the one workspace: `same workspace as #<rank>`
  8 new-chat       one workspace: its workspace_id
  9 new-workspace  base_branch refs.branch, name refs.ticket or digest-<date>-<rank>
Title is `Digest <date> #<rank>`, message is the command. The model is the highest-versioned
models id, by the tuple of its integers then the id, that equals or starts with "<family>-",
the family being the first of fable, opus, sonnet, haiku in the item's model. The effort is
the item's when that model lists it. Otherwise each is null, as are all but rank, action and
reason on a skip.

record: stdin is {"launches": [{"rank", "workspace_id", "chat_id", "workspace_name", "kind",
"time"}]}. Each listed item's launch is set to the entry without rank. Nothing else changes.
Every launch is checked before anything is written, so one failure writes nothing. The whole
input is scanned for PHI first. Exit 2 when a rank is not an item, an item already has a
launch, a rank appears twice, kind is not new-chat or new-workspace, or the input is not the
shape above (the rank an integer, every other value a string).

changes: stdin is board's facts; items is ignored. Each item with a launch and a stored state
other than done gets the state board's rules 4 to 7 give from workspaces alone. stdout is
{"changed": [<rank>, ...]}, ascending, for each item whose state differs from the stored one.
workspaces as {"error"} or null gives an empty list, and {"error"} prints
`digest-state: workspaces read failed` on stderr. changes writes nothing.

watch: reads the state file only and writes nothing. --today must be a YYYY-MM-DD date.
stdout is {"wait": <seconds> | null, "reason"}. The first rule that holds:
  1 date passed                    --today is later than the state file's date: null
  2 nothing launched               no item has a launch: null
  3 all launched items finished    every launched item is done or failed: null
  4 a launched chat is running     a launched item's state is running: 240
  5 no launched chat is running    1200
"""
import importlib.util
import json
import os
import re
import sys
import tempfile
from datetime import date as Date

HERE = os.path.dirname(os.path.abspath(__file__))
RENDERER = os.path.join(HERE, 'artifact-render.py')
DONE_STATUSES = ('done', 'closed', 'resolved')
FAMILIES = ('fable', 'opus', 'sonnet', 'haiku')
PLAN_KEYS = ('rank', 'action', 'workspace_id', 'base_branch', 'name', 'title', 'message',
             'model', 'effort', 'reason')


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


def branch_matches(refs, workspaces):
    live = [w for w in workspaces if isinstance(w, dict)
            and w.get('state') not in ('archived', 'failed')]
    branch, ticket = refs.get('branch'), refs.get('ticket')
    if branch is not None:
        return [w for w in live if w.get('branch') == branch]
    if isinstance(ticket, str) and ticket:
        return [w for w in live if isinstance(w.get('branch'), str)
                and w['branch'].startswith(f"{ticket}/")]
    return []


def workspace_of(item, workspaces):
    launch = item.get('launch')
    refs = item.get('refs') or {}
    if isinstance(launch, dict):
        found = [w for w in workspaces if isinstance(w, dict)
                 and w.get('id') == launch.get('workspace_id')]
    else:
        found = branch_matches(refs, workspaces)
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
    return chat_state(item, ws, self_session), where


def chat_state(item, ws, self_session):
    chats = [c for c in (ws or {}).get('chats') or []
             if isinstance(c, dict) and (self_session is None or c.get('id') != self_session)]
    launch = item.get('launch')
    if isinstance(launch, dict):
        launch_chat = [c for c in chats if c.get('id') == launch.get('chat_id')]
        if ws is None or ws.get('state') == 'failed' \
                or any(c.get('state') == 'error' for c in launch_chat):
            return 'failed'
    states = [c.get('state') for c in chats]
    if 'running' in states:
        return 'running'
    if 'idle' in states or 'waiting_for_user' in states:
        return 'your-turn'
    return 'not-started'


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


def parse_picks(text):
    tokens = [t for t in re.split(r'[\s,]+', text) if t]
    if not all(re.fullmatch(r'[0-9]+', t) and int(t) > 0 for t in tokens):
        fail("--picks holds a token that is not a positive integer")
    return sorted({int(t) for t in tokens})


def pick_model(item, models):
    text = item.get('model')
    text = text.lower() if isinstance(text, str) else ''
    family = next((f for f in FAMILIES if f in text), None)
    if family is None:
        return None, None
    found = [m for m in models if m['id'] == family or m['id'].startswith(f"{family}-")]
    if not found:
        return None, None
    best = max(found, key=lambda m: (tuple(int(n) for n in re.findall(r'[0-9]+', m['id'])),
                                     m['id']))
    effort = item.get('effort')
    return best['id'], effort if effort in best['efforts'] else None


def plan_one(rank, item, ctx, targets):
    skip = dict({k: None for k in PLAN_KEYS}, rank=rank, action='skip')

    def phi(v):
        try:
            scan(v if isinstance(v, (list, dict)) else str(v), ctx['pats'], '', ctx['matches'])
        except Refused:
            return True
        return False

    if item is None:
        return dict(skip, reason='not a listed rank')
    command = item.get('command')
    if command is None:
        return dict(skip, reason='no launch command')
    launch = item.get('launch')
    if launch is not None:
        if phi(launch.get('workspace_name')):
            return dict(skip, reason='PHI pattern')
        return dict(skip, reason=f"already launched in {launch.get('workspace_name')}")
    refs = item.get('refs') or {}
    found = branch_matches(refs, ctx['workspaces'])
    ticket = refs.get('ticket')
    if found:
        names = [w.get('name') for w in found]
    else:
        names = [ticket if ticket else f"digest-{ctx['date']}-{rank}"]
    if any(phi(v) for v in [command] + names):
        return dict(skip, reason='PHI pattern')
    if len(found) > 1:
        return dict(skip, reason=f"more than one workspace: {', '.join(map(str, names))}")
    model, effort = pick_model(item, ctx['models'])
    entry = dict(skip, title=f"Digest {ctx['date']} #{rank}", message=command, model=model,
                 effort=effort)
    if not found:
        return dict(entry, action='new-workspace', base_branch=refs.get('branch'),
                    name=names[0])
    ws = found[0]
    if any(isinstance(c, dict) and c.get('state') == 'running'
           and c.get('id') != ctx['self_session'] for c in ws.get('chats') or []):
        return dict(skip, reason=f"chat running in {ws.get('name')}")
    if ws.get('id') in targets:
        return dict(skip, reason=f"same workspace as #{targets[ws.get('id')]}")
    targets[ws.get('id')] = rank
    return dict(entry, action='new-chat', workspace_id=ws.get('id'))


def cmd_plan(path, picks_text):
    picks = parse_picks(picks_text)
    state = read_state(path)
    data = read_stdin()
    if not isinstance(data, dict) or not isinstance(data.get('models'), list):
        fail("launch input is not the expected shape")
    models = data['models']
    if not all(isinstance(m, dict) and isinstance(m.get('id'), str)
               and isinstance(m.get('efforts'), list) for m in models):
        fail("launch input is not the expected shape")
    workspaces = data.get('workspaces')
    if not (workspaces is None or isinstance(workspaces, list) or is_error(workspaces)):
        fail("launch input is not the expected shape")
    renderer = load_renderer()
    ctx = {'date': state.get('date'), 'models': models, 'self_session': data.get('self_session'),
           'workspaces': workspaces if isinstance(workspaces, list) else [],
           'pats': renderer.phi_patterns(), 'matches': renderer.matches}
    by_rank = {it['rank']: it for it in state['items']}
    targets = {}
    launches = [plan_one(rank, by_rank.get(rank), ctx, targets) for rank in picks]
    print(json.dumps({'launches': launches}, sort_keys=True))


RECORD_KEYS = ('workspace_id', 'chat_id', 'workspace_name', 'kind', 'time')


def cmd_record(path):
    data = read_stdin()
    renderer = load_renderer()
    try:
        scan(data, renderer.phi_patterns(), '', renderer.matches)
    except Refused as e:
        print(f"digest-state: {e}", file=sys.stderr)
        sys.exit(1)
    state = read_state(path)
    if not isinstance(data, dict) or not isinstance(data.get('launches'), list):
        fail("record input is not the expected shape")
    by_rank = {it['rank']: it for it in state['items'] if isinstance(it, dict)}
    seen = set()
    for entry in data['launches']:
        if not isinstance(entry, dict) or not is_rank(entry.get('rank')) \
                or not all(isinstance(entry.get(k), str) for k in RECORD_KEYS):
            fail("record input is not the expected shape")
        rank = entry['rank']
        if rank not in by_rank:
            fail(f"rank {rank} is not an item")
        if rank in seen:
            fail(f"rank {rank} appears twice")
        if by_rank[rank].get('launch') is not None:
            fail(f"rank {rank} already has a launch")
        if entry['kind'] not in ('new-chat', 'new-workspace'):
            fail(f"rank {rank}: kind is not new-chat or new-workspace")
        seen.add(rank)
    for entry in data['launches']:
        by_rank[entry['rank']]['launch'] = {k: entry[k] for k in RECORD_KEYS}
    write_state(path, state)


def cmd_changes(path):
    state = read_state(path)
    facts = read_stdin()
    if not isinstance(facts, dict):
        fail("facts are not the expected shape")
    workspaces = facts.get('workspaces')
    if not (workspaces is None or isinstance(workspaces, list) or is_error(workspaces)):
        fail("facts are not the expected shape")
    changed = []
    if isinstance(workspaces, list):
        for item in state['items']:
            if isinstance(item.get('launch'), dict) and item.get('state') != 'done':
                ws = workspace_of(item, workspaces)
                if chat_state(item, ws, facts.get('self_session')) != item.get('state'):
                    changed.append(item['rank'])
    elif is_error(workspaces):
        print("digest-state: workspaces read failed", file=sys.stderr)
    print(json.dumps({'changed': sorted(changed)}, sort_keys=True))


def valid_date(text):
    try:
        return bool(re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', text)) \
            and bool(Date.fromisoformat(text))
    except ValueError:
        return False


def cmd_watch(path, today):
    if not valid_date(today):
        fail("--today is not a YYYY-MM-DD date")
    state = read_state(path)
    launched = [i for i in state['items'] if isinstance(i, dict) and i.get('launch') is not None]
    if isinstance(state.get('date'), str) and today > state['date']:
        wait, reason = None, 'date passed'
    elif not launched:
        wait, reason = None, 'nothing launched'
    elif all(i.get('state') in ('done', 'failed') for i in launched):
        wait, reason = None, 'all launched items finished'
    elif any(i.get('state') == 'running' for i in launched):
        wait, reason = 240, 'a launched chat is running'
    else:
        wait, reason = 1200, 'no launched chat is running'
    print(json.dumps({'wait': wait, 'reason': reason}, sort_keys=True))


COMMANDS = {'init': cmd_init, 'board': cmd_board, 'plan': cmd_plan, 'record': cmd_record,
            'changes': cmd_changes, 'watch': cmd_watch}

FLAGS = {'plan': '--picks', 'watch': '--today'}


def main(argv):
    if not argv or argv[0] not in COMMANDS \
            or len(argv) != (4 if argv[0] in FLAGS else 2) \
            or (argv[0] in FLAGS and argv[2] != FLAGS[argv[0]]):
        fail('usage: digest-state.py init|board|record|changes <state-file>, '
             'plan <state-file> --picks "<ranks>", or watch <state-file> --today <YYYY-MM-DD>')
    try:
        COMMANDS[argv[0]](argv[1], *argv[3:])
    except Exception:
        fail("input is not the expected shape")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
