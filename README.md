# herdr-config

My [herdr](https://herdr.dev) setup: `config.toml`, a few shortcuts and four local plugins, kept in one repo so every machine stays in sync.

| Plugin | What it does |
|---|---|
| [space-autoname](plugins/space-autoname) | Names spaces after their agent's session title (up to 60 characters). Names you set by hand stick. |
| [space-wrap](plugins/space-wrap) | Wraps space titles onto two sidebar lines, with the second line dimmer. |
| [space-recent](plugins/space-recent) | Moves a space to the top when you send its agent a message. |
| [space-bulk-close](plugins/space-bulk-close) | Ctrl+B D opens a picker: Shift+↑/↓ selects, ⌫ closes. |

## Shortcuts

The first three open a new space in the current folder and start an agent in it. The agent's command has to be installed on that machine.

| Keys | Starts |
|---|---|
| Ctrl+B, Shift+C | Claude Code (`claude`) |
| Ctrl+B, Shift+A | Antigravity (`agy`) |
| Ctrl+B, Shift+O | Codex (`codex`) |
| Ctrl+B, Shift+L | A Claude Code cloud session: type the prompt in a popup and it's sent, with auto mode requested |

The cloud one needs to be run from a git repo, and only sees what you've pushed to GitHub.

They run [`bin/new-space`](bin/new-space) and [`bin/cloud-session`](bin/cloud-session) from `~/Code/herdr-config`, so keep the repo there. To add another agent, copy one of the `[[keys.command]]` blocks in `config.toml`.

## New machine

Needs herdr 0.9 or later and `python3`.

```sh
git clone https://github.com/Alex-de-Lacey/herdr-config.git ~/Code/herdr-config
~/Code/herdr-config/install.sh
```

`install.sh` links `~/.config/herdr/config.toml` to this repo (any existing file is kept as a `.bak-…` backup) and links and enables each plugin. You can run it again whenever you like.

## Keeping machines in sync

```sh
cd ~/Code/herdr-config && git pull && ./install.sh
```

Plugin code changes apply as soon as you pull, because herdr runs the plugins straight from this folder. `install.sh` reloads the config and picks up any new plugin.

To change something, edit it here (including `config.toml`, which is the file herdr reads), then commit and push.

## Updating herdr

`herdr update` only replaces the herdr binary, so this repo isn't touched. If a plugin stops working after an update, check `herdr plugin log`. Don't run `herdr config reset-keys`, because it removes the custom shortcuts. If herdr ever rewrites `config.toml` in place, the symlink becomes a plain file. `git status` won't show that, but `ls -l ~/.config/herdr/config.toml` will, and running `install.sh` again restores the link, keeping herdr's version as a backup.

## Tests

```sh
for p in plugins/*/; do (cd "$p" && python3 -m unittest discover -s tests); done
```
