"""gitops.py 命令行测试——帮助、参数校验、安全门禁与命令编排。"""

from __future__ import annotations

import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_ROOT / "scripts" / "gitops.py"
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

import gitops  # noqa: E402


def run_cli(*args: str) -> subprocess.CompletedProcess:
    """以 UTF-8 捕获运行真实 CLI，不访问真实 GitLab。"""
    env = os.environ.copy()
    env.setdefault("GITLAB_URL", "https://placeholder.local")
    env.setdefault("GITLAB_TOKEN", "placeholder-token")
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
        env=env,
    )


class TestHelp(unittest.TestCase):
    """统一元数据应驱动总览、分级帮助、JSON 和错误指引。"""

    def test_root_entry_points_show_only_supported_domains(self):
        for args in ((), ("-h",), ("--help",), ("help",)):
            with self.subTest(args=args):
                result = run_cli(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("gitops", result.stdout)
                for domain in ("workflow", "ci", "mr", "api", "tool", "help"):
                    self.assertIn(domain, result.stdout)
                for unsupported in ("local", "repo", "issue", "server"):
                    self.assertNotIn(f"  {unsupported} ", result.stdout)

    def test_domain_help_lists_focused_actions(self):
        expected = {
            "workflow": ("start", "commit", "submit", "release"),
            "ci": ("status", "list", "jobs", "trace", "retry"),
            "mr": ("list", "view", "diff", "create", "note", "preflight", "merge"),
            "api": ("get", "post", "put", "delete"),
        }
        for domain, actions in expected.items():
            for args in ((domain,), ("help", domain), (domain, "--help")):
                with self.subTest(args=args):
                    result = run_cli(*args)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    for action in actions:
                        self.assertIn(action, result.stdout)

    def test_action_help_describes_arguments_and_examples(self):
        result = run_cli("help", "workflow", "commit")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("gitops workflow commit", result.stdout)
        self.assertIn("--message", result.stdout)
        self.assertIn("--file", result.stdout)
        self.assertIn("--staged", result.stdout)
        self.assertIn("二选一", result.stdout)
        self.assertIn("不会 push", result.stdout)
        self.assertIn("示例", result.stdout)

        standard_help = run_cli("workflow", "commit", "--help")
        self.assertEqual(standard_help.returncode, 0, standard_help.stderr)
        self.assertIn("--message", standard_help.stdout)
        self.assertIn("--staged", standard_help.stdout)

    def test_help_examples_covers_all_domains(self):
        result = run_cli("help", "examples")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("gitops workflow start", result.stdout)
        self.assertIn("gitops ci status", result.stdout)
        self.assertIn("gitops mr preflight", result.stdout)
        self.assertIn("gitops api get", result.stdout)
        self.assertIn("gitops tool release-notes", result.stdout)

    def test_json_help_uses_the_same_command_metadata(self):
        result = run_cli("help", "workflow", "commit", "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["domain"], "workflow")
        self.assertEqual(data["action"], "commit")
        self.assertEqual(data["command"], "gitops workflow commit")
        option_names = {name for option in data["options"] for name in option["flags"]}
        self.assertTrue({"--message", "--file", "--staged"} <= option_names)
        self.assertTrue(data["examples"])

        overview = run_cli("help", "--json")
        self.assertEqual(overview.returncode, 0, overview.stderr)
        self.assertEqual(set(json.loads(overview.stdout)["domains"]),
                         {"workflow", "ci", "mr", "api", "tool", "help"})

    def test_missing_and_conflicting_arguments_point_to_action_help(self):
        cases = (
            ("workflow", "commit"),
            ("workflow", "commit", "--message", "feat: 测试"),
            ("workflow", "commit", "--message", "feat: 测试", "--staged", "--file", "a.py"),
        )
        for args in cases:
            with self.subTest(args=args):
                result = run_cli(*args)
                self.assertEqual(result.returncode, 2)
                self.assertIn("ERROR:", result.stderr)
                self.assertIn("gitops help workflow commit", result.stderr)

    def test_unknown_action_and_help_topic_show_precise_help_entry(self):
        result = run_cli("workflow", "strat")
        self.assertEqual(result.returncode, 2)
        self.assertIn("gitops help workflow", result.stderr)

        result = run_cli("help", "unknown")
        self.assertEqual(result.returncode, 2)
        self.assertIn("gitops help", result.stderr)


class FakeRunner:
    """记录外部命令并返回预置结果，不执行 git/glab。"""

    def __init__(self):
        self.calls = []
        self.responses = []

    def respond(self, *prefix, returncode=0, stdout="", stderr=""):
        self.responses.append((tuple(prefix), returncode, stdout, stderr))

    def __call__(self, command, cwd=None):
        self.calls.append({"command": list(command), "cwd": cwd})
        for prefix, returncode, stdout, stderr in self.responses:
            if tuple(command[:len(prefix)]) == prefix:
                return subprocess.CompletedProcess(command, returncode, stdout, stderr)
        return subprocess.CompletedProcess(command, 0, "", "")

    def commands(self):
        return [call["command"] for call in self.calls]


class ActionCase(unittest.TestCase):
    """隔离凭据、环境检查和外部进程的命令测试基类。"""

    def setUp(self):
        self.runner = FakeRunner()
        self.environment = mock.Mock()
        self.credentials = mock.Mock(return_value=("https://placeholder.local", "secret-token"))
        self.strategy = mock.Mock(return_value="github-flow")
        self.branch = mock.Mock(return_value="feature/VR123-1--demo")
        self.project = mock.Mock(return_value="team/demo")
        self.patchers = [
            mock.patch.object(gitops, "run_command", self.runner, create=True),
            mock.patch.object(gitops.branch_strategy, "current_project", self.project),
            mock.patch.object(gitops, "check_environment", self.environment, create=True),
            mock.patch.object(gitops, "get_gitlab_config", self.credentials, create=True),
            mock.patch.object(gitops, "resolve_strategy", self.strategy, create=True),
            mock.patch.object(gitops, "current_branch", self.branch, create=True),
        ]
        for patcher in self.patchers:
            patcher.start()
            self.addCleanup(patcher.stop)

    def invoke(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = gitops.main(list(args))
        return code, stdout.getvalue(), stderr.getvalue()


class TestCIActions(ActionCase):
    """CI 子命令应精确映射到非交互 glab 命令。"""

    def test_status_supports_current_branch_and_explicit_pipeline(self):
        code, _, err = self.invoke("ci", "status", "--branch", "feature/demo",
                                   "--project", "team/demo")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.runner.commands()[0][:4],
                         ["glab", "ci", "status", "--branch"])
        self.environment.assert_not_called()

        self.runner.calls.clear()
        code, _, err = self.invoke("ci", "status", "--pipeline-id", "123", "--output", "json",
                                   "--project", "team/demo")
        self.assertEqual(code, 0, err)
        command = self.runner.commands()[0]
        self.assertEqual(command[:6],
                         ["glab", "ci", "get", "--pipeline-id", "123", "--output"])
        self.assertIn("json", command)

    def test_list_filters_and_json_output(self):
        code, _, err = self.invoke("ci", "list", "--ref", "master", "--scope", "finished",
                                   "--output", "json", "--project", "team/demo")
        self.assertEqual(code, 0, err)
        command = self.runner.commands()[0]
        self.assertEqual(command[:3], ["glab", "ci", "list"])
        for value in ("--ref", "master", "--scope", "finished", "--output", "json"):
            self.assertIn(value, command)

        self.runner.calls.clear()
        code, _, err = self.invoke("ci", "list", "--scope", "failed", "--project", "team/demo")
        self.assertEqual(code, 0, err)
        command = self.runner.commands()[0]
        self.assertIn("--status", command)
        self.assertIn("failed", command)
        self.assertNotIn("--scope", command)

    def test_jobs_uses_pipeline_api_without_token_in_arguments(self):
        code, _, err = self.invoke("ci", "jobs", "--pipeline-id", "123", "--project", "team/demo")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.runner.commands()[0],
                         ["glab", "api", "projects/team%2Fdemo/pipelines/123/jobs"])
        for command in self.runner.commands():
            self.assertNotIn("secret-token", command)

    def test_trace_and_retry_require_explicit_ids(self):
        for args in (("ci", "jobs"), ("ci", "trace"), ("ci", "retry")):
            with self.subTest(args=args):
                code, _, err = self.invoke(*args)
                self.assertEqual(code, 2)
                self.assertIn(f"gitops help {args[0]} {args[1]}", err)
        self.assertEqual(self.runner.calls, [])

        code, _, err = self.invoke("ci", "trace", "--job-id", "456", "--project", "team/demo")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.runner.commands()[-1][:4], ["glab", "ci", "trace", "456"])

        code, _, err = self.invoke("ci", "retry", "--job-id", "456", "--project", "team/demo")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.runner.commands()[-1][:4], ["glab", "ci", "retry", "456"])
        self.environment.assert_called_once_with()

    def test_missing_credentials_stop_before_external_command(self):
        self.credentials.side_effect = RuntimeError("缺少 GITLAB_TOKEN")
        code, _, err = self.invoke("ci", "list", "--project", "team/demo")
        self.assertEqual(code, 1)
        self.assertIn("GITLAB_TOKEN", err)
        self.assertEqual(self.runner.calls, [])


