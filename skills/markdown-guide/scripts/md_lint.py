#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""markdown-guide 的确定性检查器。

只检查 references 中能写成正则、阈值或映射表的规则，不做语义判断：
spacing / punctuation / sentence / structure / filename / links / terms。

代码块、行内代码、链接路径、Frontmatter、HTML 注释与标签按同长度掩码跳过，
不改变行号。纯标准库，Windows / Linux / macOS 行为一致。

用法：
    python md_lint.py spacing docs/
    python md_lint.py all --json README.md
    python md_lint.py terms --fix notes.md
    python md_lint.py terms --write notes.md

退出码：0 无 finding；1 有 finding；2 参数或输入错误。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CJK = "\u3400-\u4dbf\u4e00-\u9fff"
CJK_CHAR = re.compile("[" + CJK + "]")
FULLWIDTH_DIGIT = re.compile("[\uff10-\uff19]")
PUNCT_FULL = "\uff0c\u3002\uff1b\uff1a\uff1f\uff01\u3001\uff09\u3011\u300b\uff1e"
SEVERITY_ORDER = {"info": 0, "warning": 1, "error": 2}

# 术语表：仅收录 terminology.md 中无歧义的条目；含语义条件的 java 不替换。
TERM_PAIRS = [
    ("Intellij Idea", "IntelliJ IDEA"), ("Eclipse ide", "Eclipse IDE"),
    ("spring boot", "Spring Boot"), ("spring cloud", "Spring Cloud"),
    ("minor gc", "Minor GC"), ("mixed gc", "Mixed GC"), ("full gc", "Full GC"),
    ("old 代", "老年代"), ("Jvm", "JVM"), ("Jdk", "JDK"), ("jre", "JRE"),
    ("Hotspot", "HotSpot"), ("servlet", "Servlet"), ("jsp", "JSP"),
    ("jni", "JNI"), ("jmx", "JMX"), ("jndi", "JNDI"),
    ("年轻代", "新生代"), ("年老代", "老年代"), ("PermGen", "永久代"),
    ("tomcat", "Tomcat"), ("jetty", "Jetty"), ("nginx", "Nginx"),
    ("apache", "Apache"), ("redis", "Redis"), ("kafka", "Kafka"),
    ("rabbitmq", "RabbitMQ"), ("zookeeper", "ZooKeeper"),
    ("elasticsearch", "Elasticsearch"), ("mysql", "MySQL"),
    ("postgresql", "PostgreSQL"), ("mongodb", "MongoDB"), ("docker", "Docker"),
    ("kubernetes", "Kubernetes"), ("linux", "Linux"), ("windows", "Windows"),
    ("macos", "macOS"), ("https", "HTTPS"), ("http", "HTTP"), ("tcp", "TCP"),
    ("udp", "UDP"), ("restful", "RESTful"), ("html", "HTML"), ("css", "CSS"),
    ("json", "JSON"), ("xml", "XML"), ("url", "URL"), ("uri", "URI"),
    ("api", "API"), ("ip", "IP"),
]


def _compile_term(source):
    if re.search("[" + CJK + "]", source):
        return re.compile(re.escape(source))
    return re.compile(r"(?<![A-Za-z0-9_])" + re.escape(source) + r"(?![A-Za-z0-9_])", re.I)


TERM_PATTERNS = [(source, target, _compile_term(source)) for source, target in TERM_PAIRS]


def _finding(rule, severity, path, line, column, message, excerpt=""):
    return {
        "rule": rule, "severity": severity, "file": path, "line": line,
        "column": column, "message": message, "excerpt": excerpt.strip(),
    }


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


def _mask(line, ranges):
    chars = list(line)
    for start, end in ranges:
        for index in range(start, end):
            chars[index] = "\x00"
    return "".join(chars)


def _frontmatter_end(lines):
    index = 0
    while index < len(lines) and not lines[index].strip():
        index += 1
    if index >= len(lines) or lines[index].strip() != "---":
        return -1
    for cursor in range(index + 1, len(lines)):
        if lines[cursor].strip() == "---":
            return cursor
    return -1


def _protected_ranges(line, in_comment):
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
    for match in re.finditer(r"https?://[^\s)<>\]]+", line):
        ranges.append((match.start(), match.end()))
    return ranges, in_comment


