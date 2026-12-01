#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""L1 静态结构校验：不依赖 LLM，确定性断言，可进 CI。

校验内容：
1. Skill 文件结构完整性（SKILL.md + references 实测枚举，不写死清单）
2. frontmatter 必备键（name / version / description）
3. 代码围栏成对闭合
4. 一级标题唯一，且不在围栏内
5. 顶层节号（## N.）严格递增、无重号
6. 内部相对链接有效性
7. 正文反引号内的 `.md` 引用可解析，`#§N` 锚点能找到对应节号
8. 每份 reference 都被路由（无无人加载的孤儿文档）
9. 关键章节与 🔴 阶段门存在
10. 用例 source 指针的节号可解析
11. 测试用例 lint（JSON 合法、id 唯一、字段齐全、断言 kind 合法、正则可编译）
12. 触发 prompt 集 lint（id 唯一、含 prompt/expected/checks，checks 键合法）
13. 不允许残留 `.en.md`

用法：
    python test/run_static.py            # 运行全部静态检查
    python test/run_static.py --verbose  # 额外打印通过项明细
"""
import argparse
import io
import json
import re
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
REF_DIR = SKILL_ROOT / "references"
CASE_DIR = SKILL_ROOT / "test" / "cases" / "rules"

VALID_ASSERTION_KINDS = {"regex_present", "regex_absent", "local_judge", "llm_judge"}
ASSERTION_KEYS = {"kind", "pattern", "desc", "checks", "exempt_negation",
                  "criterion", "evidence_required"}
JUDGE_CHECK_KEYS = {"must_contain", "must_contain_all", "must_not_contain",
                    "must_match", "must_not_match"}
NEGATION_KINDS = {"regex_absent", "local_judge"}
VALID_RULE_TYPES = {"MUST", "MUST_NOT"}
PROMPT_CHECK_KEYS = {"must_contain", "must_contain_all", "must_not_contain",
                     "must_match", "must_not_match"}
VALID_TRIGGER_TYPES = {"positive", "boundary", "negative"}
VALID_TRIGGER_ROUTES = {"sdd", "design", "coding", "review-handoff", "test",
                        "storage", "concurrency", "maven", "default", "none"}
TRIGGER_BASELINE = SKILL_ROOT / "test" / "fixtures" / "trigger-baseline.json"

EXPECTED_SKILL_SECTIONS = [
    "Project Parameter Conventions",
    "SDD Development Workflow",
    "Core Coding Constraints",
    "Quick Reference",
    "Typical Usage Examples",
    "STOP",
]

results = []
warnings = []

H1 = re.compile(r"^# ")
NUM_HEADING = re.compile(r"^\s*#{1,4}\s*(\d+(?:\.\d+)*)\.?\s*(.*)$")
SUB_HEADING = re.compile(r"^###\s+(\d+\.\d+)")
SUB4_HEADING = re.compile(r"^####\s+(\d+\.\d+\.\d+)")
FREE_REF = re.compile(r"§(\d+(?:\.\d+)*)")
NEAR_FILE = re.compile(r"([A-Za-z][\w.-]*\.md|[a-z][\w-]*-guide)")


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    return ok


def warn(name, detail):
    warnings.append((name, detail))


def doc_files():
    return [p for p in [SKILL_ROOT / "SKILL.md"] + sorted(REF_DIR.glob("*.md")) if p.is_file()]


def fence_flags(lines):
    """返回与行等长的布尔表：该行是否位于代码围栏内（围栏标记行自身记为 True）。"""
    infence, flags = False, []
    for ln in lines:
        if ln.strip().startswith("```"):
            flags.append(True)
            infence = not infence
        else:
            flags.append(infence)
    return flags


def check_files():
    docs = doc_files()
    check("file: SKILL.md", (SKILL_ROOT / "SKILL.md").is_file())
    check("file_count: docs>=2", len(docs) >= 2, "实测文档 %d" % len(docs))
    check("file: test/run_rules.py", (SKILL_ROOT / "test" / "run_rules.py").is_file())
    check("file: test/run_behaviour.py", (SKILL_ROOT / "test" / "run_behaviour.py").is_file())
    check("file: test/run_trigger.py", (SKILL_ROOT / "test" / "run_trigger.py").is_file())
    check("file: test/lib/harness.py", (SKILL_ROOT / "test" / "lib" / "harness.py").is_file())


def check_frontmatter():
    text = io.open(SKILL_ROOT / "SKILL.md", encoding="utf-8").read()
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        check("frontmatter: present", False, "SKILL.md 首行不是 ---")
        return
    body = "\n".join(lines[1:40])
    for key in ("name", "description"):
        check("frontmatter: %s" % key, re.search(r"^%s:" % key, body, re.M) is not None,
              "缺少 %s" % key)
    meta = re.search(r"^metadata:[ \t]*\n((?:[ \t]+\S.*(?:\n|$))*)", body, re.M)
    has_meta_version = bool(meta) and re.search(
        r"^[ \t]+version:[ \t]*\S+", meta.group(1), re.M) is not None
    check("frontmatter: metadata.version", has_meta_version, "缺少 metadata.version")


def check_structure():
    for p in doc_files():
        lines = io.open(p, encoding="utf-8").read().splitlines()
        flags = fence_flags(lines)
        fences = sum(1 for ln in lines if ln.strip().startswith("```"))
        check("fence_balanced: %s" % p.name, fences % 2 == 0, "围栏数 %d 为奇数" % fences)
        h1 = [i for i, ln in enumerate(lines) if not flags[i] and H1.match(ln)]
        check("h1_unique: %s" % p.name, len(h1) == 1, "H1 数量 %d" % len(h1))
        nums = [m.group(1) for i, ln in enumerate(lines) if not flags[i]
                for m in [NUM_HEADING.match(ln)] if m]
        top = [n for n in nums if "." not in n]
        ok = all(int(a) < int(b) for a, b in zip(top, top[1:])) and len(top) == len(set(top))
        check("heading_order: %s" % p.name, ok, "顶层节号 %s" % top)
        if p.name == "SKILL.md":
            cont = bool(top) and top == [str(int(top[0]) + i) for i in range(len(top))]
            check("heading_contiguous: SKILL.md", cont, "顶层节号 %s 不连续" % top)
        subs = [tuple(int(x) for x in m.group(1).split("."))
                for i, ln in enumerate(lines) if not flags[i]
                for m in [SUB_HEADING.match(ln)] if m]
        sub_ok = all(a < b for a, b in zip(subs, subs[1:]))
        check("heading_order_sub: %s" % p.name, sub_ok,
              "子节号 %s" % [".".join(map(str, s)) for s in subs])
        subs4 = [tuple(int(x) for x in m.group(1).split("."))
                 for i, ln in enumerate(lines) if not flags[i]
                 for m in [SUB4_HEADING.match(ln)] if m]
        sub4_ok = all(a < b for a, b in zip(subs4, subs4[1:]))
        check("heading_order_sub4: %s" % p.name, sub4_ok,
              "四级节号 %s" % [".".join(map(str, s)) for s in subs4])


def check_en_residue():
    leftovers = sorted(p.name for p in SKILL_ROOT.rglob("*.en.md"))
    check("en_residue: none", not leftovers, "残留 %s" % leftovers)


def check_links():
    md_link = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
    for p in doc_files() + [SKILL_ROOT / "test" / "README.md"]:
        if not p.is_file():
            continue
        text = io.open(p, encoding="utf-8").read()
        for _label, target in md_link.findall(text):
            if target.startswith(("http://", "https://", "file://", "#", "mailto:")):
                continue
            tgt = (p.parent / target.split("#")[0]).resolve()
            check("link_ok: %s -> %s" % (p.name, target), tgt.exists(),
                  "链接目标不存在: %s" % tgt)


def check_ref_mentions():
    """正文反引号内的 `.md`：只校验本 Skill 拥有的文档（references 下真实存在的文件）。"""
    mention = re.compile(r"`([^`\s]+\.md)(?:#([^`\s]+))?`")
    ref_basenames = {p.name for p in REF_DIR.glob("*.md")}
    for p in doc_files():
        text = io.open(p, encoding="utf-8").read()
        flags = fence_flags(text.splitlines())
        for i, line in enumerate(text.splitlines()):
            if flags[i]:
                continue
            for name, frag in mention.findall(line):
                base = Path(name).name
                owned = base in ref_basenames or base == "SKILL.md"
                if not owned:
                    continue
                target = SKILL_ROOT / "SKILL.md" if base == "SKILL.md" else REF_DIR / base
                check("ref_ok: %s:%d -> %s" % (p.name, i + 1, name), target.is_file(),
                      "引用目标不存在")
                if frag and target.is_file():
                    m = re.search(r"(\d+(?:\.\d+)*)", frag)
                    if m:
                        heads = {h.group(1) for h in
                                 (NUM_HEADING.match(ln) for ln in
                                  io.open(target, encoding="utf-8").read().splitlines()) if h}
                        check("ref_frag: %s:%d -> %s" % (p.name, i + 1, name + "#" + frag),
                              m.group(1) in heads, "目标文件无 §%s" % m.group(1))


def check_routing_coverage():
    docs = {p.name: io.open(p, encoding="utf-8").read() for p in doc_files()}
    skill = docs.get("SKILL.md", "")
    for p in sorted(REF_DIR.glob("*.md")):
        elsewhere = sorted(n for n, t in docs.items()
                           if n not in (p.name, "SKILL.md") and p.name in t)
        in_skill = p.name in skill
        check("reachable: %s" % p.name, in_skill or bool(elsewhere),
              "SKILL.md 与其他文档均未提到，属死文档")
        if not in_skill:
            warn("routed_in_SKILL: %s" % p.name,
                 "SKILL.md 未直接路由，仅靠转引可达：%s" % (", ".join(elsewhere) or "无"))


def check_sections():
    text = io.open(SKILL_ROOT / "SKILL.md", encoding="utf-8").read()
    for sec in EXPECTED_SKILL_SECTIONS:
        check("section: SKILL.md#%s" % sec, sec in text, "章节缺失")
    check("marker: STOP present", "🔴 STOP" in text, "缺少 🔴 STOP 阶段门标记")


def load_cases():
    cases = []
    for f in sorted(CASE_DIR.glob("*.json")):
        try:
            data = json.loads(io.open(f, encoding="utf-8").read())
        except json.JSONDecodeError as e:
            check("rule_json_valid: %s" % f.name, False, str(e))
            continue
        check("rule_json_valid: %s" % f.name, True)
        for c in data.get("cases", []):
            c["_file"] = f.name
            cases.append(c)
    return cases


def check_case_sources(cases):
    heads = {}
    for p in doc_files():
        nums = set()
        for ln in io.open(p, encoding="utf-8").read().splitlines():
            m = NUM_HEADING.match(ln)
            if m:
                nums.add(m.group(1))
        heads[p.name] = nums
    for c in cases:
        src = c.get("source", "")
        fname = src.split("#")[0]
        check("case_src_file: %s -> %s" % (c.get("id", "?"), fname or "<空>"),
              fname in heads, "source 指向的文件不存在")
        frag = src.split("#", 1)[1] if "#" in src else ""
        m = re.search(r"(\d+(?:\.\d+)*)", frag)
        if fname in heads and m:
            check("case_src_sec: %s -> %s#%s" % (c.get("id", "?"), fname, m.group(1)),
                  m.group(1) in heads[fname], "目标文件无 §%s" % m.group(1))


def check_free_refs(cases):
    """自由文本中的 §N.M 引用必须能在目标文档里找到对应节号。

    解析规则：引用前 40 字符内出现文件名（`xxx.md` 或 `xxx-guide`）则校验该文件，
    否则默认校验 SKILL.md；不属于本 Skill 的文档直接跳过。覆盖用例的
    rule/desc/note、断言 desc 以及 prompt 的 expected/note——这些字段此前不校验，
    重编号后容易残留旧节号。
    """
    heads = {}
    for p in doc_files():
        nums = set()
        for ln in io.open(p, encoding="utf-8").read().splitlines():
            m = NUM_HEADING.match(ln)
            if m:
                nums.add(m.group(1))
        heads[p.name] = nums

    def resolve(text, start):
        files = NEAR_FILE.findall(text[max(0, start - 40):start])
        if not files:
            return "SKILL.md"
        name = files[-1]
        return name if name.endswith(".md") else name + ".md"

    items = []
    for c in cases:
        cid = c.get("id", "?")
        for key in ("rule", "note"):
            if isinstance(c.get(key), str):
                items.append(("%s.%s" % (cid, key), c[key]))
        for i, a in enumerate(c.get("assertions", [])):
            if isinstance(a.get("desc"), str):
                items.append(("%s.assertions[%d]" % (cid, i), a["desc"]))
    prompts_path = SKILL_ROOT / "test-prompts.json"
    if prompts_path.is_file():
        for p in json.loads(io.open(prompts_path, encoding="utf-8").read()):
            for key in ("expected", "note"):
                if isinstance(p.get(key), str):
                    items.append(("prompt %s.%s" % (p.get("id"), key), p[key]))

    for label, text in items:
        for m in FREE_REF.finditer(text):
            target = resolve(text, m.start())
            if target not in heads:
                continue
            check("free_ref_ok: %s -> %s#%s" % (label, target, m.group(1)),
                  m.group(1) in heads[target], "%s 无 §%s" % (target, m.group(1)))


def check_rule_cases(cases):
    ids = set()
    subdomains = {}
    rule_types = {"MUST": 0, "MUST_NOT": 0}
    for c in cases:
        cid = c.get("id", "<no-id>")
        check("rule_id_unique: %s" % cid, cid not in ids, "id 重复")
        ids.add(cid)
        missing = [k for k in ("subdomain", "rule_type", "source", "rule", "prompt", "assertions")
                   if k not in c]
        check("rule_fields: %s" % cid, not missing, "缺少 %s" % missing)
        rt = c.get("rule_type")
        check("rule_type_valid: %s" % cid, rt in VALID_RULE_TYPES, "非法 rule_type: %s" % rt)
        if rt in rule_types:
            rule_types[rt] += 1
        sd = c.get("subdomain", "?")
        subdomains[sd] = subdomains.get(sd, 0) + 1
        asserts = c.get("assertions", [])
        check("rule_has_assertions: %s" % cid, len(asserts) >= 1, "无断言")
        for i, a in enumerate(asserts):
            kind = a.get("kind")
            check("rule_assert_kind: %s[%d]" % (cid, i), kind in VALID_ASSERTION_KINDS,
                  "非法 kind: %s" % kind)
            if kind in ("regex_present", "regex_absent"):
                pat = a.get("pattern")
                try:
                    re.compile(pat or "")
                    check("rule_regex_compiles: %s[%d]" % (cid, i), bool(pat), "pattern 为空")
                except re.error as e:
                    check("rule_regex_compiles: %s[%d]" % (cid, i), False, str(e))
            if kind == "local_judge":
                check("rule_local_checks: %s[%d]" % (cid, i), bool(a.get("checks")),
                      "local_judge 缺 checks")
            if kind == "llm_judge":
                check("rule_judge_criterion: %s[%d]" % (cid, i), bool(a.get("criterion")),
                      "llm_judge 缺 criterion")
            unknown = sorted(set(a) - ASSERTION_KEYS)
            check("assertion_keys: %s[%d]" % (cid, i), not unknown,
                  "未知字段 %s（拼错会静默失效）" % unknown)
            if "exempt_negation" in a:
                ok = isinstance(a["exempt_negation"], bool) and kind in NEGATION_KINDS
                check("exempt_negation: %s[%d]" % (cid, i), ok,
                      "必须为 bool 且仅用于 %s" % sorted(NEGATION_KINDS))
            if kind == "local_judge":
                bad = sorted(set(a.get("checks") or {}) - JUDGE_CHECK_KEYS)
                check("judge_checks_keys: %s[%d]" % (cid, i), not bad,
                      "未知 checks 字段 %s" % bad)
    for sd, n in sorted(subdomains.items()):
        check("subdomain_covered: %s" % sd, n >= 1, "该子域无用例")
    check("rule_type_balance: MUST>=10", rule_types["MUST"] >= 10, "%d" % rule_types["MUST"])
    check("rule_type_balance: MUST_NOT>=10", rule_types["MUST_NOT"] >= 10,
          "%d" % rule_types["MUST_NOT"])
    check("case_count: >=20", len(cases) >= 20, "仅 %d 条" % len(cases))


def check_prompts(cases):
    case_ids = {c["id"] for c in cases}
    path = SKILL_ROOT / "test-prompts.json"
    try:
        data = json.loads(io.open(path, encoding="utf-8").read())
    except (OSError, json.JSONDecodeError) as e:
        check("prompts_json_valid", False, str(e))
        return
    check("prompts_json_valid", True)
    ids = set()
    for p in data:
        pid = p.get("id")
        check("prompt_id_unique: %s" % pid, pid not in ids, "id 重复")
        ids.add(pid)
        check("prompt_fields: %s" % pid, bool(p.get("prompt")) and bool(p.get("expected")),
              "缺 prompt/expected")
        checks = p.get("checks") or {}
        check("prompt_checks: %s" % pid, bool(checks), "缺 checks")
        bad = sorted(k for k in checks if k not in PROMPT_CHECK_KEYS)
        check("prompt_checks_keys: %s" % pid, not bad, "非法 key: %s" % bad)
        pins = p.get("match_cases")
        if pins is not None:
            shape_ok = isinstance(pins, list) and bool(pins) and all(isinstance(x, str) for x in pins)
            check("prompt_match_cases_shape: %s" % pid, shape_ok, "match_cases 必须是非空字符串数组")
            if shape_ok:
                unknown = [x for x in pins if x not in case_ids]
                check("prompt_match_cases_refs: %s" % pid, not unknown, "未知用例 id: %s" % unknown)
    check("prompt_count: >=5", len(data) >= 5, "仅 %d 条" % len(data))


def check_trigger_cases():
    """触发用例 lint + 盲录基线覆盖校验（缺条目会让门禁悄悄变松）。"""
    all_ids, ids = set(), []
    total = pos = neg = boundary = 0
    covered_routes = set()
    for tf in sorted(CASE_DIR.parent.glob("triggers*.json")):
        try:
            data = json.loads(io.open(tf, encoding="utf-8").read())
        except json.JSONDecodeError as e:
            check("trigger_json_valid: %s" % tf.name, False, str(e))
            continue
        check("trigger_json_valid: %s" % tf.name, True)
        for c in data.get("cases", []):
            total += 1
            cid = c.get("id", "<no-id>")
            check("trigger_id_unique: %s" % cid, cid not in all_ids, "id 重复")
            all_ids.add(cid)
            ids.append(cid)
            check("trigger_fields: %s" % cid,
                  all(k in c for k in ("id", "type", "expected", "prompt")),
                  "缺少 id/type/expected/prompt")
            t = c.get("type")
            if t == "positive":
                pos += 1
            elif t == "negative":
                neg += 1
            elif t == "boundary":
                boundary += 1
            check("trigger_type_valid: %s" % cid, t in VALID_TRIGGER_TYPES,
                  "非法 type: %s" % t)
            exp = c.get("expected") or {}
            triggered, route = exp.get("skill_triggered"), exp.get("route")
            check("trigger_route_valid: %s" % cid, route in VALID_TRIGGER_ROUTES,
                  "非法 route: %s" % route)
            check("trigger_triggered_bool: %s" % cid, isinstance(triggered, bool),
                  "skill_triggered 必须为 JSON 布尔值")
            if isinstance(triggered, bool):
                check("trigger_route_consistent: %s" % cid,
                      (route == "none") == (not triggered),
                      "触发与 route 不一致：triggered=%s route=%s" % (triggered, route))
            if t == "positive":
                check("trigger_positive_triggered: %s" % cid, triggered is True,
                      "正例应触发")
            if t == "negative":
                check("trigger_negative_not_triggered: %s" % cid, triggered is False,
                      "负例不应触发")
            if t in ("positive", "boundary") and triggered and route != "none":
                covered_routes.add(route)
    check("trigger_coverage: 正例>=15", pos >= 15, "正例仅 %d 条" % pos)
    check("trigger_coverage: 负例>=5", neg >= 5, "负例仅 %d 条" % neg)
    check("trigger_coverage: 边界>=3", boundary >= 3, "边界仅 %d 条" % boundary)
    for r in sorted(VALID_TRIGGER_ROUTES - {"none"}):
        check("trigger_route_covered: %s" % r, r in covered_routes,
              "路由 %s 无正例覆盖" % r)

    try:
        baseline = json.loads(io.open(TRIGGER_BASELINE, encoding="utf-8").read())
    except (OSError, json.JSONDecodeError) as e:
        check("trigger_baseline_valid", False, str(e))
        return total, pos, boundary, neg
    check("trigger_baseline_valid", True)
    responses = baseline.get("responses") or {}
    missing = [cid for cid in ids if not responses.get(cid)]
    check("trigger_baseline_covers_all", not missing,
          "缺少响应（recorded 门禁会失败）: %s" % missing)
    unknown = sorted(set(responses) - all_ids)
    check("trigger_baseline_no_orphan", not unknown, "基线多出未知用例: %s" % unknown)
    return total, pos, boundary, neg


def check_readme_counts(n_trigger, n_pos, n_boundary, n_neg):
    """test/README.md 声明的各项计数必须与本次实测一致（docs/checks 项自身计入总数）。"""
    text = io.open(SKILL_ROOT / "test" / "README.md", encoding="utf-8").read()
    m = re.search(r"触发用例\s*(\d+)\s*条（(\d+) 正例 \+ (\d+) 边界 \+ (\d+) 负例）", text)
    got = tuple(int(x) for x in m.groups()) if m else None
    actual = (n_trigger, n_pos, n_boundary, n_neg)
    check("readme_counts: trigger cases", got == actual,
          "README 声明 %s，实测应为 %s" % (got or "<未找到>", actual))

    m = re.search(r"(\d+)\s*份文档\s*/\s*(\d+)\s*项检查", text)
    expected = (len(doc_files()), len(results) + 1)
    ok = bool(m) and (int(m.group(1)), int(m.group(2))) == expected
    check("readme_counts: docs/checks", ok,
          "README 声明 %s，实测应为 %d 份文档 / %d 项检查"
          % ("/".join(m.groups()) if m else "<未找到>", expected[0], expected[1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()

    check_files()
    check_frontmatter()
    check_structure()
    check_en_residue()
    check_links()
    check_ref_mentions()
    check_routing_coverage()
    check_sections()
    cases = load_cases()
    check_case_sources(cases)
    check_free_refs(cases)
    check_rule_cases(cases)
    check_prompts(cases)
    trigger_counts = check_trigger_cases()
    check_readme_counts(*trigger_counts)

    failed = [r for r in results if not r[1]]
    passed = len(results) - len(failed)

    if args.verbose:
        for name, ok, detail in results:
            line = "[%s] %s" % ("PASS" if ok else "FAIL", name)
            if detail and not ok:
                line += "  <- %s" % detail
            print(line)

    print()
    print("=" * 60)
    print("静态检查结果: %d passed, %d failed, 共 %d 项" % (passed, len(failed), len(results)))
    print("文档: %d 份 | 规约用例: %d 条" % (len(doc_files()), len(cases)))
    if warnings:
        print()
        print("提醒（不计入失败）:")
        for name, detail in warnings:
            print("  [WARN] %s  <- %s" % (name, detail))
    if failed:
        print()
        print("失败项:")
        for name, _, detail in failed:
            print("  - %s: %s" % (name, detail))
    print("=" * 60)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.exit(main())
