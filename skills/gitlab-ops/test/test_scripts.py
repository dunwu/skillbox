"""scripts/ 目录测试——验证 Python 脚本语法正确且 --help 可正常运行。"""

import ast
import json
import os
import subprocess
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse

SCRIPTS_DIR = os.path.join(os.path.dirname(__file__), "..", "scripts")


def run_script(script_name, args=None, env_overrides=None):
    """使用占位环境变量运行 scripts/ 下的脚本，返回 (rc, stdout, stderr)。

    env_overrides 用于覆盖占位值（例如指向本地桩服务的 GITLAB_URL）。
    """
    if args is None:
        args = ["--help"]
    elif isinstance(args, str):
        args = args.split()
    script_path = os.path.join(SCRIPTS_DIR, script_name)
    env = os.environ.copy()
    env.setdefault("GITLAB_URL", "https://placeholder.local")
    env.setdefault("GITLAB_TOKEN", "placeholder-token")
    env.setdefault("GITLAB_PROJECT", "placeholder/project")
    if env_overrides:
        env.update(env_overrides)
    result = subprocess.run(
        ["python", script_path] + args,
        capture_output=True, text=True, timeout=15,
        env=env,
    )
    return result.returncode, result.stdout.strip(), result.stderr.strip()


PROJECT_PATH = "placeholder/project"
PROJECT_API = "/api/v4/projects/" + quote(PROJECT_PATH, safe="")


class StubGitLabServer:
    """本地 GitLab API 桩，记录请求路径并按路由返回 JSON。"""

    def __init__(self):
        self.paths = []
        self.routes = {}
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                outer.paths.append(self.path)
                parsed = urlparse(self.path)
                payload = outer.routes.get(parsed.path)
                if callable(payload):
                    payload = payload(parsed)
                status = 200
                if payload is None:
                    status, payload = 404, {"message": "404 Not Found"}
                body = json.dumps(payload).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def close(self):
        self._server.shutdown()
        self._server.server_close()

    def assert_project_scoped(self, testcase):
        """断言所有请求都落在 /api/v4/projects/{encoded} 作用域内。"""
        unscoped = [p for p in self.paths if not p.startswith(PROJECT_API)]
        testcase.assertEqual(unscoped, [], f"Unscoped requests: {unscoped}")


class TestScriptSyntax(unittest.TestCase):
    """验证所有脚本编译无语法错误。"""

    scripts = [
        "mr_batch_merge.py",
        "issue_triage.py",
        "ci_retry_failed.py",
        "repo_audit.py",
        "release_notes.py",
        "branch_cleanup.py",
        "env_check.py",
    ]

    def test_all_scripts_compile(self):
        """验证 scripts/ 下每个脚本通过 py_compile 编译无语法错误。"""
        for script in self.scripts:
            path = os.path.join(SCRIPTS_DIR, script)
            result = subprocess.run(
                ["python", "-c",
                 f"import py_compile; py_compile.compile(r'{path}', doraise=True)"],
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(result.returncode, 0,
                             f"{script} has syntax errors: {result.stderr}")


class TestMRBatchMerge(unittest.TestCase):
    """mr_batch_merge.py 测试。"""

    def test_help(self):
        rc, out, _ = run_script("mr_batch_merge.py")
        self.assertEqual(rc, 0)
        self.assertIn("--label", out)
        self.assertIn("--dry-run", out)
        self.assertIn("--squash", out)


class TestIssueTriage(unittest.TestCase):
    """issue_triage.py 测试。"""

    def test_help(self):
        rc, out, _ = run_script("issue_triage.py")
        self.assertEqual(rc, 0)
        self.assertIn("--no-label", out)
        self.assertIn("--assign", out)


class TestCIRetryFailed(unittest.TestCase):
    """ci_retry_failed.py 测试。"""

    def test_help(self):
        rc, out, _ = run_script("ci_retry_failed.py")
        self.assertEqual(rc, 0)
        self.assertIn("--ref", out)
        self.assertIn("--dry-run", out)


class TestRepoAudit(unittest.TestCase):
    """repo_audit.py 测试。"""

    def test_help(self):
        rc, out, _ = run_script("repo_audit.py")
        self.assertEqual(rc, 0)
        self.assertIn("--output", out)


class TestReleaseNotes(unittest.TestCase):
    """release_notes.py 测试。"""

    def test_help(self):
        rc, out, _ = run_script("release_notes.py")
        self.assertEqual(rc, 0)
        self.assertIn("--output", out)


class TestBranchCleanup(unittest.TestCase):
    """branch_cleanup.py 测试。"""

    def test_help(self):
        rc, out, _ = run_script("branch_cleanup.py")
        self.assertEqual(rc, 0)
        self.assertIn("--target", out)
        self.assertIn("--dry-run", out)
        self.assertIn("--remote", out)

    def test_dry_run_local(self):
        """branch_cleanup.py --dry-run 应在任意 git 仓库中正常运行。"""
        rc, out, err = run_script("branch_cleanup.py", ["--dry-run", "--target", "master"])
        self.assertEqual(rc, 0)


class TestEnvCheck(unittest.TestCase):
    """env_check.py 测试——环境前置依赖检查。"""

    def _run_env_check(self, args=None):
        """使用可选参数运行 env_check.py，返回 (rc, stdout, stderr)。"""
        script_path = os.path.join(SCRIPTS_DIR, "env_check.py")
        cmd = ["python", script_path]
        if args:
            if isinstance(args, str):
                args = args.split()
            cmd.extend(args)
        # 外层预算须大于 env_check 内层最坏耗时：4 项依赖各自 timeout=15，串行最坏 60s
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=70,
        )
        return result.returncode, result.stdout.strip(), result.stderr.strip()

    def test_check_mode(self):
        """默认模式应报告 python3、git、glab、PyYAML 的状态。"""
        rc, out, _ = self._run_env_check()
        self.assertIn("python3", out)
        self.assertIn("git", out)
        self.assertIn("glab", out)
        self.assertIn("PyYAML", out)

    def test_json_output(self):
        """--json 应生成包含预期字段的有效 JSON。"""
        import json
        rc, out, _ = self._run_env_check("--json")
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertIn("os", data)
        self.assertIn("checks", data)
        self.assertIn("all_ok", data)
        self.assertIn("missing", data)
        # 按名称断言而非锁定数量：新增依赖项不应使本用例失败
        self.assertEqual(
            {c["name"] for c in data["checks"]},
            {"python3", "git", "glab", "PyYAML"},
        )

    def test_install_mode(self):
        """--install 应无错运行（工具齐全时为空操作）。"""
        rc, out, _ = self._run_env_check("--install")
        self.assertIn("python3", out)
        self.assertIn("git", out)
        self.assertIn("glab", out)
        self.assertIn("PyYAML", out)


