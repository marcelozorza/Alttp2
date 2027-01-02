class_name Leash
extends Node2D
## Guia retrátil: a coleira com guia que o Giorgino lança como um gancho
## (decisão de 2026-12-04). A ponta, uma coleira, sai reta na direção da
## frente até REACH pixels (7 casas) em OUT_TICKS ticks, com a guia desenhada
## até o Giorgino, e volta se não prender em nada. Uma de cada vez, sem
## cargas, e o Giorgino não anda enquanto ela está fora (Leash.is_out).
##
## Ela passa por cima do gradil de lanças da beira dos buracos (obstacles/pit_railing.gd), que
## barra o pulo e o voo (Marcelo, 2026-12-27: "como é que a gente mostra para a pessoa que a
## guia passa por cima da lança?"). O gancho das estacas fica acima das pontas, a guia voa em
## arco até ele, e o Giorgino vai atrás no mesmo arco, com a sombra no chão. Lá no alto ele
## também passa por cima dos inimigos comuns, como no pulo.
##
## O que a ponta encontra decide o resto:
## - Estaca (objects/stake.gd): puxa o Giorgino em linha reta até a casa
##   diante dela, a PULL_SPEED em média, por cima de buracos: durante o puxão ele
##   flutua (Player.floating_sources). Uma parede no caminho, como a grade
##   verde que fechou, encerra o puxão, e ele cai onde estiver.
## - Inimigo comum leve: vem preso na ponta até perto do Giorgino e fica
##   atordoado STUN_TIME segundos. Pesados, com raiz e chefes: a guia volta.
## - Ossinho de vida solto: vem preso na ponta até o Giorgino, que o pega.
## - Manivela da sala da toupeira (mechanics/wall_crank.gd): prende no gancho do cabo e o puxa
##   até embaixo.
## - Qualquer outra coisa sólida, como o bloco pesado, que só se empurra: a guia volta.
##
## O nó fica na camada dos objetos, na origem (no mundo de fora, na linha em que se
## ordena com os prédios, _sort), e desenha em coordenadas do mundo. A posição da ponta é a do
## chão, e o desenho fica um pouco acima.

enum State { OUT, BACK, PULL, CRANK, DROP }

const GROUP := &"leashes"
const TIP_TEXTURE := preload("res://art/leash_tip.res")
## A argola encaixada no gancho da estaca, que lhe tapa a metade de trás.
const HELD_TEXTURE := preload("res://art/leash_held.res")
## Presa no gancho, onde a fita acaba, a partir do meio da argola: na beira do lado de cá ou,
## vinda do norte, no alto do gancho, que passa na frente dela.
const HELD_END: Dictionary[Vector2, Vector2] = {
	Vector2.DOWN: Vector2(4.0, -16.0),
	Vector2.UP: Vector2(0.0, 6.0),
	Vector2.LEFT: Vector2(7.0, 0.0),
	Vector2.RIGHT: Vector2(-7.0, 0.0),
}
const SPARK := preload("res://art/hit_spark.res")
const LINE_COLOR := Color("#ec7c9b")
const LINE_SHADE := Color("#5a1c46")
const LINE_LIGHT := Color("#ffc0c8")
const LINE_WIDTH := 2.0
## Um pixel de arte, para o brilho da costura.
const STITCH := ArtTexture.PIXEL
## A sombra dela no chão, e a mesma na neve, azul como as outras de lá.
const LINE_SHADOW := Color("#120d18", 0.46)
const LINE_SHADOW_SNOW := Color("#37608f", 0.46)
## Nas dungeons a guia se desenha por cima de todos. Presa em alguém ou na estaca, a sombra
## dela acaba esta distância antes, em pixels, para não riscar as patas nem o pé da estaca.
const HELD_HALF := 16.0
## Pedaços da guia desenhada, quanto ela cede no meio quando volta solta e quanto disso cede
## por tick, para não passar de esticada a frouxa de um quadro para o outro.
const LINE_PARTS := 14
const LINE_SLACK := 7.0
const SLACK_STEP := 1.5
## Alcance, em pixels: 7 casas.
const REACH := 224.0
## Ticks da ida até o alcance, 0,25 s. A volta tem a mesma velocidade.
const OUT_TICKS := 15
## Pedaços em que o passo de cada tick é conferido, para a ponta não pular
## por cima de nada fino.
const SUBSTEPS := 2
## Velocidade média do puxão até a estaca, em pixels por segundo: 8 casas. Ele sai e chega
## devagar, para subir antes das lanças de cá e descer depois das de lá.
const PULL_SPEED := 256.0
## A que altura os pés dele passam no alto do arco, em pixels, e quanto ela cai por tick quando
## algo no caminho interrompe o puxão. As lanças têm 16.
const PULL_HEIGHT := 34.0
const DROP_STEP := 4.0
## De onde a guia sai: a pata estendida, em relação aos pés do Giorgino. De costas o
## corpo tapa a pata, e a guia só aparece acima da cabeça.
const HANDS := {
	Vector2.DOWN: Vector2(0.0, -4.0),
	Vector2.UP: Vector2(0.0, -30.0),
	Vector2.LEFT: Vector2(-10.0, -7.0),
	Vector2.RIGHT: Vector2(10.0, -7.0),
}
## Altura do desenho da ponta acima do chão, e a de quando passa por cima de um gradil ou do
## buraco entre dois. A que distância deles, em pixels, ela começa a subir e já está lá em
## cima, e em quantos ela sai da pata.
const TIP_HEIGHT := 10.0
const OVER_RAILING := 32.0
const LIFT_FROM := 60.0
const LIFT_TO := 18.0
const LEAVE := 24.0
## O arco da ponta até um gancho: quanto ele passa da linha reta no meio, e a que altura, acima
## do lugar em que a argola fica, ela chega, para cair por cima da ponta dele.
const FLIGHT_ARC := 22.0
const OVER_HOOK := 20.0
## Tamanho da ponta para a colisão.
const TIP_SIZE := Vector2(12.0, 12.0)
## Inimigo comum até esta massa vem com a guia. O minion, o morcego e a
## gosma de gelo passam, o lobo e o tatu não.
const LIGHT_MASS := 1.0
const STUN_TIME := 1.0
## Distância do Giorgino em que o inimigo trazido é solto.
const DRAG_STOP := 30.0
## Distância da ponta em que um ossinho solto é pego.
const BONE_RADIUS := 14.0

