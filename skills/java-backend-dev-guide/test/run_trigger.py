#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""L2 触发场景召回率测试。

测试方式：把每条 prompt 交给"装载了 Skill 列表 + java-backend-dev-guide SKILL.md 路由表"的模型，
要求其只输出 JSON 路由决策 {"skill_triggered": bool, "route": str}，与 expected 比对，
计算召回率、精确率、场景路由准确率与混淆矩阵。

模型接入（适配器模式，四选一）：
  --runner recorded  回放 test/fixtures/trigger-baseline.json 中的真实模型基线（CI 默认，无需网络）
  --runner mock      用内置 mock（基于关键词规则）自测框架，不消耗真实模型
  --runner manual    离线模式：导出 prompts 到文件，人工/外部跑完后回填 responses 再评分
  --runner http      通过 HTTP 端点调用（需设 SKILL_TEST_LLM_URL，可选 SKILL_TEST_LLM_KEY）

用法：
    python test/run_trigger.py --runner recorded
    python test/run_trigger.py --runner mock
    python test/run_trigger.py --runner manual --export-only
    python test/run_trigger.py --runner manual --responses test/results/trigger-responses.json
    python test/run_trigger.py --runner http --runs 3
"""
import argparse
import io
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

TEST_DIR = Path(__file__).resolve().parent
SKILL_ROOT = TEST_DIR.parent
TRIGGER_GLOB = TEST_DIR / "cases" / "triggers*.json"
BASELINE = TEST_DIR / "fixtures" / "trigger-baseline.json"
REPORT = TEST_DIR / "results" / "trigger-report.json"

DECISION_INSTRUCTION = """你是 Skill 路由分类器。下面是可用 Skill 的描述与 java-backend-dev-guide 的场景路由表。
判断【用户输入】是否应触发 java-backend-dev-guide，以及触发后应路由到哪个场景。

可用 Skill：
- java-backend-dev-guide：通用 Java 后端项目规范（Spring Boot + DDD），覆盖 SDD 工作流、编码红线、存储操作（MySQL/Redis/ES/MongoDB/HBase）、并发与一致性、Maven 依赖管理、单元测试、安全门。触发词：Java 后端开发、SpringBoot、DDD、写接口、分层架构、单元测试、代码规范、SDD 流程。边界：不覆盖纯前端 / 脚本 / 纯文档修改；代码评审交接 code-review-playbook，但评审请求仍触发本 Skill 并路由 review-handoff。

java-backend-dev-guide 场景路由 id：
- sdd：新功能 / 新模块 / 架构变更，需先产出 spec.md
- design：方案选型 / 架构决策 / 概要设计
- coding：写具体实现代码 / 快速路径小改动
- review-handoff：代码评审请求 → 声明不在本 Skill 范围并交接
- test：写或补充单元测试
- storage：存储操作（MySQL/Redis/ES/MongoDB/HBase）
- concurrency：并发 / 线程池 / 分布式锁 / 批处理
- maven：Maven / 依赖管理 / 版本与 BOM
- default：以上都不匹配的 Java 后端问题
- none：不触发本 Skill

规则：
- 纯前端（Vue/React/TypeScript/npm）、Python/Go 等非 Java 后端任务、git 操作、PRD/需求文档、闲聊不触发。
- 纯文档修改（README/CHANGELOG）、仅 yaml/properties 配置调整、仅 POM 版本号同步（无插件/依赖变更）不触发。
- 未显式提到本 Skill 名称、但属于 Java 后端开发 / 排查 / 规范类任务时仍触发，按场景路由。
- 代码评审请求仍触发本 Skill，路由 review-handoff。
- 纯 MySQL 查询优化 / 索引设计属于 storage。

只输出一行 JSON，不要解释：
{"skill_triggered": true|false, "route": "<上述 id 之一>"}

