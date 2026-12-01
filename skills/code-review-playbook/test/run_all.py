#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""code-review-playbook 测试统一入口（精简版）。

依次执行三段检查：用例/前置静态检查、输出契约与文档一致性检查、触发召回测试。
任一失败即返回非 0，供 CI 直接调用。

用法：
    python test/run_all.py                 # 回放真实模型基线（CI 默认，确定性、无需网络）
    python test/run_all.py --runner mock   # mock 自测
    python test/run_all.py --runner http --runs 3
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

TEST_DIR = Path(__file__).resolve().parent
SKILL_ROOT = TEST_DIR.parent


def static_check():
    problems = []
    text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        problems.append("SKILL.md 缺少 frontmatter")
    else:
        fm = text.split("---\n", 2)[1]
        for key in ("name:", "version:", "description:"):
            if not re.search(r"^\s*%s" % re.escape(key), fm, re.M):
                problems.append("SKILL.md frontmatter 缺少 %s" % key.rstrip(":"))

    cases = []
    for f in sorted((TEST_DIR / "cases").glob("triggers*.json")):
        for c in json.loads(f.read_text(encoding="utf-8")).get("cases", []):
            cases.append(c)
            if "expected" not in c or "skill_triggered" not in c["expected"]:
                problems.append("%s 缺少 expected.skill_triggered" % c.get("id", "?"))
            if c.get("type") not in ("positive", "negative", "boundary"):
                problems.append("%s type 非法: %r" % (c.get("id", "?"), c.get("type")))
    if not cases:
        problems.append("cases/ 下没有可用用例")

    print("[static] %d 条用例" % len(cases))
    for p in problems:
        print("  FAIL %s" % p)
    if not problems:
        print("  PASS")
    sys.stdout.flush()
    return not problems


def contract_check():
    code = subprocess.call([sys.executable, str(TEST_DIR / "check_contract.py")])
    sys.stdout.flush()
    return code == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runner", default="recorded",
                    choices=["recorded", "mock", "manual", "http"])
    ap.add_argument("--runs", default="1")
    args = ap.parse_args()

    ok = static_check()
    print()
    contract_ok = contract_check()
    print()
    code = subprocess.call([sys.executable, str(TEST_DIR / "run_trigger.py"),
                            "--runner", args.runner, "--runs", str(args.runs)])
    print()
    passed = ok and contract_ok and code == 0
    print("RESULT:", "PASS" if passed else "FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
