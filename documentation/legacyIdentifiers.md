# Legacy identifiers

## Purpose

A persisted identifier keeps its existing spelling when changing it would
break stored data or an external consumer. Each exception is one entry in
the project register. New names the project defines still follow the naming
standard.

## Register

Keep the register at
[project/legacyIdentifiers.md](../project/legacyIdentifiers.md). Onboarding
leaves an existing register unchanged and adds this file only when it is
missing.

One exception is one third-level heading. The heading text is the identifier.
The entry names the interfaces, the migration requirement or ADR, and the
condition for deleting the exception:

### example_field

- Identifier: `example_field`
- Interfaces: the column, file or API field that still uses this spelling
- Migration: the requirement or ADR that owns the change, or none
- Remove when: every reader uses the canonical key and the backup window has closed

Check rule `ID-001` fails when a Python comment marks an identifier that has
no complete entry. A complete entry contains the labels `Interfaces`,
`Migration` and `Remove when`.

```python
# ompr-legacy-id: example_field
value = record["example_field"]
```

The comment does not exempt a new project-defined name from the linter.

## Reading and writing

Read a record with `identifierPrefer`. When the canonical key and the legacy
key are both present, the canonical value is used. When only the legacy key
is present, that value is returned. A new write uses `identifierEmit`, which
stores the new value at the canonical key and omits the legacy key. Other
keys are copied.

```python
from myProjects.identifierPrefer import identifierEmit, identifierPrefer

value = identifierPrefer(record, "exampleField", "example_field")
record = identifierEmit(record, "exampleField", "example_field", value)
```

## Migration

`identifierMigrate` copies the JSON document to a backup, then adds the
canonical key when it is missing. The copied value is the legacy value. An
existing canonical value is left as it is. The legacy key stays in the
document. Do not rename a persisted field only to satisfy a linter, and do
not delete the legacy key until the register's removal condition is true.

If the migration raises, the backup is copied back over the document before
the error propagates. After that restore, both keys are readable again.
Validate the result, then remove the backup. The framework does not modify a
production database. The project runs this migration on its own copy.
