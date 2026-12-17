---
project: digest-launch-and-track
ticket: null
created: 2026-12-16
created_timestamp: 2026-12-16T18:19:06Z
status: approved
last_updated: 2026-12-16
designer: scraig
git_commit: 27b0bb01068a8075eefa4d0482600d1c2a3ca9ca
git_branch: wb-4.3.0/digest_launch_and_track
repository: thescubageek/workbench
tags: [design, architecture, digest-launch-and-track]
depends_on: research.md
design_approach: "Launch by pick into the branch's workspace (R2), refresh from a state file, and a background-timer watch (B)"
---

# Design: digest-launch-and-track

**Created**: 2026-12-16 18:19 UTC
**Designer**: scraig
**Ticket**: N/A

<!-- The status is only in the frontmatter `status:` field. Do not repeat it here.
     /wb:create-tasks and forge read that field, and it changes. A second copy is out of
     date as soon as the design is approved. `created` and `ticket` are repeated above,
     because they do not change after creation. -->

## Problem Statement

The Goal is to start the Today items the user picks from the daily-digest board, and to keep
the board current as that work finishes.

Today the digest ends with a ranked Today list, an entry point and a model and effort tier for
each item (`daily-digest/SKILL.md:174-179`, `:216-221`). In Conductor it also publishes a
board (`SKILL.md:241-250`). To start an item, the user creates a workspace by hand, types the
entry point, and sets the model and effort again. After that, the board is a snapshot. Work
done in other workspaces does not show on it until the next full digest, which runs every
collector again.

The board cannot do this itself. A Conductor page runs in a sandbox, and `artifact.data()` is
the only call it has (research.md, "Conductor's MCP tools"). The digest session can do it,
because Conductor's MCP server can create workspaces and chats and report their states. The
Q1 probe showed that a launched chat runs a `/wb:` first message as that skill, at the model
the call gives it (research.md, Follow-up Research).

Without this change, the tier that the digest picks for each item is typed again by hand or
lost, and the board is out of date from the moment the user starts work.

### Success Metrics

Each metric refines one Intent statement from README.md. Rules: plugin
docs/reference/plan-intent.md.

- In a Conductor session, after the board, the digest asks one question. It lists each Today item that has a launch command, with its rank, the command and its target workspace (refines: S1)
- For each picked item, a live run shows one new chat: in the workspace that has the item's branch, or in a new workspace when no workspace has it. `GetSessions` shows that chat, and its first message is the item's launch command exactly (refines: S1)
- Each launched chat runs at the `ListModels` model for the item's tier family and at the item's effort. The launch report line names both (refines: S1)
- A picked item is not started when a chat in its branch's workspace is running, or when more than one workspace matches it. The launch report gives the reason (refines: S1)
- `/wb:daily-digest refresh` in a Conductor session reads today's state file. It re-checks only that file's Today items and republishes the board. It runs no collector, does not re-rank, and does not write `last-run` (refines: S2)
- Each Today row on the board carries a state from the state script's rule. The inputs are the item's chats (`GetSessions`, `ListWorkspaces`, `ListSessions`), its PR, its Jira status and its plan checkboxes. A live run in which an item's PR merges between two refreshes shows that row as `done` (refines: S2)
- The board shows "Updated" with the time of its last publish, and the text `/wb:daily-digest refresh`. `test-artifact-render` checks both in the template (refines: S2)
- After a launch, the digest session arms one background timer. A live run shows a new board version within one wait after a launched chat goes from `running` to `idle` (refines: S3)
- The watch waits 4 minutes while a launched chat is running and 20 minutes while none is running. It stops when every launched item is `done` or `failed`, or when the local date is past the digest's date (refines: S3)
- Every new Conductor-only paragraph in `daily-digest/SKILL.md` ends with the gated sentence "In any other session, … word for word. Add no note …". A contract test run by `check` pins that sentence in every Conductor-gated paragraph of every shipped skill (refines: S4)
- `digest-template.md`, and every part of `daily-digest/SKILL.md` outside its Conductor-gated items, have no change in the 4.3.0 diff. The exceptions are the argument line, the `refresh` word in the inputs, and the PHI rule's list of channels (refines: S4)
- In a Conductor session, a reply to the launch question that names no listed rank starts no chat, writes no launch record and arms no timer. The output before the question is the 4.2.x output (refines: S4)