## Quem lançou e a direção, uma das 4 retas. Quem cria preenche.
var player: Player
var direction := Vector2.RIGHT

var _state := State.OUT
var _slack := 0.0
## Ponta, no chão, em coordenadas do mundo.
var _tip := Vector2.ZERO
var _traveled := 0.0
## Inimigo ou ossinho que volta preso na ponta.
var _carried: Node2D
## O puxão: para onde, de que distância, em quantos ticks e quantos já foram.
var _pull_target := Vector2.ZERO
var _pull_length := 0.0
var _pull_ticks := 0
var _pulled := 0
## Quanto o corpo dele está acima do chão, em pixels.
var _lift := 0.0
## Onde a argola fica presa, a partir do ponto do chão embaixo dela (Stake.grip).
var _held := Vector2.ZERO
## A distância até o gancho em que a ponta vai prender e a altura a que chega nele, ou zero se
## não há nenhum, e a do primeiro e do último gradil no caminho.
var _goal := 0.0
var _goal_height := 0.0
## Quanto o gancho fica para o lado da reta em que ela voa, para cima ou para baixo.
var _goal_aside := 0.0
var _first_rail := INF
var _last_rail := -INF
## A manivela em que ela está presa.
var _crank: WallCrank
var _floating := false
## Fora das dungeons, onde há prédio por trás do qual se passa.
var _outdoors := false
var _shape := RectangleShape2D.new()


## Lança a guia do Giorgino na direção da frente. Lançar encerra a corrida,
## porque a direção lida fica zerada enquanto a guia está fora.
static func launch(thrower: Player) -> Leash:
	var leash := Leash.new()
	leash.player = thrower
	leash.direction = thrower.facing
	thrower.get_parent().add_child(leash)
	Sfx.play(&"leash_throw")
	return leash


## A última guia que o Giorgino lançou, enquanto ela está em cena.
static func of(thrower: Player) -> Leash:
	# Quase sempre não há guia nenhuma, e o Giorgino pergunta várias vezes por tick.
	if not thrower.get_tree().has_group(GROUP):
		return null
	var last: Leash
	for node: Node in thrower.get_tree().get_nodes_in_group(GROUP):
		var leash := node as Leash
		if leash and leash.player == thrower and not leash.is_queued_for_deletion():
			last = leash
	return last


## Verdadeiro enquanto a guia do Giorgino está fora: ele não anda.
static func is_out(thrower: Player) -> bool:
	return of(thrower) != null


