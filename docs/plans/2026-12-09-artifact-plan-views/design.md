---
project: artifact-plan-views
ticket: null
created: 2026-12-09
created_timestamp: 2026-12-09T23:05:13Z
status: approved
last_updated: 2026-12-16
designer: scraig
git_commit: b1216d62ebe3698f38bbe153b5f8354bccaa0b8f
git_branch: wb-4.2.0/artifact_plan_views
repository: thescubageek/workbench
tags: [design, architecture, artifact-plan-views]
depends_on: research.md
design_approach: "Fixed templates fed by a plan parser and stage-built JSON (Option C)"
---

# Design: artifact-plan-views

**Created**: 2026-12-09 23:05 UTC
**Designer**: scraig
**Ticket**: N/A

<!-- The status is only in the frontmatter `status:` field. Do not repeat it here.
     /wb:create-tasks and forge read that field, and it changes. A second copy is out of
     date as soon as the design is approved. `created` and `ticket` are repeated above,
     because they do not change after creation. -->

## Problem Statement

wb shows plan state and stage output only as text. The SessionStart hook prints a position
block, and `/wb:help` prints a six-line report (`plugin/skills/help/SKILL.md:49-56`). To see the
phases, task progress, Intent verdicts and journal state together, a reader opens three or four
documents. The same is true of a validation report, a review's findings, the directions of
`explore-design`, a mockup, and the day plan of `daily-digest`. This is the gap that the Goal
names: no visual page of plan state or stage output.

The gap can close now. Conductor sessions have `mcp__conductor__PublishArtifact` (research
section 10). A prototype published a plan dashboard with no warnings, and the same page drew
correctly in plain Chrome (research section 12). If wb does nothing, each user rebuilds plan
state from text, and each stage that wants a page later invents its own.

This version publishes to Conductor only. The user decided this on 2026-12-15, for the whole
plan. The design keeps the Claude Code built-in surface as a small follow-up: portable templates,
one surface table, and a surface rule on each view.

### Success Metrics

Each metric refines one Intent statement from README.md. Rules: plugin
docs/reference/plan-intent.md.

- The done and open counts from `plan-view.py` equal the hook's counts (`plugin/hooks/wb-prime.sh:171-172`) on every plan under `docs/plans/` and on every test fixture. (refines: S1)
- `plan-view.py` returns the full text of a task line that continues on a six-space-indented line (`plugin/skills/create-tasks/templates/tasks-md-template.md:161-162`). A fixture tests it. (refines: S1)
- In a Conductor session, `/wb:help` on an active plan publishes one dashboard. It shows the phases with their tasks, the three document statuses, the Intent statements with verdicts, and the newest journal headings. A manual check in Conductor confirms it. (refines: S1)
- Each changed skill renders a view only when `mcp__conductor__PublishArtifact` is in the session's tool list. Otherwise it skips the view and prints nothing about it. (refines: S3)
- A headless `claude -p` run of `/wb:help` on a fixture plan creates no `.context/artifacts/` directory, and its report has the same six lines as today. (refines: S3)
- `plugin/scripts/check` passes with the new contract tests included. (refines: S3)
- `explore-design` publishes its two to four directions side by side. Each shows Shape, Buys, Costs and Fails if, and the chosen direction is marked. (refines: S4)
- `create-mockup` and `mockup-iteration` publish the version's `mockup.html`, with local CSS and images inlined. A banner on the page names each external resource that the render removed. (refines: S4)
- `validate-execution` publishes a report view with the overall status, the Intent Verdicts table and the issues by severity. (refines: S4)
- `adversarial-review` publishes a findings view. Each finding shows its verdict, `file:line`, summary and failure scenario. (refines: S4)
- Each S4 view publishes from fixture data with zero `warnings`, and a manual check in Conductor confirms each one. (refines: S4)
- `daily-digest` publishes a board with the four buckets, the ranked Today list with each item's model and effort tier, and the waves. A manual check in Conductor confirms it. (refines: S5)
- The board is built from the PHI-free digest content. `artifact-render.py` refuses board data that matches a pattern from the first `text` block of `plugin/skills/daily-digest/sources.md` (line 301). (refines: S5)

