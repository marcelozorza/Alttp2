class_name Loadout
## Que item está em cada botão (pedido de Marcelo em 2026-12-04). A espada
## fica fixa no seu botão (B no controle de SNES, A no de Xbox). Os outros três
## botões de face e, desde 2026-12-26, também o L e o R recebem um item cada,
## escolhido no menu de itens (ui/item_menu.gd), que abre com Select. Os nomes das
## ações seguem os botões do controle de SNES, o de Marcelo: item_y, item_x, item_a,
## item_l e item_r (X, Y, B, LB e RB no controle de Xbox).
##
## Nenhum item fica fora dos botões enquanto houver botão livre: o que ele acha vai
## sozinho para o primeiro.
##
## Vai para o arquivo com a partida salva. Um jogo novo volta à
## distribuição inicial, a mesma dos botões fixos de antes (Y chama, X bomba,
## A mola, o L e o R vazios), para nada mudar para quem não abrir o menu.

## Ações dos botões de item, na ordem em que o menu as mostra.
const SLOTS: Array[StringName] = [&"item_y", &"item_x", &"item_a", &"item_l", &"item_r"]
## Nome de cada botão no controle de SNES.
const SLOT_NAMES := {&"item_y": "Y", &"item_x": "X", &"item_a": "A", &"item_l": "L", &"item_r": "R"}
const DEFAULT := {
	&"item_y": Item.Id.FIRE,
	&"item_x": Item.Id.BOMB,
	&"item_a": Item.Id.SPRING,
	&"item_l": Item.Id.NONE,
	&"item_r": Item.Id.NONE,
}
## Casas da grade do menu, na ordem de leitura.
const GRID: Array[int] = [
	Item.Id.BOMB,
	Item.Id.FIRE,
	Item.Id.SPRING,
	Item.Id.BOOMERANG,
	Item.Id.FAN,
	Item.Id.EARS,
	Item.Id.LEASH,
	Item.Id.STRONG_SWORD,
]
## Itens passivos: aparecem na grade, mas não vão para botão.
const PASSIVE: Array[int] = [Item.Id.STRONG_SWORD]
const GRID_COLUMNS := 4

## Item de cada ação de botão. NONE deixa o botão vazio.
static var slots := DEFAULT.duplicate()
## Itens que o jogador já viu no menu de itens, nos bits de Item. Enquanto o
## Giorgino tem um item da grade fora dos botões e ainda não visto, o HUD
## lembra que o Select abre o menu (2026-12-05: o frisbee do canil, o quarto
## item, chegava sem botão e nada no jogo ensinava o Select).
static var seen := 0


## Volta à distribuição inicial. Chamado no jogo novo.
static func reset() -> void:
	slots = DEFAULT.duplicate()
	seen = 0


## O que uma partida salva guarda daqui.
static func snapshot() -> Dictionary:
	return {"slots": slots.duplicate(), "seen": seen}


## Volta à distribuição salva. O botão com um item que não vai a botão, ou que já está em
## outro, fica vazio.
static func restore(saved: Dictionary) -> void:
	reset()
	seen = saved.get("seen", 0)
	var chosen: Dictionary = saved.get("slots", DEFAULT)
	for action: StringName in SLOTS:
		slots[action] = Item.Id.NONE
	for action: StringName in SLOTS:
		var id: int = chosen.get(action, Item.Id.NONE)
		if id in GRID and id not in PASSIVE and slot_of(id).is_empty():
			slots[action] = id


## Marca como vistos os itens da grade que o teste diz que o Giorgino tem.
static func mark_seen(has_tool: Callable) -> void:
	for id: int in GRID:
		if has_tool.call(id):
			seen |= Item.bit(id)


## Primeiro item da grade que o Giorgino tem, fora dos botões, que não vai a
## botão e que ele ainda não viu no menu, ou NONE.
static func unseen_item(has_tool: Callable) -> int:
	for id: int in GRID:
		if id in PASSIVE or seen & Item.bit(id) != 0 or not slot_of(id).is_empty():
			continue
		if has_tool.call(id):
			return id
	return Item.Id.NONE


## Item do botão da ação, ou NONE.
static func item_for(action: StringName) -> int:
	return slots.get(action, Item.Id.NONE)


## Botão em que o item está, ou vazio se não estiver em nenhum.
static func slot_of(id: int) -> StringName:
	for action: StringName in SLOTS:
		if slots[action] == id:
			return action
	return &""


## Põe o item no botão da ação. Se ele já estava em outro botão, os dois
## botões trocam de item, para um item nunca ficar em dois botões. Se não estava, o que
## sai vai para o primeiro botão vazio.
static func assign(action: StringName, id: int) -> void:
	var previous := slot_of(id)
	if previous == action:
		return
	var displaced: int = slots[action]
	if previous.is_empty() and displaced != Item.Id.NONE:
		previous = slot_of(Item.Id.NONE)
	slots[action] = id
	if not previous.is_empty():
		slots[previous] = displaced


## Dá um botão a cada item da grade, entre os das ferramentas dadas, que ainda não tem um,
## enquanto houver botão livre.
static func place_owned(tools: int) -> void:
	for id: int in GRID:
		if tools & Item.bit(id) == 0 or id in PASSIVE or not slot_of(id).is_empty():
			continue
		var action := _free_slot(tools)
		if action.is_empty():
			return
		slots[action] = id


## O primeiro botão vazio ou, sem nenhum, o primeiro que só guarda o lugar de um item que
## o Giorgino ainda não tem.
static func _free_slot(tools: int) -> StringName:
	var empty := slot_of(Item.Id.NONE)
	if not empty.is_empty():
		return empty
	for action: StringName in SLOTS:
		if tools & Item.bit(slots[action]) == 0:
			return action
	return &""
