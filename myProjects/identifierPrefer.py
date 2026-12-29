"""Read a legacy persisted key and write only the canonical key.

A migration copies the document to a backup first. A failure restores that
backup, so the keys that were readable before the attempt stay readable.
"""

import json
import shutil
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Optional


def identifierPrefer(record: Mapping[str, Any], canonical: str, legacy: str) -> Any:
    """Return the canonical value, or the legacy value when it is the only one."""
    if canonical in record:
        return record[canonical]
    if legacy in record:
        return record[legacy]
    raise KeyError(canonical)


def identifierEmit(
    record: Mapping[str, Any], canonical: str, legacy: str, value: Any
) -> dict[str, Any]:
    """Return a copy that stores value at the canonical key and omits the legacy key.

    The input record is not changed. Keys other than the legacy key are copied.
    """
    emitted = {key: item for key, item in record.items() if key != legacy}
    emitted[canonical] = value
    return emitted


def _identifierCanonicalFill(
    record: Mapping[str, Any], canonical: str, legacy: str
) -> dict[str, Any]:
    """Copy the legacy value onto a missing canonical key and keep the legacy key.

    An existing canonical value stays. The legacy key is not removed here; the
    register's removal condition is what allows that later change.
    """
    updated = dict(record)
    if canonical not in updated and legacy in updated:
        updated[canonical] = updated[legacy]
    return updated


def identifierMigrate(
    document: Path,
    canonical: str,
    legacy: str,
    step: Optional[Callable[[dict[str, Any]], dict[str, Any]]] = None,
) -> Path:
    """Back up a JSON object, then add a missing canonical key.

    step replaces the default copy when a project needs its own transform. It
    receives a copy of the object and returns the object to write. Any
    exception restores the backup over the document and is raised again. The
    returned path is the backup; remove it after validation. This function
    does not open a production database.
    """
    document = Path(document)
    backup = document.with_name(document.name + ".ompr-backup")
    temporary = document.with_name(document.name + ".ompr-tmp")
    # The backup is taken before any parse or write, so a later failure can
    # put the original bytes back even if the document was already truncated.
    shutil.copyfile(document, backup)
    try:
        payload = json.loads(document.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("identifier migration expects a JSON object")
        if step is None:
            updated = _identifierCanonicalFill(payload, canonical, legacy)
        else:
            updated = step(dict(payload))
            if not isinstance(updated, dict):
                raise ValueError("identifier migration step must return an object")
        temporary.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")
        temporary.replace(document)
    except Exception:
        shutil.copyfile(backup, document)
        temporary.unlink(missing_ok=True)
        raise
    return backup
