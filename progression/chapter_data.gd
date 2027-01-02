class_name ChapterData
extends RefCounted
## Dados de um capítulo, lidos das constantes do arquivo de dados dele: o mapa
## em texto, o tipo de cada bloqueio, o item de cada baú e, se houver, as
## ferramentas com que o personagem chega (STARTING_TOOLS), que nos capítulos
## seguintes ao 1 são as ferramentas que os anteriores dão, e as salas que fogem
## da grade de telas de 20 por 10 casas (ROOMS), retângulos em casas, com as paredes.
##
## O tutorial é o antigo capítulo 1 e tem o número 0. Desde 2026-12-26 só os testes o abrem.
##
## Cada capítulo tem só um arquivo de dados, e a cena do capítulo é a mesma
## para todos. Para criar um capítulo novo, basta um arquivo de dados com as
## mesmas constantes e uma linha em SOURCES. O arquivo também declara GOAL e
## GOAL_TOOLS, a casa do chefe e o que ele exige, que tools/check_chapter.py
## lê para garantir fora do Godot que o capítulo tem caminho até o chefe, e
## que o gerador de seeds lê pela mesma lógica (progression/chapter_logic.gd).

## Arquivo de dados de cada capítulo, na ordem do mundo. Precisa ser preload: o
## nome da classe não vale como constante dentro de uma lista. O fim de jogo, o
## sorteio das sementes e o treino contam por esta lista: um capítulo novo
## entra com uma linha aqui e a entrada dele no mundo
## (tools/pixel/world/place.py).
const SOURCES := [
	preload("res://world/chapter_one/chapter_one_data.gd"),
	preload("res://world/chapter_two/chapter_two_data.gd"),
	preload("res://world/chapter_three/chapter_three_data.gd"),
	preload("res://world/kennel/kennel_data.gd"),
	preload("res://world/windmill/windmill_data.gd"),
	preload("res://world/sky_tower/sky_tower_data.gd"),
	preload("res://world/mine/mine_data.gd"),
	preload("res://world/keep/keep_data.gd"),
]
## O nome de cada capítulo para o jogador, na ordem de SOURCES: o número em algarismo romano,
## como na placa da entrada, e o lugar (Marcelo, 2026-12-26). É ele que se lê na barra do alto,
## no mapa e nas telas. Uma palavra para todos eles, quando é preciso, é desafio.
const NAMES: Array[String] = [
	"I Castelo",
	"II Geleira",
	"III Ruínas",
	"IV Canil",
	"V Moinho",
	"VI Torre",
	"VII Mina",
	"VIII Castelo Final",
]
const TUTORIAL_SOURCE := preload("res://world/tutorial/tutorial_data.gd")
const TUTORIAL := 0
## A galeria, a área de testes com todos os elementos do jogo, fora do mundo e
## das seeds (world/gallery/gallery_data.gd).
const GALLERY_SOURCE := preload("res://world/gallery/gallery_data.gd")
const GALLERY := -1
## Dungeons de teste, do tamanho da geleira, que Marcelo experimentava pelo menu de título
## (pedido de 2026-11-21) até tirá-las dali em 2026-12-26. Hoje só os testes as abrem. Fora
## do mundo, das seeds e da progressão. Números negativos a partir de -2, nome ao lado.
const TEST_SOURCES := {
	-2: preload("res://world/test_dungeons/fortress/fortress_data.gd"),
	-3: preload("res://world/test_dungeons/cavern/cavern_data.gd"),
	-4: preload("res://world/test_dungeons/temple/temple_data.gd"),
	-5: preload("res://world/test_dungeons/frozen_lake/frozen_lake_data.gd"),
	-6: preload("res://world/test_dungeons/tower/tower_data.gd"),
	-7: preload("res://world/test_dungeons/garden/garden_data.gd"),
}
const TEST_NAMES := {
	-2: "Fortaleza",
	-3: "Caverna",
	-4: "Templo",
	-5: "Lago gelado",
	-6: "Torre",
	-7: "Jardim",
}
## Número do capítulo, a partir de 1. Zero é o tutorial.
var number := 1
var rows: Array = []
var blocks := {}
## Item de cada baú, pela letra do baú no mapa.
var items := {}
## Ferramentas com que o personagem chega, como Item.Id.
var starting_tools: Array = []
## Salas de tamanho e lugar próprios, como Rect2i em casas. O resto do mapa se divide
## em salas de uma tela.
var rooms: Array = []
## Casa do chefe e as ferramentas que ele exige, como Item.Id.
var goal := ""
var goal_tools: Array = []
## Tema de cada sala, pela primeira casa dela (Vector2i para nome de tema), quando o
## capítulo mistura temas, como a galeria. Vazio, o tema vem do número.
var room_themes := {}
## Texto de cada placa de mensagem ("?" no mapa), pela casa dela.
var messages := {}
## O personagem não perde vida, como na galeria.
var no_damage := false
## Levas de inimigos de uma arena, por uma casa dela: cada leva é um texto com
## um caractere de inimigo por marcador de nascimento.
var waves := {}
## O que somar à casa de um buraco que leva ao andar de baixo (MapLegend.DROP) para
## achar onde se cai (DROPS), pela primeira casa da sala do buraco.
var drops := {}
## O andar de cada sala, pela primeira casa dela, com o térreo em zero (FLOORS). Vazio, a
## dungeon não tem andares para o jogador.
var floors := {}
## As pontas de escada que levam para baixo (WAYS_DOWN), pela primeira casa delas. As
## outras levam para cima.
var ways_down: Array = []
## Ferramentas que uma vaga exige além da regra do tipo dela (SLOT_TOOLS),
## como Item.Id, pela vaga: as tochas que só o frisbee alcança, por exemplo.
var slot_tools := {}
## O golpe em qualquer guizo troca as barreiras da dungeon inteira, e não só as da
## sala dele (ONE_CRYSTAL).
var one_crystal := false
## A pira acesa fica acesa, em vez de se apagar em segundos (LASTING_TORCHES).
var lasting_torches := false
## Segundos que a grade verde de uma sala fica aberta (PLATE_TIMES), pela primeira casa da
## sala, quando ela pede outra conta: a corrida que só o vento deixa ganhar.
var plate_times := {}
## Segundos que as piras de uma sala ficam acesas (TORCH_TIMES), pela primeira casa da sala,
## quando a volta por elas é mais longa que a das outras.
var torch_times := {}
## Mapas de antes, resumidos como em world/chapter/dungeon_state.gd, em que a partida salva
## ainda vale (SAME_MAPS): mudaram o chão, o vento, uma escada ou a altura de uma sala, e não os
## baús nem as portas trancadas.
var same_maps: Array = []


