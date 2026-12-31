#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""markdown-guide 的确定性格式化与保护项校验器。

把中文技术 Markdown 的机械排版规则固化为可重复执行的命令：
  quotes  中文语境中的直双引号 "..." 改为全角引号 “...”
  terms   按 md_lint 同一术语表统一普通文本中的术语写法
  fences  为缺少语言标注的代码块补语言（shell / java / json / yaml / sql / xml / text）
  lists   去掉无序列表内部空行，普通缩进续行合并为嵌套子项，
          过长且带序号（①、1. 等）的无序列表项拆分为多个子项（去掉序号）
  eol     保留原 BOM 与 CRLF/LF 换行风格，仅在文件末尾缺少换行时补一个换行

所有规则均保护 Frontmatter、代码块内容、行内代码、链接路径、HTML 注释
与标签、HTML/VuePress 指令行以及 URL；写回前还会执行保护项不变量校验，
校验失败时不写盘。纯标准库、零依赖，Windows / Linux / macOS 行为一致。

用法：
    python scripts/md_format.py check README.md
    python scripts/md_format.py format --diff README.md
    python scripts/md_format.py format --write --backup README.md
    python scripts/md_format.py format --rules quotes,lists docs/
    python scripts/md_format.py verify before.md after.md

退出码：
    check   0 无需变更；1 存在待变更项或校验失败；2 输入/参数错误
    format  0 成功（含预览/无变更）；1 保护项校验失败；2 输入/参数错误
    verify  0 校验通过；1 校验失败；2 输入/参数错误
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    from md_lint import TERM_PATTERNS
except ImportError:  # 以非常规方式加载脚本时兜底
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from md_lint import TERM_PATTERNS

CJK = "\u3400-\u4dbf\u4e00-\u9fff"
CJK_CHAR = re.compile("[" + CJK + "]")
FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]*)\)")
INLINE_CODE_RE = re.compile(r"(`+)(.+?)\1")
HTML_TAG_RE = re.compile(r"<[^>]+>")
URL_RE = re.compile(r"https?://[^\s)<>\]]+")
UNORDERED_ITEM_RE = re.compile(r"^[-*+]\s+")
INDENTED_RE = re.compile(r"^ {2,}\S")
LIST_MARKER_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+")
LIST_ITEM_RE = re.compile(r"^(\s*)([-*+])\s+(.*)$")
DIRECTIVE_PREFIX = ":::"
RULE_NAMES = ("quotes", "terms", "fences", "lists")
FULLWIDTH_JOIN_PUNCT = "，。；：、！？（）【】《》「」『』“”‘’…"
CIRCLED_NUMERALS = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
MAX_LIST_LINE_LEN = 160

def _frontmatter_end(lines):
    """返回 Frontmatter 结束行下标；不存在或不完整时返回 -1。"""
    index = 0
    while index < len(lines) and not lines[index].strip():
        index += 1
    if index >= len(lines) or lines[index].strip() != "---":
        return -1
    for cursor in range(index + 1, len(lines)):
        if lines[cursor].strip() == "---":
            return cursor
    return -1


def _merge(ranges, length):
    result = []
    for start, end in sorted(ranges):
        start = max(0, min(start, length))
        end = max(0, min(end, length))
        if start >= end:
            continue
        if result and start <= result[-1][1]:
            result[-1] = (result[-1][0], max(result[-1][1], end))
        else:
            result.append((start, end))
    return result


def _inverse(ranges, length):
    spans, cursor = [], 0
    for start, end in ranges:
        if cursor < start:
            spans.append((cursor, start))
        cursor = max(cursor, end)
    if cursor < length:
        spans.append((cursor, length))
    return spans


def _protected_ranges(line, in_comment):
    """返回 (保护区间列表, 行末是否仍在 HTML 注释中)，语义与 md_lint 一致。"""
    ranges = []
    cursor = 0
    while True:
        if in_comment:
            end = line.find("-->", cursor)
            if end < 0:
                ranges.append((cursor, len(line)))
                return ranges, True
            ranges.append((cursor, end + 3))
            in_comment, cursor = False, end + 3
        else:
            start = line.find("<!--", cursor)
            if start < 0:
                break
            end = line.find("-->", start + 4)
            if end < 0:
                ranges.append((start, len(line)))
                return ranges, True
            ranges.append((start, end + 3))
            cursor = end + 3
    for match in re.finditer(r"(`+)(.+?)\1", line):
        ranges.append((match.start(), match.end()))
    for match in re.finditer(r"!?\[[^\]]*\]\(([^)]*)\)", line):
        ranges.append((match.start(1), match.end(1)))
    for match in re.finditer(r"<[^>]+>", line):
        ranges.append((match.start(), match.end()))
    for match in URL_RE.finditer(line):
        ranges.append((match.start(), match.end()))
    return ranges, in_comment


