#!/bin/sh
# Set up this machine's herdr from this repo. Safe to run again after a git pull.
#
#   1. Links ~/.config/herdr/config.toml to this repo's config.toml
#      (an existing config.toml that isn't the link is kept as a backup).
#   2. Links and enables every plugin in plugins/, re-pointing any plugin
#      that is linked from somewhere else.
#   3. Reloads the config and re-wraps space titles if herdr is running.
set -eu

REPO=$(cd "$(dirname "$0")" && pwd)
CONFIG_DIR="$HOME/.config/herdr"

command -v herdr >/dev/null 2>&1 || { echo "herdr isn't installed (see https://herdr.dev)" >&2; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "python3 isn't installed; the plugins need it" >&2; exit 1; }

# 1. config.toml
mkdir -p "$CONFIG_DIR"
target="$CONFIG_DIR/config.toml"
if [ -L "$target" ] && [ "$(readlink "$target")" = "$REPO/config.toml" ]; then
  echo "config.toml: already linked"
else
  if [ -e "$target" ] || [ -L "$target" ]; then
    backup="$target.bak-$(date +%Y%m%d-%H%M%S)"
    mv "$target" "$backup"
    echo "config.toml: old file moved to $backup"
  fi
  ln -s "$REPO/config.toml" "$target"
  echo "config.toml: linked to $REPO/config.toml"
fi

# 2. plugins. Linking again refreshes herdr's copy of each manifest (hooks, actions).
list=$(herdr plugin list 2>/dev/null || true)
for manifest in "$REPO"/plugins/*/herdr-plugin.toml; do
  dir=$(dirname "$manifest")
  id=$(sed -n 's/^id = "\(.*\)"$/\1/p' "$manifest" | head -n 1)
  line=$(printf '%s\n' "$list" | grep -F -- "- $id " || true)
  if [ -n "$line" ] && ! printf '%s' "$line" | grep -qF "[local:$dir]"; then
    herdr plugin unlink "$id" >/dev/null   # linked from an old location
  fi
  herdr plugin link "$dir" --enabled >/dev/null
  echo "$id: linked from $dir"
done

# 3. apply now if herdr is running
if herdr status server 2>/dev/null | grep -q "status: running"; then
  herdr server reload-config >/dev/null && echo "herdr: config reloaded"
  herdr plugin action invoke local.space-wrap.wrap >/dev/null 2>&1 || true
fi
