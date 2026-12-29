"""Legacy identifier preference, migration rollback and register checks."""

import json
from pathlib import Path

import pytest

from myProjects.agentCheck import AgentCheckValidator, legacyRegisterRead
from myProjects.identifierPrefer import (
    identifierEmit,
    identifierMigrate,
    identifierPrefer,
)
from myProjects.managedContent import (
    POLICY_MANAGED_OVERWRITE,
    POLICY_PROJECT_OWNED_MISSING_ONLY,
    managedContentBody,
)
from myProjects.managedSources import MANAGED_SOURCES
from myProjects.manageProject import (
    FILE_OWNERSHIP,
    LEGACY_IDENTIFIERS_CONTENT,
    updateProject,
)
from myProjects.runLinter import lintTargetsCollect

CANONICAL = "exampleField"
LEGACY = "example_field"


def _mark(identifier: str) -> str:
    return "# " + "ompr-legacy-id: " + identifier


def _entry(identifier: str) -> str:
    return (
        f"### {identifier}\n\n"
        "- Interfaces: stored column\n"
        "- Migration: REQ-001\n"
        "- Remove when: readers use the canonical key\n"
    )


def testCanonicalValueWinsWhenBothKeysExist():
    record = {CANONICAL: "new", LEGACY: "old", "kept": 1}
    assert identifierPrefer(record, CANONICAL, LEGACY) == "new"
    assert record == {CANONICAL: "new", LEGACY: "old", "kept": 1}


def testLegacyValueIsUsedWhenItIsTheOnlyKey():
    assert identifierPrefer({LEGACY: "old"}, CANONICAL, LEGACY) == "old"


def testCanonicalValueIsUsedWhenItIsTheOnlyKey():
    assert identifierPrefer({CANONICAL: "new"}, CANONICAL, LEGACY) == "new"


def testMissingKeysRaise():
    with pytest.raises(KeyError):
        identifierPrefer({}, CANONICAL, LEGACY)


def testEmitWritesOnlyTheCanonicalKey():
    record = {CANONICAL: "stale", LEGACY: "old", "kept": 1}
    emitted = identifierEmit(record, CANONICAL, LEGACY, "fresh")
    assert emitted == {CANONICAL: "fresh", "kept": 1}
    assert record[LEGACY] == "old"


def testMigrationKeepsCanonicalValueAndLegacyKey(tmp_path):
    document = tmp_path / "store.json"
    original = {CANONICAL: "new", LEGACY: "old", "kept": 1}
    document.write_text(json.dumps(original), encoding="utf-8")
    backup = identifierMigrate(document, CANONICAL, LEGACY)
    updated = json.loads(document.read_text(encoding="utf-8"))
    assert updated[CANONICAL] == "new"
    assert updated[LEGACY] == "old"
    assert updated["kept"] == 1
    assert json.loads(backup.read_text(encoding="utf-8")) == original


def testMigrationCopiesLegacyValueWhenCanonicalIsMissing(tmp_path):
    document = tmp_path / "store.json"
    document.write_text(
        json.dumps({LEGACY: "old", "kept": 2}),
        encoding="utf-8",
    )
    identifierMigrate(document, CANONICAL, LEGACY)
    updated = json.loads(document.read_text(encoding="utf-8"))
    assert updated == {LEGACY: "old", "kept": 2, CANONICAL: "old"}


def testInterruptedMigrationRestoresTheBackup(tmp_path):
    document = tmp_path / "store.json"
    original = {CANONICAL: "new", LEGACY: "old", "kept": 1}
    raw = json.dumps(original).encode("utf-8")
    document.write_bytes(raw)

    def step(payload):
        document.write_text("{broken", encoding="utf-8")
        payload.pop(LEGACY)
        raise RuntimeError("interrupted")

    with pytest.raises(RuntimeError, match="interrupted"):
        identifierMigrate(document, CANONICAL, LEGACY, step)
    assert document.read_bytes() == raw
    restored = json.loads(document.read_text(encoding="utf-8"))
    assert identifierPrefer(restored, CANONICAL, LEGACY) == "new"
    assert restored[LEGACY] == "old"


def testRegisterMatchesAMarkedIdentifier(tmp_path):
    source = tmp_path / "store.py"
    source.write_text(_mark(LEGACY) + "\nvalue = 1\n", encoding="utf-8")
    register = tmp_path / "project" / "legacyIdentifiers.md"
    register.parent.mkdir(parents=True)
    register.write_text("# Legacy identifiers\n\n" + _entry(LEGACY), encoding="utf-8")
    validator = AgentCheckValidator(tmp_path)
    validator._checkLegacyIdentifiers()
    assert validator.report.findings == []