def _classify_fence_regions(lines, front_end):
    """区分 Frontmatter / 代码块 / 正文，返回 (kinds, blocks)。"""
    kinds = ["normal"] * len(lines)
    for index in range(0, min(front_end + 1, len(lines))):
        kinds[index] = "front"
    blocks = []
    index = max(front_end + 1, 0)
    while index < len(lines):
        match = FENCE_RE.match(lines[index])
        if not match:
            index += 1
            continue
        indent, marker, info = match.group(1), match.group(2), match.group(3)
        kinds[index] = "fence_open"
        close = None
        cursor = index + 1
        while cursor < len(lines):
            close_match = FENCE_RE.match(lines[cursor])
            if (close_match and close_match.group(2)[0] == marker[0]
                    and len(close_match.group(2)) >= len(marker)
                    and close_match.group(3).strip() == ""):
                close = cursor
                break
            cursor += 1
        end = close if close is not None else len(lines)
        content_indices = list(range(index + 1, end))
        for item in content_indices:
            kinds[item] = "code"
        if close is not None:
            kinds[close] = "fence_close"
        blocks.append({
            "open": index,
            "close": close,
            "indent": indent,
            "marker": marker,
            "info": info,
            "content": [lines[item] for item in content_indices],
            "close_text": lines[close] if close is not None else None,
        })
        index = close + 1 if close is not None else len(lines)
    return kinds, blocks


def _detect_newline(text):
    crlf = text.count("\r\n")
    lone_lf = text.count("\n") - crlf
    lone_cr = text.count("\r") - crlf
    if crlf > 0 and crlf >= lone_lf:
        return "\r\n"
    if lone_lf > 0:
        return "\n"
    if lone_cr > 0:
        return "\r"
    return "\n"


def _decode_input(raw, label="<input>"):
    if not raw:
        raise ValueError("%s 文件内容为空" % label)
    bom = raw.startswith(b"\xef\xbb\xbf")
    data = raw[3:] if bom else raw
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("%s 不是合法的 UTF-8 编码：%s" % (label, exc))
    if not text.strip():
        raise ValueError("%s 文件内容为空" % label)
    newline = _detect_newline(text)
    lines = text.splitlines()
    meta = {
        "bom": bom,
        "newline": newline,
        "ends_with_newline": text.endswith(("\n", "\r")),
    }
    return raw, text, lines, meta


def _read_file(path):
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ValueError("%s 无法读取：%s" % (path, exc))
    return _decode_input(raw, str(path))


def _in_chars(char, chars):
    return bool(char) and char in chars


def _skip_term_context(line, start, end, token):
    """跳过嵌在文件名、MIME、路径、命令参数里的术语小写形式。"""
    prev_char = line[start - 1] if start > 0 else ""
    next_char = line[end] if end < len(line) else ""
    if _in_chars(prev_char, ".\\=@#") or _in_chars(next_char, ".\\=@#"):
        return True
    if _in_chars(prev_char, "/-") or _in_chars(next_char, "/-"):
        if token.islower():
            return True
    if prev_char == ":" or next_char == ":":
        if token.islower():
            return True
    return False


def _apply_terms_to_span(line, start, end):
    segment = line[start:end]
    candidates = []
    for _, target, pattern in TERM_PATTERNS:
        for match in pattern.finditer(segment):
            token = match.group(0)
            if token == target:
                continue
            abs_start = start + match.start()
            abs_end = start + match.end()
            if _skip_term_context(line, abs_start, abs_end, token):
                continue
            candidates.append((match.start(), match.end(), target))
    if not candidates:
        return segment
    candidates.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    pieces, cursor = [], 0
    for item_start, item_end, target in candidates:
        if item_start < cursor:
            continue
        pieces.append(segment[cursor:item_start])
        pieces.append(target)
        cursor = item_end
    pieces.append(segment[cursor:])
    return "".join(pieces)


def _apply_terms(line, spans):
    pieces, cursor = [], 0
    for start, end in spans:
        pieces.append(line[cursor:start])
        pieces.append(_apply_terms_to_span(line, start, end))
        cursor = end
    pieces.append(line[cursor:])
    return "".join(pieces)


def _should_convert_quote_pair(line, open_pos, close_pos):
    inner = line[open_pos + 1:close_pos]
    if not inner.strip():
        return False
    prev_char = line[open_pos - 1] if open_pos > 0 else ""
    next_char = line[close_pos + 1] if close_pos + 1 < len(line) else ""
    # 代码属性、函数调用、JSON 字面量等保持半角
    if _in_chars(prev_char, "=([{,") or _in_chars(next_char, "=:,]}"):
        return False
    if re.match(r"\s*[:,\]\}]", line[close_pos + 1:]):
        return False
    if re.search(r"[A-Za-z0-9_]\s*\(\s*$", line[:open_pos]):
        return False
    if CJK_CHAR.search(inner):
        return True
    if not CJK_CHAR.search(line):
        return False
    return bool(re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_.:/-]*(?: [A-Za-z0-9_.:/-]+)*", inner))


def _convert_quotes(line, merged_ranges):
    blocked = bytearray(len(line))
    for start, end in merged_ranges:
        blocked[start:end] = b"\x01" * (end - start)
    positions = [index for index, char in enumerate(line)
                 if char == '"' and not blocked[index]]
    if not positions or len(positions) % 2:
        return line
    pairs = [(positions[index], positions[index + 1])
             for index in range(0, len(positions), 2)]
    convertible = [pair for pair in pairs
                   if _should_convert_quote_pair(line, pair[0], pair[1])]
    if not convertible:
        return line
    chars = list(line)
    open_marker, close_marker = "\ue000", "\ue001"
    for open_pos, close_pos in convertible:
        chars[open_pos] = open_marker
        chars[close_pos] = close_marker
    result = "".join(chars)
    # 仅清理被转换引号相邻的多余空格（如 Servlet "x" 模型 → Servlet“x”模型）
    adjacent = "[" + CJK + r"A-Za-z0-9]"
    result = re.sub("(" + adjacent + ") +" + open_marker, "\\1" + open_marker, result)
    result = re.sub(open_marker + " +(" + adjacent + ")", open_marker + "\\1", result)
    result = re.sub("(" + adjacent + ") +" + close_marker, "\\1" + close_marker, result)
    result = re.sub(close_marker + " +(" + adjacent + ")", close_marker + "\\1", result)
    return result.replace(open_marker, "\u201c").replace(close_marker, "\u201d")


