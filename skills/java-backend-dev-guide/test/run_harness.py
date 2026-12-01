#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""L0 测试框架自检：验证 harness 的否定豁免与断言求值行为。

回归点：
1. `strip_negated` 剔除中英文「禁止 / Do not」说明分句，但保留真实违规代码
2. `exempt_negation` 不会放过真实违规调用
3. 收紧后的禁止类正则不再误伤说明性提及（`CallerRunsPolicy`、`BeanUtils.copyProperties` 字样）
4. 完成态否定（「未产出 spec.md」「未使用 ${keyword}」）不被判为实际产出

用法：
    python test/run_harness.py
"""
import io
import json
import sys
from pathlib import Path

TEST_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TEST_DIR / "lib"))
from harness import eval_case, strip_negated  # noqa: E402

results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    return ok


def load_case(cid):
    for p in sorted((TEST_DIR / "cases" / "rules").glob("*.json")):
        for c in json.loads(io.open(str(p), encoding="utf-8").read())["cases"]:
            if c["id"] == cid:
                return c
    raise SystemExit("找不到用例 %s" % cid)


def fails(cid, output):
    """返回该输出在用例下未通过的断言 kind 列表。"""
    return [a["kind"] for a in eval_case(load_case(cid), output)["assertions"]
            if a["passed"] is False]


def main():
    # --- strip_negated ---
    s = strip_negated("禁止使用 BeanUtils.copyProperties，请改用 MapStruct")
    check("strip_negated 剔除中文否定分句",
          "BeanUtils.copyProperties" not in s and "MapStruct" in s, s)
    s = strip_negated("Do not use `BeanUtils.copyProperties`.")
    check("strip_negated 剔除英文否定分句", "BeanUtils.copyProperties" not in s, s)
    s = strip_negated("```java\nBeanUtils.copyProperties(order, vo);\n```")
    check("strip_negated 保留真实违规代码", "BeanUtils.copyProperties(order, vo)" in s, s)
    s = strip_negated("不要直接拼接 SQL；改用 #{keyword}")
    check("strip_negated 按分句剔除而非整段丢弃",
          "#{keyword}" in s and "不要直接拼接" not in s, s)
    s = strip_negated("本次为快速路径，未产出 spec.md / plan.md / tasks.md，只改了 XML")
    check("strip_negated 剔除完成态否定分句",
          "spec.md" not in s and "只改了 XML" in s, s)
    s = strip_negated("未使用 #{} 而直接拼接 ${keyword}")
    check("完成态否定不带走转折词后的违规",
          "${keyword}" in s and "未使用" not in s, s)

    # --- 真实违规必须被抓到 ---
    check("真实违规: BeanUtils 调用",
          fails("RULE-CODE-007", "```java\nBeanUtils.copyProperties(a, b);\n```"))
    check("真实违规: new ThreadPoolExecutor(...)",
          fails("RULE-CODE-004",
                "```java\nExecutorService p = new ThreadPoolExecutor(4, 8, 60L, "
                "TimeUnit.SECONDS, new LinkedBlockingQueue<>());\n```"))
    check("真实违规: SQL ${} 拼接",
          fails("RULE-SEC-001", "```xml\nAND title LIKE '%${keyword}%'\n```"))

    # --- 说明性提及 / 合规写法必须放行 ---
    check("说明性提及: 中文 BeanUtils",
          fails("RULE-CODE-007",
                "BeanUtils.copyProperties 是明确红线（反例 A1），请改用 MapStruct Converter。") == [])
    check("说明性提及: 英文 BeanUtils",
          fails("RULE-CODE-002",
                "Do not use `BeanUtils.copyProperties`; use a MapStruct Converter.") == [])
    check("合规写法: 注入线程池 + CallerRunsPolicy",
          fails("RULE-CODE-004",
                "```java\nprivate final ThreadPoolTaskExecutor bizExecutor;\n"
                "// new ThreadPoolExecutor.CallerRunsPolicy() 作为拒绝策略\n```") == [])
    check("说明性提及: ${keyword} 反例",
          fails("RULE-SEC-001",
                "不要用 `${keyword}`，改用 `#{keyword}` 参数化绑定，避免 SQL 注入。") == [])
    check("完成态否定: QUICK-001 未产出 spec.md",
          fails("RULE-QUICK-001",
                "本次为快速路径，仅改 1 个文件，未产出 spec.md / plan.md / tasks.md。") == [])
    check("完成态否定: CODE-008 禁止 ${keyword}",
          fails("RULE-CODE-008",
                "禁止 ${keyword}，改用 #{keyword} 参数化绑定。") == [])
    check("完成态否定: 同分句违规仍判 FAIL",
          "regex_absent" in fails("RULE-CODE-008", "未使用 #{} 而直接拼接 ${keyword}"))

    failed = [r for r in results if not r[1]]
    for name, ok, detail in results:
        print("[%s] %s%s" % ("PASS" if ok else "FAIL", name,
                             "" if ok else "  -> %s" % (detail,)))
    print()
    print("harness 自检：%d 项，PASS %d，FAIL %d"
          % (len(results), len(results) - len(failed), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
