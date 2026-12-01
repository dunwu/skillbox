"""通用层边界门禁：本 Skill 是通用能力，任何内部定制关键字都不允许出现在源码里。

关键字在源码里用相邻字符串字面量拼接，并避开本文件自身的说明文字，避免自命中。
"""

from __future__ import annotations

import pathlib
import re
import unittest

SKILL_ROOT = pathlib.Path(__file__).resolve().parents[1]
KEYWORDS = ("o" "cp", "vi" "vo")
PATTERN = re.compile(r"(?i)\b(?:" + "|".join(KEYWORDS) + r")\b")

SCAN_SUFFIXES = {".md", ".py", ".yaml", ".yml", ".cmd", ".ps1", ".sh", ".json"}
SKIP_DIRS = {"__pycache__", ".git", ".venv"}
# 凭据文件可能包含内部地址；既不读它，也不把 token 引入测试进程
SKIP_FILES = {SKILL_ROOT / "config" / ".env"}


def iter_scan_files():
    for path in SKILL_ROOT.rglob("*"):
        if not path.is_file() or path in SKIP_FILES:
            continue
        if SKIP_DIRS & set(path.parts):
            continue
        if path.suffix.lower() in SCAN_SUFFIXES:
            yield path


class TestGenericBoundary(unittest.TestCase):
    def test_no_internal_keywords_anywhere(self):
        hits = []
        for path in iter_scan_files():
            rel = path.relative_to(SKILL_ROOT).as_posix()
            text = path.read_text(encoding="utf-8", errors="replace")
            for lineno, line in enumerate(text.splitlines(), start=1):
                if PATTERN.search(line):
                    hits.append(f"{rel}:{lineno}: {line.strip()}")
        self.assertEqual(
            hits, [],
            "通用层出现内部定制关键字，本 Skill 是通用能力，禁止写入：\n" + "\n".join(hits),
        )

    def test_scans_a_reasonable_number_of_files(self):
        """防止 rglob 被误改后「零文件通过」的假绿。"""
        self.assertGreaterEqual(len(list(iter_scan_files())), 10)


if __name__ == "__main__":
    unittest.main()
