from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).resolve().parents[1] / "audit_context.py"
SPEC = importlib.util.spec_from_file_location("audit_context", MODULE_PATH)
assert SPEC and SPEC.loader
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


class AuditContextTests(unittest.TestCase):
    def test_frontmatter_and_policy(self) -> None:
        text = '---\nname: sample\ndescription: "A small skill."\n---\n\nBody\n'
        self.assertEqual(
            audit.parse_frontmatter(text),
            {"name": "sample", "description": "A small skill."},
        )
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "agents").mkdir()
            (root / "agents" / "openai.yaml").write_text(
                "policy:\n  allow_implicit_invocation: false\n",
                encoding="utf-8",
            )
            self.assertIs(audit.parse_implicit_policy(root), False)

    def test_prompt_analysis_counts_without_exposing_content(self) -> None:
        objects = [
            {
                "type": "message",
                "role": "developer",
                "content": [{"type": "input_text", "text": "<skills_instructions>abc"}],
            },
            {
                "type": "event_msg",
                "payload": {"type": "task_started", "model_context_window": 1000},
            },
        ]
        result = audit.analyze_prompt_objects(objects)
        self.assertEqual(result["model_visible_characters"], 24)
        self.assertEqual(result["characters_by_section"]["skills"], 24)
        self.assertEqual(result["model_context_window"], 1000)

    def test_session_scan_aggregates_tool_and_skill_use(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sessions = root / "sessions"
            sessions.mkdir()
            skill_file = root / "skills" / "sample" / "SKILL.md"
            skill_file.parent.mkdir(parents=True)
            skill_file.write_text(
                "---\nname: sample\ndescription: sample\n---\n",
                encoding="utf-8",
            )
            skills = [audit.skill_record(skill_file, "user")]
            records = [
                {"type": "session_meta", "payload": {"session_id": "session-1"}},
                {
                    "type": "response_item",
                    "payload": {
                        "type": "custom_tool_call",
                        "name": "exec",
                        "input": f'const r = await tools.exec_command({{"cmd":"read {skill_file}"}});',
                    },
                },
                {
                    "type": "event_msg",
                    "payload": {
                        "type": "token_count",
                        "info": {"last_token_usage": {"input_tokens": 1234}},
                    },
                },
            ]
            session_file = sessions / "rollout.jsonl"
            session_file.write_text(
                "".join(json.dumps(record) + "\n" for record in records),
                encoding="utf-8",
            )
            result = audit.scan_sessions(sessions, 30, skills)
            self.assertEqual(result["unique_sessions"], 1)
            self.assertEqual(result["tool_calls"]["exec_command"], 1)
            self.assertEqual(skills[0]["observed_session_uses"], 1)
            self.assertEqual(
                result["observed_first_turn_input_tokens"]["minimum"],
                1234,
            )

    def test_config_summary_redacts_values(self) -> None:
        config = {
            "plugins": {"example@market": {"enabled": True}},
            "mcp_servers": {
                "secret-service": {
                    "command": "server",
                    "env": {"API_TOKEN": "do-not-print"},
                }
            },
        }
        result = audit.summarize_config(config, None)
        serialized = json.dumps(result)
        self.assertNotIn("do-not-print", serialized)
        self.assertTrue(result["mcp_servers"][0]["has_environment"])


if __name__ == "__main__":
    unittest.main()
