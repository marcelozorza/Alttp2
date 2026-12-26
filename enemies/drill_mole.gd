class_name DrillMole
extends Boss
## Chefe da Mina Funda, a dungeon 7 (2026-12-04): a toupeira gigante de broca,
## de capacete de mineiro. É o exame da guia retrátil.
##
## O ciclo: ela se enterra, e um monte de terra corre debaixo do chão atrás
## do Giorgino. O monte treme e pisca em amarelo, e ela sai do chão com a
## broca, ferindo quem estiver em cima (o pulo da mola escapa). O tranco solta
## uma pedra do teto sobre quem fugiu. Enterra-se de novo e reaparece agarrada
## a uma parede da sala, acima do fosso de buraco, fora do alcance da espada. De
## lá derruba mais pedras, com a sombra no chão de aviso. Ferida, ela solta duas
## por vez: uma onde o Giorgino está e outra para onde ele vai. Se ninguém a tira
## de lá, ela volta para debaixo do chão e o ciclo recomeça.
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

enum Phase { DORMANT, DIG, TUNNEL, WARN, ERUPT, CLING, YANK, DIZZY, DEAD }

const MOUND := preload("res://art/mole_mound.res")
const FURROW := preload("res://art/mole_furrow.res")
const ROCK := preload("res://art/falling_rock.res")
## Tamanho da estaca do capacete, que a ponta da guia toca.
const HOOK_SIZE := Vector2(30.0, 30.0)
## Altura do capacete acima da origem, para o desenho da guia no puxão.
const HELMET_HEIGHT := 56.0
## Altura do peito, de onde sai o entulho da parede em que ela se agarra.
const CHEST_HEIGHT := 26.0
## Ticks da pedra caindo do teto, com a sombra crescendo.
const ROCK_TICKS := 48
const ROCK_RADIUS := 16.0
## Quanto do caminho do Giorgino, enquanto a pedra cai, a segunda pedra adianta.
const ROCK_LEAD := 0.6
## Raio em que a saída da broca fere.
const ERUPT_RADIUS := 34.0
## Vezes que ela sai do chão atrás do Giorgino antes de subir na parede.
const ERUPTIONS_PER_CYCLE := 2
## De quantos em quantos ticks o som da corrida debaixo do chão recomeça: metade dele, para uma
## volta entrar enquanto a outra some.
const TUNNEL_TICKS := 24
## Quanto o monte anda entre um pedaço e outro da terra que ele revira.
const FURROW_STEP := 9.0
## Distância, em pixels, do monte até a beira do chão: ela alcança quem está encostado na
## parede ou no fosso, e entre a base dela e a parede ainda cabe o Giorgino.
const EDGE_ROOM := 17.0
## Ticks da descida que já passaram quando ela afunda do buraco em que está, e
## não de pé no chão.
const SUNK_TICKS := 9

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
var _spot_index := 0
var _hook: Stake
## O chão da sala, sem o fosso, em pixels: por onde o monte corre.
var _floor := Rect2()
var _furrow_spot := Vector2.INF
var _furrows := 0
## O lado para onde o monte corre, com a broca na frente.
var _heading := Vector2.RIGHT
## De onde ela se enterrou: do buraco, da parede ou de pé no chão.
var _dug_from := Phase.DORMANT

## O desenho do corpo. Debaixo do chão, art é o do monte.
@onready var _body := art


func _ready() -> void:
	super()
	_hook = Stake.new()
	_hook.add_child(BoxShape.make(HOOK_SIZE))
	add_child(_hook)
	_set_hook(false)


func reset() -> void:
	_surface()
	super()
	if _defeated:
		return
	FallingHazard.clear(get_tree())
	_floor = _firm_ground()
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
		_refuse()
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
			if elapsed == GameMath.ticks(wake_time) - WAKE_LEAD:
				Sfx.play(wake_sound, self)
			if elapsed >= GameMath.ticks(wake_time):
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
	_update_visuals()


func _set_phase(phase: Phase) -> void:
	_phase = phase
	_phase_tick = Clock.tick


## Some debaixo do chão, ou para dentro da parede em que está agarrada. A poeira só a cobre
## na parede: no chão, ela tapava o Giorgino, que está ao lado.
func _dig() -> void:
	Sfx.play(&"burrow", self)
	_set_solid(false)
	_set_hook(false)
	_dug_from = _phase
	var clings := _phase == Phase.CLING
	_throw_dirt({&"mid": 3, &"small": 8}, 5, 0.8, CHEST_HEIGHT if clings else 0.0, clings)
	_set_phase(Phase.DIG)