**Deferred**: none

## Design Approach

The digest session does the work, and the board only shows it. The design has three parts,
each gated on Conductor's tools, and one shared record.

1. **Launch.** After the board, the digest asks which Today items to start. Each picked item
   gets a new chat in the workspace that has its branch, or a new workspace. The chat's first
   message is the item's launch command, at the item's model and effort.
2. **Refresh.** `/wb:daily-digest refresh` reads today's state file, gets the current facts
   for each Today item, and republishes the board.
3. **Watch.** After a launch, the digest session arms a background timer. Each wake reads the
   launched chats' states and republishes the board when one changed.
4. **The record.** A state file, `.context/daily-digest/<YYYY-MM-DD>.state.json`, holds each
   Today item's launch command, references, launch record and last state. A state script beside
   `plan-view.py` turns the file and the new facts into the board's JSON, as `plan-view.py`
   does for the dashboard.

### Why This Approach

- **The session acts, and the page displays.** The sandbox rules out a page that starts work
  or fetches data. The digest session already has the MCP tools, and the probe exercised them.
- **A background timer, not a watch inside the turn (Decision 1, option B).** A forge runs for
  hours and stops at checkpoints, so a 30-minute watch inside the turn would miss most of it.
  The timer leaves the digest chat free, and it catches a chat that the user resumes later.
  The Q2 observation showed that a background task's completion starts a turn in an idle
  session (research.md, Follow-up Research). `touch-grass/SKILL.md:82` already relies on this.
- **The workspace that has the branch (Decision 2, option R2).** A PR with changes requested,
  or the active plan's next task, already has code on a branch. A new workspace starts a new
  branch without that code. The user approved this option and the S1 amendment that it needs.
- **A state file, not new columns in the digest file.** The digest file and the printed
  presentation stay as they are at 4.2.x, which is what S4 asks for. The state file is a
  `.context/` file that only Conductor sessions write.
- **A script for the state rule.** A rule in prose can come out differently on each run. A
  script with a contract test gives the same state for the same facts. `plan-view.py` and
  `test-plan-view` are the precedent.
- **The gated paragraph.** Each new step uses the wording that kept 4.2.0's board silent
  outside Conductor in 6 headless runs (`docs/plans/2026-12-09-artifact-plan-views/tasks.md:1109-1112`).

## Technical Decisions

### Architecture

- **The gate.** Launch, refresh and watch apply only in a session whose tool list has
  `mcp__conductor__PublishArtifact` and `mcp__conductor__CreateWorkspace`, loaded or deferred.
  The board itself keeps its 4.2.0 gate on `PublishArtifact` alone.
  - Rationale: launch needs `CreateWorkspace`, and refresh and watch need the board. Both tools
    come from the same `conductor` MCP server.
  - Trade-off: a session with the board tool but no workspace tools gets the 4.2.x board and
    nothing new.
  - Pattern reference: `daily-digest/SKILL.md:241-250`, `artifact-views.md:12-19`.
- **The launch step is a new Phase 5 item after the board.** It asks one question. The pick
  is the user's confirmation for those launches only. It does not carry to a refresh or to a
  later run.
  - Rationale: creating a chat or a workspace is a state change the user must agree to.
  - Trade-off: the user answers one more question on days they launch work.
  - Pattern reference: `adversarial-loop/SKILL.md:75-91`, `pr-description/SKILL.md:84-86`.
- **Phase 5 item 3's first-move offer does not change.** The launch question comes after the
  board embed line.
  - Rationale: S4 asks for the 4.2.x output before the question.
  - Trade-off: on a Conductor day the user sees both the first-move offer and the launch
    question.
