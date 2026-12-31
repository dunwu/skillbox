#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""md_format.py 的边界用例。"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import md_format  # noqa: E402

ALL_RULES = set(md_format.RULE_NAMES)


class MdFormatTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_text(self, text, rules=None):
        raw = text.encode("utf-8")
        new_raw, events, counts, invariants, _, _ = md_format.format_bytes(
            raw, ALL_RULES if rules is None else set(rules))
        self.assertTrue(invariants["ok"], invariants["failures"])
        return new_raw.decode("utf-8"), events, counts

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        return path

    def run_cmd(self, *args):
        return md_format.main(list(args))

    def test_quotes_only_chinese_prose(self):
        text = (
            '- Q 称"框架的框架"。\n'
            '- `"code"` 与 id="userDao" 保留。\n'
            '- 如 "userList" 所示。\n'
            '- Servlet "一次读全量" 模型。\n'
            '- getBean("&"+name) 保留。\n'
            '- Mapped "..." 保留。\n'
            '- 未闭合 "引号 保留。\n'
        )
        expected = (
            '- Q 称“框架的框架”。\n'
            '- `"code"` 与 id="userDao" 保留。\n'
            '- 如“userList”所示。\n'
            '- Servlet“一次读全量”模型。\n'
            '- getBean("&"+name) 保留。\n'
            '- Mapped "..." 保留。\n'
            '- 未闭合 "引号 保留。\n'
        )
        out, _, counts = self.run_text(text)
        self.assertEqual(out, expected)
        self.assertEqual(counts["quotes"], 3)

    def test_quotes_skip_html_and_links(self):
        text = '中文 <a title="hello">"链接"</a> 与 [文档](a/"b".md) 引用。\n'
        out, _, _ = self.run_text(text)
        self.assertEqual(
            out, '中文 <a title="hello">“链接”</a> 与 [文档](a/"b".md) 引用。\n')

    def test_terms_conservative(self):
        text = (
            "Restful API 与 ClassPath/FileSystem/Url 术语。\n"
            "`Restful` 和 [链接](Restful/Url.xml) 与 application/json、web.xml 保持。\n"
            "使用 jvm 与 年轻代。\n"
        )
        expected = (
            "RESTful API 与 ClassPath/FileSystem/URL 术语。\n"
            "`Restful` 和 [链接](Restful/Url.xml) 与 application/json、web.xml 保持。\n"
            "使用 JVM 与 新生代。\n"
        )
        out, _, counts = self.run_text(text)
        self.assertEqual(out, expected)
        self.assertEqual(counts["terms"], 2)

    def test_fences_annotate_bare_blocks(self):
        text = (
            "```\n$ echo hi\n```\n\n"
            "```\nBean 执行顺序\n  -> next\n```\n\n"
            "```\npublic class A {}\n```\n\n"
            "```json\n{}\n```\n"
        )
        expected = (
            "```shell\n$ echo hi\n```\n\n"
            "```text\nBean 执行顺序\n  -> next\n```\n\n"
            "```java\npublic class A {}\n```\n\n"
            "```json\n{}\n```\n"
        )
        out, _, counts = self.run_text(text)
        self.assertEqual(out, expected)
        self.assertEqual(counts["fences"], 3)

    def test_compact_unordered_lists(self):
        text = (
            "- Q1\n  → c1\n\n- Q2\n\n  → c2\n\n文字段落\n\n"
            "- Q3\n\n段落二\n\n1. 有序一\n\n2. 有序二\n"
        )
        expected = (
            "- Q1\n  → c1\n- Q2\n  → c2\n\n文字段落\n\n"
            "- Q3\n\n段落二\n\n1. 有序一\n\n2. 有序二\n"
        )
        out, _, counts = self.run_text(text)
        self.assertEqual(out, expected)
        self.assertEqual(counts["lists"], 2)

    def test_merge_paragraph_continuation_into_nested_item(self):
        text = (
            "- 【L3】求值顺序与短路机制\n"
            "\n"
            "  自动配置候选类在进入解析前先经三个 `AutoConfigurationImportFilter`"
            "（`OnClassCondition`、`OnBeanCondition`、\n"
            "  `OnWebApplicationCondition`）基于 ASM 元数据做快速过滤——不加载类字节码"
            "即可判定类级条件（如 `@ConditionalOnClass`、`@ConditionalOnWebApplication`），\n"
            "  整类不满足直接短路跳过，不进入后续解析；进入解析的条件按"
            "「类级条件先于方法级条件」求值，任一条件不满足即短路。\n"
            "\n"
            "  其中 `@ConditionalOnBean`/`@ConditionalOnMissingBean` 依赖 "
            "BeanDefinition 注册表的当前状态，必须最后求值——\n"
            "  这也是自动配置类整体被排到用户配置之后处理的根本原因"
            "（见本文档「SpringBoot 是如何实现自动配置的？」）。\n"
            "\n"
            "- 【L3】条件评估时机有坑\n"
            "\n"
            "  `@ConditionalOnBean`/`@ConditionalOnMissingBean` 的判断依赖 "
            "BeanDefinition 的注册顺序，\n"
            "  用在用户 `@ComponentScan` 扫到的普通配置类上时顺序不可控、极易误判；"
            "官方只保证它们在自动配置类（最后处理）中可靠。\n"
            "\n"
            "- 【L4】自定义条件\n"
            "\n"
            "  实现 `org.springframework.context.annotation.Condition` 接口"
            "（或继承 `SpringBootCondition`）即可定义任意判断逻辑，\n"
            "  配合自定义组合注解（元注解标注 `@Conditional`）封装成团队内部的条件注解。\n"
        )
        expected = (
            "- 【L3】求值顺序与短路机制\n"
            "  - 自动配置候选类在进入解析前先经三个 `AutoConfigurationImportFilter`"
            "（`OnClassCondition`、`OnBeanCondition`、`OnWebApplicationCondition`）"
            "基于 ASM 元数据做快速过滤——不加载类字节码即可判定类级条件"
            "（如 `@ConditionalOnClass`、`@ConditionalOnWebApplication`），"
            "整类不满足直接短路跳过，不进入后续解析；进入解析的条件按"
            "「类级条件先于方法级条件」求值，任一条件不满足即短路。"
            "其中 `@ConditionalOnBean`/`@ConditionalOnMissingBean` 依赖 "
            "BeanDefinition 注册表的当前状态，必须最后求值—— "
            "这也是自动配置类整体被排到用户配置之后处理的根本原因"
            "（见本文档「SpringBoot 是如何实现自动配置的？」）。\n"
            "- 【L3】条件评估时机有坑\n"
            "  - `@ConditionalOnBean`/`@ConditionalOnMissingBean` 的判断依赖 "
            "BeanDefinition 的注册顺序，用在用户 `@ComponentScan` 扫到的普通配置类上时"
            "顺序不可控、极易误判；官方只保证它们在自动配置类（最后处理）中可靠。\n"
            "- 【L4】自定义条件\n"
            "  - 实现 `org.springframework.context.annotation.Condition` 接口"
            "（或继承 `SpringBootCondition`）即可定义任意判断逻辑，配合自定义组合注解"
            "（元注解标注 `@Conditional`）封装成团队内部的条件注解。\n"
        )
        out, _, counts = self.run_text(text)
        self.assertEqual(out, expected)
        self.assertEqual(counts["list_merges"], 3)
        self.assertEqual(counts["lists"], 6)

    def test_existing_nested_list_and_arrow_continuation_kept(self):
        text = (
            "- 父项\n"
            "  - 子项一\n"
            "  - 子项二\n"
            "\n"
            "- **Q：问题？**\n"
            "  → 答案。\n"
        )
        expected = (
            "- 父项\n"
            "  - 子项一\n"
            "  - 子项二\n"
            "- **Q：问题？**\n"
            "  → 答案。\n"
        )
        out, _, counts = self.run_text(text)
        self.assertEqual(out, expected)
        self.assertEqual(counts["list_merges"], 0)
        self.assertEqual(counts["lists"], 1)

    def test_special_continuation_blocks_not_merged(self):
        text = (
            "- 父项\n"
            "\n"
            "  > 引用内容\n"
            "\n"
            "  ```java\n"
            "  int a = 1;\n"
            "  ```\n"
        )
        out, _, counts = self.run_text(text)
        self.assertEqual(counts["list_merges"], 0)
        self.assertIn("  > 引用内容", out)
        self.assertIn("  ```java", out)
        self.assertNotIn("  - ", out)

    def test_split_long_enumerated_item_with_lead(self):
        body = (
            "启动骨架都在 `SpringApplication#run`（main 方法进入静态 "
            "`SpringApplication.run(Class, String[])`）——"
            "① `SpringApplication#deduceWebApplicationType`：根据类路径推断 "
            "Servlet/Reactive/None，决定创建哪种上下文；"
            "② `getSpringFactoriesInstances`：从 `spring.factories` 加载 "
            "Initializer 和 Listener，加载所有监听器；"
            "③ `prepareEnvironment`：`ConfigDataEnvironmentPostProcessor` "
            "完成配置文件解析，随后发布 `ApplicationEnvironmentPreparedEvent`。"
        )
        text = "- 【L3】源码定位：\n  - " + body + "\n"
        out, _, counts = self.run_text(text)
        self.assertEqual(counts["list_splits"], 1)
        self.assertIn("  - 启动骨架都在 `SpringApplication#run`（main 方法进入静态 "
                      "`SpringApplication.run(Class, String[])`）", out)
        self.assertIn("    - `SpringApplication#deduceWebApplicationType`：", out)
        self.assertIn("    - `getSpringFactoriesInstances`：", out)
        self.assertIn("    - `prepareEnvironment`：", out)
        self.assertNotIn("① `SpringApplication#deduceWebApplicationType`", out)

    def test_split_long_enumerated_item_no_lead(self):
        body = (
            "① 所有 `@Bean` 加 `@ConditionalOnMissingBean`（按类型而非按名称判断）；"
            "② Bean 命名带业务前缀（如 `xxRateLimiter`），配置属性统一 `xx.*` 前缀；"
            "③ 提供总开关 `@ConditionalOnProperty(matchIfMissing = true)`；"
            "④ Boot 2.7+ 用 `@AutoConfiguration` + `AutoConfiguration.imports` "
            "注册，对顺序敏感的依赖声明 `@AutoConfigureAfter`；"
            "⑤ CI 增加覆盖测试：用 `ApplicationContextRunner` 模拟用户定义同类型 "
            "Bean，断言自动配置 Bean 不存在且启动无冲突。"
        )
        text = "- 【L4】starter 设计最佳实践：\n  - " + body + "\n"
        out, _, counts = self.run_text(text)
        self.assertEqual(counts["list_splits"], 1)
        self.assertIn("  - 所有 `@Bean` 加 `@ConditionalOnMissingBean`（按类型而非按名称判断）；", out)
        self.assertIn("  - Bean 命名带业务前缀", out)
        self.assertNotIn("① 所有", out)

    def test_split_skips_version_numbers(self):
        version_body = (
            "Boot 1.x ~ 2.6 用 `spring.factories`（key 为 `EnableAutoConfiguration`，"
            "`SpringFactoriesLoader` 加载）；2.7 过渡期两种文件同时支持、旧方式标记废弃；"
            "3.x 只读 `META-INF/spring/org.springframework.boot.autoconfigure."
            "AutoConfiguration.imports`（`ImportCandidates.load` 加载）。"
        )
        text = "- 【L3】注册文件的版本演进：\n  - " + version_body + "\n"
        out, _, counts = self.run_text(text)
        self.assertEqual(counts["list_splits"], 0)
        self.assertIn("  - Boot 1.x ~ 2.6", out)

    def test_split_keeps_lead_colon_and_attaches_trailing_prose(self):
        body = (
            "全量 `@Lazy` 会把依赖错误推迟到运行期，等于让生产流量当测试，不可取。"
            "渐进方案：① 埋点找出创建最慢的 Top 20 Bean；"
            "② 仅对重量级、低频 Bean 加 `@Lazy`；③ 外部连接改懒连接或异步预热；"
            "④ 拆分不常用模块。预实例化用启动时间换运行期确定性，懒加载反之；"
            "核心原则是把“启动失败”留在启动期暴露，把“启动耗时”移给非关键路径。"
        )
        text = "- 【L4】场景题：\n  - " + body + "\n"
        out, _, counts = self.run_text(text)
        self.assertEqual(counts["list_splits"], 1)
        self.assertIn("  - 全量 `@Lazy` 会把依赖错误推迟到运行期，等于让生产流量当测试，"
                      "不可取。渐进方案：", out)
        self.assertIn("    - 埋点找出创建最慢的 Top 20 Bean；", out)
        self.assertIn("    - 仅对重量级、低频 Bean 加 `@Lazy`；", out)
        self.assertIn("    - 外部连接改懒连接或异步预热；", out)
        self.assertIn("    - 拆分不常用模块。预实例化用启动时间换运行期确定性，懒加载反之；", out)
        self.assertNotIn("① 埋点", out)

    def test_rules_selection(self):
        text = '- 称"术语 Restful"\n\n- 下一项\n'
        out, _, counts = self.run_text(text, rules={"lists"})
        self.assertEqual(out, '- 称"术语 Restful"\n- 下一项\n')
        self.assertEqual(counts["quotes"], 0)
        self.assertEqual(counts["terms"], 0)
        self.assertEqual(counts["lists"], 1)

    def test_preserve_bom_crlf_and_add_trailing_newline(self):
        raw = b"\xef\xbb\xbf# \xe6\xa0\x87\xe9\xa2\x98\r\n\r\n\xe4\xb8\xad\xe6\x96\x87\"\xe5\xbc\x95\xe7\x94\xa8\""
        new_raw, events, counts, invariants, before_meta, after_meta = (
            md_format.format_bytes(raw, ALL_RULES))
        self.assertTrue(invariants["ok"], invariants["failures"])
        self.assertTrue(before_meta["bom"])
        self.assertEqual(before_meta["newline"], "\r\n")
        self.assertEqual(after_meta["newline"], "\r\n")
        self.assertTrue(after_meta["ends_with_newline"])
        self.assertTrue(new_raw.startswith(b"\xef\xbb\xbf"))
        self.assertTrue(new_raw.endswith(b"\r\n"))
        self.assertNotIn(b"\r\n\n", new_raw.replace(b"\r\n\r\n", b""))
        self.assertEqual(counts["eol"], 1)
        self.assertEqual(counts["quotes"], 1)
        self.assertIn("“引用”".encode("utf-8"), new_raw)

    def test_frontmatter_and_protected_regions_unchanged(self):
        text = (
            "---\n"
            'title: "Restful"\n'
            "---\n"
            "\n"
            "Restful 术语。\n"
            "\n"
            "<!-- Restful \"注释\" -->\n"
            "\n"
            "::: details Restful \"标题\"\n"
            "内容 \"引号\"。\n"
            ":::\n"
        )
        out, _, _ = self.run_text(text)
        self.assertIn('title: "Restful"', out)
        self.assertIn("<!-- Restful \"注释\" -->", out)
        self.assertIn('::: details Restful "标题"', out)
        self.assertIn("RESTful 术语。", out)
        self.assertIn("内容“引号”。", out)

    def test_check_and_format_write_backup(self):
        path = self.write("a.md", '- "中文"\n\n- 下一项\n')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.run_cmd("check", str(path)), 1)
        self.assertEqual(path.read_text(encoding="utf-8"),
                         '- "中文"\n\n- 下一项\n')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(
                self.run_cmd("format", "--write", "--backup", str(path)), 0)
        self.assertEqual(path.read_text(encoding="utf-8"),
                         '- “中文”\n- 下一项\n')
        backup = path.with_name("a.md.bak")
        self.assertEqual(backup.read_text(encoding="utf-8"),
                         '- "中文"\n\n- 下一项\n')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.run_cmd("check", str(path)), 0)

    def test_check_json_output(self):
        path = self.write("a.md", "中文English\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(self.run_cmd("check", "--json", str(path)), 0)
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["tool"], "md_format")
        self.assertEqual(payload["summary"]["changed_files"], 0)

    def test_verify_command(self):
        before = self.write("before.md", "- 称\"引用\"\n\n- 下一项\n")
        after = self.write("after.md", "- 称“引用”\n- 下一项\n")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(
                self.run_cmd("verify", str(before), str(after)), 0)
        tampered = self.write("tampered.md", "- 称“引用”\n- 下一项\n\n额外段落\n")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(
                self.run_cmd("verify", str(before), str(tampered)), 1)

    def test_invariants_detect_code_and_link_changes(self):
        before = [
            "---", "title: a", "---", "",
            "```java", "class A {}", "```", "",
            "[文档](a.md) 与 `code`", "",
        ]
        code_changed = list(before)
        code_changed[5] = "class B {}"
        result = md_format.check_invariants(before, code_changed)
        self.assertFalse(result["ok"])
        link_changed = list(before)
        link_changed[8] = "[文档](b.md) 与 `code`"
        result = md_format.check_invariants(before, link_changed)
        self.assertFalse(result["ok"])

    def test_bad_inputs(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.run_cmd("check", str(self.root / "missing.md")), 2)
            self.assertEqual(self.run_cmd("format", "--rules", "bad",
                                          str(self.write("b.md", "x\n"))), 2)
        bad = self.root / "bad.md"
        bad.write_bytes(b"\xff\xfe")
        with contextlib.redirect_stderr(io.StringIO()), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.run_cmd("check", str(bad)), 2)


if __name__ == "__main__":
    unittest.main()