## Joga pedaços do chão em volta dela. height é a altura de onde eles saem, e a
## poeira de veil cobre quem está ali.
func _throw_dirt(counts: Dictionary, puffs: int, force: float, height := 0.0, veil := true) -> void:
	Debris.spout(self, global_position, counts, puffs, force, height, veil)


## Põe o monte na camada dos efeitos de chão, embaixo de quem está de pé. Ele persegue o
## Giorgino e para embaixo dele, e por cima o tapava bem na hora de sair dali.
func _burrow() -> void:
	if art == _body:
		art = CreatureArt.new()
		art.sheet = MOUND
		art.bar_shown = false
		_body.visible = false
		FloorEffects.of(self).add_child(art)
	art.global_position = _body.global_position
	# A terra que ele acabou de virar fica debaixo dele.
	art.move_to_front()


## Tira o monte do chão e devolve o corpo dela.
func _surface() -> void:
	if art == _body:
		return
	art.queue_free()
	art = _body
	art.settle()


## Debaixo do chão, o monte corre atrás do Giorgino. Da segunda vez, corre para onde ele
## vai estar no fim do aviso, e quem foge sempre em frente dá com a broca. Depois de
## algumas saídas, vai para uma parede.
func _tunnel(elapsed: int) -> void:
	if _eruptions >= ERUPTIONS_PER_CYCLE:
		_go_to_wall()
		return
	if elapsed % TUNNEL_TICKS == 1:
		Sfx.play(&"tunnel", self)
	var player := Player.find(get_tree())
	var target := player.global_position if player else global_position
	if player and _eruptions > 0:
		target += player.velocity * warn_time
	var step := tunnel_speed * SPEED_SCALE / Engine.physics_ticks_per_second
	if absf(target.x - global_position.x) > 1.0:
		_heading = Vector2(signf(target.x - global_position.x), 0.0)
	global_position = _clamp_floor(global_position.move_toward(target, step))
	if global_position.distance_to(_furrow_spot) >= FURROW_STEP:
		_turn_soil()
	if elapsed >= GameMath.ticks(tunnel_time):
		Sfx.play(warning_sound, self)
		_set_phase(Phase.WARN)


## Deixa a terra revirada onde o monte passou.
func _turn_soil() -> void:
	_furrow_spot = global_position
	_furrows += 1
	OneShot.spawn(self, FURROW, StringName("rest_%d" % (_furrows % 3)), global_position, false)
	if _furrows % 2 == 0:
		_throw_dirt({&"small": 1}, 0, 0.6)


## Sai do chão com a broca, ferindo quem estiver perto e no chão. A poeira sobe
## por trás, para ela ficar à vista.
func _erupt() -> void:
	_eruptions += 1
	_drop_rocks()
	_throw_dirt({&"mid": 8, &"small": 16}, 7, 1.2, 0.0, false)
	Sfx.play(&"drill_burst", self)
	_set_phase(Phase.ERUPT)
	_set_solid(true)
	var player := Player.find(get_tree())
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
	_throw_dirt({&"mid": 5, &"small": 10}, 6, 1.0, CHEST_HEIGHT)
	Sfx.play(&"rock_crash", self)
	_set_phase(Phase.CLING)
	_set_hook(true)


func _cling(elapsed: int) -> void:
	if _hooked_leash():
		return
	if Clock.tick - _last_rock_tick >= GameMath.ticks(rock_interval):
		_last_rock_tick = Clock.tick
		_drop_rocks()
	if elapsed >= GameMath.ticks(cling_time):
		_dig()


## Procura uma guia que acabou de prender na estaca do capacete. Em vez de puxar o
## Giorgino, ela a arranca da parede, e começa o voo até o meio da sala.
func _hooked_leash() -> bool:
	for node: Node in get_tree().get_nodes_in_group(Leash.GROUP):
		var leash := node as Leash
		if not leash or not leash.is_pulling() or leash.is_queued_for_deletion():
			continue
		var toward := global_position - leash.player.global_position
		if toward.normalized().dot(leash.direction) < 0.6:
			continue
		_start_yank(leash)
		return true
	return false


