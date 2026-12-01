#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""输出契约与文档一致性检查（run_all.py 的第二道门）。

校验内容：
1. prompt-core §1.3 的维度表是唯一来源，§1.6 的 category 枚举与其严格一致；
2. dimensions.md 的维度段落与 §1.3 一一对应，且不新增维度；
3. prompt-core 的 L0 段落 1.1-1.N 连续完整，投喂说明与之同步；
4. examples/e2e-walkthrough.md 的 JSON 输出块满足 §1.6 契约；
5. examples/positive-negative-cases.md 覆盖全部维度；
6. 全仓 markdown 的相对链接与锚点可达。

用法：python test/check_contract.py
"""
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
problems = []


def read(path):
    return path.read_text(encoding="utf-8")


def extract_dimension_table(text):
    """从 prompt-core §1.3 的维度表中提取维度名，保持原顺序。"""
    names = []
    in_table = False
    for line in text.splitlines():
        if re.match(r"^\|\s*维度\s*\|\s*核心问题\s*\|", line):
            in_table = True
            continue
        if not in_table:
            continue
        if not line.strip().startswith("|"):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        if set(cells[0]) <= set("- "):  # 分隔行
            continue
        names.append(cells[0])
    return names


def norm_dim(name):
    """把 coverage 中的全称（如「正确性与业务逻辑」）归一回短名。"""
    name = (name or "").strip()
    for d in dim_names:
        if name.startswith(d):
            return d
    for d in dim_names:
        if d in name:
            return d
    return name


core = read(ROOT / "references" / "prompt-core.md")
e2e = read(ROOT / "examples" / "e2e-walkthrough.md")
pnc = read(ROOT / "examples" / "positive-negative-cases.md")
dims_doc = read(ROOT / "references" / "dimensions.md")

# --------------------------------------------------------------------------
# 1. 维度清单唯一来源：§1.3 表格 vs §1.6 category 枚举
# --------------------------------------------------------------------------
dim_names = extract_dimension_table(core)
if len(dim_names) != 12:
    problems.append("§1.3 维度表应 12 项，实际 %d 项: %s" % (len(dim_names), dim_names))

cat_line = re.search(r"^- `category`：([^\n]+)$", core, re.M)
cat_vals = re.findall(r"`([^`]+)`", cat_line.group(1)) if cat_line else []
if cat_vals != dim_names:
    problems.append("§1.6 category 枚举与 §1.3 维度表不一致:\n    category=%s\n    维度表=%s"
                    % (cat_vals, dim_names))
if "`category=项目规约`" not in core:
    problems.append("缺少可选的 category=项目规约 说明（项目专属规约无归属）")

# --------------------------------------------------------------------------
# 2. dimensions.md 只展开、不另立维度
# --------------------------------------------------------------------------
dim_heads = re.findall(r"^## Dimension \d+:[^\n]*$", dims_doc, re.M)
if len(dim_heads) != len(dim_names):
    problems.append("dimensions.md 段落数 %d 与维度表 %d 不一致" % (len(dim_heads), len(dim_names)))
for d in dim_names:
    if not any(d in h for h in dim_heads):
        problems.append("dimensions.md 缺少维度「%s」的展开段落" % d)

# --------------------------------------------------------------------------
# 3. L0 段落连续完整，投喂说明同步
# --------------------------------------------------------------------------
l0 = re.search(r"<!-- L0-BEGIN.*?<!-- L0-END -->", core, re.S)
if not l0:
    problems.append("prompt-core 缺少 L0-BEGIN / L0-END 标记")
else:
    secs = [int(x) for x in re.findall(r"^### 1\.(\d+)", l0.group(0), re.M)]
    if secs != list(range(1, len(secs) + 1)):
        problems.append("L0 段落编号不连续: %s" % secs)
    if secs and ("1.1–1.%d" % secs[-1]) not in core:
        problems.append("投喂说明未同步到 1.1–1.%d" % secs[-1])

# --------------------------------------------------------------------------
# 4. e2e JSON 输出契约
# --------------------------------------------------------------------------
sev = ["BLOCKER", "MAJOR", "MINOR", "INFO"]
conf = ["HIGH", "MEDIUM", "LOW"]
statuses = ["OPEN", "FIXED", "STILL_OPEN", "WAIVED"]
cov_results = ["通过", "未通过", "建议改进", "不适用", "未评审"]

blocks = re.findall(r"```json\s*(.*?)```", e2e, re.S)
if not blocks:
    problems.append("e2e 未找到 JSON 输出块")
    data = {}
else:
    try:
        data = json.loads(blocks[0])
    except ValueError as exc:
        problems.append("e2e JSON 无法解析: %s" % exc)
        data = {}

fs = data.get("findings", [])
review_status = data.get("reviewStatus", "COMPLETE")

for key in ("verdict", "summary", "metrics", "findings", "coverage"):
    if key not in data:
        problems.append("e2e 缺少顶层字段 %s" % key)
if data.get("verdict") not in ("APPROVE", "APPROVE_WITH_COMMENTS", "REQUEST_CHANGES"):
    problems.append("verdict 非法: %r" % data.get("verdict"))
if review_status not in ("COMPLETE", "PARTIAL", "BLOCKED"):
    problems.append("reviewStatus 非法: %r" % review_status)

for f in fs:
    fid = f.get("id", "?")
    for key in ("id", "file", "line", "severity", "category", "title",
                "evidence", "description", "suggestion", "confidence"):
        if key not in f:
            problems.append("%s 缺少字段 %s" % (fid, key))
    if f.get("category") not in dim_names + ["项目规约"]:
        problems.append("%s category 非法: %r" % (fid, f.get("category")))
    if f.get("severity") not in sev:
        problems.append("%s severity 非法: %r" % (fid, f.get("severity")))
    if f.get("confidence") not in conf:
        problems.append("%s confidence 非法: %r" % (fid, f.get("confidence")))
    if f.get("severity") in ("BLOCKER", "MAJOR") and f.get("confidence") != "HIGH":
        problems.append("%s %s 必须 confidence=HIGH" % (fid, f.get("severity")))
    for key in ("file", "evidence", "description", "suggestion"):
        if not f.get(key):
            problems.append("%s 字段 %s 为空" % (fid, key))
    if not isinstance(f.get("line"), int) or f.get("line") < 1:
        problems.append("%s line 必须为正整数" % fid)
    if "status" in f and f["status"] not in statuses:
        problems.append("%s status 非法: %r" % (fid, f.get("status")))
    if "fingerprint" in f:
        fp = f["fingerprint"]
        if not re.match(r"^[^|]+\|[^|]+\|[^|]+$", fp or ""):
            problems.append("%s fingerprint 格式应为 category|file|根因: %r" % (fid, fp))
        if "|" in (fp or "") and fp.split("|")[0] != f.get("category"):
            problems.append("%s fingerprint 的 category 段与 category 不一致" % fid)
    if "status" in f and f.get("status") != "OPEN" and "fingerprint" not in f:
        problems.append("%s 输出 status 时必须提供 fingerprint" % fid)
    if f.get("status") == "WAIVED" and f.get("severity") not in ("MINOR", "INFO"):
        problems.append("%s 的 %s 不得 WAIVED（仅 MINOR/INFO 可豁免）" % (fid, f.get("severity")))

has_block = any(f.get("severity") in ("BLOCKER", "MAJOR") for f in fs)
expect_verdict = "REQUEST_CHANGES" if has_block else ("APPROVE_WITH_COMMENTS" if fs else "APPROVE")
if review_status == "PARTIAL" and expect_verdict == "APPROVE":
    expect_verdict = "APPROVE_WITH_COMMENTS"
if review_status == "BLOCKED":
    expect_verdict = "REQUEST_CHANGES"
    if fs:
        problems.append("reviewStatus=BLOCKED 时 findings 应为空")
if data.get("verdict") != expect_verdict:
    problems.append("verdict 与级别/评审状态不符: got %s, expect %s"
                    % (data.get("verdict"), expect_verdict))

cnt = {s: sum(1 for f in fs if f.get("severity") == s) for s in sev}
metrics = data.get("metrics", {})
for key, level in (("blocker", "BLOCKER"), ("major", "MAJOR"),
                   ("minor", "MINOR"), ("info", "INFO")):
    if metrics.get(key) != cnt[level]:
        problems.append("metrics.%s=%s 与实际 %d 不符" % (key, metrics.get(key), cnt[level]))

rank = {s: i for i, s in enumerate(sev)}
levels = [rank.get(f.get("severity"), 99) for f in fs]
if levels != sorted(levels):
    problems.append("findings 未按严重级别降序排列")
if [f.get("id") for f in fs] != ["F%d" % (i + 1) for i in range(len(fs))]:
    problems.append("findings id 未按输出顺序连续编号: %s" % [f.get("id") for f in fs])

# coverage：12 项、结果枚举、未通过必须引用真实 finding
cov = data.get("coverage", [])
covered = [norm_dim(c.get("dimension")) for c in cov]
if len(cov) != len(dim_names):
    problems.append("coverage 仅 %d 项，应 %d 项: %s" % (len(cov), len(dim_names), covered))
if sorted(covered) != sorted(dim_names):
    problems.append("coverage 维度与 §1.3 不一致: %s" % covered)
known_ids = {f.get("id") for f in fs}
for c in cov:
    result = c.get("result")
    if result not in cov_results:
        problems.append("coverage.result 非法: %r" % result)
    if result == "未通过":
        ids = re.findall(r"F\d+", c.get("note", ""))
        if not ids:
            problems.append("coverage「%s」未通过但未引用 finding" % c.get("dimension"))
        for i in ids:
            if i not in known_ids:
                problems.append("coverage「%s」引用不存在的 %s" % (c.get("dimension"), i))
unreviewed = [c for c in cov if c.get("result") == "未评审"]
if review_status == "PARTIAL" and not unreviewed:
    problems.append("reviewStatus=PARTIAL 但没有任何「未评审」维度")
if review_status == "COMPLETE" and unreviewed:
    problems.append("reviewStatus=COMPLETE 但存在「未评审」维度")

# --------------------------------------------------------------------------
# 5. 正反例集覆盖全部维度
# --------------------------------------------------------------------------
groups = re.findall(r"^## 维度 (\d+)：([^\n]+)$", pnc, re.M)
if [int(n) for n, _ in groups] != list(range(1, len(dim_names) + 1)):
    problems.append("正反例维度段落不连续: %s" % [n for n, _ in groups])
for d in dim_names:
    if not any(d in title for _, title in groups):
        problems.append("正反例集缺少维度「%s」" % d)

# --------------------------------------------------------------------------
# 6. markdown 相对链接与锚点
# --------------------------------------------------------------------------
def strip_fences(md):
    return re.sub(r"```.*?```", "", md, flags=re.S)


def slug(text):
    text = text.strip().lower()
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def anchors_of(md):
    counts = {}
    found = set()
    for line in md.splitlines():
        m = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", line)
        if not m:
            continue
        base = slug(m.group(1))
        n = counts.get(base, 0)
        found.add(base if n == 0 else "%s-%d" % (base, n))
        counts[base] = n + 1
    return found


link_re = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)\)")
md_files = [ROOT / "SKILL.md"] + sorted((ROOT / "references").glob("*.md")) \
    + sorted((ROOT / "examples").glob("*.md"))

for md_file in md_files:
    body = strip_fences(read(md_file))
    for target in link_re.findall(body):
        if target.startswith(("http://", "https://", "mailto:", "tel:", "file://")):
            continue
        path_part, _, anchor = target.partition("#")
        path_part = unquote(path_part)
        dest = md_file if not path_part else (md_file.parent / path_part).resolve()
        if not dest.exists():
            problems.append("%s 链接不存在: %s" % (md_file.relative_to(ROOT), target))
            continue
        if anchor and dest.suffix == ".md":
            if anchor not in anchors_of(read(dest)):
                problems.append("%s 锚点不存在: %s" % (md_file.relative_to(ROOT), target))

# --------------------------------------------------------------------------
# 汇总
# --------------------------------------------------------------------------
print("[contract] 维度清单 %d 项：%s" % (len(dim_names), " / ".join(dim_names)))
if data:
    print("[contract] e2e findings %d 条，分布 %s，verdict=%s，reviewStatus=%s"
          % (len(fs), cnt, data.get("verdict"), review_status))
print()
if problems:
    print("RESULT: FAIL")
    for p in problems:
        print("  -", p)
    sys.exit(1)
print("RESULT: PASS  输出契约、维度清单与文档链接一致")
