#!/usr/bin/env python3
"""Measure whether an installed skill loads on a set of queries.

    ./scripts/trigger-eval.py <skill-name> <eval-set.json> [runs-per-query]

The eval set is a JSON array of {"query": str, "should_trigger": bool}.

skill-creator ships scripts/run_eval.py for this, but it registers the skill
under test by writing .claude/commands/<name>.md. Claude Code shows those
as user-invocable slash commands, which the model only calls when the user
types the name, so a bare task prompt never triggers one and every
description scores 0.0. This runs the query against the globally installed
skill instead. Competing skills are installed too, so their pull on the same
query is part of what gets measured.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

REPO = Path(__file__).resolve().parent.parent
TIMEOUT_S = 300
WRITE_TOOLS = {"Edit", "Write", "NotebookEdit"}


def replace_description(skill_md: str, description: str) -> str:
    """Return the SKILL.md text with a new description in its frontmatter."""
    parts = skill_md.split("---", 2)
    if len(parts) < 3 or parts[0].strip():
        raise ValueError("SKILL.md does not open with a --- frontmatter block")
    # Write the variant as a ">-" block. On one line, a ": " in the text,
    # as in "under his name: papers", breaks the YAML.
    block = f"description: >-\n  {description}\n"
    new, n = re.subn(r"^description:[ \t]*[>|][-+]?[ \t]*\n(?:[ \t]+.*\n?)*",
                     lambda _: block, parts[1], count=1, flags=re.MULTILINE)
    if n == 0:
        new, n = re.subn(r"^description: .*\n?", lambda _: block,
                         parts[1], count=1, flags=re.MULTILINE)
    if n != 1:
        raise ValueError("no single-line description field in the frontmatter")
    return "---".join([parts[0], new, parts[2]])


@contextlib.contextmanager
def swapped_description(skill_md: Path, description: str | None):
    """Write a description into the skill for the duration of the run.

    `claude -p` reads the skill from disk on each call, so the variant has to
    be on disk to be measured. The restore is in a finally because a run that
    dies partway would otherwise leave the skill holding the variant. Only one
    eval can be in flight per skill for the same reason.
    """
    if description is None:
        yield
        return
    original = skill_md.read_text()
    try:
        skill_md.write_text(replace_description(original, description))
        yield
    finally:
        skill_md.write_text(original)


class Session(NamedTuple):
    skills: set[str]
    errored: bool


def skills_invoked(query: str, cwd: str, skill: str) -> Session:
    """Names passed to the Skill tool during one run, and whether it errored.

    The run stops at the first call to `skill` or the first file edit,
    whichever comes first. Either way the answer is known, and the rest of
    the session would only do the task. The skill is meant to load before
    the first write, so a load after one counts as a miss.

    A run that does not stop early is an error when its result message is
    marked as one or never arrives, as after a crash. Such a run says nothing
    about whether the skill would have loaded. A refusal is a miss, because
    the model chose not to do the task. So is a timeout, which means
    TIMEOUT_S seconds of work without a load or an edit.
    """
    # CLAUDECODE is unset so `claude -p` will nest inside a Claude Code
    # session. That check is there for interactive terminals, not subprocesses.
    cmd = ["env", "-u", "CLAUDECODE", "claude", "-p", query,
           "--output-format", "stream-json", "--verbose"]
    found: set[str] = set()
    wrote = False
    errored = True

    def walk(node) -> None:
        nonlocal wrote
        if isinstance(node, dict):
            if node.get("type") == "tool_use":
                if node.get("name") == "Skill":
                    name = (node.get("input") or {}).get("skill")
                    if name:
                        found.add(name)
                elif node.get("name") in WRITE_TOOLS:
                    wrote = True
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    # A process group of its own, so stopping the run also stops the MCP
    # servers the session started.
    proc = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True,
                            encoding="utf-8", errors="replace",
                            start_new_session=True)
    timed_out = threading.Event()

    def on_timeout() -> None:
        timed_out.set()
        stop(proc)

    timer = threading.Timer(TIMEOUT_S, on_timeout)
    timer.start()
    try:
        for line in proc.stdout:
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                continue
            walk(message)
            if isinstance(message, dict) and message.get("type") == "result":
                errored = (bool(message.get("is_error"))
                           and message.get("stop_reason") != "refusal")
            if skill in found or wrote:
                break
    finally:
        timer.cancel()
        stop(proc)
        proc.stdout.close()
    stopped = skill in found or wrote or timed_out.is_set()
    return Session(found, errored and not stopped)


def stop(proc: subprocess.Popen) -> None:
    """End the process group, with a few seconds to exit cleanly.

    The group is signaled even after `claude` itself has exited. A process
    it started can outlive it and keep the output pipe open. The read loop
    then waits on that pipe until the process ends.
    """
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(proc.pid, signal.SIGTERM)
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(proc.pid, signal.SIGKILL)
        proc.wait()


def run_one(query: str, skill: str, fixture: Path | None) -> Session:
    """Run one query in its own directory, empty or a copy of the fixture.

    Each run gets its own copy because runs go in parallel, and one that edits
    a fixture file would change what the others see. Without a fixture, a
    query that names a file stops to ask where it is and never gets as far as
    loading a skill.
    """
    with tempfile.TemporaryDirectory() as cwd:
        if fixture:
            shutil.copytree(fixture, cwd, dirs_exist_ok=True)
            setup = Path(cwd) / "setup.sh"
            if setup.exists():
                # Removed before it runs, so the git history it builds
                # does not include it.
                script = setup.read_text()
                setup.unlink()
                subprocess.run(["bash", "-c", script], cwd=cwd, check=True,
                               capture_output=True)
        return skills_invoked(query, cwd, skill)


def measure(items: list[dict], skill: str, runs: int, workers: int,
            fixture: Path | None = None) -> dict:
    jobs = [item for item in items for _ in range(runs)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        sessions = list(pool.map(lambda j: run_one(j["query"], skill, fixture), jobs))

    by_query: dict[str, list[Session]] = {}
    for item, session in zip(jobs, sessions):
        by_query.setdefault(item["query"], []).append(session)

    results = []
    for item in items:
        seen = by_query[item["query"]]
        ran = [s for s in seen if not s.errored]
        hits = sum(1 for s in ran if skill in s.skills)
        others: dict[str, int] = {}
        for s in ran:
            for other in s.skills - {skill}:
                others[other] = others.get(other, 0) + 1
        rate = hits / len(ran) if ran else None
        results.append({
            "query": item["query"],
            "should_trigger": item["should_trigger"],
            "trigger_rate": rate,
            "runs": len(seen),
            "errors": len(seen) - len(ran),
            "other_skills": others,
            "pass": rate is not None and (rate >= 0.5) == item["should_trigger"],
        })

    passed = sum(1 for r in results if r["pass"])
    return {
        "skill_name": skill,
        "runs_per_query": runs,
        "summary": {"total": len(results), "passed": passed,
                    "failed": len(results) - passed,
                    "errored_runs": sum(r["errors"] for r in results)},
        "results": results,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__ or "",
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("skill", help="skill name, as it appears in the Skill tool")
    ap.add_argument("eval_set", type=Path, help="JSON array of queries")
    ap.add_argument("runs", nargs="?", type=int, default=3,
                    help="runs per query (default 3, use 5+ to see past noise)")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--description",
                    help="test this description instead of the installed one")
    ap.add_argument("--skill-md", type=Path,
                    help="path to the SKILL.md to rewrite when --description "
                         "is given (default: skills/<skill>/SKILL.md)")
    ap.add_argument("--fixture", type=Path,
                    help="directory to copy into each run's working directory, "
                         "for queries that name files; a setup.sh in it runs "
                         "after the copy")
    args = ap.parse_args()

    items = json.loads(args.eval_set.read_text())
    skill_md = args.skill_md or REPO / "skills" / args.skill / "SKILL.md"

    if args.description and not skill_md.is_file():
        sys.exit(f"Error: no SKILL.md at {skill_md}")

    # A Mac that sleeps mid-run drops the sessions' connections, and each
    # session that fails on wake counts as an error. caffeinate exits with us.
    if shutil.which("caffeinate"):
        subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])

    with swapped_description(skill_md, args.description):
        out = measure(items, args.skill, args.runs, args.workers, args.fixture)

    if args.description:
        out["description_tested"] = args.description
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
