# daily-digest — Conductor procedures

Write this output in wb Technical English (WBTE): read [technical-english.md](../../docs/reference/technical-english.md) and apply it. Keep every exempt token exactly as it is.

**Read this only when a gated paragraph in [SKILL.md](SKILL.md) directs you to.** It holds the
`daily-digest` procedures that run only in Conductor. A session without the Conductor tools
never reads this doc, and pays no extra tokens.

## Refresh

1. Load the tools with `ToolSearch`: `PublishArtifact`, `ListWorkspaces`, `ListSessions` and
   `WhoAmI`, each as `mcp__conductor__<name>`.
2. Read `.context/daily-digest/<today>.state.json`. If it is missing, print
   `No digest for today. Run /wb:daily-digest first.` and stop.
3. Gather the facts, in the shape that `digest-state.py`'s docstring states:
   - `now`: the output of `date +"%H:%M %Z"`.
   - `self_session`: this chat's ID from `WhoAmI`.
   - `workspaces`: the workspaces of this repository from `ListWorkspaces`. Map each one to
     `{id, name, branch, state, chats: [{id, state}]}`.
   - Fill a workspace's `chats` from `ListSessions` when an item can match it by its launch, its
     branch or its ticket prefix. Set `chats: []` for every other workspace.
   - `items`, keyed by rank: `pr` from `gh pr view <url> --json state`, as `{"merged": true}`
     when `state` is `MERGED`, else `{"merged": false}`. `jira` as `{"status": "<status>"}` from
     the issue. `plan` as `{"open": <n>, "done": <n>}` from the `counts` of
     `${CLAUDE_PLUGIN_ROOT}/scripts/plan-view.py <plan>`.
   - A failed call is `{"error": "<tool> failed"}`. A missing reference is `null`.
4. Run `digest-state.py board` with these facts, then render and publish. Follow steps 2 and 3
   of the Build steps in [artifact-views.md](../../docs/reference/artifact-views.md)'s
   `### digest` section, and its exit handling. Use these facts in place of the facts that its
   step 2 describes. On exit 1, print the `View not published:` line and scrub nothing. Refresh
   writes no digest file, and `board` writes nothing when it refuses. On exit 0, print each
   `digest-state:` stderr line as a gap line, then print the embed line.
5. Run no collector. Do not re-rank. Do not write `last-run`. Do not write the digest file.
