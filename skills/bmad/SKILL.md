---
name: bmad
description: "Explicit portable router for Juan's curated BMAD workflows. Use only when invoked as $bmad."
---

# BMAD

Route an explicit `$bmad` invocation to Juan's curated BMAD workflow and run it against the current project without installing BMAD there.

## Invocation policy

- Run only because the user explicitly invoked `$bmad`. An ordinary mention of BMAD is not activation.
- The user's current instructions take precedence over this router and every routed workflow.
- Keep the source catalog and its shared runtime read-only unless the user explicitly asks to change them.

## Portable runtime contract

Resolve these paths once:

- `{router-root}`: the directory containing this `SKILL.md`.
- `{project-root}`: the current repository root; if there is no repository, the current working directory.
- `{catalog-root}`: `G:\dev\repos\discount_screener\.agents\skills`.
- `{shared-runtime}`: `G:\dev\repos\discount_screener\_bmad\scripts`.
- `{workflow-root}`: `{catalog-root}\bmad-<action>`.

The target project is a consumer of the workflow, not a BMAD installation:

- Never require, create, copy, or symlink `{project-root}\_bmad`.
- Never offer to install BMAD merely to run a curated workflow.
- Never substitute `discount_screener` as `{project-root}`. It hosts the catalog and shared runtime only.

### Artifact policy

- The full delivery flow and `build` route keep PRDs, specs, review findings, build/fix reports, task deltas, claims, snapshots, and other execution handoffs in agent messages only. Do not write them into the target repository.
- The only workflow-owned durable file in those routes is the task `.memlog.md`. Keep it append-only and limited to adopted, load-bearing product-design or architecture decisions, their reasons/trade-offs, architectural constraints, and later decisions that supersede them.
- The memlog is the decision record. Do not create an ADR, design-decision report, or duplicate decision ledger unless the user explicitly requests one.
- Do not put execution chronology, validation events, status, changed-file inventories, reviewer findings, verification output, or wrapper/process metadata in the memlog.
- Application code, tests, and enduring product or architecture documentation required by the change are normal implementation outputs. Architecture documentation may describe the current structure; keep decision rationale in the memlog.
- A stage explicitly requested as an artifact, such as `$bmad prd` or `$bmad spec`, may write that named deliverable. A standalone review returns findings in chat unless the user explicitly requests a file.

When a source workflow names `{project-root}\_bmad\scripts\<script>`, use `{shared-runtime}\<script>` instead while preserving `{project-root}` as the command's project argument. A missing target config is not a blocker. Use these portable defaults when the target has no applicable BMAD config:

- `project_name`: basename of `{project-root}`
- `user_name`: the user's known name, otherwise a neutral greeting
- `communication_language`: language of the current request
- `document_output_language`: language requested by the user, otherwise the current request's language
- `output_folder`: `{project-root}\_bmad-output`
- `planning_artifacts`: `{project-root}\_bmad-output\planning-artifacts`
- `implementation_artifacts`: `{project-root}\_bmad-output\implementation-artifacts`
- `project_knowledge`: `{project-root}\docs` when it exists, otherwise unset

The output defaults above exist for explicitly requested artifact-producing stages and the memlog. They do not authorize intermediate files in the full delivery flow or `build` route.

## Curated catalog

Only these workflows belong to the curated set:

- `help` -> `bmad-help`
- `brainstorm` or `brainstorming` -> `bmad-brainstorming`
- `build`, `implement`, `dev`, or `fix` -> `bmad-build`
- `customize` -> `bmad-customize`
- `party` or `party-mode` -> `bmad-party-mode`
- `prd` -> `bmad-prd`
- `review` -> `bmad-review`
- `spec` -> `bmad-spec`

If the invocation explicitly names one of those actions, route only to that workflow. `full`, `flow`, and `e2e` select the full delivery flow. Otherwise, a product or implementation request following `$bmad` selects the full delivery flow. If no match is clear, route to `help`.

Do not invoke or recommend BMAD workflows outside this curated set. If a routed workflow mentions another BMAD skill, treat it as unavailable and offer one of the selected workflows instead.

## Task model

- Default to one decision-complete task represented by one self-contained spec and implementation handoff.
- Do not introduce sprint, epic, backlog, or story-planning machinery unless the user explicitly requests it.
- In `bmad-spec`, do not offer or run story breakdown unless explicitly requested.
- In `bmad-build`, use the task/spec path. Legacy epic/story and sprint-status branches are compatibility paths only and must not be proposed for an ordinary task.

## Dispatch

Verify `{workflow-root}` exists and apply the bindings and overrides in this router. Continue in the same task; never ask the user to invoke the underlying `bmad-*` skill separately.

### Full delivery flow

Read `references/full-flow.md` completely and follow it. This orchestration owns stage order, in-memory PRD/spec content, agent and model selection, review gates, durable memlog decisions, and the final code-review/fix loop. Do not run the artifact-writing operations from the source PRD, spec, review, or build workflows during this flow.

### Build

Do not read or execute the repo-local `bmad-build` launcher or its rendered workflow: they create operational task artifacts. Read `references/ephemeral-build.md` completely and follow it instead.

### Help

The `bmad-help` source assumes an installed catalog in the target project; that data-source assumption is superseded here. Use this router's curated catalog as the authoritative inventory, inspect `{project-root}\_bmad-output` only if it exists, and use the routed skills' descriptions to recommend the next selected workflow. Never look for `{project-root}\_bmad\_config\bmad-help.csv`.

### Customize

The install preflight and every `{project-root}\_bmad\custom` destination in `bmad-customize\SKILL.md` are superseded here. Read that source for its discovery, schema, merge, authoring, and validation rules, but:

- discover customizable skills only within `{catalog-root}` and only within this curated set;
- write personal overrides to `{router-root}\custom\<skill-name>.user.toml`;
- merge source `customize.toml` -> global `.toml` -> global `.user.toml`;
- never create a target-local `_bmad` directory.

### Other curated workflows

Read the routed source `SKILL.md` completely and follow it with the portable runtime contract above. Resolve bare references from `{workflow-root}`. If a config/customization resolver cannot use a target-local config, continue with the source `customize.toml`, any matching global override under `{router-root}\custom`, and the portable defaults; do not halt solely because `{project-root}\_bmad` is absent.

Apply the artifact policy even when a source workflow requests additional process files. Only a deliverable explicitly named by the user and the curated architectural memlog may persist by default.

For `spec`, the source workflow's requirements to log validation events, wrapper-only drops, status, or other process metadata are superseded. Its memlog records only the design and architecture material allowed by this router's artifact policy.

For `customize`, write user-level overrides under `{router-root}\custom` rather than `{project-root}\_bmad\custom`. Do not modify a target repository unless the requested customization itself is a project artifact.