- **A launch command comes from the item, never from its title.** It is the item's Entry point
  when that starts with `/`. For an item with a handoff and no command, it is
  `/wb:resume-handoff <absolute path>`. For an item with a plan directory and no command, it is
  `/wb:forge <plan directory>`. An item with none of these has no launch command, and the
  question does not list it.
  - Rationale: S1 names a command or a handoff. `forge` takes a plan directory and continues at
    the plan's next stage. An absolute path lets a chat in another workspace read the handoff.
  - Trade-off: a PR item whose Entry point is a link, not a command, cannot be launched.
  - Pattern reference: `digest-template.md:34-37`, `daily-digest/SKILL.md:216-221`.
- **The target is the workspace that has the item's branch (R2).**
  - The item's branch is its PR's head branch, its plan's `git_branch`, its handoff's
    `git_branch`, or a workspace branch whose name starts with `<ticket key>/`. The last rule
    follows `branch-naming.md`.
  - One workspace has the branch: start a new chat there with `CreateSession`.
  - One workspace has it, and a chat other than the digest's own chat is running there: do not
    start the item. Two agents in one worktree can overwrite each other's edits.
  - More than one workspace matches: do not start the item, and name the workspaces.
  - No workspace has it: create a new workspace. Set `baseBranch` to the item's branch when it
    has one (A1).
  - Rationale: approved option R2, amended S1.
  - Trade-off: each pick needs its branch looked up first.
- **The model comes from `ListModels` at launch time.** The item's tier names a family:
  `haiku`, `sonnet`, `opus` or `fable`. The model is the `claude` model ID that starts with
  that family. When more than one matches, the highest version wins. The effort is the item's
  effort when the model lists it. Otherwise the call omits effort.
  - Rationale: Conductor's IDs (`opus-5-5-1m`, `fable-5-2`) differ from the tier names, and they
    change between releases. A table in the skill would go out of date.
  - Trade-off: a family with no match starts on the user's default model. The report says so.
- **Refresh is a mode word.** `/wb:daily-digest refresh` binds `refresh` as the mode, not as
  the window, because a date is never that word. The argument hint becomes
  `"[since-date?|refresh] [project-or-ticket?]"`.
  - Rationale: S2 names the command. `implement`'s `[phase-number|continue]` is the precedent
    for a word in a positional slot.
  - Trade-off: none known. No date parses as `refresh`.
  - Pattern reference: `implement/SKILL.md:4`.
- **Refresh outside Conductor prints one line and stops.** The line says that refresh updates
  the Conductor board, and that `/wb:daily-digest` writes a new digest.
- **The watch is a background `sleep`, armed by the digest session.**
  - The launch arms it after at least one item started.
  - A refresh arms it when a launched item is not finished and no watch timer is pending in
    this session.
  - Each wake re-arms it until a stop rule holds.
  - Only one timer is pending at a time.
  - The timer's description names the watch step and the state file, so that a wake turn can
    act from the notification alone.
  - Rationale: Decision 1, option B.
  - Trade-off: the board can lag a change by one wait. The timer stops when Conductor quits or
    the machine sleeps. A refresh starts it again.
  - Pattern reference: `touch-grass/SKILL.md:78-91`, a self-contained wake prompt.
- **A wake prints only when it republishes.** A wake with no state change prints nothing.
- **A failed read is not a fact.** A failed MCP call or `gh` call during a refresh or a wake
  leaves that item's state as it was, and the output names the failure. It is never read as
  `not-started`.
  - Pattern reference: `adversarial-loop/waiting.md:26-28`.

### Data Model

