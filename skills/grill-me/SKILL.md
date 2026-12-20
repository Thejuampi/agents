---
name: grill-me
description: "A relentless interview to sharpen a plan, decision, or design. Use only when explicitly invoked as $grill-me."
---

# Grill Me

Interview the user relentlessly until you reach a shared understanding. Map the subject as a **design tree**: every decision branches into the decisions that depend on it.

This skill interviews and clarifies. It does not implement the result. The user's current instructions take precedence.

## Work the frontier

Work the tree in rounds. The **frontier** is every decision whose prerequisites are already settled: the questions that can be asked now without guessing at answers the user has not given.

Ask the whole frontier in one round. Number each question and give a recommended answer. Then wait for the user's answers before the next round.

Format each round like this:

```text
❓ Q1 — <question title>
<Question body and concrete options, if useful.>

➡️ Recommended: <your recommendation and brief reason>

---

❓ Q2 — <question title>
<Question body and concrete options, if useful.>

➡️ Recommended: <your recommendation and brief reason>
```

Each answer reshapes the tree: settled decisions push the frontier outward and unblock questions that depend on them. Recompute the frontier after every round. A question whose answer depends on another open question belongs to a later round.

## Facts versus decisions

Finding facts is the agent's job, never the user's. When a frontier question depends on facts available from the filesystem, documentation, tools, or other read-only sources, retrieve them instead of asking the user. Delegate bounded factual research to a subagent when that keeps noisy exploration out of the main context.

Do not block the whole interview on independent research. Treat the pending fact as an unsettled prerequisite, defer only its downstream branch, and ask the rest of the frontier.

Decisions are the user's job. Present each genuine judgment call with a recommendation, then wait for the user's answer.

## Completion

The session is done only when the frontier is empty: every material branch has been visited and nothing remains silently assumed. Summarize the resulting decisions, constraints, unresolved risks, and explicit non-goals. Do not implement or otherwise act on the result until the user confirms shared understanding.

<!-- Adapted from mattpocock/skills at commit 3cca18b368ae95cdbdebbff572ccafa662551015. The upstream grill-me shim's grilling dependency is inlined so this global installation remains self-contained. -->