**Deferred**: S2 — this version publishes to Conductor only (the user's decision, 2026-12-15).
Revisit when an account that is used for wb work can publish Claude Code built-in artifacts. The
surface table and the portable templates keep that follow-up to one table row and one presence
check.

## Design Approach

Option C: fixed templates, fed from two data sources.

- Each view has one shipped HTML template. A template is vanilla HTML, CSS and JavaScript. It
  reads its data from an inline `<script type="application/json">` block and uses Conductor theme
  variables with fallback values.
- The plan dashboard gets its data from a parser script, `plan-view.py`, that reads the plan
  documents. The script computes the counts, so the S1 count match is exact.
- Every other view gets its data from the stage. The stage builds a JSON object from output it
  already holds in context. A render script, `artifact-render.py`, checks the object against the
  view's schema and then fills the template.
- The mockup view is the exception. The render script takes the stage's own `mockup.html`,
  inlines local CSS and images, and removes resources that the sandbox blocks.
- One reference doc, `plugin/docs/reference/artifact-views.md`, holds the shared rules. It says
  when to render, where pages go, how to name them, how to publish, and which surface each view
  may use.

### Why This Approach

- The dashboard is the only view whose numbers must match another source. A parser gives exact
  counts. The prototype parser matched the hook on 64 task lines (research section 12).
- The other stages already hold their output in context. One JSON object costs the stage one
  step. A parser for each document format would repeat prose rules that `help` and
  `validate-project` already apply (research section 1).
- Some outputs have no stable file to parse. No skill names a path for the validation report
  (research section 5), and review findings exist only as a `ReportFindings` call (research
  section 6).
- Fixed templates keep the look the same from run to run, and a schema check catches JSON that
  does not fit the template. A page that the model writes freehand allows neither.
- The approach follows existing patterns. It uses a script with a contract test
  (`plugin/scripts/count`, `plugin/scripts/test-count`), one reference doc for a shared rule
  (`plugin/docs/reference/README.md:8-24`), and best-effort optional output
  (`plugin/skills/daily-digest/sources.md:4-5`).
- Portability is a property of the template, not a later port. The built-in extension then adds
  a publish path and keeps every template.

## Technical Decisions

### Architecture

- **Render only when the Conductor publish tool is present.**
  - The skill checks whether `mcp__conductor__PublishArtifact` is in the session's tool list. A
    deferred tool counts as present. The skill loads its schema with ToolSearch
    (`select:mcp__conductor__PublishArtifact`) before the first call.
  - When the tool is absent, the skill skips the view and prints nothing about it. It does not
    read `artifact-views.md` either, so a headless session pays no extra tokens.
  - When the tool is present but a step fails, the skill prints one gap line, for example
    `View not published: python3 not found`. The text output does not change.
  - Rationale: S3 requires unchanged behavior without an artifact tool. The presence check needs
    no probe call.
  - Trade-off: a Conductor user whose render fails sees a gap line, not a page.
  - Pattern reference: `plugin/skills/daily-digest/sources.md:4-5`,
    `plugin/skills/adversarial-review/SKILL.md:313-315`
- **The view adds to the text output and never replaces it.**
  - The stage prints its text output exactly as today, then one embed line after its completion
    line.
  - A stage never reads `.context/artifacts/` to make a decision. The markdown documents stay the
    source of truth, as the first Non-goal requires.
  - Rationale: the text output is what headless sessions, evals and later stages read.
  - Trade-off: a Conductor user sees some content twice, once as text and once as a page.
  - Pattern reference: `plugin/skills/adversarial-review/templates.md:95-98` restates findings as
    text, because some hosts do not render tool output.
- **Two scripts, in Python 3 with the standard library only, each with a `.py` extension.**
  - `plugin/scripts/plan-view.py` reads a plan directory and prints the dashboard JSON.
  - `plugin/scripts/artifact-render.py` takes a view name and a JSON file, or a mockup path. It
    checks the schema, fills the template, and writes
    `.context/artifacts/<dir>/index.html`.
  - Skills call them with the braced form, for example
    `"${CLAUDE_PLUGIN_ROOT}/scripts/plan-view.py"` (`.claude/wb/knowledge.md:505-509`).
  - Rationale: task, Intent and journal parsing needs more structure than `grep` and `sed` hold
    well. Python 3 is already an optional dependency (`plugin/scripts/wbte-dictionary:44`).
  - Rationale for `.py`: `check-guards` scans an extensionless file under `scripts/` as shell
    (`plugin/scripts/check-guards:453`). `plugin/scripts/lib_mutate.py` is the precedent.
  - Trade-off: Python 3 becomes an optional runtime dependency of seven skills. Without it, the
    skill prints the gap line and skips the view.
  - Pattern reference: `plugin/scripts/count`, `plugin/scripts/test-count`
- **Templates live in `plugin/scripts/artifact-templates/<view>.html`.**
  - Rationale: the render script owns the templates. They are not skill output templates, so the
    WBTE link-line rule for skill templates (`evals/link_check.py:30`) does not apply.
  - Trade-off: a view change can touch a template and a skill, in two directories.
- **One reference doc: `plugin/docs/reference/artifact-views.md`.**
  - It states the presence check, the skip rule, the gap line, the directory names, the publish
    and embed steps, the surface table, each view's surface rule, and each view's schema.
  - Each changed skill reads it with a directed read, only after the presence check passes.
  - `help`'s Shipped reference docs table gets a row for it
    (`plugin/skills/help/SKILL.md:311-324`).
  - Rationale: seven skills need the same rules, which meets the admission rule for reference
    docs (`plugin/docs/reference/README.md:8-24`).
  - Trade-off: a skill in Conductor reads one more file before it renders.
- **The surface table is the one publishing seam.**
  - This version has one row: Conductor, which publishes with `mcp__conductor__PublishArtifact`
    and embeds the returned `embed` tag.
  - Rationale: the built-in extension adds a row and a presence check for the `Artifact` tool.
    It changes no template and no skill step.
  - Trade-off: until the second row arrives, the table looks larger than one surface needs.
- **Each view has a surface rule.**
  - The digest board is local-only. It publishes to Conductor and never to a surface that
    uploads the page.
  - The other five views may use the built-in surface in a later version. The second Non-goal
    still holds there: no upload without the user's yes.
  - Rationale: the digest's PHI rule covers every file it writes
    (`plugin/skills/daily-digest/SKILL.md:259`), and an uploaded page cannot be recalled.
  - Trade-off: a project with no PHI rule also gets a local-only board in this version.
- **Page directories are `.context/artifacts/wb-<view>-<slug>/`.**
  - The slug is lowercase with hyphens. It is the plan directory name, or the review target for
    `adversarial-review`, or the date for `daily-digest`. The whole directory name is at most 64
    characters, because `PublishArtifact` limits its `directory` argument to 64 (corrected
    2026-12-15, from the tool schema).
  - A second publish of the same directory makes a new version of the same artifact (Conductor
    `SKILL.md:22`). A publish of an unchanged page returns the latest version and adds none.
  - Rationale: one artifact per view per plan keeps its history in `versions/` and keeps the
    chat free of unrelated pages.
  - Trade-off: two sessions in one workspace that publish the same view replace each other's
    latest version. The earlier versions stay in `versions/`.
- **The mockup view publishes the stage's own `mockup.html`.**
  - The render script inlines local stylesheets as `<style>` and local images as `data:` URLs.
  - It removes each external script or stylesheet that the sandbox blocks, for example the
    Tailwind CDN script. It adds a banner at the top of the page that names each removed one.
  - The Playwright screenshot stays the fidelity check. The view does not replace Step 7 of
    `create-mockup`.
  - Rationale: the mockup template loads `https://cdn.tailwindcss.com`
    (`plugin/skills/create-mockup/templates/mockup-html.md:15-33`), and Conductor loads
    libraries only from `esm.sh` (Conductor `SKILL.md:29`). A page with a silent removal would
    look like the design and not be the design.
  - Trade-off: a Tailwind mockup shows without Tailwind in Conductor. The built-in surface
    allows the Tailwind CDN, so the later extension can show these mockups in full.
- **Output discipline names the embed line.**
  - The discipline lines of `explore-design` (`SKILL.md:24`), `create-mockup` (`SKILL.md:25`)
    and `validate-execution` (`SKILL.md:43`) allow the embed line after the completion line.
  - `adversarial-review`'s line says to emit the reconnaissance summary, the findings, "and
    nothing else" (`plugin/skills/adversarial-review/SKILL.md:24`). It must name the embed line,
    or the view breaks the rule.
- **`allowed-tools` names the publish tool as documentation.**
  - Each changed skill that has an `allowed-tools` line adds `mcp__conductor__PublishArtifact`.
    `daily-digest` has no such line (`plugin/skills/daily-digest/SKILL.md:1-5`) and gets none.
  - Rationale: `allowed-tools` records intent and grants nothing
    (`docs/claude-code-skills-guide.md:97`). `mockup-iteration` already names MCP tools that may
    be absent (`plugin/skills/mockup-iteration/SKILL.md:5`).
  - Trade-off: the line names a tool that most sessions do not have.

### Resolved Decisions

- **Q1 (can a wb account publish a Claude Code built-in artifact): this version does not use the
  built-in surface, and S2 is deferred.**
  - Rationale: the docs say the built-in surface is unavailable for an organization with HIPAA
    turned on, and this session has no `Artifact` tool (research section 11). The user chose
    Conductor first, for the whole plan, on 2026-12-15.
  - Trade-off: this version cannot check S2. The surface table, the portable templates and the
    per-view surface rules keep the follow-up small.
- **Q2 (may the digest board use the built-in surface): no. The board is local-only.**
  - Rationale: the digest's PHI rule covers every file it writes
    (`plugin/skills/daily-digest/SKILL.md:259`). An uploaded page leaves the machine.
  - Trade-off: a project whose sources carry no regulated personal data also keeps a local
    board. A later version may relax this for such a project, with the user's yes.
- **The Intent keeps five statements.** `validate-project` warns when a plan has more than four.
  The user accepted that warning on 2026-12-15.

### Data Model

- **Dashboard JSON**, from `plan-view.py`:
  - `plan`: the plan directory name.
  - `docs`: `research`, `design` and `tasks`, each with its frontmatter `status`.
  - `current_phase`: the frontmatter value, read the way the hook reads it.
  - `phases`: each with its heading and its tasks. A task has `id`, `done`, `text` and
    `completed`. `text` joins every line of a task that continues on indented lines.
  - `counts`: `done` and `open`, computed with the hook's two task-line patterns.
  - `intent`: the `goal`, and each statement with `id`, `text`, `verdict` (`PASS`, `FAIL`,
    `DEFERRED` or null) and the verdict date.
  - `journal`: the six newest headings, each with time, label and state (`open` or `closed`).
- **Phase grouping**: a task belongs to the nearest `## Phase N:` or `## Planning Phase` heading
  above it. A task line with no such heading above it goes into an `Ungrouped` phase, so no task
  is lost from the counts.
- **Stage JSON**, built by the stage, one schema per view. `artifact-views.md` states each
  schema, and `artifact-render.py` checks required fields, types and enum values.
  - Directions: `topic`, `chosen`, and `directions[]` with `name`, `shape`, `precedent`, `buys`,
    `costs` and `fails_if`.
  - Validation report: `plan`, `status` (`PASSED`, `PASSED WITH ISSUES` or `FAILED`),
    `intent_verdicts[]`, and `issues[]` with `severity` and `summary`.
  - Review findings: `target`, `findings[]` with `verdict`, `file`, `line`, `summary`,
    `failure_scenario` and `category`, and `clear[]` for the "Checked and clear" lines.
  - Digest board: `date`, `pulse`, `first_move`, `today[]` with `rank`, `item`, `complexity`,
    `model`, `effort`, `fan_out` and `bucket`, the lists `progress`, `needs_review` and
    `blocked`, and `waves[]`.
- **Embedding**: the JSON goes into an inline `<script type="application/json">` block, with
  every `</` written as `<\/`. Templates insert values with `textContent`, never `innerHTML`.
  No view uses `data.json` or the `conductor` library.
- **Links**: a Conductor page cannot open links (Conductor `SKILL.md:32`). The board and the
  findings view show references as text, for example a PR number or a ticket key.
- **Data flow**: plan documents or in-context output → JSON → `artifact-render.py` →
  `index.html` → `PublishArtifact` → the embed tag in the reply.

### Integration Points

- `help`: after the six-line report, when an active plan exists, render and publish the
  dashboard. The no-plan case renders nothing.
- `explore-design`: at Step 7, after the completion message, publish the directions view.
- `create-mockup`: after Step 7's Playwright check, publish the version's mockup.
- `mockup-iteration`: after each new version's screenshot, and in "show mockup", publish the
  current version.
- `validate-execution`: after Step 6 writes the verdicts, publish the report view. The view then
  shows the verdicts as written.
- `adversarial-review`: after Step 7's `ReportFindings` call and the restatement, publish the
  findings view.
- `daily-digest`: after Phase 5 writes the digest file, publish the board from the same content.
- `artifact-render.py` reads the PHI patterns from the first `text` block of
  `plugin/skills/daily-digest/sources.md`, the same anchor that `test-phi-patterns` uses
  (`plugin/scripts/test-phi-patterns:19`). The patterns then have one source.
- `plugin/scripts/check` runs the new contract tests with the other `test-*` scripts
  (`plugin/scripts/check:56-73`).
- Version: a minor bump to 4.2.0 in `plugin/.claude-plugin/plugin.json:3`,
  `.claude-plugin/marketplace.json:12` and `CHANGELOG.md`. Python 3 stays optional, so the
  major-bump rule for new environment requirements (`CHANGELOG.md:5-12`) does not apply.
- No change to `plugin/hooks/wb-prime.sh` or to any "This stage needs from you" line. A view
  needs nothing from the user, so the four-place intake rule in `CLAUDE.md` does not apply.

## Scope Definition

### In Scope

- `plugin/docs/reference/artifact-views.md`, and its row in `help`'s Shipped reference docs
  table.
- `plan-view.py`, `artifact-render.py`, their contract tests, fixtures, and six templates:
  dashboard, directions, mockup banner, validation report, review findings and digest board.
- The view step in seven skills: `help`, `explore-design`, `create-mockup`, `mockup-iteration`,
  `validate-execution`, `adversarial-review` and `daily-digest`.
- Full text for task lines that continue on indented lines, in `plan-view.py`.
- The extension plan for the built-in surface: the surface table, portable templates, and a
  surface rule on each view.
- The 4.2.0 version bump and its CHANGELOG entry.

### Out of Scope

- The Claude Code built-in artifact surface (S2, deferred).
- Live pages, comments, `artifact.data()` and `data.json`.
- Per-item digest briefs, and work launched from the board. That is a separate future project.
- Replacing Playwright as the fidelity check for mockups.
- The maintainer eval report, `evals/report.py` (a Non-goal).
- Wrapped-line handling in the hook, `status-sync` or other readers. Their counts read only the
  first line of a task, so a wrapped line does not change a count.
- Views of remediation plans under `reviews/`.
- Any change to a stage's text output.

## Success Criteria

### Functional Requirements

- [ ] In Conductor, `/wb:help` on an active plan shows the dashboard embed after the text
  report.
- [ ] In Conductor, each of the five stages in S4 and S5 publishes its view.
- [ ] Without the publish tool, every changed skill prints exactly what it prints today.
- [ ] With the publish tool and a failed render, the skill prints one gap line and its normal
  text output.
- [ ] A second run of a stage on the same plan publishes a new version of the same artifact.

### Non-Functional Requirements

- [ ] Portability: each template passes a static check in its contract test. The check finds
  no `esm.sh`, no `conductor` import, no `artifact.data`, no external URL, and a fallback value
  in every `var(--…)`.
- [ ] Portability: each template renders in headless Chrome outside Conductor, checked by hand
  once per template.
- [ ] Dependencies: no new required tool. Without python3, the skill skips the view with a gap
  line.
- [ ] Size: the render script refuses a page over 8 MB with a gap line.
- [ ] Security: embedded JSON escapes `</`, and templates insert data with `textContent` only.
- [ ] Privacy: the digest board stays local, and the render refuses board data that matches a
  PHI pattern.
- [ ] Gates: `plugin/scripts/check` passes, including `evals/link_check.py` and
  `evals/token_check.py`. No new file quotes a WBTE rule phrase, because `link_check.py` treats
  a quoted rule as a second authority.

## Risk Analysis

### Technical Risks

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| The view step ships but nothing runs it, because CI and the eval harness have no Conductor tool | High | High | Contract tests render each view from fixture JSON. Validation records a manual Conductor check for each view |
| The stage builds JSON that does not fit the schema | Med | Med | `artifact-render.py` checks the schema. A failure prints one gap line, and the text output does not change |
| A Tailwind mockup loses its styles in Conductor | Med | High | The banner names each removed resource. The Playwright screenshot stays the fidelity record |
| A new file fails `check-guards` or `link_check.py` | Low | Med | Scripts use `.py`. Templates are `.html` outside skill `templates/` directories. No file quotes a WBTE rule phrase |
| PHI reaches the digest board | High | Low | The board uses the PHI-free digest content, publishes only to the local surface, and the render refuses a PHI-pattern match |
| The view step costs tokens in each Conductor run | Low | Med | The skill reads `artifact-views.md` only after the presence check passes. Stage JSON comes from output already in context |
| The built-in tool differs from its docs when the extension starts | Low | Med | Out of this version. The surface table isolates the change to one row |

### Assumptions

This table lists the assumptions that the design depends on. They usually come from gaps in
the research. This table is the record, because there is no external tracker.

| ID | Assumption | Validated? |
| -- | ---------- | ---------- |
| A1 | A skill whose `allowed-tools` names an absent MCP tool still loads and runs. `mockup-iteration` is the precedent (`plugin/skills/mockup-iteration/SKILL.md:5`). If wrong, the tool name stays out of `allowed-tools` | Validated 2026-12-15 |
| A2 | A headless `claude -p` session and the eval harness have no `mcp__conductor__*` tools. If wrong, the S3 headless probe must disable the tool explicitly | Pending |
| A3 | A second publish of the same directory makes a new version of the same artifact, from any session in the workspace. If wrong, directory names need a session or time part | Pending |
| A4 | The Tailwind CDN script cannot run in the Conductor sandbox. If wrong, the mockup view keeps the script and the banner is not needed | Validated 2026-12-15. The user viewed the probe page (artifact `dedb4738`) in Conductor, and the Tailwind class did not apply. `PublishArtifact` returned `warnings: []`, so the warnings list does not show it |
| A5 | The model builds schema-valid JSON for each view in most runs. If wrong, more stage views move to parser scripts, as the dashboard did | Pending |
| A6 | A skill can tell from its session's tool list, deferred tools included, whether `mcp__conductor__PublishArtifact` is present, without a call. If wrong, the presence check needs a probe call | Pending |

- **IDs are local and stable.** Number them `A1`, `A2`, and so on, in the order you raise them.
  Never renumber them.
- **Validation is an edit, not a new record.** `/wb:resolve-questions` changes the cell to
  `Validated YYYY-MM-DD`. If the answer refutes the assumption, it writes `Invalid — [note]`,
  and the note says what must change. Never delete a row.

## Rejected Alternatives

### Option A: parse every document with scripts

- **Approach**: a parser script for each output, from plan documents and stage files.
- **Rejected because**: some outputs have no file with a stable path or shape. The validation
  report has no named path, and review findings exist only as a tool call (research sections 5
  and 6). Parsers would also repeat prose rules that `help` and `validate-project` apply.
- **Trade-offs**: exact data for every view, against a parser to keep in step with each
  template.

### Option B: the model writes each page

- **Approach**: the stage writes the whole HTML page from its context each time.
- **Rejected because**: the S1 counts would not be exact, the look would change between runs,
  and no check could catch a wrong page.
- **Trade-offs**: no scripts and no templates to maintain, against more output tokens and no
  test.

### Option: `data.json` read with `artifact.data()`

- **Approach**: write the data beside the page and read it with the `conductor` library.
- **Rejected because**: the library exists only in Conductor (Conductor `SKILL.md:60-74`), so
  every template would need a rewrite for the built-in surface.
- **Trade-offs**: cleaner page files, against the extension plan.

### Option: libraries from `esm.sh`

- **Approach**: use a chart or table library for the views.
- **Rejected because**: the built-in surface does not allow `esm.sh` (research section 11).
- **Trade-offs**: richer views, against portability.

### Option: one artifact per digest item

- **Approach**: a page per Today item, to make parallel work easier to start.
- **Rejected because**: a static page cannot start work or open links (Conductor `SKILL.md:32`).
  Starting work needs per-item briefs and a launch step, which is a separate project.
- **Trade-offs**: per-item pages, against a chat full of pages that cannot act.

### Option: the built-in surface now

- **Approach**: publish with the `Artifact` tool where it exists.
- **Rejected because**: the docs say it is unavailable for an organization with HIPAA turned
  on, this session has no `Artifact` tool, and the user chose Conductor first (2026-12-15).
- **Trade-offs**: S2 now, against a surface this version cannot test.

### Option: replace Playwright with the artifact view

- **Approach**: use the published page as the mockup's visual check.
- **Rejected because**: the sandbox removes the Tailwind CDN script, so the page cannot show
  fidelity.
- **Trade-offs**: one fewer tool, against a visual check that can be wrong.

### Option: a screenshot-only mockup view

- **Approach**: publish the Playwright PNG as a `data:` image.
- **Rejected because**: the page cannot be scrolled or inspected as HTML, and the stage already
  shows the screenshot in Step 7.
- **Trade-offs**: full fidelity, against an inline page that adds little.

## Pending Decisions

This table lists the design decisions that need stakeholder input before execution starts.
This table is the record, because there is no external tracker.

| ID | Decision Needed | Blocks | State |
| -- | --------------- | ------ | ----- |
| — | none | — | — |

## References

- Research: [research.md](research.md)
- Tasks: [tasks.md](tasks.md)
- Conductor artifacts skill:
  `/Applications/Conductor.app/Contents/Resources/artifact-templates/artifacts-skill/skills/artifacts/SKILL.md`
- Claude Code built-in artifacts: [code.claude.com/docs/en/artifacts](https://code.claude.com/docs/en/artifacts),
  read 2026-12-09
- Prototype (local, excluded from git): `.context/artifacts-investigation/`,
  `.context/artifacts/wb-plan-dashboard/`