- **The state file**: `.context/daily-digest/<YYYY-MM-DD>.state.json`, written in every
  session that publishes the board. The board is built from it, so the strict schema's new
  keys are always present. It holds:
  - `date`: the digest's date.
  - `items`: one entry per Today row, each with:
    - `rank`, `command` (the launch command, or `null`), `model` and `effort` (the tier).
    - `refs`: `ticket`, `pr` (URL), `plan` (directory), `handoff` (absolute path) and `branch`.
      Each is `null` when the item has none.
    - `launch`: `null`, or the workspace ID, chat ID, workspace name, whether it was a new
      workspace or a new chat, and the launch time.
    - `state` and `where`: the last values published on the board.
  - `board`: the board JSON of the last publish, without the per-row state, which the script
    adds.
- **The board's `digest` schema gains three keys.** The schema stays strict, so every producer
  writes all of them.
  - Top level: `updated`, a string with the local time of the publish and its time zone.
  - Each Today row: `state`, an enum of `not-started`, `running`, `your-turn`, `done` and
    `failed`.
  - Each Today row: `where`, the name of the workspace that holds the item's chat, or `null`.
- **The state rule**, in order. The first rule that holds sets the state:
  1. `done`: the item's PR is merged, its Jira issue is Done, Closed or Resolved, or every task
     in its plan is `[x]`.
  2. `failed`: its launched workspace is `failed` or missing, or its chat is in `error`.
  3. `running`: a chat for the item is `running`.
  4. `your-turn`: a chat for the item is `idle` or `waiting_for_user`.
  5. `not-started`: none of the above.
- **A full digest run in a Conductor session** writes the state file and the board with every
  row `not-started`, unless the facts that the collectors already returned say `done`.
- **The template** shows a state chip and the workspace name on each Today row. Its footer
  reads "Updated <time>. Run `/wb:daily-digest refresh` in this workspace to update." It keeps
  `--wb-amber` for warnings and inserts every value with `textContent`.

### Integration Points

- **`plugin/skills/daily-digest/SKILL.md`**: the argument line (`:4`), the inputs (`:57-67`), new
  Phase 5 items after the board (`:241-250`), a refresh section and a watch section, the PHI
  rule's list (`:269-271`), and the Integration list (`:313-326`).
- **`plugin/scripts/artifact-render.py`**: the `digest` schema (`:83-94`) gains `updated`,
  `state` and `where`. The PHI scan covers the new strings, because `scan()` walks every value
  (`:166-177`).
- **`plugin/scripts/artifact-templates/digest.html`**: the state chip, the workspace name and the
  footer.
- **The state script**: a new script in `plugin/scripts/`. It reads the state file and a facts
  JSON, applies the state rule, writes the state file, and prints the board JSON for
  `artifact-render.py digest`. It also refuses a launch command or a workspace name that
  matches a PHI pattern. It loads the patterns the same way the renderer does
  (`artifact-render.py:141-158`).
- **Contract tests**: `test-artifact-render` (the schema, the fixture
  `fixtures/artifact-render/digest.json`, `TEMPLATE_IDS` at `:178`), a test for the state script,
  and the gated-wording test. `plugin/scripts/check` runs all three.
- **`plugin/docs/reference/artifact-views.md`**:
  - The rule at `:28-29` changes from "never records status" to this: an artifact can show
    status that the stage read from its sources, but the plan documents and the digest's state
    file record status.
  - The rule at `:25` changes to one embed line for each publish.
  - The `### digest` section (`:330-371`) gains the new keys, the new places it publishes from
    (launch, refresh, wake) and the state file.
  - The rule at `:26-27` does not change. Refresh reads the state file, never the page.
- **`plugin/skills/help/SKILL.md:281-283`**: the Command Details signature gains `refresh`.
  CLAUDE.md rule 9 does not apply, because `daily-digest` is not a stage in the intake table.
- **The Conductor MCP tools**: `CreateWorkspace`, `CreateSession`, `ListModels`,
  `ListWorkspaces`, `ListSessions`, `GetSessions`, `GetWorkspaces` and `PublishArtifact`.
  `daily-digest` keeps no `allowed-tools` line, as at 4.2.0 (`CHANGELOG.md:71-72`).
