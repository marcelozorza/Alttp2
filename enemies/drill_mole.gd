class_name DrillMole
extends Boss
## Chefe da Mina Funda, a dungeon 7 (2026-12-04): a toupeira gigante de broca,
## de capacete de mineiro. É o exame da guia retrátil.
##
## O ciclo: ela se enterra, e um monte de terra corre debaixo do chão atrás
## do Giorgino. O monte treme e pisca em amarelo, e ela sai do chão com a
## broca, ferindo quem estiver em cima (o pulo da mola escapa). Enterra-se de
## novo e reaparece agarrada a uma parede da sala, acima do fosso de buraco,
## fora do alcance da espada. De lá derruba pedras do teto sobre o Giorgino,
## com a sombra no chão de aviso. Se ninguém a tira de lá, ela volta para
## debaixo do chão e o ciclo recomeça.
##
## A guia presa no capacete a arranca da parede: ela voa até o meio da sala e
## fica tonta, de olhos em xis, e só aí a espada fere. Cada vez que fica
## tonta, ela aguenta no máximo stun_damage_cap de dano e se enterra de novo,
## então a vida dá de 3 a 4 ciclos. Fogo e bomba não a ferem.
##
## A guia (items/leash.gd) prende em estacas: no capacete dela, enquanto está
## agarrada, há uma estaca invisível (objects/stake.gd). Quando a guia começa
## o puxão nela, a toupeira desliga a guia antes que o Giorgino saia do lugar
## e é ela quem vem.
##
## Desenhos em art/source/drill_mole_*.txt, de tools/art/mine.py, provisórios.
## Os quadros ficam aqui, e não nos BossFrames do chefe comum, porque os
## estados são outros.

enum Phase { DORMANT, DIG, TUNNEL, WARN, ERUPT, CLING, YANK, DIZZY, DEAD }

const WALK := preload("res://art/drill_mole_walk.svg")
const STEP := preload("res://art/drill_mole_step.svg")
const WINDUP := preload("res://art/drill_mole_windup.svg")
const CLING_ART := preload("res://art/drill_mole_cling.svg")
const DIZZY_ART := preload("res://art/drill_mole_dizzy.svg")
const DIG_ART := preload("res://art/drill_mole_dig.svg")
const MOUND := preload("res://art/drill_mole_mound.svg")
const LEASH_COLOR := Color("#b9824e")
const STAR_COLOR := Color("#fff1a8")
const ROCK_COLOR := Color("#7c7b99")
const ROCK_EDGE := Color("#1e181e")
const SHADOW_COLOR := Color(0.0, 0.0, 0.0, 0.4)
## Tamanho da estaca do capacete, que a ponta da guia toca.
const HOOK_SIZE := Vector2(30.0, 30.0)
## Altura do capacete acima da origem, para o desenho da guia no puxão.
const HELMET_HEIGHT := 56.0
## Ticks da pedra caindo do teto, com a sombra crescendo, e da queda final.
const ROCK_TICKS := 48
const ROCK_FALL_TICKS := 10
const ROCK_RADIUS := 16.0
## Raio em que a saída da broca fere.
const ERUPT_RADIUS := 34.0
## Vezes que ela sai do chão atrás do Giorgino antes de subir na parede.
const ERUPTIONS_PER_CYCLE := 2

@export_group("Toupeira")
## Velocidade do monte de terra debaixo do chão, em pixels por segundo.
@export_range(10.0, 400.0, 1.0) var tunnel_speed := 120.0
## Segundos correndo debaixo do chão antes do aviso.
@export_range(0.2, 5.0, 0.1) var tunnel_time := 1.6
## Segundos do aviso, com o monte tremendo no lugar.
@export_range(0.1, 3.0, 0.05) var warn_time := 0.6
## Segundos fora do chão depois de sair com a broca.
@export_range(0.1, 3.0, 0.05) var erupt_time := 0.7
## Segundos se enterrando.
@export_range(0.1, 3.0, 0.05) var dig_time := 0.5
## Segundos agarrada à parede antes de desistir e se enterrar.
@export_range(1.0, 20.0, 0.5) var cling_time := 8.0
## Segundos entre uma pedra e outra, agarrada.
@export_range(0.3, 5.0, 0.1) var rock_interval := 1.3
## Segundos do voo da parede até o meio da sala, puxada pela guia.
@export_range(0.1, 2.0, 0.05) var yank_time := 0.45
## Segundos tonta, quando a espada fere.
@export_range(0.5, 10.0, 0.5) var dizzy_time := 4.0
## Dano máximo por vez que fica tonta.
@export_range(1, 60, 1) var stun_damage_cap := 5
## Dano da broca saindo do chão e das pedras.
@export_range(1, 10, 1) var erupt_damage := 2
@export_range(1, 10, 1) var rock_damage := 2

