class_name Stairwells
extends CanvasLayer
## As escadas entre andares de uma dungeon e a passagem de um andar ao outro.
##
## Cada algarismo de MapLegend.STAIRWELLS aparece em dois lugares do mapa, sempre na
## parede do norte de uma sala: as duas pontas. Quem anda para o norte contra uma sai
## da outra, virado para o sul. O buraco que leva ao andar de baixo usa a mesma
## passagem.
##
## A tela escurece e clareia, sem deslizar, porque os andares ficam longe um do outro
## no mapa. O jogo para enquanto isso, e o HUD segue à vista, por cima.

## Segundos para escurecer e para clarear.
const FADE_TIME := 0.16
## Quanto o Giorgino entra pelo vão enquanto a tela escurece, em pixels.
const STEP_IN := 14.0
## Distância, em pixels, entre os pés e o vão a partir da qual ele entra.
const REACH := 4.0
## Meia altura dos pés do Giorgino.
const FEET_HALF := 6.0

## A casa ao pé da outra ponta, por casa do vão.
var _landings: Dictionary[Vector2i, Vector2i]
## As casas dos vãos que descem.
var _descents: Array[Vector2i] = []
## Quem acaba de sair de um vão só entra em outro depois de soltar o botão de subir,
## senão voltava na hora.
var _held := false
var _veil := ColorRect.new()


## ways_down traz o canto de cada vão que desce, como nos dados da dungeon.
func _init(map: ChapterMap, ways_down: Array) -> void:
	_landings = landings_in(map)
	for character: String in MapLegend.STAIRWELLS:
		for place: Rect2i in map.slot_groups(character):
			if place.position in ways_down:
				_descents.append_array(ChapterMap.cells_in(place))
	process_mode = Node.PROCESS_MODE_ALWAYS
	_veil.color = Color(Stage.CURTAIN_COLOR, 0.0)
	_veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_veil)


## A casa a que cada casa de escada entre andares leva: a que fica ao pé da outra ponta.
static func landings_in(map: ChapterMap) -> Dictionary[Vector2i, Vector2i]:
	var landings: Dictionary[Vector2i, Vector2i] = {}
	for character: String in MapLegend.STAIRWELLS:
		var ends := map.slot_groups(character)
		if ends.size() != 2:
			continue
		for end: int in 2:
			var there := ends[1 - end].position + Vector2i.DOWN
			for cell: Vector2i in ChapterMap.cells_in(ends[end]):
				landings[cell] = there + cell - ends[end].position
	return landings


## Onde o Giorgino sai, se ele está entrando numa escada, ou Vector2.INF.
func landing_for(player: Player) -> Vector2:
	var wants := Input.is_action_pressed(&"move_up")
	_held = _held and wants
	if _held or not wants or player.state != Player.State.WALK or player.is_floating():
		return Vector2.INF
	var cell := _cell_ahead(player)
	if player.facing != Vector2.UP or not _landings.has(cell):
		return Vector2.INF
	var aside := player.global_position.x - ChapterMap.center_of(cell).x
	return ChapterMap.center_of(_landings[cell]) + Vector2(aside, 0.0)


## Diz se a escada diante do Giorgino desce.
func goes_down(player: Player) -> bool:
	return _cell_ahead(player) in _descents


## A casa logo acima dos pés dele.
func _cell_ahead(player: Player) -> Vector2i:
	return ChapterMap.cell_of(player.global_position + Vector2.UP * (FEET_HALF + REACH))


## Verdadeiro com a tela toda escura, quando a troca de andar não se vê.
func is_dark() -> bool:
	return is_equal_approx(_veil.color.a, 1.0)


## Escurece, chama arrive com a tela escura e clareia. lead é quanto o Giorgino anda
## enquanto escurece.
func pass_through(player: Player, arrive: Callable, lead := Vector2.ZERO) -> void:
	_held = true
	get_tree().paused = true
	var closing := create_tween().set_parallel()
	closing.tween_property(_veil, ^"color:a", 1.0, FADE_TIME)
	closing.tween_property(player, ^"global_position", player.global_position + lead, FADE_TIME)
	await closing.finished
	arrive.call()
	get_tree().paused = false
	create_tween().tween_property(_veil, ^"color:a", 0.0, FADE_TIME)
