extends Node
## Medidas de cada semente, para escolher a dedo as sementes da cartela
## (progression/seed_deck.gd). Não muda nada no projeto.
##
##     godot --headless --path . res://tools/seed_pick.tscn -- 1 500
##
## Os números são a primeira semente do gerador e quantas medir. Com mais de dois números,
## mede só as sementes dadas. Cada semente
## vira uma linha "PICK", com campos separados por "|":
##
## - semente e vencível (a conferência de ponta a ponta do gerador);
## - rodadas: quantas vezes o jogador volta ao mundo com ferramenta nova até ter todas;
## - itens por rodada, e de que dungeons vêm os de cada rodada;
## - visitas: quantas dungeons é preciso abrir, rodada a rodada, para ganhar algo;
## - itens no lugar do jogo original;
## - corações ao alcance antes da segunda ferramenta;
## - o que se ganha em cada rodada, como "3D=BOMB", rodadas separadas por "/";
## - a tabela inteira (Randomizer.describe), para congelar na cartela.
##
## Os critérios de escolha, e por quê, ficam em docs/design.md, seção Modo randomizado.

const DEFAULT_FIRST := 1
const DEFAULT_COUNT := 200


func _ready() -> void:
	var numbers: Array[int] = []
	for argument: String in OS.get_cmdline_user_args():
		if argument.is_valid_int():
			numbers.append(int(argument))
	var first := numbers[0] if numbers.size() > 0 else DEFAULT_FIRST
	var count := numbers[1] if numbers.size() > 1 else DEFAULT_COUNT
	var chosen: Array[int] = []
	chosen.assign(range(first, first + count))
	if numbers.size() > 2:
		chosen = numbers
	var logics := {}
	var linear := {}
	for chapter: int in range(1, ChapterData.count() + 1):
		var data := ChapterData.load_number(chapter)
		logics[chapter] = ChapterLogic.new(data)
		linear[chapter] = data.items
	for seed_value: int in chosen:
		var table := Randomizer.generate(seed_value)
		print("PICK %s" % "|".join(measure(logics, linear, table, seed_value)))
	get_tree().quit()


## Os campos da linha de uma semente.
static func measure(
	logics: Dictionary, linear: Dictionary, table: Dictionary, seed_value: int
) -> Array[String]:
	var walk := walk_rounds(logics, table)
	var rounds: Array = walk[0]
	var sizes: Array[String] = []
	var places: Array[String] = []
	var found: Array[String] = []
	var visits := 0
	var tools := 0
	for gained: Array in rounds:
		sizes.append(str(gained.size()))
		var names: Array[String] = []
		for slot: Array in gained:
			var item: int = table[slot[0]][slot[1]]
			var progressive := Item.progressive(tools, item)
			tools = Item.collect(tools, item)
			names.append("%d%s=%s" % [slot[0], slot[1], Item.Id.keys()[progressive]])
		found.append(" ".join(names))
		var chapters := {}
		for slot: Array in gained:
			chapters[slot[0]] = true
		var visited: Array = chapters.keys()
		visited.sort()
		visits += visited.size()
		places.append("".join(visited.map(func(c: int) -> String: return str(c))))
	var same := 0
	for chapter: int in table:
		for letter: String in table[chapter]:
			var item: int = table[chapter][letter]
			if item in Randomizer.PROGRESSION and linear[chapter].get(letter) == item:
				same += 1
	return [
		str(seed_value),
		str(Randomizer.verify(logics, table)),
		str(rounds.size()),
		",".join(sizes),
		",".join(places),
		str(visits),
		str(same),
		str(walk[1]),
		str(walk[2]),
		"/".join(found),
		Randomizer.describe(table),
	]


## Joga a semente como a lógica, em rodadas: em cada uma, pega tudo o que é garantido com
## as ferramentas ganhas fora de cada dungeon até o começo da rodada. Devolve as rodadas,
## cada uma com os baús de item de progressão ganhos nela ([capítulo, letra]), os corações
## ganhos antes da segunda ferramenta e se a semente termina com tudo.
static func walk_rounds(logics: Dictionary, table: Dictionary) -> Array:
	var found: Array = []
	var taken := {}
	var rounds: Array = []
	var hearts := 0
	var chapters: Array = logics.keys()
	chapters.sort()
	while true:
		var gained: Array = []
		for chapter: int in chapters:
			var tools := 0
			for slot: Array in found:
				if slot[0] != chapter:
					tools = Item.collect(tools, table[slot[0]][slot[1]])
			for letter: String in (logics[chapter] as ChapterLogic).guaranteed(
				table[chapter], tools
			):
				var key := [chapter, letter]
				if taken.has(key):
					continue
				taken[key] = true
				var item: int = table[chapter].get(letter, Item.Id.NONE)
				if item in Randomizer.PROGRESSION:
					gained.append(key)
				elif item == Item.Id.HEART and rounds.size() < 1:
					hearts += 1
		if gained.is_empty():
			break
		rounds.append(gained)
		found.append_array(gained)
	var total := 0
	for chapter: int in table:
		for letter: String in table[chapter]:
			if table[chapter][letter] in Randomizer.PROGRESSION:
				total += 1
	return [rounds, hearts, found.size() == total]
