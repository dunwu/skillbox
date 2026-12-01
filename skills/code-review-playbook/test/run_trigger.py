#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""code-review-playbook L2 触发召回测试（精简版，无 lib 依赖）。

测试方式：把每条 prompt 连同 SKILL.md 的 description 交给模型，要求其只输出
JSON 决策 {"skill_triggered": bool}，与 expected 比对，计算召回率 / 精确率 / F1。
用例格式见 cases/triggers*.json（只断言是否触发，不断言场景路由）。

模型接入（四选一）：
  --runner recorded  回放 test/fixtures/trigger-baseline.json 中的真实模型基线（CI 默认，无需网络）
  --runner mock      内置关键词分类器，自测管线，不消耗模型
  --runner manual    离线：导出 prompts，人工/外部跑完后用 --responses 回填评分
  --runner http      调用 HTTP 端点（需设 REVIEW_TEST_LLM_URL，可选 REVIEW_TEST_LLM_KEY / REVIEW_TEST_LLM_MODEL）

用法：
    python test/run_trigger.py --runner recorded
    python test/run_trigger.py --runner mock
    python test/run_trigger.py --runner manual --export-only
    python test/run_trigger.py --runner manual --responses test/results/trigger-prompts.json
    python test/run_trigger.py --runner http --runs 3
"""
import argparse
import json
import os
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

TEST_DIR = Path(__file__).resolve().parent
SKILL_ROOT = TEST_DIR.parent
SKILL_MD = SKILL_ROOT / "SKILL.md"
CASES_DIR = TEST_DIR / "cases"
RESULTS_DIR = TEST_DIR / "results"
BASELINE = TEST_DIR / "fixtures" / "trigger-baseline.json"

INSTRUCTION = """你是 Skill 路由分类器。下面是可用 Skill 的描述与边界。
判断【用户输入】是否应触发 code-review-playbook，只输出一行 JSON，不要解释。

可用 Skill：
- code-review-playbook：%s

边界：仅要求修改/修复代码、解释原理、写 PRD、执行 git 操作时，不触发本 Skill。

只输出：{{"skill_triggered": true|false}}

