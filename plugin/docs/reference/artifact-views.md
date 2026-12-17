# Artifact views — the shipped rule

**Read this when a step directs you to.** It is the plugin's single authority on artifact
views: when a stage renders one, how it publishes the page, and what each view's data holds.
Skills link here rather than restating it.

An artifact view is an HTML page that a host shows inline in the chat. A stage builds the page
from data it already has, and the page adds to the stage's text output.

## When to render

A stage renders a view only when `mcp__conductor__PublishArtifact` is in the session's tool
list. This test is the presence check.

- A deferred tool counts as present. Load its schema with ToolSearch
  (`select:mcp__conductor__PublishArtifact`) before the first call.
- When the tool is absent, skip the view. Print nothing about it.
- The skill's own step makes the presence check before it directs the read of this doc. So a
  session without the tool never reads this doc, and pays no extra tokens.

## What a view never does

- A view never replaces or changes the stage's text output. The stage prints its text output as
  it would without the view.
- A view adds exactly one embed line, after the stage's completion line. A stage that publishes
  more than once in a session (the digest board) adds one embed line for each publish.
- A stage never reads `.context/artifacts/` back to decide anything. The markdown documents stay
  the source of truth.
- An artifact can show status that the stage read from its sources. The plan documents and the
  digest's state file record status. An artifact never gates a step or approves a change.

## The gap line

When the tool is present but a step fails, print one line and continue:

```text
View not published: <reason>
```

These failures print the gap line:

- `python3` is not found.
- A script exits non-zero.
- `PublishArtifact` returns an error or `forbidden`.

The stage's normal text output does not change. Do not retry.

## Page directories

A page lives at `.context/artifacts/<name>/index.html`. The page directory name `<name>` is
`wb-<view>-<slug>`.

Make the slug from its source text in three steps:

1. Lowercase the text.
2. Replace each run of characters outside `a-z0-9` with one `-`.
3. Trim `-` from both ends.

Then cut the whole `<name>` to 64 characters, and trim a trailing `-`. The `directory` argument
of `PublishArtifact` has a 64-character limit.

