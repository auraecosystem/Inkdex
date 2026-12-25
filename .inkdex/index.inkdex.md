# The index (/docs/inkdex/concepts/the-index)



The index is a folder, `.inkdex/`, at the root of your repository. It holds a database and the compressed contents of the files inkdex read. `inkdex init` creates it and adds it to `.gitignore`: it is yours, local, and safe to delete (`inkdex init` then `inkdex index` rebuild it).

## What it holds [#what-it-holds]

<Mermaid
  chart="flowchart TB
  snap[&#x22;Snapshot<br/>the working tree, or a commit&#x22;]
  file[&#x22;Files<br/>language, test / generated flags&#x22;]
  sym[&#x22;Symbols<br/>functions, classes, methods&#x22;]
  calls[&#x22;Calls<br/>caller → callee, resolved or why not&#x22;]
  route[&#x22;Entry points<br/>routes, commands, jobs + their auth&#x22;]
  flow[&#x22;Flows<br/>source → … → sink&#x22;]
  fact[&#x22;Facts<br/>secrets, crypto, settings, dangerous APIs&#x22;]
  dep[&#x22;Dependencies<br/>declared, locked, imported&#x22;]
  snap --> file --> sym
  sym --> calls
  sym --> route
  route --> flow
  calls --> flow
  file --> fact
  snap --> dep"
/>

| Thing           | What it is                                                                                                                                 | Ask it with                                                       |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------- |
| **Snapshot**    | The index of one state of the code: the working tree, or one commit you indexed.                                                           | `inkdex snapshot list`, `--at REF` on any command                 |
| **File**        | A file inkdex listed, with its language and flags (test, generated, vendored, minified).                                                   | `inkdex ls`, `inkdex q 'file flag:test'`                          |
| **Symbol**      | A function, method, class, module… with its signature and metrics (lines, complexity).                                                     | `inkdex search`, `inkdex fn`, `inkdex show`                       |
| **Call**        | One call site, connected to the function it runs, or kept with the reason it could not be.                                                 | `inkdex callers`, `inkdex callees`, `inkdex path`                 |
| **Entry point** | Where outside data comes in: an HTTP route, a CLI command, a job, a message listener, a public contract function. With its authentication. | `inkdex routes`                                                   |
| **Flow**        | Data going from a source to a sink, step by step, and whether something sanitized it on the way.                                           | `inkdex sec flows`                                                |
| **Fact**        | A security fact on one place: a secret, a crypto primitive and its parameters, a setting, a dangerous API, a workflow issue.               | `inkdex sec secrets`, `inkdex sec crypto`, `inkdex sec dangerous` |
| **Dependency**  | A package declared in a manifest or locked in a lockfile, and whether your code imports it.                                                | `inkdex deps list`, `inkdex sbom`                                 |

Names are **fully qualified**: `app.db.find_user` (Python), `app::routes::fetch` (Rust), `com.acme.UserService.find` (Java). Most commands also accept a short name when only one symbol has it.

## Snapshots and history [#snapshots-and-history]

Each `inkdex index` updates the **working-tree** snapshot: your files as they are on disk, committed or not. You can also index commits:

```bash
inkdex index --commit origin/main          # one commit, your working tree untouched
inkdex index --range v1.0.0..HEAD          # one snapshot per commit
inkdex search '*login*' --at origin/main   # any command, on another snapshot
inkdex diff origin/main HEAD               # what changed between two snapshots
```

Snapshots share what they have in common, so keeping many of them is cheap. `inkdex gc` removes the old ones. See [History and snapshots](/docs/inkdex/guides/history).

## One index, many tools [#one-index-many-tools]

Every tool reads the same `.inkdex/`: index once, then run `inkdex-vuln scan`, `inkdex-sca sca scan` and `inkdex-web3 web3 map` on it without reading the code again. Each tool's `--update` option brings the index up to date first, so you can also skip `inkdex index`.

The index can move: `inkdex push` saves it as one file (on disk or in S3) and `inkdex pull` restores it in another clone, on another machine or in CI. See [Sharing the index](/docs/inkdex/guides/sharing-the-index).
