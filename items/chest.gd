class_name Chest
extends StaticBody2D
## Baú que guarda um item. Abre com um golpe de espada, e o item vai direto
## para o personagem. O conteúdo vem da tabela de itens do capítulo, nunca do
## mapa.
##
## A origem fica no centro da base, para a ordenação por profundidade.

signal opened(chest: Chest)

const SHEET := preload("res://art/chest.res")
const TWINKLE := preload("res://art/twinkle.res")
const LIGHT := Lighting.GOLD
const SIZE := Vector2(28.0, 20.0)
## Ticks do golpe até o item chegar ao Giorgino, e os da tampa, da subida e do
## voo até ele, no fim.
const SHOW_ITEM_TICKS := 70
const LID_TICKS := 5
const RISE_TICKS := 16
const TAKE_TICKS := 10
## De quantos em quantos ticks um risco de luz corre no ouro do fechado.
const GLEAM_EVERY := 180
## O item sai de dentro do baú e para logo acima da tampa, baixo o bastante
## para o HUD não o cobrir na fileira do alto de uma sala.
const ITEM_START := Vector2(0.0, -20.0)
const ITEM_TOP := Vector2(0.0, -48.0)
## Meio do corpo do Giorgino, a partir dos pés, onde o item termina.
const PLAYER_CHEST := Vector2(0.0, -16.0)
## O miolo do baú, que o HUD não pode esconder.
const CORE := Rect2(-8.0, -20.0, 16.0, 16.0)

## Nome do local na lógica do capítulo.
@export var location_id := ""
## Item guardado. É por ele que a partida salva reconhece o baú, então não muda ao abrir.
@export var item := Item.Id.NONE

var is_open := false

## O que ele de fato deu: a mola forte achada antes da mola é a mola.
var _given := Item.Id.NONE
var _open_tick := -1000


func _ready() -> void:
	add_child(BoxShape.standing(SIZE))


## Já entregou o item.
func is_spent() -> bool:
	return is_open and Clock.tick - _open_tick >= SHOW_ITEM_TICKS


## O lugar dele no mundo, até o item que sai dele.
func area() -> Rect2:
	var core := CORE.expand(ITEM_TOP) if is_open else CORE
	return Rect2(global_position + core.position, core.size)


## Começa aberto e vazio, num capítulo já vencido em que o item deste baú
## ficou com o personagem.
func open_silently() -> void:
	is_open = true
	queue_redraw()


## Só a espada abre o baú. Fogo e explosões não abrem, para que nenhum baú
## seja aberto do outro lado de uma parede ou de um bloqueio.
func take_hit(_amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if is_open or kind != Hit.Kind.SWORD:
		return
	is_open = true
	_open_tick = Clock.tick
	Sfx.play(&"chest_open", self)
	Lighting.burst(global_position + Vector2(0.0, -20.0), 110.0, LIGHT, SHOW_ITEM_TICKS)
	var player := Player.find(get_tree())
	if player:
		_given = Item.progressive(player.tool_bits(), item) as Item.Id
		player.give_item(_given)
	var shine := Shine.new()
	shine.position = ITEM_TOP
	shine.lasts = SHOW_ITEM_TICKS - TAKE_TICKS
	shine.shade = Chapter.theme_under(self, global_position).colors[0]
	add_child(shine)
	opened.emit(self)
	queue_redraw()


## Redesenha enquanto a luz corre no ouro e, aberto, enquanto o item aparece e mais uma vez
## depois, para apagá-lo.
func _physics_process(_delta: float) -> void:
	if not is_open:
		if _gleam_ticks() < SHEET.duration(&"closed"):
			queue_redraw()
		return
	var elapsed := Clock.tick - _open_tick
	if elapsed > SHOW_ITEM_TICKS + 1:
		return
	queue_redraw()
	if elapsed == SHOW_ITEM_TICKS:
		OneShot.spawn(self, TWINKLE, &"pop", global_position + _player_chest())
		var player := Player.find(get_tree())
		if player:
			player.art.gesture(&"cheer")


func _draw() -> void:
	var elapsed := Clock.tick - _open_tick
	var index := SHEET.frame(&"closed", _gleam_ticks())
	if is_open:
		index = SHEET.frame(&"open" if elapsed < SHOW_ITEM_TICKS else &"empty", elapsed)
	Footing.stand_box(self, SHEET, index, SIZE.x)
	if is_open and elapsed >= LID_TICKS and elapsed < SHOW_ITEM_TICKS:
		ToolIcons.draw(self, _given, _item_place(elapsed), Color.WHITE, ToolIcons.LARGE)


## Ticks desde que a luz correu no ouro pela última vez.
func _gleam_ticks() -> int:
	return CellLot.since_turn(ChapterMap.cell_of(global_position), GLEAM_EVERY)


## Lugar do item: salta de dentro do baú, passa um pouco do ponto e volta,
## espera no alto e voa para o Giorgino.
func _item_place(elapsed: int) -> Vector2:
	var rise := minf(float(elapsed - LID_TICKS) / RISE_TICKS, 1.0)
	var place: Vector2 = Tween.interpolate_value(
		ITEM_START, ITEM_TOP - ITEM_START, rise, 1.0, Tween.TRANS_BACK, Tween.EASE_OUT
	)
	var left := SHOW_ITEM_TICKS - elapsed
	if left < TAKE_TICKS:
		var flown := 1.0 - float(left) / TAKE_TICKS
		place = place.lerp(_player_chest(), flown * flown)
	return place


func _player_chest() -> Vector2:
	var player := Player.find(get_tree())
	return player.global_position - global_position + PLAYER_CHEST if player else ITEM_TOP
