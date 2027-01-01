"""Run a task's verifier against a finished sandbox and return the share of checks passed."""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def verify(task_dir: Path, sandbox) -> dict:
    if hasattr(sandbox, "copy_out"):
        with tempfile.TemporaryDirectory(prefix="verify-") as directory:
            return _run_checks(task_dir, sandbox.copy_out(Path(directory)))
    return _run_checks(task_dir, sandbox.workdir)


def _run_checks(task_dir: Path, workdir: Path) -> dict:
    env = {**os.environ, "TASK_WORKDIR": str(workdir)}
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(task_dir / "tests")],
                       capture_output=True, text=True, env=env)
    out = p.stdout + p.stderr
    summary = next(
        (line for line in reversed(p.stdout.splitlines()) if re.search(r"\bin \d+(?:\.\d+)?s\b", line)),
        "",
    )
    counts = {key: int(n) for n, key in re.findall(r"(\d+) (passed|failed|errors?)\b", summary)}
    passed = counts.get("passed", 0)
    failed = counts.get("failed", 0)
    errors = counts.get("error", 0) + counts.get("errors", 0)
    total = passed + failed + errors
    return {"passed": passed, "total": total, "all_passed": p.returncode == 0 and total > 0,
            "pass_rate": round(passed / total, 3) if total else 0.0, "log": out[-4000:]}
