#!/usr/bin/env python3
"""gitops：GitLab 开发工作流、REST 调用与长尾脚本的统一命令行入口。"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any
from urllib.parse import quote

import branch_strategy
import env_check
from config import configure_utf8_stdio, get_gitlab_config
from gitlab_client import GitLabClient

configure_utf8_stdio()

SKILL_ROOT = Path(__file__).resolve().parents[1]
PROGRAM = "gitops"


@dataclass(frozen=True)
class OptionSpec:
    """一个命令参数及其 argparse 配置。"""

    flags: tuple[str, ...]
    help: str
    kwargs: dict[str, Any] = field(default_factory=dict)
    group: str | None = None

    def as_json(self) -> dict[str, Any]:
        data: dict[str, Any] = {"flags": list(self.flags), "help": self.help}
        for key in ("dest", "required", "default", "choices", "action"):
            if key in self.kwargs:
                data[key] = self.kwargs[key]
        return data


@dataclass(frozen=True)
class ActionSpec:
    """一个可执行动作的帮助与参数定义。"""

    name: str
    description: str
    options: tuple[OptionSpec, ...] = ()
    examples: tuple[str, ...] = ()



@dataclass(frozen=True)
class DomainSpec:
    """一个一级命令域。"""

    name: str
    description: str
    actions: tuple[ActionSpec, ...] = ()


def opt(*flags: str, help: str, group: str | None = None, **kwargs: Any) -> OptionSpec:
    return OptionSpec(tuple(flags), help, kwargs, group)


REPO = opt("--repo", help="目标 git 仓库目录，默认当前目录", metavar="DIR")
PROJECT = opt("--project", help="GitLab 项目路径，默认从 origin 推导", metavar="GROUP/PROJECT")
TITLE = opt("--title", help="MR 标题", required=True)
DESCRIPTION = opt("--description", help="MR 描述", default="")
RELEASE = opt("--release", help="assembly-flow 的目标版本 X.Y.Z.W", metavar="X.Y.Z.W")
DRAFT = opt("--draft", help="创建 Draft MR", action="store_true")
OUTPUT = opt("--output", help="输出格式", choices=("text", "json"), default="text")
API_PATH = opt("--path", help="API 路径；:id 自动替换为当前项目（URL 编码）", required=True)
API_INPUT = opt("--input", help="请求体 JSON 文件；- 表示从 stdin 读取", metavar="FILE")

DOMAINS: tuple[DomainSpec, ...] = (
    DomainSpec(
        "workflow",
        "按仓库登记的分支策略完成开发、提交、MR 和发布",
        (
            ActionSpec(
                "start",
                "解析分支策略，从策略规定的最新基线创建开发分支",
                (opt("--name", help="完整分支名，如 feature/VR123-1--demo", required=True),
                 opt("--base", help="仅 none 策略使用的显式基线分支"), REPO),
                (f"{PROGRAM} workflow start --name feature/VR123-1--demo",),
            ),
            ActionSpec(
                "commit",
                "显式暂存并提交；--file 与 --staged 二选一，不会 push",
                (
                    opt("-m", "--message", help="提交信息", required=True),
                    opt("-f", "--file", help="要暂存的文件，可重复传入", action="append",
                        group="commit_source"),
                    opt("--staged", help="仅提交当前已暂存内容", action="store_true",
                        group="commit_source"),
                    opt("--yes", help="确认在策略主干分支直接提交（通常应避免）",
                        action="store_true"),
                    REPO,
                ),
                (
                    f"{PROGRAM} workflow commit -m 'feat(core): 增加配置校验' --file src/a.py",
                    f"{PROGRAM} workflow commit -m 'fix: 修复空指针' --staged",
                ),
            ),
            ActionSpec(
                "submit",
                "push 当前分支并创建策略目标分支的 MR",
                (TITLE, DESCRIPTION, RELEASE,
                 opt("--target-branch", help="仅 none 策略使用的显式 MR 目标分支"),
                 DRAFT, REPO),
                (
                    f"{PROGRAM} workflow submit --title 'feat: 增加配置校验'",
                    f"{PROGRAM} workflow submit --title 'feat: 发布能力' --release 1.2.3.4",
                ),
            ),
            ActionSpec(
                "release",
                "按分支策略创建版本发布 MR；版本必须为四段纯数字",
                (
                    opt("--version", help="发布版本 X.Y.Z.W", required=True),
                    opt("--title", help="发布 MR 标题，默认 Release <版本>"),
                    DESCRIPTION,
                    DRAFT,
                    REPO,
                ),
                (f"{PROGRAM} workflow release --version 1.2.3.4",),
            ),
        ),
    ),
    DomainSpec(
        "ci",
        "查看流水线与日志，或重试明确指定的 Job",
        (
            ActionSpec(
                "status",
                "查看当前分支或指定流水线状态",
                (opt("--pipeline-id", help="流水线 ID；不传则查看当前分支", type=int),
                 opt("--branch", help="当前分支状态查询的分支名"), OUTPUT, REPO, PROJECT),
                (f"{PROGRAM} ci status --pipeline-id 12345",),
            ),
            ActionSpec(
                "list",
                "列出流水线，可按分支和状态过滤",
                (opt("--ref", help="按分支或 tag 过滤"),
                 opt("--scope", help="按运行状态过滤",
                     choices=("running", "pending", "finished", "success", "failed", "canceled")),
                 OUTPUT, REPO, PROJECT),
                (f"{PROGRAM} ci list --ref master --scope finished --output json",),
            ),
            ActionSpec(
                "jobs",
                "列出指定流水线的 Jobs（必须明确 pipeline-id）",
                (opt("--pipeline-id", help="流水线 ID", type=int, required=True), REPO, PROJECT),
                (f"{PROGRAM} ci jobs --pipeline-id 12345",),
            ),
            ActionSpec(
                "trace",
                "查看指定 Job 日志（必须明确 job-id）",
                (opt("--job-id", help="Job ID", type=int, required=True), REPO, PROJECT),
                (f"{PROGRAM} ci trace --job-id 67890",),
            ),
            ActionSpec(
                "retry",
                "重试指定 Job（必须明确 job-id）",
                (opt("--job-id", help="Job ID", type=int, required=True), REPO, PROJECT),
                (f"{PROGRAM} ci retry --job-id 67890",),
            ),
        ),
    ),
    DomainSpec(
        "mr",
        "查看、创建、评审、预检和合并 Merge Request",
        (
            ActionSpec(
                "list",
                "列出 MR，可按状态、作者和标签过滤",
                (opt("--state", help="MR 状态", choices=("opened", "merged", "closed", "all"),
                     default="opened"),
                 opt("--author", help="按作者过滤"), opt("--label", help="按标签过滤"),
                 OUTPUT, REPO, PROJECT),
                (f"{PROGRAM} mr list --state opened --output json",),
            ),
            ActionSpec(
                "view",
                "查看指定 MR；不传 ID 时查看当前分支 MR",
                (opt("--id", help="MR IID", type=int), opt("--comments", help="同时显示评论",
                     action="store_true"), REPO, PROJECT),
                (f"{PROGRAM} mr view --id 123 --comments",),
            ),
            ActionSpec(
                "diff",
                "查看指定 MR  diff；不传 ID 时查看当前分支 MR",
                (opt("--id", help="MR IID", type=int), REPO, PROJECT),
                (f"{PROGRAM} mr diff --id 123",),
            ),
            ActionSpec(
                "create",
                "按分支策略创建 MR，不进入交互式编辑器",
                (TITLE, DESCRIPTION,
                 opt("--source-branch", help="源分支，默认当前分支"), RELEASE,
                 opt("--target-branch", help="仅 none 策略使用的显式 MR 目标分支"), DRAFT,
                 opt("--assignee", help="指派人"), opt("--reviewer", help="评审人"),
                 opt("--label", help="标签，多个用逗号分隔"), REPO, PROJECT),
                (f"{PROGRAM} mr create --title 'feat: 增加配置校验' --source-branch feature/demo",),
            ),
            ActionSpec(
                "note",
                "给指定 MR 添加评论",
                (opt("--id", help="MR IID", type=int, required=True),
                 opt("-m", "--message", help="评论内容", required=True), REPO, PROJECT),
                (f"{PROGRAM} mr note --id 123 --message '已修复，请复查'",),
            ),
            ActionSpec(
                "preflight",
                "只读检查 MR 状态、冲突和最新流水线",
                (opt("--id", help="MR IID", type=int, required=True), REPO, PROJECT),
                (f"{PROGRAM} mr preflight --id 123",),
            ),
            ActionSpec(
                "merge",
                "先预检再合并；--dry-run 与 --yes 二选一，实际合并必须显式确认",
                (opt("--id", help="MR IID", type=int, required=True),
                 opt("--method", help="合并方式", choices=("merge", "squash", "rebase"),
                     default="merge"),
                 opt("--dry-run", help="仅预检并展示将执行的合并，不修改 GitLab",
                     action="store_true", group="merge_confirm"),
                 opt("--yes", help="确认预检通过后实际合并", action="store_true",
                     group="merge_confirm"),
                 opt("--remove-source-branch", help="合并后删除源分支", action="store_true"),
                 REPO, PROJECT),
                (f"{PROGRAM} mr merge --id 123 --dry-run",
                 f"{PROGRAM} mr merge --id 123 --yes --remove-source-branch"),
            ),
        ),
    ),
    DomainSpec(
        "api",
        "统一 REST 出口：token 只从环境或 config/.env 读取，不进入命令行与日志",
        (
            ActionSpec(
                "get",
                "GET 请求；--paginate 自动翻页并汇总所有结果",
                (API_PATH, opt("--paginate", help="自动翻页（仅 get）", action="store_true"),
                 REPO, PROJECT),
                (f"{PROGRAM} api get --path 'projects/:id/merge_requests?state=opened'",
                 f"{PROGRAM} api get --path projects/:id/repository/branches --paginate"),
            ),
            ActionSpec(
                "post",
                "POST 请求；请求体用 --input 传 JSON 文件，避免 shell 引号问题",
                (API_PATH, API_INPUT, REPO, PROJECT),
                (f"{PROGRAM} api post --path projects/:id/issues --input issue.json",),
            ),
            ActionSpec(
                "put",
                "PUT 请求；请求体用 --input 传 JSON 文件",
                (API_PATH, API_INPUT, REPO, PROJECT),
                (f"{PROGRAM} api put --path projects/:id/protected_branches/master --input rule.json",),
            ),
            ActionSpec(
                "delete",
                "DELETE 请求；:id 自动替换为当前项目",
                (API_PATH, REPO, PROJECT),
                (f"{PROGRAM} api delete --path projects/:id/protected_branches/release%2F*",),
            ),
        ),
    ),
    DomainSpec(
        "tool",
        "长尾脚本统一入口：参数原样透传，只需记住一个命令前缀",
        (
            ActionSpec("branch-cleanup", "清理已合并分支；先 --dry-run，--remote 才删除远端",
                       (),
                       (f"{PROGRAM} tool branch-cleanup --dry-run --target main",)),
            ActionSpec("branch-strategy", "分支策略登记表：get / set / remove / list",
                       (),
                       (f"{PROGRAM} tool branch-strategy list",)),
            ActionSpec("ci-retry-failed", "重试最近失败流水线中的失败 Job",
                       (),
                       (f"{PROGRAM} tool ci-retry-failed --ref master --dry-run",)),
            ActionSpec("config", "凭据与环境配置：setup / check / status",
                       (),
                       (f"{PROGRAM} tool config status",)),
            ActionSpec("env-check", "检查 python / git / glab / PyYAML 是否就绪",
                       (),
                       (f"{PROGRAM} tool env-check --json",)),
            ActionSpec("issue-triage", "批量列出待处理 Issue，按需打标签或指派",
                       (),
                       (f"{PROGRAM} tool issue-triage --no-label --assign alice",)),
            ActionSpec("mr-batch-merge", "按标签或作者批量合并 MR；先 --dry-run",
                       (),
                       (f"{PROGRAM} tool mr-batch-merge --label ready --dry-run",)),
            ActionSpec("release-notes", "按已合并 MR 生成发布说明",
                       (),
                       (f"{PROGRAM} tool release-notes --from v1.0.0 --to v2.0.0",)),
            ActionSpec("repo-audit", "仓库配置巡检（保护分支、MR 设置等）",
                       (),
                       (f"{PROGRAM} tool repo-audit --output json",)),
        ),
    ),
)

DOMAIN_MAP = {domain.name: domain for domain in DOMAINS}


class UsageError(Exception):
    """参数错误，附带最精确的帮助入口。"""

    def __init__(self, message: str, help_path: str):
        super().__init__(message)
        self.help_path = help_path


class HelpParser(argparse.ArgumentParser):
    """把 argparse 错误转换为带 gitops 帮助入口的异常。"""

    def __init__(self, *args: Any, help_path: str = PROGRAM + " help", **kwargs: Any):
        self.help_path = help_path
        super().__init__(*args, **kwargs)

    def error(self, message: str) -> None:
        raise UsageError(message, self.help_path)


def build_parser() -> tuple[HelpParser, dict[tuple[str, str], HelpParser],
                            dict[str, HelpParser]]:
    """从 COMMANDS 元数据构建 argparse 与帮助索引。"""
    root = HelpParser(
        prog=PROGRAM,
        description="面向 AI Coding Agent 的聚焦 GitLab 开发命令行",
        epilog=f"使用 {PROGRAM} help <domain> [action] 查看参数说明；"
               f"{PROGRAM} help examples 查看示例。",
    )
    domains = root.add_subparsers(dest="domain", metavar="DOMAIN", parser_class=HelpParser)
    action_parsers: dict[tuple[str, str], HelpParser] = {}
    domain_parsers: dict[str, HelpParser] = {}

    for domain_spec in DOMAINS:
        domain_parser = domains.add_parser(
            domain_spec.name,
            description=domain_spec.description,
            help=domain_spec.description,
            help_path=f"{PROGRAM} help {domain_spec.name}",
        )
        domain_parsers[domain_spec.name] = domain_parser
        actions = domain_parser.add_subparsers(dest="action", metavar="ACTION",
                                               parser_class=HelpParser)
        for action_spec in domain_spec.actions:
            command = f"{PROGRAM} {domain_spec.name} {action_spec.name}"
            parser = actions.add_parser(
                action_spec.name,
                prog=command,
                description=action_spec.description,
                help=action_spec.description,
                help_path=f"{PROGRAM} help {domain_spec.name} {action_spec.name}",
                epilog="示例：\n" + "\n".join(f"  {item}" for item in action_spec.examples),
                formatter_class=argparse.RawDescriptionHelpFormatter,
            )
            groups: dict[str, Any] = {}
            for option in action_spec.options:
                target = parser
                if option.group:
                    if option.group not in groups:
                        groups[option.group] = parser.add_mutually_exclusive_group(required=True)
                    target = groups[option.group]
                target.add_argument(*option.flags, help=option.help, **option.kwargs)
            parser.set_defaults(_action_spec=action_spec)
            action_parsers[(domain_spec.name, action_spec.name)] = parser

    domains.add_parser("help", help="查看总览、命令参数说明或示例",
                       description="查看总览、命令参数说明或示例")
    return root, action_parsers, domain_parsers


PARSER, ACTION_PARSERS, DOMAIN_PARSERS = build_parser()


def action_json(domain: str, action: ActionSpec) -> dict[str, Any]:
    return {
        "domain": domain,
        "action": action.name,
        "command": f"{PROGRAM} {domain} {action.name}",
        "description": action.description,
        "options": [option.as_json() for option in action.options],
        "examples": list(action.examples),
    }


def overview_json() -> dict[str, Any]:
    return {
        "program": PROGRAM,
        "description": PARSER.description,
        "domains": {
            "workflow": "开发、提交、MR 与发布工作流",
            "ci": "流水线与 Job 操作",
            "mr": "Merge Request 操作",
            "api": "统一 REST 出口（token 不进命令行）",
            "tool": "长尾脚本统一入口",
            "help": "命令行使用指引",
        },
    }


def print_examples() -> None:
    print("常用示例：")
    for domain in DOMAINS:
        print(f"\n{domain.name}：")
        for action in domain.actions:
            for example in action.examples:
                print(f"  {example}")


def handle_help(args: list[str]) -> int:
    """处理 help [domain [action]|examples] [--json]。"""
    json_output = "--json" in args
    topics = [item for item in args if item != "--json"]
    if any(item.startswith("-") for item in topics) or len(topics) > 2:
        raise UsageError("help 仅接受 [domain [action]|examples] [--json]", f"{PROGRAM} help")
    if topics and topics[0] == "examples":
        if len(topics) != 1 or json_output:
            raise UsageError("examples 不支持子主题或 --json", f"{PROGRAM} help examples")
        print_examples()
        return 0
    if not topics:
        if json_output:
            print(json.dumps(overview_json(), ensure_ascii=False, indent=2))
        else:
            PARSER.print_help()
        return 0
    domain = DOMAIN_MAP.get(topics[0])
    if domain is None:
        raise UsageError(f"未知帮助主题 '{topics[0]}'", f"{PROGRAM} help")
    if len(topics) == 1:
        if json_output:
            print(json.dumps({
                "domain": domain.name,
                "description": domain.description,
                "actions": [action_json(domain.name, action) for action in domain.actions],
            }, ensure_ascii=False, indent=2))
        else:
            DOMAIN_PARSERS[domain.name].print_help()
        return 0
    action = next((item for item in domain.actions if item.name == topics[1]), None)
    if action is None:
        raise UsageError(f"未知命令 '{topics[0]} {topics[1]}'", f"{PROGRAM} help {domain.name}")
    if json_output:
        print(json.dumps(action_json(domain.name, action), ensure_ascii=False, indent=2))
    else:
        ACTION_PARSERS[(domain.name, action.name)].print_help()
    return 0


class StrategyUnset(RuntimeError):
    """仓库未登记分支策略，必须保持退出码 3。"""


def repo_path(args: argparse.Namespace) -> Path:
    return Path(args.repo).expanduser().resolve() if args.repo else Path.cwd()


def run_command(command: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    """以无 shell、UTF-8、短超时执行外部命令，凭据只从进程环境继承。"""
    try:
        return subprocess.run(
            command,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
            shell=False,
            env=os.environ.copy(),
        )
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError) as exc:
        return subprocess.CompletedProcess(command, -1, "", str(exc))


def run_checked(command: list[str], repo: Path, emit: bool = True) -> subprocess.CompletedProcess:
    result = run_command(command, cwd=repo)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "未知错误").strip()
        raise RuntimeError(f"外部命令失败（退出码 {result.returncode}）：{detail}")
    if emit:
        if result.stdout:
            print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
        if result.stderr:
            print(result.stderr, end="" if result.stderr.endswith("\n") else "\n", file=sys.stderr)
    return result


def check_environment() -> None:
    """写操作前复用 gitlab-ops 环境检查，不自动安装依赖。"""
    checks = (env_check.check_python(), env_check.check_git(),
              env_check.check_glab(), env_check.check_pyyaml())
    missing = [item["name"] for item in checks if not item["ok"]]
    if missing:
        raise RuntimeError(
            f"环境检查未通过：{', '.join(missing)}；请先运行 "
            f"python {SKILL_ROOT / 'scripts' / 'env_check.py'} 查看安装指引"
        )


def resolve_strategy(repo: Path, project: str | None = None) -> str:
    """复用策略注册表；UNSET 时不猜测，保留退出码 3。"""
    project_name = project or branch_strategy.current_project(repo)
    data, _ = branch_strategy.load_config()
    strategy, _ = branch_strategy.resolve(data, project_name)
    if not strategy:
        raise StrategyUnset(
            f"项目 {project_name} 未登记分支策略；请先与用户确认，再运行 "
            f"python {SKILL_ROOT / 'scripts' / 'branch_strategy.py'} set <策略> "
            f"--project {project_name} --reason '<理由>'"
        )
    return strategy


def current_branch(repo: Path) -> str:
    result = run_checked(["git", "branch", "--show-current"], repo, emit=False)
    branch = result.stdout.strip()
    if not branch:
        raise RuntimeError("当前处于 detached HEAD，无法确定分支")
    return branch


def project_name(args: argparse.Namespace, repo: Path) -> str:
    return args.project or branch_strategy.current_project(repo)


def append_project(command: list[str], project: str) -> list[str]:
    return [*command, "-R", project]


def validate_version(version: str, help_path: str) -> str:
    if not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", version or ""):
        raise UsageError(f"版本 '{version}' 非法，必须为四段纯数字 X.Y.Z.W", help_path)
    return version


def mr_target(args: argparse.Namespace, strategy: str, help_path: str,
              source_branch: str | None = None) -> str:
    explicit_target = getattr(args, "target_branch", None)
    if strategy == "none":
        if not explicit_target:
            raise UsageError("项目策略为 none，必须显式传 --target-branch", help_path)
        return explicit_target
    if explicit_target:
        raise UsageError("已登记分支策略，MR 目标由策略决定，不能传 --target-branch", help_path)
    if strategy == "git-flow":
        return "main" if source_branch and source_branch.startswith("hotfix/") else "develop"
    if strategy == "github-flow":
        return "master"
    if strategy == "assembly-flow":
        if not args.release:
            raise UsageError("assembly-flow 创建 MR 必须传 --release X.Y.Z.W", help_path)
        return f"release/{validate_version(args.release, help_path)}"
    raise UsageError(f"未知分支策略 {strategy}", help_path)


def execute_ci(args: argparse.Namespace) -> int:
    repo = repo_path(args)
    if args.action == "retry":
        check_environment()
    get_gitlab_config()
    project = project_name(args, repo)

    if args.action == "status":
        if args.pipeline_id:
            command = ["glab", "ci", "get", "--pipeline-id", str(args.pipeline_id)]
            if args.output == "json":
                command += ["--output", "json"]
        else:
            if args.output == "json":
                raise UsageError("JSON 状态查询必须明确 --pipeline-id", "gitops help ci status")
            command = ["glab", "ci", "status"]
            if args.branch:
                command += ["--branch", args.branch]
        command = append_project(command, project)
    elif args.action == "list":
        command = ["glab", "ci", "list"]
        if args.ref:
            command += ["--ref", args.ref]
        if args.scope:
            flag = "--scope" if args.scope in {"running", "pending", "finished"} else "--status"
            command += [flag, args.scope]
        if args.output == "json":
            command += ["--output", "json"]
        command = append_project(command, project)
    elif args.action == "jobs":
        command = ["glab", "api",
                   f"projects/{quote(project, safe='')}/pipelines/{args.pipeline_id}/jobs"]
    elif args.action == "trace":
        command = append_project(["glab", "ci", "trace", str(args.job_id)], project)
    elif args.action == "retry":
        command = append_project(["glab", "ci", "retry", str(args.job_id)], project)
    else:  # pragma: no cover - argparse 已限定动作
        raise RuntimeError(f"未知 CI 动作 {args.action}")
    run_checked(command, repo)
    return 0


def mr_api_path(project: str, mr_id: int) -> str:
    return f"projects/{quote(project, safe='')}/merge_requests/{mr_id}"


def load_mr(repo: Path, project: str, mr_id: int) -> dict[str, Any]:
    result = run_checked(["glab", "api", mr_api_path(project, mr_id)], repo, emit=False)
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"GitLab 返回的 MR 数据不是有效 JSON：{exc}") from exc
    if not isinstance(payload, dict):
        raise RuntimeError("GitLab 返回的 MR 数据格式异常")
    return payload


def preflight_report(payload: dict[str, Any]) -> dict[str, Any]:
    pipeline = payload.get("head_pipeline")
    if not isinstance(pipeline, dict):
        pipeline = None
    reasons = []
    if payload.get("detailed_merge_status") != "mergeable":
        reasons.append(f"detailed_merge_status={payload.get('detailed_merge_status') or 'unknown'}")
    if payload.get("has_conflicts"):
        reasons.append("存在合并冲突")
    if payload.get("draft"):
        reasons.append("MR 仍为 Draft")
    if payload.get("blocking_discussions_resolved") is False:
        reasons.append("讨论尚未全部解决")
    if pipeline is None:
        reasons.append("最新流水线不存在，无法确认 CI 已通过")
    elif pipeline.get("status") != "success":
        reasons.append(f"最新流水线未通过：status={pipeline.get('status') or 'unknown'}")
    return {
        "iid": payload.get("iid"),
        "title": payload.get("title"),
        "source_branch": payload.get("source_branch"),
        "target_branch": payload.get("target_branch"),
        "detailed_merge_status": payload.get("detailed_merge_status"),
        "has_conflicts": bool(payload.get("has_conflicts")),
        "draft": bool(payload.get("draft")),
        "pipeline": pipeline,
        "mergeable": not reasons,
        "reasons": reasons,
    }


def check_squash_authors(repo: Path, project: str, mr_id: int) -> None:
    """按 GitLab MR 的实际提交检查作者，避免本地分支陈旧或缺失造成误判。"""
    path = f"{mr_api_path(project, mr_id)}/commits"
    result = run_checked(["glab", "api", path, "--paginate"], repo, emit=False)
    try:
        commits = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"GitLab 返回的 MR commits 不是有效 JSON：{exc}") from exc
    if not isinstance(commits, list) or not all(isinstance(item, dict) for item in commits):
        raise RuntimeError("GitLab 返回的 MR commits 数据格式异常")
    authors = {
        (commit.get("author_name"), commit.get("author_email"))
        for commit in commits
    }
    if len(authors) > 1:
        raise RuntimeError("源分支包含多位作者，禁止 --method squash；请改用 merge 或 rebase")


def execute_mr(args: argparse.Namespace) -> int:
    repo = repo_path(args)
    if args.action in {"create", "note", "merge"}:
        check_environment()
    get_gitlab_config()
    project = project_name(args, repo)

    if args.action == "list":
        command = ["glab", "mr", "list"]
        state_flag = {"merged": "--merged", "closed": "--closed", "all": "--all"}.get(args.state)
        if state_flag:
            command.append(state_flag)
        if args.author:
            command += ["--author", args.author]
        if args.label:
            command += ["--label", args.label]
        if args.output == "json":
            command += ["--output", "json"]
        command = append_project(command, project)
        run_checked(command, repo)
        return 0
    if args.action in {"view", "diff"}:
        command = ["glab", "mr", args.action]
        if args.id:
            command.append(str(args.id))
        if args.action == "view" and args.comments:
            command.append("--comments")
        run_checked(append_project(command, project), repo)
        return 0
    if args.action == "note":
        command = ["glab", "mr", "note", str(args.id), "--message", args.message]
        run_checked(append_project(command, project), repo)
        return 0
    if args.action == "create":
        strategy = resolve_strategy(repo, project)
        source = args.source_branch or current_branch(repo)
        target = mr_target(args, strategy, "gitops help mr create", source)
        extras = [(flag, getattr(args, flag)) for flag in ("assignee", "reviewer", "label")
                  if getattr(args, flag)]
        create_mr(repo, project, source, target, args.title, args.description, args.draft, extras)
        return 0
    if args.action == "preflight":
        report = preflight_report(load_mr(repo, project, args.id))
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["mergeable"] else 1
    if args.action == "merge":
        report = preflight_report(load_mr(repo, project, args.id))
        if not report["mergeable"]:
            raise RuntimeError(f"MR 预检未通过：{'; '.join(report['reasons'])}")
        if args.method == "squash":
            check_squash_authors(repo, project, args.id)
        command = ["glab", "mr", "merge", str(args.id)]
        if args.method in {"squash", "rebase"}:
            command.append(f"--{args.method}")
        if args.remove_source_branch:
            command.append("--remove-source-branch")
        command = append_project(command, project)
        command.append("--yes")
        if args.dry_run:
            print(json.dumps(report, ensure_ascii=False, indent=2))
            print("dry-run: 预检通过，未执行合并；将执行：" + " ".join(command))
            return 0
        run_checked(command, repo)
        return 0
    raise RuntimeError(f"未知 MR 动作 {args.action}")


def create_mr(repo: Path, project: str, source: str, target: str, title: str,
              description: str, draft: bool = False,
              extras: list[tuple[str, str]] | None = None) -> None:
    """以非交互方式创建 MR，源和目标都必须由调用方显式给出。"""
    command = [
        "glab", "mr", "create", "--title", title, "--description", description,
        "--source-branch", source, "--target-branch", target, "--no-editor",
    ]
    if draft:
        command.append("--draft")
    for flag, value in extras or []:
        command += [f"--{flag}", value]
    run_checked(append_project(command, project), repo)


def ensure_clean(repo: Path) -> None:
    result = run_checked(["git", "status", "--porcelain"], repo, emit=False)
    if result.stdout.strip():
        raise RuntimeError("工作区不干净；请先提交或 stash 后再执行该工作流")


def start_base(args: argparse.Namespace, strategy: str) -> str:
    if strategy == "none":
        if not args.base:
            raise UsageError("项目策略为 none，必须显式传 --base", "gitops help workflow start")
        return args.base
    if args.base:
        raise UsageError("已登记分支策略，创建基线由策略决定，不能传 --base",
                         "gitops help workflow start")
    name = args.name
    if strategy == "git-flow":
        if name.startswith("hotfix/"):
            return "main"
        if not name.startswith(("feature/", "fix/")):
            raise UsageError("git-flow 开发分支必须使用 feature/、fix/ 或 hotfix/ 前缀",
                             "gitops help workflow start")
        return "develop"
    if not name.startswith(("feature/", "fix/")):
        raise UsageError(f"{strategy} 开发分支必须使用 feature/ 或 fix/ 前缀",
                         "gitops help workflow start")
    return "master"


def assert_no_skill_credentials(repo: Path, paths: list[str]) -> None:
    credential_path = (SKILL_ROOT / "config" / ".env").resolve()
    for item in paths:
        if (repo / item).resolve() == credential_path:
            raise UsageError("config/.env 含凭据，禁止通过 workflow commit 暂存",
                             "gitops help workflow commit")


def execute_workflow(args: argparse.Namespace) -> int:
    repo = repo_path(args)
    check_environment()
    strategy = resolve_strategy(repo)
    help_path = f"gitops help workflow {args.action}"

    if args.action == "start":
        base = start_base(args, strategy)
        ensure_clean(repo)
        run_checked(["git", "fetch", "origin", base], repo)
        run_checked(["git", "checkout", "-b", args.name, f"origin/{base}"], repo)
        return 0

    if args.action == "commit":
        run_checked(["git", "status", "--porcelain"], repo, emit=False)
        branch = current_branch(repo)
        trunks = {
            "git-flow": {"main", "master", "develop"},
            "assembly-flow": {"master", "main"},
            "github-flow": {"master", "main"},
            "none": set(),
        }[strategy]
        if branch in trunks and not args.yes:
            raise UsageError(f"当前位于策略主干 {branch}，直接提交必须显式传 --yes", help_path)
        paths = args.file or []
        for item in paths:
            normalized = item.replace("\\", "/")
            broad_path = (
                normalized.rstrip("/") in {"", ".", "-A", "--all"}
                or normalized.startswith(":")
                or any(char in normalized for char in "*?[")
                or normalized.endswith("/")
            )
            if broad_path or (repo / item).is_dir():
                raise UsageError("禁止广义暂存；--file 必须传入显式文件路径", help_path)
            try:
                index_path = Path(os.path.abspath(str(repo / item))).relative_to(repo).as_posix()
            except ValueError as exc:
                raise UsageError("--file 必须传入仓库内的显式文件路径", help_path) from exc
            tracked = run_checked(["git", "ls-files", "-z", "--", item], repo, emit=False)
            entries = [entry for entry in tracked.stdout.split("\0") if entry]
            if any(entry != index_path for entry in entries):
                raise UsageError("禁止目录或多文件暂存；--file 必须传入显式文件路径", help_path)
        assert_no_skill_credentials(repo, paths)
        if paths:
            run_checked(["git", "add", "--", *paths], repo)
        staged = run_checked(["git", "diff", "--cached", "--name-only"], repo, emit=False)
        assert_no_skill_credentials(repo, staged.stdout.splitlines())
        run_checked(["git", "commit", "-m", args.message], repo)
        return 0

    if args.action == "submit":
        get_gitlab_config()
        project = branch_strategy.current_project(repo)
        source = current_branch(repo)
        target = mr_target(args, strategy, help_path, source)
        ensure_clean(repo)
        if source == target:
            raise UsageError(f"源分支与目标分支不能相同：{source}", help_path)
        run_checked(["git", "push", "-u", "origin", source], repo)
        create_mr(repo, project, source, target, args.title, args.description, args.draft)
        return 0

    if args.action == "release":
        get_gitlab_config()
        version = validate_version(args.version, help_path)
        if strategy not in {"git-flow", "assembly-flow"}:
            raise UsageError(f"{strategy} 不使用独立 release 分支，不能创建发布 MR", help_path)
        source = f"release/{version}"
        target = "main" if strategy == "git-flow" else "master"
        ensure_clean(repo)
        branch = current_branch(repo)
        if branch != source:
            raise UsageError(f"发布前必须切换到 {source}，当前为 {branch}", help_path)
        project = branch_strategy.current_project(repo)
        run_checked(["git", "push", "-u", "origin", source], repo)
        create_mr(repo, project, source, target, args.title or f"Release {version}",
                  args.description, args.draft)
        return 0

    raise RuntimeError(f"未知 workflow 动作 {args.action}")


TOOL_SCRIPTS = {
    "branch-cleanup": "branch_cleanup.py",
    "branch-strategy": "branch_strategy.py",
    "ci-retry-failed": "ci_retry_failed.py",
    "config": "config.py",
    "env-check": "env_check.py",
    "issue-triage": "issue_triage.py",
    "mr-batch-merge": "mr_batch_merge.py",
    "release-notes": "release_notes.py",
    "repo-audit": "repo_audit.py",
}


def load_json_body(path: str | None, help_path: str) -> dict[str, Any] | None:
    """读取 --input 指定的 JSON 对象；- 表示从 stdin 读取。"""
    if not path:
        return None
    try:
        text = sys.stdin.read() if path == "-" else Path(path).expanduser().read_text(
            encoding="utf-8")
        data = json.loads(text)
    except (OSError, json.JSONDecodeError) as exc:
        raise UsageError(f"--input 读取失败：{exc}", help_path) from exc
    if not isinstance(data, dict):
        raise UsageError("--input 必须是 JSON 对象", help_path)
    return data


def execute_api(args: argparse.Namespace) -> int:
    """统一 REST 出口；token 由客户端内部携带，不出现在命令行与日志。"""
    help_path = f"{PROGRAM} help api {args.action}"
    repo = repo_path(args)
    url, token = get_gitlab_config()
    project = project_name(args, repo)
    path = (args.path or "").strip()
    if not path:
        raise UsageError("--path 不能为空", help_path)
    path = path.replace(":id", quote(project, safe=""))
    if not path.startswith("/"):
        path = "/" + path
    client = GitLabClient(url, token, project)

    if args.action == "get":
        if args.paginate:
            print(json.dumps(client.get_all(path), ensure_ascii=False, indent=2))
            return 0
        status, payload = client.get(path)
    elif args.action == "post":
        status, payload = client.post(path, load_json_body(args.input, help_path) or {})
    elif args.action == "put":
        status, payload = client.put(path, load_json_body(args.input, help_path) or {})
    elif args.action == "delete":
        status, payload = client.delete(path)
    else:  # pragma: no cover - argparse 已限定动作
        raise RuntimeError(f"未知 API 动作 {args.action}")

    print(payload if isinstance(payload, str)
          else json.dumps(payload, ensure_ascii=False, indent=2))
    if status == 0 or status >= 400:
        print(f"ERROR: HTTP {status}", file=sys.stderr)
        return 1
    return 0


def handle_tool(args: list[str]) -> int:
    """gitops tool <script> [args...]：参数原样透传，退出码与脚本保持一致。"""
    if not args or args[0] in {"-h", "--help"}:
        DOMAIN_PARSERS["tool"].print_help()
        return 0
    action, passthrough = args[0], list(args[1:])
    if action not in TOOL_SCRIPTS:
        raise UsageError(
            f"未知工具 '{action}'；可选：{', '.join(TOOL_SCRIPTS)}", f"{PROGRAM} tool")
    if passthrough and passthrough[0] == "--":
        passthrough = passthrough[1:]
    command = [sys.executable, "-B", str(SKILL_ROOT / "scripts" / TOOL_SCRIPTS[action]),
               *passthrough]
    try:
        return subprocess.run(command, env=os.environ.copy(), shell=False).returncode
    except OSError as exc:
        raise RuntimeError(f"无法执行 {TOOL_SCRIPTS[action]}：{exc}") from exc


def execute_action(args: argparse.Namespace) -> int:
    """按一级命令分派执行。"""
    if args.domain == "ci":
        return execute_ci(args)
    if args.domain == "mr":
        return execute_mr(args)
    if args.domain == "workflow":
        return execute_workflow(args)
    if args.domain == "api":
        return execute_api(args)
    raise RuntimeError(f"未知命令域 {args.domain}")


def main(argv: list[str] | None = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)
    try:
        if not args_list:
            PARSER.print_help()
            return 0
        if args_list[0] == "help":
            return handle_help(args_list[1:])
        if args_list[0] == "tool":
            return handle_tool(args_list[1:])
        if args_list[0] in DOMAIN_MAP and len(args_list) == 1:
            DOMAIN_PARSERS[args_list[0]].print_help()
            return 0
        args = PARSER.parse_args(args_list)
        if args.domain == "help":
            PARSER.print_help()
            return 0
        if not getattr(args, "action", None):
            DOMAIN_PARSERS[args.domain].print_help()
            return 0
        return execute_action(args)
    except UsageError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print(f"使用指引：{exc.help_path}", file=sys.stderr)
        return 2
    except StrategyUnset as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 3
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
