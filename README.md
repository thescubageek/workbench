# Workbench (wb)

A Claude Code plugin for structured software development workflows: project planning, research, design, execution, and validation with TDD enforcement.

## Overview

A personal workbench of tools and workflows for Claude Code. Streamlines software development through structured planning, research, and phased execution — with status tracked in the plan documents themselves, no external tracker required.

**[Complete Workflow Guide](docs/workbench-workflow-guide.md)**

## Quick Start

### Installation

```bash
# Add the marketplace and install the plugin
claude plugin marketplace add thescubageek/workbench
claude plugin install wb@thescubageek-workbench
```

Installed this way, a stage reads the plugin's own templates and prompts out of
`~/.claude/plugins/cache/` without a prompt, interactively and headless alike — measured
2026-09-15 with the read boundary forced on. A **development checkout** run through
`--plugin-dir` from another directory is different: see [Reading the plugin's supporting
files](#reading-the-plugins-supporting-files).

For local development:

```bash
# Clone and test locally (changes take effect immediately)
git clone git@github.com:thescubageek/workbench.git
claude --plugin-dir /path/to/workbench/plugin --add-dir /path/to/workbench/plugin
```

### Updating

To release new commands/skills/agents:

1. Bump `version` in **both** `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` (must match)
2. Commit and push to GitHub
3. Users run from their shell (not a slash command):

   ```bash
   claude plugin update wb@thescubageek-workbench
   ```

4. Restart Claude (or `/reload-plugins`) to apply

Note: `/reload-plugins` alone does NOT pull updates — the cache is keyed by version and only `claude plugin update` invalidates it.

### Using Commands

```bash
# Initialize -> Research -> Design -> Implement -> Validate
/wb:create-project my-feature docs/plans TICKET-123
/wb:create-research docs/plans/2025-01-15-TICKET-123-my-feature
/wb:create-mockup docs/plans/... "UI component"  # Optional for UI
/wb:create-design docs/plans/...
/wb:create-tasks docs/plans/...
/wb:implement docs/plans/...
/wb:validate-execution docs/plans/...
```

**Skills** (auto-activated): `project-structure`, `mockup-iteration`, `tdd-discipline`, `verification-before-completion`, `status-sync`, `review-prep`, `jira-context`, `clip`, `eli5-clip`

**[Full Commands Reference](docs/commands-reference.md)**

## What's Inside

### Commands (`/wb:*`)

Slash commands for project documentation and task management:

- **`/wb:create-project`** - Settle the plan's Intent with you, then initialize structured documentation with rich metadata
- **`/wb:create-research`** - Document codebase using parallel research agents
- **`/wb:create-product-research`** - Document codebase from a product perspective (features, user flows, behaviors)
- **`/wb:create-mockup`** - Research UI patterns and create HTML mockups with visual validation
- **`/wb:create-design`** - Create architectural design decisions (WHAT and WHY)
- **`/wb:explore-design`** - *(optional)* Air the alternatives before choosing; records the decision in `thoughts/`
- **`/wb:create-tasks`** - Transform design into phased execution plan (HOW)
- **`/wb:implement`** - Implement with TDD via worker agents, main context kept clean *(recommended)*
- **`/wb:implement-inline`** - The same plan, implemented inline on the session model
- **`/wb:validate-execution`** - Validate implementation matches plan, and write a verdict onto each Intent statement
- **`/wb:validate-project`** - Validate project documentation structure
- **`/wb:create-handoff`** - Create session handoff for work continuity
- **`/wb:resume-handoff`** - Resume from handoff document
- **`/wb:resolve-questions`** - Walk through open questions one at a time and record answers
- **`/wb:forge`** - Run a ticket through the full pipeline (research → validate); end-to-end sequencer
- **`/wb:update-status`** - Intelligently sync status across all documentation files
- **`/wb:help`** - Where the active plan stands and what the next stage needs from you; otherwise a quick reference

#### Running unattended

`/wb:implement` and `/wb:forge` accept **`--auto`**, which skips the wait at each phase
checkpoint. It removes a wait, not a check: per-task verification, one-task-one-commit, and
every earlier barrier are unchanged.

What `--auto` will **not** do is claim a sign-off nobody gave. At an unattended checkpoint the
three derivable conditions get ticked — phase checkboxes `[x]`, automated verification passing,
counters reconciled — while **"Manual verification confirmed by human" stays `[ ]`** and the
phase is recorded as having closed unattended, naming the manual steps nobody performed. That
unticked box is the point: it is what keeps "ran unattended" and "a person approved this"
distinguishable months later, when the plan is the only witness.

Three gates still stop even under `--auto`, because none is a wait you can pre-authorize:
`create-project` never writes an Intent you have not confirmed, `create-design` never writes
`status: approved` on its own judgment, and `/wb:update-status` still presents a plan when a
`status:` value would change or move backward. Counter
reconciliation — arithmetic over checkboxes you already control — applies silently either way,
so you never have to remember to run it.

### Agents

Specialized agents for codebase analysis:

- **`codebase-locator`** - Find specific components and files
- **`codebase-analyzer`** - Analyze implementation details with file:line references
- **`pattern-finder`** - Find similar patterns and implementations
- **`product-behavior-analyzer`** - Analyze the codebase as user-visible behaviors and product capabilities
- **`research-validator`** - Validate research docs against the codebase (paths, snippets, behavioral claims)
- **`task-verifier`** - Verify task completion against requirements. Runs on Sonnet; `/wb:implement` upshifts it to Opus for a sensitive, hard-to-verify or wide-blast-radius task, and for the re-check after an escalation
- **`task-worker`** - Implement exactly one task from a plan's `tasks.md` under TDD, in fresh context

### Skills (auto-activated)

Background capabilities that Claude automatically invokes:

- **`adversarial-review`** - Assumes a change is broken and hunts for how: sizes its fan-out from what the diff touches, wraps the built-in `/code-review`, injects domain-expert lenses it lacks, and verifies every finding before reporting; serves any PR, branch or path, and writes a plan only for the current checkout
- **`adversarial-loop`** - Drives a change to reviewable: review, adjudicate, fix, re-verify until clean; serves only the current checkout's PR; if that PR exists, also flips to ready, waits on CI and `claude[bot]`, and replies until resolved
- **`reply-to-claude`** - Answers a `claude[bot]` review with a comment mapping one-to-one to its findings, stating what was fixed and what was rejected and why
- **`doc-adherence`** - Requires a claim about a plan document to come from a read in the current context, not from memory or a summary
- **`project-structure`** - Enforces document separation (research.md, design.md, tasks.md)
- **`mockup-iteration`** - Iterate on UI mockups with KEEP/REMOVE/CHANGE tracking
- **`tdd-discipline`** - Enforces RED-GREEN-REFACTOR cycle before writing production code
- **`verification-before-completion`** - Requires running verification before claiming work is done
- **`status-sync`** - Monitors for status drift and reminds to sync
- **`review-prep`** - Interactive code review walkthrough using tmux and nvim
- **`jira-context`** - Loads context from a Jira ticket's "Agents" section (hivemind bootstrap); runs standalone or inside `create-research`/`forge`
- **`research-validation`** - Validates research docs against the actual codebase (paths, snippets, behavioral claims)
- **`model-help`** - Recommends the Claude model + reasoning-effort for a task/handoff; also the gate-mode authority for the workflow commands
- **`tracer-bullet`** - Fires one cheap probe at the riskiest assumption before fanning out into speculative work
- **`touch-grass`** - Paces long-horizon research/audits across checkpointed segments with self-scheduled resumes
- **`fetch-issues`** - Triages open GitHub issues into per-issue, session-ready handoffs
- **`daily-digest`** - Morning "catch me up + plan my day" orchestrator across Jira, wb plans, git, and more. In Conductor, it also starts the Today items you pick and keeps its board current with `/wb:daily-digest refresh` and a background watch.
- **`clip`** - Runs an instruction, then copies the result to the clipboard (cross-platform) instead of printing it
- **`eli5-clip`** - Summarizes recent work as a warm, plain-language message for a non-technical reader and copies it to the clipboard, tailored to a named recipient
- **`pr-description`** - Drafts a short WBTE PR title and body from the branch, in the repository's PR template, and creates or updates the PR after you confirm
- **`wbte-dictionary`** - Makes a private copy of the ASD-STE100 approved-word dictionary from your own copy of the Issue 9 PDF

### Reference docs (`plugin/docs/reference/`)

Shipped, read at runtime, each the single authority for one rule. Skills link to them rather than
restating, so a rule changes in one place instead of drifting across copies.

- **`plan-intent.md`** - The plan's `## Intent` section: its shape, which stage writes what, the `(refines:)` marker, and the verdicts validation writes back
- **`branch-naming.md`** - What the working branch is called, and when to rename it
- **`journal-entries.md`** - Where a journal entry goes (newest at the top, never appended), its `(open)`/`(closed)` contract, and when it opens and closes
- **`code-review-integration.md`** - What Claude Code's built-in review commands provide, and which parts of that a skill may rely on
- **`review-ledger.md`** - The findings ledger a review loop appends to between rounds, and the thrash breaker computed from it
- **`remediation-plan.md`** - What a review round's remediation plan is: where it lives, how a consumer recognises one, the files it has and deliberately lacks, and how Step 8's placeholders resolve
- **`artifact-views.md`** - When and how a stage publishes a Conductor artifact view: the presence check, the gap line, page directories, the scripts, the template contract, and each view's schema and surface rule

### Hooks

- **SessionStart** - Session orientation, plan position, the journal/working-tree reconciliation, and after a compaction the reminder that summaries are paraphrase and the plan documents must be re-read (`hooks/wb-prime.sh`)
- **PostToolUse** - Lints markdown files after Write/Edit operations

## Plugin Structure

```
workbench/
├── .claude-plugin/
│   └── marketplace.json    # marketplace entry; "source": "./plugin"
├── plugin/                 # everything an installer receives
│   ├── .claude-plugin/
│   │   └── plugin.json
│   ├── skills/             # workflow stages (/wb:*) and background skills
│   ├── agents/             # specialized subagents
│   ├── hooks/              # event handlers
│   ├── scripts/            # lint, the guards, and `check` which runs them all
│   └── docs/reference/     # shipped, runtime-referenced docs
└── docs/                   # maintainer-facing; never shipped
```

**Local development points at `plugin/`, not the repository root:**

```bash
claude --plugin-dir /path/to/workbench/plugin
```

Pointing it at the root does not error — it silently serves the *installed* copy, so
working-tree changes are invisible.

### Reading the plugin's supporting files

Each stage reads its templates and prompts from the plugin directory, which sits outside your
project. Whether that read needs a grant depends on how the plugin is installed.

**Marketplace install — no grant needed.** A running stage may read its own plugin root under
`~/.claude/plugins/cache/`; measured 2026-09-15 in a headless `default`-mode session with
`permissions.blockReadsOutsideWorkingDirectories` forced on, where the same session's Bash
calls were gated and the four cache reads were not. A *bare* Read of that path from a session
with no stage running is still refused by the ordinary grant flow, which is why earlier probes
reported a denial.

**Development checkout via `--plugin-dir`, run from another directory — gated.** Interactive
sessions are prompted once (choose the persistent option and the grant covers every project);
headless sessions are denied and the stage stops, saying which file was refused. Either grant
the path in `permissions.allow`:

```json
{ "permissions": { "allow": ["Read(//Users/<you>/.claude/plugins/cache/**)"] } }
```

or pass the plugin directory as a working directory:

```bash
claude --plugin-dir /path/to/workbench/plugin --add-dir /path/to/workbench/plugin
```

`--add-dir` is the one to use for local development, where the plugin is your working tree
rather than the cache. Both work, and they target different things: `--add-dir` puts the path in
scope, the `allow` rule grants the read directly.

When the read is refused, a stage names the file it could not read and stops, rather than
improvising a document from a template it never saw. That is deliberate — see
`docs/claude-code-skills-guide.md` → House conventions.

## The plan's Intent

Every plan states what it is for before any file is written. `create-project` asks for a Goal,
two to four "Success looks like" statements, and the Non-goals, reads them back, and writes them
into the plan README's `## Intent` section once you confirm. Every later stage answers to it:

- `create-research` reports which statements its findings bear on, in `## Intent Coverage`.
- `create-design` refines each statement into metrics marked `(refines: S1)`, or defers it with
  a reason.
- `create-tasks` carries those metrics into the plan, each checked in a phase.
- `validate-execution` writes `→ PASS`, `→ FAIL` or `→ DEFERRED` back onto each statement.

A change to the Goal or the Non-goals needs your explicit approval and leaves a dated Amendments
line. Plans created before 3.2.0 have no Intent section, and no stage asks them for one. The rules
are in `plugin/docs/reference/plan-intent.md`.

Each stage also opens with one line saying what it needs from you. `/wb:help` collects them in
one table, and in a repository with an active plan it reports where the plan stands, what the
next stage needs, and what the previous one left undone.

## Where status lives

No external tracker. Nothing to install, nothing to initialize.

- **Checkbox state in `tasks.md` is the source of truth.** Flipping `- [ ]` to `- [x]` is the
  act of recording a task done.
- **Frontmatter counters are a derived cache** with exactly one writer, `/wb:update-status`.
  Drift between checkpoints is expected; `status-sync` surfaces it.
- **Git is the durable record** — one task, one commit, task ID in the message.
- **Questions, assumptions and decisions** live in the document that raises them, with local
  IDs (`Q1`, `A1`, `PD1`) and an explicit state.

Continuity across sessions comes from three artifacts with different lifetimes: a per-plan
`journal.md` whose entries **open when work starts** (so an abrupt kill leaves a correct open
entry rather than silence), a committed `.claude/wb/knowledge.md` of durable repository facts,
and handoffs for planned transfers. The session-start hook reports all three, reconciled against
the working tree — the repository is always the authority.

## Core Philosophy

- **Document, Don't Judge**: Research describes what EXISTS, not what should change
- **Explicit Barriers**: Synchronization points prevent rushing ahead
- **Dual Verification**: Automated (tests, CI) + Manual (UX, edge cases)
- **Zero Scope Creep**: Tasks only from plans - no ad-hoc additions, but implement what the task asks for *completely*
- **Status Lives in the Plan**: Checkboxes are truth, counters are a cache with one writer, git is the durable record

## Output discipline (optional opt-in)

The `/wb:*` commands already keep narration terse (act on barriers silently, emit a one-line completion summary instead of recapping the written document). To enforce the same discipline **globally** across all your Claude Code work — not just wb — add this to your own `~/.claude/CLAUDE.md` (user-wide) or a project `CLAUDE.md`:

```markdown
## Output Discipline
- Act on barriers/checkpoints silently; don't restate the plan between steps.
- After writing a file, don't reproduce its contents in chat — emit a one-line summary.
- Surface only blockers, decisions awaiting input, and errors.
```

The plugin cannot (and does not) write to your personal config — this rule is opt-in by design.

## wb Technical English (WBTE)

wb Technical English (WBTE) is the writing standard for everything the workbench writes for a
person to read: plan documents, handoffs, reports, PR descriptions, commit messages, and the
conversation. It gives short sentences, one instruction in each sentence, no semicolons, no
unexplained IDs, and exact values in place of vague phrases.

WBTE is adapted from the principles of ASD-STE100 Issue 9. ASD does not endorse it, and it is
not ASD-STE100 compliant. The plugin contains no text from the standard and no part of its
dictionary.

- **The rules** are in one file, `plugin/docs/reference/technical-english.md`. Every output
  template links to it.
- **The rule card** is a short summary of the rules. The session-start hook prints it on every
  startup, resume, and compaction.
- **PR descriptions and commit messages** stay short. `/wb:pr-description` drafts a PR title
  and body from the branch, and creates or updates the PR after you confirm.
- **Repository terms.** A repository can list its own technical nouns in
  `.claude/wb/technical-nouns.md`, one on each line. WBTE treats them as approved terms.
- **The optional dictionary.** Download the free ASD-STE100 Issue 9 PDF from ASD, then run
  `/wb:wbte-dictionary <path-to-the-pdf>`.
  - The command writes a private copy to `~/.claude/wb/wbte-dictionary.tsv`, outside every
    repository.
  - It needs `pdftotext` (poppler) or python3 with `pypdf`.
  - The plugin works without the copy.

| Variable | Effect |
| -------- | ------ |
| `WB_TECH_ENGLISH=0` | Do not print the rule card at session start |

## Development

### Scripts

```bash
./plugin/scripts/check          # Every gate, in one command — this is what CI runs
./plugin/scripts/shellcheck-gate # shellcheck over the plugin's own shell scripts

./plugin/scripts/lint           # Lint changed markdown
./plugin/scripts/lint --fix     # Auto-fix issues
./plugin/scripts/lint --all     # Lint every markdown file
./plugin/scripts/test-lint      # Contract tests for lint + lint-hook

./plugin/scripts/check-guards   # Find measurements whose failure reads as a clean result
./plugin/scripts/count          # A match count whose failure is distinguishable from zero
./plugin/scripts/test-guards    # Contract test for scripts/check-guards
./plugin/scripts/test-guards --generated  # ...plus the machine-generated mutation sweep
./plugin/scripts/test-quiet     # Contract test for scripts/quiet
./plugin/scripts/test-count     # Contract test for scripts/count
./plugin/scripts/test-phi-patterns  # Contract test for the PHI scrub patterns in daily-digest

./plugin/scripts/plan-view.py <plan-dir>  # Print a plan's dashboard JSON
./plugin/scripts/artifact-render.py <view> <json|-> --slug <s>  # Check a view's JSON and write its page
./plugin/scripts/test-plan-view  # Contract test for plan-view.py
./plugin/scripts/test-artifact-render  # Contract test for artifact-render.py
./plugin/scripts/test-gated-wording  # Contract test for the silence sentence in Conductor-gated paragraphs
./plugin/scripts/digest-state.py <init|board> <state-file>  # Keep the digest state file and print the board JSON
./plugin/scripts/test-digest-state  # Contract test for digest-state.py
```

`plugin/scripts/lib_mutate.py` is a library rather than a command: `test-guards --generated`
imports it to build the mutants. It is the only non-executable file in the directory.

`plugin/scripts/artifact-templates/` holds the view templates the renderer fills. The views need `python3` and a Conductor session, and a stage skips its view without them.

**Requirements**: `markdownlint-cli`, `shellcheck` and `python3`. `check` fails loudly and
names the install command when one is missing — a gate that silently skips is indistinguishable
from a gate that passed.

**Run `check` before a release.** It runs every gate listed under `check` in [plugin/scripts/README.md](plugin/scripts/README.md), does not stop at the first failure,
and is what `.github/workflows/checks.yml` invokes on push and on every pull request. The guards
shipped once with nothing invoking them, which is the same defect one level up: a check that never
runs and a check that always passes look identical from outside.

`scripts/count <regex> <file>` exists because `grep -c` prints `0` and exits 1 on no match, and
exits 2 while printing nothing on error — so captured in a command substitution, "nothing matched"
and "the command failed" are the same value. `count` puts the difference on the exit code: 0 means
the number on stdout is trustworthy including zero, 2 means it could not be taken. That makes
`n=$(count ... ) || handle` safe in a way the raw grep is not.

`lint-hook` is not run by hand — it is the PostToolUse hook body, wired in `plugin.json`, which
runs `lint --fix` on any markdown a Write or Edit touches.

`lint` never touches `vendor/`, `node_modules/`, `.git/`, `.context/`, `tmp/`, `.next/`,
`dist/` or `build/` at any depth, and honours a repository's `.wblintignore` or
`.markdownlintignore`. These apply on **every** route, including explicitly named files.
A path that is merely `.gitignore`d is still linted — wb's own plan directories live in one.

The `lint-hook` PostToolUse hook auto-fixes on `Write`/`Edit`, where the path is unambiguous,
and **reports without rewriting** on `Bash`, where it cannot tell a write from a read.

| Variable | Effect |
| -------- | ------ |
| `WB_LINT_HOOK=0` | Disable the hook entirely |
| `WB_LINT_FIX_ON_BASH=1` | Opt back into auto-fixing on the Bash route |

`check-guards` scans shipped shell and fenced `bash` blocks (`bash`, `sh`, `shell`, `zsh`) for six shapes whose failure is
indistinguishable from "nothing matched": a `grep -c` captured without a status guard, an unquoted
`--include` glob, a `for` over a glob with no existence test, an outward-facing action de-chained
from the one it depends on, a bash-only `PIPESTATUS` in a markdown fence, and a bare positional
token (`$1`, `$ARGUMENTS`) in a fence of a shipped `SKILL.md`, which the harness substitutes before
the block runs. Prose and tables are not scanned,
so a document may describe a bad pattern freely — a deliberate counter-example belongs in a `text`
fence rather than a `bash` one.

`scripts/test-guards` is its contract test, in three parts: a **136-case labelled corpus**
(`jq length fixtures/guard-corpus.json`), **16 scan-integrity checks** the corpus structurally
cannot cover, and **mutation survivability** — 25 single-line breaks planted in the checker, each
of which must be caught. The third part exists because an earlier suite reported 31/31 while four
of the checker's guards were each deletable with a one-line edit. A corpus proves the detectors
fire on what you thought of; mutation proves the corpus would notice if one stopped firing at
all.

`test-guards --generated` is the fourth part and runs separately, because it is slow and because
it is a **ratchet rather than a pass/fail bar**. `lib_mutate.py` walks the syntax tree and changes
one thing — a comparison, a boolean operator or constant, a dropped `not`, a `+`/`-` swap, an
integer constant, a regex, a deleted statement — which gives it no blind spot correlated with
the author's. It currently kills **426 of 488** (recorded in `fixtures/mutation-ratchet.json`).
It runs in CI on
every pull request; the count may not fall, and no survivor may go unwaived — a
newly surviving mutant has to be killed with a corpus case or waived in
`fixtures/mutation-waivers.json` **with an argument**. The 62 waived ones are genuinely equivalent
— deleted docstrings, a `^` on a pattern used with `re.match`, a branch unreachable from valid
shell — and each entry says why. Waivers are addressed by a key that carries no line number, so an
edit elsewhere in the file cannot silently unhook one; the sweep fails if a waiver ever stops
matching.

The author-written suite is worth exactly what an author's imagination is worth, which is the
point: it once reported 12/12 while an independent reviewer's 24 mutations produced 20 survivors.

`check-guards` and `test-guards` require **`python3`**. They were bash through three review rounds,
each of which patched real holes and opened comparable ones; measured on one corpus, the bash
version scored 89% with 50% mutation survivability against the rewrite's 97% and 87%.

`scripts/quiet <command>` wraps any command so a green run collapses to a checkmark plus the
runner's own summary line, while a failure dumps the full log. Exit codes pass through unchanged.

### Testing Changes

```bash
# Run with local plugin (--add-dir lets stages read their own templates)
claude --plugin-dir /path/to/this/repo/plugin --add-dir /path/to/this/repo/plugin

# Reload after changes (inside Claude Code)
/reload-plugins
```

## License

MIT
