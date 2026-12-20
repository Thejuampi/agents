# BMAD Ephemeral Build

Run the implementation and review portion of BMAD without generating task-report artifacts.

Read `full-flow.md` completely. Its durable/ephemeral state rules, memlog policy, shared contract, model assignments, and code-review/fix loop are authoritative.

Establish `{spec}` before stage 5:

- If the user supplied a spec or explicitly named an existing one, read it and every load-bearing companion completely, then bind their complete contract to in-memory `{spec}`.
- Otherwise inspect the request, relevant code, and project documentation, then create a compact self-contained implementation contract in memory with goal, current-state/code map, required behavior, design/architecture decisions, constraints, non-goals, acceptance checks, and required durable documentation.
- Ask only for a missing user decision that would materially change the result.

Inspect VCS status and retain pre-existing changed paths in memory. Then execute stages 5 through 7 of `full-flow.md`: Terra-high build followed by the Luna-high code-review/fix loop until a reviewer returns `[]`.

Do not run the source `bmad-build` launcher or rendered workflow. Do not create specs, reports, task deltas, snapshots, review JSON files, claims files, or other process artifacts. The only workflow-owned durable state is the curated architectural `.memlog.md` described by `full-flow.md`.
