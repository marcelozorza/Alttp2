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
export OUT GODOT
# Uma captura por linha: nome do arquivo e argumentos de tools/shot.gd. Rodam
# ao mesmo tempo, uma por núcleo.
xargs -P "$(nproc 2>/dev/null || echo 2)" -L 1 sh -c '
	NAME="$1"
	shift
	xvfb-run -a -s "-screen 0 6000x6000x24" "$GODOT" --rendering-driver opengl3 --path . \
		res://tools/shot.tscn -- "$OUT/$NAME.png" "$@" 2>&1 | grep -e "^FOTO" -e "SCRIPT ERROR"
' capture <<'LIST'
mundo world inteiro=1
dungeon_0 chapter 0 inteiro=1
dungeon_1 chapter 1 inteiro=1
dungeon_2 chapter 2 inteiro=1
dungeon_3 chapter 3 inteiro=1
dungeon_4 chapter 4 inteiro=1
dungeon_5 chapter 5 inteiro=1
dungeon_6 chapter 6 inteiro=1
dungeon_7 chapter 7 inteiro=1
dungeon_8 chapter 8 inteiro=1
galeria chapter -1 inteiro=1
titulo scene res://ui/title_screen.tscn
semente scene res://ui/seed_screen.tscn
jogo chapter 1 itens=1
pausa chapter 1 itens=1 toca=pause
itens chapter 1 itens=1 toca=item_menu
derrota chapter 1 tela=derrota
fim chapter 1 tela=fim
vitoria chapter 1 tela=vitoria
LIST