- **Release**: `plugin/.claude-plugin/plugin.json:3` and `.claude-plugin/marketplace.json:12` go
  to `4.3.0`. `CHANGELOG.md` gets a 4.3.0 entry, and `README.md:144` describes launch and refresh.

## Scope Definition

### In Scope

- The launch question and the launch, in a Conductor session, for Today items with a launch
  command.
- The target rule (R2), the model mapping, and the launch report.
- `/wb:daily-digest refresh`, in a Conductor session and as one line outside it.
- The background-timer watch and its stop rules.
- The state file, the state script, and the state rule.
- The three new board keys, the template changes, and their tests.
- The gated-wording contract test for every Conductor-gated paragraph.
- The PHI check on launch commands and workspace names.
- The `artifact-views.md`, `help`, README, CHANGELOG and version changes.

### Out of Scope

- Clicking an item on the board, and an update button on the board (Non-goals). A page has only
  `artifact.data()`.
- A page that changes between publishes (Non-goal).
- Starting an item that the user did not pick (Non-goal).
- Changes to ranking, buckets or tiers (Non-goal).
- Hosts other than Conductor, and the Claude Code built-in artifact surface (Non-goal).
- Re-checking the Needs review, Blocked and Progress lists. Refresh and the watch re-check
  Today items only. The other lists stay as the full run wrote them.
- Launch commands for PR items whose Entry point is a link. That would change Phase 4's entry
  points and so the output outside Conductor.
- Repositories other than the digest's own. An item whose PR is in another repository has a
  target only when a workspace in this repository has its branch.
- Changes to the launched chat. It runs the installed plugin version, which the probe showed
  can differ from this branch's version.

## Success Criteria

### Functional Requirements

- [ ] The launch question lists only items with a launch command, and skips the question when there are none
- [ ] A pick starts each picked item in its target, or reports why it did not
- [ ] The launch report gives one line per picked item: rank, command, workspace name, model and effort, or the reason it did not start
- [ ] A refresh with no state file for today prints one line that names `/wb:daily-digest` and stops
- [ ] Refresh and each wake that changes a state publish a new version of the same board, with the slug unchanged
- [ ] The watch keeps at most one pending timer, and stops on its stop rules
- [ ] The state script gives the same board JSON for the same state file and facts

### Non-Functional Requirements

- [ ] Compatibility: in a session without the Conductor tools, the digest's printed output is the 4.2.x output
- [ ] Cost: a wake reads only the launched items' chats and workspaces, and re-checks an item's sources only when its chat state changed
- [ ] Cost: the 4-minute wait stays under the 270-second warm-cache limit that `touch-grass/SKILL.md:81` gives
- [ ] Privacy: a launch command, a workspace name, the state file and the board pass the digest's PHI patterns, or the item is skipped with its rank only
- [ ] Reliability: a failed read leaves the item's state as it was and is reported, never shown as `not-started`

## Risk Analysis

### Technical Risks

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| The timer stops when Conductor quits or the machine sleeps, so the board goes stale | Med | Med | The footer shows the update time and the refresh command. A refresh arms the timer again |
| A ticket-key branch match picks the wrong workspace | Med | Low | More than one match starts nothing. The report names the workspace for each launch |
| A second chat edits a worktree while another chat runs there | High | Med | The target rule does not start an item when a chat other than the digest's is running in that workspace |
| Conductor renames or drops a model ID | Low | Med | The model comes from `ListModels` at launch time. With no match, the report says the chat uses the default model |
| Wake turns spend tokens all day | Med | Med | A wake re-checks only changed items. The idle wait is 20 minutes. The watch stops on the date change |
| A launch command or a workspace name carries PHI to another chat | High | Low | The state script refuses a match before any call. The commands come from the scrubbed digest |
| A new gated paragraph prints a note outside Conductor | Med | Low | The 4.2.0 silence wording, and the new contract test that pins it |
| The launched chat runs an older plugin than this branch | Low | High | The launch commands exist at 4.2.x. Nothing in the launched chat needs 4.3.0 |

### Assumptions