class TestProjectScopedPaths(unittest.TestCase):
    """静态契约：直接传给 HTTP 方法的字面量路径必须显式限定作用域。"""

    HTTP_METHODS = {"get", "get_all", "put", "post", "delete"}
    GLOBAL_PREFIXES = ("/users",)

    def test_no_unscoped_literal_paths(self):
        """scripts/ 下不得出现绕过 project_path() 的项目级 REST 路径。"""
        offenders = []
        for script in TestScriptSyntax.scripts:
            path = os.path.join(SCRIPTS_DIR, script)
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=path)
            assigned = {}
            for node in ast.walk(tree):
                if (isinstance(node, ast.Assign) and len(node.targets) == 1
                        and isinstance(node.targets[0], ast.Name)):
                    assigned[node.targets[0].id] = node.value
            for node in ast.walk(tree):
                if not (isinstance(node, ast.Call)
                        and isinstance(node.func, ast.Attribute)
                        and isinstance(node.func.value, ast.Name)
                        and node.func.value.id == "client"):
                    continue
                if node.func.attr not in self.HTTP_METHODS or not node.args:
                    continue
                first = self._resolve(node.args[0], assigned)
                if self._is_project_path(first) or self._is_global(first):
                    continue
                offenders.append(f"{script}:{node.lineno}")
        self.assertEqual(
            offenders, [],
            f"REST paths must go through client.project_path(): {offenders}",
        )

    @staticmethod
    def _resolve(node, assigned):
        if isinstance(node, ast.Name):
            return assigned.get(node.id, node)
        return node

    @staticmethod
    def _is_project_path(node):
        return (isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "project_path")

    def _is_global(self, node):
        prefix = self._literal_prefix(node)
        return prefix is not None and prefix.startswith(self.GLOBAL_PREFIXES)

    @staticmethod
    def _literal_prefix(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        if isinstance(node, ast.JoinedStr) and node.values:
            first = node.values[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                return first.value
        return None


class TestRepoAuditStub(unittest.TestCase):
    """repo_audit.py 通过桩服务验证请求路径与报告内容。"""

    def test_project_scoped_requests_and_report(self):
        server = StubGitLabServer()
        self.addCleanup(server.close)
        server.routes = {
            PROJECT_API: {
                "name": "demo",
                "path_with_namespace": PROJECT_PATH,
                "default_branch": "main",
                "visibility": "private",
                "web_url": "https://gitlab.example/demo",
            },
            PROJECT_API + "/repository/branches": [{"name": "main"}, {"name": "dev"}],
            PROJECT_API + "/merge_requests": [{"iid": 1, "title": "feat: a"}],
            PROJECT_API + "/issues": [{"iid": 2}, {"iid": 3}],
            PROJECT_API + "/pipelines": [
                {"id": 9, "status": "success", "ref": "main"}
            ],
            PROJECT_API + "/pipeline_schedules": [],
        }
        rc, out, err = run_script(
            "repo_audit.py", ["--output", "json"], {"GITLAB_URL": server.url}
        )
        self.assertEqual(rc, 0, err)
        server.assert_project_scoped(self)
        report = json.loads(out)
        self.assertEqual(report["project"]["name"], "demo")
        self.assertEqual(report["branches"]["count"], 2)
        self.assertEqual(report["open_mrs"], 1)
        self.assertEqual(report["open_issues"], 2)
        self.assertEqual(report["latest_pipeline"]["id"], 9)


class TestIssueTriageStub(unittest.TestCase):
    """issue_triage.py 通过桩服务验证项目级 issue 列表。"""

    def test_lists_project_issues(self):
        server = StubGitLabServer()
        self.addCleanup(server.close)
        server.routes = {
            PROJECT_API + "/issues": [
                {"iid": 7, "title": "fix: bug", "labels": [],
                 "author": {"username": "alice"}},
            ],
        }
        rc, out, err = run_script(
            "issue_triage.py", [], {"GITLAB_URL": server.url}
        )
        self.assertEqual(rc, 0, err)
        server.assert_project_scoped(self)
        text = out + "\n" + err
        self.assertIn("#7", text)
        self.assertIn("alice", text)
        self.assertTrue(any("state=opened" in p for p in server.paths))


class TestMRBatchMergeStub(unittest.TestCase):
    """mr_batch_merge.py 通过桩服务验证项目级 MR 列表。"""

    def test_lists_project_mrs(self):
        server = StubGitLabServer()
        self.addCleanup(server.close)
        server.routes = {
            PROJECT_API + "/merge_requests": [{"iid": 3, "title": "feat: x"}],
        }
        rc, out, err = run_script(
            "mr_batch_merge.py", ["--dry-run"], {"GITLAB_URL": server.url}
        )
        self.assertEqual(rc, 0, err)
        server.assert_project_scoped(self)
        text = out + "\n" + err
        self.assertIn("!3", text)
        self.assertIn("[DRY RUN]", text)


class TestReleaseNotesStub(unittest.TestCase):
    """release_notes.py 通过桩服务验证项目级已合并 MR 聚合。"""

    def test_groups_merged_mrs(self):
        server = StubGitLabServer()
        self.addCleanup(server.close)
        server.routes = {
            PROJECT_API + "/merge_requests": [
                {"iid": 4, "title": "feat: add", "labels": ["feature"],
                 "merged_at": "2026-01-02T03:04:05Z",
                 "author": {"username": "bob"}},
            ],
        }
        rc, out, err = run_script(
            "release_notes.py", [], {"GITLAB_URL": server.url}
        )
        self.assertEqual(rc, 0, err)
        server.assert_project_scoped(self)
        self.assertIn("### Features", out)
        self.assertIn("- feat: add (!4) @bob", out)


class TestCIRetryFailedStub(unittest.TestCase):
    """ci_retry_failed.py 通过桩服务验证项目级流水线/job 查询。"""

    def test_lists_failed_jobs_dry_run(self):
        server = StubGitLabServer()
        self.addCleanup(server.close)
        server.routes = {
            PROJECT_API + "/pipelines": [
                {"id": 11, "ref": "main", "created_at": "2026-01-01T00:00:00Z"},
            ],
            PROJECT_API + "/pipelines/11/jobs": [
                {"id": 101, "name": "build", "stage": "build"},
            ],
        }
        rc, out, err = run_script(
            "ci_retry_failed.py", ["--dry-run"], {"GITLAB_URL": server.url}
        )
        self.assertEqual(rc, 0, err)
        server.assert_project_scoped(self)
        text = out + "\n" + err
        self.assertIn("Job #101", text)
        self.assertIn("Done: 0 job(s) retried", text)
        self.assertTrue(any("status=failed" in p for p in server.paths))


class TestBranchCleanupRemoteStub(unittest.TestCase):
    """branch_cleanup.py --remote 通过桩服务验证翻页与 compare 过滤。"""

    def test_pagination_and_compare_filter(self):
        server = StubGitLabServer()
        self.addCleanup(server.close)

        def branches(parsed):
            page = int(parse_qs(parsed.query).get("page", ["1"])[0])
            if page == 1:
                return [{"name": f"keep{i}"} for i in range(100)]
            return [
                {"name": "feature/done"},
                {"name": "feature/wip"},
                {"name": "feature/slow"},
            ]

        def compare(parsed):
            branch = parse_qs(parsed.query)["to"][0]
            if branch == "feature/slow":
                return {"commits": [], "compare_timeout": True}
            if branch == "feature/done":
                return {"commits": []}
            return {"commits": [{"id": "abc123"}]}

        server.routes = {
            PROJECT_API + "/repository/branches": branches,
            PROJECT_API + "/protected_branches": (
                [{"name": f"keep{i}"} for i in range(100)]
                + [{"name": "main"}]
            ),
            PROJECT_API + "/repository/compare": compare,
        }
        rc, out, err = run_script(
            "branch_cleanup.py",
            ["--remote", "--dry-run", "--target", "main"],
            {"GITLAB_URL": server.url},
        )
        self.assertEqual(rc, 0, err)
        server.assert_project_scoped(self)
        text = out + "\n" + err
        self.assertIn("Found 1 merged remote branch(es)", text)
        self.assertIn("feature/done", text)
        self.assertNotIn("feature/wip", text)
        self.assertIn("compare timed out", text)
        self.assertTrue(any("page=2" in p for p in server.paths))


if __name__ == "__main__":
    unittest.main()