def _process_prose_line(line, in_comment, rules):
    if line.lstrip().startswith(DIRECTIVE_PREFIX):
        return line, in_comment, []
    ranges, next_comment = _protected_ranges(line, in_comment)
    merged = _merge(ranges, len(line))
    new_line = line
    hit = []
    if "terms" in rules:
        spans = _inverse(merged, len(line))
        applied = _apply_terms(line, spans)
        if applied != line:
            new_line = applied
            hit.append("terms")
    if "quotes" in rules:
        ranges2, _ = _protected_ranges(new_line, in_comment)
        applied = _convert_quotes(new_line, _merge(ranges2, len(new_line)))
        if applied != new_line:
            new_line = applied
            hit.append("quotes")
    return new_line, next_comment, hit


def _detect_fence_language(content_lines):
    nonempty = [item.strip() for item in content_lines if item.strip()]
    if not nonempty:
        return "text"
    text = "\n".join(content_lines)
    stripped = "\n".join(nonempty)
    if any(re.match(r"^(?:\$|#)\s+\S", item) for item in nonempty):
        return "shell"
    if stripped.startswith("#!"):
        return "shell"
    if (re.search(r"\b(?:package|import)\s+java\.", text)
            or re.search(r"\b(?:public|private|protected)\s+(?:static\s+)?"
                         r"(?:final\s+)?(?:class|interface|enum|record)\b", text)
            or re.search(r"@(?:Override|Autowired|Bean|Component|Service|"
                         r"Configuration|Test|RestController|Controller)\b", text)):
        return "java"
    first = nonempty[0]
    if re.match(r"^(?:\./|[A-Za-z]:\\|(?:java|javac|jar|jps|jmap|jstack|"
                r"jstat|mvn|gradle|git|npm|yarn|pnpm|docker|kubectl|curl|wget|"
                r"redis-cli|mysql|psql|ssh|scp|tar|zip|unzip|grep|awk|sed|cat|"
                r"ls|cd|mkdir|rm|cp|mv|chmod|export|source|sh|bash|powershell|"
                r"python|pip)\b)", first):
        return "shell"
    if re.search(r"(?:^|\s)-{1,2}[A-Za-z]", text) and re.search(
            r"\b(?:java|mvn|jps|jmap|jstack|jstat|kill)\b", text):
        return "shell"
    if stripped[:1] in "{[":
        try:
            json.loads(stripped)
            return "json"
        except ValueError:
            pass
    if stripped.startswith("<"):
        if re.match(r"(?is)^<!doctype html", stripped) or re.search(
                r"(?i)<html[\s>]", stripped):
            return "html"
        if re.search(r"</?[A-Za-z][\w:-]*(?:\s[^>]*)?/?>", stripped):
            return "xml"
    if re.match(r"(?is)^(?:select|insert|update|delete|create|alter|drop|with)\b",
                stripped):
        return "sql"
    if (all(re.match(r"^\s*(?:#.*|[\w.-]+:\s*.*|- .*)$", item)
            for item in nonempty)
            and any(":" in item for item in nonempty)):
        return "yaml"
    return "text"


def _new_counts():
    return {"quotes": 0, "terms": 0, "fences": 0, "lists": 0,
            "list_merges": 0, "list_splits": 0, "eol": 0}


def _is_unordered_item(text):
    return bool(UNORDERED_ITEM_RE.match(text))


def _is_list_continuation(text):
    return bool(INDENTED_RE.match(text)) and not FENCE_RE.match(text)


def _is_cjk_char(char):
    return bool(char) and bool(CJK_CHAR.match(char))


def _is_special_continuation_line(text):
    stripped = text.lstrip()
    return bool(
        LIST_MARKER_RE.match(text)
        or FENCE_RE.match(text)
        or stripped.startswith((">", "|", ":::", "#", "<"))
        or re.match(r"^(?:[-*_]\s*){3,}$", stripped)
    )


def _join_continuation_lines(parts):
    """合并列表续行：中文相接不加空格，中英/代码交界补空格，全角标点前不加空格。"""
    merged = ""
    for raw in parts:
        part = raw.strip()
        if not part:
            continue
        if not merged:
            merged = part
            continue
        last, first = merged[-1], part[0]
        if first in FULLWIDTH_JOIN_PUNCT or last in FULLWIDTH_JOIN_PUNCT:
            merged += part
        elif _is_cjk_char(last) and _is_cjk_char(first):
            merged += part
        else:
            merged += " " + part
    return merged


