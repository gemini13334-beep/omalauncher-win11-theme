#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
launcher_dir="$HOME/.config/omalauncher"
theme_dir="$HOME/.config/omarchy/themes/windows-11"
backup_dir=$(mktemp -d "$HOME/omalauncher-theme-backup.XXXXXXXX")
printf 'Резервная копия: %s\n' "$backup_dir"

copy_file() {
  local source=$1 destination=$2 backup_path=$3
  if [[ -f "$destination" ]]; then
    mkdir -p -- "$backup_dir/$(dirname -- "$backup_path")"
    cp -p -- "$destination" "$backup_dir/$backup_path"
  fi
  mkdir -p -- "$(dirname -- "$destination")"
  install -m 644 -- "$source" "$destination"
}

for source in widgets/*.owl win11-icons/*.svg win11-settings-ctl.py; do
  copy_file "$source" "$launcher_dir/$source" "omalauncher/$source"
done
copy_file themes/windows-11/colors.toml "$theme_dir/colors.toml" omarchy/themes/windows-11/colors.toml
copy_file style.toml "$launcher_dir/style/style.toml" omalauncher/style/style.toml
printf '%s\n' 'Тема установлена. Как включить отдельную страницу виджетов, описано в README.'
