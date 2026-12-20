# pstack in OpenCode

This adapter overrides Cursor-specific harness instructions in the copied pstack skills.
The upstream workflows and MIT attribution remain in this installation.

## Tool mapping

| Cursor | OpenCode |
| --- | --- |
| Task | subagent tool; agent "general" for workers, agent "explore" for readonly |
| resume / follow-up | subagent tool with sessionID for an existing agent, or spawn a new agent with the earlier result in the brief |
| AskQuestion | question tool |
| Grep, Glob | grep, glob tools |
| Read, Write, Edit | read, edit, write tools |
| Shell | shell tool (PowerShell on Windows) |
| Run another skill | skill tool with the skill ID |

## Subagent fields

| Cursor | OpenCode |
| --- | --- |
| subagent_type: "poteto-agent" | subagent tool, agent "general", with the kickoff line: `Read <path>/worker.md before anything else.` |
| readonly: true | agent "explore" (readonly); the brief also says "do not edit files" |
| readonly: false | agent "general" |
| run_in_background: true | Omit. Subagents run in background by default in OpenCode. |
| environment: "cloud" | No cloud agents in OpenCode. Use a worktree instead. |

## Models

No Cursor slugs exist in OpenCode. `inherit-parent` and `auto` mean the role runs on the session model, so omit the model. The `pstack-models.mdc` rule in `~/.cursor/rules/` is not read by OpenCode. For OpenCode, follow setup-pstack's steps and write the same role lines to `~/.config/opencode/pstack-models.md` — that file is loaded through the `instructions` array in `~/.config/opencode/opencode.jsonc`. If the rule is missing, use the skill's default. A role with no line keeps its default.

## Invoking skills

In OpenCode, skills are invoked as `@<skill-id>` in the prompt or by the model when advertised; the `/` menu lists commands, not skills. Preserve upstream invocation frontmatter (`disable-model-invocation`): such skills are absent from the model's list by design and appear in the `@` menu for explicit user invocation. Do not override it with `opencode/autoinvoke` metadata or add a same-named command shim to manufacture a slash entry; verify an install by opening the `@` menu in the real UI.

## Paths

The pstack skills for OpenCode live in `~/.config/opencode/skills` (the OpenCode global source) and in `<pstack>/skills` where `<pstack>` is `C:/Users/Juan/.codex/pstack-codex-0.15.51`. Repository skills go in `.agents/skills`; user skills go in `~/.agents/skills` or `~/.config/opencode/skills`. Resolve resources from the installation, not the discovery junction.

## Cursor-only features

OpenCode has no Cursor Automations, Bugbot, or cloud agents. When a step needs one, put one line in your reply, `Skipped in OpenCode: <step>. <reason>.`, then go on to the next step. Do not stop, ask, or retry.