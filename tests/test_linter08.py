"""Regression tests for OMP 0.8 linter behaviour and migration."""

import logging
from pathlib import Path
from unittest.mock import patch

import pytest

from myProjects import runLinter
from myProjects.agentCheck import AgentCheckValidator
from myProjects.guiNamingLinter import LOGGING_CASE_WHITELIST, fileCheck
from myProjects.manageProject import (
    createProject,
    obsoleteLinterKind,
    updateProject,
)


class TestLinter08Naming:
    def testDigitBearingDomainActionNamesAreAccepted(self, temp_dir):
        source = temp_dir / "media.py"
        source.write_text(
            "def _mp4BoxIterate():\n"
            "    return None\n\n\n"
            "def _mp4MvhdCreationRead():\n"
            "    return None\n",
            encoding="utf-8",
        )

        names = {item[0] for item in fileCheck(str(source))}
        assert "_mp4BoxIterate" not in names
        assert "_mp4MvhdCreationRead" not in names

    def testTextualActionAndEventHooksAreAccepted(self, temp_dir):
        source = temp_dir / "screen.py"
        source.write_text(
            "from textual.app import App\n\n\n"
            "class MailApp(App):\n"
            "    def action_policy_positive(self):\n"
            "        pass\n\n"
            "    def action_sender_edit(self):\n"
            "        pass\n\n"
            "    def on_button_pressed(self, event):\n"
            "        pass\n\n"
            "    def on_action_needed_navigate(self, event):\n"
            "        pass\n",
            encoding="utf-8",
        )

        names = {item[0] for item in fileCheck(str(source))}
        assert names.isdisjoint(
            {
                "action_policy_positive",
                "action_sender_edit",
                "on_button_pressed",
                "on_action_needed_navigate",
            }
        )

    def testHtmlParserHooksAreAccepted(self, temp_dir):
        source = temp_dir / "mail.py"
        source.write_text(
            "from html.parser import HTMLParser\n\n\n"
            "class MailText(HTMLParser):\n"
            "    def handle_starttag(self, tag, attrs):\n"
            "        pass\n\n"
            "    def handle_endtag(self, tag):\n"
            "        pass\n\n"
            "    def handle_data(self, data):\n"
            "        pass\n\n"
            "    def project_helper(self):\n"
            "        pass\n",
            encoding="utf-8",
        )

        names = {item[0] for item in fileCheck(str(source))}
        assert names.isdisjoint({"handle_starttag", "handle_endtag", "handle_data"})
        assert "project_helper" in names

    def testImportLoaderMethodsAreAccepted(self, temp_dir):
        source = temp_dir / "alias.py"
        source.write_text(
            "from importlib.abc import Loader, MetaPathFinder\n"
            "from importlib.machinery import ModuleSpec\n"
            "from types import ModuleType\n\n\n"
            "class AliasLoader(Loader):\n"
            "    def create_module(self, spec: ModuleSpec):\n"
            "        return None\n\n"
            "    def exec_module(self, module: ModuleType):\n"
            "        return None\n\n"
            "    def get_code(self, fullname: str):\n"
            "        return None\n\n"
            "    def project_helper(self):\n"
            "        return None\n\n\n"
            "class AliasFinder(MetaPathFinder):\n"
            "    def find_spec(self, fullname, path=None, target=None):\n"
            "        return None\n",
            encoding="utf-8",
        )

        names = {item[0] for item in fileCheck(str(source))}
        assert names.isdisjoint(
            {"create_module", "exec_module", "get_code", "find_spec"}
        )
        assert "project_helper" in names

    def testRequestHandlerVerbIsAccepted(self, temp_dir):
        source = temp_dir / "server.py"
        source.write_text(
            "from http.server import BaseHTTPRequestHandler\n\n\n"
            "class Handler(BaseHTTPRequestHandler):\n"
            "    def do_GET(self):\n"
            "        pass\n",
            encoding="utf-8",
        )

        assert not any(item[0] == "do_GET" for item in fileCheck(str(source)))

    def testProjectSubclassKeepsSnakeCaseFinding(self, temp_dir):
        source = temp_dir / "local.py"
        source.write_text(
            "class Parent:\n"
            "    def shared_work(self):\n"
            "        pass\n\n\n"
            "class Child(Parent):\n"
            "    def new_method(self):\n"
            "        pass\n",
            encoding="utf-8",
        )

        names = {item[0] for item in fileCheck(str(source))}
        assert "new_method" in names

    def testSnakeCaseWithoutExternalBaseStillFails(self, temp_dir):
        source = temp_dir / "plain.py"
        source.write_text(
            "class Worker:\n" "    def do_GET(self):\n" "        pass\n",
            encoding="utf-8",
        )

        assert any(item[0] == "do_GET" for item in fileCheck(str(source)))

    def testVerboseNamesTheExternalBase(self, temp_dir, monkeypatch, capsys):
        source = temp_dir / "mail.py"
        source.write_text(
            "from html.parser import HTMLParser\n\n\n"
            "class MailText(HTMLParser):\n"
            "    def handle_data(self, data):\n"
            "        pass\n",
            encoding="utf-8",
        )
        monkeypatch.chdir(temp_dir)
        with patch("sys.argv", ["runLinter", "--verbose", "mail.py"]):
            with pytest.raises(SystemExit) as exc:
                runLinter.main()
        assert exc.value.code == 0
        assert "method 'handle_data' exempt: external base HTMLParser" in (
            capsys.readouterr().out
        )

    def testSnakeCaseMethodOutsideTextualStillFails(self, temp_dir):
        source = temp_dir / "service.py"
        source.write_text(
            "class Service:\n"
            "    def action_policy_positive(self):\n"
            "        pass\n",
            encoding="utf-8",
        )

        assert any(
            item[0] == "action_policy_positive" and "Method name" in item[1]
            for item in fileCheck(str(source))
        )

    def testApprovedLoggingTokensPreserveCase(self, temp_dir):
        source = temp_dir / "logging.py"
        source.write_text(
            "logger.info('using GoPro and SQLite metadata')\n"
            "logger.warning('Grok check unavailable')\n"
            "logger.error('Could not read TVDB metadata')\n"
            "logger.warning('blank TVDB API key provided')\n"
            "logger.warning('could not parse metadata XML')\n"
            "logger.error('No TV storage locations found!')\n"
            "logger.warning('skipping TV merge with conflicting provider IDs')\n",
            encoding="utf-8",
        )

        caseFindings = [
            item for item in fileCheck(str(source)) if item[1].startswith("Logging (")
        ]
        assert caseFindings == []

    def testUnapprovedMixedCaseLoggingTokenStillFails(self, temp_dir):
        source = temp_dir / "logging.py"
        source.write_text(
            "logger.info('using UnexpectedBrand metadata')\n",
            encoding="utf-8",
        )

        assert any(item[1] == "Logging (info)" for item in fileCheck(str(source)))
        assert (
            runLinter._violationAllowed(
                "using UnexpectedBrand metadata", "Logging (info)"
            )
            is False
        )

    def testLoggingWhitelistIsExplicit(self):
        assert LOGGING_CASE_WHITELIST == {
            "API",
            "DJI",
            "Firefox",
            "GoPro",
            "Grok",
            "IDs",
            "MCM",
            "SQLite",
            "TV",
            "TVDB",
            "X.ai",
            "XML",
        }

    def testSpellingCheckIgnoresFunctionDocstrings(self, temp_dir):
        source = temp_dir / "senderAddress.py"
        source.write_text(
            "def senderRelayDecode(address: str) -> str:\n"
            '    """Decode Apple\'s observable Hide My Email relay sender convention.\n\n'
            "    Example:\n"
            "      bmwuk_at_service_bmw_com_x...@icloud.com\n"
            "      -> bmwuk@service.bmw.com\n\n"
            "    Only the constrained @icloud.com relay form is rewritten.\n"
            '    """\n'
            "    return address\n",
            encoding="utf-8",
        )

        assert not any(
            item[1] == "Spelling (iCloud)" for item in fileCheck(str(source))
        )

    def testSpellingCheckStillChecksNonDocstringExpressions(self, temp_dir):
        source = temp_dir / "spelling.py"
        source.write_text(
            "def spellingCheck():\n"
            '    """Valid iCloud docstring."""\n'
            "    'icloud'\n",
            encoding="utf-8",
        )

        assert any(item[1] == "Spelling (iCloud)" for item in fileCheck(str(source)))


