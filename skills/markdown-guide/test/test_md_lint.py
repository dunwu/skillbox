#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""md_lint.py 的边界用例。"""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import md_lint  # noqa: E402


class MdLintTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def run_cmd(self, *args):
        return md_lint.main(list(args))

    def test_spacing_missing_and_ok(self):
        path = self.write("a.md", "中文English\n中文 English\n2024年\n6.5%的\nAir 。\n１２３\n")
        self.assertEqual(self.run_cmd("spacing", str(path)), 1)
        text = path.read_text(encoding="utf-8")
        self.assertIn("中文 English", text)

    def test_spacing_skips_inline_code(self):
        path = self.write("a.md", "`中文English`\n\n```\n中文English\n```\n")
        self.assertEqual(self.run_cmd("spacing", str(path)), 0)

    def test_sentence_thresholds(self):
        cases = [(20, 0), (29, 0), (30, 1), (39, 1), (40, 1)]
        for size, expected in cases:
            path = self.write("s%d.md" % size, "中" * size + "\n")
            with contextlib.redirect_stdout(io.StringIO()):
                code = self.run_cmd("sentence", str(path))
            self.assertEqual(code, expected, "长度 %d" % size)

    def test_sentence_skips_table_rows(self):
        path = self.write("t.md", "| a | b |\n| --- | --- |\n| %s | x |\n" % ("中" * 60))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.run_cmd("sentence", str(path)), 0)

    def test_structure_h1_to_h3_and_duplicate(self):
        path = self.write("s.md", "# 标题\n\n### 三级\n\n## A\n\n### X\n\n## B\n\n### X\n")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = self.run_cmd("--json", "structure", str(path))
        self.assertEqual(code, 1)
        self.assertIn("structure/level-jump", out.getvalue())
        self.assertIn("structure/duplicate-sibling", out.getvalue())

    def test_filename(self):
        good = self.write("good-doc.md", "# x\n")
        self.assertEqual(self.run_cmd("filename", str(good)), 0)
        for name in ("a b.md", "中文.md", "Bad.md", "a_b.md"):
            path = self.write(name, "# x\n")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(self.run_cmd("filename", str(path)), 1, name)

    def test_links(self):
        bad = self.write("bad.md", "[x](D:\\Code\\a.md)\n[y](file:///tmp/a.md)\n[z](~/a.md)\n")
        self.assertEqual(self.run_cmd("links", str(bad)), 1)
        ok = self.write("ok.md", "[x](https://a.com/x)\n[y](./a.md)\n[z](../b.md)\n")
        self.assertEqual(self.run_cmd("links", str(ok)), 0)

    def test_terms_and_fix_keep_code(self):
        path = self.write("t.md", "jvm 与 spring boot 使用年轻代。`jvm`\n")
        self.assertEqual(self.run_cmd("terms", str(path)), 1)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(self.run_cmd("terms", "--fix", str(path)), 1)
        fixed = out.getvalue()
        self.assertIn("JVM", fixed)
        self.assertIn("Spring Boot", fixed)
        self.assertIn("新生代", fixed)
        self.assertIn("`jvm`", fixed)

    def test_terms_skip_already_correct(self):
        path = self.write("t.md", "JSON 与 Linux 写法正确。\n")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.run_cmd("terms", str(path)), 0)

    def test_terms_fix_keeps_link_path(self):
        path = self.write("t.md", "见 [文档](JVM指南.md)，jvm 说明。\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.run_cmd("terms", "--fix", str(path))
        self.assertIn("(JVM指南.md)", out.getvalue())
        self.assertIn("JVM 说明", out.getvalue())

    def test_directory_recursion_and_empty(self):
        self.write("sub/a.md", "中文English\n")
        self.write("sub/b.txt", "中文English\n")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.run_cmd("spacing", str(self.root)), 1)
        empty = self.root / "empty"
        empty.mkdir()
        self.assertEqual(self.run_cmd("spacing", str(empty)), 2)

    def test_missing_path_and_bad_flags(self):
        self.assertEqual(self.run_cmd("spacing", str(self.root / "missing.md")), 2)
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as ctx:
                self.run_cmd("spacing", "--fix", str(self.root))
        self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