def _iter_lines(path):
    """返回 (行号, 原始行, 掩码行, 非保护区间)。"""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ValueError("%s 无法按 UTF-8 读取：%s" % (path, exc))
    lines = text.splitlines()
    front_end = _frontmatter_end(lines)
    in_code, in_comment = False, False
    for number, line in enumerate(lines, 1):
        fence = re.match(r"^\s*(```|~~~)", line)
        if number - 1 <= front_end:
            ranges, in_comment = [(0, len(line))], False
        elif in_code:
            ranges, in_comment = [(0, len(line))], False
            if fence:
                in_code = False
        elif fence:
            ranges, in_comment = [(0, len(line))], False
            in_code = True
        else:
            ranges, in_comment = _protected_ranges(line, in_comment)
        merged = _merge(ranges, len(line))
        yield number, line, _mask(line, merged), _inverse(merged, len(line)), merged


def lint_spacing(path, line, masked, number):
    found = []
    for match in re.finditer(r"([" + CJK + "])([A-Za-z0-9%])", masked):
        found.append(_finding("spacing/cjk-ascii", "error", path, number, match.start() + 2,
                              "中文与半角字母/数字之间缺少空格", line))
    for match in re.finditer(r"([A-Za-z0-9%])([" + CJK + "])", masked):
        found.append(_finding("spacing/cjk-ascii", "error", path, number, match.start() + 1,
                              "半角字母/数字与中文之间缺少空格", line))
    for match in re.finditer(r"([A-Za-z0-9]) +([\u3001\u3002\uff0c\uff1b\uff1a\uff1f\uff01\u3009\u3011\u300b])", masked):
        found.append(_finding("spacing/ascii-fullwidth", "error", path, number, match.start() + 1,
                              "半角字符与全角标点之间不应有空格", line))
    for match in FULLWIDTH_DIGIT.finditer(masked):
        found.append(_finding("spacing/fullwidth-digit", "error", path, number, match.start() + 1,
                              "阿拉伯数字必须使用半角形式", line))
    return found


def lint_punctuation(path, line, masked, number):
    found = []
    if not CJK_CHAR.search(masked):
        if any(char in masked for char in "\uff0c\u3002\uff1b\uff1a\uff1f\uff01\uff08\uff09"):
            found.append(_finding("punctuation/english-fullwidth", "warning", path, number, 1,
                                  "纯英文语句应使用半角标点", line))
        return found
    half = r"[,;:?!()]"
    for match in re.finditer(r"[" + CJK + r"]\s*(" + half + ")|(" + half + r")\s*[" + CJK + "]", masked):
        found.append(_finding("punctuation/halfwidth", "error", path, number, match.start() + 1,
                              "中文语句应使用全角标点", line))
    for match in re.finditer(r"[" + CJK + r"]\s*\.(?!\d)(?![A-Za-z]{1,6}\b)|(?<![\d.])\.\s*[" + CJK + "]", masked):
        found.append(_finding("punctuation/halfwidth", "error", path, number, match.start() + 1,
                              "中文语句的句号应使用全角", line))
    for match in re.finditer(r"^\s*(?:>\s*)*(?:[-*+]\s+|\d+[.)]\s+)?([\u3001\u3002\uff0c\uff1b\uff1a\uff1f\uff01\u3009\u3011\u300b])", masked):
        found.append(_finding("punctuation/line-start", "error", path, number, match.start(1) + 1,
                              "标点符号不得出现在行首", line))
    return found


def _length(text):
    return len(re.sub(r"[\s\u3001\u3002\uff0c\uff1b\uff1a\uff1f\uff01,.;:?!()\uff08\uff09\[\]【】《》\"'`\-—…]+", "", text))


def lint_sentence(path, line, masked, number):
    if masked.lstrip().startswith("|"):
        return []
    if not CJK_CHAR.search(masked):
        return []
    found = []
    for sentence in re.split(r"[。！？；!?;]", masked):
        if not sentence.strip():
            continue
        if _length(sentence) > 100:
            found.append(_finding("sentence/too-long", "warning", path, number, 1,
                                  "逗号分隔的长句超过 100 字", line))
        for clause in re.split(r"[，,、]", sentence):
            size = _length(clause)
            if size > 40:
                found.append(_finding("sentence/clause-40", "error", path, number, 1,
                                      "句子构件 %d 字，超过 40 字上限" % size, line))
            elif size >= 30:
                found.append(_finding("sentence/clause-30", "warning", path, number, 1,
                                      "句子构件 %d 字，需确认语义是否明确" % size, line))
    return found


