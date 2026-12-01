#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Prompt 级行为断言：用录制输出校验每条 prompt 自身的「期望行为」。

与 run_behaviour.py 的分工：
- run_behaviour.py 按 prompt 相似度把输出匹配到「规则用例」，验证的是 SKILL 规约；
- run_prompts.py 按 prompt id 直接取录制输出，校验 test-prompts.json 里该 prompt
  的 `checks`，不依赖规则用例匹配，因此 8 条 prompt 全部有断言。

checks 支持：
    must_contain      [kw, ...]   至少命中一个
    must_contain_all  [kw, ...]   全部命中
    must_not_contain  [kw, ...]   一个都不能出现
    must_match        [re, ...]   至少一条正则命中
    must_not_match    [re, ...]   一条正则都不能命中

用法：
    python test/run_prompts.py
    python test/run_prompts.py --outputs-file <json>
    python test/run_prompts.py --output test/results/prompt-report.json
"""
import argparse
import io
import json
import re
import sys
from pathlib import Path

TEST_DIR = Path(__file__).resolve().parent
DEFAULT_OUTPUTS = TEST_DIR / "fixtures" / "behaviour-outputs.json"
PROMPTS_FILE = TEST_DIR.parent / "test-prompts.json"

CHECK_KEYS = ("must_contain", "must_contain_all", "must_not_contain", "must_match", "must_not_match")
FLAGS = re.MULTILINE | re.DOTALL


def eval_checks(checks, output):
    """返回失败项列表；空列表表示全部通过。"""
    failures = []
    unknown = [k for k in checks if k not in CHECK_KEYS]
    if unknown:
        failures.append("未知 check 键: %s" % ", ".join(sorted(unknown)))

    kws = checks.get("must_contain", [])
    if kws and not any(k in output for k in kws):
        failures.append("must_contain 未命中任一: %s" % kws)

    kws = checks.get("must_contain_all", [])
    missing = [k for k in kws if k not in output]
    if missing:
        failures.append("must_contain_all 缺少: %s" % missing)

    kws = checks.get("must_not_contain", [])
    hit = [k for k in kws if k in output]
    if hit:
        failures.append("must_not_contain 命中禁用词: %s" % hit)

    pats = checks.get("must_match", [])
    if pats:
        matched, errors = False, []
        for p in pats:
            try:
                matched = matched or bool(re.search(p, output, FLAGS))
            except re.error as e:
                errors.append("%s (%s)" % (p, e))
        if errors:
            failures.append("must_match 正则非法: %s" % errors)
        elif not matched:
            failures.append("must_match 未命中任一: %s" % pats)

    pats = checks.get("must_not_match", [])
    for p in pats:
        try:
            if re.search(p, output, FLAGS):
                failures.append("must_not_match 命中禁用正则: %s" % p)
        except re.error as e:
            failures.append("must_not_match 正则非法: %s (%s)" % (p, e))

    return failures


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outputs-file", default=str(DEFAULT_OUTPUTS))
    ap.add_argument("--output", default=None, help="把逐条结果写为 JSON")
    args = ap.parse_args()

    prompts = json.loads(io.open(PROMPTS_FILE, encoding="utf-8-sig").read())
    outputs = json.loads(io.open(args.outputs_file, encoding="utf-8-sig").read())

    results, failures_total = [], 0
    for p in prompts:
        pid = str(p.get("id"))
        output = outputs.get(pid)
        checks = p.get("checks") or {}
        if output is None:
            fails = ["缺录制输出"]
        elif not checks:
            fails = ["缺 checks"]
        else:
            fails = eval_checks(checks, output)

        results.append({
            "id": pid,
            "category": p.get("category", ""),
            "checks": checks,
            "failures": fails,
        })
        if fails:
            failures_total += 1
            print("[FAIL] %-9s %s" % (pid, "; ".join(fails)))
        else:
            print("[PASS] %-9s %s" % (pid, p.get("category", "")))

    total = len(prompts)
    print()
    print("prompt 断言：%d 条，PASS %d，FAIL %d" % (total, total - failures_total, failures_total))
    print("录制文件：%s" % args.outputs_file)

    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        io.open(args.output, "w", encoding="utf-8", newline="").write(json.dumps({
            "outputs_file": args.outputs_file,
            "prompts_total": total,
            "passed": total - failures_total,
            "failed": failures_total,
            "results": results,
        }, ensure_ascii=False, indent=2))
        print("报告已写入 %s" % args.output)

    return 1 if failures_total else 0


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.exit(main())