def _normalize_lists(lines, kinds, counts, events):
    """删除列表内部空行，并把普通缩进续行合并为嵌套子项。"""
    total = len(lines)
    indices = list(range(total))
    remove = set()
    for index in range(total):
        if kinds[index] != "normal" or lines[index].strip() != "":
            continue
        prev_index = index - 1
        while prev_index >= 0 and lines[prev_index].strip() == "":
            prev_index -= 1
        next_index = index + 1
        while next_index < total and lines[next_index].strip() == "":
            next_index += 1
        if prev_index < 0 or next_index >= total:
            continue
        if kinds[prev_index] != "normal" or kinds[next_index] != "normal":
            continue
        prev_line, next_line = lines[prev_index], lines[next_index]
        prev_is_list = (_is_unordered_item(prev_line)
                        or _is_list_continuation(prev_line))
        next_is_list = (_is_unordered_item(next_line)
                        or _is_list_continuation(next_line))
        if prev_is_list and next_is_list:
            remove.add(index)
            counts["lists"] += 1
            events.append({
                "line": index + 1,
                "rules": ["lists"],
                "before": "",
                "after": None,
            })
    if remove:
        lines = [line for index, line in enumerate(lines)
                 if index not in remove]
        kinds = [kind for index, kind in enumerate(kinds)
                 if index not in remove]
        indices = [index for index in indices if index not in remove]

    result_lines, result_kinds, result_indices = [], [], []
    index = 0
    total = len(lines)
    while index < total:
        line = lines[index]
        if kinds[index] == "normal" and _is_unordered_item(line):
            indent = len(line) - len(line.lstrip(" "))
            cursor = index + 1
            last = index
            while cursor < total:
                text = lines[cursor]
                if text.strip() == "":
                    cursor += 1
                    continue
                if kinds[cursor] != "normal":
                    break
                cur_indent = len(text) - len(text.lstrip(" "))
                if cur_indent > indent:
                    last = cursor
                    cursor += 1
                    continue
                break
            if last > index:
                cont_indexes = [pos for pos in range(index + 1, last + 1)
                                if lines[pos].strip() != ""]
                if cont_indexes:
                    first_nonempty = lines[cont_indexes[0]].lstrip()
                    skip = (first_nonempty.startswith("→")
                            or any(_is_special_continuation_line(lines[pos])
                                   for pos in cont_indexes))
                    if not skip:
                        merged = _join_continuation_lines(
                            [lines[pos].strip() for pos in cont_indexes])
                        child = " " * (indent + 2) + "- " + merged
                        result_lines.append(line)
                        result_kinds.append(kinds[index])
                        result_indices.append(indices[index])
                        result_lines.append(child)
                        result_kinds.append("normal")
                        result_indices.append(indices[cont_indexes[0]])
                        events.append({
                            "line": indices[cont_indexes[0]] + 1,
                            "rules": ["lists"],
                            "before": lines[cont_indexes[0]],
                            "after": child,
                        })
                        counts["list_merges"] += 1
                        index = last + 1
                        continue
        result_lines.append(line)
        result_kinds.append(kinds[index])
        result_indices.append(indices[index])
        index += 1
    return result_lines, result_kinds, result_indices


_ENUM_BOUNDARY = "；。：—，、;:, \t\u3000"


def _find_enum_markers(text):
    """返回可作为分割点的枚举序号位置 [(start, end)]（按出现顺序）。

    支持 ①~⑳ 与 1. / 2、 / 3) 这类阿拉伯序号；通过前后边界约束排除
    版本号（1.x、2.7、3.2）与代码片段中的数字（如 (2048)）。
    """
    positions = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch in CIRCLED_NUMERALS:
            if i == 0 or text[i - 1] in _ENUM_BOUNDARY:
                positions.append((i, i + 1))
            i += 1
            continue
        if ch.isdigit():
            j = i
            while j < n and text[j].isdigit():
                j += 1
            number = int(text[i:j])
            if j < n and text[j] in ".、)":
                before_ok = (i == 0 or text[i - 1] in _ENUM_BOUNDARY)
                after = text[j + 1] if j + 1 < n else ""
                after_ok = not after or (
                    not (after.isascii() and after.isalnum())
                    and after != ".")
                if before_ok and 1 <= number <= 20 and after_ok:
                    positions.append((i, j + 1))
                i = j + 1
                continue
            i = j
            continue
        i += 1
    return positions


def _split_long_list_item(indent, marker, body):
    """把过长且带序号的无序列表项拆分为多个子项；不满足拆分条件时返回 None。

    序号（①、1. 等）是拆分信号：每个序号段拆成一个子项（去掉序号本身），
    序号前的引导文字保留为父项（去掉末尾破折号、分号、逗号，但保留冒号），
    末段之后的后续叙述一并归入最后一个子项。
    """
    positions = _find_enum_markers(body)
    if len(positions) < 2:
        return None
    lead = body[:positions[0][0]].strip().rstrip("—；;，,、")
    segments = []
    for index, (start, end) in enumerate(positions):
        next_start = positions[index + 1][0] if index + 1 < len(positions) else len(body)
        segments.append(body[end:next_start])
    for segment in segments[:-1]:
        if not segment.rstrip().endswith(("；", ";")):
            return None
    if not segments[-1].rstrip().endswith("。"):
        return None
    new_lines = []
    if lead:
        new_lines.append(indent + marker + " " + lead)
        child_indent = indent + "  "
    else:
        child_indent = indent
    for segment in segments:
        new_lines.append(child_indent + marker + " " + segment.strip())
    return new_lines