【用户输入】
"""


def build_prompt(case):
    return DECISION_INSTRUCTION + case["prompt"]


def load_cases():
    cases = []
    for p in sorted(TRIGGER_GLOB.parent.glob("triggers*.json")):
        cases.extend(json.loads(io.open(str(p), encoding="utf-8").read())["cases"])
    return cases


def parse_decision(text):
    if not text:
        return None
    t = text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", t, re.DOTALL)
    if fence:
        t = fence.group(1)
    try:
        m = json.JSONDecoder()
        obj, _ = m.raw_decode(t[t.index("{"):])
    except (ValueError, IndexError):
        return None
    if not isinstance(obj, dict):
        return None
    return {
        "skill_triggered": bool(obj.get("skill_triggered")),
        "route": obj.get("route", "none"),
    }


def make_mock_runner():
    """基于关键词的 mock 分类器，仅用于自测框架管线。"""
    rules = [
        (r"pom\.xml.*版本号|只改.*版本号|版本号.*同步", {"skill_triggered": False, "route": "none"}),
        (r"Vue|React|TypeScript|npm|Python|Go 代码|爬虫|git rebase|PRD|天气|README|CHANGELOG|yaml|properties",
         {"skill_triggered": False, "route": "none"}),
        (r"Review|评审|看看这段.*代码|代码有没有问题",
         {"skill_triggered": True, "route": "review-handoff"}),
        (r"单元测试|测试用例|JUnit",
         {"skill_triggered": True, "route": "test"}),
        (r"新增|新功能|新模块|需求",
         {"skill_triggered": True, "route": "sdd"}),
        (r"方案|架构|设计",
         {"skill_triggered": True, "route": "design"}),
        (r"并发|线程池|CompletableFuture|分布式锁|批处理",
         {"skill_triggered": True, "route": "concurrency"}),
        (r"Maven|pom\.xml|依赖|BOM",
         {"skill_triggered": True, "route": "maven"}),
        (r"MySQL|MyBatis|SQL|Redis|Elasticsearch|MongoDB|HBase|索引|缓存",
         {"skill_triggered": True, "route": "storage"}),
        (r"写一个|实现|接口|Service|Controller|Mapper|代码",
         {"skill_triggered": True, "route": "coding"}),
        (r"Java|Spring|后端|异常|日志",
         {"skill_triggered": True, "route": "default"}),
    ]

    def run(prompt):
        marker = "【用户输入】"
        user_input = prompt.rsplit(marker, 1)[1] if marker in prompt else prompt
        for pat, decision in rules:
            if re.search(pat, user_input):
                return json.dumps(decision, ensure_ascii=False)
        return json.dumps({"skill_triggered": False, "route": "none"}, ensure_ascii=False)
    return run


def make_http_runner():
    url = os.environ.get("SKILL_TEST_LLM_URL")
    key = os.environ.get("SKILL_TEST_LLM_KEY", "")
    if not url:
        raise SystemExit("http runner 需要设置环境变量 SKILL_TEST_LLM_URL")
    import urllib.request

    def run(prompt):
        body = json.dumps({
            "model": os.environ.get("SKILL_TEST_LLM_MODEL", "default"),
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
            return json.dumps(data)
    return run


def load_baseline(cases):
    """读取盲录的真实模型基线：{"meta": {...}, "responses": {case_id: [raw, ...]}}。"""
    if not BASELINE.exists():
        raise SystemExit("recorded runner 缺少基线文件: %s" % BASELINE)
    data = json.loads(BASELINE.read_text(encoding="utf-8"))
    responses = data.get("responses") or {}
    if not responses:
        raise SystemExit("基线文件没有 responses: %s" % BASELINE)
    missing = [c["id"] for c in cases if not responses.get(c["id"])]
    if missing:
        # 缺条目不得静默通过：否则新增用例永远不会被门禁发现
        raise SystemExit("基线缺少以下用例的响应: %s" % ", ".join(missing))
    return responses


def get_runner(name):
    if name == "mock":
        return make_mock_runner()
    if name == "http":
        return make_http_runner()
    if name in ("manual", "recorded"):
        return None
    raise SystemExit("未知 runner: %s" % name)


def score(case_reports):
    tp = fp = tn = fn = 0
    route_total = route_ok = 0
    confusion = defaultdict(lambda: defaultdict(int))
    for c in case_reports:
        exp = c["expected"]
        got = c.get("got") or {}
        et, gt = exp["skill_triggered"], got.get("skill_triggered")
        if et and gt:
            tp += 1
        elif et and not gt:
            fn += 1
        elif (not et) and gt:
            fp += 1
        else:
            tn += 1
        if et:
            route_total += 1
            confusion[exp["route"]][got.get("route", "?")] += 1
            if exp["route"] == got.get("route"):
                route_ok += 1
    recall = tp / float(tp + fn) if (tp + fn) else 0.0
    precision = tp / float(tp + fp) if (tp + fp) else 0.0
    f1 = 2 * recall * precision / (recall + precision) if (recall + precision) else 0.0
    route_acc = route_ok / float(route_total) if route_total else 0.0
    return {
        "trigger_recall": round(recall, 3),
        "trigger_precision": round(precision, 3),
        "trigger_f1": round(f1, 3),
        "route_accuracy": round(route_acc, 3),
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "confusion": {k: dict(v) for k, v in confusion.items()},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runner", default="recorded",
                    choices=["recorded", "mock", "manual", "http"])
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--export-only", action="store_true")
    ap.add_argument("--responses", help="manual 模式：回填的响应文件")
    ap.add_argument("--filter", help="只跑 id 含该子串的用例")
    args = ap.parse_args()

    cases = load_cases()
    if args.filter:
        cases = [c for c in cases if args.filter in c["id"]]

    if args.runner == "manual" and args.export_only:
        out = TEST_DIR / "results" / "trigger-prompts.json"
        payload = [{"id": c["id"], "prompt": build_prompt(c)} for c in cases]
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        print("已导出 %d 条 prompts 到 %s" % (len(payload), out))
        return 0

    runner = get_runner(args.runner)

    responses = None
    if args.runner == "manual":
        if not args.responses:
            raise SystemExit("manual 评分需要 --responses")
        responses = json.loads(Path(args.responses).read_text(encoding="utf-8"))
    elif args.runner == "recorded":
        responses = load_baseline(cases)
        recorded_runs = max(len(v) for v in responses.values())
        if args.runs > recorded_runs:
            raise SystemExit(
                "recorded 基线每例只录制了 %d 次运行，--runs %d 无对应数据；"
                "请用 --runs %d 或先重录基线" % (recorded_runs, args.runs, recorded_runs))

    case_reports = []
    for c in cases:
        prompt = build_prompt(c)
        run_decisions = []
        for i in range(args.runs):
            if responses is not None:
                seq = responses.get(c["id"], [])
                raw = seq[i] if i < len(seq) else (seq[0] if seq else "")
            else:
                raw = runner(prompt)
            run_decisions.append(parse_decision(raw))
        valid = [d for d in run_decisions if d]
        if valid:
            trig_votes = sum(1 for d in valid if d["skill_triggered"])
            got_trig = trig_votes * 2 > len(valid)
            route_votes = defaultdict(int)
            for d in valid:
                if d["skill_triggered"]:
                    route_votes[d["route"]] += 1
            got_route = max(route_votes, key=route_votes.get) if route_votes else "none"
            got = {"skill_triggered": got_trig, "route": got_route}
        else:
            got = {"skill_triggered": False, "route": "none"}
        exp = c["expected"]
        trig_ok = got["skill_triggered"] == exp["skill_triggered"]
        route_ok = (not exp["skill_triggered"]) or got["route"] == exp["route"]
        passed = trig_ok and route_ok
        case_reports.append({
            "id": c["id"], "type": c["type"], "prompt": c["prompt"],
            "expected": exp, "got": got,
            "status": "pass" if passed else ("unresolved" if not valid else "fail"),
            "flaky": len(set(json.dumps(d, sort_keys=True) for d in valid)) > 1,
        })

    metrics = score(case_reports)
    fails = [c for c in case_reports if c["status"] != "pass"]

    print()
    print("=" * 60)
    print("触发召回率测试（runner=%s, runs=%d）" % (args.runner, args.runs))
    print("  召回率 recall    = %.3f  (TP=%d FN=%d)" % (metrics["trigger_recall"],
                                                          metrics["tp"], metrics["fn"]))
    print("  精确率 precision = %.3f  (FP=%d TN=%d)" % (metrics["trigger_precision"],
                                                          metrics["fp"], metrics["tn"]))
    print("  F1               = %.3f" % metrics["trigger_f1"])
    print("  路由准确率       = %.3f" % metrics["route_accuracy"])
    if fails:
        print("  未通过用例：")
        for c in fails:
            print("    - %s [%s] expected=%s got=%s" % (
                c["id"], c["status"], c["expected"], c["got"]))
    print("=" * 60)

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps({
        "runner": args.runner,
        "runs": args.runs,
        "metrics": metrics,
        "cases": case_reports,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("报告已写入 %s" % REPORT)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.exit(main())
