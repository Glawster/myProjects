"""
guiNamingLinter.py - GUI Code Quality Linter

This linter enforces project-specific guidelines for Python GUI development:
- Module-level function spacing
- Widget naming conventions (Tkinter and Qt/PySide6)
- Constant and variable naming rules
- Logging message formatting
- Misspelling detection (e.g., 'iCloud')
- Function naming using domainAction style at module level
- Class method names may be action-only when the class supplies the domain
- Nested or local helpers may use ordinary descriptive names
- Private constants may use a leading underscore on UPPER_CASE names
"""

import ast
import os
import re

from myProjects.logUtils import line, runStart, setApplication

## constants

# Digits may form part of the domain before the action boundary, for example
# `_mp4BoxIterate`.
DOMAIN_ACTION_PATTERN = r"^_?[a-z][a-z0-9]*[A-Z][a-zA-Z0-9]*$"
CLASS_METHOD_NAME_PATTERN = r"^_?[a-z][a-zA-Z0-9]*$"

FUNCTION_NAME_EXCEPTIONS = {
    "main",
    "line",  # Public logUtils separator API.
    # AST visitor callback names must match ast.NodeVisitor conventions.
    "visit_Assign",
    "visit_ClassDef",
    "visit_Expr",
    "visit_FunctionDef",
    "visit_AsyncFunctionDef",
}

# These names are contracts imposed by Python or a framework. Renaming an
# override to satisfy a project convention would break polymorphic dispatch.
FRAMEWORK_METHOD_EXCEPTIONS = {
    "clear",  # Qt widget override
    "emit",  # logging.Handler
    "process",  # logging.LoggerAdapter
    "_on_list_item__child_clicked",  # Textual ListView click dispatch
}

LOGGING_METHODS = {
    "action",
    "debug",
    "doing",
    "done",
    "error",
    "info",
    "multiline",
    "value",
    "warning",
}

