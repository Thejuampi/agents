# BMAD Full Delivery Flow

Run one decision-complete task through the following serial pipeline:

`PRD -> Sensei + Advisor review -> Spec -> Advisor review -> Build -> (code review -> fix-build)*`

The only parallel stage is the paired PRD review. Never run two writing agents at once. There is no arbitrary iteration cap on the final loop.

## Durable and ephemeral state

Keep the working PRD, reviewed spec, reviewer findings, build/fix reports, task deltas, repository snapshots, and verification transcripts in the orchestrator and agent messages. Never persist them as workflow files. In particular, do not create `SPEC.md`, `advisor-review.md`, `sensei-review.md`, `build-report.md`, `fix-report-*`, `code-review-*`, `task-delta-*`, `pre-build-state.md`, claims reports, or equivalent artifacts during this flow.

The flow may write:

- application code and tests;
- enduring product or architecture documentation required by the implementation;
- one append-only `.memlog.md` for adopted, load-bearing design and architecture decisions.

The memlog is the sole decision record unless the user explicitly requests another form. Enduring architecture documentation may be updated to describe the resulting structure, but do not generate separate ADRs or decision reports automatically.

At the start, read the matching existing `{project-root}\_bmad-output\specs\spec-{slug}\.memlog.md` once when present. If the task produces an eligible decision and no matching memlog exists, create only that folder and memlog with `py -3 "{shared-runtime}\memlog.py" init --workspace "<spec-folder>" --field "topic=<task topic>"`. The orchestrator is the memlog's single writer. Append only after a decision is adopted with `py -3 "{shared-runtime}\memlog.py" append --workspace "<spec-folder>" --type <decision|constraint|direction> --text "<decision and rationale>"`. If `py -3` is unavailable, retry once with `python`.

A memlog entry must state the decision and why it bends the design. Include an important trade-off when relevant. Record architectural constraints and later superseding decisions too; a superseding entry names the earlier choice it replaces without editing history. Do not log workflow events, validation verdicts, agent activity, findings, file lists, implementation status, test output, or routine code-level choices. If the task makes no important design or architecture decision, do not create or append to a memlog merely to show activity.

## Shared contract

- Carry the user's original goal and explicit constraints through every stage without silently narrowing them.
- Use one task, not epics, sprints, backlog, or story decomposition.
- Use the portable paths and defaults from the router. Never require or create `{project-root}\_bmad`.
- Preserve unrelated user changes. Before the build begins, inspect VCS status and retain the pre-existing changed paths in memory so later agents can distinguish the task delta from earlier work.
- Give every spawned agent a self-contained prompt. Use `fork_turns: "none"` so the requested model and reasoning settings are explicit and the child receives only the material its stage needs.
- Agents return concise structured handoffs to the orchestrator. They must not persist workflow reports or raw exploration logs.
- A missing required user decision, external dependency, or unrecoverable verification environment may pause the pipeline. Ordinary findings do not: feed them into the designated revision or fix stage and continue.

## 1. PRD

Draft a compact PRD in memory from the user's goal and relevant project evidence. It must define the problem/outcome, users or consumers, required capabilities, constraints, non-goals, and observable success. Use the reasoning discipline of the curated `bmad-prd` workflow, but do not run its artifact-writing steps. Ask the user only for a decision that would materially change the product. Bind `{prd}` to the in-memory text.

## 2. PRD review — Sensei and Advisor in parallel

Spawn both reviewers concurrently, then wait for both:

- `sensei`: custom agent `sensei`, model `gpt-5.6-sol`, reasoning effort `xhigh`, read-only.
- `advisor`: custom agent `advisor`, model `gpt-5.6-sol`, reasoning effort `xhigh`, read-only.

Give both the original goal, explicit constraints, and exact PRD text inline. For Advisor, also provide relevant project-document paths; it may read documentation but not application source.

Ask each for an evidence-based verdict and actionable findings returned only in its response. Synthesize them as follows:

- project-specific documented truth from Advisor wins a direct conflict;
- Sensei's general quality and durability findings stand unless contradicted by project truth or the user's explicit direction;
- incorporate every valid finding into the PRD before continuing, regardless of severity label;
- if a finding requires a product choice that cannot be derived safely, ask the user and then continue from the answer.

