---
name: principle-sequence-verifiable-units
description: Use for multi-step changes, diagnostic workarounds, migrations and transitions from research through implementation to integration and delivery. Preserve accumulated requirements and verify each unit.
---


Read the [OpenCode adapter](C:/Users/Juan/.codex/pstack-codex-0.15.51/docs/harness/opencode.md) first. Resolve resources from `C:/Users/Juan/.codex/pstack-codex-0.15.51/skills/principle-sequence-verifiable-units/SKILL.md`.
# Sequence work into verifiable units

Order work as small units that each end in a state you can check, and do not advance until the current one is green.

In a sweep, migration, or run of similar edits, each unit is a bracket: known-good state, one change, run the check, proceed. Run the per-unit check even when a tool does the edits.

Deliver in the order that proves the work: the failing test first, then the fix. The subtraction before the reshape. The baseline before the treatment. Each commit lands on its own.

## Phase boundaries and temporary changes

At each transition, carry forward user constraints, later corrections, and previously demonstrated capabilities. Distinguish a deliberate change in scope from a narrower diagnostic setup. Check the delivered combination through the user's workflow.

When disabling a capability, record the failing condition, the change, and the check that permits restoration. Before handoff, restore it and rerun that check, or isolate the remaining incompatibility to the affected cases and report the impact. If the cause remains uncertain, say so. Keep temporary test defaults out of normal launch paths.

## Preserve capabilities during recovery

- Before reducing a capability to address a failure, reproduce the failure and compare ways to preserve the user's workflow. If a restriction is necessary, apply it only to the affected operation and verify that unrelated work can still proceed.
- Test what happens after a guard fires. Exercise a genuine failure and a legitimate lookalike. Check that the next useful action succeeds, completed work survives, and side effects occur only once. If safe recovery is impossible, report the blocker and preserve a resumable state.
- For each new limit, identify its source, the evidence for its value, its combined impact with existing limits, and when to reconsider it. Distinguish a measured resource constraint from a configurable default or a local workaround.
- Before replacing a model's native behavior, inspect its shipped template, defaults, supported controls and tool protocol. Verify that the integration honors the user's choices and explain any deliberate deviation.
- Preserve message authorship, user decisions and tool evidence during recovery. Keep system guidance separate from user messages. Verify the actual request after a retry, including the history and the actions still available.