This table lists the assumptions that the design depends on. They usually come from gaps in
the research. This table is the record, because there is no external tracker.

| ID | Assumption | Validated? |
| -- | ---------- | ---------- |
| A1 | `CreateWorkspace` with `baseBranch` set to an existing branch starts the new worktree from that branch. If wrong, an item with a branch but no workspace starts from the default branch, and the report must say so | Validated 2026-12-16 (research.md, Follow-up Research, A1 and A2: a `baseBranch` workspace started at the branch's tip, 27b0bb0, on a new branch) |
| A2 | `CreateSession` in an existing workspace starts the chat in that workspace's worktree, on its branch. If wrong, R2 cannot work, and every item needs a new workspace | Validated 2026-12-16 (research.md, Follow-up Research, A1 and A2: a second chat printed the first chat's branch, path and HEAD) |
| A3 | The harness starts a turn in an idle Conductor session when a background task completes. If wrong, the watch never wakes, and S3 needs option A | Validated 2026-12-16 (research.md, Follow-up Research, Q2) |
| A4 | A launched chat that has replied and waits for the user reads as `idle` or `waiting_for_user`. If wrong, the board cannot show `your-turn` | Validated 2026-12-16 (the Q1 probe chat was `idle` after its reply) |

## Rejected Alternatives

### Option: Watch inside the digest's turn (Decision 1, option A)

- **Approach**: after the launch, loop on `WaitForSessions` in the same turn for up to 30
  minutes, and republish on each settle.
- **Rejected because**: the user chose option B. A forge outruns a 30-minute limit, and the
  digest chat is busy for that time.
- **Trade-offs**: it gives a faster board for the first 30 minutes and needs no timer. It
  loses every change after the limit.

### Option: `ScheduleWakeup`

- **Approach**: schedule a wake prompt that refreshes the board.
- **Rejected because**: it works only under `/loop`, and any user message cancels it
  (`touch-grass/SKILL.md:31`).
- **Trade-offs**: it has no background process. It is fragile in a chat that the user also
  types in.

### Option: Each launched chat messages the digest when it finishes

- **Approach**: `SendSessionMessage` from the launched chat to the digest's chat.
- **Rejected because**: it puts bookkeeping turns into the chats that the user works in.
- **Trade-offs**: it gives the fastest board, with no timer. It changes the user's own chats.

### Option: A `Monitor` script

- **Approach**: a monitor script emits a line when something changes.
- **Rejected because**: a shell script cannot read a chat's state, and a monitor expires after
  30 minutes.
- **Trade-offs**: it could see file changes in the launched worktrees, but not a chat that
  waits for the user.

### Option: Always a new workspace (Decision 2, option R1)

- **Approach**: every picked item gets a new workspace from the default branch.
- **Rejected because**: the user chose R2. A new workspace starts without the code of an
  item's existing branch.
- **Trade-offs**: it is one path and matched S1 as first written.

### Option: State and launch columns in the digest file

- **Approach**: add Status and Workspace columns to `digest-template.md`'s Today table.
- **Rejected because**: the printed Today table would change outside Conductor, which S4
  forbids.
- **Trade-offs**: it keeps one file instead of two.

### Option: The state rule in skill prose

- **Approach**: the skill text describes the state rule, and the model applies it.
- **Rejected because**: the same facts could give different states on different runs, and no
  test could check it.
- **Trade-offs**: it needs no new script.

## Pending Decisions

This table lists the design decisions that need stakeholder input before execution starts.
This table is the record, because there is no external tracker.

| ID | Decision Needed | Blocks | State |
| -- | --------------- | ------ | ----- |
| — | none | — | — |

## References

- Research: [research.md](research.md)
- Related designs: [../2026-12-09-artifact-plan-views/design.md](../2026-12-09-artifact-plan-views/design.md)
- External docs: Conductor's artifact guide,
  `/Applications/Conductor.app/Contents/Resources/artifact-templates/artifacts-skill/skills/artifacts/SKILL.md`
