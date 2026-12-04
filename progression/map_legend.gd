class_name MapLegend
## Legenda dos atores do mapa em texto: a cena de cada inimigo e de cada
## chefe, pelo caractere. É a única tabela de "letra do mapa para cena" do
## jogo. tools/check_chapter.py e o editor de dungeons leem este arquivo para
## saber que caracteres existem, então um inimigo novo é uma linha aqui.
##
## Os caracteres de objeto (PLAYER a STAKE) são montados pela cena do
## capítulo (world/chapter/chapter.gd). Baús e vagas de bloqueio ficam em
## ChapterMap.

const PLAYER := "@"
const LIGHT_CRATE := "c"
const HEAVY_BLOCK := "0"
const FLOOR_SWITCH := "="
const MESSAGE := "?"
## Buraco no chão (world/hole_field.gd), de 2026-12-04.
const HOLE := ","
## Abismo (world/hole_field.gd), de 2026-12-04: um buraco em que as orelhas não
## seguram. Só o voo planado da coleira de fusão passa por cima.
const ABYSS := "`"
## Estaca da guia retrátil (objects/stake.gd): sólida, a lógica a trata como
## parede.
const STAKE := "+"

## Cena de cada inimigo comum.
const ENEMIES := {
	"m": preload("res://enemies/minion.tscn"),
	"u": preload("res://enemies/ugly.tscn"),
	"i": preload("res://enemies/ice_slime.tscn"),
	"w": preload("res://enemies/walrus.tscn"),
	"s": preload("res://enemies/slinger.tscn"),
	"x": preload("res://enemies/armadillo.tscn"),
	"y": preload("res://enemies/bat.tscn"),
	"z": preload("res://enemies/thorn_plant.tscn"),
	# Rastro: deixa fogo no chão. Arte provisória.
	")": preload("res://mechanics/trail.tscn"),
}

## Cena de cada chefe.
const BOSSES := {
	"*": preload("res://enemies/boss.tscn"),
	"&": preload("res://enemies/sentinel.tscn"),
	"%": preload("res://enemies/elder_guardian.tscn"),
	"$": preload("res://enemies/colossus.tscn"),
	# O cão de guarda, chefe do canil (dungeon 4): só o osso o derruba.
	"Ç": preload("res://enemies/guard_dog.tscn"),
	# Espantalho de palha em chamas, o chefe do moinho (dungeon 5).
	"Ψ": preload("res://enemies/scarecrow.tscn"),
	# Gárgula, o chefe da Torre suspensa (dungeon 6).
	"Ω": preload("res://enemies/gargoyle.tscn"),
	# Toupeira gigante de broca, chefe da Mina Funda (dungeon 7).
	"Ⓣ": preload("res://enemies/drill_mole.tscn"),
	# Rei de Ferro, chefe do Castelo final (dungeon 8).
	"♚": preload("res://enemies/iron_king.tscn"),
}

## Objetos de mecanismo (mechanics/mechanism_builder.gd): o tipo de cada
## caractere e, no ventilador, a direção do vento.
const MECHANISMS := {
	"!": [&"crystal"],
	";": [&"plate"],
	"/": [&"torch"],
	# Olho de pedra: só o osso bumerangue o abre.
	"◎": [&"eye"],
	# Marcador de nascimento dos inimigos de uma leva.
	"_": [&"spawn"],
	"~": [&"ice"],
	"⇒": [&"fan", "right"],
	"⇐": [&"fan", "left"],
	"⇑": [&"fan", "up"],
	"⇓": [&"fan", "down"],
	# Cata-vento, que o sopro da ventarola gira (mechanics/pinwheel.gd).
	"✱": [&"pinwheel"],
}
