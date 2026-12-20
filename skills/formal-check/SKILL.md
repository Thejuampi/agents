---
name: formal-check
description: Evaluate repository invariants with a real formal verification tool. Use for formal-check, mathematical checks of concurrency or recovery, or bounded model checking of message loss and duplication.
---


pstack 0.15.51 for OpenCode. Read the [OpenCode adapter](~/.config/opencode/pstack-opencode-adapter.md) first (in this repo: `adapters/pstack-opencode.md`). Resolve resources relative to this file's folder.
# Formal check

Find existing project verification skills and models. Use
`/maintain-formal-verification-skill`
when they exist, or `/create-formal-verification-skill`
to select the most consequential promise and build its check from the source.

Write down the safety invariant, bounds, atomic steps, environmental assumptions,
and mapping to exact functions. Prefer small exhaustive TLA+/TLC models for event
ordering. Use code-level tools for arithmetic or parser properties when available.
Do not represent handwritten copies of Go functions as verification of Go itself.

Run the real checker and preserve raw output. Demonstrate failure on a broken
variant. Link that variant to an actual source mutation/test where practical.
Read each TLA+ result with [/statechart](../statechart/SKILL.md), replay every
counterexample against the source, and distinguish modeling errors from code bugs.
Generate a project-local verification skill with one rerun command, source hashes,
and the last confirmed sync commit. Record uncommitted source separately from HEAD.

Report verified properties, violated properties, assumptions and uncovered areas.
Do not substitute formal results for outstanding tests or release gates.