func _ready() -> void:
	add_to_group(GROUP)
	_shape.size = TIP_SIZE
	_tip = player.global_position + direction * 8.0
	_outdoors = Chapter.find(get_tree()) == null
	if _outdoors:
		_sort()
	else:
		top_level = true
		global_position = Vector2.ZERO
		z_index = 1
	_look_ahead()


func _exit_tree() -> void:
	_release()


## Verdadeiro enquanto a guia puxa o Giorgino até uma estaca.
func is_pulling() -> bool:
	return _state == State.PULL


func _physics_process(_delta: float) -> void:
	if not is_instance_valid(player) or player.is_dead():
		_finish()
		return
	match _state:
		State.OUT:
			_advance_out()
		State.BACK:
			_advance_back()
		State.PULL:
			_advance_pull()
		State.CRANK:
			# Ela volta de onde o cabo parou.
			_aim_at(_crank, _tip)
			if not _crank.is_turning():
				_state = State.BACK
		State.DROP:
			_advance_drop()
	# O personagem acabou de posicionar o desenho neste tick: sobe por cima.
	player.art.position.y -= _lift
	var loose := _state == State.BACK and not is_instance_valid(_carried)
	_slack = move_toward(_slack, LINE_SLACK, SLACK_STEP) if loose else 0.0
	if _outdoors:
		_sort()
	queue_redraw()


## No mundo de fora ela entra na fila da profundidade, na linha do pé dele ou da ponta, a que
## estiver mais ao sul: quem a joga por trás de um prédio a vê sumir atrás dele.
func _sort() -> void:
	position = ArtTexture.pixel(Vector2(0.0, maxf(player.global_position.y, _tip.y) + 1.0))


func _advance_out() -> void:
	var step := REACH / OUT_TICKS / SUBSTEPS
	for _i: int in SUBSTEPS:
		var length := minf(step, REACH - _traveled)
		_tip += direction * length
		_traveled += length
		if _probe():
			return
		if _traveled >= REACH:
			_state = State.BACK
			return


## Volta até a mão, trazendo o que estiver preso.
func _advance_back() -> void:
	var to_hand := player.global_position - _tip
	var step := REACH / OUT_TICKS
	if to_hand.length() <= step:
		_tip = player.global_position
		_drag_carried()
		_finish()
		return
	_tip += to_hand.normalized() * step
	_drag_carried()


## Puxa o Giorgino pelo arco. Ele chega no tempo certo mesmo contra o vento de um ventilador.
func _advance_pull() -> void:
	_pulled += 1
	var t := minf(float(_pulled) / _pull_ticks, 1.0)
	_lift = PULL_HEIGHT * sqrt(sin(PI * t))
	var to_target := _pull_target - player.global_position
	var left := _pull_length * (1.0 - smoothstep(0.0, 1.0, t))
	var step := to_target.limit_length(maxf(to_target.length() - left, 0.0))
	if player.move_and_collide(step):
		_state = State.DROP
	elif t >= 1.0:
		_land()


## Algo o parou no ar, e ele desce ali mesmo. Se há um buraco embaixo, cai nele.
func _advance_drop() -> void:
	_lift = move_toward(_lift, 0.0, DROP_STEP)
	if _lift <= 0.0:
		_land()


## De volta ao chão.
func _land() -> void:
	_lift = 0.0
	player.leap.touch_down()
	player.art.gesture(&"land")
	_finish()


## Procura o que a ponta toca agora. Devolve verdadeiro se a ida acabou.
func _probe() -> bool:
	var bone := _bone_near()
	if bone:
		_carried = bone
		_state = State.BACK
		Sfx.play(&"leash_snap")
		return true
	var target := _touched(_tip)
	if not target:
		return false
	if target is Stake:
		_start_pull(target as Stake)
	else:
		_hook(target)
	return true


## O que a ponta tocaria neste ponto do chão, ou null. O gradil dos buracos não conta, e a
## estaca vale antes de qualquer parede encostada nela.
func _touched(point: Vector2) -> Object:
	var probe := Probe.new(_shape, point, [player.get_rid()])
	probe.collision_mask = Layers.SCENERY | Layers.ENEMY
	var first: Object = null
	for target: Object in probe.touched(self, 8):
		if target is Stake:
			return target
		if not first and not target is PitRailing:
			first = target
	return first