## Verdadeiro para as dungeons de teste (TEST_SOURCES).
static func is_test(chapter: int) -> bool:
	return TEST_SOURCES.has(chapter)


static func count() -> int:
	return SOURCES.size()


## O nome que o jogador lê, também para o que só os testes abrem.
static func name_of(chapter: int) -> String:
	if chapter == TUTORIAL:
		return "Tutorial"
	if chapter == GALLERY:
		return "Playtest"
	return TEST_NAMES[chapter] if is_test(chapter) else NAMES[chapter - 1]


## Baús de coração dos capítulos do mundo antes deste, na distribuição
## linear. Fora de SOURCES (tutorial, galeria e dungeons de teste), zero. O
## treino soma esses corações à vida do começo, para cada capítulo ser jogado
## com a vida com que se chega a ele no jogo (world/chapter/chapter.gd).
static func hearts_before(chapter: int) -> int:
	if chapter < 1 or chapter > SOURCES.size():
		return 0
	var hearts := 0
	for index: int in chapter - 1:
		var prizes: Dictionary = (SOURCES[index] as Script).get_script_constant_map()["ITEMS"]
		for id: int in prizes.values():
			if id == Item.Id.HEART:
				hearts += 1
	return hearts


## Carrega o capítulo pelo número, ou o tutorial com TUTORIAL.
static func load_number(chapter: int) -> ChapterData:
	if chapter == GALLERY:
		return from_source(GALLERY_SOURCE, GALLERY)
	if chapter == TUTORIAL:
		return from_source(TUTORIAL_SOURCE, TUTORIAL)
	if TEST_SOURCES.has(chapter):
		return from_source(TEST_SOURCES[chapter], chapter)
	var known := clampi(chapter, 1, SOURCES.size())
	return from_source(SOURCES[known - 1], known)


## Lê as constantes de um arquivo de dados. Os testes usam esta função para
## abrir um capítulo que não está no jogo (tools/bench/bench_data.gd).
static func from_source(source: Script, chapter: int) -> ChapterData:
	var data := ChapterData.new()
	data.number = chapter
	var constants := source.get_script_constant_map()
	data.rows = constants["MAP"]
	data.blocks = constants["BLOCKS"]
	data.items = constants["ITEMS"]
	data.starting_tools = constants.get("STARTING_TOOLS", [])
	data.rooms = constants.get("ROOMS", [])
	data.goal = constants.get("GOAL", "")
	data.goal_tools = constants.get("GOAL_TOOLS", [])
	data.room_themes = constants.get("ROOM_THEMES", {})
	data.messages = constants.get("MESSAGES", {})
	data.no_damage = constants.get("NO_DAMAGE", false)
	data.waves = constants.get("WAVES", {})
	data.ways_down = constants.get("WAYS_DOWN", [])
	data.drops = constants.get("DROPS", {})
	data.floors = constants.get("FLOORS", {})
	data.slot_tools = constants.get("SLOT_TOOLS", {})
	data.one_crystal = constants.get("ONE_CRYSTAL", false)
	data.lasting_torches = constants.get("LASTING_TORCHES", false)
	data.plate_times = constants.get("PLATE_TIMES", {})
	data.torch_times = constants.get("TORCH_TIMES", {})
	data.same_maps = constants.get("SAME_MAPS", [])
	return data
