---
name: principle-prove-it-works
description: "Apply after completing a task, before declaring done. Verify against the real artifact (run the feature, read the actual value, inspect the diff), not a proxy, self-report, or 'it compiles.'"
---


Read the [OpenCode adapter](~/.config/opencode/pstack-opencode-adapter.md) first (in this repo: `adapters/pstack-opencode.md`). Resolve resources relative to this file's folder.
# Prove It Works

Verify every output by checking the real thing directly: run the feature, read the actual value, inspect the diff. Proxies (file mtimes, self-reports, cached output, "it compiles") do not count. When a check fails, suspect the observation method before the system.

When the claim is about a UI or a specific session, verify that exact surface: same tab or window, same session, same location. A matching title or a result from a default location does not establish identity. If that exact surface is not reachable, report the check as unverified instead of substituting a proxy result.

Name the layer you actually verified: registered/discoverable, invocable in the real UI, or executed end to end. Evidence for one layer does not prove the next (API registration is not UI visibility; UI visibility is not execution on the configured model). Report the highest layer proven and mark higher layers unverified instead of upgrading the claim.

Script the check when you can. A deterministic script that reruns the comparison beats a one-time look. Keep its output where the human can see it, and commit it only when the trail must be auditable later.
