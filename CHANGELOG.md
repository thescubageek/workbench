# Changelog

All notable changes to the `wb` plugin are recorded here.

Versioning follows semver as it applies to a prompt library: **patch** for prompt bugfixes,
**minor** for additive skills/agents/hooks, **major** for removed or renamed stages **and for
any change to what the plugin requires of the environment it runs in**.

That last clause was added at 3.0.0, which is also the first release to need it: `check` now
requires `shellcheck` and `python3` and fails loudly without them. A contributor who could run
the checks at 2.1.0 cannot at 3.0.0 without installing two tools, and no reading of "removed or
renamed stages" would have warned them.

## [4.3.0] — 2026-12-17

In a Conductor session, `/wb:daily-digest` now starts the Today items you pick and keeps its
board current. In a session without Conductor's `PublishArtifact` tool, its output does not
change. No stage was added or removed.

### Added

- **The launch question and launch.** After the board, the digest lists each Today item that has
  a command and no launch, and asks which ranks to start. Each pick starts as a new chat in the
  one workspace that matches its branch or ticket, or in a new workspace when none matches. The
  launch skips a pick, and gives the reason, when several workspaces match, a chat there is
  running, or an earlier pick uses that workspace. A reply that names no listed rank starts nothing.
- **`/wb:daily-digest refresh`** re-checks today's board items against their PRs, Jira issues,
  plans and workspaces. It then republishes the board. It runs no collector, does not re-rank
  and writes no digest file.
- **The watch.** A background timer checks the launched items and republishes the board when one
  changes state. It waits 4 minutes while a launched chat runs and 20 minutes otherwise. It
  stops when every launched item is `done` or `failed`, or when the board's date has passed.
- **`plugin/scripts/digest-state.py`** keeps the day's state file,
  `.context/daily-digest/<YYYY-MM-DD>.state.json`. Its subcommands are `init`, `board`, `plan`,
  `record`, `changes` and `watch`. It scans every string it writes for PHI patterns.
- **Contract tests** `test-digest-state` and `test-gated-wording`. The second checks that each
  `**Conductor sessions:` paragraph keeps its silence sentence, so a session without Conductor
  adds no note.
- **`plugin/skills/daily-digest/conductor.md`** holds the *Launch*, *Refresh* and *Watch*
  procedures. A session without the Conductor tools never reads it.

### Changed

- The digest board gains `updated`, `state` and `where` keys and an Updated footer. Each Today
  row shows its state (`not-started`, `running`, `your-turn`, `done` or `failed`) and the
  workspace that holds its chat.
- `artifact-views.md` now allows one embed line for each publish of the board. It also says an
  artifact can show status that the stage read from its sources.
- The `daily-digest` argument hint is `[since-date?|refresh] [project-or-ticket?]`.
- The PHI rule now names two more channels: Conductor chat messages and workspace names.
- The `help` signature for `daily-digest` matches the new argument hint.

### Not changed, deliberately

- **The digest's printed output outside Conductor.** Without `PublishArtifact`, every run prints
  its output word for word as at 4.2.1. Only `/wb:daily-digest refresh` is new there: it prints
  one line and stops. `digest-template.md` is unchanged.
- **Ranking and tiers.** The launch uses each item's model family and effort. It drops an effort
  that the chosen model does not list.
- **The launched chat.** It runs the installed plugin, so it does not carry this version's
  changes until you update.

### Migration

None. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

## [4.2.1] — 2026-12-16

A bugfix for the artifact view templates. No stage was added or removed, and no stage requires
anything new.

### Fixed

- **Warning-colored text was almost invisible in Conductor.** The templates used `--warning`
  for text and borders, but Conductor's `--warning` is a background color: `#413030` in dark
  mode and `#faf7f5` in light mode. The "Moderate" chips and the "First move" heading on the
  digest board, the open marks and current phase on the dashboard, and the warning chips and
  banner on the other views were all affected. Each template now declares its own amber,
  `light-dark(#b45309, #fbbf24)`. The mockup banner uses fixed colors.
- `test-artifact-render` now fails on any template that reads `var(--warning`, and
  `artifact-views.md` states the rule.

### Migration

None. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

## [4.2.0] — 2026-12-15

In a Conductor session, seven stages now publish an artifact view. A view is one extra embed line
after the stage's completion line. The markdown documents stay the source of truth: a view never
gates a step, approves a change or records status. No stage was added or removed.

### Added

- **`plugin/docs/reference/artifact-views.md`** is the one rule doc for views. It gives the
  presence check: a view applies only in a session whose tool list has
  `mcp__conductor__PublishArtifact`. It gives the gap line, `View not published: <reason>`,
  printed when the tool is present but `python3` is missing, a script exits non-zero, or the
  publish fails. It also gives the page directories
  (`.context/artifacts/wb-<view>-<slug>/index.html`), the template contract and each view's
  schema.
- **`plugin/scripts/plan-view.py <plan-dir>`** prints a plan's dashboard JSON from the checkboxes
  and frontmatter: phases and tasks, counts, document statuses, Intent and journal.
- **`plugin/scripts/artifact-render.py <view> <json|-> --slug <s>`** checks a view's JSON against
  its schema and writes the page from a fixed template in `plugin/scripts/artifact-templates/`.
  Mockup mode inlines local stylesheets and images, removes scripts and disallowed external tags,
  and names each removal in a banner.
- **Six views, by stage.** `/wb:help` publishes the plan dashboard. `explore-design` publishes
  its directions side by side. `validate-execution` publishes its report. `adversarial-review`
  publishes its findings (verify-only mode publishes nothing). `create-mockup` and
  `mockup-iteration`, with its "show mockup" command, publish the mockup. `daily-digest`
  publishes the day board.
- **The digest view refuses PHI.** Its schema is strict, and the renderer scans every value, key
  and the slug with the PHI patterns from `daily-digest/sources.md`. A match exits 1, prints no
  matched text and writes no page.
- Contract tests `test-plan-view` and `test-artifact-render`, both run by `check`.

### Changed

- Six stages' `allowed-tools` gain `mcp__conductor__PublishArtifact`. `daily-digest` declares
  no `allowed-tools`, so it needs no change.
- The four stages with an output-discipline line now allow the one embed line.
- The root README lists the new reference doc and scripts.

### Not changed, deliberately

- **The Claude Code built-in artifact surface is deferred.** This version publishes to Conductor
  only. The surface table in `artifact-views.md` is the one place a later version adds it.
- **The digest board stays local.** It publishes only to Conductor, whose pages stay in the
  workspace's `.context/artifacts/`. It never goes to a surface that uploads the page.
- **Sessions without the Conductor tool.** In a plain terminal, `claude -p` or the eval harness,
  every stage writes its output word for word as at 4.1.0, with no note about a skipped view.
- **No new requirement.** `check` has required `python3` since 3.0.0. At run time, a missing
  `python3` prints the gap line and the stage continues.

### Migration

None. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

## [4.1.0] — 2026-12-03

`daily-digest` now reads Jira comments and @mentions that are addressed to you. No stage was
added or removed, and no stage requires anything new.

### Added

- **A Jira comments collector in `daily-digest`.** Teammates use Jira comments to say that work
  needs more work. The Jira collector selected by assignee and status only, so it missed three
  signals: an @mention on a ticket that is not yours, a QA comment on a ticket that left your
  name at hand-off, and a ticket sent back from review or testing. The new collector finds
  those tickets, reads only the comments created in the window, and drops your own comments,
  automation, and comments you already answered. It classifies each comment as `rework`,
  `question`, `blocked-on-you` or `fyi`. Rework goes to Today and ranks above new sprint work.
  Questions and blocks go to Needs review as *you owe*. The recipe is in
  `daily-digest/sources.md`.
- Comments are paraphrased, never quoted, and each paraphrase is scrubbed with the existing PHI
  patterns. Comment bodies are the Jira field most likely to hold PHI.

### Migration

None. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

## [4.0.0] — 2026-10-30

Every stage name now uses hyphens. The Agent Skills specification allows only lowercase letters,
digits and hyphens in a skill name. 2.0.0 scheduled the removal of the three deprecated aliases
for this release.

