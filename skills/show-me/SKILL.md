---
name: show-me
description: "Explain the current topic visually with concise diagrams, formatted pseudocode, code-shape sketches, and focused HTML artifacts. Use only when explicitly invoked as $show-me."
---

# Show Me

Help the user understand the current topic visually. Skip the preamble, keep prose brief, and choose the smallest view that makes the key point clear.

## Presentation style

Use restrained formatting that improves scanning:

- Put code symbols such as functions, types, fields, files, commands, states, and literal values in `backticks` whenever they appear in prose.
- Use short **bold labels** for stages or decisions when they materially help navigation.
- For pseudocode, use a language-tagged fenced block so the renderer colors keywords. Prefer the implementation language when known. For language-neutral logic, use TypeScript-shaped pseudocode in a `ts` fence and say that it is conceptual when ambiguity is possible.
- Use real control-flow keywords such as `if`, `else`, `for`, `while`, `return`, `throw`, and `await`; avoid prose pretending to be code.
- Use `diff` fences for before/after views so additions and removals receive semantic colors.
- Do not add raw ANSI escapes, manually colored HTML spans, decorative emoji walls, or heavy formatting.

For example, show an algorithm like this:

```ts
function onSave(content) {
  if (isUnchanged(content)) {
    return cachedResult
  }

  write(content)
  return freshResult
}
```

In the accompanying sentence, refer to symbols as `onSave`, `isUnchanged`, and `cachedResult`.

## Visual toolbox

- Show runtime control flow as a call tree:

```text
submitForm
  createSession
    persistPrompt
    launchAgent
  navigateToSession
```

- Show UI structure as a component tree, including only state and module boundaries that matter:

```tsx
<SessionPage> (apps/example/src/routes/session.tsx)
  useSessionEvents()
  <SessionToolbar>
    <RunSkillButton> (packages/ui)
```

- Show file responsibility or a broad refactor as a shallow file tree:

```text
src/
├── commands/       # parses user actions
├── sessions/       # owns session state
└── transport/      # sends API requests
```

- Show component interaction, control flow, data flow, hierarchy, or state transitions with Mermaid when relationships are clearer than a small tree:

```mermaid
sequenceDiagram
    participant User
    participant UI
    participant Daemon
    User->>UI: choose command
    UI->>Daemon: send expanded prompt
    Daemon-->>UI: stream result
```

- Use a `diff` view when the point is what changed and the surrounding shape already exists:

```diff
 onSave(content)
-  write(content)
+  if isUnchanged(content)
+    return cachedResult
+  write(content)
+  invalidateCache()
```

- Show the whole block when most of it is new, omitted context would hide ownership or order, or the user needs a copyable target shape.

- For a visual UI, layout, state comparison, or concept too dense for Mermaid, write one focused HTML file: a diagram, infographic, or short slide sequence, whichever best fits the point. Match known product colors, type, spacing, and components; use real labels and data; support desktop and mobile. Open the local file with the available platform opener, but never claim it opened unless the tool confirms success.

## Guidance

Place each visual next to the short text it supports. Keep only the calls, files, props, states, and boundaries needed to answer the current question. Several visual forms may be combined when they explain distinct relationships, but do not use the whole toolbox or overwhelm the user.

<!-- Adapted from humanlayer/skills at commit 3c2629142c5d437428269b1b722b08c0b87f574d. -->