This is one paired review pass, not a separate review loop.

## 3. Spec

Distill the revised PRD and relevant project evidence into one self-contained implementation contract held in memory. Include the goal, current-state/code map, required behavior, design and architecture decisions, constraints, non-goals, acceptance checks, and any required enduring documentation. Preserve stable capability IDs from an existing matching memlog when available. Do not create `SPEC.md`, companions, or story breakdown. Bind `{spec}` to the in-memory text.

## 4. Spec review — Advisor only

Spawn custom agent `advisor` with model `gpt-5.6-sol`, reasoning effort `xhigh`, `fork_turns: "none"`, and read-only behavior. Provide the original goal, full `{spec}` and revised PRD inline, plus relevant project documentation. The Advisor must review documentation and the contract only; source-code verification belongs to the later code reviewer.

Keep its result in the response. Apply every valid finding to the in-memory spec before build. If a required resolution belongs to the user, ask once and continue after the answer. This is one review pass.

After the review is incorporated, append newly adopted, load-bearing design and architecture decisions to the memlog. Do not copy the whole spec into it.

## 5. Build — Terra high

Spawn one built-in `worker` with model `gpt-5.6-terra`, reasoning effort `high`, and `fork_turns: "none"`. It owns the application, test, and documentation files required by `{spec}` for this task. Tell it explicitly that it is not alone in the codebase, must preserve unrelated changes, and must adapt to existing work rather than reverting it.

Its prompt must require it to:

1. Read the complete inline `{spec}`.
2. Inspect the target codebase and implement the whole reviewed contract.
3. Add or update proportionate tests and documentation.
4. Run the relevant verification.
5. Return changed paths, verification results, incomplete or risky items, and any newly necessary architectural decision for the orchestrator to consider.

This worker performs implementation only. It must not create PRDs, specs, reports, task artifacts, or memlog entries; invoke skills; spawn subagents; or run its own review loop. Wait for it to finish before starting code review.

## 6. Code-review/fix loop — Luna high

Repeat the following two stages until the review returns no findings.

### 6A. Code review

Spawn a fresh built-in `default` agent with model `gpt-5.6-luna`, reasoning effort `high`, `fork_turns: "none"`, and a read-only review prompt. Give it:

- the original goal;
- the full inline `{spec}`;
- the preceding writer's response;
- the task's complete current change set and the remembered pre-build state;
- prior finding resolutions, if this is not the first pass.

Require it to review the complete cumulative task delta, not merely the latest fix. It must check correctness, regressions, edge cases, contract coverage, tests, and documentation. It must not edit files, invoke skills, or spawn subagents.

Its entire response is one JSON array. Each actionable finding contains `id`, `location`, `issue`, `evidence`, `recommended_fix`, and `verification`. It must not write the array to disk. Do not impose a minimum finding count; `[]` is the required clean result. Speculation without a concrete failure mode or contract gap is not a finding.

The orchestrator rejects duplicates and demonstrably false findings with recorded evidence. Every remaining finding enters 6B. If the normalized array is empty, exit the loop.

### 6B. Fix-build

Spawn one built-in `worker` with model `gpt-5.6-luna`, reasoning effort `high`, and `fork_turns: "none"`. Give it the reviewed spec, the complete normalized findings array, prior resolution evidence, and ownership of only the files needed to resolve those findings. Tell it that it is not alone in the codebase and must preserve unrelated work.

Require it to fix every valid finding, run focused verification plus any broader checks justified by the changes, and return a resolution per finding with evidence in its response only. It must not create reports or task artifacts, write the memlog, invoke skills, spawn subagents, or waive findings. If it proves a finding false, return the proof instead of making a cosmetic change.

After the fix agent finishes, return to 6A with a fresh Luna-high reviewer. Never stop merely because several iterations have run. Stop and ask the user only when the same unresolved issue requires a missing user decision or an external-state change.

## 7. Completion

After a reviewer returns `[]`, evaluate architectural decisions proposed during implementation and append only adopted, load-bearing ones to the memlog. Run the final relevant verification once against the cumulative result. Report the implemented outcome, changed paths, checks run, the durable memlog updates, and that the final Luna-high code-review gate was clean. Do not create a completion report file or claim completion if final checks fail or required work remains.
