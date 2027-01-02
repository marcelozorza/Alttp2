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
const HEAVY_BLOCK := "0"
## Caixote com um osso de vida (objects/bone_crate.gd), de 2026-12-26: sólido, a lógica o
## trata como parede.
const BONE_CRATE := "c"
const FLOOR_SWITCH := "="
const MESSAGE := "?"
## Buraco no chão (world/hole_field.gd), de 2026-12-04.
const HOLE := ","
## Buraco negro (world/hole_field.gd), de 2026-12-27: suga quem pula e quem voa por cima.
## Só as Orelhas x2 vencem o puxão.
const BLACK_HOLE := "`"
## Buraco que leva ao andar de baixo, sem dano (world/hole_field.gd), de
## 2026-12-24. Onde se cai vem de DROPS, nos dados do capítulo.
const DROP := "▽"
## Buraco comum com um gradil de lanças na beira (obstacles/pit_railing.gd), de 2026-12-26: só o
## frisbee e a guia passam por cima.
const RAILED_HOLE := "‡"
## Escadaria (obstacles/stairway.gd), de 2026-12-24: degraus na face de um chão
## alto, que se sobem andando.
const STAIRWAY := "≡"
## Escadas entre andares (world/chapter/stairwells.gd), de 2026-12-24: cada
## algarismo aparece em dois lugares do mapa, as duas pontas de uma escada, e em cada um enche
## duas por duas casas do piso, com a parede do norte logo atrás da que sobe (2026-12-26).
const STAIRWELLS := "①②③④⑤⑥⑦⑧⑨"
## Chão de gelo liso (mechanics/ice_field.gd).
const ICE := "~"
## Chão que machuca (mechanics/hurt_floor.gd), de 2027-01-01: espinheiro nas ruínas e cama de
## pregos nos outros temas. Anda-se por cima perdendo vida. Cada grupo de casas vizinhas é um
## retângulo, com um desenho só.
const HURT_FLOOR := "ж"
## Guizo que troca as barreiras azuis e laranja a cada golpe (mechanics/jingle_bell.gd).
const BELL := "!"
## Tocha de tempo (mechanics/timed_torch.gd).
const TORCH := "/"
## Cata-vento, que o sopro da ventarola gira (mechanics/pinwheel.gd).
const PINWHEEL := "✱"
## Estaca da guia retrátil (objects/stake.gd), um gancho no alto de um poste: sólida, a lógica a
## trata como parede.
const STAKE := "+"
## Pilar largo, com chão em cima (obstacles/perch.gd), de 2026-12-27: cada grupo de casas vizinhas é
## um. Sólido, a lógica o trata como parede.
const PERCH := "Π"
## A pantera, cuja sala tem os encaixes do frisbee nas paredes (mechanics/disc_socket.gd).
const PANTHER := "Ç"
## A toupeira, cuja sala tem as manivelas da guia nas paredes (mechanics/wall_crank.gd).
const MOLE := "Ⓣ"

## Cena de cada inimigo comum. São caminhos, e não preload, para a dungeon só
## pôr na memória os desenhos de quem está nela.
const ENEMIES := {
	"m": "res://enemies/minion.tscn",
	"u": "res://enemies/ugly.tscn",
	"i": "res://enemies/ice_slime.tscn",
	"w": "res://enemies/walrus.tscn",
	"s": "res://enemies/slinger.tscn",
	"x": "res://enemies/armadillo.tscn",
	"y": "res://enemies/bat.tscn",
	"z": "res://enemies/thorn_plant.tscn",
	# Rastro: deixa fogo no chão.
	")": "res://mechanics/trail.tscn",
}

## Cena de cada chefe.
const BOSSES := {
	"*": "res://enemies/boss.tscn",
	"&": "res://enemies/sentinel.tscn",
	"%": "res://enemies/elder_guardian.tscn",
	"$": "res://enemies/colossus.tscn",
	# O gorila, chefe das ruínas (dungeon 3), nos quatro pilares da sala dele.
	"Ⓖ": "res://enemies/gorilla.tscn",
	# A pantera, chefe do canil (dungeon 4): só o frisbee preso na parede a abre.
	PANTHER: "res://enemies/panther.tscn",
	# Espantalho de palha em chamas, o chefe do moinho (dungeon 5).
	"Ψ": "res://enemies/scarecrow.tscn",
	# Gárgula, o chefe da Torre suspensa (dungeon 6).
	"Ω": "res://enemies/gargoyle.tscn",
	# Toupeira gigante de broca, chefe da Mina Funda (dungeon 7).
	MOLE: "res://enemies/drill_mole.tscn",
	# Rei de Ferro, chefe do Castelo final (dungeon 8).
	"♚": "res://enemies/iron_king.tscn",
}

## Objetos de mecanismo (mechanics/mechanism_builder.gd): o tipo de cada
## caractere e, no ventilador, a direção do vento.
const MECHANISMS := {
	BELL: [&"crystal"],
	";": [&"plate"],
	TORCH: [&"torch"],
	# Guizo de uma vez só: a espada e o frisbee o tocam.
	"◎": [&"eye"],
	# Marcador de nascimento dos inimigos de uma leva.
	"_": [&"spawn"],
	ICE: [&"ice"],
	HURT_FLOOR: [&"hurt"],
	"⇒": [&"fan", "right"],
	"⇐": [&"fan", "left"],
	"⇑": [&"fan", "up"],
	"⇓": [&"fan", "down"],
	PINWHEEL: [&"pinwheel"],
}