The dashboard takes its slug from the plan directory name. Each other view states its slug
source in its own section under [Views](#views).

A second publish of the same directory saves a new version of the same artifact. A publish of
an unchanged page returns its latest version and adds none.

Never write `data.json`, `theme.css` or `tokens.css` into a page directory. `PublishArtifact`
reads those files into the page.

## The scripts

Two scripts do the work. They ship in `plugin/scripts/`. This is their contract:

```text
plan-view.py <plan-dir>
  exit 0  dashboard JSON on stdout
  exit 2  one stderr line: the directory or its tasks.md is missing

artifact-render.py <view> <json-file|-> --slug <text> [--root <dir>]
  exit 0  prints the page directory name (PublishArtifact's `directory` argument)
  exit 1  input refused (schema, size or PHI); one stderr line names the reason and field path, never the value
  exit 2  cannot run (unknown view, missing template, unreadable input)

artifact-render.py mockup <mockup.html> --slug <text> [--root <dir>]
  exit 0  prints the page directory name
  exit 1  the page is over 8 MB
  exit 2  cannot run (usage, empty slug, the mockup unreadable, the banner fragment missing or without its marker)
```

Both scripts need `python3`, version 3.9 or later.

The skill that sends you here gives the scripts directory as an absolute path. In the blocks
below, `<scripts>` stands for that path. Do not write `${CLAUDE_PLUGIN_ROOT}` in a command. The
harness fills it in only in a skill body, and the Bash tool does not set it.

## Publish and embed

1. Build the view's JSON.
2. Run `artifact-render.py` on the JSON. It prints the page directory name.
3. Call `PublishArtifact` with `directory` set to the printed name.
4. Put the returned `embed` tag on its own line, after the stage's completion line.

For the dashboard, steps 1 and 2 are one pipeline:

```bash
"<scripts>/plan-view.py" "docs/plans/<plan-dir>" \
  | "<scripts>/artifact-render.py" dashboard - --slug "<plan-dir>"
```

The Bash tool runs this block in zsh. The pipeline's exit status is the renderer's. The renderer
fails on empty input, so a failed parser still gives a non-zero exit.

For a stage view, pass the JSON in a quoted here-document. The quoted delimiter stops the shell
from expanding anything in the JSON.

```bash
cat <<'WB_VIEW_JSON' | "<scripts>/artifact-render.py" "<view>" - --slug "<slug>"
<the view's JSON>
WB_VIEW_JSON
```

Shell rules for a fenced `bash` block in a shipped doc:

- Do not use `PIPESTATUS`. zsh does not have it.
- Quote every expansion.
- Never write a bare positional parameter or the arguments variable inside a fence.
  `plugin/scripts/check-guards` flags both.

## Surfaces

The surface table is the one place where publishing differs by host. A surface is a host that
can show a page.

| Surface | Presence check | Publish | Embed | Where the page lives |
| ------- | -------------- | ------- | ----- | -------------------- |
| Conductor | `mcp__conductor__PublishArtifact` is in the tool list | Call `mcp__conductor__PublishArtifact` | Put the returned `embed` tag on its own line | Under `.context/artifacts/`, local to the workspace |

A later version adds a row for the Claude Code built-in `Artifact` tool. The templates are
already portable to it. They use inline JSON, vanilla JS, no `esm.sh`, no `conductor` library,
and CSS variables with fallback values.

## Template contract

Every template under `plugin/scripts/artifact-templates/` follows these rules:

- It uses vanilla HTML, CSS and JS.
- It reads its data from `<script type="application/json" id="wb-data">`. The renderer replaces
  the marker `/*WB-DATA*/` with the JSON, and writes every `</` as `<\/`.
- It inserts each value with `textContent`, never with `innerHTML`.
- Each `var(--…)` has a fallback value.
- It loads no external URL. It does not use `esm.sh`.
- It does not import `conductor`, and it does not use `artifact.data`.
- It does not use `var(--warning`. Warning text and borders use the template's own
  `--wb-amber: light-dark(#b45309, #fbbf24)`, declared on `:root`.

Conductor supplies theme variables, for example `--border`, `--success` and `--destructive`.
Conductor's `--warning` is a background color, `#faf7f5` in light mode and `#413030` in dark
mode. As text or as a border it is almost invisible in both modes. `test-artifact-render` fails
on any template that reads it.

The chat shows a page as a static 16:9 preview at the width of the reply. The preview does not
scroll and does not take clicks. A click opens the page full screen, where it scrolls and
responds. So every template follows two more rules:

- The first 16:9 screen holds the summary: the title, the counts or status, and the start of
  the main list.
- Detail goes below the first screen, or in a collapsed section that opens in full screen.

## Views

Each view has its own section. The section states where the view renders, its slug source, its
surface rule and its JSON schema. Later versions add a section for each new view.

### dashboard

**Where**: `/wb:help`, after its report, in Cases B and C only.

**Slug**: the plan directory name.

**Surface rule**: Conductor in this version. A later version may use the built-in surface.
Even then, the page is never uploaded without the user's yes.

**Schema**, as `plan-view.py` prints it:

| Field | Type | Content |
| ----- | ---- | ------- |
| `plan` | string | The plan directory name. |
| `docs` | object | `research`, `design` and `tasks`. Each is the document's frontmatter `status` string, or null. |
| `current_phase` | string or null | The `current_phase:` value from lines 1–30 of `tasks.md`, read as the hook reads it. |
| `phases[]` | array | Each phase has `heading` and `tasks[]`. |
| `phases[].tasks[]` | array | Each task has `id`, `done` (bool), `text` and `completed`. |
| `counts` | object | `done` and `open`. |
| `intent` | object | `goal` (string or null) and `statements[]`. |
| `intent.statements[]` | array | Each statement has `id`, `text`, `verdict` and `verdict_date`. |
| `journal[]` | array | The six newest real journal headings. Each has `time`, `label` and `state`. |

Field rules:

- A task's `text` joins all of its continuation lines.
- A task's `completed` is the timestamp string from its completion stamp, or null.
- `counts` uses the hook's two task-line patterns (`plugin/hooks/wb-prime.sh:171-172`).
- A statement's `verdict` is `PASS`, `FAIL`, `DEFERRED` or null. Its `verdict_date` is a string
  or null.
- A journal entry's `state` is `open`, `closed` or null.

Phase grouping:

- A task belongs to the nearest `## Phase N:` or `## Planning Phase` heading above it.
- A task with no such heading above it goes into a phase with the heading `Ungrouped`.

### directions

**Where**: `/wb:explore-design`, at Step 7, after the completion message.

**Slug**: the plan directory name.

**Surface rule**: Conductor in this version. A later version may use the built-in surface.
Even then, the page is never uploaded without the user's yes.

**Schema**:

| Field | Type | Content |
| ----- | ---- | ------- |
| `topic` | string | The decision that the exploration is about. |
| `chosen` | string | The `name` of the chosen direction. |
| `directions[]` | array | Each direction has `name`, `shape`, `precedent`, `buys`, `costs` and `fails_if`. |

Field rules:

- Every field is required. No field is null.
- Each field of a direction is a string.
- The stage supplies two to four directions. The schema does not check the count.
- `chosen` matches the `name` of one direction.

**Built from**: the exploration document's Directions Considered
(`plugin/skills/explore-design/templates/exploration-document.md:60-72`) and its Decision Record.

### validation

**Where**: `/wb:validate-execution`, at the end of Step 6, after the verdicts are written back.

**Slug**: the plan directory name.

**Surface rule**: Conductor in this version. A later version may use the built-in surface.
Even then, the page is never uploaded without the user's yes.

**Schema**:

| Field | Type | Content |
| ----- | ---- | ------- |
| `plan` | string | The plan directory name. |
| `status` | string | `PASSED`, `PASSED WITH ISSUES` or `FAILED`. |
| `intent_verdicts[]` | array | Each verdict has `id`, `statement`, `verdict` and `evidence`. |
| `issues[]` | array | Each issue has `severity` and `summary`. |

Field rules:

- Every field is required. No field is null.
- A verdict's `verdict` is `PASS`, `FAIL` or `DEFERRED`.
- An issue's `severity` is `critical`, `non-critical` or `risk`.
- Both lists can be empty. A plan without an Intent section has no verdicts.

**Built from**: the validation report (`plugin/skills/validate-execution/templates.md:15-177`).
The stage uses its Overall Status, its Intent Verdicts table, and its Issues and Risks lists.

### findings

**Where**: `/wb:adversarial-review`, at Step 7, after the restatement and "Checked and clear".
Verify-only mode publishes nothing.

**Slug**: the review target: a pull request number, a branch or a path.

**Surface rule**: Conductor in this version. A later version may use the built-in surface.
Even then, the page is never uploaded without the user's yes.

**Schema**:

| Field | Type | Content |
| ----- | ---- | ------- |
| `target` | string | The review target. |
| `findings[]` | array | Each finding has `verdict`, `file`, `line`, `summary`, `failure_scenario` and `category`. |
| `clear[]` | array | Each item is one "Checked and clear" line, as a string. |

Field rules:

- Every field is required. No field is null.
- A finding's `verdict` is `CONFIRMED` or `PLAUSIBLE`.
- A finding's `line` is an integer or a string. The page only displays it.
- A boolean, a float, a list or null in `line` is refused.
- `findings[]` can be empty. A clean review emits `ReportFindings` with an empty array.

**Built from**: the `ReportFindings` call (`plugin/skills/adversarial-review/templates.md:70-85`)
and the "Checked and clear" lines.

### mockup

**Where**: `/wb:create-mockup`, at Step 7, after the Playwright screenshot is shown and before
the wait for feedback. `/wb:mockup-iteration`, after a new version's screenshot (On Version
Request, item 9) and in "show mockup" (item 4).

