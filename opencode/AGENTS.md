# Rules (enforcement)

| Rule | Enforced by |
| --- | --- |
| Browser tools: denied by the `*` deny rule -> add `{ "action": "browser", "resource": "*", "effect": "allow" }` after the deny; config applies live, never tell the user to restart OpenCode | allow rule in `~/.config/opencode/opencode.jsonc`; `opencode` skill; `~/.agents/lessons.md` |
| pstack model rules: OpenCode reads `~/.config/opencode/AGENTS.md`, not `~/.cursor/rules/*.mdc` | `setup-pstack` skill; `~/.codex/pstack-codex-0.15.51/docs/harness/opencode.md` |
| pstack skills for OpenCode live in `~/.config/opencode/skills` (not the shared `~/.agents/skills`), with headers pointing at the OpenCode adapter in `~/.codex/pstack-codex-0.15.51/docs/harness/opencode.md`; `reflect` keeps `disable-model-invocation: true` by design: invoke it as `@reflect`, the `/` menu lists commands not skills | `scripts/verify-pstack.ps1` in the setup-pstack skill (single owner, adapter headers, invocation fields, command shims, models format); OpenCode adapter `docs/harness/opencode.md` |
| UI claims verified on the exact tab/session/location shown, never inferred from a default-location API result or a matching session title | judgment call: `principle-prove-it-works` identity rule (no script can establish which UI surface the user is looking at) |
| PDFs -> pypdf/pdfplumber; web research without browser -> curl; PowerShell -> temp scripts, not inline -c | `~/.agents/lessons.md` |
| Don't guess addresses, ranges, or names the user gave - ask or verify | judgment call |