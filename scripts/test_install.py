#!/usr/bin/env python3
"""Tests for how install.sh links the global CLAUDE.md.

Each test runs the real script against a stand-in repo and HOME in a
temporary folder. The stand-in repo has no skills.manifest, so the script
fetches nothing.

    scripts/test_install.py
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "install.sh"


class ClaudeMd(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.repo = root / "repo"
        (self.repo / "skills").mkdir(parents=True)
        (self.repo / "agents-md").mkdir()
        self.agents_md = self.repo / "agents-md" / "AGENTS.md"
        self.agents_md.write_text("# Global instructions\n")
        self.home = root / "home"
        self.claude_md = self.home / ".claude" / "CLAUDE.md"
        self.claude_md.parent.mkdir(parents=True)

    def install(self):
        env = {**os.environ, "HOME": str(self.home)}
        subprocess.run(
            ["bash", str(SCRIPT), str(self.repo),
             "--target", str(self.home / ".claude" / "skills")],
            env=env, check=True, capture_output=True, text=True)

    def test_broken_link_into_the_repo_is_replaced(self):
        self.claude_md.symlink_to(self.repo / "claude-md" / "CLAUDE.md")
        self.install()
        self.assertEqual(os.readlink(self.claude_md), str(self.agents_md))

    def test_broken_link_outside_the_repo_is_left_alone(self):
        elsewhere = self.home / "dotfiles" / "CLAUDE.md"
        self.claude_md.symlink_to(elsewhere)
        self.install()
        self.assertEqual(os.readlink(self.claude_md), str(elsewhere))


if __name__ == "__main__":
    unittest.main(verbosity=2)