func _start_yank(leash: Leash) -> void:
	Sfx.play(&"yank", self)
	_set_hook(false)
	FallingHazard.clear(get_tree())
	leash.haul(self, Vector2(0.0, -HELMET_HEIGHT), GameMath.ticks(yank_time))
	var player := leash.player.global_position
	_yank_from = global_position
	_yank_to = arena.get_center() + Vector2(0.0, 24.0)
	if _yank_to.distance_to(player) < 64.0:
		var side := signf(_yank_to.x - player.x)
		_yank_to.x += (side if side != 0.0 else 1.0) * 72.0
	_set_phase(Phase.YANK)


func _advance_yank(elapsed: int) -> void:
	var t := clampf(float(elapsed) / GameMath.ticks(yank_time), 0.0, 1.0)
	global_position = _yank_from.lerp(_yank_to, 1.0 - (1.0 - t) * (1.0 - t))
	if t >= 1.0:
		Sfx.play(&"boss_slam", self)
		_throw_dirt({&"small": 8}, 6, 0.9)
		_stun_damage = 0
		_set_solid(true)
		_set_phase(Phase.DIZZY)


## Uma pedra cai do teto onde o Giorgino está agora. Com ela já ferida, mais uma cai à
## frente dele, se ele estiver andando.
func _drop_rocks() -> void:
	var player := Player.find(get_tree())
	if not player:
		return
	var spots: Array[Vector2] = [player.global_position]
	var fall := float(ROCK_TICKS) / Engine.physics_ticks_per_second
	var ahead := _clamp_floor(spots[0] + player.velocity * fall * ROCK_LEAD)
	if health < max_health and ahead.distance_to(spots[0]) > 2.0 * ROCK_RADIUS:
		spots.append(ahead)
	for spot: Vector2 in spots:
		FallingHazard.drop(self, spot, ROCK, ROCK_TICKS, ROCK_RADIUS, rock_damage, true)


func _die() -> void:
	FallingHazard.clear(get_tree())
	super()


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


## Segura o monte no chão da sala.
func _clamp_floor(point: Vector2) -> Vector2:
	var inner := _floor.grow(-EDGE_ROOM)
	return point.clamp(inner.position, inner.end)


## O retângulo de chão da sala, que do lado sem fosso vai até a parede.
func _firm_ground() -> Rect2:
	var chapter := Chapter.find(get_tree())
	if not chapter:
		return arena
	var tile := float(ChapterMap.TILE)
	var cells := Rect2i(arena.position / tile, arena.size / tile)
	var ground := Rect2()
	for cell: Vector2i in ChapterMap.cells_in(cells).filter(chapter.map.is_firm):
		var place := ChapterMap.pixels_of(Rect2i(cell, Vector2i.ONE))
		ground = ground.merge(place) if ground.has_area() else place
	return ground if ground.has_area() else arena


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


func _sheet_now() -> SpriteSheet:
	return MOUND if _phase == Phase.TUNNEL or _phase == Phase.WARN else core_sheet


## A sequência de cada fase. Debaixo do chão, só o monte de terra aparece.
func _update_visuals() -> void:
	var elapsed := Clock.tick - _phase_tick
	var left := SpriteSheet.ENDLESS
	var clip := &"idle"
	var look := _to_player()
	match _phase:
		Phase.DORMANT:
			clip = &"rest"
			left = GameMath.ticks(wake_time) - elapsed
			if left == core_sheet.exit_ticks(clip):
				_stir()
		Phase.DIG:
			clip = &"sink"
			if _dug_from == Phase.ERUPT:
				elapsed += SUNK_TICKS
		Phase.TUNNEL:
			clip = &"mound"
			look = _heading
		Phase.WARN:
			clip = &"warn"
			look = _heading
		Phase.ERUPT:
			clip = &"burst"
			if elapsed >= core_sheet.duration(&"burst_down"):
				clip = &"dig"
		Phase.CLING, Phase.YANK:
			clip = &"cling"
		Phase.DIZZY:
			clip = &"dizzy"
	if _sheet_now() == MOUND:
		_burrow()
	else:
		_surface()
		art.dizzy = _phase == Phase.DIZZY
		# Da parede, ela some para dentro da poeira.
		art.visible = _phase != Phase.DIG or _dug_from != Phase.CLING
	_show(clip, look, elapsed, left, Hit.NO_FLASH, _phase == Phase.WARN)