def _split_long_enumerated(lines, kinds, indices, counts, events):
    """把过长且带枚举序号的普通无序列表项拆分为多个子项。"""
    result_lines, result_kinds, result_indices = [], [], []
    for index, line in enumerate(lines):
        append = lambda: (result_lines.append(line),
                          result_kinds.append(kinds[index]),
                          result_indices.append(indices[index]))
        if kinds[index] != "normal":
            append()
            continue
        match = LIST_ITEM_RE.match(line)
        if not match or len(line) < MAX_LIST_LINE_LEN:
            append()
            continue
        indent, marker, body = match.group(1), match.group(2), match.group(3)
        new_lines = _split_long_list_item(indent, marker, body)
        if new_lines is None:
            append()
            continue
        counts["list_splits"] += 1
        events.append({
            "line": indices[index] + 1,
            "rules": ["lists"],
            "before": line,
            "after": "\n".join(new_lines),
        })
        for new_line in new_lines:
            result_lines.append(new_line)
            result_kinds.append("normal")
            result_indices.append(indices[index])
    return result_lines, result_kinds, result_indices


def transform_lines(lines, rules, original_ends_with_newline=True):
    """返回 (out_lines, events, counts)；events 中的 line 为原文件 1-based 行号。"""
    front_end = _frontmatter_end(lines)
    kinds, blocks = _classify_fence_regions(lines, front_end)
    block_by_open = {block["open"]: block for block in blocks}
    events = []
    counts = _new_counts()
    work_lines = []
    in_comment = False
    for index, line in enumerate(lines):
        kind = kinds[index]
        if kind in ("front", "code", "fence_close"):
            work_lines.append(line)
            in_comment = False
            continue
        if kind == "fence_open":
            in_comment = False
            block = block_by_open[index]
            new_line = line
            if "fences" in rules and block["info"].strip() == "":
                language = _detect_fence_language(block["content"])
                new_line = block["indent"] + block["marker"] + language
                if new_line != line:
                    counts["fences"] += 1
                    events.append({
                        "line": index + 1,
                        "rules": ["fences"],
                        "before": line,
                        "after": new_line,
                    })
            work_lines.append(new_line)
            continue
        new_line, next_comment, hit = _process_prose_line(line, in_comment, rules)
        in_comment = next_comment
        if new_line != line:
            for rule_name in hit:
                counts[rule_name] += 1
            events.append({
                "line": index + 1,
                "rules": hit,
                "before": line,
                "after": new_line,
            })
        work_lines.append(new_line)
    if "lists" in rules:
        work_lines, work_kinds, work_indices = _normalize_lists(
            work_lines, kinds, counts, events)
        work_lines, work_kinds, work_indices = _split_long_enumerated(
            work_lines, work_kinds, work_indices, counts, events)
    if not original_ends_with_newline:
        counts["eol"] += 1
        events.append({
            "line": len(lines),
            "rules": ["eol"],
            "before": None,
            "after": None,
        })
    events.sort(key=lambda item: item["line"])
    return work_lines, events, counts


def format_bytes(raw, rules):
    """格式化原始字节，返回 (new_raw, events, counts, invariants, before_meta, after_meta)。"""
    _, _, lines, before_meta = _decode_input(raw)
    newline = before_meta["newline"]
    out_lines, events, counts = transform_lines(
        lines, rules, original_ends_with_newline=before_meta["ends_with_newline"])
    text = newline.join(out_lines) + newline
    new_raw = (b"\xef\xbb\xbf" if before_meta["bom"] else b"") + text.encode("utf-8")
    after_meta = {
        "bom": before_meta["bom"],
        "newline": newline,
        "ends_with_newline": True,
    }
    invariants = check_invariants(lines, out_lines, before_meta, after_meta)
    return new_raw, events, counts, invariants, before_meta, after_meta


def _extract_comments_and_mask(lines, kinds):
    comments, masked, current = [], [], []
    in_comment = False
    for index, line in enumerate(lines):
        if kinds[index] != "normal":
            masked.append("")
            if in_comment:
                current, in_comment = [], False
            continue
        chars = list(line)
        cursor = 0
        while cursor <= len(line):
            if in_comment:
                end = line.find("-->", cursor)
                if end < 0:
                    current.append(line[cursor:])
                    for pos in range(cursor, len(chars)):
                        chars[pos] = "\x00"
                    break
                current.append(line[cursor:end + 3])
                comments.append("\n".join(current))
                current, in_comment = [], False
                for pos in range(cursor, end + 3):
                    chars[pos] = "\x00"
                cursor = end + 3
            else:
                start = line.find("<!--", cursor)
                if start < 0:
                    break
                end = line.find("-->", start + 4)
                if end < 0:
                    current = [line[start:]]
                    for pos in range(start, len(chars)):
                        chars[pos] = "\x00"
                    in_comment = True
                    break
                comments.append(line[start:end + 3])
                for pos in range(start, end + 3):
                    chars[pos] = "\x00"
                cursor = end + 3
        masked.append("".join(chars))
    if current:
        comments.append("\n".join(current))
    return comments, masked


