# Inkdex 2.0 — Independent engine

Inkdex 2.0 is an independent, local-first implementation maintained in this repository. It does not require a hosted license service, telemetry endpoint, external package repository, or third-party runtime. The engine uses Python's standard library; installation through pip uses the normal Python build toolchain.

## Current implementation

- Safe repository traversal: symlinks are not followed; common generated/vendor directories and ignore files are honored; files are size-capped.
- Incremental SHA-256 file tracking in a local SQLite database at `.inkdex/index.sqlite3`.
- Python AST extraction for classes, functions, imports and calls.
- Heuristic extraction for JavaScript/TypeScript, Go, Rust, Java/Kotlin, PHP/C#, Solidity and Vyper.
- Dependency manifest extraction for requirements.txt, package.json, pyproject.toml and Go/Cargo manifests.
- Evidence-based security fact rules for common hard-coded secrets, weak hashes, disabled TLS verification, dynamic SQL/exec, path handling and selected Solidity hazards.
- Symbol search, call lookup, dependency/fact reports and a read-only local JSON HTTP API.

## CLI

```bash
python -m pip install .
inkdex index
inkdex status
inkdex search user
inkdex callers app.db.find_user
inkdex deps --json
inkdex sec --json
inkdex web3 --json
inkdex api --host 127.0.0.1 --port 8765
```

Use `inkdex index --full` to rebuild extracted facts. The index is local and should generally be excluded from source control if it contains repository metadata.

## Analysis guarantees and limits

Inkdex records static evidence. A matching rule is a review signal, not proof of exploitability. Generic-language parsing is heuristic, call resolution is best-effort, and the current flow analysis does not claim interprocedural taint proof. No result means only that the current rules did not match; it is not a security certification.

The next engineering milestones are grammar-backed parsers, import-aware symbol resolution, parameter-sensitive interprocedural data-flow, SARIF output, robust manifest/lockfile support, richer Solidity analysis, and regression fixtures per language.
