#!/usr/bin/env python3
"""Tests for how trigger-eval.py reads a session and scores a query.

The session tests run a stand-in `claude` that prints a fixed stream-json
transcript. They go through the same subprocess and stream parsing as a real
run.

    scripts/test_trigger_eval.py
"""

import importlib.util
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parent / "trigger-eval.py"
spec = importlib.util.spec_from_file_location("trigger_eval", SCRIPT)
trigger_eval = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trigger_eval)

SKILL = "christian-writing-style"
PRINT_STREAM = 'cat "$FAKE_STREAM"\n'


def skill_call(name):
    return {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": "Skill", "input": {"skill": name}}]}}


def text(words):
    return {"type": "assistant", "message": {"content": [
        {"type": "text", "text": words}]}}


def result(is_error, subtype="success", stop_reason="end_turn"):
    return {"type": "result", "subtype": subtype, "is_error": is_error,
            "stop_reason": stop_reason}


class ReadSession(unittest.TestCase):
    """Run skills_invoked against a stand-in claude."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.stream = self.dir / "stream.jsonl"
        self.fake(PRINT_STREAM)
        env = mock.patch.dict(os.environ, {
            "PATH": f"{self.dir}{os.pathsep}{os.environ['PATH']}",
            "FAKE_STREAM": str(self.stream)})
        env.start()
        self.addCleanup(env.stop)

    def fake(self, body):
        script = self.dir / "claude"
        script.write_text("#!/bin/sh\n" + body)
        script.chmod(0o755)

    def run_session(self, *lines):
        self.stream.write_text("".join(json.dumps(m) + "\n" for m in lines))
        return trigger_eval.skills_invoked("a query", str(self.dir), SKILL)

    def test_load_is_a_hit(self):
        session = self.run_session(skill_call(SKILL))
        self.assertIn(SKILL, session.skills)
        self.assertFalse(session.errored)

    def test_clean_finish_without_the_skill_is_a_miss(self):
        session = self.run_session(text("Done."), result(is_error=False))
        self.assertEqual(session.skills, set())
        self.assertFalse(session.errored)

    def test_result_marked_as_error_is_an_error(self):
        session = self.run_session(
            result(is_error=True, subtype="error_during_execution"))
        self.assertTrue(session.errored)

    def test_stream_that_ends_without_a_result_is_an_error(self):
        # A session that crashed stops before it prints a result.
        session = self.run_session(text("Working on it"))
        self.assertTrue(session.errored)

    def test_refusal_is_a_miss(self):
        session = self.run_session(result(is_error=True, stop_reason="refusal"))
        self.assertFalse(session.errored)

    def test_timeout_is_a_miss(self):
        self.fake(PRINT_STREAM + "exec sleep 30\n")
        with mock.patch.object(trigger_eval, "TIMEOUT_S", 1):
            session = self.run_session(text("Working on it"))
        self.assertFalse(session.errored)

    def test_timeout_ends_a_session_whose_child_holds_the_pipe(self):
        self.fake(PRINT_STREAM + "sleep 30 &\n")
        with mock.patch.object(trigger_eval, "TIMEOUT_S", 1):
            start = time.monotonic()
            self.run_session(text("Working on it"))
        self.assertLess(time.monotonic() - start, 10)


class Scoring(unittest.TestCase):
    """Score fixed sessions through measure, with run_one replaced."""

    hit = trigger_eval.Session({SKILL}, errored=False)
    miss = trigger_eval.Session(set(), errored=False)
    error = trigger_eval.Session(set(), errored=True)

    def score(self, sessions, should_trigger=True):
        items = [{"query": "q", "should_trigger": should_trigger}]
        with mock.patch.object(trigger_eval, "run_one", side_effect=sessions):
            out = trigger_eval.measure(items, SKILL, len(sessions), workers=1)
        return out["summary"], out["results"][0]

    def test_errors_are_counted_apart_from_misses(self):
        summary, row = self.score([self.hit, self.miss, self.error, self.error])
        self.assertEqual(row["errors"], 2)
        self.assertEqual(row["trigger_rate"], 0.5)
        self.assertTrue(row["pass"])
        self.assertEqual(summary["errored_runs"], 2)

    def test_query_with_only_errors_has_no_rate_and_fails(self):
        _, row = self.score([self.error, self.error], should_trigger=False)
        self.assertIsNone(row["trigger_rate"])
        self.assertFalse(row["pass"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