class TestMRActions(ActionCase):
    """MR 子命令应遵守策略、预检与显式确认门禁。"""

    def test_list_view_diff_and_note(self):
        cases = (
            (("mr", "list", "--state", "merged", "--output", "json", "--project", "team/demo"),
             ["glab", "mr", "list"]),
            (("mr", "view", "--id", "123", "--comments", "--project", "team/demo"),
             ["glab", "mr", "view", "123"]),
            (("mr", "diff", "--id", "123", "--project", "team/demo"),
             ["glab", "mr", "diff", "123"]),
            (("mr", "note", "--id", "123", "--message", "请复查", "--project", "team/demo"),
             ["glab", "mr", "note", "123"]),
        )
        for args, prefix in cases:
            with self.subTest(args=args):
                self.runner.calls.clear()
                self.environment.reset_mock()
                code, _, err = self.invoke(*args)
                self.assertEqual(code, 0, err)
                self.assertEqual(self.runner.commands()[0][:len(prefix)], prefix)
        self.environment.assert_called_once_with()

    def test_list_maps_states_to_supported_glab_flags(self):
        expected = {"opened": None, "merged": "--merged", "closed": "--closed", "all": "--all"}
        for state, flag in expected.items():
            with self.subTest(state=state):
                self.runner.calls.clear()
                code, _, err = self.invoke("mr", "list", "--state", state, "--project", "team/demo")
                self.assertEqual(code, 0, err)
                command = self.runner.commands()[0]
                self.assertNotIn("--state", command)
                if flag:
                    self.assertIn(flag, command)
                else:
                    self.assertFalse(set(command) & {"--merged", "--closed", "--all"})

    def test_create_resolves_strategy_and_never_opens_editor(self):
        code, _, err = self.invoke("mr", "create", "--title", "feat: 测试",
                                   "--description", "摘要", "--project", "team/demo")
        self.assertEqual(code, 0, err)
        command = self.runner.commands()[0]
        self.assertEqual(command[:3], ["glab", "mr", "create"])
        self.assertIn("--target-branch", command)
        self.assertIn("master", command)
        self.assertIn("--source-branch", command)
        self.assertIn("feature/VR123-1--demo", command)
        self.assertIn("--no-editor", command)
        self.environment.assert_called_once_with()

    def test_git_flow_hotfix_create_targets_main(self):
        self.strategy.return_value = "git-flow"
        code, _, err = self.invoke("mr", "create", "--title", "fix: 紧急修复",
                                   "--source-branch", "hotfix/1.2.3.4", "--project", "team/demo")
        self.assertEqual(code, 0, err)
        command = self.runner.commands()[0]
        target_index = command.index("--target-branch") + 1
        self.assertEqual(command[target_index], "main")

    def test_assembly_create_requires_valid_release_version(self):
        self.strategy.return_value = "assembly-flow"
        code, _, err = self.invoke("mr", "create", "--title", "feat: 测试", "--project", "team/demo")
        self.assertEqual(code, 2)
        self.assertIn("--release", err)
        self.assertIn("gitops help mr create", err)
        self.assertEqual(self.runner.calls, [])

        for version in ("1.2.3", "v1.2.3.4", "1.2.3.4-SNAPSHOT"):
            with self.subTest(version=version):
                code, _, err = self.invoke("mr", "create", "--title", "feat: 测试",
                                           "--release", version, "--project", "team/demo")
                self.assertEqual(code, 2)
                self.assertIn("四段纯数字", err)

        code, _, err = self.invoke("mr", "create", "--title", "feat: 测试",
                                   "--release", "1.2.3.4", "--project", "team/demo")
        self.assertEqual(code, 0, err)
        command = self.runner.commands()[-1]
        self.assertIn("release/1.2.3.4", command)

    def test_preflight_reports_machine_readable_merge_gates(self):
        payload = {
            "iid": 123,
            "title": "feat: 测试",
            "source_branch": "feature/demo",
            "target_branch": "master",
            "detailed_merge_status": "mergeable",
            "has_conflicts": False,
            "draft": False,
            "head_pipeline": {"id": 456, "status": "success"},
        }
        self.runner.respond("glab", "api", stdout=json.dumps(payload))
        code, out, err = self.invoke("mr", "preflight", "--id", "123", "--project", "team/demo")
        self.assertEqual(code, 0, err)
        report = json.loads(out)
        self.assertTrue(report["mergeable"])
        self.assertEqual(report["pipeline"]["status"], "success")
        self.assertEqual(report["source_branch"], "feature/demo")
        self.environment.assert_not_called()

    def test_merge_blocks_missing_or_unsuccessful_pipeline(self):
        for pipeline in (None, {"status": "failed"}, {"status": "running"}):
            with self.subTest(pipeline=pipeline):
                self.runner.calls.clear()
                self.runner.responses.clear()
                payload = {
                    "iid": 123, "source_branch": "feature/demo", "target_branch": "master",
                    "detailed_merge_status": "mergeable", "has_conflicts": False, "draft": False,
                    "head_pipeline": pipeline,
                }
                self.runner.respond("glab", "api", stdout=json.dumps(payload))
                code, _, err = self.invoke("mr", "merge", "--id", "123", "--yes",
                                           "--project", "team/demo")
                self.assertEqual(code, 1)
                self.assertIn("流水线", err)
                self.assertFalse(any(command[:3] == ["glab", "mr", "merge"]
                                     for command in self.runner.commands()))

    def test_merge_dry_run_never_executes_merge(self):
        payload = {
            "iid": 123, "source_branch": "feature/demo", "target_branch": "master",
            "detailed_merge_status": "mergeable", "has_conflicts": False, "draft": False,
            "head_pipeline": {"status": "success"},
        }
        self.runner.respond("glab", "api", stdout=json.dumps(payload))
        code, out, err = self.invoke("mr", "merge", "--id", "123", "--dry-run",
                                     "--project", "team/demo")
        self.assertEqual(code, 0, err)
        self.assertIn("dry-run", out.lower())
        self.assertEqual(len(self.runner.commands()), 1)
        self.assertEqual(self.runner.commands()[0][:2], ["glab", "api"])

    def test_merge_requires_confirmation_and_blocks_failed_preflight(self):
        code, _, err = self.invoke("mr", "merge", "--id", "123", "--project", "team/demo")
        self.assertEqual(code, 2)
        self.assertIn("gitops help mr merge", err)

        payload = {
            "iid": 123, "source_branch": "feature/demo", "target_branch": "master",
            "detailed_merge_status": "pipeline", "has_conflicts": False, "draft": False,
            "head_pipeline": {"status": "failed"},
        }
        self.runner.respond("glab", "api", stdout=json.dumps(payload))
        code, _, err = self.invoke("mr", "merge", "--id", "123", "--yes", "--project", "team/demo")
        self.assertEqual(code, 1)
        self.assertIn("预检未通过", err)
        self.assertFalse(any(command[:3] == ["glab", "mr", "merge"]
                             for command in self.runner.commands()))

    def test_squash_checks_mr_commit_authors_instead_of_local_branch(self):
        payload = {
            "iid": 123, "source_branch": "feature/demo", "target_branch": "master",
            "detailed_merge_status": "mergeable", "has_conflicts": False, "draft": False,
            "head_pipeline": {"status": "success"},
        }
        commits_path = "projects/team%2Fdemo/merge_requests/123/commits"
        for commits, expected_code in (
            ([{"author_name": "Alice", "author_email": "alice@example.com"}], 0),
            ([
                {"author_name": "Alice", "author_email": "alice@example.com"},
                {"author_name": "Bob", "author_email": "bob@example.com"},
            ], 1),
        ):
            with self.subTest(expected_code=expected_code):
                self.runner.calls.clear()
                self.runner.responses.clear()
                self.runner.respond("glab", "api", commits_path, stdout=json.dumps(commits))
                self.runner.respond("glab", "api", stdout=json.dumps(payload))
                code, _, err = self.invoke("mr", "merge", "--id", "123", "--yes",
                                           "--method", "squash", "--project", "team/demo")
                self.assertEqual(code, expected_code, err)
                self.assertIn(["glab", "api", commits_path, "--paginate"], self.runner.commands())
                self.assertFalse(any(command[:2] == ["git", "log"]
                                     for command in self.runner.commands()))
                merged = any(command[:3] == ["glab", "mr", "merge"]
                             for command in self.runner.commands())
                self.assertEqual(merged, expected_code == 0)
                if expected_code:
                    self.assertIn("多位作者", err)

    def test_merge_yes_runs_only_after_successful_preflight(self):
        payload = {
            "iid": 123, "source_branch": "feature/demo", "target_branch": "master",
            "detailed_merge_status": "mergeable", "has_conflicts": False, "draft": False,
            "head_pipeline": {"status": "success"},
        }
        self.runner.respond("glab", "api", stdout=json.dumps(payload))
        code, _, err = self.invoke("mr", "merge", "--id", "123", "--yes",
                                   "--remove-source-branch", "--project", "team/demo")
        self.assertEqual(code, 0, err)
        merge = self.runner.commands()[-1]
        self.assertEqual(merge[:4], ["glab", "mr", "merge", "123"])
        self.assertNotIn("--merge", merge)
        self.assertIn("--yes", merge)
        self.assertIn("--remove-source-branch", merge)
        self.environment.assert_called_once_with()

        self.runner.calls.clear()
        code, _, err = self.invoke("mr", "merge", "--id", "123", "--yes", "--method", "rebase",
                                   "--project", "team/demo")
        self.assertEqual(code, 0, err)
        merge = self.runner.commands()[-1]
        self.assertIn("--rebase", merge)
        self.assertIn("--yes", merge)
        self.assertNotIn("--merge", merge)