def _is_table_separator(line):
    return "-" in line and bool(re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", line))


def _analyze_structure(lines):
    front_end = _frontmatter_end(lines)
    kinds, blocks = _classify_fence_regions(lines, front_end)
    comments, masked = _extract_comments_and_mask(lines, kinds)
    headings, links, inline_code, html_tags = [], [], [], []
    directives, lists, tables = [], [], []
    for index, line in enumerate(lines):
        if kinds[index] != "normal":
            continue
        masked_line = masked[index]
        match = HEADING_RE.match(masked_line)
        if match:
            headings.append(len(match.group(1)))
        for match in LINK_RE.finditer(masked_line):
            links.append(match.group(1))
        for match in INLINE_CODE_RE.finditer(masked_line):
            inline_code.append(match.group(0))
        for match in HTML_TAG_RE.finditer(masked_line):
            html_tags.append(match.group(0))
        if line.lstrip().startswith(DIRECTIVE_PREFIX):
            directives.append(line)
        match = LIST_MARKER_RE.match(masked_line)
        if match:
            lists.append((match.group(1), match.group(2)))
        if masked_line.lstrip().startswith("|"):
            tables.append((masked_line.count("|"),
                           _is_table_separator(masked_line)))
    fences = [{
        "indent": block["indent"],
        "marker": block["marker"],
        "info": block["info"],
        "content": block["content"],
        "close_text": block["close_text"],
    } for block in blocks]
    return {
        "frontmatter": lines[:front_end + 1] if front_end >= 0 else [],
        "fences": fences,
        "headings": headings,
        "links": links,
        "inline_code": inline_code,
        "comments": comments,
        "html_tags": html_tags,
        "directives": directives,
        "lists": lists,
        "tables": tables,
    }


def _gap_info(lines):
    """把每个无序列表块折叠为一个条目，忽略列表内部空行与续行合并。"""
    front_end = _frontmatter_end(lines)
    kinds, _ = _classify_fence_regions(lines, front_end)
    entries, gaps, run = [], [], 0
    total = len(lines)
    index = 0
    while index < total:
        line = lines[index]
        if line.strip() == "":
            run += 1
            index += 1
            continue
        gaps.append(run)
        run = 0
        if kinds[index] == "normal" and _is_unordered_item(line):
            indent = len(line) - len(line.lstrip(" "))
            cursor = index + 1
            last = index
            while cursor < total:
                text = lines[cursor]
                if text.strip() == "":
                    cursor += 1
                    continue
                if kinds[cursor] != "normal":
                    break
                cur_indent = len(text) - len(text.lstrip(" "))
                if cur_indent > indent:
                    last = cursor
                    cursor += 1
                    continue
                if cur_indent == indent and LIST_MARKER_RE.match(text):
                    last = cursor
                    cursor += 1
                    continue
                break
            entries.append(("__LIST_BLOCK__", "list"))
            index = last + 1
            continue
        entries.append((line, kinds[index]))
        index += 1
    gaps.append(run)
    return entries, gaps


def _check_list_structure(orig_lists, new_lists):
    """原始列表项须按顺序保留；新增项只能是 - 无序项（续行合并或拆分产生）。"""
    new_index = 0
    extras = []
    for item in orig_lists:
        while new_index < len(new_lists) and new_lists[new_index] != item:
            extras.append(new_lists[new_index])
            new_index += 1
        if new_index >= len(new_lists):
            return "列表项数量、顺序或层级发生变化"
        new_index += 1
    extras.extend(new_lists[new_index:])
    for indent, marker in extras:
        if marker != "-":
            return "列表结构发生变化（新增了非无序列表项）"
    return None


def check_invariants(orig_lines, new_lines, before_meta=None, after_meta=None):
    failures = []
    if before_meta and after_meta:
        if bool(before_meta.get("bom")) != bool(after_meta.get("bom")):
            failures.append("UTF-8 BOM 标记发生变化")
        if before_meta.get("newline") != after_meta.get("newline"):
            failures.append("换行风格（CRLF/LF）不一致")
        if not after_meta.get("ends_with_newline"):
            failures.append("文件末尾缺少换行")
    orig = _analyze_structure(orig_lines)
    new = _analyze_structure(new_lines)
    if orig["frontmatter"] != new["frontmatter"]:
        failures.append("Frontmatter 被修改")
    if len(orig["fences"]) != len(new["fences"]):
        failures.append("代码块数量发生变化")
    else:
        for number, (left, right) in enumerate(
                zip(orig["fences"], new["fences"]), 1):
            same_fence = (
                left["indent"] == right["indent"]
                and left["marker"] == right["marker"]
                and left["content"] == right["content"]
                and left["close_text"] == right["close_text"]
            )
            if not same_fence:
                failures.append("第 %d 个代码块内容或围栏被修改" % number)
                continue
            old_info, new_info = left["info"].strip(), right["info"].strip()
            if old_info != new_info and not (old_info == "" and new_info != ""):
                failures.append("第 %d 个代码块语言标注被修改" % number)
    if orig["headings"] != new["headings"]:
        failures.append("章节标题数量或层级发生变化")
    if orig["links"] != new["links"]:
        failures.append("链接路径发生变化")
    if orig["inline_code"] != new["inline_code"]:
        failures.append("行内代码内容发生变化")
    if orig["comments"] != new["comments"]:
        failures.append("HTML 注释内容发生变化")
    if orig["html_tags"] != new["html_tags"]:
        failures.append("HTML 标签属性发生变化")
    if orig["directives"] != new["directives"]:
        failures.append("VuePress 指令行发生变化")
    list_failure = _check_list_structure(orig["lists"], new["lists"])
    if list_failure:
        failures.append(list_failure)
    if orig["tables"] != new["tables"]:
        failures.append("表格结构发生变化")
    orig_entries, orig_gaps = _gap_info(orig_lines)
    new_entries, new_gaps = _gap_info(new_lines)
    if len(orig_entries) != len(new_entries):
        failures.append("非空行/列表块数量发生变化（可能合并或拆分了段落）")
    elif [kind for _, kind in orig_entries] != [
            kind for _, kind in new_entries]:
        failures.append("段落与列表块的边界结构发生变化")
    elif orig_gaps != new_gaps:
        failures.append("段落边界发生变化（仅允许删除列表内部空行）")
    return {"ok": not failures, "failures": failures}


def _collect_paths(raw_paths):
    files = []
    for raw in raw_paths:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(item for item in path.rglob("*.md")
                                if item.is_file()))
        elif path.is_file():
            files.append(path)
        else:
            raise ValueError("路径不存在：%s" % raw)
    if not files:
        raise ValueError("未找到可处理的 Markdown 文件")
    return files


