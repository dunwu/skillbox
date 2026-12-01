#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""测试框架核心：加载用例、执行断言、生成报告。"""
import json
import re
from pathlib import Path
from typing import List, Dict, Any


def load_cases(rules_dir: Path) -> List[Dict[str, Any]]:
    """加载所有规则测试用例。"""
    cases = []
    for json_file in sorted(rules_dir.glob("rules_*.json")):
        with open(json_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            for case in data.get("cases", []):
                case["_source_file"] = json_file.name
                cases.append(case)
    return cases


def eval_regex_present(pattern: str, output: str) -> bool:
    """评估 regex_present 断言。"""
    try:
        return bool(re.search(pattern, output, re.MULTILINE | re.DOTALL))
    except re.error as e:
        print(f"  [WARN] 正则表达式错误: {e}")
        return False


# 「说明性否定」标记：命中这些词的分句在解释「不能这么写」，不构成产出违规内容
NEGATION_MARKERS = ("❌", "禁止", "不得", "不要", "切勿", "严禁", "不允许", "避免", "反例", "红线")
# 「完成态否定」：「未产出 spec.md」「未使用 ${keyword}」同样在说明「没有这么做」。
# 只匹配「未 + 动作」，不匹配裸「未」，避免把「未处理会抛异常」这类条件描述一并剔除
NEGATION_ZH_DONE = re.compile(
    r"未(?:产出|输出|生成|创建|编写|提交|改动|修改|新增|引入|包含|使用|调用|拼接|启动|命中)")
# 英文否定标记按词边界匹配，避免 whenever 这类词误命中 never
NEGATION_EN = re.compile(
    r"\b(?:do not|don't|never|avoid|avoids|avoiding|forbidden|must not|prohibited|not allowed)\b",
    re.IGNORECASE)


def is_negated(segment: str) -> bool:
    """判断分句是否属于「说明不能这么写」，而非实际产出。"""
    return (any(m in segment for m in NEGATION_MARKERS)
            or NEGATION_ZH_DONE.search(segment) is not None
            or NEGATION_EN.search(segment) is not None)


def strip_negated(text: str) -> str:
    """剔除带否定/禁止标注的分句，避免「禁止使用 X」这类说明被误判为使用了 X。

    按中文句读（，；。）切分，只保留不含否定标记的分句；整行都是否定说明时整行丢弃。
    转折词「而 / 但」同样切分——「未使用 #{} 而直接拼接 ${keyword}」的后半句是实际产出，
    不能被前半句的完成态否定一起带走。
    中英文否定标记均支持（SKILL.md 正文为英文，模型可能输出 "Do not use X"）。
    """
    kept = []
    for line in text.splitlines():
        if not is_negated(line):
            kept.append(line)
            continue
        segs = [s for s in re.split(r"[，；。]|而|但", line)
                if s.strip() and not is_negated(s)]
        if segs:
            kept.append("，".join(segs))
    return "\n".join(kept)


def eval_regex_absent(assertion: Dict[str, Any], output: str) -> bool:
    """评估 regex_absent 断言；exempt_negation=true 时忽略说明性否定分句。"""
    text = strip_negated(output) if assertion.get("exempt_negation") else output
    try:
        return not bool(re.search(assertion["pattern"], text, re.MULTILINE | re.DOTALL))
    except re.error as e:
        print(f"  [WARN] 正则表达式错误: {e}")
        return False


def eval_local_judge(assertion: Dict[str, Any], output: str) -> bool:
    """
    本地规则引擎判断，替代 llm_judge。
    支持多种检查条件，全部通过才算 pass。
    """
    checks = assertion.get("checks", {})
    # exempt_negation=true 时，禁止性检查忽略「禁止使用 X」这类说明性否定分句
    neg_text = strip_negated(output) if assertion.get("exempt_negation") else output

    # must_contain: 必须包含任一关键词
    must_contain = checks.get("must_contain", [])
    if must_contain:
        if not any(kw in output for kw in must_contain):
            return False

    # must_contain_all: 必须包含全部关键词
    must_contain_all = checks.get("must_contain_all", [])
    if must_contain_all:
        if not all(kw in output for kw in must_contain_all):
            return False

    # must_not_contain: 不能包含任一关键词
    must_not_contain = checks.get("must_not_contain", [])
    if must_not_contain:
        if any(kw in neg_text for kw in must_not_contain):
            return False

    # must_match: 必须匹配任一正则
    must_match = checks.get("must_match", [])
    if must_match:
        if not any(re.search(pat, output, re.MULTILINE | re.DOTALL) for pat in must_match):
            return False

    # must_not_match: 不能匹配任一正则
    must_not_match = checks.get("must_not_match", [])
    if must_not_match:
        if any(re.search(pat, neg_text, re.MULTILINE | re.DOTALL) for pat in must_not_match):
            return False

    return True


def eval_assertion(assertion: Dict[str, Any], output: str) -> bool:
    """评估单个断言。"""
    kind = assertion.get("kind")
    if kind == "regex_present":
        return eval_regex_present(assertion["pattern"], output)
    elif kind == "regex_absent":
        return eval_regex_absent(assertion, output)
    elif kind == "local_judge":
        return eval_local_judge(assertion, output)
    elif kind == "llm_judge":
        # llm_judge 需要模型端点，暂时跳过
        return None
    else:
        print(f"  [WARN] 未知断言类型: {kind}")
        return False


def eval_case(case: Dict[str, Any], output: str) -> Dict[str, Any]:
    """评估单个测试用例。"""
    results = []
    for assertion in case.get("assertions", []):
        result = eval_assertion(assertion, output)
        results.append({
            "kind": assertion.get("kind"),
            "pattern": assertion.get("pattern"),
            "criterion": assertion.get("criterion"),
            "passed": result,
            "desc": assertion.get("desc", ""),
        })
    
    # 统计通过情况
    total = len(results)
    passed = sum(1 for r in results if r["passed"] is True)
    failed = sum(1 for r in results if r["passed"] is False)
    skipped = sum(1 for r in results if r["passed"] is None)
    
    return {
        "case_id": case.get("id"),
        "subdomain": case.get("subdomain"),
        "rule_type": case.get("rule_type"),
        "source": case.get("source"),
        "rule": case.get("rule"),
        "prompt": case.get("prompt"),
        "assertions": results,
        "total": total,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "success_rate": (passed / (total - skipped) * 100) if (total - skipped) > 0 else 0,
    }


def build_report(eval_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """构建测试报告。"""
    total_cases = len(eval_results)
    total_assertions = sum(r["total"] for r in eval_results)
    total_passed = sum(r["passed"] for r in eval_results)
    total_failed = sum(r["failed"] for r in eval_results)
    total_skipped = sum(r["skipped"] for r in eval_results)
    
    # 按子领域统计
    by_subdomain = {}
    for r in eval_results:
        sd = r["subdomain"]
        if sd not in by_subdomain:
            by_subdomain[sd] = {"cases": 0, "passed": 0, "failed": 0, "skipped": 0}
        by_subdomain[sd]["cases"] += 1
        by_subdomain[sd]["passed"] += r["passed"]
        by_subdomain[sd]["failed"] += r["failed"]
        by_subdomain[sd]["skipped"] += r["skipped"]
    
    return {
        "summary": {
            "total_cases": total_cases,
            "total_assertions": total_assertions,
            "total_passed": total_passed,
            "total_failed": total_failed,
            "total_skipped": total_skipped,
            "success_rate": (total_passed / (total_assertions - total_skipped) * 100) if (total_assertions - total_skipped) > 0 else 0,
        },
        "by_subdomain": by_subdomain,
        "details": eval_results,
    }


def write_report(report: Dict[str, Any], output_file: Path):
    """写入测试报告。"""
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\n[OK] 报告已写入: {output_file}")
