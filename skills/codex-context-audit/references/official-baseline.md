# Official documentation baseline

Fetch current official documentation on every run. These links are starting points, not frozen policy:

- Customization overview: https://learn.chatgpt.com/docs/customization/overview
- Build skills: https://learn.chatgpt.com/docs/build-skills
- Configuration reference: https://learn.chatgpt.com/docs/config-file/config-reference
- Sample configuration: https://learn.chatgpt.com/docs/config-file/config-sample
- AGENTS.md guidance: https://learn.chatgpt.com/docs/agents-md
- MCP: https://learn.chatgpt.com/docs/extend/mcp

## Stable interpretation rules

- `AGENTS.md` is persistent guidance. Keep it small and limited to rules that should apply every time in its scope.
- Skills use progressive disclosure: catalog metadata is up front; full instructions and referenced resources load after selection.
- A large `SKILL.md` is not automatically a fresh-session problem. Its description and catalog presence are the relevant up-front costs.
- `agents/openai.yaml` can make a skill explicit-only with `policy.allow_implicit_invocation: false`.
- Supported configuration controls are safer than editing bundled or cached plugin files.
- MCP server instructions are model-visible server-wide guidance and deserve review alongside tool availability.
- A hard catalog cap changes discovery behavior; it does not remove the underlying source of context pressure.
- Current task history and cumulative token usage are different from fresh-session context and remaining active context.

If current official documentation contradicts any point above, follow the current official documentation and note the change in the audit.
