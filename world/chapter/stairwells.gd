class_name Stairwells
extends CanvasLayer
## As escadas entre andares de uma dungeon e a passagem de um andar ao outro.
##
## Cada algarismo de MapLegend.STAIRWELLS aparece em dois lugares do mapa, as duas pontas de uma
## escada (obstacles/stairwell.gd), cada uma em duas por duas casas do piso. Quem anda para o
## norte contra as duas de baixo de uma sai ao pé da outra, virado para o sul. O buraco que leva
## ao andar de baixo usa a mesma passagem.
##
## A tela escurece e clareia, sem deslizar, porque os andares ficam longe um do outro
## no mapa. O jogo para enquanto isso, e o HUD segue à vista, por cima.

## Segundos para escurecer e para clarear.
const FADE_TIME := 0.16
## Quanto o Giorgino sobe no primeiro degrau enquanto a tela escurece, em pixels.
const STEP_IN := 14.0
## Distância, em pixels, entre os pés e a escada a partir da qual ele entra.
const REACH := 4.0
## Meia altura dos pés do Giorgino.
const FEET_HALF := 6.0
## Quanto ele sai para o lado do meio da outra ponta, em pixels a partir do meio da casa: na
## frente da entrada, sem passar para a casa vizinha.
const INWARD := 12.0

## A casa ao pé da outra ponta, por casa de entrada.
var _landings: Dictionary[Vector2i, Vector2i]
## O meio da entrada da escada de cada uma, de um lado ao outro, em pixels do mundo.
var _gates: Dictionary[Vector2i, float] = {}
## As casas de entrada das que descem.
var _descents: Array[Vector2i] = []
## Quem acaba de sair de uma escada só entra em outra depois de soltar o botão de subir,
## senão voltava na hora.
var _held := false
var _veil := ColorRect.new()


## ways_down traz o canto de cada ponta que desce, como nos dados da dungeon.
func _init(map: ChapterMap, ways_down: Array) -> void:
	_landings = landings_in(map)
	for character: String in MapLegend.STAIRWELLS:
		for place: Rect2i in map.slot_groups(character):
			var goes_up := place.position not in ways_down
			var gate := ChapterMap.pixels_of(place).get_center().x
			for cell: Vector2i in _doorstep_of(place):
				_gates[cell] = gate + (Stairwell.CLIMB_ASIDE if goes_up else 0.0)
				if not goes_up:
					_descents.append(cell)
	process_mode = Node.PROCESS_MODE_ALWAYS
	_veil.color = Color(Stage.CURTAIN_COLOR, 0.0)
	_veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_veil)


## A casa a que cada casa de entrada de uma escada leva: a que fica ao pé da outra ponta.
static func landings_in(map: ChapterMap) -> Dictionary[Vector2i, Vector2i]:
	var landings: Dictionary[Vector2i, Vector2i] = {}
	for character: String in MapLegend.STAIRWELLS:
		var ends := map.slot_groups(character)
		if ends.size() != 2:
			continue
		for end: int in 2:
			var doorstep := _doorstep_of(ends[end])
			var foot := _doorstep_of(ends[1 - end])
			for i: int in doorstep.size():
				landings[doorstep[i]] = foot[i] + Vector2i.DOWN
	return landings


## As casas por onde se entra numa ponta: a fileira de baixo dela.
static func _doorstep_of(place: Rect2i) -> Array[Vector2i]:
	return ChapterMap.cells_in(Rect2i(place.position.x, place.end.y - 1, place.size.x, 1))


## Onde o Giorgino sai, se ele está entrando numa escada, ou Vector2.INF.
func landing_for(player: Player) -> Vector2:
	var wants := Input.is_action_pressed(&"move_up")
	_held = _held and wants
	if _held or not wants or player.state != Player.State.WALK or not _can_step_in(player):
		return Vector2.INF
	var cell := _cell_ahead(player)
	if player.facing != Vector2.UP or not _landings.has(cell):
		return Vector2.INF
	var inward := INWARD if _landings.has(cell + Vector2i.RIGHT) else -INWARD
	return ChapterMap.center_of(_landings[cell]) + Vector2(inward, 0.0)


## Com os pés no chão, ou voando com as orelhas: o voo acaba ao entrar (Chapter._step_out).
## Quem pula ou vem puxado pela guia, não.
func _can_step_in(player: Player) -> bool:
	return not player.is_floating() or (player.belt.is_flying() and not player.is_airborne())


## Diz se a escada diante do Giorgino desce.
func goes_down(player: Player) -> bool:
	return _cell_ahead(player) in _descents


## Quanto o Giorgino anda para entrar na escada diante dele, até o meio da entrada.
func way_in(player: Player) -> Vector2:
	var gate: float = _gates[_cell_ahead(player)]
	return Vector2(gate - player.global_position.x, -STEP_IN)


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
