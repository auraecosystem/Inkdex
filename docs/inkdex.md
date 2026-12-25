# What is inkdex (/docs/inkdex)



**inkdex reads a code repository once and writes down what it finds**: every function and class, who calls what, the entry points that receive outside data (HTTP routes, CLI commands, jobs), the way data moves from those entry points to the calls that act on it, the dependencies, and the facts that matter for security (a secret in the code, TLS verification turned off). That record is the **index**. It lives in a `.inkdex/` folder inside your repository.

Then you ask the index questions, or let a tool do it for you:

* **you**, with `inkdex` itself: "who calls this function?", "which routes have no authentication?", "can a request parameter reach a SQL query?";
* **inkdex-vuln** turns the index into a list of vulnerabilities;
* **inkdex-sca** says which vulnerable dependencies your code really reaches;
* **inkdex-web3** reads smart contracts (Solidity, Vyper);
* the **GitHub Action** runs inkdex-vuln on every push and pull request.

<Mermaid
  chart="flowchart LR
  repo[&#x22;Your repository<br/>(source code, manifests, workflows)&#x22;]
  idx[(&#x22;.inkdex/<br/>the index&#x22;)]
  repo -- &#x22;inkdex index&#x22; --> idx
  idx --> q[&#x22;inkdex<br/>search, callers, routes, flows&#x22;]
  idx --> v[&#x22;inkdex-vuln<br/>vulnerabilities&#x22;]
  idx --> s[&#x22;inkdex-sca<br/>reachable dependencies&#x22;]
  idx --> w[&#x22;inkdex-web3<br/>smart contracts&#x22;]
  v --> a[&#x22;GitHub Action<br/>code scanning&#x22;]"
/>

Everything runs **on your machine** (or your CI runner). Your source code never leaves it: see [What inkdex sends to mlab.sh](/docs/inkdex/privacy/data).

## The tools [#the-tools]

| Tool          | What it answers                                                          | Docs                                 |
| ------------- | ------------------------------------------------------------------------ | ------------------------------------ |
| `inkdex`      | What is in this codebase, and how does it fit together?                  | this section                         |
| `inkdex-vuln` | What vulnerabilities does it have?                                       | [inkdex-vuln](/docs/inkdex-vuln)     |
| `inkdex-sca`  | Which vulnerable dependencies does my code actually call?                | [inkdex-sca](/docs/inkdex-sca)       |
| `inkdex-web3` | What can anyone do with my smart contracts, and what changed in this PR? | [inkdex-web3](/docs/inkdex-web3)     |
| GitHub Action | How do I scan every push and pull request?                               | [GitHub Action](/docs/github-action) |

Each tool is its own package and includes every `inkdex` command: `inkdex-vuln routes` works like `inkdex routes`. Installed side by side, `inkdex vuln scan` runs `inkdex-vuln scan`, so you can type everything with `inkdex`. Switch between the tools' docs with the selector at the top of the sidebar.

## In one minute [#in-one-minute]

```bash
cd my-project
inkdex init                         # create .inkdex/ (and add it to .gitignore)
inkdex index                        # read the code; later runs read only what changed
inkdex routes --unauthenticated     # entry points with no authentication found
inkdex sec flows --unsanitized      # data from outside reaching a sensitive call
inkdex-vuln scan                    # the vulnerabilities, worst first
```

## Where to go next [#where-to-go-next]

<Cards>
  <Card title="Install" href="/docs/inkdex/getting-started/install" description="The packages, from apt.mlab.sh or pkg.mlab.sh." />

  <Card title="License" href="/docs/inkdex/getting-started/license" description="One command on a workstation, one secret in CI." />

  <Card title="Quickstart" href="/docs/inkdex/getting-started/quickstart" description="Index a repository and explore it in five minutes." />

  <Card title="How it works" href="/docs/inkdex/concepts/how-it-works" description="From files to an index, step by step." />
</Cards>
