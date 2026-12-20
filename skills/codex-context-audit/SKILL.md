---
name: codex-context-audit
description: "Explicit-only audit and cleanup of Codex context sources using current official guidance and observed local usage."
---

# Codex Context Audit

Audit context pressure in a Codex installation, recommend evidence-backed reductions, and apply only an explicitly approved cleanup plan.

## Invocation policy

- Run only when explicitly invoked as `$codex-context-audit`.
- The user's current instructions take precedence over this skill.
- Default to audit-only. Do not mutate configuration or files unless the user explicitly requests cleanup and approves the exact proposed actions.
- Never treat a fixed token cap as the default solution. Assess every source on its cost, purpose, observed use, and recoverability.

## Modes

- `$codex-context-audit` or `$codex-context-audit audit`: read-only inventory, measurements, findings, and recommendations.
- `$codex-context-audit cleanup`: audit first, then prepare an exact cleanup manifest. Stop for approval before changing anything.
- `$codex-context-audit apply`: apply only a manifest already reviewed in the current task or supplied by the user.
- `$codex-context-audit verify`: measure the post-cleanup state and compare it with the recorded baseline.

Accept a lookback such as `30 days`; default to 30 days. Respect any scope the user names. Otherwise inspect the user-level Codex setup and the current project.

## Official baseline

Before drawing conclusions, search and fetch the current official OpenAI documentation relevant to the installed surface. Use only `developers.openai.com`, `platform.openai.com`, and `learn.chatgpt.com`. At minimum verify the current guidance for:

- customization layers and keeping `AGENTS.md` small;
- skill progressive disclosure, discovery locations, explicit invocation policy, and per-skill enablement;
- `config.toml` keys relevant to skills, plugins, MCP, agents, instructions, and context;
- restart or reload requirements for changed settings.

Read `references/official-baseline.md` for the starting URLs and interpretation rules. Treat it as a route map, not a substitute for current documentation.

## Collect evidence

Resolve `{skill-root}` as this skill's directory and `{project-root}` as the current repository root, falling back to the current working directory.

Run the read-only collector:

- Windows: `py "{skill-root}/scripts/audit_context.py" --cwd "{project-root}" --days <days> --format json`
- macOS/Linux: `python3 "{skill-root}/scripts/audit_context.py" --cwd "{project-root}" --days <days> --format json`

If Python or `codex debug prompt-input` is unavailable, continue with manual read-only inspection and state which measurements are missing. Never install dependencies just to run the audit.

The collector must not be used to read or display secrets, prompt bodies, conversation text, or tool arguments. It reports metadata, aggregate counts, file sizes, and model-visible prompt character counts only.

## Interpret correctly

Separate the evidence into three classes:

1. **Persistent/up-front context:** global and applicable project guidance, active configuration instructions, host/plugin/app instructions, MCP server instructions, tool schemas, and skill catalog metadata.
2. **Progressively disclosed context:** full `SKILL.md`, references, assets, and scripts loaded only when selected. Do not count total skill-file bytes as fresh-session context.
3. **Conversation growth:** messages, tool results, retrieved files, images, and compaction state accumulated by the current task. Do not confuse cumulative billed input tokens with the active context window.

Label exact measurements as exact. Label character-to-token conversions as estimates. Prefer `codex debug prompt-input` and `/status` over inference when available.

## Decide case by case

For each candidate, assign one disposition and explain the evidence:

- **Keep:** regularly used or required, with proportionate context cost.
- **Keep explicit-only:** useful occasionally; set `policy.allow_implicit_invocation: false` when appropriate.
- **Move to a skill/reference:** reusable workflow or detailed guidance currently loaded persistently.
- **Scope locally:** useful only in a particular repository or directory.
- **Disable:** unused plugin, skill, MCP server, feature, or agent that remains easy to restore.
- **Archive:** obsolete custom material whose future value is uncertain.
- **Delete:** only for confirmed disposable material and only after explicit approval.
- **Leave unchanged:** insufficient evidence or negligible savings.

Use observed session history as evidence, not as proof that an item will never be needed. Highlight blind spots, such as tools used without a skill read or sessions outside the lookback window.

Do not recommend `skills.max_context_tokens` merely to force a smaller number. A cap can truncate discovery metadata and hide useful skills. Consider it only when the user explicitly wants that tradeoff after the underlying catalog has been curated.

## Cleanup protocol

Before any mutation, present a manifest containing:

- exact source path or config key;
- proposed action and rationale;
- estimated context benefit and confidence;
- behavior lost or changed;
- recovery method;
- whether a Codex restart or new task is required.

Wait for explicit approval of that manifest. Approval of the audit is not approval of cleanup.

When applying:

1. Re-read the affected files and detect changes since the audit.
2. Create a timestamped archive outside all Codex and `.agents` discovery roots, under `~/codex-context-archive/<timestamp>/` unless the user chooses another location.
3. Preserve relative paths and write a manifest with source, archived destination, size, SHA-256, and action.
4. Verify every archived copy and checksum before disabling, moving, or deleting its source.
5. Prefer supported configuration switches over destructive removal.
6. Preserve unrelated user changes and existing formatting.
7. Never edit system or plugin cache contents to disable a capability; use supported config or plugin controls.

## Verify

After cleanup:

1. Re-run the collector with the same scope and lookback.
2. Compare fresh-prompt characters, estimated prompt tokens, persistent instruction bytes, skill metadata, enabled plugins/MCP servers, and observed-use coverage.
3. Validate changed TOML and every changed skill.
4. Restart Codex when official guidance requires it, then measure from a new task. State that an already-open task retains its old context.
5. Report what changed, what stayed, measurable savings, remaining uncertainty, and exact recovery location.

Do not claim savings that were not measured after restart. If only static savings are available, call them projected.

## Report shape

Lead with the outcome. Keep the report compact:

1. baseline and active-context estimate;
2. largest attributable sources;
3. observed use over the lookback;
4. recommended dispositions with confidence;
5. cleanup manifest or verification delta, when requested.
