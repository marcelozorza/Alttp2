#!/bin/sh
# Fotografa o mundo, as dungeons inteiras e as telas numa pasta, para comparar
# a arte antes e depois de uma mudança. Rodar numa cópia do projeto fora do
# repositório, depois do --import:
#
#     sh tools/capture_all.sh /pasta/de/saida [godot]
set -u
OUT="$1"
GODOT="${2:-godot}"
mkdir -p "$OUT"
run() {
	xvfb-run -a -s "-screen 0 6000x6000x24" "$GODOT" --rendering-driver opengl3 --path . res://tools/shot.tscn -- "$@" 2>&1 | grep -e "FOTO" -e "SCRIPT ERROR"
}
run "$OUT/mundo.png" world inteiro=1
for NUMBER in 0 1 2 3 4 5 6 7 8; do
	run "$OUT/dungeon_$NUMBER.png" chapter "$NUMBER" inteiro=1
done
run "$OUT/galeria.png" chapter -1 inteiro=1
run "$OUT/titulo.png" scene res://ui/title_screen.tscn
run "$OUT/semente.png" scene res://ui/seed_screen.tscn
run "$OUT/jogo.png" chapter 1 itens=1
run "$OUT/pausa.png" chapter 1 itens=1 toca=pause
run "$OUT/itens.png" chapter 1 itens=1 toca=item_menu
run "$OUT/derrota.png" chapter 1 tela=derrota
run "$OUT/fim.png" chapter 1 tela=fim
run "$OUT/vitoria.png" chapter 1 tela=vitoria
