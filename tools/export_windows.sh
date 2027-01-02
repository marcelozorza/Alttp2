#!/bin/sh
# Monta o jogo para Windows em build/, com o nome e a versão de project.godot no nome do
# arquivo (sir_giorgino_v0.13.5.exe) e nas propriedades dele.
#
# sh tools/export_windows.sh godot
set -e
godot=${1:-godot}
cd "$(dirname "$0")/.."

setting() {
	sed -n "s/^config\/$1=\"\(.*\)\"\$/\1/p" project.godot
}

name=$(setting name)
version=$(setting version)
test -n "$name" && test -n "$version"
file="build/$(echo "$name" | tr 'A-Z ' 'a-z_')_v$version.exe"

# A versão o Godot tira do projeto quando o campo está vazio. O nome, não.
presets=$(mktemp)
cp export_presets.cfg "$presets"
trap 'cp "$presets" export_presets.cfg; rm "$presets"' EXIT
sed -i "s/^application\/\(product_name\|file_description\)=.*/application\/\1=\"$name\"/" export_presets.cfg

mkdir -p build
"$godot" --headless --path . --export-release "Windows" "$file"
test -s "$file"
echo "$file"