class TestCentralisedLinter:
    def testCreateDoesNotCopyLinterImplementations(self, temp_dir):
        project = temp_dir / "exampleProject"
        with patch("myProjects.manageProject.subprocess.run"):
            createProject(str(project))

        assert not (project / "tests" / "runLinter.py").exists()
        assert not (project / "tests" / "guiNamingLinter.py").exists()
        assert (project / "documentation" / "linter.md").is_file()
        precommit = (project / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        assert "entry: runLinter" in precommit

    def testUpdateRemovesUnmodifiedLegacyCopies(self, temp_dir):
        project = temp_dir / "legacyProject"
        project.mkdir()
        tests = project / "tests"
        tests.mkdir()
        package = Path(__file__).parent.parent / "myProjects"
        for name in ("runLinter.py", "guiNamingLinter.py"):
            (tests / name).write_text(
                (package / name).read_text(encoding="utf-8"), encoding="utf-8"
            )

        updateProject(str(project))

        assert not (tests / "runLinter.py").exists()
        assert not (tests / "guiNamingLinter.py").exists()

    def testUpdatePreservesModifiedLegacyCopy(self, temp_dir):
        project = temp_dir / "modifiedProject"
        tests = project / "tests"
        tests.mkdir(parents=True)
        local = tests / "runLinter.py"
        local.write_text("# locally maintained linter\n", encoding="utf-8")

        updateProject(str(project))

        assert local.read_text(encoding="utf-8") == "# locally maintained linter\n"

    def testDryRunReportsButDoesNotRemoveLegacyCopy(self, temp_dir):
        project = temp_dir / "dryRunProject"
        tests = project / "tests"
        tests.mkdir(parents=True)
        package = Path(__file__).parent.parent / "myProjects"
        local = tests / "runLinter.py"
        local.write_text(
            (package / "runLinter.py").read_text(encoding="utf-8"),
            encoding="utf-8",
        )

        updateProject(str(project), dryRun=True)

        assert local.exists()

    def testMigrationIsIdempotent(self, temp_dir):
        project = temp_dir / "idempotentProject"
        tests = project / "tests"
        tests.mkdir(parents=True)
        package = Path(__file__).parent.parent / "myProjects"
        local = tests / "guiNamingLinter.py"
        local.write_text(
            (package / "guiNamingLinter.py").read_text(encoding="utf-8"),
            encoding="utf-8",
        )

        updateProject(str(project))
        updateProject(str(project))

        assert not local.exists()

    def testByteIdenticalCopyIsNotAWrapper(self, temp_dir):
        package = Path(__file__).parent.parent / "myProjects"
        local = temp_dir / "runLinter.py"
        local.write_text(
            (package / "runLinter.py").read_text(encoding="utf-8"), encoding="utf-8"
        )

        assert obsoleteLinterKind(local) == "copy"

    def testUpdateRemovesWrapperAndCheckClears(self, temp_dir, caplog):
        project = temp_dir / "wrapperProject"
        local = project / "tests" / "runLinter.py"
        local.parent.mkdir(parents=True)
        local.write_text(
            "import sys\n"
            "from myProjects.runLinter import main\n\n\n"
            "if __name__ == '__main__':\n"
            "    sys.exit(main())\n",
            encoding="utf-8",
        )

        before = _copyFindings(project)
        assert len(before) == 1
        assert "obsolete wrapper" in before[0].message
        assert before[0].message.startswith("tests/runLinter.py")

        with caplog.at_level(logging.INFO):
            updateProject(str(project))

        assert "removed obsolete linter wrapper" in caplog.text
        assert not local.exists()
        assert _copyFindings(project) == []

    def testDryRunDoesNotRemoveWrapper(self, temp_dir, caplog):
        project = temp_dir / "wrapperDryRun"
        local = project / "tests" / "guiNamingLinter.py"
        local.parent.mkdir(parents=True)
        local.write_text(
            "import subprocess\n"
            "import sys\n\n\n"
            "raise SystemExit(subprocess.run([sys.executable, '-m', "
            "'myProjects.guiNamingLinter', *sys.argv[1:]]).returncode)\n",
            encoding="utf-8",
        )

        with caplog.at_level(logging.INFO):
            updateProject(str(project), dryRun=True)

        assert local.is_file()
        assert "would remove obsolete linter wrapper" in caplog.text

    def testUpdatePreservesProjectOwnedLinterScript(self, temp_dir, caplog):
        project = temp_dir / "projectOwned"
        local = project / "tests" / "runLinter.py"
        local.parent.mkdir(parents=True)
        source = (
            "from myProjects.runLinter import main\n\n\n"
            "def projectCheck():\n"
            "    print('project rules')\n"
            "    main()\n"
        )
        local.write_text(source, encoding="utf-8")

        with caplog.at_level(logging.INFO):
            updateProject(str(project))

        assert local.read_text(encoding="utf-8") == source
        assert "project-owned and was not rewritten" in caplog.text
        findings = _copyFindings(project)
        assert len(findings) == 1
        assert "project-owned linter copy" in findings[0].message
        assert "leaves it in place" in findings[0].message

    def testCheckReportsCopyAndClearsAfterUpdate(self, temp_dir, caplog):
        project = temp_dir / "copyProject"
        tests = project / "tests"
        tests.mkdir(parents=True)
        package = Path(__file__).parent.parent / "myProjects"
        for name in ("runLinter.py", "guiNamingLinter.py"):
            (tests / name).write_text(
                (package / name).read_text(encoding="utf-8"), encoding="utf-8"
            )

        before = _copyFindings(project)
        assert {finding.filePath.name for finding in before} == {
            "runLinter.py",
            "guiNamingLinter.py",
        }
        assert all("obsolete copy" in finding.message for finding in before)

        with caplog.at_level(logging.INFO):
            updateProject(str(project))

        assert "removed obsolete managed linter" in caplog.text
        assert _copyFindings(project) == []

    def testUnrelatedHelperIsLeftAlone(self, temp_dir):
        project = temp_dir / "helperProject"
        helper = project / "tests" / "helper.py"
        helper.parent.mkdir(parents=True)
        source = "from myProjects.runLinter import main\n\n\nmain()\n"
        helper.write_text(source, encoding="utf-8")

        updateProject(str(project))

        assert helper.read_text(encoding="utf-8") == source
        assert _copyFindings(project) == []


def _copyFindings(project: Path):
    return [
        finding
        for finding in AgentCheckValidator(project).runAll().findings
        if finding.ruleId == "COPY-001"
    ]


@pytest.mark.parametrize(
    ("source", "kind"),
    [
        (
            "import sys\n"
            "from myProjects.runLinter import main\n\n\n"
            "if __name__ == '__main__':\n"
            "    sys.exit(main())\n",
            "wrapper",
        ),
        (
            "import myProjects.runLinter as runLinter\n\n\n"
            "if __name__ == '__main__':\n"
            "    runLinter.main()\n",
            "wrapper",
        ),
        (
            "import myProjects.runLinter\n\n\n" "myProjects.runLinter.main()\n",
            "wrapper",
        ),
        (
            "from myProjects.runLinter import main\n\n\nmain()\n",
            "wrapper",
        ),
        (
            "from organiseMyProjects.runLinter import main\n\n\nmain()\n",
            "wrapper",
        ),
        (
            "from runpy import run_module\n\n\n"
            "run_module('myProjects.runLinter', run_name='__main__')\n",
            "wrapper",
        ),
        (
            "from myProjects.guiNamingLinter import lintGuiNaming\n\n\n"
            "def main():\n"
            "    lintGuiNaming('.')\n\n\n"
            "if __name__ == '__main__':\n"
            "    main()\n",
            "wrapper",
        ),
        ("# locally maintained linter\n", "project"),
        (
            "from myProjects.runLinter import main\n" "ROOT = '.'\n" "main()\n",
            "project",
        ),
        (
            "from myProjects.runLinter import main\n\n\n"
            "def projectCheck():\n"
            "    print('project rules')\n"
            "    main()\n",
            "project",
        ),
    ],
)
def testObsoleteLinterKindCases(temp_dir, source, kind):
    path = temp_dir / "runLinter.py"
    path.write_text(source, encoding="utf-8")

    assert obsoleteLinterKind(path) == kind
