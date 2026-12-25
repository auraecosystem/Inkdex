# SBOM, workflows and drift (/docs/inkdex/guides/supply-chain)



## SBOM [#sbom]

`inkdex sbom` prints a CycloneDX 1.6 SBOM (JSON) of the dependencies the index found in your manifests and lockfiles, direct and transitive.

```bash
inkdex sbom > sbom.cdx.json
inkdex sbom --at v3.0.0 > v3.cdx.json      # an indexed commit (inkdex index --commit v3.0.0 first)
```

* One component per package and version, with its [purl](https://github.com/package-url/purl-spec) (`pkg:pypi/…`, `pkg:npm/…`, `pkg:cargo/…`, `pkg:githubactions/…`). Dependencies on a local path are left out; git and URL sources have no purl.
* `scope` is `required` for runtime dependencies, `optional` for the others (development, tests, build).
* inkdex adds what it knows as `inkdex:*` properties: whether the dependency is direct, its scope, its registry, the manifests declaring it.
* No timestamp and no serial number: the SBOM of a commit is the same bytes every time you produce it, so you can commit it, sign it or compare it with `diff`.

The SBOM of a commit holds the versions its own lockfiles locked, not today's.

### What changed between two revisions [#what-changed-between-two-revisions]

```bash
inkdex sbom diff v3.0.0 HEAD
```

```text
+ npm left-pad 1.3.0
- pypi requests 2.31.0
~ cargo serde 1.0.197 -> 1.0.210
1 added, 1 removed, 1 changed
```

Packages added (`+`), removed (`-`) or at other versions (`~`), transitive ones included. Each side is a ref, a sha or `worktree`, and must be indexed. It exits `0` when something changed, `1` when nothing did. `--json` gives the same as one document.

`inkdex diff A B --deps` shows the direct dependencies per manifest instead.

## GitHub Actions workflows [#github-actions-workflows]

The workflows in `.github/workflows/` (at the root of the repository, the ones GitHub runs) and the `action.yml` files of your own actions are indexed with the code. inkdex records what runs, on which input and with which rights:

| Category                | Fact                                                                                                                                            |
| ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `ci.action_unpinned`    | An action used by tag or branch, not by commit sha: the code that runs can change without a commit here.                                        |
| `ci.trigger`            | A privileged trigger (`pull_request_target`, `workflow_run`, `issue_comment`): runs with the repository's secrets on an event anyone can cause. |
| `ci.checkout_untrusted` | A privileged workflow checking out the pull request's code.                                                                                     |
| `ci.expr_injection`     | A `${{ }}` expression whose text an outsider chose (an issue title, a branch name, a comment) inside a `run:` script or a `github-script`.      |
| `ci.permissions`        | No `permissions:` (the token gets the repository's defaults), or `write-all`.                                                                   |
| `ci.credentials`        | `actions/checkout` keeping the token in the git config.                                                                                         |
| `ci.secrets`            | `secrets: inherit`, or a secret passed to a third-party action.                                                                                 |
| `ci.runner`             | A self-hosted runner for pull requests (code anyone can propose runs on your machine).                                                          |
| `ci.download_exec`      | A script downloaded and run in one step (`curl … \| sh`).                                                                                       |
| `ci.commands`           | Deprecated unsafe workflow commands turned back on.                                                                                             |

```bash
inkdex sec dangerous --category 'ci.*'
inkdex sec dangerous --category 'ci.*' --sarif > workflows.sarif
```

`sec dangerous` lists every category above but `ci.trigger`: a privileged trigger alone is a setting of the workflow, not a dangerous use. It shows through what it enables (`ci.checkout_untrusted`) and in `drift`.

The actions a workflow or an action uses are dependencies too, at the ref written (`actions/checkout@v4`, or a sha): they appear in `inkdex deps list`, in the SBOM as `pkg:githubactions/…`, and in `inkdex sbom diff`.

## Drift [#drift]

`inkdex drift` reads each indexed commit against its first parent, and against the commits before it, and lists what a reviewer of the history would want to see. Facts, never a score.

```bash
inkdex index --commit v3.0.0                       # drift only reads indexed commits:
inkdex index --range v3.0.0..HEAD --first-parent   # the base, then the commits after it
inkdex drift --range v3.0.0..HEAD
inkdex drift                                       # every indexed commit
```

```text
3f2a9c1e07  drift.auth_removed           app/admin.py:42  Jane Doe <jane@example.com>  simplify admin routes
8b41d0aa93  drift.lockfile_only          package-lock.json  Sam Roe <sam@example.com>  update deps
2 facts in 14 commits
```

Each line: the commit, the fact, where, the author, the commit's subject.

| Fact                         | What it says                                                                                                                                                                                                                                                                                                        |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `drift.auth_removed`         | An entry point lost an authentication or authorization marker.                                                                                                                                                                                                                                                      |
| `drift.sanitizer_removed`    | A data flow lost the sanitizer it went through.                                                                                                                                                                                                                                                                     |
| `drift.secret_added`         | A secret in a literal, outside tests.                                                                                                                                                                                                                                                                               |
| `drift.ci_changed`           | A workflow fact added (a privileged trigger, an unpinned action…).                                                                                                                                                                                                                                                  |
| `drift.sink_untested`        | A sink or a dangerous call added, with no test file changed in the commit.                                                                                                                                                                                                                                          |
| `drift.eval_added`           | Code evaluated from a value added.                                                                                                                                                                                                                                                                                  |
| `drift.new_author_sensitive` | An author no earlier indexed commit has changed a sensitive file: a manifest, a lockfile, a workflow, a build file (`Dockerfile`, `Makefile`, `setup.py`, `build.rs`…), `CODEOWNERS`, a registry config (`.npmrc`, `.pypirc`…), or a file holding entry points or sinks. Needs at least 10 earlier indexed commits. |
| `drift.lockfile_only`        | A lockfile changed without the manifest next to it.                                                                                                                                                                                                                                                                 |
| `drift.dep_in_large_commit`  | A dependency added in a commit changing 20 code files or more.                                                                                                                                                                                                                                                      |
| `drift.opaque_added`         | A binary or minified file added outside vendored code.                                                                                                                                                                                                                                                              |
| `drift.unusual_hour`         | A commit at an hour its author never committed at before, in their own time zone. Needs 20 earlier commits of theirs.                                                                                                                                                                                               |

A commit whose parent is not indexed is counted as left out, not compared: index it first (`inkdex index --commit`, or a `--range` starting one commit earlier). `--json` gives the facts as one document.

`drift` exits `0` when it found facts and `1` when it found none.
