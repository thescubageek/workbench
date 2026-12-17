# daily-digest — Conductor procedures

Write this output in wb Technical English (WBTE): read [technical-english.md](../../docs/reference/technical-english.md) and apply it. Keep every exempt token exactly as it is.

**Read this only when a gated paragraph in [SKILL.md](SKILL.md) directs you to.** It holds the
`daily-digest` procedures that run only in Conductor. A session without the Conductor tools
never reads this doc, and pays no extra tokens.

## Launch

1. Load the tools with `ToolSearch`: `PublishArtifact`, `CreateWorkspace`, `CreateSession`,
   `ListModels`, `ListWorkspaces`, `ListSessions` and `WhoAmI`, each as `mcp__conductor__<name>`.
2. Read `.context/daily-digest/<today>.state.json`. List the items with a `command` and a null
   `launch`. If there are none, ask nothing and stop.
3. Gather the launch input, in the shape that `digest-state.py`'s docstring states:
   - `models`: call `ListModels` with `filter: {"agents": ["claude"]}`. Map each of its
     `items` to `{"id": <id>, "efforts": <effortLevels>}`.
   - `self_session` and `workspaces`: gather them as *Refresh* step 3 does.

   Then run `plan` with every listed rank, as a preview:

   ```bash
   cat <<'WB_LAUNCH_JSON' | "${CLAUDE_PLUGIN_ROOT}/scripts/digest-state.py" plan ".context/daily-digest/<today>.state.json" --picks "<ranks>"
   <the launch input>
   WB_LAUNCH_JSON
   ```

4. Ask one question. Write one line per listed item: `<rank>. <command> → <workspace name>`, or
   `→ new workspace`, or `→ not startable: <reason>`. `<command>` is the item's `command`.
   `<workspace name>` is the `name` that `ListWorkspaces` gives for the launch's
   `workspace_id`. Ask which ranks to start. The reply confirms these launches only.
5. If the reply names no listed rank, stop. Start no chat, write no record, arm no timer.
6. Gather the launch input again. Run `plan` with the picked ranks, as in step 3.
7. Start each launch. Make each new ID with `uuidgen | tr A-Z a-z`, one run per ID. Pass
   `agent: "claude"`. Omit `model` or `effort` when it is `null`.
   - `new-chat`: call `CreateSession` with a new `sessionId` and `messageId`, and the launch's
     `workspace_id` as `workspaceId`. Add its `message`, `title`, `model` and `effort`.
   - `new-workspace`: call `CreateWorkspace` with a new `workspaceId`, the launch's `name`, and
     its `base_branch` as `baseBranch` when it is set. Add a `firstSession` with a new
     `sessionId` and `messageId`, and the same fields as `new-chat`.
   - `CreateWorkspace` returns in state `initializing`. It sends the message when the workspace
     is ready.
   - A retry with the same IDs returns what the first call created. Retry a failed call with
     the same IDs only.
   - Do not record a failed call. Its report line is `#<rank> not started: <tool> failed`.
8. Run `record` once, with an entry per successful launch:
   `{rank, workspace_id, chat_id, workspace_name, kind, time}`.
   - `kind` is the launch's action. `time` is the output of `date +"%H:%M %Z"`.
   - `new-chat`: `workspace_id` is the launch's. `chat_id` is the `sessionId`. `workspace_name`
     is the workspace's `name` from `ListWorkspaces`.
   - `new-workspace`: `workspace_id` is the `workspaceId` you made. `chat_id` is the
     `firstSession`'s `sessionId`. `workspace_name` is the `name` you passed.

   ```bash
   cat <<'WB_RECORD_JSON' | "${CLAUDE_PLUGIN_ROOT}/scripts/digest-state.py" record ".context/daily-digest/<today>.state.json"
   {"launches": [<the entries>]}
   WB_RECORD_JSON
   ```

   On exit 1 or 2, print `Launch not recorded: <the stderr line>`.
9. Print one line per pick:
   `#<rank> <command> → <workspace name> (new chat|new workspace) · <model or "default model"> / <effort or "default effort">`,
   or `#<rank> not started: <reason>`.
10. Republish the board as *Refresh* steps 3 and 4 do, and print its embed line. When at least
    one item started, arm the watch (*Watch*).

## Refresh

1. Load the tools with `ToolSearch`: `PublishArtifact`, `ListWorkspaces`, `ListSessions` and
   `WhoAmI`, each as `mcp__conductor__<name>`.
2. Read `.context/daily-digest/<today>.state.json`. If it is missing, print
   `No digest for today. Run /wb:daily-digest first.` and stop.
3. Gather the facts, in the shape that `digest-state.py`'s docstring states:
   - `now`: the output of `date +"%H:%M %Z"`.
   - `self_session`: this chat's ID from `WhoAmI`.
   - `workspaces`: the workspaces of this repository from `ListWorkspaces`. Follow `nextCursor`
     until it is null. Map each one to `{id, name, branch, state, chats: [{id, state}]}`.
   - Fill a workspace's `chats` from `ListSessions` when an item can match it by its launch, its
     branch or its ticket prefix. Make one call with `filter: {"workspaceIds": [...]}` for all
     of these workspaces, and follow `nextCursor`. Group its `items` by `workspaceId` into
     `{id, state}`. Set `chats: []` for every other workspace.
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
6. Arm the watch (*Watch*).

## Watch

The watch keeps one background timer, and republishes the board when a launched chat changes
state. The watch description is `wb daily-digest watch: <state file>`. `<state file>` is the
state file that the first arm used, `.context/daily-digest/<today>.state.json` on that day. A
wake takes it from its notification's description. Never recompute it from today's date.

1. **Arm.** Run `watch`. It prints `{"wait": <240|1200|null>, "reason": "..."}`.

   ```bash
   "${CLAUDE_PLUGIN_ROOT}/scripts/digest-state.py" watch "<state file>" --today "$(date +%F)"
   ```

   - When `wait` is `null`, stop (step 4).
   - When this session has a pending background task with the watch description, start nothing.
   - Else run `sleep <wait>` with the Bash tool. Set `run_in_background: true` and `timeout: 1500000`.
   - Set the Bash `description` to the watch description, exactly. The completion notification
     names it.
   - Keep one timer pending at a time. Never start a second timer.
2. **When to arm.** Arm at *Launch* step 10 when at least one item started. Arm at *Refresh*
   step 6. Arm at the end of each wake.
3. **Wake.** A completion notification with the watch description starts a wake.
   - Load the tools as *Refresh* step 1 does.
   - Gather `now`, `self_session` and `workspaces`, with their `chats`, as *Refresh* step 3
     does.
   - Run `changes` with these facts:

     ```bash
     cat <<'WB_WATCH_JSON' | "${CLAUDE_PLUGIN_ROOT}/scripts/digest-state.py" changes "<state file>"
     <the facts>
     WB_WATCH_JSON
     ```

   - No change: print nothing but step 5's lines. Go to Arm.
   - A change: gather `items` for the ranks in `changed` only, as *Refresh* step 3 does.
     Run `board` on `<state file>` with `workspaces` and those `items`. Render and publish as
     *Refresh* step 4 does. Go to Arm.
   - Do not arm before `changes` and `board` finish.
4. **Stop.** When `watch` prints `"wait": null`, arm nothing and print nothing.
5. **A failed read.** On exit 0, print each `digest-state:` stderr line from `changes` or
   `board`. The wake continues to Arm. On a non-zero exit from `changes`, print
   `Watch stopped: <the stderr line>`. Arm nothing.
