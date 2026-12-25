# Install (/docs/inkdex/getting-started/install)



Each tool is its own package, one self-contained binary: no runtime, no database server, no container.

| Package       | What it adds                                                                                       |
| ------------- | -------------------------------------------------------------------------------------------------- |
| `inkdex`      | The index and every command that reads it.                                                         |
| `inkdex-vuln` | `scan`: the vulnerabilities of a repository. See [inkdex-vuln](/docs/inkdex-vuln).                 |
| `inkdex-sca`  | `sca`: vulnerable dependencies and how your code reaches them. See [inkdex-sca](/docs/inkdex-sca). |
| `inkdex-web3` | `web3`: smart contracts (Solidity, Vyper). See [inkdex-web3](/docs/inkdex-web3).                   |

Every tool also runs all the `inkdex` commands, so one package is enough to start; install `inkdex` next to it to type everything as `inkdex …`. The packages are published in mlab's signed package repositories, the same ones as the other mlab tools:

* **apt.mlab.sh** for Debian and Ubuntu (apt);
* **pkg.mlab.sh** for Fedora, RHEL, Rocky, Alma and openSUSE (dnf / zypper).

Both are available for `amd64` (x86\_64) and `arm64`.

## Debian, Ubuntu (apt) [#debian-ubuntu-apt]

<Steps>
  <Step>
    ### Add the mlab repository [#add-the-mlab-repository]

    ```bash
    sudo install -m 0755 -d /etc/apt/keyrings
    sudo curl -fsSL https://apt.mlab.sh/mlab.asc -o /etc/apt/keyrings/mlab.asc
    sudo tee /etc/apt/sources.list.d/mlab.sources >/dev/null <<'SOURCES'
    Types: deb
    URIs: https://apt.mlab.sh
    Suites: stable
    Components: main
    Architectures: amd64 arm64
    Signed-By: /etc/apt/keyrings/mlab.asc
    SOURCES
    ```
  </Step>

  <Step>
    ### Check the signing key [#check-the-signing-key]

    ```bash
    gpg --show-keys --with-fingerprint /etc/apt/keyrings/mlab.asc
    ```

    The fingerprint must be `717894BC C0E057E4 F9BBF3CA C0E287DD 9609A065`.
  </Step>

  <Step>
    ### Install [#install]

    ```bash
    sudo apt update
    sudo apt install inkdex inkdex-vuln
    inkdex --version
    ```
  </Step>
</Steps>

## Fedora, RHEL, Rocky, Alma (dnf) [#fedora-rhel-rocky-alma-dnf]

```bash
sudo curl -fsSL https://pkg.mlab.sh/rpm/mlab.repo -o /etc/yum.repos.d/mlab.repo
sudo dnf install inkdex inkdex-vuln
```

On the first install dnf asks you to confirm the signing key: its fingerprint must be `717894BC C0E057E4 F9BBF3CA C0E287DD 9609A065`, the same key as apt.

## openSUSE (zypper) [#opensuse-zypper]

```bash
sudo zypper addrepo https://pkg.mlab.sh/rpm/mlab.repo
sudo zypper install inkdex inkdex-vuln
```

## Any Linux (mise) [#any-linux-mise]

Static binaries, for any Linux whatever its libc (Alpine, an older distribution, a CI image), `x86_64` and `arm64`. With [mise](https://mise.jdx.dev), each is checked against its `.sha256`. Add to your `mise.toml` (or `~/.config/mise/config.toml`):

```toml
[tools."http:inkdex"]
version = "latest"   # or a pinned version
version_list_url = "https://pkg.mlab.sh/bin/inkdex/versions.txt"

[tools."http:inkdex".platforms]
linux-x64 = { url = "https://pkg.mlab.sh/bin/inkdex/inkdex-{{ version }}-x86_64-unknown-linux-musl.tar.gz", checksum_url = "https://pkg.mlab.sh/bin/inkdex/inkdex-{{ version }}-x86_64-unknown-linux-musl.tar.gz.sha256" }
linux-arm64 = { url = "https://pkg.mlab.sh/bin/inkdex/inkdex-{{ version }}-aarch64-unknown-linux-musl.tar.gz", checksum_url = "https://pkg.mlab.sh/bin/inkdex/inkdex-{{ version }}-aarch64-unknown-linux-musl.tar.gz.sha256" }

[tools."http:inkdex-vuln"]
version = "latest"
version_list_url = "https://pkg.mlab.sh/bin/inkdex-vuln/versions.txt"

[tools."http:inkdex-vuln".platforms]
linux-x64 = { url = "https://pkg.mlab.sh/bin/inkdex-vuln/inkdex-vuln-{{ version }}-x86_64-unknown-linux-musl.tar.gz", checksum_url = "https://pkg.mlab.sh/bin/inkdex-vuln/inkdex-vuln-{{ version }}-x86_64-unknown-linux-musl.tar.gz.sha256" }
linux-arm64 = { url = "https://pkg.mlab.sh/bin/inkdex-vuln/inkdex-vuln-{{ version }}-aarch64-unknown-linux-musl.tar.gz", checksum_url = "https://pkg.mlab.sh/bin/inkdex-vuln/inkdex-vuln-{{ version }}-aarch64-unknown-linux-musl.tar.gz.sha256" }
```

Then `mise install`. For `inkdex-sca` and `inkdex-web3`, copy a block and replace the tool's name everywhere. Each tool has its own versions.

## Which packages [#which-packages]

The commands above install `inkdex` and `inkdex-vuln`, what most teams start with. Add the others the same way (`sudo apt install inkdex-sca inkdex-web3`, `sudo dnf install inkdex-sca inkdex-web3`).

Installed side by side, `inkdex vuln …` runs `inkdex-vuln …`, `inkdex sca …` runs `inkdex-sca sca …` and `inkdex web3 …` runs `inkdex-web3 web3 …`: you can type everything with `inkdex`. Your license decides which commands run (see [License](/docs/inkdex/getting-started/license)).

## Shell completion [#shell-completion]

```bash
inkdex completions bash | sudo tee /etc/bash_completion.d/inkdex >/dev/null    # bash
inkdex completions zsh > "${fpath[1]}/_inkdex"                                 # zsh
inkdex completions fish > ~/.config/fish/completions/inkdex.fish
```

## Updating [#updating]

```bash
sudo apt update && sudo apt upgrade 'inkdex*'     # apt
sudo dnf upgrade 'inkdex*'                         # dnf
mise upgrade                                       # mise
```

Your indexes are kept: the next `inkdex index` re-reads only what the new version reads differently. Your organization may require a minimum version; an older binary then says so and asks you to update.

## Next [#next]

[Activate your license](/docs/inkdex/getting-started/license).