【用户输入】
"""


def load_description():
    text = SKILL_MD.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not m:
        raise SystemExit("SKILL.md frontmatter 未闭合")
    d = re.search(r"^description:\s*\"(.*)\"$", m.group(1), re.M | re.DOTALL)
    if not d:
        raise SystemExit("SKILL.md frontmatter 缺少带引号的 description")
    return " ".join(d.group(1).split())


def load_cases():
    files = sorted(CASES_DIR.glob("triggers*.json"))
    if not files:
        raise SystemExit("cases/ 下没有 triggers*.json")
    cases, seen = [], set()
    for f in files:
        data = json.loads(f.read_text(encoding="utf-8"))
        for c in data.get("cases", []):
            if c["id"] in seen:
                raise SystemExit("用例 id 重复: %s" % c["id"])
            seen.add(c["id"])
            cases.append(c)
    return cases


def build_prompt(case, desc):
    return INSTRUCTION % desc + case["prompt"]


def parse_decision(text):
    if not text:
        return None
    t = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", t, re.DOTALL)
    if fence:
        t = fence.group(1)
    try:
        obj, _ = json.JSONDecoder().raw_decode(t[t.index("{"):])
    except (ValueError, IndexError):
        return None
    if not isinstance(obj, dict) or "skill_triggered" not in obj:
        return None
    return {"skill_triggered": bool(obj["skill_triggered"])}


def make_mock_runner():
    """关键词分类器：先兜负例，再判正例，仅用于自测管线。"""
    rules = [
        (r"PRD|需求文档|product requirement", False),
        (r"修一下|修复|fix this|Fix this|rebase|npm|天气", False),
        (r"解释|原理|Explain|explain|how .* works|传播机制", False),
        (r"优化|Optimize|optimize|加个索引|add an index", False),
        (r"评审|review|Review|diff|校准|Calibrate|calibrate", True),
        (r"改动|有没有.*(风险|问题)|what's wrong", True),
        (r"check this .*PR|XSS", True),
    ]

    def run(prompt):
        marker = "【用户输入】"
        user_input = prompt.rsplit(marker, 1)[1] if marker in prompt else prompt
        for pat, trig in rules:
            if re.search(pat, user_input, re.IGNORECASE):
                return json.dumps({"skill_triggered": trig})
        return json.dumps({"skill_triggered": False})
    return run


def make_http_runner():
    url = os.environ.get("REVIEW_TEST_LLM_URL")
    if not url:
        raise SystemExit("http runner 需要设置环境变量 REVIEW_TEST_LLM_URL")
    key = os.environ.get("REVIEW_TEST_LLM_KEY", "")

    def run(prompt):
        body = json.dumps({
            "model": os.environ.get("REVIEW_TEST_LLM_MODEL", "default"),
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
        }).encode("utf-8")
        req = urllib.request.Request(url, data=body, method="POST")
        req.add_header("Content-Type", "application/json")
        if key:
            req.add_header("Authorization", "Bearer %s" % key)
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            return ""
    return run


def load_responses(path):
    """兼容两种回填格式：{"id": [raw...]} 或 [{"id", "responses": [raw...]}]。"""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return data
    out = {}
    for item in data:
        raw = item.get("responses") or ([item["raw"]] if "raw" in item else [])
        out[item["id"]] = raw
    return out


def load_baseline():
    """读取盲录的真实模型基线：{"meta": {...}, "responses": {case_id: [raw, ...]}}。"""
    if not BASELINE.exists():
        raise SystemExit("recorded runner 缺少基线文件: %s" % BASELINE)
    data = json.loads(BASELINE.read_text(encoding="utf-8"))
    responses = data.get("responses") or {}
    if not responses:
        raise SystemExit("基线文件没有 responses: %s" % BASELINE)
    empty = sorted(k for k, v in responses.items() if not v)
    if empty:
        raise SystemExit("基线中以下用例缺少响应: %s" % ", ".join(empty))
    return responses


def score(reports):
    tp = fp = tn = fn = 0
    for r in reports:
        exp, got = r["expected"]["skill_triggered"], r["got"]["skill_triggered"]
        if exp and got:
            tp += 1
        elif exp and not got:
            fn += 1
        elif got:
            fp += 1
        else:
            tn += 1
    recall = tp / float(tp + fn) if tp + fn else 0.0
    precision = tp / float(tp + fp) if tp + fp else 0.0
    f1 = 2 * recall * precision / (recall + precision) if recall + precision else 0.0
    return {
        "recall": round(recall, 3), "precision": round(precision, 3), "f1": round(f1, 3),
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "false_negative_cases": [r["id"] for r in reports
                                 if r["expected"]["skill_triggered"] and not r["got"]["skill_triggered"]],
        "false_positive_cases": [r["id"] for r in reports
                                 if not r["expected"]["skill_triggered"] and r["got"]["skill_triggered"]],
    }


def write_report(report, runner):
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    for name in ("trigger-%s.json" % ts, "trigger-latest.json"):
        (RESULTS_DIR / name).write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    m = report["metrics"]
    lines = [
        "# code-review-playbook 触发召回报告", "",
        "- 时间：%s" % ts,
        "- runner：%s" % runner,
        "- 用例数：%d（正例 %d / 负例 %d）" % (
            len(report["cases"]), m["tp"] + m["fn"], m["tn"] + m["fp"]),
        "- recall：%.3f  precision：%.3f  f1：%.3f" % (m["recall"], m["precision"], m["f1"]),
        "- 混淆：TP=%d FP=%d TN=%d FN=%d" % (m["tp"], m["fp"], m["tn"], m["fn"]),
        "",
        "| 用例 | 语言 | 期望 | 实际 | 结论 |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in report["cases"]:
        lines.append("| %s | %s | %s | %s | %s |" % (
            r["id"], r["lang"], r["expected"]["skill_triggered"],
            r["got"]["skill_triggered"], "PASS" if r["status"] == "pass" else "FAIL"))
    md = RESULTS_DIR / ("trigger-%s.md" % ts)
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    (RESULTS_DIR / "trigger-latest.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return md


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runner", default="recorded",
                    choices=["recorded", "mock", "manual", "http"])
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--export-only", action="store_true")
    ap.add_argument("--responses", help="manual 模式：回填的响应文件 {id: [raw, ...]}")
    ap.add_argument("--filter", help="只跑 id 含该子串的用例")
    args = ap.parse_args()

    desc = load_description()
    cases = load_cases()
    if args.filter:
        cases = [c for c in cases if args.filter in c["id"]]
    if not cases:
        raise SystemExit("没有匹配的用例")

    if args.runner == "manual" and args.export_only:
        out = RESULTS_DIR / "trigger-prompts.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = [{"id": c["id"], "prompt": build_prompt(c, desc), "responses": []} for c in cases]
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print("已导出 %d 条 prompts 到 %s" % (len(payload), out))
        return 0

    runner = None
    responses = None
    if args.runner == "mock":
        runner = make_mock_runner()
    elif args.runner == "http":
        runner = make_http_runner()
    elif args.runner == "recorded":
        responses = load_baseline()
        recorded_runs = max(len(v) for v in responses.values())
        if args.runs > recorded_runs:
            raise SystemExit(
                "recorded 基线每例只录制了 %d 次运行，--runs %d 无对应数据；"
                "请用 --runs %d 或先重录基线" % (recorded_runs, args.runs, recorded_runs))
    else:
        if not args.responses:
            raise SystemExit("manual 评分需要 --responses")
        responses = load_responses(args.responses)

    reports = []
    for c in cases:
        prompt = build_prompt(c, desc)
        decisions = []
        for i in range(args.runs):
            if responses is not None:
                seq = responses.get(c["id"], [])
                raw = seq[i] if i < len(seq) else (seq[0] if seq else "")
            else:
                raw = runner(prompt)
            decisions.append(parse_decision(raw))

        valid = [d for d in decisions if d]
        if valid:
            got = {"skill_triggered": sum(1 for d in valid if d["skill_triggered"]) * 2 > len(valid)}
        else:
            got = {"skill_triggered": False}

        exp = {"skill_triggered": bool(c["expected"]["skill_triggered"])}
        reports.append({
            "id": c["id"], "lang": c.get("lang", "?"), "prompt": c["prompt"],
            "expected": exp, "got": got,
            "status": "pass" if got == exp else ("unresolved" if not valid else "fail"),
            "runs": len(decisions),
            "raw": [d if d else "PARSE_FAIL" for d in decisions],
        })

    metrics = score(reports)
    report = {"skill": "code-review-playbook", "runner": args.runner, "runs": args.runs,
              "metrics": metrics, "cases": reports}
    md_path = write_report(report, args.runner)

    print()
    print("=" * 64)
    print("code-review-playbook 触发召回测试（runner=%s, runs=%d, cases=%d）"
          % (args.runner, args.runs, len(reports)))
    print("  recall    = %.3f  (TP=%d FN=%d)" % (metrics["recall"], metrics["tp"], metrics["fn"]))
    print("  precision = %.3f  (FP=%d TN=%d)" % (metrics["precision"], metrics["fp"], metrics["tn"]))
    print("  f1        = %.3f" % metrics["f1"])
    fails = [r for r in reports if r["status"] != "pass"]
    if fails:
        print("  未通过用例：")
        for r in fails:
            print("    - %s [%s] expected=%s got=%s" % (
                r["id"], r["status"], r["expected"]["skill_triggered"], r["got"]["skill_triggered"]))
    print("  报告：%s" % md_path)
    print("=" * 64)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
