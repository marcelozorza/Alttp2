class_name Loadout
## Que item está em cada botão (pedido de Marcelo em 2026-12-04). A espada
## fica fixa no seu botão (B no controle de SNES, A no de Xbox). Os outros três
## botões de face recebem um item cada, escolhido no menu de itens
## (ui/item_menu.gd), que abre com Select. Os nomes das ações seguem os botões
## do controle de SNES, o de Marcelo: item_y, item_x e item_a (X, Y e B no
## controle de Xbox).
##
## Fica só na memória, como o resto do progresso: um jogo novo volta à
## distribuição inicial, a mesma dos botões fixos de antes (Y chama, X bomba,
## A mola), para nada mudar para quem não abrir o menu.

## Ações dos botões de item, na ordem em que o menu as mostra.
const SLOTS: Array[StringName] = [&"item_y", &"item_x", &"item_a"]
## Nome de cada botão no controle de SNES.
const SLOT_NAMES := {&"item_y": "Y", &"item_x": "X", &"item_a": "A"}
const DEFAULT := {&"item_y": Item.Id.FIRE, &"item_x": Item.Id.BOMB, &"item_a": Item.Id.SPRING}
## Casas da grade do menu, na ordem de leitura.
const GRID: Array[int] = [
	Item.Id.BOMB,
	Item.Id.FIRE,
	Item.Id.SPRING,
	Item.Id.BOOMERANG,
	Item.Id.FAN,
	Item.Id.EARS,
	Item.Id.LEASH,
	Item.Id.FUSION,
]
## Itens passivos: aparecem na grade, mas não vão para botão.
const PASSIVE: Array[int] = [Item.Id.FUSION]
const GRID_COLUMNS := 4

## Item de cada ação de botão. NONE deixa o botão vazio.
static var slots := DEFAULT.duplicate()


## Volta à distribuição inicial. Chamado no jogo novo.
static func reset() -> void:
	slots = DEFAULT.duplicate()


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
## botões trocam de item, para um item nunca ficar em dois botões.
static func assign(action: StringName, id: int) -> void:
	var previous := slot_of(id)
	if previous == action:
		return
	if not previous.is_empty():
		slots[previous] = slots[action]
	slots[action] = id
