# Space Autoname for Herdr

Automatically name Herdr workspaces from agent terminal titles, while preserving manually chosen names.

## Requirements

- Herdr 0.9.0 or newer.
- Linux or macOS (the plugin uses Python's Unix-only `fcntl` locking).
- Python 3 available as `python3`; no additional Python packages are needed.
- Git and GitHub CLI (`gh`), authenticated with access to this private repository.

Install on each device that **runs the Herdr server**. For an SSH workspace, install on the remote host running that workspace.

## Install

If GitHub CLI is not already authenticated, run `gh auth login`. Then:

```sh
mkdir -p "$HOME/.local/share/herdr-plugins"
gh repo clone Alex-de-Lacey/herdr-space-autoname "$HOME/.local/share/herdr-plugins/space-autoname"
herdr plugin link "$HOME/.local/share/herdr-plugins/space-autoname" --enabled
herdr plugin list
```

Keep the clone in place: Herdr runs the plugin from this directory. Its ID is `local.space-autoname`.

Use this clone-and-link method for the private repository so GitHub CLI handles authentication. Installation does not immediately rename every existing workspace; the next agent status change triggers a check, or run:

```sh
herdr plugin action invoke local.space-autoname.sync
```

## How it works

On `pane.agent_status_changed`, the plugin reads all panes in the affected workspace and selects the first agent pane with a usable `terminal_title_stripped` value. It normalizes whitespace, limits the name to 60 characters with an ellipsis, and ignores generic agent names such as `Claude Code` and `Codex`.

The agent supplies the title; this plugin does not generate titles or call an AI service. Updates happen on agent status changes, so a new terminal title may not be reflected until the next status transition. When several agents share a workspace, the first eligible pane in Herdr's returned list wins.

A workspace is renamed only when its current label matches either a default directory-derived label or the last name set by this plugin. Other labels are treated as manual names and preserved. This is a heuristic: a manual name identical to a default label or previous automatic name is still eligible for automatic updates. Generic titles such as `ubuntu` and suffixes such as `| ubuntu` are preserved.

Only workspace labels are changed; the plugin does not rename individual panes or tabs within a workspace.

## Actions and troubleshooting

- **Auto-name all spaces now**: invoke `local.space-autoname.sync` with the command above. This still respects manual names.
- **Hand this space back to auto-naming**: select that action in the target workspace's plugin actions. It uses the current agent title, if available, and resumes automatic updates.
- Inspect recent runs:

  ```sh
  herdr plugin log list --plugin local.space-autoname
  ```

If a workspace does not change, check for a usable agent title and whether its existing label is being treated as manual.

Last automatic names are stored per device in `auto-names.json` under Herdr's `HERDR_PLUGIN_STATE_DIR` (normally `~/.local/state/herdr/plugins/local.space-autoname`). Direct script execution falls back to `~/.local/state/herdr-space-autoname`. State files and session data are not part of this repository and should not be copied between devices.

## Update

```sh
git -C "$HOME/.local/share/herdr-plugins/space-autoname" pull --ff-only
herdr plugin link "$HOME/.local/share/herdr-plugins/space-autoname" --enabled
```

Re-linking refreshes Herdr's registered manifest, including event hooks and actions.

## Disable or unlink

```sh
herdr plugin disable local.space-autoname
# Or remove the local registration:
herdr plugin unlink local.space-autoname
```

Existing workspace names remain as they are.

## Development

```sh
python3 -m unittest discover -s tests -v
```

Tests use a simulated Herdr API and temporary state directories; they do not change running workspaces. CI runs them on Linux and macOS.