def lint_structure(path, lines, front_end):
    headings, in_code = [], False
    for number, line in enumerate(lines, 1):
        if number - 1 <= front_end:
            continue
        fence = re.match(r"^\s*(```|~~~)", line)
        if fence:
            in_code = not in_code
            continue
        if in_code:
            continue
        match = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if match:
            headings.append((len(match.group(1)), match.group(2).strip(), number))
    found, stack, children = [], [], {}
    for level, text, number in headings:
        while stack and stack[-1][0] >= level:
            stack.pop()
        parent = stack[-1] if stack else None
        if parent:
            key = (parent[1], parent[2])
            children[key] = children.get(key, 0) + 1
            if level - parent[0] > 1:
                severity = "error" if parent[0] == 1 and level == 3 else "warning"
                found.append(_finding("structure/level-jump", severity, path, number, 1,
                                      "标题层级从 H%d 跳到 H%d" % (parent[0], level), text))
            if text == parent[1]:
                found.append(_finding("structure/duplicate-parent", "warning", path, number, 1,
                                      "子标题与父标题同名", text))
            siblings = [item for item in headings if item[0] == level]
        stack.append((level, text, number))
        if level == 4:
            found.append(_finding("structure/h4", "info", path, number, 1, "谨慎使用四级标题", text))
    seen = {}
    for level, text, number in headings:
        key = (level, text)
        if key in seen:
            found.append(_finding("structure/duplicate-sibling", "error", path, number, 1,
                                  "同级标题重复：%s" % text, text))
        seen[key] = number
    for (parent_text, parent_line), count in children.items():
        if count == 1:
            found.append(_finding("structure/only-child", "info", path, parent_line, 1,
                                  "标题「%s」下只有一个直接子标题" % parent_text, parent_text))
    return found


def lint_filename(path, display):
    found, name = [], Path(display).name
    stem, suffix = Path(name).stem, Path(name).suffix
    if " " in name:
        found.append(_finding("filename/space", "error", display, 0, 1, "文件名不得含空格", name))
    if any(ord(char) > 127 for char in name):
        found.append(_finding("filename/non-ascii", "error", display, 0, 1, "文件名必须使用半角字符", name))
    allowed = {"README", "LICENSE", "CHANGELOG", "CONTRIBUTING", "NOTICE"}
    if re.search(r"[A-Z]", name) and stem.upper() not in allowed:
        found.append(_finding("filename/uppercase", "warning", display, 0, 1, "文件名建议使用小写字母", name))
    if "_" in stem:
        found.append(_finding("filename/underscore", "info", display, 0, 1, "多词文件名建议使用连词线 -", name))
    return found


def lint_links(path, line, masked, number):
    found = []
    for match in re.finditer(r"!?\[[^\]]*\]\(([^)]+)\)", line):
        target = match.group(1).strip().strip("<>").split(" ")[0]
        reason = None
        if re.match(r"^[A-Za-z]:[\\/]", target):
            reason = "本地绝对路径（盘符）"
        elif target.startswith("/home/"):
            reason = "本地绝对路径（/home/）"
        elif target.startswith("~/") or target.startswith("~\\"):
            reason = "本地绝对路径（~）"
        elif target.startswith("file:///"):
            reason = "file:/// 本地路径"
        if reason:
            found.append(_finding("links/local-absolute", "error", path, number, match.start(1) + 1,
                                  "链接目标为%s，应改为 GitLab blob 永久链接或相对路径" % reason, target))
    return found


def _apply_terms(line, spans):
    pieces, cursor = [], 0
    for start, end in spans:
        pieces.append(line[cursor:start])
        segment = line[start:end]
        for _, target, pattern in TERM_PATTERNS:
            segment = pattern.sub(target, segment)
        pieces.append(segment)
        cursor = end
    pieces.append(line[cursor:])
    return "".join(pieces)


def lint_terms(path, line, spans, number):
    found = []
    for start, end in spans:
        segment = line[start:end]
        for source, target, pattern in TERM_PATTERNS:
            for match in pattern.finditer(segment):
                if match.group(0) == target:
                    continue
                found.append(_finding("terms/%s" % source, "info", path, number, start + match.start() + 1,
                                      "术语「%s」应统一为「%s」" % (match.group(0), target), line))
    return found


