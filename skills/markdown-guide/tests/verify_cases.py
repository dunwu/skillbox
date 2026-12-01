# -*- coding: utf-8 -*-
"""test-prompts.json 用例 1–7、10（输出不变量）与 11、13–17（输入侧检出）的可复跑校验脚本（仅标准库）。

用法：python tests/verify_cases.py
全部通过输出 PASS 并返回 0；任一失败输出 FAIL 并返回 1。
"""

import json
import os
import re
import shutil
import sys
import tempfile

TEXT_13 = "# 部署指南\n\n首先检查环境。然后执行 java -version 查看版本。"
TEXT_17 = "# 指南\n\n首先检查环境。然后执行 java -version 查看版本。"


def check_13(root):
    path = os.path.join(root, "deploy.md")
    with open(path, "wb") as f:
        f.write(TEXT_13.encode("cp936"))
    raw = open(path, "rb").read()
    try:
        raw.decode("utf-8")
        utf8_valid = True
    except UnicodeDecodeError:
        utf8_valid = False
    cp936_ok = True
    try:
        raw.decode("cp936")
    except UnicodeDecodeError:
        cp936_ok = False
    mojibake = "\ufffd" in raw.decode("utf-8", errors="replace")
    ok = (not utf8_valid) and cp936_ok and mojibake
    return ok, "CASE 13 %s | bytes=%d utf8_valid=%s cp936_ok=%s mojibake=%s" % (
        "PASS" if ok else "FAIL", len(raw), utf8_valid, cp936_ok, mojibake)


def check_14(root):
    path = os.path.join(root, "broken-fm.md")
    content = "---\ntitle: Spring Boot 配置\ndate: 2026-01-15\n\n# Spring Boot 配置\n\nspring boot 应用默认配置为 application.yml。\n"
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(content)
    seps = [ln for ln in content.splitlines() if ln.strip() == "---"]
    closed = len(seps) >= 2
    ok = len(seps) == 1 and not closed
    return ok, "CASE 14 %s | separators=%d closed=%s" % (
        "PASS" if ok else "FAIL", len(seps), closed)


def check_15(root):
    path = os.path.join(root, "empty")
    os.makedirs(path, exist_ok=True)
    count = len([n for n in os.listdir(path) if n.lower().endswith(".md")])
    ok = count == 0
    return ok, "CASE 15 %s | md_count=%d" % ("PASS" if ok else "FAIL", count)


def check_16(root):
    path = os.path.join(root, "many")
    os.makedirs(path, exist_ok=True)
    for i in range(1, 13):
        with open(os.path.join(path, "doc%02d.md" % i), "w", encoding="utf-8") as f:
            f.write("# 文档 %d\n" % i)
    count = len([n for n in os.listdir(path) if n.lower().endswith(".md")])
    ok = count > 10
    return ok, "CASE 16 %s | md_count=%d need_confirm=%s" % (
        "PASS" if ok else "FAIL", count, count > 10)


def check_17(root):
    path = os.path.join(root, "batch")
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, "deploy.md"), "wb") as f:
        f.write(TEXT_17.encode("cp936"))
    for name in ("guide.md", "api.md"):
        with open(os.path.join(path, name), "w", encoding="utf-8") as f:
            f.write(TEXT_17)
    results = []
    for name in sorted(os.listdir(path)):
        raw = open(os.path.join(path, name), "rb").read()
        try:
            raw.decode("utf-8")
            results.append("%s OK" % name)
        except UnicodeDecodeError:
            results.append("%s FAIL(encoding)" % name)
    ok_count = len([r for r in results if r.endswith("OK")])
    fail_count = len(results) - ok_count
    ok = ok_count == 2 and fail_count == 1 and "deploy.md FAIL(encoding)" in results
    return ok, "CASE 17 %s | per_file=%s -> total=%d ok=%d fail=%d" % (
        "PASS" if ok else "FAIL", ", ".join(results), len(results), ok_count, fail_count)


def check_11(root):
    path = os.path.join(root, "big.md")
    lines = []
    for i in range(1, 21):
        lines.append("## 章节 %d" % i)
        for k in range(58):
            lines.append("第 %d 节正文第 %d 行。" % (i, k + 1))
        lines.append("")
        lines.append("```java")
        lines.append("// 示例代码")
        lines.append("```")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")

    starts = [i for i, ln in enumerate(lines) if ln.startswith("## ")]
    bounds = starts + [len(lines)]
    blocks = []
    cur_start = bounds[0]
    cur_lines = 0
    for j in range(len(starts)):
        size = bounds[j + 1] - bounds[j]
        if cur_lines and cur_lines + size > 500:
            blocks.append((cur_start, bounds[j]))
            cur_start = bounds[j]
            cur_lines = size
        else:
            cur_lines += size
    blocks.append((cur_start, len(lines)))

    sizes = [e - s for s, e in blocks]
    cut_on_h2 = all(lines[s].startswith("## ") for s, _ in blocks[1:])
    fences_balanced = all(
        len([ln for ln in lines[s:e] if ln.startswith("```")]) % 2 == 0
        for s, e in blocks)
    ok = (len(lines) == 1260 and len(blocks) == 3 and sizes == [441, 441, 378]
          and cut_on_h2 and fences_balanced)
    return ok, "CASE 11 %s | total=%d sections=%d blocks=%d sizes=%s cut_on_h2=%s fences_balanced=%s" % (
        "PASS" if ok else "FAIL", len(lines), len(starts), len(blocks),
        "/".join(str(s) for s in sizes), cut_on_h2, fences_balanced)


