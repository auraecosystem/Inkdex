# Inkdex 2.0

**Independent, local-first code intelligence and security indexing.** Inkdex builds a searchable SQLite index of source repositories: symbols, calls, imports, dependencies and security evidence. It is designed to provide deterministic evidence that LMLM and other reasoning systems can consume without treating model-generated guesses as static-analysis facts.

> Maintained by Seriki Walter Yakub · Aura Ecosystem · Experimental

## What it does

- Incremental repository indexing using SHA-256 content fingerprints.
- Python AST extraction for classes, functions, imports and calls; heuristic extraction for JavaScript/TypeScript, Go, Rust, Java/Kotlin, PHP/C#, Solidity and Vyper.
- Searchable symbol/call inventory and best-effort call resolution.
- Dependency manifest extraction.
- Evidence-based security pattern detection, including selected Solidity hazards.
- Local read-only JSON API.
- Source code and index remain on the machine being analyzed.

## Install and run

```bash
python -m pip install .
inkdex index
inkdex status
inkdex search authenticate
inkdex callers app.db.find_user
inkdex deps --json
inkdex sec --json
inkdex web3 --json
inkdex api --host 127.0.0.1 --port 8765
```

The index is stored at `.inkdex/index.sqlite3`. Use `inkdex index --full` to re-extract all supported files.

## Architecture

```text
Repository -> Safe walker -> Language extractors -> SQLite evidence index
                                      |                    |
                                      v                    +-- symbols / calls / imports
                                Security rules              +-- dependencies
                                      |                    +-- security facts
                                      v
                              Evidence records -> CLI / local JSON API -> LMLM / BrainAI
```

## Design principles

1. Local-first: no telemetry, hosted licensing, network callbacks or external runtime services.
2. Evidence before inference: findings include a file and line.
3. Incremental: unchanged files are not re-extracted.
4. Conservative: heuristic matches are review signals, not vulnerability verdicts.
5. Auditable: SQLite index and JSON output are inspectable.

## Scope and limitations

This is the initial 2.0 engine foundation, not yet a complete enterprise SAST/SCA product. Python uses AST parsing; other languages use conservative lexical heuristics. Call resolution is best-effort. Full interprocedural taint analysis, grammar-backed multi-language parsing, CVE intelligence, SARIF, richer lockfile support and deeper Web3 checks remain future milestones. No scanner can prove absence of vulnerabilities.

See [Independent Engine](docs/INDEPENDENT-ENGINE.md) and [Architecture](docs/Architecture.md). Historical installer and licensing documents are retained for migration reference; the 2.0 engine does not invoke them.