## Olha o caminho antes de a ponta sair, para o arco dela acabar no gancho que ela vai pegar ou
## subir por cima dos gradis. É só desenho: quem decide onde ela prende é o voo.
func _look_ahead() -> void:
	for railing: PitRailing in get_tree().get_nodes_in_group(PitRailing.GROUP):
		var offset := railing.global_position - player.global_position
		if absf(offset.cross(direction)) < ChapterMap.TILE / 2.0 and offset.dot(direction) > 0.0:
			_first_rail = minf(_first_rail, offset.dot(direction))
			_last_rail = maxf(_last_rail, offset.dot(direction))
	var step := REACH / OUT_TICKS / SUBSTEPS
	for i: int in OUT_TICKS * SUBSTEPS:
		var point := _tip + direction * step * (i + 1)
		var target := _touched(point)
		var crank := WallCrank.facing(self, point) if target else null
		if crank:
			_aim_at(crank, point)
		elif target is Stake:
			var stake := target as Stake
			var foot := ChapterMap.center_of(stake.cell())
			_goal = (foot - player.global_position).dot(direction)
			_goal_height = OVER_HOOK - stake.grip.y
		if target:
			return


## Faz o arco acabar no gancho da manivela, com a ponta no ponto do chão em que ela a alcança.
func _aim_at(crank: WallCrank, point: Vector2) -> void:
	_goal = (point - player.global_position).dot(direction)
	_goal_height = point.y - crank.grip().y
	_goal_aside = crank.grip().x - point.x


func _hook(target: Object) -> void:
	_crank = WallCrank.facing(self, _tip)
	if _crank:
		_state = State.CRANK
		_crank.turn()
		Sfx.play(&"leash_snap")
		return
	_state = State.BACK
	if target is Enemy:
		var enemy := target as Enemy
		if enemy.mass <= LIGHT_MASS and not enemy.rooted and not enemy.is_dead():
			enemy.stun(STUN_TIME)
			_carried = enemy
			Sfx.play(&"leash_snap")
		else:
			Sfx.play(&"immune")
			_clink()
	else:
		Sfx.play(&"bump")
		_clink()


## A faísca de quem bate no que é duro, a mesma da espada.
func _clink() -> void:
	OneShot.spawn(player, SPARK, &"clink", _drawn_tip() + direction * TIP_SIZE.x / 2.0)


## Ossinho de vida solto perto da ponta.
func _bone_near() -> BoneDrop:
	for node: Node in get_tree().get_nodes_in_group("bone_drops"):
		var bone := node as BoneDrop
		if bone and bone.global_position.distance_to(_tip) <= BONE_RADIUS:
			return bone
	return null


## Leva junto o que voltou preso na ponta. O inimigo é solto perto do
## Giorgino, ou ao bater em algo no caminho. O ossinho vai até a mão, onde o
## próprio ossinho se deixa pegar.
func _drag_carried() -> void:
	if not is_instance_valid(_carried):
		_carried = null
		return
	if _carried is BoneDrop:
		_carried.global_position = _tip
		return
	var enemy := _carried as Enemy
	if enemy.is_dead():
		_carried = null
		return
	var to_player := player.global_position - enemy.global_position
	var room := to_player.length() - DRAG_STOP
	var wanted := _tip - enemy.global_position
	if room <= 0.0:
		_carried = null
		return
	var motion := wanted.limit_length(room)
	if enemy.move_and_collide(motion):
		_carried = null


## Prende na estaca: o Giorgino vai até a casa diante dela, no lado de onde
## veio a guia, flutuando, por cima dos inimigos e do gradil.
func _start_pull(stake: Stake) -> void:
	var cell := stake.cell()
	var landing := cell - Vector2i(direction)
	_pull_target = ChapterMap.center_of(landing)
	_pull_length = player.global_position.distance_to(_pull_target)
	_pull_ticks = maxi(GameMath.ticks(_pull_length / PULL_SPEED), 1)
	_tip = ChapterMap.center_of(cell)
	_held = stake.grip
	_state = State.PULL
	_floating = true
	player.floating_sources += 1
	player.leap.carried = true
	for railing: PitRailing in get_tree().get_nodes_in_group(PitRailing.GROUP):
		player.add_collision_exception_with(railing)
	Sfx.play(&"leash_snap")
	Sfx.play(&"leash_reel")


## O Giorgino deixa de estar no ar por conta da guia.
func _release() -> void:
	_lift = 0.0
	if _floating and is_instance_valid(player):
		player.floating_sources -= 1
		player.leap.carried = false
		for railing: PitRailing in get_tree().get_nodes_in_group(PitRailing.GROUP):
			player.remove_collision_exception_with(railing)
	_floating = false


