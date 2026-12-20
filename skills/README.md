# Skills

Canonical OpenCode skill folders. This is the single source for skills on this
machine: `make install-opencode-global` copies them to
`~/.config/opencode/skills` (OpenCode global discovery), and
`make install-opencode` projects them into this repo's gitignored
`.opencode/skills/` for in-repo use.

Provenance:

- 59 pstack skills vendored from the local Codex port of upstream
  `cursor/plugins` pstack 0.15.51, MIT — see `PSTACK-LICENSE.txt`. The port's
  own tree stays in place for the Codex harness; these copies carry
  OpenCode-adapter headers and resolve resources relative to their own folder.
- `impeccable` is vendored from `pbakaus/impeccable` (version in its
  `SKILL.md` metadata), Apache-2.0 — see `impeccable/LICENSE`.
- Personal skills (`discount-screener-analysis`, `juan-mode`) reference this
  machine's local paths by design; they are personal configuration, not
  portable defaults.
- 7 personal skills formerly in `~/.agents/skills`: `bmad`,
  `codex-context-audit`, `discount-screener-analysis`, `grill-me`,
  `impeccable`, `juan-mode`, `show-me`.

Verify a live install after syncing:

```pwsh
pwsh -NoProfile -File skills/setup-pstack/scripts/verify-pstack.ps1
```

Invoke skills in OpenCode as `@<skill-id>`; the `/` menu lists commands, not
skills. Skills with upstream `disable-model-invocation: true` (for example
`reflect`) stay out of the model's list by design and appear in the `@` menu.
