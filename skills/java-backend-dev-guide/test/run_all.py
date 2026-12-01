#!/usr/bin/env python3
"""统一测试入口：顺序执行 L0~L4 五个门禁套件 + 规则管线自测，汇总结果并按失败返回退出码。

门禁套件均为本地确定性求值：触发召回与行为层回放读取 fixtures 中的盲录基线，
不依赖模型端点。`run_rules.py` 的 mock 被测体是按关键词拼固定串的管线自测，
mock 通过不代表 Skill 质量，因此标记为非门禁（S1）。

可选 `--with-independent`：额外求值独立盲录 fixture，仅作对照报告，不计入退出码。
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path

TEST_DIR = Path(__file__).resolve().parent

# (level, name, argv, gating)
SUITES = [
    ("L0", "测试框架自检", ["run_harness.py"], True),
    ("L1", "静态结构校验", ["run_static.py"], True),
    ("L2", "触发召回（recorded 基线）", ["run_trigger.py", "--runner", "recorded"], True),
    ("L3", "行为层回放（recorded 基线）", ["run_behaviour.py"], True),
    ("L4", "prompt 断言（recorded 基线）", ["run_prompts.py"], True),
    ("S1", "规则断言管线自测（mock，非门禁）", ["run_rules.py"], False),
]

INDEPENDENT_FIXTURE = TEST_DIR / "fixtures" / "behaviour-outputs-independent.json"
INDEPENDENT_REPORT = "results/behaviour-report-independent.json"


def run_suite(level, name, argv, gating=True):
    print("=" * 60, flush=True)
    print("[%s] %s — %s" % (level, name, " ".join(argv)), flush=True)
    print("=" * 60, flush=True)
    start = time.time()
    rc = subprocess.call([sys.executable] + argv, cwd=str(TEST_DIR))
    print(flush=True)
    return (level, name, rc, time.time() - start, gating)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-independent", action="store_true",
                    help="额外求值独立盲录 fixture（只报告，不计入退出码）")
    args = ap.parse_args()

    results = [run_suite(level, name, [str(TEST_DIR / argv[0])] + argv[1:], gating)
               for level, name, argv, gating in SUITES]

    if args.with_independent:
        if not INDEPENDENT_FIXTURE.is_file():
            print("[R1] 独立盲录 fixture 不存在，跳过：%s\n" % INDEPENDENT_FIXTURE, flush=True)
        else:
            results.append(run_suite("R1", "独立盲录对照（非门禁）", [
                str(TEST_DIR / "run_behaviour.py"),
                "--outputs-file", str(INDEPENDENT_FIXTURE),
                "--output", INDEPENDENT_REPORT,
            ], False))

    print("=" * 60, flush=True)
    print("汇总", flush=True)
    print("=" * 60, flush=True)
    for level, name, rc, cost, gating in results:
        verdict = "PASS" if rc == 0 else "FAIL"
        if not gating:
            verdict += "（非门禁）"
        print("  %-3s %-24s %-12s %.2fs" % (level, name, verdict, cost), flush=True)

    failed = [r for r in results if r[4] and r[2] != 0]
    if failed:
        print("\n失败套件：%s" % ", ".join(r[0] for r in failed), flush=True)
        return 1
    print("\n全部门禁套件通过", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
