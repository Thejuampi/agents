#!/usr/bin/env python3
"""Read-only Codex context inventory and usage collector.

The collector intentionally emits metadata and aggregate counts only. It never
prints configuration values that may contain secrets, prompt bodies, session
messages, or tool arguments.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python < 3.11 fallback
    try:
        import tomli as tomllib  # type: ignore[no-redef]
    except ModuleNotFoundError as exc:  # pragma: no cover
        raise SystemExit("Python 3.11+ or the tomli package is required") from exc


FRONTMATTER_RE = re.compile(r"\A---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|\Z)", re.DOTALL)
SIMPLE_FIELD_RE = re.compile(r"^([A-Za-z0-9_-]+)\s*:\s*(.*?)\s*$")
POLICY_RE = re.compile(
    r"(?m)^\s*allow_implicit_invocation\s*:\s*(true|false)\s*(?:#.*)?$",
    re.IGNORECASE,
)
NESTED_TOOL_RE = re.compile(r"\btools\.([A-Za-z0-9_]+)\s*\(")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def estimate_tokens(characters: int) -> int:
    """Return a clearly labelled rough estimate, not a tokenizer result."""

    return math.ceil(characters / 4)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def unquote_scalar(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        return value[1:-1]
    return value


def parse_frontmatter(text: str) -> dict[str, str]:
    match = FRONTMATTER_RE.search(text)
    if not match:
        return {}
    result: dict[str, str] = {}
    for line in match.group(1).splitlines():
        field = SIMPLE_FIELD_RE.match(line)
        if field:
            result[field.group(1)] = unquote_scalar(field.group(2))
    return result


def parse_implicit_policy(skill_dir: Path) -> bool | None:
    metadata_path = skill_dir / "agents" / "openai.yaml"
    if not metadata_path.is_file():
        return None
    match = POLICY_RE.search(read_text(metadata_path))
    if not match:
        return None
    return match.group(1).lower() == "true"


def find_repo_root(cwd: Path) -> Path:
    try:
        completed = subprocess.run(
            ["git", "-C", str(cwd), "rev-parse", "--show-toplevel"],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        if completed.returncode == 0 and completed.stdout.strip():
            return Path(completed.stdout.strip()).resolve()
    except (OSError, subprocess.TimeoutExpired):
        pass

    current = cwd.resolve()
    for candidate in (current, *current.parents):
        if (candidate / ".git").exists():
            return candidate
    return current


def scoped_directories(cwd: Path, repo_root: Path) -> list[Path]:
    cwd = cwd.resolve()
    repo_root = repo_root.resolve()
    result: list[Path] = []
    current = cwd
    while True:
        result.append(current)
        if current == repo_root or current.parent == current:
            break
        current = current.parent
    return result


def load_toml(path: Path) -> tuple[dict[str, Any], str | None]:
    if not path.is_file():
        return {}, None
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle), None
    except (OSError, tomllib.TOMLDecodeError) as exc:
        return {}, f"{type(exc).__name__}: {exc}"


def instruction_record(path: Path, scope: str) -> dict[str, Any]:
    text = read_text(path)
    return {
        "path": str(path),
        "scope": scope,
        "bytes": path.stat().st_size,
        "characters": len(text),
        "estimated_tokens": estimate_tokens(len(text)),
    }


def collect_instruction_sources(
    codex_home: Path,
    scope_dirs: list[Path],
    user_config: dict[str, Any],
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    seen: set[Path] = set()

    candidates: list[tuple[Path, str]] = [
        (codex_home / "AGENTS.override.md", "user"),
        (codex_home / "AGENTS.md", "user"),
    ]
    for directory in reversed(scope_dirs):
        candidates.extend(
            [
                (directory / "AGENTS.override.md", "project"),
                (directory / "AGENTS.md", "project"),
            ]
        )

    fallback_names = user_config.get("project_doc_fallback_filenames", [])
    if isinstance(fallback_names, list):
        for directory in reversed(scope_dirs):
            for name in fallback_names:
                if isinstance(name, str) and name:
                    candidates.append((directory / name, "project-fallback"))

    for path, scope in candidates:
        try:
            resolved = path.resolve()
        except OSError:
            resolved = path
        if resolved in seen or not path.is_file():
            continue
        seen.add(resolved)
        records.append(instruction_record(path, scope))

    inline_keys = ("developer_instructions", "compact_prompt")
    for key in inline_keys:
        value = user_config.get(key)
        if isinstance(value, str) and value:
            records.append(
                {
                    "path": f"config.toml::{key}",
                    "scope": "user-config-inline",
                    "bytes": len(value.encode("utf-8")),
                    "characters": len(value),
                    "estimated_tokens": estimate_tokens(len(value)),
                }
            )

    for key in ("model_instructions_file", "experimental_compact_prompt_file"):
        value = user_config.get(key)
        if not isinstance(value, str) or not value:
            continue
        path = Path(value).expanduser()
        if not path.is_absolute():
            path = codex_home / path
        if path.is_file():
            records.append(instruction_record(path, f"user-config::{key}"))

    return records


def skill_record(path: Path, source: str, plugin_id: str | None = None) -> dict[str, Any]:
    text = read_text(path)
    metadata = parse_frontmatter(text)
    name = metadata.get("name") or path.parent.name
    description = metadata.get("description", "")
    metadata_chars = len(name) + len(description) + len(str(path)) + 16
    return {
        "name": name,
        "description_characters": len(description),
        "path": str(path),
        "source": source,
        "plugin_id": plugin_id,
        "valid_frontmatter": bool(metadata.get("name") and metadata.get("description")),
        "allow_implicit_invocation": parse_implicit_policy(path.parent),
        "skill_bytes": path.stat().st_size,
        "estimated_catalog_characters": metadata_chars,
        "estimated_catalog_tokens": estimate_tokens(metadata_chars),
        "observed_session_uses": 0,
    }


def add_skill_tree(
    output: list[dict[str, Any]],
    seen: set[Path],
    root: Path,
    source: str,
) -> None:
    if not root.is_dir():
        return
    for child in sorted(root.iterdir(), key=lambda item: item.name.lower()):
        if not child.is_dir():
            continue
        if child.name == ".system":
            add_skill_tree(output, seen, child, "system")
            continue
        skill_file = child / "SKILL.md"
        if not skill_file.is_file():
            continue
        resolved = skill_file.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        output.append(skill_record(skill_file, source))


def plugin_identity(cache_root: Path, skill_file: Path) -> str | None:
    try:
        parts = skill_file.relative_to(cache_root).parts
    except ValueError:
        return None
    if len(parts) < 2:
        return None
    marketplace, plugin_name = parts[0], parts[1]
    return f"{plugin_name}@{marketplace}"


def collect_skills(
    user_home: Path,
    codex_home: Path,
    scope_dirs: list[Path],
) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    seen: set[Path] = set()
    add_skill_tree(output, seen, user_home / ".agents" / "skills", "user")
    add_skill_tree(output, seen, codex_home / "skills", "codex-home")
    for directory in reversed(scope_dirs):
        add_skill_tree(output, seen, directory / ".agents" / "skills", "project")

    cache_root = codex_home / "plugins" / "cache"
    if cache_root.is_dir():
        for skill_file in cache_root.rglob("SKILL.md"):
            if "skills" not in skill_file.parts:
                continue
            resolved = skill_file.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            output.append(
                skill_record(
                    skill_file,
                    "plugin-cache",
                    plugin_identity(cache_root, skill_file),
                )
            )
    return output


def mark_configured_skill_candidates(
    skills: list[dict[str, Any]],
    config_summary: dict[str, Any],
) -> None:
    """Mark inventory entries that could be active under explicit config.

    Plugin caches may contain disabled plugins and multiple historical versions,
    so their presence on disk is not evidence that their metadata is injected.
    """

    configured_plugins = {
        item["id"]: item["enabled"] for item in config_summary.get("plugins", [])
    }
    for skill in skills:
        if skill["source"] == "plugin-cache":
            skill["configured_active_candidate"] = bool(
                configured_plugins.get(skill.get("plugin_id"), False)
            )
        else:
            skill["configured_active_candidate"] = True


def summarize_config(config: dict[str, Any], config_error: str | None) -> dict[str, Any]:
    plugin_table = config.get("plugins", {})
    plugins: list[dict[str, Any]] = []
    if isinstance(plugin_table, dict):
        for plugin_id, values in sorted(plugin_table.items()):
            enabled = values.get("enabled", True) if isinstance(values, dict) else True
            plugins.append({"id": plugin_id, "enabled": bool(enabled)})

    mcp_table = config.get("mcp_servers", {})
    mcp_servers: list[dict[str, Any]] = []
    if isinstance(mcp_table, dict):
        for name, values in sorted(mcp_table.items()):
            if not isinstance(values, dict):
                continue
            mcp_servers.append(
                {
                    "name": name,
                    "enabled": bool(values.get("enabled", True)),
                    "transport": "http" if "url" in values else "stdio",
                    "has_inline_instructions": bool(values.get("instructions")),
                    "has_environment": bool(values.get("env") or values.get("env_vars")),
                }
            )

    skill_table = config.get("skills", {})
    skill_overrides = []
    max_context_tokens = None
    if isinstance(skill_table, dict):
        max_context_tokens = skill_table.get("max_context_tokens")
        raw_overrides = skill_table.get("config", [])
        if isinstance(raw_overrides, list):
            for entry in raw_overrides:
                if isinstance(entry, dict):
                    skill_overrides.append(
                        {
                            "path": str(entry.get("path", "")),
                            "enabled": bool(entry.get("enabled", True)),
                        }
                    )

    features = config.get("features", {})
    explicit_features = {}
    if isinstance(features, dict):
        explicit_features = {
            str(key): value
            for key, value in sorted(features.items())
            if isinstance(value, bool)
        }

    return {
        "parse_error": config_error,
        "model": config.get("model"),
        "plugins": plugins,
        "mcp_servers": mcp_servers,
        "skill_overrides": skill_overrides,
        "skills_max_context_tokens": max_context_tokens,
        "explicit_feature_flags": explicit_features,
        "has_developer_instructions": bool(config.get("developer_instructions")),
        "has_model_instructions_file": bool(config.get("model_instructions_file")),
        "has_compact_prompt_override": bool(
            config.get("compact_prompt") or config.get("experimental_compact_prompt_file")
        ),
    }


def parse_json_stream(raw: str) -> list[dict[str, Any]]:
    raw = raw.strip()
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
        if isinstance(parsed, dict):
            return [parsed]
    except json.JSONDecodeError:
        pass

    result = []
    for line in raw.splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            result.append(item)
    return result


def analyze_prompt_objects(objects: Iterable[dict[str, Any]]) -> dict[str, Any]:
    role_chars: Counter[str] = Counter()
    sections: Counter[str] = Counter()
    context_window = None
    total_chars = 0
    available_skill_entries = 0

    section_markers = {
        "skills": "<skills_instructions>",
        "app_context": "<app-context>",
        "permissions": "<permissions",
        "apps": "<apps_instructions>",
        "plugins": "<plugins_instructions>",
        "recommended_plugins": "<recommended_plugins>",
        "environment": "<environment_context>",
        "collaboration": "<collaboration_mode>",
    }

    for item in objects:
        if item.get("type") == "event_msg":
            payload = item.get("payload", {})
            if payload.get("type") == "task_started":
                context_window = payload.get("model_context_window", context_window)
            continue
        if item.get("type") != "message":
            continue
        role = str(item.get("role", "unknown"))
        for content in item.get("content", []):
            if not isinstance(content, dict) or content.get("type") != "input_text":
                continue
            text = content.get("text", "")
            if not isinstance(text, str):
                continue
            count = len(text)
            total_chars += count
            role_chars[role] += count
            matched = False
            for section, marker in section_markers.items():
                if marker in text:
                    sections[section] += count
                    if section == "skills":
                        available_skill_entries += len(
                            re.findall(r"(?m)^- [^\n]+?: .+\(file: .+\)$", text)
                        )
                    matched = True
                    break
            if not matched:
                sections[f"other_{role}"] += count

    estimated = estimate_tokens(total_chars)
    return {
        "available": bool(total_chars),
        "model_visible_characters": total_chars,
        "estimated_tokens_at_4_chars_per_token": estimated,
        "model_context_window": context_window,
        "estimated_context_share_percent": (
            round(estimated * 100 / context_window, 2)
            if isinstance(context_window, int) and context_window > 0
            else None
        ),
        "characters_by_role": dict(sorted(role_chars.items())),
        "characters_by_section": dict(sorted(sections.items())),
        "available_skill_entries": available_skill_entries,
        "note": (
            "Character counts are exact for message text emitted by codex debug prompt-input. "
            "The token estimate is heuristic and excludes tool schemas and other host/model envelope data."
        ),
    }


def run_prompt_probe(cwd: Path) -> dict[str, Any]:
    executable = shutil.which("codex")
    if not executable:
        return {"available": False, "error": "codex executable not found"}
    try:
        completed = subprocess.run(
            [executable, "debug", "prompt-input", "context audit probe"],
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
            timeout=45,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": False, "error": f"{type(exc).__name__}: {exc}"}
    if completed.returncode != 0:
        error = completed.stderr.strip().splitlines()
        return {
            "available": False,
            "error": error[-1][:300] if error else f"exit code {completed.returncode}",
        }
    return analyze_prompt_objects(parse_json_stream(completed.stdout))


def iter_session_files(sessions_root: Path, cutoff: datetime) -> list[Path]:
    if not sessions_root.is_dir():
        return []
    result = []
    cutoff_timestamp = cutoff.timestamp()
    for path in sessions_root.rglob("*.jsonl"):
        try:
            if path.stat().st_mtime >= cutoff_timestamp:
                result.append(path)
        except OSError:
            continue
    return sorted(result)


def tool_names_from_call(name: str, call_input: str) -> list[str]:
    nested = NESTED_TOOL_RE.findall(call_input)
    return nested or ([name] if name else [])


def scan_sessions(
    sessions_root: Path,
    days: int,
    skills: list[dict[str, Any]],
) -> dict[str, Any]:
    cutoff = utc_now() - timedelta(days=days)
    files = iter_session_files(sessions_root, cutoff)
    unique_sessions: set[str] = set()
    tool_counts: Counter[str] = Counter()
    skill_sessions: dict[str, set[str]] = defaultdict(set)
    first_input_tokens: dict[str, int] = {}
    unreadable_lines = 0
    bytes_scanned = 0
    latest_context_window = None
    latest_context_timestamp = ""

    skill_patterns: list[tuple[str, tuple[str, ...]]] = []
    for skill in skills:
        path = str(skill["path"])
        variants = {path, path.replace("\\", "/"), path.replace("\\", "\\\\")}
        skill_patterns.append((path, tuple(variant.lower() for variant in variants)))

    for file_path in files:
        try:
            bytes_scanned += file_path.stat().st_size
        except OSError:
            pass
        session_id = file_path.stem
        try:
            handle = file_path.open("r", encoding="utf-8", errors="replace")
        except OSError:
            continue
        with handle:
            for raw_line in handle:
                if not any(
                    marker in raw_line
                    for marker in ('"session_meta"', '"response_item"', '"token_count"')
                ):
                    continue
                try:
                    record = json.loads(raw_line)
                except json.JSONDecodeError:
                    unreadable_lines += 1
                    continue
                record_type = record.get("type")
                payload = record.get("payload", {})
                if record_type == "session_meta":
                    session_id = str(
                        payload.get("session_id") or payload.get("id") or session_id
                    )
                    unique_sessions.add(session_id)
                    continue
                if record_type == "event_msg" and payload.get("type") == "token_count":
                    info = payload.get("info") or {}
                    last = info.get("last_token_usage") or {}
                    value = last.get("input_tokens")
                    if isinstance(value, int) and session_id not in first_input_tokens:
                        first_input_tokens[session_id] = value
                    window = info.get("model_context_window")
                    timestamp = str(record.get("timestamp", ""))
                    if isinstance(window, int) and timestamp >= latest_context_timestamp:
                        latest_context_window = window
                        latest_context_timestamp = timestamp
                    continue
                if record_type != "response_item":
                    continue
                if payload.get("type") not in {"custom_tool_call", "function_call"}:
                    continue
                name = str(payload.get("name", ""))
                call_input = payload.get("input", "")
                if not isinstance(call_input, str):
                    call_input = json.dumps(call_input, ensure_ascii=False)
                for tool_name in tool_names_from_call(name, call_input):
                    tool_counts[tool_name] += 1
                lowered = call_input.lower()
                for skill_path, variants in skill_patterns:
                    if any(variant in lowered for variant in variants):
                        skill_sessions[skill_path].add(session_id)

    for skill in skills:
        skill["observed_session_uses"] = len(skill_sessions.get(str(skill["path"]), set()))

    first_values = list(first_input_tokens.values())
    return {
        "lookback_days": days,
        "session_files_scanned": len(files),
        "unique_sessions": len(unique_sessions),
        "bytes_scanned": bytes_scanned,
        "unreadable_json_lines": unreadable_lines,
        "latest_model_context_window": latest_context_window,
        "observed_first_turn_input_tokens": {
            "count": len(first_values),
            "minimum": min(first_values) if first_values else None,
            "maximum": max(first_values) if first_values else None,
            "average": round(sum(first_values) / len(first_values), 1) if first_values else None,
        },
        "tool_calls": dict(tool_counts.most_common()),
    }


def build_review_candidates(report: dict[str, Any]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    days = report["session_history"]["lookback_days"]

    for source in report["instruction_sources"]:
        if source["characters"] >= 4000:
            candidates.append(
                {
                    "kind": "persistent-guidance",
                    "target": source["path"],
                    "signal": f"{source['characters']} persistent characters",
                    "suggestion": "Review whether detailed workflow material belongs in an explicit skill or nearer project scope.",
                    "confidence": "medium",
                }
            )

    local_sources = {"user", "codex-home", "project"}
    for skill in report["skills"]:
        if skill["source"] != "plugin-cache" and not skill["valid_frontmatter"]:
            candidates.append(
                {
                    "kind": "invalid-skill-metadata",
                    "target": skill["path"],
                    "signal": "Missing valid name or description frontmatter",
                    "suggestion": "Repair metadata or archive the skill if obsolete.",
                    "confidence": "high",
                }
            )
        if (
            skill["source"] in local_sources
            and skill["observed_session_uses"] == 0
            and skill["allow_implicit_invocation"] is not False
        ):
            candidates.append(
                {
                    "kind": "unused-implicit-skill",
                    "target": skill["path"],
                    "signal": f"No observed reads in {days} days; implicit invocation not disabled",
                    "suggestion": "Review for explicit-only policy, narrower scope, disablement, or archive.",
                    "confidence": "low",
                }
            )

    by_name: dict[str, list[str]] = defaultdict(list)
    for skill in report["skills"]:
        if skill["source"] == "plugin-cache":
            continue
        by_name[str(skill["name"])].append(str(skill["path"]))
    for name, paths in by_name.items():
        if len(paths) > 1:
            candidates.append(
                {
                    "kind": "duplicate-skill-name",
                    "target": name,
                    "signal": f"{len(paths)} discovered definitions",
                    "suggestion": "Confirm precedence and remove accidental duplicates.",
                    "confidence": "medium",
                }
            )

    config = report["config"]
    if config.get("skills_max_context_tokens") is not None:
        candidates.append(
            {
                "kind": "skill-catalog-cap",
                "target": "skills.max_context_tokens",
                "signal": f"Configured as {config['skills_max_context_tokens']}",
                "suggestion": "Verify the cap is intentional after catalog curation; it may truncate discovery metadata.",
                "confidence": "high",
            }
        )

    for override in config.get("skill_overrides", []):
        path = Path(override["path"]).expanduser()
        if override["path"] and not path.exists():
            candidates.append(
                {
                    "kind": "stale-skill-override",
                    "target": override["path"],
                    "signal": "Configured path does not exist",
                    "suggestion": "Remove the stale override after confirming it is no longer needed.",
                    "confidence": "high",
                }
            )

    return candidates


def create_report(args: argparse.Namespace) -> dict[str, Any]:
    user_home = Path(args.user_home).expanduser().resolve() if args.user_home else Path.home().resolve()
    codex_home = (
        Path(args.codex_home).expanduser().resolve()
        if args.codex_home
        else Path(os.environ.get("CODEX_HOME", user_home / ".codex")).expanduser().resolve()
    )
    cwd = Path(args.cwd).expanduser().resolve() if args.cwd else Path.cwd().resolve()
    repo_root = find_repo_root(cwd)
    scope_dirs = scoped_directories(cwd, repo_root)
    config_path = codex_home / "config.toml"
    user_config, config_error = load_toml(config_path)
    config_summary = summarize_config(user_config, config_error)
    instruction_sources = collect_instruction_sources(codex_home, scope_dirs, user_config)
    skills = collect_skills(user_home, codex_home, scope_dirs)
    mark_configured_skill_candidates(skills, config_summary)

    prompt_probe = (
        run_prompt_probe(cwd)
        if not args.no_prompt_probe
        else {"available": False, "error": "disabled by flag"}
    )
    session_history = scan_sessions(codex_home / "sessions", args.days, skills)
    if (
        prompt_probe.get("available")
        and not prompt_probe.get("model_context_window")
        and isinstance(session_history.get("latest_model_context_window"), int)
    ):
        context_window = session_history["latest_model_context_window"]
        prompt_probe["model_context_window"] = context_window
        prompt_probe["estimated_context_share_percent"] = round(
            prompt_probe["estimated_tokens_at_4_chars_per_token"] * 100 / context_window,
            2,
        )

    report: dict[str, Any] = {
        "schema_version": 1,
        "generated_at": utc_now().isoformat(),
        "read_only": True,
        "platform": platform.platform(),
        "paths": {
            "user_home": str(user_home),
            "codex_home": str(codex_home),
            "cwd": str(cwd),
            "project_root": str(repo_root),
            "config": str(config_path),
        },
        "config": config_summary,
        "instruction_sources": instruction_sources,
        "skills": skills,
        "fresh_prompt_probe": prompt_probe,
        "session_history": session_history,
    }
    report["summary"] = summarize_report(report)
    report["review_candidates"] = build_review_candidates(report)
    return report


def summarize_report(report: dict[str, Any]) -> dict[str, Any]:
    skills = report["skills"]
    by_source = Counter(str(skill["source"]) for skill in skills)
    configured_candidates = [skill for skill in skills if skill["configured_active_candidate"]]
    explicit_only = sum(skill["allow_implicit_invocation"] is False for skill in skills)
    observed = sum(skill["observed_session_uses"] > 0 for skill in skills)
    instructions = report["instruction_sources"]
    plugins = report["config"]["plugins"]
    mcp = report["config"]["mcp_servers"]
    return {
        "persistent_instruction_characters": sum(item["characters"] for item in instructions),
        "persistent_instruction_estimated_tokens": sum(item["estimated_tokens"] for item in instructions),
        "skill_count": len(skills),
        "configured_active_skill_candidates": len(configured_candidates),
        "skills_by_source": dict(sorted(by_source.items())),
        "potential_inventory_catalog_characters": sum(item["estimated_catalog_characters"] for item in skills),
        "potential_inventory_catalog_tokens": sum(item["estimated_catalog_tokens"] for item in skills),
        "explicit_only_skill_count": explicit_only,
        "skills_observed_in_lookback": observed,
        "configured_enabled_plugins": sum(item["enabled"] for item in plugins),
        "configured_disabled_plugins": sum(not item["enabled"] for item in plugins),
        "configured_enabled_mcp_servers": sum(item["enabled"] for item in mcp),
        "configured_disabled_mcp_servers": sum(not item["enabled"] for item in mcp),
    }


def markdown_table(headers: list[str], rows: list[list[Any]]) -> list[str]:
    if not rows:
        return ["_None._"]
    output = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        values = [str(value).replace("|", "\\|").replace("\n", " ") for value in row]
        output.append("| " + " | ".join(values) + " |")
    return output


def render_markdown(report: dict[str, Any], top: int) -> str:
    summary = report["summary"]
    probe = report["fresh_prompt_probe"]
    lines = [
        "# Codex context audit",
        "",
        f"Generated: `{report['generated_at']}`",
        f"Scope: `{report['paths']['project_root']}`",
        (
            f"Lookback: {report['session_history']['lookback_days']} days across "
            f"{report['session_history']['session_files_scanned']} rollout files and "
            f"{report['session_history']['unique_sessions']} root session IDs."
        ),
        "",
        "## Baseline",
        "",
    ]
    if probe.get("available"):
        lines.extend(
            markdown_table(
                ["Metric", "Value"],
                [
                    ["Debug prompt message characters", probe["model_visible_characters"]],
                    ["Heuristic tokens for captured message text", probe["estimated_tokens_at_4_chars_per_token"]],
                    ["Model context window", probe.get("model_context_window")],
                    [
                        "Heuristic captured-text share",
                        (
                            f"{probe['estimated_context_share_percent']}%"
                            if probe.get("estimated_context_share_percent") is not None
                            else "unavailable"
                        ),
                    ],
                    ["Exact skills section characters", probe.get("characters_by_section", {}).get("skills", 0)],
                    ["Available skill entries in debug prompt", probe.get("available_skill_entries", 0)],
                    ["Persistent guidance characters", summary["persistent_instruction_characters"]],
                    [
                        "Observed first-turn input tokens (min / avg / max)",
                        (
                            f"{report['session_history']['observed_first_turn_input_tokens']['minimum']} / "
                            f"{report['session_history']['observed_first_turn_input_tokens']['average']} / "
                            f"{report['session_history']['observed_first_turn_input_tokens']['maximum']}"
                        ),
                    ],
                ],
            )
        )
        lines.extend(
            [
                "",
                "The debug message character count is exact, but it excludes tool schemas and other host/model envelope data. The token conversion is only a four-characters-per-token heuristic.",
            ]
        )
    else:
        lines.append(f"Prompt probe unavailable: {probe.get('error', 'unknown error')}")

    lines.extend(["", "## Persistent guidance", ""])
    rows = [
        [item["scope"], item["characters"], item["estimated_tokens"], item["path"]]
        for item in sorted(report["instruction_sources"], key=lambda value: value["characters"], reverse=True)
    ]
    lines.extend(markdown_table(["Scope", "Characters", "Est. tokens", "Path"], rows[:top]))

    lines.extend(["", "## Skills", ""])
    lines.extend(
        markdown_table(
            ["Metric", "Value"],
            [
                ["Discovered", summary["skill_count"]],
                ["Configured active candidates", summary["configured_active_skill_candidates"]],
                ["Explicit-only", summary["explicit_only_skill_count"]],
                ["Referenced in lookback", summary["skills_observed_in_lookback"]],
                ["By source", json.dumps(summary["skills_by_source"], sort_keys=True)],
            ],
        )
    )
    local_skills = [
        skill for skill in report["skills"] if skill["source"] in {"user", "codex-home", "project"}
    ]
    local_skills.sort(key=lambda value: (value["observed_session_uses"], value["name"]))
    lines.extend(["", "### Local skills", ""])
    lines.extend(
        markdown_table(
            ["Name", "Source", "Explicit-only", "Referenced sessions", "Path"],
            [
                [
                    skill["name"],
                    skill["source"],
                    skill["allow_implicit_invocation"] is False,
                    skill["observed_session_uses"],
                    skill["path"],
                ]
                for skill in local_skills[:top]
            ],
        )
    )

    lines.extend(["", "## Enabled surfaces", ""])
    enabled_plugins = [item["id"] for item in report["config"]["plugins"] if item["enabled"]]
    enabled_mcp = [item["name"] for item in report["config"]["mcp_servers"] if item["enabled"]]
    lines.append(f"Enabled plugins ({len(enabled_plugins)}): " + (", ".join(enabled_plugins) or "none"))
    lines.append(f"Enabled MCP servers ({len(enabled_mcp)}): " + (", ".join(enabled_mcp) or "none"))

    lines.extend(["", "## Observed tool calls", ""])
    tool_rows = list(report["session_history"]["tool_calls"].items())[:top]
    lines.extend(markdown_table(["Tool", "Calls"], [[name, count] for name, count in tool_rows]))

    lines.extend(["", "## Review candidates", ""])
    candidates = report["review_candidates"][:top]
    if not candidates:
        lines.append("_No heuristic candidates._")
    else:
        for candidate in candidates:
            lines.append(
                f"- **{candidate['kind']}** - `{candidate['target']}`: {candidate['signal']}. "
                f"{candidate['suggestion']} Confidence: {candidate['confidence']}."
            )

    lines.extend(
        [
            "",
            "## Guardrails",
            "",
            "- This collection was read-only.",
            "- Zero observed references are a review signal, not proof that an item is unnecessary.",
            "- Full skill bytes are not counted as fresh-session context; skills are progressively disclosed.",
            "- Plugin-cache inventory includes inactive and historical cache entries; the exact debug skills section is the stronger up-front signal.",
            "- No cleanup action is authorized by this report.",
        ]
    )
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cwd", help="Project/current working directory to audit")
    parser.add_argument("--user-home", help="Override the user home directory")
    parser.add_argument("--codex-home", help="Override CODEX_HOME")
    parser.add_argument("--days", type=int, default=30, help="Session lookback in days (default: 30)")
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    parser.add_argument("--output", help="Optional output file; stdout when omitted")
    parser.add_argument("--top", type=int, default=20, help="Rows per Markdown section")
    parser.add_argument("--no-prompt-probe", action="store_true", help="Skip codex debug prompt-input")
    args = parser.parse_args(argv)
    if args.days <= 0:
        parser.error("--days must be positive")
    if args.top <= 0:
        parser.error("--top must be positive")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    report = create_report(args)
    if args.format == "json":
        rendered = json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    else:
        rendered = render_markdown(report, args.top)

    if args.output:
        output_path = Path(args.output).expanduser()
        output_path.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