class TestWorkflowActions(ActionCase):
    """workflow 应把策略、安全门禁和 git/glab 编排成完整流程。"""

    def test_start_uses_strategy_base_and_clean_tree(self):
        cases = (
            ("git-flow", "feature/VR123-1--demo", "develop"),
            ("git-flow", "hotfix/1.2.3.4", "main"),
            ("assembly-flow", "feature/VR123-1--demo", "master"),
            ("github-flow", "feature/demo", "master"),
        )
        for strategy, name, base in cases:
            with self.subTest(strategy=strategy, name=name):
                self.runner.calls.clear()
                self.strategy.return_value = strategy
                code, _, err = self.invoke("workflow", "start", "--name", name)
                self.assertEqual(code, 0, err)
                self.assertEqual(self.runner.commands()[0], ["git", "status", "--porcelain"])
                self.assertIn(["git", "fetch", "origin", base], self.runner.commands())
                self.assertIn(["git", "checkout", "-b", name, f"origin/{base}"],
                              self.runner.commands())
                self.credentials.assert_not_called()
                self.environment.assert_called()

    def test_start_requires_clean_tree_and_preserves_unset_exit_code(self):
        self.runner.respond("git", "status", stdout=" M changed.py\n")
        code, _, err = self.invoke("workflow", "start", "--name", "feature/demo")
        self.assertEqual(code, 1)
        self.assertIn("工作区不干净", err)
        self.assertEqual(len(self.runner.calls), 1)

        self.runner.calls.clear()
        self.runner.responses.clear()
        self.strategy.side_effect = gitops.StrategyUnset("UNSET")
        code, _, err = self.invoke("workflow", "start", "--name", "feature/demo")
        self.assertEqual(code, 3)
        self.assertIn("UNSET", err)
        self.assertEqual(self.runner.calls, [])

    def test_none_strategy_uses_explicit_start_base(self):
        self.strategy.return_value = "none"
        code, _, err = self.invoke("workflow", "start", "--name", "feature/demo")
        self.assertEqual(code, 2)
        self.assertIn("--base", err)

        code, _, err = self.invoke("workflow", "start", "--name", "feature/demo",
                                   "--base", "trunk")
        self.assertEqual(code, 0, err)
        self.assertIn(["git", "checkout", "-b", "feature/demo", "origin/trunk"],
                      self.runner.commands())

    def test_commit_with_files_stages_explicit_paths_and_never_pushes(self):
        code, _, err = self.invoke("workflow", "commit", "--message", "feat: 测试",
                                   "--file", "src/a.py", "--file", "docs/a.md")
        self.assertEqual(code, 0, err)
        commands = self.runner.commands()
        self.assertEqual(commands[0], ["git", "status", "--porcelain"])
        self.assertIn(["git", "add", "--", "src/a.py", "docs/a.md"], commands)
        self.assertIn(["git", "commit", "-m", "feat: 测试"], commands)
        self.assertFalse(any(command[:2] == ["git", "push"] for command in commands))
        self.credentials.assert_not_called()

    def test_commit_staged_does_not_add_or_push(self):
        code, _, err = self.invoke("workflow", "commit", "-m", "fix: 测试", "--staged")
        self.assertEqual(code, 0, err)
        commands = self.runner.commands()
        self.assertFalse(any(command[:2] == ["git", "add"] for command in commands))
        self.assertFalse(any(command[:2] == ["git", "push"] for command in commands))
        self.assertEqual(commands[-1], ["git", "commit", "-m", "fix: 测试"])

    def test_commit_rejects_broad_paths_and_unconfirmed_trunk_commit(self):
        for path in (".", "./", "-A"):
            with self.subTest(path=path):
                self.runner.calls.clear()
                code, _, err = self.invoke("workflow", "commit", "-m", "feat: 测试",
                                           f"--file={path}")
                self.assertEqual(code, 2)
                self.assertIn("显式文件", err)
                self.assertFalse(any(command[:2] == ["git", "add"]
                                     for command in self.runner.commands()))

        self.branch.return_value = "master"
        code, _, err = self.invoke("workflow", "commit", "-m", "feat: 测试", "--staged")
        self.assertEqual(code, 2)
        self.assertIn("--yes", err)
        self.assertFalse(any(command[:2] == ["git", "commit"]
                             for command in self.runner.commands()))

        code, _, err = self.invoke("workflow", "commit", "-m", "feat: 测试", "--staged", "--yes")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.runner.commands()[-1][:2], ["git", "commit"])

    def test_commit_rejects_pathspec_wildcards_and_directories_before_add(self):
        for path in (":/", ":(top)", "*", "src/*.py", "src/"):
            with self.subTest(path=path):
                self.runner.calls.clear()
                code, _, err = self.invoke("workflow", "commit", "-m", "feat: 测试",
                                           f"--file={path}")
                self.assertEqual(code, 2)
                self.assertIn("显式文件", err)
                self.assertFalse(any(command[:2] == ["git", "add"]
                                     for command in self.runner.commands()))

        with tempfile.TemporaryDirectory() as repo:
            Path(repo, "src").mkdir()
            self.runner.calls.clear()
            code, _, err = self.invoke("workflow", "commit", "-m", "feat: 测试",
                                       "--file", "src", "--repo", repo)
            self.assertEqual(code, 2)
            self.assertIn("显式文件", err)
            self.assertFalse(any(command[:2] == ["git", "add"]
                                 for command in self.runner.commands()))

        with tempfile.TemporaryDirectory() as repo:
            self.runner.calls.clear()
            self.runner.responses.clear()
            self.runner.respond("git", "ls-files", stdout="src/a.py\0src/b.py\0")
            code, _, err = self.invoke("workflow", "commit", "-m", "feat: 测试",
                                       "--file", "src", "--repo", repo)
            self.assertEqual(code, 2)
            self.assertIn("显式文件", err)
            self.assertFalse(any(command[:2] == ["git", "add"]
                                 for command in self.runner.commands()))

    def test_submit_pushes_current_branch_then_creates_strategy_mr(self):
        cases = (
            ("git-flow", (), "develop"),
            ("github-flow", (), "master"),
            ("assembly-flow", ("--release", "1.2.3.4"), "release/1.2.3.4"),
        )
        for strategy, extra, target in cases:
            with self.subTest(strategy=strategy):
                self.runner.calls.clear()
                self.strategy.return_value = strategy
                code, _, err = self.invoke("workflow", "submit", "--title", "feat: 测试", *extra)
                self.assertEqual(code, 0, err)
                commands = self.runner.commands()
                self.assertEqual(commands[0], ["git", "status", "--porcelain"])
                push = ["git", "push", "-u", "origin", "feature/VR123-1--demo"]
                self.assertIn(push, commands)
                create = commands[-1]
                self.assertEqual(create[:3], ["glab", "mr", "create"])
                self.assertIn(target, create)
                self.assertLess(commands.index(push), len(commands) - 1)

    def test_git_flow_hotfix_submit_targets_main(self):
        self.strategy.return_value = "git-flow"
        self.branch.return_value = "hotfix/1.2.3.4"
        code, _, err = self.invoke("workflow", "submit", "--title", "fix: 紧急修复")
        self.assertEqual(code, 0, err)
        create = self.runner.commands()[-1]
        self.assertEqual(create[create.index("--source-branch") + 1], "hotfix/1.2.3.4")
        self.assertEqual(create[create.index("--target-branch") + 1], "main")

    def test_submit_blocks_dirty_tree_and_assembly_without_release(self):
        self.runner.respond("git", "status", stdout=" M changed.py\n")
        code, _, err = self.invoke("workflow", "submit", "--title", "feat: 测试")
        self.assertEqual(code, 1)
        self.assertFalse(any(command[:2] == ["git", "push"] for command in self.runner.commands()))

        self.runner.calls.clear()
        self.runner.responses.clear()
        self.strategy.return_value = "assembly-flow"
        code, _, err = self.invoke("workflow", "submit", "--title", "feat: 测试")
        self.assertEqual(code, 2)
        self.assertIn("--release", err)
        self.assertFalse(any(command[:2] == ["git", "push"] for command in self.runner.commands()))

    def test_none_strategy_submit_requires_explicit_target(self):
        self.strategy.return_value = "none"
        code, _, err = self.invoke("workflow", "submit", "--title", "feat: 测试")
        self.assertEqual(code, 2)
        self.assertIn("--target-branch", err)

        code, _, err = self.invoke("workflow", "submit", "--title", "feat: 测试",
                                   "--target-branch", "trunk")
        self.assertEqual(code, 0, err)
        self.assertIn("trunk", self.runner.commands()[-1])

    def test_release_uses_version_branch_and_strategy_target(self):
        cases = (("git-flow", "main"), ("assembly-flow", "master"))
        for strategy, target in cases:
            with self.subTest(strategy=strategy):
                self.runner.calls.clear()
                self.strategy.return_value = strategy
                self.branch.return_value = "release/1.2.3.4"
                code, _, err = self.invoke("workflow", "release", "--version", "1.2.3.4")
                self.assertEqual(code, 0, err)
                commands = self.runner.commands()
                self.assertIn(["git", "push", "-u", "origin", "release/1.2.3.4"], commands)
                create = commands[-1]
                self.assertIn("release/1.2.3.4", create)
                self.assertIn(target, create)
                self.assertIn("Release 1.2.3.4", create)

    def test_release_rejects_wrong_branch_version_and_github_flow(self):
        self.strategy.return_value = "assembly-flow"
        self.branch.return_value = "feature/demo"
        code, _, err = self.invoke("workflow", "release", "--version", "1.2.3.4")
        self.assertEqual(code, 2)
        self.assertIn("release/1.2.3.4", err)
        self.assertFalse(any(command[:2] == ["git", "push"] for command in self.runner.commands()))

        code, _, err = self.invoke("workflow", "release", "--version", "1.2.3")
        self.assertEqual(code, 2)
        self.assertIn("四段纯数字", err)

        self.strategy.return_value = "github-flow"
        self.branch.return_value = "master"
        code, _, err = self.invoke("workflow", "release", "--version", "1.2.3.4")
        self.assertEqual(code, 2)
        self.assertIn("github-flow", err)


