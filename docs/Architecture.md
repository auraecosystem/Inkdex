# How it works (/docs/inkdex/concepts/how-it-works)



`inkdex index` turns a repository into an index in four steps. You never run them one by one; this page is here so the rest of the docs make sense.

<Mermaid
  chart="flowchart LR
  A[&#x22;1. Walk<br/>list the files,<br/>skip ignored ones&#x22;] --> B[&#x22;2. Read<br/>parse each file:<br/>symbols, calls, imports&#x22;]
  B --> C[&#x22;3. Connect<br/>resolve each call<br/>to the function it runs&#x22;]
  C --> D[&#x22;4. Security<br/>entry points, sources,<br/>sinks, flows, facts&#x22;]
  D --> E[(&#x22;.inkdex/<br/>one snapshot&#x22;)]"
/>

## 1. Walk [#1-walk]

inkdex lists the files of the repository. It skips what `.gitignore` and `.inkdexignore` list, the usual build and dependency folders (`node_modules/`, `dist/`, `vendor/`…), files larger than 5 MB, and languages you turned off. It also notes which files are **tests**, **generated**, **vendored** or **minified**: they are indexed, but security tools leave them out.

## 2. Read [#2-read]

Each file in a [supported language](/docs/inkdex/reference/languages) is parsed. inkdex records its **symbols** (functions, methods, classes, their parameters and their size), its **imports**, every **call** it makes, and its string literals (SQL, URLs, paths). Manifests and lockfiles (`package.json`, `Cargo.lock`, `pyproject.toml`…) give the **dependencies**; GitHub Actions workflows are read too.

## 3. Connect [#3-connect]

A call is only text until inkdex knows which function it runs. `db.find_user(id)` in `routes.py` becomes "calls `app.db.find_user`, defined in `app/db.py`", across files, imports, classes and methods. A call that cannot be connected is kept, with the reason (`inkdex callees` shows it): an index never hides what it could not resolve.

## 4. Security [#4-security]

With the calls connected, inkdex records the security facts: the **entry points** of the application and their authentication, the **sources** where outside data enters, the **sinks** where data has an effect, the **sanitizers** that protect a sink, and the **flows** from sources to sinks across functions and files. Other facts need no flow: a secret in a literal, a weak hash, TLS verification turned off. See [Security facts](/docs/inkdex/concepts/security-facts).

## Only what changed [#only-what-changed]

The index remembers the content of every file it read. The next `inkdex index` reads every file again but extracts only the ones whose content changed, then connects again only what those changes affect. On a large repository, a first run takes from seconds to minutes; the next ones usually take seconds.

```bash
inkdex index            # first run: everything
inkdex index            # nothing changed: almost instant
inkdex index --full     # read every file again from scratch
inkdex watch            # keep the index up to date while you edit
```

Updating inkdex never forces you to rebuild: the next `inkdex index` re-reads only what the new version reads differently.

## What inkdex is not [#what-inkdex-is-not]

inkdex **states facts**: "this route has no authentication marker", "this parameter reaches `cursor.execute` with nothing on the way that escapes it". It does not decide that something is a vulnerability. That is the job of [inkdex-vuln](/docs/inkdex-vuln), which reads those facts and reports findings with a severity.
