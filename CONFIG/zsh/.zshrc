# --- env ---
export SYSTEMD_EDITOR=nvim
export EDITOR=nvim
export VISUAL=nvim
export PAGER="bat --style=header,rule,snip"
export SYSTEMD_PAGER=less  # journalctl -e only works with less
typeset -U PATH path
export PATH=~/.local/bin:${KREW_ROOT:-$HOME/.krew}/bin:$PATH
export BROWSER=/usr/bin/qutebrowser
export HISTFILE=~/.config/zsh/history
export HISTSIZE=200000
export SAVEHIST=200000

# --- aliases ---
alias ls='ls --color=auto -Ah'
alias ..='cd ..'
alias ...='cd ../..'
alias sioyek="QT_QPA_PLATFORM=xcb sioyek"
alias codex='codex -p dotfiles'  # settings in ~/.codex/dotfiles.config.toml

alias prs='gt pr list --select'
alias issues='gt issue list --select'

# --- yazi: cd to its folder on quit (Q quits without) ---
function y() {
  local tmp cwd
  tmp="$(mktemp -t "yazi-cwd.XXXXXX")" || return
  {
    command yazi "$@" --cwd-file="$tmp" || return
    IFS= read -r -d '' cwd < "$tmp" || :  # Yazi writes a path without a delimiter.
    if [[ -n "$cwd" && "$cwd" != "$PWD" && -d "$cwd" ]]; then
      builtin cd -- "$cwd"
    fi
  } always {
    command rm -f -- "$tmp"
  }
}

# --- lazygit: cd to the repository it ended in ---
function lg() {
  local tmp dir
  tmp="$(mktemp -t "lazygit-dir.XXXXXX")" || return
  {
    LAZYGIT_NEW_DIR_FILE="$tmp" command lazygit "$@" || return
    dir="$(<"$tmp")"
    if [[ -n "$dir" && "$dir" != "$PWD" && -d "$dir" ]]; then
      builtin cd -- "$dir"
    fi
  } always {
    command rm -f -- "$tmp"
  }
}

# Commit review: tall commit list beside the diff, or horizontal divider above it.
alias lgh='lg --screen-mode half log'
alias lgt='lg --use-config-file "${LG_CONFIG_FILE:-${XDG_CONFIG_HOME:-$HOME/.config}/lazygit/config.yml},$HOME/dotfiles/CONFIG/lazygit/review-left.yml" --screen-mode half log'

# --- basic keybinds ---
bindkey '^[[Z' reverse-menu-complete  # shift-tab
bindkey '^[^M' self-insert-unmeta  # alt+enter newline
bindkey "^[^?" backward-kill-word  # alt+backspace

# --- options ---
setopt HIST_IGNORE_ALL_DUPS HIST_IGNORE_SPACE SHARE_HISTORY EXTENDED_HISTORY
setopt AUTO_CD AUTO_MENU
setopt AUTO_PUSHD PUSHD_SILENT PUSHD_TO_HOME
setopt NO_NOMATCH
WORDCHARS='_-*?.[]~=&;!#$%^(){}<>'

# --- command line to EDITOR ---
autoload -Uz edit-command-line
zle -N edit-command-line
bindkey '^X^E' edit-command-line

# --- autocompletion ---
autoload -Uz compinit
compinit -d "${ZDOTDIR:-$HOME}/zcompdump"
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-z}={A-Za-z}' 'r:|[._-]=** r:|=**'
zstyle ':completion:*' list-colors ${(s.:.)LS_COLORS}

# --- catai ---
# --- catai wrapper & completion (must be AFTER compinit) ---
catai_run() {
  local cmd
  # Capture just the editable picker command. File dumps and help go to stdout.
  { cmd="$(command catai --command-fd 3 "$@" 3>&1 >&4)" } 4>&1 || return
  if [[ -n "$cmd" ]]; then
    print -z "$cmd"
  fi
}
alias catai='noglob catai_run'
alias cataid='noglob catai_run -d'
alias cataiy='noglob catai_run -y'

_catai() {
  _arguments -s -S \
    '*-x[Exclude folder or file glob]:exclude pattern:_files' \
    '*--exclude=[Exclude folder or file glob]:exclude pattern:_files' \
    '(-d --dirty)'{-d,--dirty}'[Only git modified & untracked files]' \
    '(-i --interactive)'{-i,--interactive}'[Interactive fzf file picker]' \
    '(-y --yazi)'{-y,--yazi}'[Interactive Yazi chooser]' \
    '(-h --help)'{-h,--help}'[Show help message]' \
    '*:files or directories:_files'
}
compdef _catai catai_run catai

# --- div plugins ---
# autosuggestions must come before atuin
source /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh
eval "$(zoxide init zsh)"
eval "$(starship init zsh)"

# --- vi mode ---
bindkey -v
source /usr/share/zsh/plugins/zsh-vi-mode/zsh-vi-mode.plugin.zsh

# --- search ---
# fzf: Ctrl-T, Alt-C
# the widgets read these when they run, so they must be exported
export FZF_DEFAULT_COMMAND='fd --type f --hidden --follow --exclude .git'
export FZF_CTRL_T_COMMAND="$FZF_DEFAULT_COMMAND"
export FZF_CTRL_T_OPTS="--preview 'bat --color=always --style=numbers --line-range=:200 {}'"
# empty CTRL_R_COMMAND is read while sourcing: leaves ^R to atuin
FZF_CTRL_R_COMMAND= source <(fzf --zsh)
# atuin: Ctrl+R, /
eval "$(atuin init zsh)"
# handle collisions
function zvm_after_init() {
  bindkey -M vicmd '^R' redo
  bindkey -M viins '^R' atuin-search
}

# ---  syntax hl ---
# must be the last plugins sourced
source /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