var _phase := Phase.DORMANT
var _phase_tick := 0
var _eruptions := 0
var _stun_damage := 0
var _wall_spot := Vector2.ZERO
## Lado da parede em que ela está agarrada: a direção da sala para a parede.
var _wall_side := Vector2.UP
var _yank_from := Vector2.ZERO
var _yank_to := Vector2.ZERO
var _last_rock_tick := 0
## Pedras caindo: cada uma é [posição global, tick em que começou].
var _rocks: Array[Array] = []
var _spot_index := 0
var _hook: Stake


func _ready() -> void:
	super()
	_hook = Stake.new()
	var shape := CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = HOOK_SIZE
	shape.shape = rectangle
	_hook.add_child(shape)
	add_child(_hook)
	_set_hook(false)


func reset() -> void:
	super()
	if _defeated:
		return
	_rocks.clear()
	_eruptions = 0
	_spot_index = 0
	_set_phase(Phase.DORMANT)
	_set_solid(true)
	_set_hook(false)


func is_dizzy() -> bool:
	return _phase == Phase.DIZZY


## Verdadeiro enquanto ela está agarrada à parede, à espera da guia.
func is_clinging() -> bool:
	return _phase == Phase.CLING


## Agarrada ou enterrada, nada a fere. Tonta, só a espada fere, até o limite
## de dano da vez. Fogo e bomba só a fazem piscar em cinza.
func take_hit(amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if _phase == Phase.DEAD or _defeated:
		return
	if _phase != Phase.DIZZY or kind != Hit.Kind.SWORD:
		_immune_tick = Clock.tick
		Sfx.play(&"immune")
		return
	var damage := mini(amount * sword_factor, stun_damage_cap - _stun_damage)
	_stun_damage += damage
	_take_damage(damage, kind)
	if health > 0 and _stun_damage >= stun_damage_cap:
		_dig()


func _physics_process(_delta: float) -> void:
	if _phase == Phase.DEAD or _defeated:
		return
	var elapsed := Clock.tick - _phase_tick
	match _phase:
		Phase.DORMANT:
			if elapsed >= GameMath.ticks(wake_time):
				Sfx.play(&"boss_wake")
				_dig()
		Phase.DIG:
			if elapsed >= GameMath.ticks(dig_time):
				_set_phase(Phase.TUNNEL)
		Phase.TUNNEL:
			_tunnel(elapsed)
		Phase.WARN:
			if elapsed >= GameMath.ticks(warn_time):
				_erupt()
		Phase.ERUPT:
			if elapsed >= GameMath.ticks(erupt_time):
				_dig()
		Phase.CLING:
			_cling(elapsed)
		Phase.YANK:
			_advance_yank(elapsed)
		Phase.DIZZY:
			if elapsed >= GameMath.ticks(dizzy_time):
				_dig()
	_update_rocks()
	queue_redraw()


func _set_phase(phase: Phase) -> void:
	_phase = phase
	_phase_tick = Clock.tick


## Some debaixo do chão.
func _dig() -> void:
	Sfx.play(&"block_drag")
	_set_solid(false)
	_set_hook(false)
	_set_phase(Phase.DIG)


## Debaixo do chão, o monte corre atrás do Giorgino. Depois de algumas saídas
## com a broca, vai para uma parede.
func _tunnel(elapsed: int) -> void:
	if _eruptions >= ERUPTIONS_PER_CYCLE:
		_go_to_wall()
		return
	var target := _player_position()
	var step := tunnel_speed * Enemy.SPEED_SCALE / Engine.physics_ticks_per_second
	global_position = _clamp_floor(global_position.move_toward(target, step))
	if elapsed >= GameMath.ticks(tunnel_time):
		Sfx.play(&"boss_windup")
		_set_phase(Phase.WARN)


## Sai do chão com a broca, ferindo quem estiver perto e no chão.
func _erupt() -> void:
	_eruptions += 1
	Sfx.play(&"boss_slam")
	_set_phase(Phase.ERUPT)
	_set_solid(true)
	var player := _player()
	if not player or player.is_airborne():
		return
	var offset := player.global_position - global_position
	if offset.length() <= ERUPT_RADIUS:
		var away := offset.normalized() if offset != Vector2.ZERO else Vector2.DOWN
		player.take_hit(erupt_damage, away)


## Aparece agarrada a uma das paredes, num ponto acima do fosso, sem colisão
## para o Giorgino e com a estaca do capacete ligada.
func _go_to_wall() -> void:
	_eruptions = 0
	var spots := _wall_spots()
	var spot: Array = spots[_spot_index % spots.size()]
	_spot_index += 1
	_wall_spot = spot[0]
	_wall_side = spot[1]
	global_position = _wall_spot
	_last_rock_tick = Clock.tick
	Sfx.play(&"boss_charge")
	_set_phase(Phase.CLING)
	_set_hook(true)


func _cling(elapsed: int) -> void:
	if _hooked_leash():
		return
	if Clock.tick - _last_rock_tick >= GameMath.ticks(rock_interval):
		_last_rock_tick = Clock.tick
		_drop_rock()
	if elapsed >= GameMath.ticks(cling_time):
		_dig()


## Procura uma guia que acabou de prender na estaca do capacete. Desliga a
## guia antes que ela puxe o Giorgino e começa o voo até o meio da sala.
func _hooked_leash() -> bool:
	for node: Node in get_tree().get_nodes_in_group(Leash.GROUP):
		var leash := node as Leash
		if not leash or not leash.is_pulling() or leash.is_queued_for_deletion():
			continue
		var player := leash.player
		var toward := global_position - player.global_position
		if toward.normalized().dot(player.facing) < 0.6:
			continue
		leash.process_mode = Node.PROCESS_MODE_DISABLED
		leash.queue_free()
		_start_yank(player)
		return true
	return false


func _start_yank(player: Player) -> void:
	Sfx.play(&"sword_hit")
	_set_hook(false)
	_rocks.clear()
	_yank_from = global_position
	_yank_to = arena.get_center() + Vector2(0.0, 24.0)
	if _yank_to.distance_to(player.global_position) < 64.0:
		var side := signf(_yank_to.x - player.global_position.x)
		_yank_to.x += (side if side != 0.0 else 1.0) * 72.0
	_set_phase(Phase.YANK)


func _advance_yank(elapsed: int) -> void:
	var t := clampf(float(elapsed) / GameMath.ticks(yank_time), 0.0, 1.0)
	global_position = _yank_from.lerp(_yank_to, 1.0 - (1.0 - t) * (1.0 - t))
	if t >= 1.0:
		Sfx.play(&"boss_slam")
		_stun_damage = 0
		_set_solid(true)
		_set_phase(Phase.DIZZY)


## Uma pedra cai do teto onde o Giorgino está agora.
func _drop_rock() -> void:
	var player := _player()
	if player:
		_rocks.append([player.global_position, Clock.tick])


func _update_rocks() -> void:
	var still: Array[Array] = []
	for rock: Array in _rocks:
		var age: int = Clock.tick - rock[1]
		if age < ROCK_TICKS:
			still.append(rock)
			continue
		Sfx.play(&"bump")
		var player := _player()
		if player and not player.is_airborne():
			var offset: Vector2 = player.global_position - rock[0]
			if offset.length() <= ROCK_RADIUS:
				var away := offset.normalized() if offset != Vector2.ZERO else Vector2.DOWN
				player.take_hit(rock_damage, away)
	_rocks = still


## Pontos de agarrar: no meio de cada parede, acima do fosso. Cada um com a
## direção da sala para a parede. A origem fica nos pés do desenho.
func _wall_spots() -> Array:
	var tile := float(ChapterMap.TILE)
	var top := arena.position.y + tile
	var left := arena.position.x + tile * 0.5
	var right := arena.end.x - tile * 0.5
	var middle := arena.get_center()
	return [
		[Vector2(middle.x - tile * 4.0, top), Vector2.UP],
		[Vector2(left, middle.y + tile * 0.5), Vector2.LEFT],
		[Vector2(middle.x + tile * 3.0, top), Vector2.UP],
		[Vector2(right, middle.y + tile * 0.5), Vector2.RIGHT],
	]


## Segura o monte no chão da sala, longe do fosso junto das paredes.
func _clamp_floor(point: Vector2) -> Vector2:
	var inner := arena.grow(-float(ChapterMap.TILE) * 1.5)
	return point.clamp(inner.position, inner.end)


func _set_solid(solid: bool) -> void:
	_base.set_deferred("disabled", not solid)


func _set_hook(active: bool) -> void:
	if not _hook:
		return
	_hook.collision_layer = Layers.SCENERY if active else 0
	var offset := Vector2(0.0, -HOOK_SIZE.y / 2.0)
	if _wall_side == Vector2.LEFT:
		offset = Vector2(8.0, -4.0)
	elif _wall_side == Vector2.RIGHT:
		offset = Vector2(-8.0, -4.0)
	_hook.position = offset


func _player() -> Player:
	return get_tree().get_first_node_in_group("player") as Player


func _player_position() -> Vector2:
	var player := _player()
	return player.global_position if player else global_position


## O quadro da morte e das nuvens dela é o da toupeira tonta.
func _core_texture() -> Texture2D:
	return DIZZY_ART


func _texture_now() -> Texture2D:
	var elapsed := Clock.tick - _phase_tick
	match _phase:
		Phase.DIG:
			return DIG_ART
		Phase.TUNNEL, Phase.WARN:
			return MOUND
		Phase.ERUPT:
			return WINDUP if elapsed < GameMath.ticks(erupt_time) / 2 else DIG_ART
		Phase.CLING, Phase.YANK:
			return CLING_ART
		Phase.DIZZY:
			return DIZZY_ART
	return STEP if posmod(floori(Clock.tick / 12.0), 2) == 1 else WALK


func _draw() -> void:
	if _phase == Phase.DEAD or _defeated:
		return
	_draw_rocks()
	var now := Clock.tick
	var elapsed := now - _phase_tick
	var texture := _texture_now()
	var tint := Color.WHITE
	var shake := Vector2.ZERO
	if _phase == Phase.WARN:
		var blink := posmod(elapsed, 8) < 4
		shake = Vector2(2.0 if blink else -2.0, 0.0)
		if blink:
			tint = Hit.WINDUP_COLOR
	elif _phase == Phase.CLING:
		shake = Vector2(0.0, 1.0 if posmod(elapsed, 6) < 3 else 0.0)
	if now - _hit_tick < FLASH_TICKS:
		tint = Hit.HIT_TINT
	elif now - _immune_tick < FLASH_TICKS:
		tint = Hit.IMMUNE_COLOR
	var origin := _texture_offset(texture) + shake
	if _phase != Phase.CLING and _phase != Phase.YANK:
		GroundShadow.draw(self, Vector2.ZERO, texture.get_width() * 0.8)
	if _phase == Phase.YANK:
		var player := _player()
		if player:
			var hand := player.global_position + Leash.HAND - global_position
			draw_line(hand, Vector2(0.0, -HELMET_HEIGHT), LEASH_COLOR, 2.0)
	draw_texture(texture, origin, tint)
	if _phase == Phase.DIZZY:
		_draw_stars(elapsed)
	if _phase == Phase.TUNNEL or _phase == Phase.WARN:
		return
	var width := float(texture.get_width())
	var bar_width := width * float(maxi(health, 0)) / max_health
	var frame := Rect2(origin + Vector2(0.0, -8.0), Vector2(width, 4.0))
	draw_rect(frame.grow(DoorArt.OUTLINE), DoorArt.OUTLINE_COLOR)
	draw_rect(Rect2(frame.position, Vector2(bar_width, 4.0)), HEALTH_COLOR)


## Estrelinhas girando em volta do capacete, tonta.
func _draw_stars(elapsed: int) -> void:
	for index: int in 3:
		var angle := elapsed * 0.12 + index * TAU / 3.0
		var center := Vector2(cos(angle) * 22.0, -62.0 + sin(angle) * 6.0)
		draw_rect(Rect2(center - Vector2(3.0, 1.0), Vector2(6.0, 2.0)), STAR_COLOR)
		draw_rect(Rect2(center - Vector2(1.0, 3.0), Vector2(2.0, 6.0)), STAR_COLOR)


## Sombras crescendo onde as pedras vão cair, e a pedra no fim da queda.
func _draw_rocks() -> void:
	for rock: Array in _rocks:
		var age: int = Clock.tick - rock[1]
		var local: Vector2 = rock[0] - global_position
		var grow := float(age) / ROCK_TICKS
		draw_circle(local, 4.0 + ROCK_RADIUS * grow, SHADOW_COLOR)
		var falling := ROCK_TICKS - age
		if falling <= ROCK_FALL_TICKS:
			var height := falling * 14.0
			var center := local + Vector2(0.0, -height - 6.0)
			draw_circle(center, 9.0, ROCK_EDGE)
			draw_circle(center, 7.0, ROCK_COLOR)
