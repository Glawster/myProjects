"""Read project configuration without importing or executing consumer code."""

import re
from pathlib import Path


def configRead(root: Path) -> dict:
    """Read PEP 621 and tool configuration, surfacing malformed TOML."""
    # Logging-only consumers do not need project tooling's TOML reader. Keep
    # this boundary lazy so importing runtime helpers works without tool extras.
    try:
        import tomllib
    except ModuleNotFoundError:  # Python 3.10 has no standard TOML reader.
        import tomli as tomllib

    path = root / "pyproject.toml"
    return tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def environmentPath(root: Path) -> Path:
    """Prefer a project-specific environment, preserving a sole legacy file."""
    named = root / f"{root.name}Environment.yml"
    if named.exists():
        return named
    candidates = sorted(root.glob("*Environment.yml"))
    if len(candidates) == 1:
        return candidates[0]
    legacy = root / "environment.yml"
    return legacy if legacy.exists() else named


def environmentPythonRead(content: str) -> str | None:
    """Read a top-level Conda Python dependency, excluding nested pip items."""
    section = re.search(r"(?ms)^dependencies:[^\n]*\n(.*?)(?=^\S|\Z)", content)
    if section is None:
        return None
    items = re.findall(r"(?m)^([ \t]*)-\s+([^\n]+)", section[1])
    if not items:
        return None
    indent = min(len(prefix) for prefix, _ in items)
    for prefix, item in items:
        value = item.split("#", 1)[0].strip().strip("\"'")
        if len(prefix) == indent and re.match(r"python(?:$|[<>=!~])", value):
            return value[len("python") :]
    return None


def _versionTuple(value: str) -> tuple[int, ...]:
    parts = tuple(int(part) for part in value.split("."))
    return parts + (0,) * max(0, 3 - len(parts))


def pythonConstraintCompatible(pin: str, requires: str) -> bool:
    """Prove common Conda pins fit package bounds; unknown syntax needs review.

    Conda single-equals minor pins describe the whole minor version, not just
    its .0 release. Compare interval endpoints rather than sampling interpreters.
    """
    if pin == requires:
        return True
    lower = upper = None
    lowerClosed = upperClosed = False
    exact = re.fullmatch(r"(=|==)(\d+(?:\.\d+)*)(\.\*)?", pin)
    if exact:
        version = _versionTuple(exact[2])
        lower = version
        lowerClosed = True
        if exact[1] == "=" or exact[3]:
            parts = tuple(int(part) for part in exact[2].split("."))
            upper = _versionTuple(
                ".".join(str(part) for part in (*parts[:-1], parts[-1] + 1))
            )
        else:
            upper, upperClosed = version, True
    else:
        for term in pin.split(","):
            match = re.fullmatch(r"(>=|>|<=|<)(\d+(?:\.\d+)*)", term.strip())
            if match is None:
                return False
            value = _versionTuple(match[2])
            if match[1] in (">=", ">"):
                if lower is None or value > lower:
                    lower, lowerClosed = value, match[1] == ">="
                elif value == lower:
                    lowerClosed = lowerClosed and match[1] == ">="
            else:
                if upper is None or value < upper:
                    upper, upperClosed = value, match[1] == "<="
                elif value == upper:
                    upperClosed = upperClosed and match[1] == "<="
    if (
        lower is not None
        and upper is not None
        and (lower > upper or (lower == upper and not (lowerClosed and upperClosed)))
    ):
        return False
    for term in requires.split(","):
        match = re.fullmatch(r"(>=|>|<=|<)(\d+(?:\.\d+)*)", term.strip())
        if match is None:
            return False
        value = _versionTuple(match[2])
        if match[1] in (">=", ">"):
            if (
                lower is None
                or lower < value
                or (lower == value and lowerClosed and match[1] == ">")
            ):
                return False
        elif (
            upper is None
            or upper > value
            or (upper == value and upperClosed and match[1] == "<")
        ):
            return False
    return True


