inkdex completions bash | sudo tee /etc/bash_completion.d/inkdex >/dev/null    # bash
inkdex completions zsh > "${fpath[1]}/_inkdex"                                 # zsh
inkdex completions fish > ~/.config/fish/completions/inkdex.fish