func _finish() -> void:
	_release()
	queue_free()


func _draw() -> void:
	if not is_instance_valid(player) or _state == State.DROP:
		return
	var paw := ArtTexture.pixel(player.global_position + HANDS[direction] - Vector2(0.0, _lift))
	var tip := ArtTexture.pixel(_drawn_tip())
	if (tip - paw).dot(direction) < 0.0:
		return
	paw -= position
	tip -= position
	var hooked := _state == State.PULL or _state == State.CRANK
	var holds := hooked or is_instance_valid(_carried)
	if not holds:
		GroundShadow.draw(self, _tip - position, 14.0)
	var end := ArtTexture.pixel(_tip).x - direction.x * (HELD_HALF if holds else 0.0)
	if (end - paw.x) * direction.x > 0.0:
		_draw_strap_shadow(paw.x, end)
	_draw_strap(paw, tip + HELD_END[direction] if hooked else tip)
	draw_texture(HELD_TEXTURE if hooked else TIP_TEXTURE, tip - TIP_TEXTURE.get_size() / 2.0)


## A ponta fica um pouco acima do chão, ou encaixada no gancho da estaca ou da manivela.
func _drawn_tip() -> Vector2:
	if _state == State.CRANK:
		return _crank.grip()
	if _state == State.PULL:
		return _tip + _held
	var along := (_tip - player.global_position).dot(direction)
	var aside := _goal_aside * clampf(along / _goal, 0.0, 1.0) if _goal > 0.0 else 0.0
	return _tip + Vector2(aside, -_height(along))


## Altura da ponta a along pixels de quem a lançou, na ida e na volta.
func _height(along: float) -> float:
	if _goal > 0.0:
		var t := clampf(along / _goal, 0.0, 1.0)
		return lerpf(TIP_HEIGHT, _goal_height, t) + FLIGHT_ARC * 4.0 * t * (1.0 - t)
	var over := smoothstep(LIFT_FROM, LIFT_TO, maxf(_first_rail - along, along - _last_rail))
	return lerpf(TIP_HEIGHT, OVER_RAILING, over * smoothstep(0.0, LEAVE, along))


## A linha escura no chão embaixo da guia, casa por casa, porque sobre um buraco não há chão.
## De pé na tela, a própria guia a cobre.
func _draw_strap_shadow(from: float, to: float) -> void:
	var chapter := Chapter.find(get_tree())
	var ground := ArtTexture.pixel(_tip) - position
	var tint := LINE_SHADOW_SNOW if CastShadows.is_on_snow(self, ground) else LINE_SHADOW
	var y := ground.y
	var start := minf(from, to)
	var end := maxf(from, to)
	for column: int in range(floori(start / ChapterMap.TILE), ceili(end / ChapterMap.TILE)):
		if chapter and not chapter.map.is_firm(Vector2i(column, floori(y / ChapterMap.TILE))):
			continue
		var left := maxf(start, column * ChapterMap.TILE)
		var right := minf(end, (column + 1) * ChapterMap.TILE)
		draw_rect(Rect2(left, y, right - left, 2.0 * ArtTexture.PIXEL), tint)


## A guia entre a pata e a ponta: contorno, fita e o brilho da costura.
func _draw_strap(from: Vector2, to: Vector2) -> void:
	var points := PackedVector2Array()
	for part: int in LINE_PARTS + 1:
		var t := float(part) / LINE_PARTS
		points.append(ArtTexture.pixel(from.lerp(to, t) + Vector2(0.0, _sag(t))))
	draw_polyline(points, LINE_SHADE, LINE_WIDTH * 2.0)
	draw_polyline(points, LINE_COLOR, LINE_WIDTH)
	for part: int in range(0, LINE_PARTS, 2):
		var lift := Vector2(0.0, -STITCH)
		draw_line(points[part] + lift, points[part + 1] + lift, LINE_LIGHT, STITCH)


## Quanto a fita fica abaixo da linha reta em t, de 0 na pata a 1 na ponta. Solta, ela cede. No
## ar, segue o arco que a ponta fez, e presa em algo está esticada.
func _sag(t: float) -> float:
	var sag := _slack * 4.0 * t * (1.0 - t)
	if direction.y != 0.0 or (_state != State.OUT and _state != State.BACK):
		return sag
	var along := (_tip - player.global_position).dot(direction)
	return sag + lerpf(TIP_HEIGHT, _height(along), t) - _height(along * t)