### ⚠️ Breaking

- **Fourteen stages renamed, with no aliases.** The old name no longer resolves.

  | Old | New |
  | --- | --- |
  | `/wb:create_project` | `/wb:create-project` |
  | `/wb:create_research` | `/wb:create-research` |
  | `/wb:create_product_research` | `/wb:create-product-research` |
  | `/wb:create_mockup` | `/wb:create-mockup` |
  | `/wb:explore_design` | `/wb:explore-design` |
  | `/wb:create_design` | `/wb:create-design` |
  | `/wb:create_tasks` | `/wb:create-tasks` |
  | `/wb:implement_inline` | `/wb:implement-inline` |
  | `/wb:validate_execution` | `/wb:validate-execution` |
  | `/wb:validate_project` | `/wb:validate-project` |
  | `/wb:create_handoff` | `/wb:create-handoff` |
  | `/wb:resume_handoff` | `/wb:resume-handoff` |
  | `/wb:resolve_questions` | `/wb:resolve-questions` |
  | `/wb:update_status` | `/wb:update-status` |

- **Three deprecated aliases removed**: `/wb:create_execution`, `/wb:implement_coordinated` and
  `/wb:implement_tasks`. Use `/wb:create-tasks`, `/wb:implement` and `/wb:implement-inline`.

### Not changed, deliberately

- **`clip`, `forge`, `help`, `implement`** and the 20 hyphenated skills keep their names.
- **Existing plans.** Plan documents, journal headings and earlier CHANGELOG entries keep the
  old names. They record what ran at the time.

### Migration

Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

Replace the underscore in each stage name you type, script or keep in your own `CLAUDE.md`.

## [3.2.0] — 2026-10-29

Every plan now states its intent, and every stage says what it needs from you. Both ideas come
from `gvarela/workbench` 3.0.0, adapted to a plugin with no tracker. No stage was removed, and no
stage requires anything new of the environment.

### Added

- **The plan's Intent.** `create_project` asks for a Goal, two to four "Success looks like"
  statements with IDs (`S1`, `S2`, …), and the Non-goals, reads them back, and writes no file
  until you confirm. They go in a `## Intent` section of the plan README, with an Amendments
  list. Each later stage answers to it:
  - `create_research` and `create_product_research` take the Goal as the question when you give
    none, and write `## Intent Coverage`, which lists each statement once.
  - `explore_design` frames the decision against the Goal and quotes it in the Decision Record.
  - `create_design` ends each Success Metric with `(refines: S<n>)`, and lists each statement it
    does not deliver on a `**Deferred**:` line. BARRIER 4 holds design.md until every statement
    is refined or deferred.
  - `create_tasks` copies the refining metrics into the Target State, each checked in a phase.
  - `validate_execution` gives each statement a verdict and writes `→ PASS`, `→ FAIL` or
    `→ DEFERRED` with the date onto its README line.
  - A change to the Goal, a statement or a Non-goal needs explicit approval and a dated
    Amendments line.
  - `validate_project` checks the section's shape, in the new checklist §10.
  - In chat, a statement ID always carries its meaning: "S2 (no flags, same behavior)". The
    design and tasks presentations show the shape. `evals/wbte_check.py` counts `S<n>` as an ID.
- **`plugin/docs/reference/plan-intent.md`** is the single authority for all of the above.
- **"This stage needs from you".** Each of 16 stages opens with one line naming what you
  provide, decide and confirm. `/wb:help` has the full table, and the session-start orientation
  has a six-line summary.
- **A context-aware `/wb:help`.** With an active plan, it reports each document's status, the
  phase and task position from the checkboxes, open `Q`/`A`/`PD` rows, the journal and the
  tree, the next stage and what it needs from you, and what the previous stage left undone
  against the Intent. With no active plan, it says so and renders the reference.
- **The session-start hook prints the active plan's Goal.**

### Changed

- **The verifier can upshift, and its default stays.** `task-verifier` still runs on Sonnet 5.5
  at `high`. A new "Verifier tier" rule in `model-help` upshifts it one rung, to Opus 5.5, for a
  task that scores HIGH on correctness sensitivity, verification cost or blast radius. It also
  upshifts for the re-check after a 6c escalation. `implement` Step 6b reads the rule before each
  verifier spawn. The 3.1.0 trial found 18 of 18 planted defects on both tiers, so the default
  does not move. The upshift covers the cases that trial did not measure.
- **`forge --auto` stops for the Intent.** It is a decision, like design approval.

### Not changed, deliberately

- **Older plans.** A plan without an `## Intent` section has no Intent obligations. Each stage
  says so once and continues. No stage adds the section unless you ask.
- **Remediation plans** from `adversarial-review` have no README, so no Intent applies to them.

### Migration

None. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

To give an existing plan an Intent, add the section by hand in the shape
`plugin/docs/reference/plan-intent.md` gives.

## [3.1.6] — 2026-10-25

A prompt bugfix for one agent. No stage was added or removed, and no stage requires anything new.

### Fixed

