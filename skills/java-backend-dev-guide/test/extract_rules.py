#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""规约抽取与覆盖清单（广度保障）。

从 SKILL.md 和 references/ 中抽取 MUST / MUST NOT / 禁止 / Prohibited 类语句，
按所在节号归并，并与用例 `source` 指向的节号做映射，输出"待补用例"提示。

用法：
    python test/extract_rules.py         # Markdown 输出
    python test/extract_rules.py --json  # JSON 输出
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

MUST_PATTERNS = [
    (r"MUST\s+NOT\b", "MUST_NOT"),
    (r"MUST\b", "MUST"),
    (r"禁止", "MUST_NOT"),
    (r"不得", "MUST_NOT"),
    (r"不允许", "MUST_NOT"),
    (r"[Pp]rohibit(?:ed)?\b", "MUST_NOT"),
    (r"[Ff]orbidden\b", "MUST_NOT"),
    (r"🔴.*(?:STOP|禁止)", "STOP"),
]

NUM_HEADING = re.compile(r"^\s*#{1,4}\s*(\d+(?:\.\d+)*)\.?\s*(.*)$")


def fence_flags(lines):
    infence, flags = False, []
    for ln in lines:
        if ln.strip().startswith("```"):
            flags.append(True)
            infence = not infence
        else:
            flags.append(infence)
    return flags


SEP_ROW = re.compile(r"^\s*\|[\s:\-|]+\|\s*$")


def is_table_noise(lines, i):
    """跳过 Markdown 表头行与分隔行（列名里的 Must / Prohibited 不是规约）。"""
    line = lines[i].strip()
    if not line.startswith("|"):
        return False
    if SEP_ROW.match(line):
        return True
    nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
    return bool(SEP_ROW.match(nxt))


def extract(path):
    text = io.open(path, encoding="utf-8").read()
    lines = text.splitlines()
    flags = fence_flags(lines)
    rel = path.relative_to(SKILL_ROOT).as_posix()
    rules, section = [], ""
    for i, line in enumerate(lines):
        if flags[i]:
            continue
        m = NUM_HEADING.match(line)
        if m:
            section = m.group(1)
            continue
        if line.strip().startswith("#"):
            continue
        if is_table_noise(lines, i):
            continue
        stripped = line.strip()
        if not stripped or len(stripped) < 12:
            continue
        for pat, kind in MUST_PATTERNS:
            if re.search(pat, stripped):
                rules.append({
                    "source": "%s#§%s" % (rel, section) if section else "%s#L%d" % (rel, i + 1),
                    "file": rel,
                    "section": section,
                    "rule_type": kind,
                    "text": stripped[:140],
                })
                break
    return rules


def covered_sections():
    out = {}
    for f in sorted(CASE_DIR.glob("*.json")):
        data = json.loads(io.open(f, encoding="utf-8").read())
        for c in data.get("cases", []):
            src = c.get("source", "")
            fname = src.split("#")[0]
            m = re.search(r"(\d+(?:\.\d+)*)", src.split("#", 1)[1] if "#" in src else "")
            if fname and m:
                out.setdefault(fname, set()).add(m.group(1))
    return out


def is_covered(rule, covered):
    secs = covered.get(rule["file"], set())
    s = rule["section"]
    if not s:
        return False
    return any(s == c or s.startswith(c + ".") or c.startswith(s + ".") for c in secs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    files = [SKILL_ROOT / "SKILL.md"] + sorted(REF_DIR.glob("*.md"))
    rules = []
    for f in files:
        if f.is_file():
            rules.extend(extract(f))

    covered = covered_sections()
    for r in rules:
        r["has_case"] = is_covered(r, covered)

    # 按节归并：同一节内只要有一条规则被用例命中，即视为该节已覆盖
    groups = {}
    for r in rules:
        key = (r["file"], r["section"] or "L%d" % 0)
        g = groups.setdefault(key, {"file": r["file"], "section": r["section"],
                                    "count": 0, "has_case": False, "sample": r["text"]})
        g["count"] += 1
        g["has_case"] = g["has_case"] or r["has_case"]
    uncovered_groups = [g for g in groups.values() if not g["has_case"]]
    uncovered_rules = [r for r in rules if not r["has_case"]]

    if args.json:
        print(json.dumps({
            "total_sentences": len(rules),
            "total_sections": len(groups),
            "covered_sections": len(groups) - len(uncovered_groups),
            "uncovered_sections": uncovered_groups,
            "rules": rules,
            "uncovered_rules": uncovered_rules,
        }, ensure_ascii=False, indent=2))
    else:
        print("规约覆盖清单（按节归并）")
        print("=" * 60)
        print("抽取规约句：%d 条，分布在 %d 个节" % (len(rules), len(groups)))
        print("已覆盖节：%d" % (len(groups) - len(uncovered_groups)))
        print("未覆盖节：%d" % len(uncovered_groups))
        if uncovered_groups:
            print()
            print("未覆盖的节（建议优先补用例）：")
            for g in sorted(uncovered_groups, key=lambda x: (x["file"], x["section"])):
                sec = "§%s" % g["section"] if g["section"] else "(无节号)"
                print("  - %s %s  共 %d 条，例：%s" % (g["file"], sec, g["count"], g["sample"]))


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.exit(main())