def _collect(paths):
    files = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files.extend(sorted(item for item in path.rglob("*.md") if item.is_file()))
        elif path.is_file():
            files.append(path)
        else:
            raise ValueError("路径不存在：%s" % raw)
    if not files:
        raise ValueError("未找到可处理的 Markdown 文件")
    return files


def run(paths, command, min_severity):
    files = _collect(paths)
    findings, rewrites = [], []
    for path in files:
        display = str(path)
        if command in ("filename", "all"):
            findings.extend(lint_filename(path, display))
        if command in ("structure", "all"):
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeError) as exc:
                raise ValueError("%s 无法读取：%s" % (path, exc))
            findings.extend(lint_structure(display, lines, _frontmatter_end(lines)))
        try:
            for number, line, masked, spans, _ in _iter_lines(path):
                if command in ("spacing", "all"):
                    findings.extend(lint_spacing(display, line, masked, number))
                if command in ("punctuation", "all"):
                    findings.extend(lint_punctuation(display, line, masked, number))
                if command in ("sentence", "all"):
                    findings.extend(lint_sentence(display, line, masked, number))
                if command in ("links", "all"):
                    findings.extend(lint_links(display, line, masked, number))
                if command in ("terms", "all"):
                    findings.extend(lint_terms(display, line, spans, number))
                if command == "terms":
                    new_line = _apply_terms(line, spans)
                    rewrites.append((path, number, line, new_line))
        except ValueError:
            raise
        except (OSError, UnicodeError) as exc:
            raise ValueError("%s 无法读取：%s" % (path, exc))
    threshold = SEVERITY_ORDER[min_severity]
    findings = [item for item in findings if SEVERITY_ORDER[item["severity"]] >= threshold]
    return files, findings, rewrites


def main(argv=None):
    parser = argparse.ArgumentParser(description="Markdown 规范确定性检查（标准库、零依赖）")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--min-severity", choices=("error", "warning", "info"), default="info")
    parser.add_argument("command", choices=("spacing", "punctuation", "sentence", "structure",
                                            "filename", "links", "terms", "all"))
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--fix", action="store_true", help="terms：输出改写全文到 stdout")
    parser.add_argument("--write", action="store_true", help="terms：原地写回")
    parser.add_argument("--dry-run", action="store_true", help="terms：只报告（默认）")
    args = parser.parse_args(argv)
    if (args.fix or args.write) and args.command != "terms":
        parser.error("--fix/--write 仅适用于 terms 子命令")
    if args.json and (args.fix or args.write):
        parser.error("--json 不能与 --fix/--write 同时使用")
    try:
        files, findings, rewrites = run(args.paths, args.command, args.min_severity)
    except ValueError as exc:
        print("错误：%s" % exc, file=sys.stderr)
        return 2

    if args.command == "terms" and args.write:
        by_file = {}
        for path, _, _, new_line in rewrites:
            by_file.setdefault(path, []).append(new_line)
        for path, lines in by_file.items():
            text = "\n".join(lines)
            if text and not text.endswith("\n"):
                text += "\n"
            path.write_text(text, encoding="utf-8")
    if args.command == "terms" and args.fix:
        rebuilt, current = [], None
        multiple = len(files) > 1
        for path, _, _, new_line in rewrites:
            if current != path:
                if current is not None and multiple:
                    rebuilt.append("")
                if multiple:
                    rebuilt.append("# === %s ===" % path)
                current = path
            rebuilt.append(new_line)
        sys.stdout.write("\n".join(rebuilt) + "\n")

    summary = {"error": 0, "warning": 0, "info": 0}
    for item in findings:
        summary[item["severity"]] += 1
    if args.json:
        print(json.dumps({"tool": "md_lint", "command": args.command, "files": [str(f) for f in files],
                          "findings": findings, "summary": summary}, ensure_ascii=False, indent=2))
    else:
        for item in findings:
            print("%s:%s:%s [%s] %s: %s" % (item["file"], item["line"], item["column"],
                                             item["severity"], item["rule"], item["message"]))
        print("检查 %d 个文件：error %d / warning %d / info %d" %
              (len(files), summary["error"], summary["warning"], summary["info"]))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
