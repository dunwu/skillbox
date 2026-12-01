"""Single entry point for the methodology-coach verification gates."""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"

STEPS = [
    ("unit tests", [sys.executable, "-m", "unittest", "discover",
                     "-s", str(SCRIPTS), "-p", "test_*.py"]),
    ("static validation", [sys.executable, str(SCRIPTS / "validate.py")]),
    ("evidence registry", [sys.executable, str(SCRIPTS / "evidence_registry.py"), "--check"]),
    ("behavior evaluation", [sys.executable, str(SCRIPTS / "evaluate_behavior.py"),
                              "--run-dir", str(ROOT / "evaluation" / "runs" / "templates")]),
]


def run_step(name, argv, cwd=ROOT):
    completed = subprocess.run(
        argv, cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    output = (completed.stdout or "") + (completed.stderr or "")
    if completed.returncode != 0:
        output = f"{name} exited {completed.returncode}\n{output}"
    return completed.returncode == 0, output


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run every methodology-coach verification gate.")
    parser.add_argument("--verbose", action="store_true",
                        help="print the full output of every step, not only failures")
    args = parser.parse_args(argv)

    failed = []
    for name, step_argv in STEPS:
        ok, output = run_step(name, step_argv)
        print(f"{'PASS' if ok else 'FAIL'}: {name}")
        if (args.verbose or not ok) and output.strip():
            print(output.rstrip())
        if not ok:
            failed.append(name)
    if failed:
        print(f"RESULT: {len(failed)} gate(s) failed: {', '.join(failed)}")
        return 1
    print(f"PASS: all {len(STEPS)} verification gates")
    return 0


if __name__ == "__main__":
    sys.exit(main())