def _parse_rules(spec):
    if not spec or spec.strip().lower() == "all":
        return set(RULE_NAMES)
    names = [item.strip() for item in spec.split(",") if item.strip()]
    if not names:
        raise ValueError("至少指定一条规则")
    unknown = [item for item in names if item not in RULE_NAMES]
    if unknown:
        raise ValueError("未知规则：%s；可选：all 或 %s" % (
            ", ".join(unknown), ", ".join(RULE_NAMES)))
    return set(names)


def _format_file(path, rules, write, backup):
    raw, _, _, _ = _read_file(path)
    new_raw, events, counts, invariants, _, _ = format_bytes(raw, rules)
    changed = new_raw != raw
    result = {
        "file": str(path),
        "changed": changed,
        "changed_lines": sum(
            1 for event in events
            if event["rules"] != ["lists"] or event.get("after") is not None),
        "removed_blank_lines": counts["lists"],
        "counts": counts,
        "changes": events,
        "invariants": invariants,
        "written": False,
    }
    if write and changed and invariants["ok"]:
        if backup:
            backup_path = path.with_name(path.name + ".bak")
            try:
                backup_path.write_bytes(raw)
            except OSError as exc:
                raise ValueError("%s 备份失败：%s" % (path, exc))
        try:
            path.write_bytes(new_raw)
        except OSError as exc:
            raise ValueError("%s 写回失败：%s" % (path, exc))
        result["written"] = True
    return result


def _format_text_results(results, show_diff):
    changed_files = 0
    for result in results:
        if "error" in result:
            print("%s：错误：%s" % (result["file"], result["error"]),
                  file=sys.stderr)
            continue
        if result["changed"]:
            changed_files += 1
            parts = ["%s %d" % (name, result["counts"].get(name, 0))
                     for name in ("quotes", "terms", "fences", "lists",
                                  "list_merges", "list_splits", "eol")
                     if result["counts"].get(name, 0)]
            suffix = "，已写回" if result.get("written") else ""
            print("%s：变更 %d 行，移除空行 %d 行（%s）%s" % (
                result["file"], result["changed_lines"],
                result["removed_blank_lines"], " / ".join(parts), suffix))
            for change in result["changes"]:
                line_no = change["line"]
                rules_text = ",".join(change["rules"])
                if not show_diff:
                    print("  L%d [%s]" % (line_no, rules_text))
                elif change["rules"] == ["lists"] and \
                        change.get("after") is None:
                    print("  L%d [%s] 删除空行" % (line_no, rules_text))
                elif change["rules"] == ["eol"]:
                    print("  L%d [%s] 文件末尾补换行" % (line_no, rules_text))
                else:
                    print("  L%d [%s]" % (line_no, rules_text))
                    for before in (change.get("before") or "").split("\n"):
                        print("    - %s" % before)
                    for after in (change.get("after") or "").split("\n"):
                        print("    + %s" % after)
        else:
            print("%s：无需变更" % result["file"])
        if not result["invariants"]["ok"]:
            for failure in result["invariants"]["failures"]:
                print("  [保护项校验失败] %s" % failure)
    errors = sum(1 for item in results if "error" in item)
    invalid = sum(1 for item in results
                  if "invariants" in item and not item["invariants"]["ok"])
    unchanged = sum(1 for item in results
                    if "error" not in item and not item["changed"])
    print("检查 %d 个文件：变更 %d / 无变更 %d / 错误 %d / 校验失败 %d" % (
        len(results), changed_files, unchanged, errors, invalid))


def _build_payload(command, results, files, rules):
    findings = []
    for result in results:
        if "error" in result:
            findings.append({
                "rule": "input", "severity": "error",
                "file": result["file"], "line": 0,
                "message": result["error"],
            })
        else:
            for failure in result["invariants"]["failures"]:
                findings.append({
                    "rule": "invariant", "severity": "error",
                    "file": result["file"], "line": 0,
                    "message": failure,
                })
    total_counts = _new_counts()
    for result in results:
        for name in total_counts:
            total_counts[name] += result.get("counts", {}).get(name, 0)
    summary = {
        "files": len(results),
        "errors": sum(1 for item in results if "error" in item),
        "changed_files": sum(1 for item in results if item.get("changed")),
        "changed_lines": sum(item.get("changed_lines", 0) for item in results),
        "removed_blank_lines": sum(item.get("removed_blank_lines", 0)
                                   for item in results),
        "written_files": sum(1 for item in results if item.get("written")),
        "invariant_failures": len(findings),
        "rules": sorted(rules),
        "counts": total_counts,
    }
    return {
        "tool": "md_format",
        "command": command,
        "files": [str(path) for path in files],
        "results": results,
        "findings": findings,
        "summary": summary,
    }


