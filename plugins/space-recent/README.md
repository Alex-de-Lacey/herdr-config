# Recent Spaces First for Herdr

Keeps Herdr spaces (workspaces) sorted by when you last sent them a message, with the most recent at the top.

## How it works

On `pane.agent_status_changed`, when a space's agent starts `working` while that space is focused, the plugin moves it to the top with the socket API's `workspace.move` (`insert_index: 0`). Herdr's CLI has no `workspace move` command.

So sending a message moves a space up, and only clicking on it doesn't. An agent that starts work in a space you're not looking at, such as a loop or one prompted by another agent, doesn't move either.

Some things to know:

- If you send a message and switch away before herdr sees the agent start (usually well under a second), that space won't move.
- Spaces without an agent (plain shells) never move.

## Install

Installed by the repo's [`install.sh`](../../install.sh), along with the other plugins and `config.toml`. See the [top-level README](../../README.md).

It needs Herdr 0.9.0+, Linux or macOS, and `python3` with no packages. Herdr runs the plugin from this folder, so keep it here.

## Disable

```sh
herdr plugin disable local.space-recent   # or: herdr plugin unlink local.space-recent
```

The sidebar keeps whatever order it has when you disable the plugin.

## Troubleshooting

```sh
herdr plugin log list --plugin local.space-recent   # hook runs; stdout is the space id
cat ~/.local/state/herdr/plugins/local.space-recent/errors.log   # worker errors, if any
```

## Development

```sh
python3 -m unittest discover -s tests -v
```
