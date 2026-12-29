"""Regression tests for ARC's installer command construction."""

import unittest
from unittest.mock import patch

import arci


class ProductionInstallTests(unittest.TestCase):
    def _run_install(self, *, minimal: bool) -> list[list[str]]:
        commands: list[list[str]] = []

        def fake_run_command(
            command: list[str],
            cwd=None,
            show_output: bool = False,
        ) -> str:
            commands.append(command)
            if command == ["uv", "tool", "dir", "--bin"]:
                return "/tmp/uv-tool-bin"
            return ""

        with (
            patch.object(arci, "run_command", side_effect=fake_run_command),
            patch.object(arci, "add_to_path"),
            patch.object(arci, "is_installed", return_value=True),
        ):
            arci.production_install_core(minimal=minimal)

        return commands

    def test_default_install_requests_tray_as_a_pep508_extra(self) -> None:
        commands = self._run_install(minimal=False)

        self.assertEqual(
            commands,
            [
                [
                    "uv",
                    "tool",
                    "install",
                    "arc-v2-core[tray] @ "
                    "git+https://github.com/ARC-V2-AI/core.git",
                ],
                ["uv", "tool", "dir", "--bin"],
            ],
        )
        self.assertNotIn("--extra", commands[0])

    def test_minimal_install_does_not_request_tray_extra(self) -> None:
        commands = self._run_install(minimal=True)

        self.assertEqual(
            commands,
            [
                [
                    "uv",
                    "tool",
                    "install",
                    "git+https://github.com/ARC-V2-AI/core.git",
                ],
                ["uv", "tool", "dir", "--bin"],
            ],
        )


if __name__ == "__main__":
    unittest.main()