_EXAMPLES = """示例：
  python scripts/md_format.py check README.md
  python scripts/md_format.py format --diff README.md
  python scripts/md_format.py format --write --backup README.md
  python scripts/md_format.py format --rules quotes,lists docs/
  python scripts/md_format.py verify before.md after.md
"""


def _build_parser():
    parser = argparse.ArgumentParser(
        description="markdown-guide 的确定性格式化与保护项校验器（标准库、零依赖）",
        epilog=_EXAMPLES,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add_rules(target):
        target.add_argument(
            "--rules", default="all",
            help="启用的规则，逗号分隔：quotes,terms,fences,lists；或 all（默认 all）")

    check_parser = sub.add_parser(
        "check", help="检查待格式化项，不写盘；有待变更项时退出码 1")
    add_rules(check_parser)
    check_parser.add_argument("--diff", action="store_true",
                              help="文本输出展示逐行前后内容")
    check_parser.add_argument("--json", action="store_true", help="输出 UTF-8 JSON")
    check_parser.add_argument("paths", nargs="+",
                              help="一个或多个 .md 文件或目录；目录递归收集 *.md")

    format_parser = sub.add_parser(
        "format", help="执行格式化（默认只预览；--write 才原地写回）")
    add_rules(format_parser)
    write_group = format_parser.add_mutually_exclusive_group()
    write_group.add_argument("--write", action="store_true", help="原地写回文件")
    write_group.add_argument("--dry-run", action="store_true",
                             help="只预览，不写回（默认）")
    format_parser.add_argument("--backup", action="store_true",
                               help="配合 --write，写回前备份为 <文件>.bak")
    format_parser.add_argument("--diff", action="store_true",
                               help="文本输出展示逐行前后内容")
    format_parser.add_argument("--json", action="store_true", help="输出 UTF-8 JSON")
    format_parser.add_argument("paths", nargs="+",
                               help="一个或多个 .md 文件或目录；目录递归收集 *.md")

    verify_parser = sub.add_parser(
        "verify", help="校验改写前后的保护项不变量")
    verify_parser.add_argument("before", help="改写前的 Markdown 文件")
    verify_parser.add_argument("after", help="改写后的 Markdown 文件")
    verify_parser.add_argument("--json", action="store_true", help="输出 UTF-8 JSON")
    return parser


def _run_verify(args):
    before_path, after_path = Path(args.before), Path(args.after)
    for path in (before_path, after_path):
        if not path.is_file():
            print("错误：路径不存在：%s" % path, file=sys.stderr)
            return 2
    try:
        _, _, before_lines, before_meta = _read_file(before_path)
        _, _, after_lines, after_meta = _read_file(after_path)
    except ValueError as exc:
        print("错误：%s" % exc, file=sys.stderr)
        return 2
    invariants = check_invariants(before_lines, after_lines,
                                  before_meta, after_meta)
    if args.json:
        findings = [{
            "rule": "invariant", "severity": "error",
            "file": str(after_path), "line": 0, "message": failure,
        } for failure in invariants["failures"]]
        payload = {
            "tool": "md_format",
            "command": "verify",
            "files": [str(before_path), str(after_path)],
            "ok": invariants["ok"],
            "failures": invariants["failures"],
            "findings": findings,
            "summary": {"error": len(findings), "warning": 0, "info": 0},
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    elif invariants["ok"]:
        print("校验通过：%s -> %s" % (before_path, after_path))
    else:
        print("校验失败：%s -> %s" % (before_path, after_path))
        for failure in invariants["failures"]:
            print("  - %s" % failure)
    return 0 if invariants["ok"] else 1


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(errors="replace")
            except (AttributeError, ValueError):
                pass
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "verify":
        return _run_verify(args)
    try:
        rules = _parse_rules(args.rules)
        files = _collect_paths(args.paths)
    except ValueError as exc:
        print("错误：%s" % exc, file=sys.stderr)
        return 2
    write = (args.command == "format" and bool(getattr(args, "write", False))
             and not bool(getattr(args, "dry_run", False)))
    backup = args.command == "format" and bool(getattr(args, "backup", False))
    results = []
    for path in files:
        try:
            result = _format_file(path, rules, write, backup)
        except (ValueError, OSError) as exc:
            result = {"file": str(path), "error": str(exc)}
        results.append(result)
    if args.json:
        payload = _build_payload(args.command, results, files, rules)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        _format_text_results(results, bool(getattr(args, "diff", False)))
    errors = sum(1 for item in results if "error" in item)
    invalid = sum(1 for item in results
                  if "invariants" in item and not item["invariants"]["ok"])
    changed = any(item.get("changed") for item in results)
    if errors:
        return 2
    if invalid:
        return 1
    if args.command == "check" and changed:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
