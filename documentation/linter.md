# OMP linter

## Invocation

The installed `myProjects` package is the single source of truth for
linting. From any managed project, run:

```bash
runLinter
```

Pass a file or directory only when a narrower target is required. Managed
projects do not carry private copies of `runLinter.py` or
`guiNamingLinter.py`; updating the installed OMP package updates linter
behaviour for every project that uses it.

## Output and exit status

`runLinter` reports in the style of pytest. After the version header it prints
the root directory and targets, then one line per linted file marked `PASSED`
or `FAILED`, then each finding on its own line:

```text
myProjects/manageProject.py:375: LOG-CASE-001 logger.info message should be lowercase: '...'
```

Paths are relative to the directory `runLinter` was run from, so terminals and
editors can open the location directly. Each finding carries a stable rule
identifier, for example `NAM-003` for module function names or `LOG-SEC-002`
for a missing separator after an application header. A closing line
summarises the run:

```text
==================== 4 findings in 2 files, 23 files passed in 0.41s ====================
```

The exit status follows pytest conventions:

| Status | Meaning |
| --- | --- |
| `0` | Every linted file passed. |
| `1` | One or more findings were reported. |
| `2` | Invalid invocation, or a supplied target is missing, unreadable or not a Python file or directory. |
| `5` | No Python files were found to lint. |

A target error takes precedence over findings. A file that cannot be parsed is
reported as a `LINT-001` finding rather than stopping the run.
`runLinter --markup` keeps the markdownlint output and exit status.

## Naming rules

Module-level functions use `domainAction` camelCase. Digits may be part of the
domain before the action boundary, so names such as `_mp4BoxIterate` and
`_mp4MvhdCreationRead` are valid. Class methods may use action-only camelCase.
Nested/local helpers remain exempt from the module-level `domainAction` rule.

External frameworks and protocols may dictate method names. Such names are
exempt only when dispatch depends on their exact spelling. Textual is
recognised explicitly: in files importing `textual`, `action_*` action handlers
and `on_*` event/message handlers are accepted. This includes methods such as
`action_policy_positive`, `action_sender_edit`, `on_button_pressed`,
`on_click`, and `on_input_changed`.

Other exemptions come from a fixed table. A method is accepted only when the
class inherits that base from that module. The linter reads the import; it does
not import the base. A project class with the same name, or a snake_case method
that is not in the table, is still reported.

| Base | Module | Accepted methods |
| --- | --- | --- |
| `HTMLParser` | `html.parser` | `handle_starttag`, `handle_endtag`, `handle_data` |
| `BaseHTTPRequestHandler` | `http.server` | `do_GET`, `do_HEAD`, `do_POST`, `do_PUT`, `do_DELETE`, `do_OPTIONS`, `do_PATCH`, `do_CONNECT`, `do_TRACE` |
| `TestCase` | `unittest` | `setUp`, `tearDown`, `setUpClass`, `tearDownClass` |
| `Handler` | `logging` | `emit` |
| `NodeVisitor` | `ast` | `visit_*` |
| `JSONEncoder` | `json` | `default` |

`runLinter --verbose` prints each accepted method and the reason, for example
`external base HTMLParser` or `Textual action or event handler`. Arbitrary
snake_case project methods remain invalid.

## List editing screens

`UI-001` reports a Textual `Screen` that builds a `DataTable` or `ListView`
and defines no key bindings. An empty `BINDINGS` list is the same as none.
The comment `# ompr-list-edit: exception` on that class records a deliberate
specialised interface. Layout, wording and button sizing stay in the list
editing guide and are not lint findings.

## PHP and HTML formatting

Python stays on Black and Ruff. A repository that tracks `.php` or `.html`
also receives PHP CS Fixer and js-beautify. The HTML hook is installed before
the PHP hook. Versions in that hook are read from the installed tools.
`manageProject check` reports a missing `php`, `php-cs-fixer` or
`js-beautify` and does not install the tool or edit sources. A Python-only
project and a WoW addon receive neither formatter.

A bulk format belongs in its own commit. Record that commit in the
project-owned file `.git-blame-ignore-revs`.

## Interactive entry points

`LOG-SEC-001`, `LOG-SEC-002` and `LOG-SEC-003` apply to command-line entry
points. A region that hands the screen to an application does not need
`runStart()` or `line()`. The linter treats these calls as that hand-off:

- `Something().run()`, such as `MainWindow().run()`
- `.exec()` or `.exec_()` on a Qt application
- `interactiveEntry()` or `logUtils.interactiveEntry()`

`name.run()`, including `asyncio.run()`, is not a hand-off. In a function that
does both, the command-line branch keeps the separator rules and the
interactive branch does not. Header and summary logging can stay on the
interactive path. Helpers that do not own the entry point are not checked.

Qt widget and layout variables use camelCase like every other project name, for
example `saveButton` or `_mainLayout`; anything else, such as `save_button`, is
reported as `GUI-003`. Tkinter widgets keep their type-prefix rules.

## Logging case exceptions

`logger.info` and `logger.warning` messages remain lowercase, and
`logger.error` messages remain sentence case. Approved product/proper-name
tokens may retain their spelling without weakening the rest of the message.
The centrally maintained approved set is:

- `API`
- `DJI`
- `Firefox`
- `GoPro`
- `Grok`
- `IDs`
- `MCM`
- `SQLite`
- `TV`
- `TVDB`
- `X.ai`
- `XML`

Mixed-case tokens outside that list are still reported. Additions therefore
require an explicit OMP change and regression test rather than silently
relaxing the casing rule.

## Migration from project-local linters

`manageProject check` reports `COPY-001` while `tests/runLinter.py` or
`tests/guiNamingLinter.py` exists. `manageProject update` previews the
removal. `manageProject update -y` removes the file when it is an unmodified
copy of the installed linter, or a script whose only purpose is to call
`myProjects.runLinter` or `myProjects.guiNamingLinter`.
A project-owned script is left unchanged. Check and update both name it as
project-owned, and `COPY-001` stays until that file is removed. A second
update leaves the removed copies absent.