@pytest.mark.parametrize(
    "register_text",
    [
        "",
        "# Legacy identifiers\n\n## Entries\n",
        "# Legacy identifiers\n\n### example_field\n\n- Interfaces: column\n",
    ],
)
def testMarkedIdentifierWithoutACompleteEntryFails(tmp_path, register_text):
    (tmp_path / "store.py").write_text(_mark(LEGACY) + "\n", encoding="utf-8")
    if register_text:
        register = tmp_path / "project" / "legacyIdentifiers.md"
        register.parent.mkdir(parents=True)
        register.write_text(register_text, encoding="utf-8")
    validator = AgentCheckValidator(tmp_path)
    validator._checkLegacyIdentifiers()
    findings = validator.report.findings
    assert [finding.ruleId for finding in findings] == ["ID-001"]
    assert LEGACY in findings[0].message
    assert findings[0].line == 1


def testMarkerInGeneratedTreeIsIgnored(tmp_path):
    generated = tmp_path / ".venv" / "site.py"
    generated.parent.mkdir()
    generated.write_text(_mark("unlisted_field") + "\n", encoding="utf-8")
    validator = AgentCheckValidator(tmp_path)
    validator._checkLegacyIdentifiers()
    assert validator.report.findings == []


def testFencedRegisterSampleIsNotAnEntry(tmp_path):
    path = tmp_path / "legacyIdentifiers.md"
    path.write_text(
        "# Legacy identifiers\n\n```markdown\n### not_registered\n\n"
        "- Interfaces: column\n- Migration: none\n- Remove when: never\n```\n",
        encoding="utf-8",
    )
    assert legacyRegisterRead(path) == set()


def testLegacyMarkDoesNotExemptNewNames(tmp_path, monkeypatch):
    (tmp_path / "store.py").write_text(
        _mark(LEGACY)
        + "\n\n\ndef bad_name():\n    return 1\n\n\ndef valueRead():\n    return 2\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    rendered = [
        finding.render() for finding in lintTargetsCollect(["store.py"]).findings
    ]
    assert any("NAM-003" in row and "bad_name" in row for row in rendered)
    assert not any("valueRead" in row for row in rendered)


def testCanonicalRegisterMatchesTheOnboardingSeed():
    register = Path(__file__).resolve().parents[1] / "project" / "legacyIdentifiers.md"
    assert register.read_text(encoding="utf-8") == LEGACY_IDENTIFIERS_CONTENT
    assert "### " not in LEGACY_IDENTIFIERS_CONTENT


def testUpdateKeepsAnExistingRegisterAndDeploysTheGuide(tmp_path):
    register = tmp_path / "project" / "legacyIdentifiers.md"
    register.parent.mkdir(parents=True)
    original = ("# Legacy identifiers\n\n## Entries\n\n" + _entry(LEGACY)).encode(
        "utf-8"
    )
    register.write_bytes(original)
    before = (register.read_bytes(), register.stat().st_mtime_ns)
    updateProject(tmp_path)
    assert (register.read_bytes(), register.stat().st_mtime_ns) == before

    guide = tmp_path / "documentation" / "legacyIdentifiers.md"
    body, markerCount = managedContentBody(guide.read_text(encoding="utf-8"))
    assert markerCount == 1
    assert "identifierPrefer" in body
    assert "ID-001" in body
    assert "production database" in body
    assert (
        FILE_OWNERSHIP["documentation/legacyIdentifiers.md"] == POLICY_MANAGED_OVERWRITE
    )
    assert (
        FILE_OWNERSHIP["project/legacyIdentifiers.md"]
        == POLICY_PROJECT_OWNED_MISSING_ONLY
    )
    assert (
        "documentation/legacyIdentifiers.md",
        "documentation/legacyIdentifiers.md",
    ) in MANAGED_SOURCES

    snapshot = (guide.read_bytes(), guide.stat().st_mtime_ns)
    kept = (register.read_bytes(), register.stat().st_mtime_ns)
    updateProject(tmp_path)
    assert snapshot == (guide.read_bytes(), guide.stat().st_mtime_ns)
    assert kept == (register.read_bytes(), register.stat().st_mtime_ns)


def testUpdateSeedsAMissingRegisterWithoutEntries(tmp_path):
    updateProject(tmp_path)
    register = tmp_path / "project" / "legacyIdentifiers.md"
    assert register.read_text(encoding="utf-8") == LEGACY_IDENTIFIERS_CONTENT
    snapshot = (register.read_bytes(), register.stat().st_mtime_ns)
    updateProject(tmp_path)
    assert snapshot == (register.read_bytes(), register.stat().st_mtime_ns)