class TestWindowsLauncher(unittest.TestCase):
    """Windows 全局启动器应从任意目录透传参数和退出码。"""

    @unittest.skipUnless(os.name == "nt", "Windows 启动器仅在 Windows 上验证")
    def test_launcher_forwards_arguments_and_exit_code_from_any_directory(self):
        source = SKILL_ROOT / "scripts" / "gitops.cmd"
        self.assertTrue(source.is_file(), f"缺少 Windows 启动器：{source}")

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bin_dir = root / ".agents" / "bin"
            bin_dir.mkdir(parents=True)
            script_dir = root / ".agents" / "skills" / "gitlab-ops" / "scripts"
            shutil.copytree(SKILL_ROOT / "scripts", script_dir)
            launcher = bin_dir / "gitops.cmd"
            shutil.copy2(source, launcher)
            elsewhere = root / "elsewhere"
            elsewhere.mkdir()

            result = subprocess.run(
                [str(launcher), "help", "workflow", "commit"],
                cwd=elsewhere, capture_output=True, encoding="utf-8",
                errors="replace", timeout=15, shell=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("--message", result.stdout)
            self.assertIn("--staged", result.stdout)

            invalid = subprocess.run(
                [str(launcher), "unknown"],
                cwd=elsewhere, capture_output=True, encoding="utf-8",
                errors="replace", timeout=15, shell=False,
            )
            self.assertEqual(invalid.returncode, 2)
            self.assertIn("gitops help", invalid.stderr)


class TestSlashAdapter(unittest.TestCase):
    """Qoder 命令应只做参数透传，不复制或绕过 CLI 安全逻辑。"""

    def test_gitops_command_delegates_to_focused_cli(self):
        command = SKILL_ROOT.parents[1] / ".qoder" / "commands" / "gitops.md"
        self.assertTrue(command.is_file(), f"缺少 Slash 命令适配器：{command}")
        text = command.read_text(encoding="utf-8")
        self.assertIn("description:", text)
        self.assertIn("/gitops", text)
        self.assertIn("skills/gitlab-ops/scripts/gitops.py", text)
        self.assertIn("workflow、ci、mr、api、tool、help", text)
        self.assertIn("不要自行添加 `--yes`", text)
        self.assertIn("不要把 token", text)


class TestApiActions(ActionCase):
    """api 子命令应复用共享客户端，token 只经构造函数传递。"""

    def setUp(self):
        super().setUp()
        self.client = mock.Mock()
        self.client.get.return_value = (200, {"ok": True})
        self.client.get_all.return_value = [{"id": 1}, {"id": 2}]
        self.client.post.return_value = (201, {"iid": 7})
        self.client.put.return_value = (200, {"ok": True})
        self.client.delete.return_value = (204, "")
        patcher = mock.patch.object(gitops, "GitLabClient", return_value=self.client)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_get_substitutes_project_and_keeps_token_out_of_output(self):
        code, out, err = self.invoke("api", "get", "--path", "projects/:id/merge_requests",
                                     "--project", "team/demo")
        self.assertEqual(code, 0, err)
        self.client.get.assert_called_once_with("/projects/team%2Fdemo/merge_requests")
        self.assertIn('"ok": true', out)
        self.assertNotIn("secret-token", out + err)

    def test_get_paginate_collects_all_pages(self):
        code, out, err = self.invoke("api", "get", "--path", "/projects/:id/branches",
                                     "--paginate", "--project", "team/demo")
        self.assertEqual(code, 0, err)
        self.client.get_all.assert_called_once_with("/projects/team%2Fdemo/branches")
        self.assertIn('"id": 2', out)

    def test_post_reads_json_body_from_file(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                         encoding="utf-8") as handle:
            handle.write('{"name": "develop"}')
            body = handle.name
        self.addCleanup(os.unlink, body)
        code, _, err = self.invoke("api", "post", "--path", "projects/:id/protected_branches",
                                   "--input", body, "--project", "team/demo")
        self.assertEqual(code, 0, err)
        self.client.post.assert_called_once_with("/projects/team%2Fdemo/protected_branches",
                                                 {"name": "develop"})

    def test_http_error_maps_to_exit_one(self):
        self.client.get.return_value = (403, {"message": "403 Forbidden"})
        code, out, err = self.invoke("api", "get", "--path", "projects/:id/x",
                                     "--project", "team/demo")
        self.assertEqual(code, 1)
        self.assertIn("403 Forbidden", out)
        self.assertIn("HTTP 403", err)

    def test_unreadable_input_is_a_usage_error(self):
        code, _, err = self.invoke("api", "post", "--path", "projects/:id/x",
                                   "--input", "no-such-body.json", "--project", "team/demo")
        self.assertEqual(code, 2)
        self.assertIn("gitops help api post", err)
        self.client.post.assert_not_called()


class TestToolDelegation(unittest.TestCase):
    """tool 子命令应原样透传参数并保留脚本退出码。"""

    def test_passthrough_keeps_arguments_and_exit_code(self):
        with mock.patch.object(gitops.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0)
            code = gitops.handle_tool(["release-notes", "--from", "v1", "--to", "v2"])
        self.assertEqual(code, 0)
        command = run.call_args[0][0]
        self.assertTrue(command[2].endswith("release_notes.py"))
        self.assertEqual(command[3:], ["--from", "v1", "--to", "v2"])
        self.assertFalse(run.call_args[1]["shell"])

    def test_separator_and_exit_code_are_preserved(self):
        with mock.patch.object(gitops.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 3)
            self.assertEqual(gitops.handle_tool(["branch-strategy", "--", "list"]), 3)
        self.assertEqual(run.call_args[0][0][-1], "list")

    def test_unknown_tool_raises_usage_error(self):
        with self.assertRaises(gitops.UsageError):
            gitops.handle_tool(["no-such-script"])

    def test_empty_or_help_lists_available_tools(self):
        for args in ([], ["--help"], ["-h"]):
            with self.subTest(args=args):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(gitops.handle_tool(args), 0)
                self.assertIn("branch-strategy", out.getvalue())


if __name__ == "__main__":
    unittest.main()
