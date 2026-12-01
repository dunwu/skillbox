from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[3]
INSTALL_DIR = REPO_ROOT / "scripts" / "download" / "gitlab-ops"
INSTALL_PS1 = INSTALL_DIR / "install.ps1"
INSTALL_SH = INSTALL_DIR / "install.sh"


def run(command: list[str], **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(
        command,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        **kwargs,
    )


class InstallerCase(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.source_repo = self.root / "source"
        self.install_root = self.root / "agents"
        self._create_source_repo()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _create_source_repo(self) -> None:
        scripts = self.source_repo / "skills" / "gitlab-ops" / "scripts"
        scripts.mkdir(parents=True)
        (scripts.parent / "SKILL.md").write_text(
            "---\nname: gitlab-ops\n---\nfixture\n", encoding="utf-8"
        )
        (scripts / "gitops.py").write_text(
            "import sys\n"
            "if len(sys.argv) > 1 and sys.argv[1] == 'help':\n"
            "    print('fixture-help')\n"
            "    raise SystemExit(0)\n"
            "raise SystemExit(2)\n",
            encoding="utf-8",
        )
        config_templates = scripts.parent / "config" / "templates"
        config_templates.mkdir(parents=True)
        (config_templates.parent / "settings.yaml").write_text("source-settings", encoding="utf-8")
        (config_templates / "default.yaml").write_text("template", encoding="utf-8")
        run(["git", "init", "-b", "master", str(self.source_repo)]).check_returncode()
        run(["git", "-C", str(self.source_repo), "config", "user.name", "Installer Test"]).check_returncode()
        run(["git", "-C", str(self.source_repo), "config", "user.email", "installer@example.invalid"]).check_returncode()
        run(["git", "-C", str(self.source_repo), "add", "--", "skills/gitlab-ops"]).check_returncode()
        run(["git", "-C", str(self.source_repo), "commit", "-m", "fixture skill"]).check_returncode()

    def _run_powershell(self, python_command: str | None = None, isolated_path: bool = False) -> subprocess.CompletedProcess:
        command = [
            shutil.which("powershell") or "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(INSTALL_PS1),
            "-RepoUrl",
            self.source_repo.as_uri(),
            "-InstallRoot",
            str(self.install_root),
            "-SkipPath",
        ]
        if python_command:
            command.extend(["-PythonCommand", python_command])
        env = os.environ.copy()
        temp_dir = self.root / "tmp"
        temp_dir.mkdir(exist_ok=True)
        env["TEMP"] = str(temp_dir)
        env["TMP"] = str(temp_dir)
        if isolated_path:
            git_dir = str(Path(shutil.which("git")).parent)
            env["PATH"] = os.pathsep.join([git_dir, r"C:\Windows\System32"])
        return run(command, env=env)

    @unittest.skipUnless(os.name == "nt", "Windows installer integration")
    def test_powershell_installs_cli_and_preserves_configuration(self) -> None:
        self.assertTrue(INSTALL_PS1.exists(), "install.ps1 is missing")
        config = self.install_root / "skills" / "gitlab-ops" / "config"
        config.mkdir(parents=True)
        (config / ".env").write_text("keep-env", encoding="utf-8")
        (config / "settings.yaml").write_text("keep-settings", encoding="utf-8")
        original_path = os.environ.get("Path")

        first_result = self._run_powershell()
        result = self._run_powershell()

        self.assertEqual(first_result.returncode, 0, first_result.stdout + first_result.stderr)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        skill_root = self.install_root / "skills" / "gitlab-ops"
        self.assertTrue((skill_root / "SKILL.md").is_file())
        self.assertEqual((config / ".env").read_text(encoding="utf-8"), "keep-env")
        self.assertEqual((config / "settings.yaml").read_text(encoding="utf-8"), "keep-settings")
        self.assertTrue((config / "templates" / "default.yaml").is_file())
        self.assertFalse((config / "templates" / "templates").exists())
        launcher = self.install_root / "bin" / "gitops.cmd"
        self.assertTrue(launcher.is_file())
        help_result = run([str(launcher), "help"], cwd=self.root)
        self.assertEqual(help_result.returncode, 0, help_result.stdout + help_result.stderr)
        self.assertIn("fixture-help", help_result.stdout)
        self.assertEqual(os.environ.get("Path"), original_path)
        self.assertIn("fixture-help", result.stdout)
        self.assertEqual(list((self.root / "tmp").glob("gitops-install-*")), [])

    @unittest.skipUnless(os.name == "nt", "Windows installer integration")
    def test_powershell_launcher_uses_verified_python_command(self) -> None:
        self.assertTrue(INSTALL_PS1.exists(), "install.ps1 is missing")

        result = self._run_powershell(sys.executable, isolated_path=True)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("fixture-help", result.stdout)

    @unittest.skipUnless(os.name == "nt", "Windows installer integration")
    def test_powershell_rejects_linked_skill_directory(self) -> None:
        self.assertTrue(INSTALL_PS1.exists(), "install.ps1 is missing")
        linked_target = self.root / "linked-target"
        linked_target.mkdir()
        skills = self.install_root / "skills"
        skills.mkdir(parents=True)
        skill_root = skills / "gitlab-ops"
        run(["powershell", "-NoProfile", "-Command",
             f"New-Item -ItemType Junction -Path '{skill_root}' -Target '{linked_target}'"]).check_returncode()

        result = self._run_powershell()

        self.assertNotEqual(result.returncode, 0)
        self.assertRegex(result.stdout + result.stderr, "(?i)link|junction")
        self.assertFalse((linked_target / "SKILL.md").exists())

    @unittest.skipIf(os.name == "nt", "POSIX installer integration")
    def test_shell_installs_cli_and_preserves_configuration(self) -> None:
        self.assertTrue(INSTALL_SH.exists(), "install.sh is missing")
        config = self.install_root / "skills" / "gitlab-ops" / "config"
        config.mkdir(parents=True)
        (config / ".env").write_text("keep-env", encoding="utf-8")
        (config / "settings.yaml").write_text("keep-settings", encoding="utf-8")
        home = self.root / "home"
        home.mkdir()
        env = os.environ.copy()
        env.update({
            "HOME": str(home),
            "AGENTS_HOME": str(self.install_root),
            "GITLAB_OPS_REPO_URL": self.source_repo.as_uri(),
            "GITLAB_OPS_SKIP_PATH": "1",
            "PYTHON": sys.executable,
        })

        result = run(["bash", str(INSTALL_SH)], env=env, cwd=self.root)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        skill_root = self.install_root / "skills" / "gitlab-ops"
        self.assertTrue((skill_root / "SKILL.md").is_file())
        self.assertEqual((config / ".env").read_text(encoding="utf-8"), "keep-env")
        self.assertEqual((config / "settings.yaml").read_text(encoding="utf-8"), "keep-settings")
        launcher = self.install_root / "bin" / "gitops"
        self.assertTrue(launcher.is_file())
        help_result = run([str(launcher), "help"], cwd=self.root, env=env)
        self.assertEqual(help_result.returncode, 0, help_result.stdout + help_result.stderr)
        self.assertIn("fixture-help", help_result.stdout)

    def test_default_source_and_shell_syntax(self) -> None:
        self.assertTrue(INSTALL_PS1.exists(), "install.ps1 is missing")
        self.assertTrue(INSTALL_SH.exists(), "install.sh is missing")
        # 默认仓库地址不在测试里硬编码：从 PowerShell 安装器的默认参数取出，断言 bash 安装器一致
        match = re.search(r'\[string\]\$RepoUrl\s*=\s*"([^"]+)"',
                          INSTALL_PS1.read_text(encoding="utf-8"))
        self.assertIsNotNone(match, "install.ps1 缺少 $RepoUrl 默认值")
        expected = match.group(1)
        self.assertIn(expected, INSTALL_SH.read_text(encoding="utf-8"))
        bash = shutil.which("bash")
        bash_ready = bash and run([bash, "--version"]).returncode == 0
        if bash_ready:
            shell_path = str(INSTALL_SH).replace("\\", "/")
            result = run([bash, "-n", shell_path])
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