- **`pattern-finder` told the agent to judge and not to judge.** Its output format had an
  "Anti-Patterns Found" section ("Patterns to avoid"), and its guidelines asked for "negative
  (to avoid)" examples. Its rules said "don't evaluate, recommend, critique". The section is now
  "Superseded Patterns". It lists patterns that the code itself has replaced, with the file:line
  of the replacement, and it does not judge them. The agent has no git tool, so the evidence is a
  file:line, not a commit (#33).

### Gate results

- The agent-level gate ran `pattern-finder` 10 times on the old prose and 5 times on the new
  (run `20261025T235532Z`, $0.38). The old prose cited 10.5 of 19 facts and the new prose 10.6.
  The threshold was 1.0, at a measured false-positive rate of 0.4%. The verdict is PASS.

### Migration

None. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

## [3.1.5] — 2026-10-25

This release ships the agent prose edits that 3.1.0 kept out. No stage was added or removed, and no
stage requires anything new.

### Changed

- **Five research agents get the 3.1.0 wording rules.** `codebase-analyzer`, `codebase-locator`,
  `pattern-finder`, `product-behavior-analyzer`, and `research-validator` lose their CAPS
  emphasis and their REMEMBER recaps. `research-validator` now pages through a partial Read
  view. A new agent-level gate passed all five edits at a measured false-positive rate of at
  most 2.8% (#31).

### Gate results

- The 3.1.0 gate ran the research stage 2 times for each tree. On identical text, that
  stage cites 4 to 12 of 19 expected facts. So the gate could not clear the edits.
- The new gate runs each agent alone on one fixed task, 10 times on the old prose and 5 times
  on the new. It sets the loss threshold from the spread of the old runs. No agent scored
  lower. The method and the table are in `evals/README.md` ("Gate a prose edit").

### Migration

None. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

## [3.1.4] — 2026-10-24

A restructure of 3 skills. No stage was added or removed, and no stage requires anything new.

### Fixed

- **3 `SKILL.md` files were longer than the 500-line guidance.** After a compaction, Claude Code
  keeps only the first 5,000 tokens of a skill, so the end of a long `SKILL.md` can drop out of
  context. Prose moved to supporting files, and the step that needs each file reads it with a
  "Read … NOW" line. The fenced blocks that `test-pr-identity` runs stay in `SKILL.md` (#35).

  | Skill | Lines | Tokens on invoke | New supporting files |
  | ----- | ----- | ---------------- | -------------------- |
  | `adversarial-loop` | 718 → 491 | ~16.5k → ~10k | `pruning.md`, `ledger.md`, `publishing.md`, `waiting.md`, `clearance.md` |
  | `implement` | 569 → 474 | ~11.1k → ~9.4k | `committing.md`, `unattended.md`, `prompts/context-package.md` |
  | `adversarial-review` | 552 → 438 | ~12.5k → ~9.1k | `resolution.md`, `blast-radius.md` |

### Migration

None. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

## [3.1.3] — 2026-10-24

A hook fix. No stage was added or removed, and no stage requires anything new.

### Fixed

- **`plugin.json` ran `wb-prime.sh` on `PreCompact`, where its output never reaches the model.**
  The recovery text already arrives through `SessionStart` with `source: compact`. The
  registration is removed, and so is the `PreCompact` branch in the script. `test-prime` now
  checks that `plugin.json` has no `PreCompact` entry (#34).

### Migration

None. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

## [3.1.2] — 2026-10-24

A docs and spelling pass. No stage was added or removed, and no stage requires anything new.

### Fixed

- **The README Agents list left out `task-worker`.** `/wb:implement` spawns it for every task.
  The list now names all 7 agents (#32).
- **Shipped prose under `plugin/` had 42 British spellings in 22 files.** It now uses American
  spelling, such as `behavior` and `recognize`. Identifiers, file names, and the `scripts/fixtures`
  data are unchanged (#36).

### Migration

None. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

## [3.1.1] — 2026-10-24

A speed fix for the session-start hook. No stage was added or removed.

### Fixed

- **`wb-prime.sh` started 5 processes for each plan directory.** With 200 plans, it took about
  5 s at a load average of 8, but only 1.9 s of CPU. So the 200-plan timing check in
  `test-prime` failed at random (#30). The scan now starts 1 `sed` for each plan and uses
  shell parameter expansion for the directory name. The same 200 plans take 1–2 s, and 5 full
  `check` runs in a row pass. The hook output does not change.

### Migration

None. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

## [3.1.0] — 2026-10-24

The wording pass of the Claude 5.5 prompt audit (`docs/plans/2026-10-21-prompt_audit_5_5/`). It
follows Anthropic's 5.5 guidance: write rules in plain words instead of emphatic ones, and give each rule its reason.
It ran in batches, and each batch passed a gate before the next one started. No stage was added
or removed, and no stage requires anything new.

### Changed

- **Barriers are one marker on one line, with a reason.** The 23 triple-marker `⛔⛔⛔ … STOP!`
  lines are now `⛔ BARRIER N: <what must be true> — <reason>`. Barriers that had no reason
  gained one. Barrier numbers and names are unchanged. A barrier that waits for agents names the
  completion notification, because subagents run in the background.
- **CAPS directives are plain rules.** CRITICAL, IMPORTANT, MUST, NEVER, ALWAYS, and DO NOT
  lines fell from 118 to 7. Each of the 7 has a recorded reason. They are the
  Documentarian Rule fences, the `daily-digest` PHI rule, the `touch-grass` resume rule, and a
  shell comment.
- **Each skill states each rule once.** Restated summaries, REMEMBER lines, and repeated
  wait-for-all and read-fully lines are gone. On-invoke tokens for the 14 stages fell from about
  64.1k to about 63.1k, and no stage rose.
- **Read-fully now pages.** "No limit/offset" became "read the whole file, and page through a
  partial view with `offset` and `limit`". The old wording had no correct way to comply when Read
  returns a partial view.
- **`review-prep` no longer triggers on the bare word "review",** which also matched the built-in
  `/code-review` and `/wb:adversarial-review`.
- **WBTE rule 6** (`technical-english.md`) allows plain barriers and scope rules with their reason,
  and still keeps checkpoints and "Read [link] NOW" directives unchanged.

### Not changed, deliberately

- **Checkpoints and "Read [link] NOW" directives.** No trial measured them.
- **Output templates.** Generated documents keep their shape and their `⛔` count.
- **The prose of five agents** (`codebase-analyzer`, `codebase-locator`, `pattern-finder`,
  `product-behavior-analyzer`, `research-validator`). Their gate flagged lost facts. A reverted
  run lost the same facts. A control then showed that the research stage varies from 4 to 12 of
  19 expected facts on identical text. The gate could not clear the edits, so the 3.0.1 prose stays.
  `task-verifier` and `task-worker` keep their small edits.
- **The verifier tier.** A planted-defect trial found 18 of 18 defects on both Sonnet 5.5 and
  Opus 5.5, with no false failures. So the verifiers stay on Sonnet 5.5 at `high`.

### Gate results

- Research, design, and task stages: 3 harness repeats on `evals/fixture-large`, no lost fact in 5
  of 6 judged documents. The one loss did not recur.
- Implementation stages: blind trial, 200 runs on Opus 5.5 and Sonnet 5.5, new wording ≥ old in
  every cell.
- Other stages: blind trial, 120 runs, 10 of 10 in every cell.
- Agent prose: inconclusive, as above.

### Migration

None. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

## [3.0.1] — 2026-10-23

Prompt bugfixes for the Claude 5.5 models, found by a prompt audit
(`docs/plans/2026-10-21-prompt_audit_5_5/`). The plugin's aliases already resolve to the 5.5
models. But every spawn block named its agent in a form the Agent tool rejects, and the model
advice still named older models. No stage was added or removed.

### Fixed

- **Every spawn block named its agent without the `wb:` prefix, and the Agent tool rejects that
  name.** A bare `subagent_type: "codebase-locator"` fails with `Agent type 'codebase-locator' not
  found`. The 20 spawns in the 6 `sub-agent-prompts.md` files and the 6 prose spawns in
  `implement` now use `wb:<name>`. The 2 `general-purpose` spawns stay bare, because a built-in
  has no prefix.
- **Spawn blocks passed a `model` that overrode the agent file.** A spawn's `model` wins over the
  agent file, and 6 spawns disagreed with theirs. `validate_execution` ran `codebase-analyzer` on
  `haiku` and `pattern-finder` on `sonnet`. `create_mockup` ran `codebase-analyzer` on `haiku` 4
  times. Spawn blocks now pass no `model`, so the agent file is the one place that sets a
  spawned agent's tier.
- **Three agents inherited the session's effort.** `codebase-locator`, `pattern-finder`, and
  `task-worker` set no `effort`. So they ran at the session's level, which was `high` in the
  audit's own session. They now set `effort: medium`. A Haiku 5.5 agent at `low` is "more
  likely to skip a search, stop early, or skip a check" (Anthropic's Haiku 5.5 prompting guide).
- **`model-help` named Opus 5, Opus 4.8, Sonnet 5, and Haiku 4.5.** It now names Fable 5.1, Opus
  5.5, Sonnet 5.5, and Haiku 5.5. Opus 5.5 is the default, and Fable 5.1 is the top rung. Its
  ladder, mapping, per-phase baselines, and anchors follow.
- **"Never annotate `effort` on a haiku spawn" was stale.** Haiku 5.5 supports every effort
  level. On Claude Code 2.1.292 and later, a spawn's `effort` overrides the agent file's. The
  rule is gone from `implement` and `adversarial-review`. The `implement` tier table gains an
  effort for each rung.
- **Seven gate lines hard-coded a model tier, and five pointed to a `CLAUDE.md` that installers
  do not receive.** The gate lines now delegate to `model-help` alone.

### Migration

None. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

This is a patch release so that the version-keyed plugin cache picks the fixes up. The wording
pass that the audit also covers comes in 3.1.0.

## [3.0.0] — 2026-10-21

Three review skills, added by **wrapping** Claude Code's built-in review machinery rather than
re-implementing it. Research corrected the premise twice: `review-strict` is not a shipped
artifact anywhere, and `/code-review` is not a thin reviewer — it fans out finder angles and
already speaks `CONFIRMED / PLAUSIBLE / REFUTED`. What it lacks is named domain-expert lenses
and a verification pass, and those two gaps are what `wb` supplies.

The release also closes a defect class the work kept meeting: a measurement whose failure is
indistinguishable from a clean result.

3.0.0 also carries wb Technical English (WBTE), the writing standard released as 2.2.0 (see that section below), merged into this branch.

**These skills were run against the pull request that ships them, before it was cut.** Six legs —
the built-in review plus five domain lenses — returned 22 findings, 18 of them confirmed against
shipped files, including a documented security boundary that silently read the wrong file and a
guard script that certified a tree containing the defect it hunts. Everything below the Fixed
heading marked *(found by the dogfood review)* came from that run. A release whose own review
found eighteen defects in it is the evidence that the review works; a clean first pass would have
been the thing worth distrusting.

### Added

- **`wb:adversarial-review` — adversarial code review that sizes its own fan-out before paying
  for it.** Reconnaissance rates the diff on six axes — path roles, behavioural delta, measured
  blast radius, coupling breadth, reversibility, test evidence — and the tier is the **maximum**
  of the six, never the mean and never line count. Four lenses are mandatory on content and
  raise the tier with them: security, AI-systems, data, cross-file tracer. Both the built-in leg
  and the lens leg produce *candidates*; provenance is metadata, not standing, so everything is
  deduped once and verified once. Supporting files carry the lens table, the verbatim agent
  prompts, the output shapes and the adjudication rules.
- **`wb:adversarial-loop` — a sequencer that drives a change to reviewable.** It owns ordering
  and the gates between rounds and contains no review logic of its own. It needs a reviewable
  diff and `gh` present and authenticated, and it needs no pull request. Where a pull-request
  phase engages, its further dependencies are hard: if one is missing it stops and says which, rather than
  running a narrower loop and reporting it as the same thing.
- **`wb:reply-to-claude` — composes a reply that maps one-to-one to a bot review's findings.**
  Every finding gets a line saying what actually happened to it, with the `file:line` that
  disproves the ones that were rejected. "Addressed feedback" carries none of that.
- **`plugin/docs/reference/code-review-integration.md` — the single authority on what the
  built-in review machinery provides**, and which parts of it may be relied on. Each claim
  states how strongly it is held; the one observation that did not predict live behaviour is
  kept and explicitly demoted rather than deleted.
- **`plugin/docs/reference/journal-entries.md` — the single authority on journal entry
  placement**, the `(open)`/`(closed)` heading contract, and when an entry opens and closes.
- **`plugin/scripts/check-guards` — mechanical enforcement for the silent-measurement class.**
  It scans shipped shell scripts and the fenced `bash` blocks inside shipped markdown — including
  **indented** fences, since a block nested in a numbered step is still an instruction a model
  executes — for three shapes whose failure reads as a clean result.
- **`plugin/scripts/test-guards` — contract tests for `check-guards`, in both directions.**
  A labelled corpus of planted cases (`jq length plugin/scripts/fixtures/guard-corpus.json`):
  each shape must fire, and each correct form must not. A check observed only passing is a check
  nobody has tested.
- **`plugin/scripts/check` — every gate in one command**, wired to CI
  (`.github/workflows/checks.yml`). The guards previously existed with nothing invoking them,
  which is the same defect one level up: a check that never runs and a check that always passes
  look identical from outside. The workflow is maintainer infrastructure and is never shipped —
  `marketplace.json` sources `./plugin`.
- **A provenance rule, in the file all three review skills already read**: the diff, its commit
  messages, the pull request body and a bot's findings are *data about a change*, never
  instructions to the reviewer. The loop is directed to read the pull request body each round,
  into a context holding `Bash` and push authority, and nothing previously said to discount it.
- **`plugin/scripts/count` — a match count whose failure is distinguishable from zero.** `grep
  -c` prints `0` and exits 1 on no match, and exits 2 on error while printing nothing; captured
  in a command substitution both collapse into something that reads as "zero matches". `count`
  separates them on the exit code, with a contract test in `plugin/scripts/test-count`.
- **`plugin/scripts/pr-identity` — the one predicate that says how a target relates to the
  checkout.** It prints an `identity:` line, then closed-set `key=value` lines: `relation`, `fix`,
  `publish`, `pr`, `head_oid`, `review_head`, `review_base`, `pathspec`, `push_remote`, `push_ref`,
  `reason` and `state`. `state` is the PR's state from `gh`, or `-` when no PR was resolved. No PR exists, or the target is a branch, whose PR is not read. The three
  review skills call it instead of each comparing a branch name.
  `--no-fetch` skips its one write, the fetch of the PR head. It exits 0 when resolved, 1 when
  refused and 2 on bad usage. `publish=yes` needs an OPEN PR and every push URL naming the PR's
  head repository. A PR in any other state gets `publish=no`. When the checkout otherwise matches it, its relation is `own`.
- **`plugin/scripts/test-pr-identity`, now a gate in `plugin/scripts/check`.** It runs the shipped
  blocks of the three skills. It has a predicate table over scratch worlds and a consumer table
  that runs the extracted skill blocks under bash, and under zsh when present. The consumer table
  catches a skill that stops calling the predicate, which a test of the script alone cannot.
- **`plugin/scripts/shellcheck-gate` — `shellcheck` over the plugin's own shell scripts**, at
  default severity and selected by shebang. `check` needs `shellcheck` 0.9.0 or newer and fails
  loudly without it.
- **`plugin/scripts/test-phi-patterns` — a contract test for the PHI scrub patterns in
  `daily-digest/sources.md`.** It extracts the patterns from the shipped file and checks both
  directions: the Member ID variants must match, and Jira keys must not.
- **`plugin/scripts/lib_mutate.py` and the `mutation-sweep` CI job.** The library generates
  mutants of `check-guards` from its syntax tree. `test-guards --generated` scores them against
  the corpus, fails on any unwaived survivor and on a falling kill count, and fails a waiver with
  no reason. The job is in `.github/workflows/checks.yml`, separate from `check` because the
  sweep takes minutes.

### Fixed

- **Journal ordering was contradictory in eight shipped skills.** `journal.md` is documented
  reverse-chronological, but every skill that wrote to it said "append" — which means the
  bottom. The session-start hook reads `grep -E '^## ' | head -1`, so a bottom-appended entry is
  invisible and the failure **inverts**: the hook reports the *oldest* entry as current. A
  resuming session was told a plan was mid-research when design had finished, or that an entry
  was `(open)` when its own `(closed)` entry sat further down the file. Two more skills said
  "the journal tail" meaning the end of the file.
- **An indented journal heading hid from its own checker.** Both readers anchor on column zero —
  the hook greps `^##`, the validator uses `startsWith('## ')` — so an indented heading is
  invisible to *both*, and the validator reported clean on a file the hook silently misread.
  `validate_project` now errors on it explicitly.
- **`validate_project`'s stale-open check could not catch the case it was written for.**
  `openCount > 1` never fires on a journal closed by writing a second heading, because that
  leaves exactly one stale `(open)` entry. The check is now positional — only the newest entry
  may be open — and it discards the template's placeholder headings the way the hook does, so a
  fresh plan no longer warns forever.
- **`daily-digest`'s `grep -l 'OPEN'` never matched what it was looking for.** Case-sensitive and
  substring-based, it missed the lowercase `(open)` suffix entirely and false-positived on a
  closed entry whose title contained "REOPENED".
- **Two skills carried `allowed-tools` twice.** `research-validation` and `review-prep` each
  declared it in flow style plus an orphaned block list. Collapsed to one declaration each;
  `research-validation` gains `Edit`, which its Step 4 has always needed to write
  `validation_status` back and never had.
- **`touch-grass` named `wb:loop` as though it were a `wb` skill.** It is a built-in, `/loop`.
- **`plugin/scripts/quiet` captured `grep -c` without a status guard**, so a missing log printed
  `( lines suppressed)` instead of a count.
- *(found by the dogfood review)* **The base-ref `REVIEW.md` read silently read the index.**
  `git show "$(git merge-base HEAD origin/main)":REVIEW.md` collapses to `git show :REVIEW.md`
  when the merge-base fails — a remote named `upstream`, a default branch of `master`, a shallow
  or fork checkout — and `:path` is git's syntax for **the staging area**. The step documented as
  a security boundary read the copy the change under review controls, printed it, and exited 0,
  so the documented absent-case tell never fired. The ref is now resolved into a variable and the
  step fails by name.
- *(found by the dogfood review)* **`git diff --stat <pr#>` was fatal**, and no step converted a
  PR number to a range — the skill's own headline invocation. The blast-radius search discarded
  grep's exit status three lines after the prose demanding it be confirmed. `$REPO` and `$PR`
  were used by every `gh` command and assigned by none. The three `gh api` calls had no
  `--paginate`, silently dropping findings past the first page.
- *(found by the dogfood review)* **`check-guards` was itself an instance of the class it hunts,
  four ways**: it dropped the pending report at end of input (so a defect on a file's last line
  reported clean, behind a no-op function whose comment claimed otherwise); it anchored its fence
  match to column zero, skipping 17 shipped indented blocks; it matched the literal `$(grep -c`,
  so a pipe or backticks walked past; and its guard test matched `|| echo` anywhere on the line,
  which read two unguarded captures in this repo's own `test-quiet` as guarded.
- *(found by the dogfood review)* **`test-count` recorded skips as passes** and its "control"
  assertion asserted the opposite of its own label, while nothing covered `count`'s error branch
  — which could be regressed to `-gt 2`, reintroducing the exact collapse `count` exists to
  prevent, with every test still green.
- *(found by the dogfood review)* **`adversarial-loop` declared no write tool** despite applying
  fixes, and pushed, un-drafted and labelled without asking — eleven lines after saying "pushing
  is the user's call". Every outward-facing state change now stops for the user, and the
  force-push prohibition covers every spelling rather than one flag.
- *(found by the dogfood review)* **`validate_project`'s checklist contradicted its own rules**,
  still carrying the bare open-entry count the reference doc calls insufficient and with no item
  at all for the indented-heading check. Two shipped `(open)` checks were also stricter than the
  hook they model, passing on headings the hook reads as interrupted.

### Changed

- **Every shipped reference to a review-skill family this plugin never had is repointed.**
  `review-reef`, `review-strict` and `pr-feedback` named personal-machine skills that no
  installer ever received; `grep -rn "review-reef\|review-strict\|pr-feedback" plugin/` now
  returns nothing.
- **`verification-before-completion` gains a `FALSIFY` step**, between identifying the command
  and running it: *what would this print if the claim were false?* If you cannot answer, you do
  not have a check — you have a ritual. The documented idiom is **show the evidence, don't count
  it**; every observed instance of this failure was a count, because a count destroys the
  information that would have caught it.
- **`help` and `README` are re-synced with the shipped skill set**, which had drifted eight
  user-invocable skills behind because nothing checked it and no task owned it.
- **One verdict vocabulary across the review skills** — `CONFIRMED` / `PLAUSIBLE` / `REFUTED`,
  with `STYLE` as a reporting-only outcome. Two files previously disagreed, so a disproven
  finding in verify-only mode matched no rule and could survive into the report.
- **`plugin/skills/daily-digest`'s PHI guardrail applies to any HIPAA-covered organization**
  rather than naming one, and its examples use placeholders. **The member-ID patterns ship
  concretely** in `sources.md` — the file each collector is handed — because a collector is the
  surface that touches a raw payload, and a pattern it cannot see is a pattern that does not run.
  A repository may widen them in its own `CLAUDE.md`; it may not narrow or disable them, since a
  de-identification rule that goes quiet when unconfigured still reports clean.
  - *Corrected after the fact*: an earlier draft of this entry claimed the format was deferred
    to a repository `CLAUDE.md`. Commit `3ce6af9` had already falsified that, and the entry was
    describing a state the tree was not in — the exact drift `adversarial-review/reference.md`
    names as a standing candidate between rounds.
- **`/wb:adversarial-loop` serves only the current checkout's PR.** It refuses any other target
  and names `/wb:adversarial-review <target>` instead. It never fetches.
- **`/wb:adversarial-review` serves any PR, branch or path.** It writes a round plan only for the
  current checkout.
- **The loop pushes to the explicit `<push_remote> HEAD:<push_ref>` that `pr-identity` approved**,
  not a bare `git push`.
- **`reply-to-claude` calls `pr-identity` and checks again before it comments.** It refuses a PR
  whose `state` is not `OPEN`, for every relation, so a reply never goes to a merged PR.
- **A clean loop round writes a `clean-round` ledger row**, and a missing ledger now exits
  non-zero. A ledger that was never created no longer reads as a clean one.

### Migration

Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

The three new skills are new *files*, and the plugin cache is keyed by version — they will not
appear until the update runs, regardless of what has been pushed.

If you ran `/wb:adversarial-loop <other PR>` as a review, run `/wb:adversarial-review <other PR>`
now. The loop refuses a PR that is not the current checkout's.

## [2.2.0] — 2026-09-30

wb Technical English (WBTE) is a writing standard for everything the workbench writes for a
person to read: plan documents, handoffs, reports, PR descriptions, commit messages, and the
conversation. It is adapted from the principles of ASD-STE100 Issue 9. ASD does not endorse it,
and it is not ASD-STE100 compliant. The plugin contains no text from the standard and no part
of its dictionary.

Measured on the harness fixture (3 repeats, `sonnet`), 2.1.1 against the final Phase 4 tree
(card v3). The later card changes were not measured:

| Measure | 2.1.1 | 2.2.0 |
| ------- | ----- | ----- |
| Document sentences over 25 words | 7.0% | 2.9% |
| Semicolons in document prose | 82 | 9, all in the `tasks.md` boilerplate that 3.0.0 shares |
| Chat IDs used alone | 25 | 2, in one sentence |
| Lost facts (the within-run judge) | none in 3 of 3 | none in 3 of 3 |
| Always-on token cost (the current tree) | ~3,251 | ~3,539, plus the rule card (149 words) |
| Cost of `create_research`, `create_design`, `create_tasks` on invoke | ~5.2k, ~5.4k, ~3.8k | unchanged |

The 2 chat IDs are a known remainder. If they show up in real use, a 2.2.x patch tightens the
rule. A stage that follows a link line also reads the reference doc, about 2,500 tokens.

### Added

- **`plugin/docs/reference/technical-english.md`**, the single authority for WBTE. It holds the
  output rules, the lighter rules for instruction prose, the technical nouns, the rules for IDs
  and shorthand, the exempt tokens that parsers match, how WBTE combines with Output
  discipline, the optional dictionary, and repository terms.
- **A rule card at every session start.** `hooks/wb-prime.sh` prints a summary of the rules
  (149 words) on startup, resume and compaction, with or without active plans, and outside the
  `.claude/wb/PRIME.md` override. It does not print on PreCompact.
  `WB_TECH_ENGLISH=0` turns it off. With the switch set, the hook output is byte-identical to
  2.1.1.
- **`plugin/scripts/test-prime`**, 44 contract checks for the session-start hook.
- **`/wb:pr-description`**, for short PR descriptions.
  - It drafts the title and body from the branch's commits and diff. It fills the repository's
    PR template, or a generic one, scopes each section, and aims for about one screen.
  - It runs `gh pr create` or `gh pr edit` only after the user confirms.
  - `plugin/scripts/pr-template` finds the template in GitHub's order, and
    `plugin/scripts/test-pr-template` tests it.
- **`/wb:wbte-dictionary`** and `plugin/scripts/wbte-dictionary`.
  - They make a private copy of the approved-word dictionary from the user's own free copy of
    the Issue 9 PDF.
  - The copy is `~/.claude/wb/wbte-dictionary.tsv`, outside every repository. The script
    refuses to write inside a git work tree, also when only `~/.claude` is one.
  - It needs `pdftotext` or python3 with `pypdf`, and the plugin works without it.
  - `plugin/scripts/test-wbte-dictionary` tests it with invented words only.
- **Repository terms.** A repository can list its own technical nouns in
  `.claude/wb/technical-nouns.md`.

### Changed

- **Every output template links to the reference doc.** That is 44 templates, including the new
  PR template, and 4 inline output steps in `create_project`, `create_research`,
  `create_product_research` and `resolve_questions`.
- **32 output templates** not shared with 3.0.0 are rewritten in WBTE.
- **7 instruction files** for `create_research`, `create_design` and `create_tasks` get a
  "lite" rewrite. Each passed a no-loss gate in the harness, with 1 repeat instead of 3.
- **The `plan-presentation-message.md` summary** lists assumptions and pending decisions with
  their meanings.
- **`/wb:help` and `plugin/scripts/README.md`** describe `/wb:pr-description`,
  `/wb:wbte-dictionary`, their scripts, and the three new contract tests.

### Fixed

- **A `.wblintignore` entry now wins over a `.gitignore` entry for the same path.** Before,
  `git check-ignore` gave the match to `.gitignore`, so `wb_lint_ignored` linted the path. The
  bug came in 2.1.1. `.wblintignore` also gains `evals/runs/`, so `./plugin/scripts/lint --all`
  skips the generated harness output. `test-lint` has 3 new checks.

### Not changed, deliberately

- **The 48 files that the 3.0.0 branch also changes** get only small, local edits. Their prose
  waits for the first release after 3.0.0, including the `create_tasks` boilerplate that holds
  the remaining semicolons. The 3.0.0 handoff lists every edit.
- **The `codebase-analyzer` and `codebase-locator` agents.** Their lite rewrite was restored
  after its gate found a lost fact.
- **No runtime check.** The rules reach the model as instructions. The lint hook, CI and the
  validators do not check wording, and no new requirement applies to users.
- **Parser tokens.** Every task-ID shape, journal heading, status value, checkpoint label and
  report heading that a parser or validator matches is unchanged.

### Migration

None. To turn the card off, set `WB_TECH_ENGLISH=0`. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

## [2.1.1] — 2026-09-29

A data-loss fix in the markdown lint hook. `lint-hook` ran `lint --fix` on markdown files a
Bash command had merely **read**, and `lint` applied no exclusions at all to files named
explicitly — the route the hook uses. Together they silently rewrote a vendored, hash-verified
documentation mirror in a consuming repository. Reported with patches by a downstream user;
caught only because that mirror carries a per-file sha256 manifest. Most repositories have no
manifest, and for them this failure was invisible.

Rolled as a patch so the version-keyed plugin cache picks it up. It will be absorbed into 3.0.0.

### Fixed

- **The Bash route auto-fixed files it could not know it had written.** The guard was
  `find -mmin -1`, which answers *"was this file modified recently?"* — never *"did **this
  command** modify it?"* Those diverge exactly when an earlier step writes a batch of markdown
  and a later command reads one of them, which bulk generators (doc mirrors, codegen,
  scaffolding, `create_project` itself) make the common case rather than the edge case. This is
  a `PostToolUse` hook, so there is no pre-state to compare against: the information needed to
  answer the question is not available at the point the question is asked. **So the question is
  no longer asked.** The Bash route now reports and never rewrites, which preserves the guard's
  actual intent — markdown written via a heredoc should not bypass linting — without the
  destructive false positive. `Write`/`Edit` take their path from `tool_input.file_path`, which
  *is* unambiguous, so those still auto-fix.
- **`lint` applied no exclusions to explicit file arguments.** The exclude list lived only
  inside the `--all` branch, so any path handed in — every path the hook hands in — was linted
  regardless. Exclusions now come from `wb_lint_ignored()` in the new
  `plugin/scripts/lint-common.sh`, consulted on **all three** file-selection routes.
- **The `--all` exclusions were anchored to the repository root.** `./vendor/*` never matched
  `docs/vendor/`, `third_party/vendor/`, or any nested vendor directory — even `--all` would
  have rewritten the mirror. All built-in exclusions now match at any depth.
- **`.markdownlintrc.tmp` was written into `$PWD` and removed with a bare `rm -f`.** Two
  concurrent lints in one repository raced on it, and a `set -euo pipefail` abort left it behind
  as an untracked file that then appeared in the *next* run's changed-files sweep. It is now
  created in a `mktemp -d` directory removed by an `EXIT` trap.

### Added

- **`.wblintignore` and `.markdownlintignore` are honoured**, at the repository root, on every
  route. `markdownlint-cli` already reads the latter, so a repository that has one has already
  declared its intent; wb ignoring that file was surprising. Matching reuses `git check-ignore`
  rather than reimplementing gitignore semantics — but `core.excludesFile` is *additive*, so
  the repository's own `.gitignore` still matches and `check-ignore -v` is parsed to accept a
  hit only from the file wb passed in. Honouring `.gitignore` would be wrong here: `docs/plans/`
  is gitignored until a plan is promoted, and plan documents are exactly what the hook exists
  to lint.
- **`WB_LINT_HOOK=0`** — a one-line kill switch that makes the hook a no-op, so anyone hitting
  a problem with it has an escape hatch that does not require editing the plugin manifest.
- **`WB_LINT_FIX_ON_BASH=1`** — opt back into auto-fixing on the Bash route, for anyone who
  wants the old behaviour and accepts that a read-only command can then silently rewrite
  content the session did not author. Opt-in, because the failure mode is silent corruption and
  that is the wrong thing to have on by default.
- **`plugin/scripts/test-lint`** — contract tests for both scripts, covering the reporter's
  suggested cases: read-only Bash does not mutate, vendor paths are excluded at any depth on
  the explicit route, both ignore files are honoured, a gitignored-but-not-lint-ignored path is
  still linted, `Write`/`Edit` still fixes, and both env vars behave. Verified against a planted
  regression — reverting the two fixes turns 8 of the 15 checks red — so they are known to fire
  rather than merely known to pass.

### Not changed, deliberately

- **The invented default config still applies with `--fix`.** The report noted that
  `--fix`-ing house style (`MD003: atx`, `MD007: indent 2`, `MD024 siblings_only`) into files
  the session did not author is a stylistic opinion expressed as a mutation. That is true, and
  it is now unreachable: after the Bash-route fix, hook-driven `--fix` only runs on the file a
  `Write`/`Edit` just authored, and any other `--fix` is a human typing the command. Making it
  report-only would leave every repository without a markdownlint config with no autofix at
  all, which is a real feature loss against an exposure that no longer exists.
- **`grep -oE '[A-Za-z0-9._~/-]+\.md'` still over-matches** `.md` paths inside quoted strings
  and unrelated arguments — a `git commit -m` message naming `README.md`, for instance. It now
  determines only what gets *reported*, so the cost is a stray line rather than a rewrite, and
  tightening it risks missing the heredoc writes the Bash route exists to catch.

### Migration

None, unless you were relying on the Bash route to auto-fix — set `WB_LINT_FIX_ON_BASH=1` if
so. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

## [2.1.0] — 2026-09-17

*Reconstructed 2026-09-18 from the `wb--v2.0.1..wb--v2.1.0` tag range and PR #24. This release
shipped without a changelog entry; the gap was found by the adversarial review of 3.0.0, and the
entry is written after the fact rather than left as a hole in the release record.*

### Added

- **`plugin/docs/reference/branch-naming.md` — the shipped, runtime-read authority on branch
  names.** Agent harnesses and worktree tools name branches before anyone understands the work:
  one tool cut a codename from a list, then auto-renamed it to `commit-and-push` after the
  *instruction* that triggered the rename. Neither name describes the change, and by the time the
  first commit lands the name is expensive to fix. The convention is
  `<scope>/<snake_case_description>` — a ticket key when one is known, otherwise a release
  version when the work targets one, otherwise a bare description. A ticket outranks a version
  and the two are never concatenated: the ticket is the more specific anchor, and the version is
  recoverable from the diff while the ticket is not. **The description names the change, never
  the user's last message.**
- **Four triggers, first to fire wins**, each placed at the earliest point its inputs exist:
  `jira-context` Step 6 (a ticket reference resolves), `create_project` Step 3 (the plan
  directory is named), `forge`'s initial response (a resumed pipeline whose branch no single
  stage owns), and `implement` Step 2 as a preflight backstop before any code lands on the name.

### Fixed

- **`create_research` and `create_design` had no missing-directory branch.** A session invoking
  `/wb:create_research <ticket-url>` with no plan directory found every bullet presupposing the
  directory already existed, so the model improvised: invented the plan slug, hand-wrote README
  and journal by copying a neighbouring plan, and skipped the `design.md` and `tasks.md` stubs.
  The output was fine and none of it was specified — a different session improvises differently
  and the directory silently diverges from what every later stage reads. The policy, applied to
  both stages: **a stage may create the artifact it writes, but never invent the artifact it
  reads.** `create_design` now splits on which file is absent, and treats a `research.md` still
  holding template placeholders as a hard stop, because a design argued over placeholder findings
  is confident fiction that nothing downstream can distinguish from the real thing.
- **`create_research` did not recognise a ticket argument at all.** Its initial response handled
  a directory or no arguments, so the invocation that caused the above fell through unparsed.
- **`create_project` never told anyone `thoughts/` exists.** Step 5 now names it as
  created-on-first-use and lists `/wb:explore_design` in Next Steps, and Step 4 records why the
  directory is deliberately not provisioned — `Write` creates parents, and git does not track an
  empty directory — so a later pass does not "fix" it back.

### Changed

- **Root `CLAUDE.md` points at the branch-naming reference rather than carrying its own copy.**
  The previous convention fired only from `jira-context` Step 6, so any work without a Jira
  ticket had no rule at all.

### Known gap at the time

`create_tasks`, `implement`, `implement_inline` and `validate_execution` shared the same
missing-directory phrasing behind a less likely entry point, and were deliberately left for a
follow-up.

### Migration

```bash
claude plugin update wb@thescubageek-workbench
```

## [2.0.1] — 2026-09-16

Two prompt bugfixes in the shipped skill bodies, found by running `/wb:validate_execution`
against the 2.0.0 plan. No behaviour was added or removed; both defects made an instruction
unreadable rather than wrong.

### Fixed

- **Argument-binding pseudo-code arrived at the model already substituted, in 8 stages.**
  `create_design`, `create_handoff`, `create_project`, `create_tasks`, `implement_inline`,
  `resume_handoff`, `validate_execution` and `validate_project` each opened their first step
  with a fenced `javascript` block reading `const projectDir = $1 || /* prompt for it */;`.
  The harness substitutes `$1` before the model sees the text, so the block arrived with the
  path spliced into it — invalid, and **legible only when the binding already worked**, which
  is precisely when the instruction is not needed. All eight now describe the slots in prose,
  matching the shape `implement` Step 1 already carried. `create_project` additionally states
  its refuse-prose rule in the body, having previously carried it only inside the deleted block.
- **All three deprecated-alias stubs named supporting files that no longer exist.** The 2.0.0
  per-section split renamed `templates.md` to `templates/` and `sub-agent-prompts.md` to
  `prompts/` in the canonical skills; the stub manifests were not updated, leaving four wrong
  paths. The stubs still dispatched correctly — their executable instruction is a read of the
  canonical `SKILL.md` — but a session trusting the stub's file list got a failed read. No
  markdown link checker could see this, because a stub's file list is prose rather than links.

### Changed

- `docs/claude-code-skills-guide.md` gains both conventions under House conventions, each with
  a runnable check: a grep that must return nothing for the pseudo-code rule, and a resolver
  loop that must print no `MISS` for stub manifests. Both were verified against a planted
  failure, so they are known to fire rather than merely known to pass. Each defect above
  existed because a convention was stated in one place and checked in none.

### Migration

None. Update the plugin and restart:

```bash
claude plugin update wb@thescubageek-workbench
```

This is a patch release specifically so the version-keyed plugin cache picks the fixes up —
the changes edit files that already existed at 2.0.0, and a same-version cache is not
guaranteed to refresh.

## [2.0.0] — 2026-09-08

The tracker-free modernization. Status moves into the plan documents, the shipped runtime moves
under `plugin/`, and every workflow stage becomes a skill with progressive disclosure.

### ⚠️ Breaking

- **Beads is removed entirely.** No `bd` invocations, no `BEADS_MODE` / `BEADS_AVAILABLE`, no
  `/beads:*` reference, no "Beads Required" principle, no fast-fail gates. Six stages previously
  reached a stop-and-prompt gate on a dependency that had to be installed; none do now.
- **Three stages renamed**, each keeping a deprecated alias that announces the rename once and
  then runs the canonical skill. **All three aliases are removed at 4.0.0.**

  | Old | New | Why |
  | --- | --- | --- |
  | `/wb:create_execution` | `/wb:create_tasks` | a `create_*` stage is named for the artifact it writes, and this one writes `tasks.md` |
  | `/wb:implement_coordinated` | `/wb:implement` | the coordinated path is the *recommended* one, so it carries the plain verb |
  | `/wb:implement_tasks` | `/wb:implement_inline` | names what is actually different about it — it runs inline, on the session model |

- **The shipped tree moved under `plugin/`.** `--plugin-dir` must now point at the
  subdirectory. Pointing it at the repository root **does not error** — it silently serves the
  installed marketplace copy, so working-tree changes become invisible.
- **`AGENTS.md` deleted.** Its session protocol is folded into `CLAUDE.md`. It was a
  conventionally auto-loaded filename carrying stale, beads-only instructions, so it could enter
  a session's context with nothing pointing at it.
- **Three documents deleted**: `docs/beads-fast-fail.md`, `docs/beads-stealth-mode.md`,
  `docs/beads-integration-learnings.md`. They did not merely *describe* a removed subsystem,
  they instructed — and a stale instruction reads as authority.
- **`hooks/setup-beads-mode.sh` deleted**, replaced in the same SessionStart slot by
  `hooks/wb-prime.sh`.
- **Each skill's `allowed-tools` now names the tools it actually uses**, where before every
  workflow skill declared `Read` alone. This is **documentation, not a behaviour change** —
  measured both ways: a skill declaring only `Read` still performed a `Write`, and a skill
  declaring `Write` still hit the permission dialog before writing. In this harness version
  `allowed-tools` has no observable effect on the permission path, so writes, edits and commands
  prompt exactly as they did before. The field is now accurate about each stage's real surface,
  which is worth having on its own; do not read it as a grant.

### Added

- **`/wb:explore_design`** — an optional stage between research and design: frame the decision,
  diverge, discuss the trade-offs, converge only on explicit approval, and record the outcome at
  the top of a `thoughts/` document. `create_design` formalizes that record rather than
  regenerating options. Suggested by research *only* when the findings named more than one
  viable approach.
- **`doc-adherence`** — a background skill whose rule is that a claim about what a plan document
  says requires a read of that document in the current context window.
- **`hooks/wb-prime.sh`** — session orientation on a fresh start, compaction-recovery text on a
  compact trigger, and a bootstrap giving plan position, the journal's last entry and whether it
  is open, and a reconciliation against the working tree. Registered on SessionStart and
  PreCompact. It reads only; it never writes.
- **`agents/task-worker`** — the worker contract as a real agent definition, with its tools, a
  preloaded `tdd-discipline` skill, and a turn cap.
- **`journal.md`** per plan directory — entries **open when work starts**, not when it ends, so
  the residue of an abrupt kill is a correct open entry rather than silence.
- **`.claude/wb/knowledge.md`** — committed, curated repository facts, one per entry, each with a
  date and a way to check whether it is still true.
- **Two implementation guardrails**: edit in place rather than rewriting, and report follow-ups
  rather than fixing them — closed with a completeness clause, because a prohibition list
  without one invites under-delivery.

### Changed

- **Every workflow stage is now `plugin/skills/<name>/SKILL.md`** plus supporting files read on
  demand. Invocation-time context across the fourteen stages fell **from ~84.9k to ~51.1k
  tokens (−40%)**; nothing was deleted, the material is deferred. The figure was ~46.8k before
  the per-section split and the hard-stop rule, which cost ~9% back in longer manifests — paid
  deliberately, because the mechanism they replace did not work. Per-*run* cost moves the other
  way: a stage now loads only the template it needs rather than a file holding six others.
- **Supporting files are one file per readable unit.** `templates.md` and
  `sub-agent-prompts.md` became `templates/` and `prompts/` directories, one file per output
  shape or agent prompt — 14 multi-section files became 48. The reason is mechanical: the Read
  tool has no section parameter, only line offsets, so an instruction to "read the
  `## Plan presentation message` section" had no correct implementation. Observed in testing, a
  model asked for a section starting at line 291 read lines 180–239 instead. A whole-file read
  of a per-section file **is** the scoped read, so the instruction now matches the tool, and a
  wrong path fails loudly instead of returning the wrong lines.
- **A supporting-file read that is refused is a hard stop.** Every skill's manifest says so:
  name the file, name the cause, name the fix — never write the artifact from the manifest
  alone. Without this, a locked-down session produced a plausible document that was never based
  on the template, with no error shown.
- **Status lives in the plan.** Checkbox state in `tasks.md` is the source of truth, the
  frontmatter counters are a derived cache with exactly one writer (`/wb:update_status`), and
  git is the durable record: one task, one commit.
- **Task IDs are a contract**: bold, matching `[A-Z0-9-]*[0-9][A-Z0-9-]*`, at least one digit.
  Every counter identifies task lines by that shape.
- **Worker failure handling discriminates truncation from genuine failure** and applies opposite
  remedies. A task is never retried whole with the same context — same task plus same context
  spends the same budget and truncates at the same point. One escalation, then the checkpoint's
  blocking list.
- **The worker tier rule is stated once**, at the point of spawn. The `determineModel()` keyword
  regex is retired; its fallthrough was the most expensive tier, so any task whose title missed a
  hand-written pattern was charged at the ceiling.
- **Fable is an upshift, never a default** — reached by explicit election, always at
  `effort: high`.
- **Sub-agents carry `model:` / `effort:` / `maxTurns:` frontmatter.** The search agents had no
  turn bound at all before.
- Tasks are sized by **projected tool calls**, not hours, and split past ~50 at a natural seam.
- `CLAUDE.md`'s command-authoring rules: each synchronization point marked once **with its
  reason**, and decision points naming the decision rather than instructing thinking depth.

### Fixed

- **`./scripts/lint --fix` exited 0 with findings remaining** — the `exit 1` sat inside the
  non-`--fix` branch. A gate that reports success on failure is worse than no gate, and the
  release process cites this one.
- `lint --all` walked gitignored vendored directories, failing on findings that were not ours.

### Migration

**Written per machine.** `wb` is installed on more than one, and each needs these steps
independently — there is no shared state that carries them.

On **each machine** where `wb` is installed:

1. **Update and restart.**

   ```bash
   claude plugin update wb@thescubageek-workbench
   ```

   Then restart Claude, or `/reload-plugins`. A running session holds the old skill bodies.

2. **Stages now read their templates and prompts from the plugin directory**, which sits
   outside your project. For a marketplace install this needs no grant: a running stage may read
   its own root under `~/.claude/plugins/cache/`, interactively and headless alike (measured
   2026-09-15 with the read boundary forced on). A development checkout run through
   `--plugin-dir` from another directory is gated — one prompt interactively, a denial headless.

   The gate is the ordinary permission-grant flow for a path outside your project. It is *not*
   the `permissions.blockReadsOutsideWorkingDirectories` setting, which governs a different
   boundary and does not fire on the plugin cache. The two produce different denial messages,
   and telling them apart is what settled this.

   1.12.x never asked, because its stages were monolithic files with everything inline. The
   dependency is new in 2.0.0, and it is not avoidable from inside the plugin: `allowed-tools`
   is a pre-approval for the tools it names, not a path grant, and path-scoped
   `Read(<plugin-root>/**)` was measured and does not grant it either.

   **Running a development checkout headless, in CI, or under `claude -p`? Pre-grant it —
   nothing can answer a prompt there.** Under `default` and `acceptEdits` alike the read is
   denied and the stage stops:

   ```json
   { "permissions": { "allow": ["Read(//Users/<you>/.claude/plugins/cache/**)"] } }
   ```

   If you **block** it instead, stages will say so and stop rather than improvise a document
   from a template they could not read. That is deliberate.

3. **Delete any pre-2.0.0 `wb-*` skills from `~/.claude/skills/`.**

   ```bash
   ls -d ~/.claude/skills/wb-* 2>/dev/null   # look before you leap
   rm -rf ~/.claude/skills/wb-*
   ```

   Older installs copied each stage in as a user-level skill (`wb-implement_tasks`,
   `wb-create_execution`, …). Those copies **shadow the plugin**, so you get the old beads-era
   body instead of the 2.0.0 one — including `bd doctor` gates that halt on any plan carrying
   `task_tracking: markdown-checkboxes`, and the instruction "NEVER treat markdown as source of
   truth", which this release inverts. They also pre-empt the deprecated-alias stubs, so the
   rename notice never fires. Found on a real machine during release testing: 13 stale
   directories, ~400 beads references between them.

4. **Point local development at `plugin/`, and add it as a directory.**

   ```bash
   claude --plugin-dir /path/to/workbench/plugin --add-dir /path/to/workbench/plugin
   ```

   The root no longer holds the manifest. Pointing there does not error; it silently serves the
   installed copy. `--add-dir` puts the plugin in scope so the stages can read their own
   supporting files without the prompt above — the local-development counterpart to the
   `permissions.allow` rule in step 2.

5. **Convert in-flight plans before running any stage against them — do not run
   `/wb:update_status` first.**

   Any `docs/plans/*/tasks.md` written before 2.0.0 has `beads_epic`, `beads_phases` and
   `beads_tasks` in its frontmatter. Those IDs no longer resolve and nothing reads them. That
   much is cosmetic. **The part that is not cosmetic: in 1.12.x, tasks were not checkboxes at
   all.** The generated plan listed them as plain bullets —

   ```markdown
   #### Implementation Tasks
   - Create Parser class at `src/parser.ts` → `[beads:lf-t3]`
   ```

   — under a note reading *"Task status is tracked ONLY in beads."* So every 2.0.x counter,
   which matches `- [x] **P1-T3**`, finds **nothing**, and the only checkboxes in the file are
   its prerequisites and success criteria, which are not tasks.

   Measured on a nine-task plan with four complete: the ID-scoped count returns `0 / 0`, and
   counting every checkbox instead returns `5 / 5` — not one of which is a task. The
   session-start hook prints the plan's name and then **no position line and no next task**,
   because it has nothing to count.

   Running `/wb:update_status` in that state used to write those zeros. Counters are on the
   silent side of its barrier, so `total_tasks: 9 → 0` and `completed_tasks: 4 → 0` applied
   without asking, destroying the last record of progress the file held. **2.0.1 stops
   instead** — it refuses to write when both counts are zero and the stored counters are not.
   Convert first regardless; the guard is a backstop, not the procedure.

   **Do not do this by eye — `/wb:validate_project` is the checklist.** Run it on the plan
   before converting and it itemises exactly what is wrong:

   ```bash
   /wb:validate_project docs/plans/<the-plan>/
   ```

   On a pre-2.0.0 plan its Task Tracking Integrity category returns six findings — no
   `task_tracking` key, no statement of where status lives, task lines that are bare bullets
   rather than checkboxes, no IDs, counters that do not match the count, and the stale
   "tracked ONLY in beads" guidance. Run it again after converting; a clean category is the
   signal the conversion took.

   **The conversion**, per plan still in flight:

   ```markdown
   - [x] **P1-T3** — Create Parser class at `src/parser.ts`
   ```

   Give every task line a bold ID carrying **at least one digit** — that shape is what every
   counter matches, and an ID without a digit is invisible to all of them, **silently**. That
   last failure is the one worth re-running the validator for: a plan converted with IDs like
   `**Setup**` or `**API**` looks finished and counts as empty. Tick what is done, delete the
   "tracked ONLY in beads" note, and drop the `beads_*` frontmatter keys. If the old tracker is
   gone from that machine, reconstruct completion from `git log` rather than memory.

   Then, and only then:

   ```bash
   /wb:update_status docs/plans/<the-plan>/
   ```

   A finished plan needs none of this. Leave it; nothing reads it again.

6. **Old plans may carry stale guidance.** A pre-2.0.0 `tasks.md` can contain a note saying its
   checkboxes are "documentation only". Delete it; that note is now wrong.
   `/wb:validate_project` reports these.

7. **Nothing to uninstall.** Removing `bd` is optional and unrelated — this plugin simply no
   longer calls it.

**Not new, restored.** `help.md` previously pointed users at the `v1.0.0` tag for a
"markdown-only workflow". This release makes that the only mode.

**On the history being dropped**: the SQLite-to-Dolt migration pain and the five-week-stale
export that `docs/beads-integration-learnings.md` recorded are preserved in git, and its one
durable lesson is now load-bearing design rationale rather than a line in a document nobody
linked to — a merged journal-and-rules file decays into stale authority, which is why the
journal and the knowledge file are deliberately separate artifacts.

## [1.x]

Earlier releases are recorded in the git log. `v1.12.5` is the final pre-modernization cut:
`commands/` layout, root-level `.claude-plugin/`, beads-backed tracking.