def blackTargetEnsure(root: Path, dryRun: bool, logger) -> None:
    """Offer a missing Black target without replacing project-owned settings."""
    path = root / "pyproject.toml"
    if not path.is_file():
        return
    try:
        config = configRead(root)
    except (OSError, ValueError) as exc:
        logger.warning(f"cannot read pyproject.toml for Black target: {exc}")
        return
    if "target-version" in config.get("tool", {}).get("black", {}):
        return
    content = path.read_text(encoding="utf-8")
    requires = config.get("project", {}).get("requires-python", "")
    minimum = re.search(r">=3\.(\d+)", requires)
    target = "py3" + minimum[1] if minimum else "py310"
    assignment = f'target-version = ["{target}"]\n'
    table = re.search(r"(?m)^\[tool\.black\][ \t]*(?:#.*)?$", content)
    if table:
        offset = table.end()
        content = content[:offset] + "\n" + assignment + content[offset:]
    elif "black" in config.get("tool", {}):
        logger.warning(
            "black target-version requires review of inline tool.black configuration"
        )
        return
    else:
        content = content.rstrip() + "\n\n[tool.black]\n" + assignment
    logger.action(f"adding Black target-version to {path}")
    if not dryRun:
        path.write_text(content, encoding="utf-8")


def configurationFindings(root: Path) -> list[tuple[str, bool, str, Path]]:
    """Return consistency diagnostics as (rule, failure, message, path)."""
    path = root / "pyproject.toml"
    findings = []
    try:
        config = configRead(root)
    except (OSError, ValueError) as exc:
        return [("CFG-001", True, f"Cannot read pyproject.toml: {exc}", path)]
    if not config:
        return findings
    tool = config.get("tool", {})
    if (root / "pytest.ini").exists() and "ini_options" in tool.get("pytest", {}):
        findings.append(
            (
                "CFG-002",
                False,
                "Both pytest.ini and pyproject.toml [tool.pytest.ini_options] exist; pytest.ini takes precedence",
                path,
            )
        )
    if "target-version" not in tool.get("black", {}):
        findings.append(
            (
                "CFG-003",
                False,
                "pyproject.toml lacks [tool.black] target-version; update offers a default",
                path,
            )
        )
    if "project" not in config:
        return findings
    environment = environmentPath(root)
    legacy = root / "environment.yml"
    if environment != legacy and legacy.exists():
        findings.append(
            (
                "ENV-001",
                False,
                f"Legacy environment.yml coexists with {environment.name}; update manages only {environment.name}",
                legacy,
            )
        )
    if not environment.is_file():
        return findings
    content = environment.read_text(encoding="utf-8")
    extras = config.get("project", {}).get("optional-dependencies", {})
    for group in re.findall(r"(?m)^\s*-\s+(?:-e\s+)?\.\[([^\]]+)\]", content):
        for extra in group.split(","):
            if extra.strip() not in extras:
                findings.append(
                    (
                        "ENV-002",
                        True,
                        f"{environment.name} installs .[{extra.strip()}] but pyproject.toml defines no such extra",
                        environment,
                    )
                )
    pin = environmentPythonRead(content)
    requires = config.get("project", {}).get("requires-python", "")
    if pin is not None and requires and not pythonConstraintCompatible(pin, requires):
        findings.append(
            (
                "ENV-003",
                False,
                f"{environment.name} python{pin} differs from pyproject.toml requires-python {requires}; review compatibility",
                environment,
            )
        )
    findings.extend(_blackFindings(root, extras, content))
    return findings


def _blackFindings(
    root: Path, extras: dict, content: str
) -> list[tuple[str, bool, str, Path]]:
    """Compare declared Black constraints with the actual pinned hook."""
    findings = []
    hookPath = root / ".pre-commit-config.yaml"
    hook = hookPath.read_text(encoding="utf-8") if hookPath.is_file() else ""
    hookPin = re.search(
        r"repo:\s*https://github.com/psf/black\s*\n\s*rev:\s*['\"]?v?([\d.]+)", hook
    )
    if hookPin:
        requirements = list(extras.get("dev", []))
        devPath = root / "dev-requirements.txt"
        if devPath.is_file():
            requirements += devPath.read_text(encoding="utf-8").splitlines()
        requirements += re.findall(r"(?m)^\s*-\s+(black[^#\n]*)", content)
        blackPins = [
            re.sub(r"\s+", "", item)
            for item in requirements
            if re.match(r"^black(?:$|[<>=!~\s])", item)
        ]
        if not blackPins or any(
            item not in (f"black=={hookPin[1]}", f"black={hookPin[1]}")
            for item in blackPins
        ):
            findings.append(
                (
                    "ENV-004",
                    False,
                    f"Black development constraints {blackPins or ['unspecified']} may differ from pre-commit {hookPin[1]}; pin both to the same version",
                    hookPath,
                )
            )
    return findings