**Slug**: the plan directory name, so each new version publishes a new version of one artifact.

**Surface rule**: Conductor in this version. The built-in surface allows the Tailwind CDN, so a
later version can show these mockups in full. Even then, the page is never uploaded without the
user's yes.

**Input**: the version's own `mockup.html`, not JSON. Run the command from the project root.
`--root` defaults to the current directory, and local paths must stay inside it.

```bash
"<scripts>/artifact-render.py" mockup "<plan-dir-path>/mockups/v<NNN>/mockup.html" --slug "<plan-dir>"
```

**What the render changes**:

- A local stylesheet becomes an inline `<style>`.
- A local image becomes a `data:` URL.
- An external script or link is removed. The kept hosts are `esm.sh`, `fonts.googleapis.com`
  and `fonts.gstatic.com`.
- A local script is removed. So is a local file that is missing or outside the project root.
- Each removed reference is named in the banner.

**The banner**: a strip fixed to the bottom of the page. It lists each removed reference. A
mockup with nothing removed gets no banner.

**Fidelity**: the Playwright screenshot stays the fidelity record. The view does not replace
Step 7 of `create-mockup`. A Tailwind mockup shows without Tailwind in Conductor (design A4,
still pending a person's look at the probe).

### digest

**Where**: `/wb:daily-digest`, Phase 5 item 5, after the presentation. Each later publish of
the same day's board (the launch, refresh and watch steps) uses the same slug and state file.

**Slug**: the digest's date, `YYYY-MM-DD`.

**Surface rule**: local only. The board publishes to Conductor, whose pages stay in the
workspace's `.context/artifacts/`. It never goes to a surface that uploads the page, in this
version or a later one. The digest's PHI rule covers every file it writes, and an uploaded page
cannot be recalled.

**Schema**:

| Field | Type | Content |
| ----- | ---- | ------- |
| `date` | string | The digest's date. |
| `updated` | string | The local time of the publish, with its time zone. |
| `pulse` | string | The one-line pulse. |
| `first_move` | string | The single highest-leverage action. |
| `today[]` | array | Each row has `rank` (integer), `item`, `complexity`, `model`, `effort`, `fan_out` and `bucket` (strings). Each row also has `state`, one of `not-started`, `running`, `your-turn`, `done` or `failed`. It also has `where`, the name of the workspace that holds the item's chat, as a string or null. |
| `progress[]` | array | Each item is one line, as a string. |
| `needs_review[]` | array | Each item is one line, as a string. |
| `blocked[]` | array | Each item is one line, as a string. |
| `waves[]` | array | Each item is one Day plan wave, as a string. |

The schema is strict for this view. An unexpected key is refused, and the error line does not
name the key.

**Built from**: the digest content after the PHI scrub. It is the same content as
`.context/daily-digest/<YYYY-MM-DD>.md` (`plugin/skills/daily-digest/digest-template.md`): the
pulse, the first move, the Today table rows, Needs review, Progress, Blocked and the Day plan
waves. Each link becomes its text, for example `TB-2421` or `#45`, because a Conductor page
cannot open links.

The board comes from `digest-state.py board`, which reads the day's state file,
`.context/daily-digest/<YYYY-MM-DD>.state.json`. The state file holds the board without
`updated`, `state` and `where`, and one item for each Today row: its command, model, effort,
refs, launch, state and workspace. `digest-state.py` scans every string it writes there for
PHI, and every session that publishes the board writes it.

**Build steps**:

1. Run `init` with the init input, `{date, board, items}`, in a quoted here-document. Phase 5
   item 5 says how to build it. Over an existing state file, an item with the same `command`
   keeps its launch, state and workspace.

   ```bash
   cat <<'WB_INIT_JSON' | "<scripts>/digest-state.py" init ".context/daily-digest/<YYYY-MM-DD>.state.json"
   <the init input>
   WB_INIT_JSON
   ```

2. Run `board` with the facts, and pipe its output into the renderer only when it exits 0. Take
   `now` from `date +"%H:%M %Z"`. Set `workspaces` and `self_session` to `null`. Fill `items`
   from what the collectors already returned, keyed by rank: `pr` as `{"merged": true}` for a
   merged PR, `jira` as `{"status": "<status>"}`, and `plan` as `{"open": <n>, "done": <n>}`.
   A source the item does not have is `null`. A source whose read failed is
   `{"error": "<tool> failed"}`.

   ```bash
   board_json=$(cat <<'WB_FACTS_JSON' | "<scripts>/digest-state.py" board ".context/daily-digest/<YYYY-MM-DD>.state.json"
   <the facts>
   WB_FACTS_JSON
   ) && printf '%s\n' "$board_json" | "<scripts>/artifact-render.py" digest - --slug "<YYYY-MM-DD>"
   ```

3. Call `PublishArtifact` with the printed directory name, and print the embed line.

The `&&` stops the renderer when `board` fails, so the block's exit status is the first failure.
A non-zero exit from either block stops the build. Exit handling, for both blocks:

- Exit 1 from `digest-state.py` or the renderer is a PHI refusal. Scrub the digest file first,
  then print `View not published: <the stderr line>`.
- Any other non-zero exit prints `View not published: <the stderr line>`.
- On exit 0, print each `digest-state:` stderr line, a failed read, as a gap line.

**The refusal**: for this view only, the renderer tests every string value, every key and the
slug. It tests them against the patterns in the first `text` block of
`plugin/skills/daily-digest/sources.md`, after NFKC normalization.

- A match exits 1 with `PHI pattern in <field path>`, or `PHI pattern in --slug`. The line
  never holds the value.
- The stage prints `View not published: PHI pattern in <field path>`.
- A refusal means the digest file holds the same identifier. Scrub the file first.
- Fewer than two patterns exits 2. The renderer never publishes a board it could not scan.