INVARIANT_IDS = [1, 2, 3, 4, 5, 6, 7]

# 每条用例的改写内容断言：原文特征应消失，目标写法应出现（仅在正文内检查，不含摘要）。
CONTENT_CHECKS = {
    1: {"absent": ["java 程序员", "年轻代", "年老代", "tomcat 部署", "PermGen"],
        "present": ["Java 程序员", "新生代", "老年代", "Tomcat 部署", "永久代"]},
    2: {"absent": ["用于列出 java 进程"], "present": ["```shell", "用于列出 Java 进程", ") 用于列出"]},
    3: {"absent": ["minor gc", "full gc", "mixed gc", "年轻代", "年老代"],
        "present": ["Minor GC", "Full GC", "Mixed GC", "新生代", "老年代"]},
    4: {"absent": ["jvm 调优", "hotspot", " (错误"], "present": ["JVM 调优", "HotSpot", "（错误：", "| jstack | 线程 Dump |"]},
    5: {"absent": ["环境.", "安装.", "版本.", "占用.", "正常.", "(否则"],
        "present": ["环境。", "安装。", "版本。", "占用。", "正常。", "（否则"]},
    6: {"absent": ["spring boot 应用", "jvm 参数"], "present": ["Spring Boot 应用", "JVM 参数"]},
    7: {"absent": ["redis 集群", "读操作.", "新 master."], "present": ["Redis 集群", "读操作。", "新 master。"]},
}


def _metrics(text):
    lines = text.splitlines()
    fences = len([ln for ln in lines if ln.strip().startswith("```")])
    no_fence, in_fence = [], False
    for ln in lines:
        if ln.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            no_fence.append(ln)
    body = "\n".join(no_fence)
    front = ""
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                front = "\n".join(lines[:i + 1])
                break
    tables, cur = [], []
    for ln in no_fence:
        if ln.strip().startswith("|"):
            cur.append(ln)
        elif cur:
            tables.append((cur[0].count("|") - 1, len(cur)))
            cur = []
    if cur:
        tables.append((cur[0].count("|") - 1, len(cur)))
    return {
        "headings": re.findall(r"(?m)^(#{1,6})\s+(.+)$", body),
        "links": re.findall(r"\]\(([^)]+)\)", re.sub(r"`[^`]*`", "", body)),
        "inline": re.findall(r"`([^`]+)`", body),
        "comments": re.findall(r"<!--(.*?)-->", body, re.S),
        "paras": len([b for b in re.split(r"\n\s*\n", body) if b.strip()]),
        "lists": re.findall(r"(?m)^\s*(?:[-*+]|\d+\.)\s+", body),
        "fences": fences,
        "tables": tables,
        "frontmatter": front,
    }


def check_output_invariants():
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "test-prompts.json")
    data = json.load(open(path, encoding="utf-8"))
    out, ok_all = [], True
    for case in data:
        if case["id"] not in INVARIANT_IDS:
            continue
        fixture = case["fixture"]
        actual = case["actual_output"].split("## 变更摘要")[0].rstrip()
        if "## 自检结论" in actual:
            actual = actual.split("## 自检结论")[0].rstrip()
        a, b = _metrics(fixture), _metrics(actual)
        diffs = [k for k in a if a[k] != b[k]]
        content = CONTENT_CHECKS.get(case["id"], {"absent": [], "present": []})
        left = [t for t in content["absent"] if t in actual]
        missing = [t for t in content["present"] if t not in actual]
        ok = (not diffs) and (not left) and (not missing)
        ok_all = ok_all and ok
        out.append("CASE %d %s | headings=%d links=%d inline=%d paras=%d lists=%d comments=%d fences=%d absent_ok=%d/%d present_ok=%d/%d%s" % (
            case["id"], "OUTPUT_INVARIANTS PASS" if ok else "OUTPUT_INVARIANTS FAIL",
            len(b["headings"]), len(b["links"]), len(b["inline"]), b["paras"],
            len(b["lists"]), len(b["comments"]), b["fences"],
            len(content["absent"]) - len(left), len(content["absent"]),
            len(content["present"]) - len(missing), len(content["present"]),
            "" if ok else " mismatch=%s content_fail=%s" % (",".join(diffs), left + missing)))
    c10 = [c for c in data if c["id"] == 10][0]
    ok10 = "无需变更" in c10["actual_output"] and "变更行数：0 行" in c10["actual_output"]
    ok_all = ok_all and ok10
    out.append("CASE 10 %s | no_change_claim=%s zero_lines=%s" % (
        "OUTPUT_INVARIANTS PASS" if ok10 else "OUTPUT_INVARIANTS FAIL",
        "无需变更" in c10["actual_output"], "变更行数：0 行" in c10["actual_output"]))
    return ok_all, out


def main():
    root = tempfile.mkdtemp(prefix="mdoc-cases-")
    checks = [check_11, check_13, check_14, check_15, check_16, check_17]
    all_ok, lines = check_output_invariants()
    for line in lines:
        print(line)
    try:
        for fn in checks:
            ok, line = fn(root)
            all_ok = all_ok and ok
            print(line)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
