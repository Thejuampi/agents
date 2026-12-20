from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "render_portable.py"
SPEC = importlib.util.spec_from_file_location("render_portable", SCRIPT)
assert SPEC and SPEC.loader
RENDERER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RENDERER)


class PortableRendererTests(unittest.TestCase):
    def test_renders_without_installing_bmad_in_target(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            root = base / "sample-project"
            root.mkdir()
            skill = base / "bmad-build"
            skill.mkdir()
            router = base / "router"
            router.mkdir()
            (skill / "customize.toml").write_text(
                "[workflow]\nactivation_steps_prepend = []\n",
                encoding="utf-8",
            )
            (skill / "workflow.md").write_text(
                "Lang={{.communication_language}}\n"
                "Out={{.implementation_artifacts}}\n"
                "{workflow.activation_steps_prepend}\n"
                "[[bmad-snapshot:step.md]]\n",
                encoding="utf-8",
            )
            (skill / "step.md").write_text("next", encoding="utf-8")

            entry = RENDERER.render(
                root, skill, "Spanish", "Spanish", router_root=router
            )
            rendered = entry.read_text(encoding="utf-8")

            self.assertTrue(entry.is_file())
            self.assertFalse((root / "_bmad").exists())
            self.assertIn("Lang=Spanish", rendered)
            self.assertIn(
                str(root / "_bmad-output" / "implementation-artifacts"), rendered
            )
            self.assertIn(str(entry.parent / "step.md"), rendered)
            self.assertNotIn("{{", rendered)
            self.assertNotIn("[[bmad-snapshot:", rendered)

    def test_global_override_replaces_keyed_review_layer(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            root = base / "sample-project"
            root.mkdir()
            skill = base / "bmad-build"
            skill.mkdir()
            router = base / "router"
            custom = router / "custom"
            custom.mkdir(parents=True)
            (skill / "customize.toml").write_text(
                """
[workflow]
[[workflow.review_layers]]
id = "review"
name = "Default"
instruction = "default instruction"
""".lstrip(),
                encoding="utf-8",
            )
            (custom / "bmad-build.user.toml").write_text(
                """
[workflow]
[[workflow.review_layers]]
id = "review"
name = "Global"
instruction = "global instruction"
""".lstrip(),
                encoding="utf-8",
            )
            (skill / "workflow.md").write_text(
                "{workflow.review_layers}\n", encoding="utf-8"
            )

            entry = RENDERER.render(
                root, skill, "English", "English", router_root=router
            )
            rendered = entry.read_text(encoding="utf-8")

            self.assertIn("Global", rendered)
            self.assertIn("global instruction", rendered)
            self.assertNotIn("default instruction", rendered)

    def test_rejects_a_corrupt_cached_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            root = base / "sample-project"
            root.mkdir()
            skill = base / "bmad-build"
            skill.mkdir()
            router = base / "router"
            router.mkdir()
            (skill / "customize.toml").write_text("[workflow]\n", encoding="utf-8")
            (skill / "workflow.md").write_text("original\n", encoding="utf-8")

            entry = RENDERER.render(
                root, skill, "English", "English", router_root=router
            )
            entry.write_text("tampered\n", encoding="utf-8")

            with self.assertRaises(RENDERER.RenderError):
                RENDERER.render(
                    root, skill, "English", "English", router_root=router
                )


if __name__ == "__main__":
    unittest.main()
