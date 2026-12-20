#!/usr/bin/env python3
"""Render a curated BMAD workflow without requiring BMAD in the target repo."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import tomllib
from pathlib import Path
from typing import Any, Iterable

sys.dont_write_bytecode = True


class RenderError(ValueError):
    """Raised when a portable workflow cannot be rendered safely."""


_CONFIG_TOKEN = re.compile(r"\{\{config\.([A-Za-z0-9_.-]+)\}\}")
_SHORT_CONFIG_TOKEN = re.compile(r"\{\{\.([A-Za-z0-9_]+)\}\}")
_CUSTOM_TOKEN = re.compile(r"\{workflow\.([A-Za-z0-9_.-]+)\}")
_SNAPSHOT_TOKEN = re.compile(r"\[\[bmad-snapshot:([A-Za-z0-9_./-]+\.md)\]\]")


def load_toml(path: Path, *, required: bool = False) -> dict[str, Any]:
    if not path.exists():
        if required:
            raise RenderError(f"required TOML file not found: {path}")
        return {}
    if not path.is_file():
        raise RenderError(f"TOML layer is not a file: {path}")
    try:
        with path.open("rb") as stream:
            parsed = tomllib.load(stream)
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise RenderError(f"failed to load {path}: {error}") from error
    if not isinstance(parsed, dict):
        raise RenderError(f"TOML layer did not parse to a table: {path}")
    return parsed


def _merge(base: Any, override: Any) -> Any:
    if isinstance(base, dict) and isinstance(override, dict):
        result = dict(base)
        for key, value in override.items():
            result[key] = _merge(result[key], value) if key in result else value
        return result
    if isinstance(base, list) and isinstance(override, list):
        if base + override and all(isinstance(item, dict) for item in base + override):
            key = next(
                (
                    candidate
                    for candidate in ("id", "code")
                    if all(
                        isinstance(item.get(candidate), str) and item[candidate]
                        for item in base + override
                    )
                ),
                None,
            )
            if key:
                result = [dict(item) for item in base]
                positions = {item[key]: index for index, item in enumerate(result)}
                for item in override:
                    copied = dict(item)
                    if copied[key] in positions:
                        result[positions[copied[key]]] = copied
                    else:
                        positions[copied[key]] = len(result)
                        result.append(copied)
                return result
        return list(base) + list(override)
    return override


def merge_layers(layers: Iterable[dict[str, Any]]) -> dict[str, Any]:
    merged: dict[str, Any] = {}
    for layer in layers:
        merged = _merge(merged, layer)
    return merged


def _lookup(data: dict[str, Any], dotted_path: str, label: str) -> Any:
    current: Any = data
    for part in dotted_path.split("."):
        if not isinstance(current, dict) or part not in current:
            raise RenderError(f"missing {label} `{dotted_path}`")
        current = current[part]
    return current


def _find_values(data: Any, key: str, prefix: str = "") -> list[tuple[str, Any]]:
    matches: list[tuple[str, Any]] = []
    if not isinstance(data, dict):
        return matches
    for name, value in data.items():
        path = f"{prefix}.{name}" if prefix else name
        if name == key and not isinstance(value, (dict, list)):
            matches.append((path, value))
        matches.extend(_find_values(value, key, path))
    return matches


def _string(value: Any, label: str, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise RenderError(f"{label} must be a string")
    if not allow_empty and not value.strip():
        raise RenderError(f"{label} must not be empty")
    return value


def _resolve_path_tokens(value: Any, project_root: Path) -> Any:
    if isinstance(value, str):
        return value.replace("{project-root}", str(project_root))
    if isinstance(value, dict):
        return {
            key: _resolve_path_tokens(item, project_root) for key, item in value.items()
        }
    if isinstance(value, list):
        return [_resolve_path_tokens(item, project_root) for item in value]
    return value


def _format_list(items: list[Any], label: str) -> str:
    if not items:
        return "_None._"
    if all(isinstance(item, dict) for item in items):
        sections = []
        seen: set[str] = set()
        for index, item in enumerate(items):
            identifier = _string(item.get("id"), f"{label}[{index}].id")
            if identifier in seen:
                raise RenderError(f"duplicate customization id `{identifier}`")
            seen.add(identifier)
            instruction = _string(
                item.get("instruction", ""),
                f"{label}[{index}].instruction",
                allow_empty=True,
            )
            if not instruction.strip():
                continue
            name = _string(item.get("name", identifier), f"{label}[{index}].name")
            section = [f"#### {name} (`{identifier}`)"]
            when = item.get("when")
            if when:
                section.extend(
                    ["", f"Run only when: {_string(when, f'{label}[{index}].when')}"]
                )
            section.extend(["", instruction.strip()])
            sections.append("\n".join(section))
        return "\n\n".join(sections) if sections else "_None._"
    lines = []
    for index, item in enumerate(items):
        rendered = _string(item, f"{label}[{index}]")
        parts = rendered.splitlines() or [""]
        lines.append("- " + parts[0])
        lines.extend("  " + part for part in parts[1:])
    return "\n".join(lines)


def _format_custom(value: Any, label: str) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return _format_list(value, label)
    raise RenderError(f"{label} has unsupported type {type(value).__name__}")


def _load_sources(skill_dir: Path) -> dict[str, str]:
    sources: dict[str, str] = {}
    for candidate in sorted(skill_dir.rglob("*.md")):
        if candidate.name == "SKILL.md":
            continue
        resolved = candidate.resolve(strict=True)
        if not resolved.is_relative_to(skill_dir):
            raise RenderError(f"source escapes skill directory: {candidate}")
        name = candidate.relative_to(skill_dir).as_posix()
        try:
            sources[name] = resolved.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as error:
            raise RenderError(f"failed to read {resolved}: {error}") from error
    if "workflow.md" not in sources:
        raise RenderError(f"render entry is missing: {skill_dir / 'workflow.md'}")
    return sources


def _portable_config(
    project_root: Path,
    communication_language: str,
    document_output_language: str,
) -> dict[str, Any]:
    output = project_root / "_bmad-output"
    defaults: dict[str, Any] = {
        "core": {
            "project_name": project_root.name,
            "user_name": os.environ.get("USERNAME") or os.environ.get("USER") or "User",
            "communication_language": communication_language,
            "document_output_language": document_output_language,
            "output_folder": str(output),
        },
        "modules": {
            "bmm": {
                "planning_artifacts": str(output / "planning-artifacts"),
                "implementation_artifacts": str(output / "implementation-artifacts"),
                "project_knowledge": str(project_root / "docs"),
            }
        },
    }
    local = project_root / "_bmad"
    return _resolve_path_tokens(
        merge_layers(
            (
                defaults,
                load_toml(local / "config.toml"),
                load_toml(local / "config.user.toml"),
                load_toml(local / "custom" / "config.toml"),
                load_toml(local / "custom" / "config.user.toml"),
            )
        ),
        project_root,
    )


def _customization(
    project_root: Path, skill_dir: Path, router_root: Path
) -> dict[str, Any]:
    name = skill_dir.name
    return merge_layers(
        (
            load_toml(skill_dir / "customize.toml", required=True),
            load_toml(router_root / "custom" / f"{name}.toml"),
            load_toml(router_root / "custom" / f"{name}.user.toml"),
            load_toml(project_root / "_bmad" / "custom" / f"{name}.toml"),
            load_toml(project_root / "_bmad" / "custom" / f"{name}.user.toml"),
        )
    )


def _replacements(
    sources: dict[str, str],
    config: dict[str, Any],
    customization: dict[str, Any],
) -> tuple[dict[str, str], dict[str, Any]]:
    replacements: dict[str, str] = {}
    inputs: dict[str, Any] = {}
    for content in sources.values():
        for match in _SHORT_CONFIG_TOKEN.finditer(content):
            token, key = match.group(0), match.group(1)
            matches = _find_values(config, key)
            if not matches:
                raise RenderError(f"missing config value `{key}`")
            if len(matches) > 1:
                raise RenderError(f"ambiguous config value `{key}`")
            path, value = matches[0]
            replacements[token] = _string(value, f"config.{path}")
            inputs[f"config.{path}"] = value
        for match in _CONFIG_TOKEN.finditer(content):
            token, path = match.group(0), match.group(1)
            value = _lookup(config, path, "config value")
            replacements[token] = _string(value, f"config.{path}")
            inputs[f"config.{path}"] = value
        for match in _CUSTOM_TOKEN.finditer(content):
            token, relative = match.group(0), match.group(1)
            path = f"workflow.{relative}"
            value = _lookup(customization, path, "customization value")
            replacements[token] = _format_custom(value, f"customization.{path}")
            inputs[f"customization.{path}"] = value
    return replacements, inputs


def _render_sources(
    sources: dict[str, str], replacements: dict[str, str], destination: Path
) -> dict[str, str]:
    bound = {
        token: value.replace("{skill-root}", str(destination))
        if token.startswith("{workflow.")
        else value
        for token, value in replacements.items()
    }
    pattern = re.compile(
        "|".join(
            [
                *(re.escape(token) for token in sorted(bound, key=len, reverse=True)),
                _SNAPSHOT_TOKEN.pattern,
            ]
        )
    )

    def replace(match: re.Match[str]) -> str:
        token = match.group(0)
        if token in bound:
            return bound[token]
        snapshot = _SNAPSHOT_TOKEN.fullmatch(token)
        if snapshot is None:
            raise RenderError(f"unsupported token: {token}")
        target = snapshot.group(1)
        if target not in sources:
            raise RenderError(f"snapshot reference targets missing source: {target}")
        return str(destination / Path(target))

    return {name: pattern.sub(replace, content) for name, content in sources.items()}


def _cache_root() -> Path:
    parent = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".cache"))
    return parent / "Codex" / "bmad" / "render"


def _publish(destination: Path, rendered: dict[str, str], manifest: dict[str, Any]) -> None:
    manifest_text = (
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    )
    manifest_bytes = manifest_text.encode("utf-8")
    if destination.exists():
        existing = destination / "manifest.json"
        if not existing.is_file() or existing.read_bytes() != manifest_bytes:
            raise RenderError(f"cache collision or corruption at {destination}")
        expected_files = set(manifest["outputs"]) | {"manifest.json"}
        actual_files = {
            path.relative_to(destination).as_posix()
            for path in destination.rglob("*")
            if path.is_file()
        }
        if actual_files != expected_files:
            raise RenderError(f"cached workflow has unexpected or missing files: {destination}")
        for name, expected_hash in manifest["outputs"].items():
            actual_hash = hashlib.sha256((destination / name).read_bytes()).hexdigest()
            if actual_hash != expected_hash:
                raise RenderError(f"cached workflow is corrupt: {destination / name}")
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".staging-", dir=destination.parent))
    try:
        for name, content in rendered.items():
            target = staging / Path(name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content.encode("utf-8"))
        (staging / "manifest.json").write_bytes(manifest_bytes)
        try:
            staging.rename(destination)
        except FileExistsError:
            if not destination.exists():
                raise
        except OSError as error:
            # Some Windows installations expose LocalAppData through a volume
            # boundary even when both displayed paths share a drive letter.
            if getattr(error, "winerror", None) != 17 or destination.exists():
                raise
            shutil.copytree(staging, destination)
    finally:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)


def render(
    project_root: Path,
    skill_dir: Path,
    communication_language: str,
    document_output_language: str,
    *,
    router_root: Path | None = None,
) -> Path:
    project_root = project_root.resolve(strict=True)
    skill_dir = skill_dir.resolve(strict=True)
    if not project_root.is_dir() or not skill_dir.is_dir():
        raise RenderError("project root and skill must be directories")
    router_root = (
        router_root.resolve() if router_root else Path(__file__).resolve().parent.parent
    )
    sources = _load_sources(skill_dir)
    config = _portable_config(
        project_root, communication_language, document_output_language
    )
    customization = _customization(project_root, skill_dir, router_root)
    replacements, inputs = _replacements(sources, config, customization)

    source_hashes = {
        name: hashlib.sha256(content.encode("utf-8")).hexdigest()
        for name, content in sources.items()
    }
    identity = {
        "schema_version": 1,
        "project_root": str(project_root),
        "renderer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "skill": str(skill_dir),
        "sources": source_hashes,
        "resolved_values": inputs,
    }
    digest = hashlib.sha256(
        json.dumps(identity, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()[:20]
    root_hash = hashlib.sha256(str(project_root).encode("utf-8")).hexdigest()[:12]
    slug = (
        re.sub(r"[^a-z0-9]+", "-", project_root.name.lower()).strip("-")
        or "project"
    )
    destination = _cache_root() / skill_dir.name / f"{slug}-{root_hash}" / digest
    rendered = _render_sources(sources, replacements, destination)
    manifest = {
        **identity,
        "destination": str(destination),
        "outputs": {
            name: hashlib.sha256(content.encode("utf-8")).hexdigest()
            for name, content in rendered.items()
        },
    }
    _publish(destination, rendered, manifest)
    return destination / "workflow.md"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", required=True)
    parser.add_argument("--skill", required=True)
    parser.add_argument("--communication-language", required=True)
    parser.add_argument("--document-output-language", required=True)
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        entry = render(
            Path(args.project_root),
            Path(args.skill),
            args.communication_language,
            args.document_output_language,
        )
    except (OSError, UnicodeError, RenderError, ValueError) as error:
        sys.stdout.write(f"HALT: {error}\n")
        return 1
    sys.stdout.write(f"read and follow {entry}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
