"""Diagnostic copies omit synthetic secrets. Application logs do not."""

import datetime
from pathlib import Path

import pytest

from myProjects.logUtils import (
    diagnosticCopyWrite,
    diagnosticRedact,
    getLogger,
)
from myProjects.managedContent import managedContentBody

ROOT = Path(__file__).resolve().parents[1]
SECRET = "synthetic-fixture-secret"
TOKEN = "ghp_syntheticfixture"
PAT = "github_pat_synthetic"
FORBIDDEN_GUIDE_TEXT = (
    "version.py",
    "myProjects",
    "organiseMyProjects",
    "Glawster",
    "release 0.5",
    "0.3",
    "0.4",
)


def testAssignmentValuesAreRedacted():
    """A sensitive assignment keeps its key and drops the value."""
    redacted = diagnosticRedact(
        f"password={SECRET}\nPASSWORD={SECRET}\napi-access-token: {SECRET}\n"
    )
    assert SECRET not in redacted
    assert "password=[redacted]" in redacted
    assert "PASSWORD=[redacted]" in redacted
    assert "api-access-token: [redacted]" in redacted


def testQuotedAndCompoundKeysStayLabelled():
    """Quotes and the field name remain so the copy still shows the field."""
    redacted = diagnosticRedact(f'client_secret="{SECRET}"\n' f"password='{SECRET}'\n")
    assert SECRET not in redacted
    assert 'client_secret="[redacted]"' in redacted
    assert "password='[redacted]'" in redacted


def testOrdinaryWordsStay():
    """A longer word that merely contains a sensitive word is left alone."""
    sample = "secretive=keep-this\ntokenizer=keep-this\nnotasecret=keep-this\n"
    assert diagnosticRedact(sample) == sample


def testQueryValueStopsBeforeAmpersand():
    """An unquoted value ends at & so the rest of the text stays."""
    redacted = diagnosticRedact(f"token={SECRET}&ok=1")
    assert redacted == "token=[redacted]&ok=1"
    assert SECRET not in redacted


def testBareTokensAreRedacted():
    """Known token prefixes are removed even when they are not assignments."""
    redacted = diagnosticRedact(f"note {TOKEN} and {PAT} end")
    assert TOKEN not in redacted
    assert PAT not in redacted
    assert redacted == "note [redacted] and [redacted] end"


def testAuthorizationBearerTokenIsRedacted():
    """A Bearer scheme and the token that follows it become one redaction."""
    redacted = diagnosticRedact(f"Authorization: Bearer {TOKEN}")
    assert TOKEN not in redacted
    assert "Bearer" not in redacted
    assert redacted == "Authorization: [redacted]"


def testNonGithubBearerTokenIsRedacted():
    """A Bearer token that is not a GitHub token is still removed."""
    token = "ya29.synthetic-bearer-token"
    redacted = diagnosticRedact(f"Authorization: Bearer {token}")
    assert token not in redacted
    assert redacted == "Authorization: [redacted]"
    quoted = diagnosticRedact(f'Authorization: "Bearer {token}"')
    assert token not in quoted
    assert quoted == 'Authorization: "[redacted]"'
    assert diagnosticRedact(redacted) == redacted


def testRedactionIsStable():
    """A second pass does not change an already redacted copy."""
    sample = f"password={SECRET}\nnote {TOKEN}\nsecretive=keep-this\n"
    once = diagnosticRedact(sample)
    assert diagnosticRedact(once) == once


def testDiagnosticCopyOmitsTheSyntheticSecret(tmp_path):
    """The file written for a diagnostic copy does not contain the secret."""
    destination = tmp_path / "diagnostic.txt"
    diagnosticCopyWrite(
        f"password={SECRET}\nAuthorization: Bearer {TOKEN}\nnote {PAT}\n",
        destination,
    )
    copied = destination.read_text(encoding="utf-8")
    assert SECRET not in copied
    assert TOKEN not in copied
    assert PAT not in copied
    assert "[redacted]" in copied
    assert "password=[redacted]" in copied


def testDiagnosticCopyRefusesADirectory(tmp_path):
    """A destination that is already a directory is left unchanged."""
    destination = tmp_path / "existing"
    destination.mkdir()
    with pytest.raises(IsADirectoryError):
        diagnosticCopyWrite(f"password={SECRET}", destination)
    assert list(destination.iterdir()) == []


def testApplicationLoggingKeepsTheSyntheticLine(tmp_path):
    """Normal application logging does not redact the line it was given."""
    logger = getLogger("redactProbe", logDir=tmp_path)
    logger.info(f"password={SECRET}")
    for handler in logger.logger.handlers:
        handler.flush()

    logFile = tmp_path / f"redactProbe-{datetime.date.today().isoformat()}.log"
    logged = logFile.read_text(encoding="utf-8")
    assert f"password={SECRET}" in logged
    assert "[redacted]" not in logged


def testLoggingHelpersDoNotRedact():
    """The semantic log methods are not wired to the diagnostic helper."""
    source = (ROOT / "myProjects" / "logUtils.py").read_text(encoding="utf-8")
    adapter = source.split("class _OrganiseLoggerAdapter", 1)[1].split(
        "\ndef setApplication", 1
    )[0]
    assert "diagnosticRedact" not in adapter


def testReleaseEvidenceHasFourParts():
    """Release evidence names the four parts before the completion checklist."""
    text = (ROOT / "documentation" / "testingProcess.md").read_text(encoding="utf-8")
    evidence = text.index("## Release evidence")
    checklist = text.index("## Completion checklist")
    assert evidence < checklist
    names = (
        "### Baseline failures",
        "### Regressions",
        "### Automated acceptance",
        "### Staging or clean-room results",
    )
    positions = [text.index(name) for name in names]
    assert positions == sorted(positions)
    assert positions[0] > evidence
    assert positions[-1] < checklist
    section = text[evidence:checklist]
    assert "explicit approved exception" in section
    assert "pytest -rs" in section
    assert "not release evidence" in section
    assert "superseded requirement" in section
    assert "clean Git status" in section


def testReleaseChecklistPointsAtTheEvidenceSplit():
    """The neutral release checklist points at the four evidence parts."""
    guide, _markers = managedContentBody(
        (ROOT / "documentation" / "howToRelease.md").read_text(encoding="utf-8")
    )
    assert "documentation/testingProcess.md" in guide
    for name in (
        "baseline failures",
        "regressions",
        "automated acceptance",
        "staging or clean-room results",
    ):
        assert name in guide
    assert "pytest -rs" in guide
    assert "not release evidence" in guide
    assert "scheduler and" in guide
    assert "staging" in guide
    for forbidden in FORBIDDEN_GUIDE_TEXT:
        assert forbidden not in guide