# Approved proper names and acronyms that keep their spelling inside logging
# messages. Additions need an explicit change and regression test.
LOGGING_CASE_WHITELIST = frozenset(
    {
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
)

# Textual dispatches these handlers by exact snake_case spelling.
TEXTUAL_METHOD_PATTERNS = (
    re.compile(r"^action_[a-z][a-z0-9_]*$"),
    re.compile(r"^on_[a-z][a-z0-9_]*$"),
)

# Method names owned by an imported base class. The linter does not import or
# execute that class. A name is exempt only when the base is this class from
# this module; a project class with the same name is still checked.
_PROTOCOL_METHODS: dict[tuple[str, str], frozenset[str] | re.Pattern[str]] = {
    (
        "BaseHTTPRequestHandler",
        "http.server",
    ): frozenset(
        {
            "do_CONNECT",
            "do_DELETE",
            "do_GET",
            "do_HEAD",
            "do_OPTIONS",
            "do_PATCH",
            "do_POST",
            "do_PUT",
            "do_TRACE",
        }
    ),
    ("Handler", "logging"): frozenset({"emit"}),
    ("HTMLParser", "html.parser"): frozenset(
        {"handle_data", "handle_endtag", "handle_starttag"}
    ),
    ("JSONEncoder", "json"): frozenset({"default"}),
    # get_code is how runpy executes a loader. The alias declares Loader.
    ("Loader", "importlib.abc"): frozenset(
        {"create_module", "exec_module", "get_code"}
    ),
    ("MetaPathFinder", "importlib.abc"): frozenset({"find_spec"}),
    ("NodeVisitor", "ast"): re.compile(r"^visit_[A-Za-z][A-Za-z0-9_]*$"),
    ("TestCase", "unittest"): frozenset(
        {"setUp", "setUpClass", "tearDown", "tearDownClass"}
    ),
}

NAMING_RULES = {
    "Button": r"^btn[A-Z]\w+",
    "Entry": r"^entry[A-Z]\w+",
    "Label": r"^lbl[A-Z]\w+",
    "Frame": r"^frm[A-Z]\w+",
    "Text": r"^txt[A-Z]\w+",
    "Listbox": r"^lst[A-Z]\w+",
    "Checkbutton": r"^chk[A-Z]\w+",
    "Radiobutton": r"^rdo[A-Z]\w+",
    "Combobox": r"^cmb[A-Z]\w+",
    "Handler": r"^on[A-Z]\w+",
    "Constant": r"^_?[A-Z][A-Z0-9_]*$",
    "Class": r"^_?[A-Z][a-zA-Z0-9]*$",
}

QT_WIDGET_TYPES = {
    "QCheckBox",
    "QComboBox",
    "QDoubleSpinBox",
    "QFormLayout",
    "QFrame",
    "QGridLayout",
    "QGroupBox",
    "QHBoxLayout",
    "QLabel",
    "QLineEdit",
    "QListView",
    "QListWidget",
    "QPlainTextEdit",
    "QProgressBar",
    "QPushButton",
    "QRadioButton",
    "QScrollArea",
    "QSlider",
    "QSpacerItem",
    "QSpinBox",
    "QSplitter",
    "QStackedWidget",
    "QTabWidget",
    "QTableView",
    "QTableWidget",
    "QTextEdit",
    "QToolButton",
    "QTreeView",
    "QTreeWidget",
    "QVBoxLayout",
    "QWidget",
}

CLASS_NAME_EXCEPTIONS = {"iCloudSyncFrame"}
CLASS_NAME_PATTERNS = [r"^iCloud[A-Z]\w*"]

WIDGET_CLASSES = set(NAMING_RULES.keys()) - {"Handler", "Constant", "Class"}


## framework


def _attributePath(base: ast.Attribute) -> list[str] | None:
    """Return dotted name parts from the root to the attribute."""
    names: list[str] = []
    cursor: ast.expr = base
    while isinstance(cursor, ast.Attribute):
        names.append(cursor.attr)
        cursor = cursor.value
    if not isinstance(cursor, ast.Name):
        return None
    names.append(cursor.id)
    names.reverse()
    return names


def _baseIdentity(
    base: ast.expr, imports: dict[str, tuple[str, str]]
) -> tuple[str, str] | None:
    """Return the imported class name and module for a base, when it is imported."""
    if isinstance(base, ast.Name):
        imported = imports.get(base.id)
        if imported is None:
            return None
        module, original = imported
        return original, module

    if not isinstance(base, ast.Attribute):
        return None
    path = _attributePath(base)
    if path is None or len(path) < 2:
        return None
    imported = imports.get(path[0])
    if imported is None:
        return None
    rootModule, _original = imported
    expressed = ".".join(path[:-1])
    className = path[-1]
    # `import html.parser` binds html and records the module html.parser.
    if expressed == rootModule or expressed.startswith(rootModule + "."):
        return className, expressed
    if rootModule == expressed or rootModule.startswith(expressed + "."):
        return className, rootModule
    return None


def _protocolBasesResolve(
    tree: ast.AST, imports: dict[str, tuple[str, str]]
) -> dict[str, list[tuple[str, str]]]:
    """Map each module-level class to the external protocol bases it inherits."""
    resolved: dict[str, list[tuple[str, str]]] = {}
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        bases: list[tuple[str, str]] = []
        for base in node.bases:
            if isinstance(base, ast.Name) and base.id in resolved:
                bases.extend(resolved[base.id])
                continue
            identity = _baseIdentity(base, imports)
            if identity is not None and _protocolClassKnown(*identity):
                bases.append(identity)
        resolved[node.name] = bases
    return resolved


def _protocolClassKnown(className: str, module: str) -> bool:
    """Return whether this imported class is in the protocol table."""
    for expectedClass, expectedModule in _PROTOCOL_METHODS:
        if className == expectedClass and (
            module == expectedModule or module.startswith(expectedModule + ".")
        ):
            return True
    return False


def _protocolExemption(className: str, module: str, method: str) -> str:
    """Return the verbose reason when a method name belongs to an external base."""
    for (expectedClass, expectedModule), names in _PROTOCOL_METHODS.items():
        if className != expectedClass:
            continue
        if module != expectedModule and not module.startswith(expectedModule + "."):
            continue
        matched = (
            method in names
            if isinstance(names, frozenset)
            else names.fullmatch(method) is not None
        )
        if matched:
            return f"external base {className}"
    return ""


def _protocolImports(tree: ast.AST) -> dict[str, tuple[str, str]]:
    """Map a bound import name to its module and original class or module name."""
    found: dict[str, tuple[str, str]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            # Relative imports stay inside the project and cannot grant an exemption.
            if node.level or not node.module:
                continue
            for alias in node.names:
                local = alias.asname or alias.name
                found[local] = (node.module, alias.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                # `import html.parser` binds html, while the module is html.parser.
                local = alias.asname or alias.name.split(".", 1)[0]
                found[local] = (alias.name, alias.name)
    return found


def _protocolReason(bases: list[tuple[str, str]], method: str) -> str:
    """Return the first external-base reason that covers this method."""
    for className, module in bases:
        reason = _protocolExemption(className, module, method)
        if reason:
            return reason
    return ""


def _textualMethodName(name: str) -> bool:
    """Return whether Textual dispatch requires this exact method name."""
    return any(pattern.fullmatch(name) for pattern in TEXTUAL_METHOD_PATTERNS)


def _loggingWhitelistNormalise(message: str) -> str:
    """Lower approved case-sensitive tokens for casing validation only."""
    normalised = message
    for token in sorted(LOGGING_CASE_WHITELIST, key=len, reverse=True):
        pattern = rf"(?<![A-Za-z0-9]){re.escape(token)}(?![A-Za-z0-9])"
        normalised = re.sub(pattern, token.casefold(), normalised)
    return normalised


def frameworkDetect(fileContent: str) -> str | None:
    """
    Detect which GUI framework is used in the file.

    Returns:
        textual for Textual projects
        tkinter for Tkinter projects
        qt for Qt/PySide6/PyQt5/PyQt6 projects
        None for files without recognized GUI framework
    """
    if re.search(
        r"(?m)^\s*(?:from\s+textual(?:\.|\s)|import\s+textual\b)", fileContent
    ):
        return "textual"

    if "import tkinter" in fileContent or "from tkinter" in fileContent:
        return "tkinter"

    qtKeywords = ["from PySide6", "from PyQt5", "from PyQt6"]
    if any(keyword in fileContent for keyword in qtKeywords):
        return "qt"

    return None


## name


def nameIsCamelCase(name: str) -> bool:
    """
    Check if name follows camelCase convention.

    Allows letters and numbers, starting with a lowercase letter.
    Can start with underscore for private members.
    Allows single-word and single-character names.
    """
    return bool(re.fullmatch(r"_{0,2}[a-z][a-zA-Z0-9]*", name))


## ast


def astAnnotateParents(tree: ast.AST) -> None:
    """Attach parent references to child AST nodes."""
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            child.parent = node


class GuiNamingVisitor(ast.NodeVisitor):

    ## lifecycle

    def __init__(
        self,
        lines: list[str],
        framework: str | None = None,
        isTestFile: bool = False,
        protocolBases: dict[str, list[tuple[str, str]]] | None = None,
    ):
        self.lines = lines
        self.framework = framework
        self.isTestFile = isTestFile
        self.protocolBases = protocolBases or {}
        self.violations = []
        self.exemptions: list[tuple[str, int, str]] = []
        self.packCalls = 0
        self.gridCalls = 0

    ## ast visitor callbacks

    def visit_Assign(self, node):
        # Handle both simple names (varName = ...) and attributes (self.varName = ...)
        if len(node.targets) > 0:
            target = node.targets[0]
            varName = None

            if isinstance(target, ast.Name):
                varName = target.id
            elif isinstance(target, ast.Attribute):
                varName = target.attr

            if varName:
                self.widgetCheckHorizontalVerticalName(varName, node, target)
                self.widgetCheckConstantName(varName, node, target)
                self.widgetCheckName(varName, node)

        self.generic_visit(node)

    def visit_ClassDef(self, node):
        if self.isTestFile and re.match(r"^_[A-Z][a-zA-Z0-9]*$", node.name):
            self.generic_visit(node)
            return

        isExplicitlyAllowed = node.name in CLASS_NAME_EXCEPTIONS
        isPatternAllowed = any(
            re.match(pattern, node.name) for pattern in CLASS_NAME_PATTERNS
        )

        if not (isExplicitlyAllowed or isPatternAllowed):
            if not re.match(NAMING_RULES["Class"], node.name):
                self.violations.append((node.name, "Class", node.lineno))

        self.generic_visit(node)

    def visit_Expr(self, node):
        self.loggingCheckExpression(node)
        self.spellingCheckExpression(node)
        self.generic_visit(node)

    def visit_FunctionDef(self, node):
        """Check function spacing and domainAction naming."""
        self.functionCheckName(node)
        self.functionCheckSpacing(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node):
        """Apply function rules consistently to asynchronous functions."""
        self.visit_FunctionDef(node)

    ## function

    def functionCheckName(self, node) -> None:
        """Check module-level domainAction names and class method names.

        Nested or local helpers keep ordinary descriptive names and are not
        required to use domainAction.
        """
        if self.functionIsNamingExempt(node):
            return

        parent = getattr(node, "parent", None)
        if isinstance(parent, ast.ClassDef):
            if not re.match(CLASS_METHOD_NAME_PATTERN, node.name):
                self.violations.append(
                    (node.name, "Method name (action or domainAction)", node.lineno)
                )
            return

        if not isinstance(parent, ast.Module):
            return

        if not re.match(DOMAIN_ACTION_PATTERN, node.name):
            self.violations.append(
                (node.name, "Function name (domainAction)", node.lineno)
            )

    def functionIsNamingExempt(self, node) -> bool:
        """Return whether Python, a framework, or pytest owns the function name."""
        if self.framework == "textual" and _textualMethodName(node.name):
            self.exemptions.append(
                (node.name, node.lineno, "Textual action or event handler")
            )
            return True

        if node.name.startswith("__") and node.name.endswith("__"):
            return True

        if node.name in FUNCTION_NAME_EXCEPTIONS:
            return True

        if any(
            isinstance(item, ast.Name) and item.id == "property"
            for item in node.decorator_list
        ):
            return True

        parent = getattr(node, "parent", None)
        if isinstance(parent, ast.ClassDef):
            reason = _protocolReason(self.protocolBases.get(parent.name, []), node.name)
            if reason:
                self.exemptions.append((node.name, node.lineno, reason))
                return True
            if node.name in LOGGING_METHODS:
                return True
            if node.name in FRAMEWORK_METHOD_EXCEPTIONS:
                return True

        if not self.isTestFile:
            return False

        # Pytest fixture names are dependency-injection keys and commonly use
        # snake_case. Decorators may be @fixture, @pytest.fixture, or calls of
        # either form.
        if any(self.functionDecoratorIsFixture(item) for item in node.decorator_list):
            return True

        # Private helpers and non-test module helpers in test modules follow
        # normal Python helper conventions rather than production domainAction.
        if node.name.startswith("_"):
            return True
        if isinstance(getattr(node, "parent", None), ast.Module):
            return not node.name.startswith("test")

        return False

    def functionDecoratorIsFixture(self, decorator) -> bool:
        """Recognize common pytest fixture decorator forms."""
        if isinstance(decorator, ast.Call):
            decorator = decorator.func
        if isinstance(decorator, ast.Name):
            return decorator.id == "fixture"
        if isinstance(decorator, ast.Attribute):
            return decorator.attr == "fixture"
        return False

    def functionCheckSpacing(self, node) -> None:
        """Check that module-level functions have two preceding blank lines."""
        if not isinstance(getattr(node, "parent", None), ast.Module):
            return

        startLine = min([node.lineno, *(item.lineno for item in node.decorator_list)])
        if startLine <= 1:
            return

        precedingLines = self.lines[max(0, startLine - 3) : startLine - 1]
        blankLineCount = sum(not line.strip() for line in precedingLines)
        if blankLineCount < 2:
            self.violations.append(
                (
                    node.name,
                    "Function spacing (two blank lines before top-level def)",
                    node.lineno,
                )
            )

    ## logging

    def loggingCheckExpression(self, node) -> None:
        """Check project logging message formatting."""
        if not isinstance(node.value, ast.Call):
            return

        func = node.value.func
        if not isinstance(func, ast.Attribute):
            return

        if func.attr == "pack":
            self.packCalls += 1
            return

        if func.attr == "grid":
            self.gridCalls += 1
            return

        isLoggerCall = isinstance(func.value, ast.Name) and func.value.id == "logger"

        if not isLoggerCall:
            return

        if func.attr not in LOGGING_METHODS:
            return

        if not node.value.args:
            return

        messageNode = node.value.args[0]
        variableCount = len(node.value.args) - 1

        if variableCount > 0 and func.attr not in {"info", "value"}:
            self.violations.append(
                (
                    func.attr,
                    "Logging variables (only logger.info/logger.value accept variables)",
                    node.lineno,
                )
            )

        if func.attr == "value" and variableCount != 1:
            self.violations.append(
                (
                    "logger.value",
                    "Logging variables (logger.value requires exactly one variable)",
                    node.lineno,
                )
            )
        if func.attr == "info" and variableCount == 1:
            self.violations.append(
                (
                    "logger.info",
                    "Logging variables (use logger.value for a single variable)",
                    node.lineno,
                )
            )

        if func.attr == "value" and variableCount < 1:
            self.violations.append(
                (
                    "logger.value",
                    "Logging variables (logger.value requires a value argument)",
                    node.lineno,
                )
            )

        if not isinstance(messageNode, ast.Constant):
            return

        msg = messageNode.value
        if not isinstance(msg, str):
            return

        if "..." in msg:
            self.violations.append((msg, "Logging (ellipsis misuse)", node.lineno))

        normalised = _loggingWhitelistNormalise(msg)
        if func.attr in {"info", "warning"} and not normalised.islower():
            self.violations.append((msg, f"Logging ({func.attr})", node.lineno))

        elif func.attr == "error" and normalised != normalised.capitalize():
            self.violations.append((msg, "Logging (error)", node.lineno))

    ## spelling

    def spellingCheckExpression(self, node) -> None:
        """Check common spelling and capitalisation mistakes outside docstrings."""
        if not isinstance(node.value, ast.Constant):
            return

        parent = getattr(node, "parent", None)
        parentBody = getattr(parent, "body", None)
        if (
            isinstance(
                parent,
                (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef),
            )
            and bool(parentBody)
            and parentBody[0] is node
        ):
            return

        value = node.value.value
        if not isinstance(value, str):
            return

        icloudMatches = re.findall(r"\b[iI][cC]loud\b", value)
        for match in icloudMatches:
            if match != "iCloud":
                self.violations.append((match, "Spelling (iCloud)", node.lineno))

    ## widget

    def widgetCheckConstantName(self, varName: str, node, target) -> None:
        """Check module-level constants use uppercase names."""
        if not isinstance(node.value, (ast.Constant, ast.List, ast.Tuple)):
            return

        if not isinstance(target, ast.Name):
            return

        if not isinstance(getattr(node, "parent", None), ast.Module):
            return

        if varName.startswith("__") and varName.endswith("__"):
            return

        if not re.match(NAMING_RULES["Constant"], varName):
            self.violations.append((varName, "Constant", node.lineno))

    def widgetCheckHorizontalVerticalName(self, varName: str, node, target) -> None:
        """Check horizontal and vertical widget names use hrz/vrt prefixes."""
        del target

        if varName.startswith("horizontal"):
            suggested = "hrz" + varName[10:]
            self.violations.append(
                (varName, f'Horizontal widget (use "{suggested}" instead)', node.lineno)
            )

        elif varName.startswith("vertical"):
            suggested = "vrt" + varName[8:]
            self.violations.append(
                (varName, f'Vertical widget (use "{suggested}" instead)', node.lineno)
            )

    def widgetCheckName(self, varName: str, node) -> None:
        """Check framework-specific widget naming conventions."""
        if not isinstance(node.value, ast.Call):
            return

        # widgetCheckHorizontalVerticalName handles horizontal/vertical prefixes
        if varName.startswith("horizontal") or varName.startswith("vertical"):
            return

        widgetType = self.widgetGetType(node)
        if not widgetType:
            return

        if self.framework == "tkinter" and widgetType in WIDGET_CLASSES:
            pattern = NAMING_RULES[widgetType]
            if not re.match(pattern, varName):
                self.violations.append((varName, widgetType, node.lineno))

        elif self.framework == "qt" and widgetType == "QSpacerItem":
            self.widgetCheckQtSpacerName(varName, node)

        elif self.framework == "qt" and widgetType in QT_WIDGET_TYPES:
            if not nameIsCamelCase(varName):
                self.violations.append(
                    (varName, f"Qt {widgetType} (camelCase)", node.lineno)
                )

    def widgetCheckQtSpacerName(self, varName: str, node) -> None:
        """Check Qt spacer variables use hrz/vrt prefixes."""
        isHorizontal = varName.startswith("horizontal")
        isVertical = varName.startswith("vertical")

        if not (isHorizontal or isVertical):
            return

        expectedPrefix = "hrz" if isHorizontal else "vrt"
        oldPrefix = "horizontal" if isHorizontal else "vertical"
        suggestedName = expectedPrefix + varName[len(oldPrefix) :]

        self.violations.append(
            (
                varName,
                f"Qt horizontal/vertical widget (use {expectedPrefix} prefix, e.g., {suggestedName})",
                node.lineno,
            )
        )

    def widgetGetType(self, node) -> str | None:
        """Return the widget type from an assignment call."""
        try:
            if isinstance(node.value.func, ast.Attribute):
                return node.value.func.attr

            if isinstance(node.value.func, ast.Name):
                return node.value.func.id

        except AttributeError:
            return None

        return None


## log section structure


def _sectionCallName(statement: ast.stmt) -> str:
    """Identify conventional logging calls without inspecting strings or comments."""
    if not isinstance(statement, ast.Expr) or not isinstance(statement.value, ast.Call):
        return ""
    function = statement.value.func
    if isinstance(function, ast.Name):
        return function.id
    if isinstance(function, ast.Attribute) and isinstance(function.value, ast.Name):
        if function.value.id == "logger":
            return "logger." + function.attr
        if function.value.id == "logUtils":
            return function.attr
    return ""


def _sectionSummaryCheck(
    body: list[ast.stmt], marked: bool = False, firstLog: tuple | None = None
) -> list:
    """Require a separator before summary logging, including conditional endings."""
    findings = []
    for statement in body:
        name = _sectionCallName(statement)
        if name == "line":
            marked = True
        elif name == "logger.done":
            summaryMarked, summaryLine = firstLog or (marked, statement.lineno)
            if not summaryMarked:
                findings.append(
                    (
                        "line",
                        "LOG-SEC-003: call line() before summary output",
                        summaryLine,
                    )
                )
        elif name.startswith("logger."):
            # Remember the first summary count, so a separator placed only before
            # done() cannot hide missing separation before the counts.
            if firstLog is None:
                firstLog = (marked, statement.lineno)
        elif isinstance(statement, ast.If):
            findings.extend(_sectionSummaryCheck(statement.body, marked, firstLog))
            findings.extend(_sectionSummaryCheck(statement.orelse, marked, firstLog))
            # Logging-only completion branches do not consume the separator
            # before a following success summary; work in a branch does.
            if any(
                not isinstance(item, (ast.Return, ast.Pass))
                and not _sectionCallName(item).startswith("logger.")
                for item in [*statement.body, *statement.orelse]
            ):
                marked = False
                firstLog = None
        elif isinstance(statement, (ast.Return, ast.Pass)):
            continue
        elif isinstance(statement, (ast.Assign, ast.AnnAssign)) and not any(
            isinstance(item, ast.Call) for item in ast.walk(statement)
        ):
            # Pure summary calculations do not produce intervening output.
            continue
        else:
            marked = False
            firstLog = None
    return findings


def _bodyContainsLaunch(body: list[ast.stmt]) -> bool:
    """Return whether this body, including its branches, launches an application."""
    return any(_statementLaunches(item) for item in body)


def _callIsInteractiveLaunch(call: ast.Call) -> bool:
    """Return whether this call hands the terminal or window to an application."""
    func = call.func
    if isinstance(func, ast.Name) and func.id == "interactiveEntry":
        return True
    if not isinstance(func, ast.Attribute):
        return False
    if func.attr in {"interactiveEntry", "exec", "exec_"}:
        return True
    # Something().run() constructs the application. A module call such as
    # asyncio.run stays a command-line call.
    return func.attr == "run" and isinstance(func.value, ast.Call)


def _cliRegionCheck(body: list[ast.stmt]) -> list:
    """Apply the run-separator rules to one command-line region."""
    # A dispatcher delegating all output has no header of its own.
    header = next(
        (
            i
            for i, item in enumerate(body)
            if _sectionCallName(item).startswith("logger.")
        ),
        None,
    )
    if header is None:
        return []
    findings = []
    if not any(_sectionCallName(item) == "runStart" for item in body[:header]):
        findings.append(
            (
                "runStart",
                "LOG-SEC-001: call runStart() before the application header",
                body[header].lineno,
            )
        )
    end = header + 1
    while (
        end < len(body)
        and _sectionCallName(body[end]).startswith("logger.")
        and _sectionCallName(body[end]) != "logger.done"
    ):
        end += 1
    if end == len(body) or _sectionCallName(body[end]) != "line":
        findings.append(
            (
                "line",
                "LOG-SEC-002: call line() immediately after the application header",
                body[end - 1].lineno,
            )
        )
    # Do not let the header separator satisfy a later summary after work.
    findings.extend(_sectionSummaryCheck(body[end:]))
    return findings


def _interactiveEntryCheck(body: list[ast.stmt]) -> list:
    """Skip separators on the region that launches an application.

    A branch that logs, and whose alternative launches, keeps the command-line
    rules. A summary branch after the launch stays with the interactive region.
    """
    findings = []
    for index, statement in enumerate(body):
        if not isinstance(statement, ast.If):
            continue
        branches = (
            (statement.body, statement.orelse),
            (statement.orelse, statement.body),
        )
        restLaunches = _bodyContainsLaunch(body[index + 1 :])
        for branch, other in branches:
            if _bodyContainsLaunch(branch):
                findings.extend(_interactiveEntryCheck(branch))
            elif _regionLogs(branch) and (_bodyContainsLaunch(other) or restLaunches):
                findings.extend(_cliRegionCheck(branch))
    straight = [item for item in body if not isinstance(item, ast.If)]
    launchInBranch = any(
        _bodyContainsLaunch(item.body) or _bodyContainsLaunch(item.orelse)
        for item in body
        if isinstance(item, ast.If)
    )
    if _regionLogs(straight) and not _bodyContainsLaunch(straight) and launchInBranch:
        findings.extend(_cliRegionCheck(straight))
    return findings


def _regionLogs(body: list[ast.stmt]) -> bool:
    """Return whether this region emits a logger call of its own."""
    return any(_sectionCallName(item).startswith("logger.") for item in body)


def _statementLaunches(statement: ast.stmt) -> bool:
    """Return whether this statement launches an application, ignoring nested defs."""
    if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return False
    pending = list(ast.iter_child_nodes(statement))
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(node, ast.Call) and _callIsInteractiveLaunch(node):
            return True
        pending.extend(ast.iter_child_nodes(node))
    return False


def loggingSectionsCheck(tree: ast.Module, isTestFile: bool = False) -> list:
    """Check conventional Python entry-point headers and final logging summaries.

    Scope is main(), functions establishing application context, and inline
    __main__ guards. Helpers and tests do not own application run boundaries.
    A region that launches an interactive application does not need run
    separators. A command-line branch in the same entry point still does.
    """
    if isTestFile:
        return []
    findings = []
    bodies = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name == "main" or any(
                _sectionCallName(item) == "setApplication" for item in node.body
            ):
                bodies.append(node.body)
        elif isinstance(node, ast.If) and isinstance(node.test, ast.Compare):
            if isinstance(node.test.left, ast.Name) and node.test.left.id == "__name__":
                bodies.append(node.body)

    for body in bodies:
        if _bodyContainsLaunch(body):
            findings.extend(_interactiveEntryCheck(body))
        else:
            findings.extend(_cliRegionCheck(body))
    return findings


## file


def fileAnalyse(
    filepath: str,
) -> tuple[list[tuple[str, str, int]], list[tuple[str, int, str]]]:
    """Check one Python file and return violations and naming exemptions."""
    with open(filepath, "r", encoding="utf-8") as file:
        text = file.read()

    framework = frameworkDetect(text)

    lines = text.splitlines()
    tree = ast.parse(text, filename=filepath)
    astAnnotateParents(tree)
    protocolBases = _protocolBasesResolve(tree, _protocolImports(tree))

    filename = os.path.basename(filepath)
    isTestFile = filename.startswith("test_") or "tests" in os.path.normpath(
        filepath
    ).split(os.sep)
    visitor = GuiNamingVisitor(
        lines,
        framework=framework,
        isTestFile=isTestFile,
        protocolBases=protocolBases,
    )
    visitor.violations.extend(testFileCheck(filepath))

    visitor.visit(tree)
    visitor.violations.extend(loggingSectionsCheck(tree, isTestFile))
    visitor.violations.extend(listEditingCheck(tree, text))

    if framework == "tkinter" and visitor.gridCalls > 0 and visitor.packCalls == 0:
        visitor.violations.append(("layout", "Use 'pack()' instead of 'grid()'", 0))

    return visitor.violations, visitor.exemptions


_LIST_WIDGETS = {"DataTable", "ListView"}
_LIST_EXCEPTION = re.compile(r"#\s*ompr-list-edit:\s*exception\b")


def _exprName(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ""


def _classIsScreen(node: ast.ClassDef) -> bool:
    """Return whether a class is a Textual Screen, including ModalScreen."""
    return any(
        (name := _exprName(base)) == "Screen" or name.endswith("Screen")
        for base in node.bases
    )


def _classUsesList(node: ast.ClassDef) -> bool:
    """Return whether the class builds a DataTable or ListView."""
    for child in ast.walk(node):
        if isinstance(child, ast.Call) and _exprName(child.func) in _LIST_WIDGETS:
            return True
        if (
            isinstance(child, ast.Name)
            and child.id in _LIST_WIDGETS
            and isinstance(child.ctx, ast.Load)
        ):
            return True
    return False


def _bindingsPresent(node: ast.ClassDef) -> bool:
    """Return whether the class declares at least one key binding.

    A non-literal BINDINGS value is treated as present. An empty list is not.
    """
    for child in node.body:
        value = None
        target = ""
        if isinstance(child, ast.Assign) and len(child.targets) == 1:
            target = _exprName(child.targets[0])
            value = child.value
        elif isinstance(child, ast.AnnAssign):
            target = _exprName(child.target)
            value = child.value
        if target != "BINDINGS" or value is None:
            continue
        if isinstance(value, (ast.List, ast.Tuple)):
            return len(value.elts) > 0
        return True
    return False


def listEditingCheck(tree: ast.AST, text: str) -> list[tuple[str, str, int]]:
    """UI-001: a Textual list screen needs key bindings or an exception comment."""
    lines = text.splitlines()
    findings = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef) or not _classIsScreen(node):
            continue
        if not _classUsesList(node) or _bindingsPresent(node):
            continue
        start = max(node.lineno - 1, 0)
        end = node.end_lineno or node.lineno
        if _LIST_EXCEPTION.search("\n".join(lines[start:end])):
            continue
        findings.append((node.name, "UI-001", node.lineno))
    return findings


def fileCheck(filepath: str) -> list[tuple[str, str, int]]:
    """Check one Python file and return lint violations."""
    violations, _exemptions = fileAnalyse(filepath)
    return violations


## test file naming


def testFileCheck(filepath: str) -> list[tuple[str, str, int]]:
    """Check test file naming convention."""
    filename = os.path.basename(filepath)

    if filename.startswith("test_"):
        namePart = filename[5:].split(".")[0]
        if not re.fullmatch(r"[a-z][A-Za-z0-9]*", namePart):
            return [
                (
                    filename,
                    "Test file naming (test_camelCaseName.py)",
                    0,
                )
            ]

    return []


## lint


def lintFile(filepath: str) -> None:
    """Lint a single Python file."""
    print(f"\nLinting: {filepath}")
    line()

    try:
        violations = fileCheck(filepath)
        reportViolations(filepath, violations)
    except FileNotFoundError:
        print(f"  Error: File '{filepath}' does not exist.")
    except Exception as exc:
        print(f"  Error: Failed to lint file: {exc}")


def lintGuiNaming(directory: str) -> None:
    """Lint all Python files below a directory."""
    print(f"\nChecking GUI naming in: {directory}")
    line()

    ignoredDirectories = {
        ".git",
        ".pytest_cache",
        ".ruff_cache",
        ".venv",
        "__pycache__",
        "build",
        "dist",
        "output",
    }
    for root, directories, files in os.walk(directory):
        directories[:] = [
            item for item in directories if item not in ignoredDirectories
        ]
        for filename in files:
            if filename.endswith(".py"):
                path = os.path.join(root, filename)
                violations = fileCheck(path)
                reportViolations(filename, violations)


## report

_RULE_DESCRIPTIONS = (
    ("Class", "NAM-001", "class '{name}' should be PascalCase"),
    (
        "Method name (action or domainAction)",
        "NAM-002",
        "method '{name}' should be action or domainAction camelCase",
    ),
    (
        "Function name (domainAction)",
        "NAM-003",
        "function '{name}' should be domainAction camelCase",
    ),
    ("Constant", "NAM-004", "module constant '{name}' should be UPPER_CASE"),
    (
        "Function spacing (two blank lines before top-level def)",
        "FMT-001",
        "top-level def '{name}' needs two blank lines before it",
    ),
    (
        "Logging variables (only logger.info/logger.value accept variables)",
        "LOG-VAR-001",
        "logger.{name} does not accept variables; use logger.info or logger.value",
    ),
    (
        "Logging variables (logger.value requires exactly one variable)",
        "LOG-VAR-002",
        "logger.value requires exactly one variable",
    ),
    (
        "Logging variables (use logger.value for a single variable)",
        "LOG-VAR-003",
        "use logger.value instead of logger.info for a single variable",
    ),
    (
        "Logging variables (logger.value requires a value argument)",
        "LOG-VAR-004",
        "logger.value requires a value argument",
    ),
    (
        "Logging (ellipsis misuse)",
        "LOG-MSG-001",
        "logging message uses '...': {quoted}",
    ),
    (
        "Logging (info)",
        "LOG-CASE-001",
        "logger.info message should be lowercase: {quoted}",
    ),
    (
        "Logging (warning)",
        "LOG-CASE-002",
        "logger.warning message should be lowercase: {quoted}",
    ),
    (
        "Logging (error)",
        "LOG-CASE-003",
        "logger.error message should be sentence case: {quoted}",
    ),
    ("Spelling (iCloud)", "SPL-001", "'{name}' should be spelled 'iCloud'"),
    (
        "Test file naming (test_camelCaseName.py)",
        "TST-001",
        "test file '{name}' should be named test_camelCaseName.py",
    ),
    ("Use 'pack()' instead of 'grid()'", "GUI-005", "use pack() instead of grid()"),
    (
        "UI-001",
        "UI-001",
        "Textual list or table screen '{name}' defines no key bindings",
    ),
)
_RULE_DESCRIPTION_MAP = {
    rule: (ruleId, text) for rule, ruleId, text in _RULE_DESCRIPTIONS
}
_QUOTED_MESSAGE_LIMIT = 60


def _findingQuote(name: str) -> str:
    """Quote a finding subject, shortening long logging messages."""
    if len(name) > _QUOTED_MESSAGE_LIMIT:
        name = name[: _QUOTED_MESSAGE_LIMIT - 3] + "..."
    return f"'{name}'"


def findingDescribe(name: str, ruleType: str) -> tuple[str, str]:
    """Return the stable rule identifier and rule-specific message for a finding."""
    if ruleType.startswith("LOG-SEC-") and ":" in ruleType:
        ruleId, message = ruleType.split(":", 1)
        return ruleId, message.strip()

    if ruleType in _RULE_DESCRIPTION_MAP:
        ruleId, text = _RULE_DESCRIPTION_MAP[ruleType]
        return ruleId, text.format(name=name, quoted=_findingQuote(name))

    if ruleType in NAMING_RULES:
        return (
            "GUI-001",
            f"{ruleType} widget '{name}' should match {NAMING_RULES[ruleType]}",
        )

    if ruleType.startswith(("Horizontal widget", "Vertical widget")):
        hint = ruleType[ruleType.find("(") + 1 : ruleType.rfind(")")]
        return "GUI-002", f"widget '{name}': {hint}"

    if ruleType.startswith("Qt horizontal/vertical widget"):
        hint = ruleType[ruleType.find("(") + 1 : ruleType.rfind(")")]
        return "GUI-004", f"Qt spacer '{name}': {hint}"

    if ruleType.startswith("Qt ") and ruleType.endswith("(camelCase)"):
        widgetType = ruleType[3 : -len(" (camelCase)")]
        return "GUI-003", f"Qt {widgetType} variable '{name}' should be camelCase"

    return "LINT-000", f"{ruleType}: {_findingQuote(name)}"


def reportViolations(label: str, violations: list[tuple[str, str, int]]) -> None:
    """Print lint violations for a file or OK when none exist."""
    if not violations:
        print(f"{label}: OK")
        return

    print(f"\n{label}:")
    for name, ruleType, lineno in violations:
        print(f"  Line {lineno}: '{name}' should follow naming rule for {ruleType}.")


## main

if __name__ == "__main__":
    import sys

    setApplication("guiNamingLinter")
    runStart()
    if len(sys.argv) > 1:
        lintFile(sys.argv[1])
    else:
        print("Usage: python guiNamingLinter.py <script.py>")
