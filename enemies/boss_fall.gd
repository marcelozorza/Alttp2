class_name BossFall
extends Node2D
## Derrota de um chefe, em três pancadas que caem junto com as do som (boss_die em
## tools/sfx.py). A primeira é o golpe: ele recua. A segunda é o corpo batendo no
## chão. Caído, estouros pipocam nele cada vez mais depressa e a luz vaza dele, até
## a terceira levar o desenho embora.
##
## É só desenho: o chefe já saiu do jogo quando isto começa. A relíquia salta
## de dentro do último estouro (items/relic.gd).

const POP := preload("res://art/boss_pop.res")
const BURST := preload("res://art/boss_burst.res")
const POP_CLIPS: Array[StringName] = [&"pop_0", &"pop_1", &"pop_2"]
## Ticks do recuo. O tombo leva o que falta até a segunda pancada, o tempo dos
## quadros de passagem da folha (tools/pixel/sprites/bosses.py).
const REEL_TICKS := 10
## Ticks da segunda pancada e da última, que leva o corpo. A primeira é na hora.
const SECOND_BLAST := 19
const LAST_BLAST := 42
## Segundos até o corpo sumir.
const TIME := LAST_BLAST / 60.0
## Tick de cada estouro pequeno.
const POPS: Array[int] = [0, 2, 9, 14, 19, 20, 22, 26, 29, 32, 35, 37, 39]
## Ticks em branco depois de cada pancada, e entre que ticks o corpo clareia de
## vez, em passos deste tamanho.
const WHITE_TICKS := 4
const GLOW_FROM := 26
const GLOW_FULL := 39
const GLOW_STEP := 0.25
const WHITE := Color(1.0, 1.0, 1.0, 0.95)
## Quanto o corpo quica ao bater no chão, e os ticks disso.
const BOUNCE := 5.0
const BOUNCE_TICKS := 7
## Quanto a poeira da queda nasce acima da ponta mais baixa do corpo.
const DUST_INSET := 6.0
## Tick em que os raios começam a vazar do corpo.
const RAYS_TICK := 22
const LIGHT_COLOR := Color(0.78, 0.66, 0.42)

var _born_tick := 0
var _look := Vector2.DOWN
## Altura em que ele levou o golpe, para quem voa.
var _height := 0.0
## Lugar de cada estouro pequeno já nascido.
var _pops: Array[Vector2] = []
var _body := CreatureArt.new()
var _front := Node2D.new()


## Cria a queda no lugar do desenho de um chefe, ao lado dele. sheet é a folha sem
## a casca, que traz o recuo e o tombo.
static func spawn(art: CreatureArt, sheet: SpriteSheet, look: Vector2) -> void:
	var fall := BossFall.new()
	fall._look = look
	fall._height = art.lift
	fall._body.sheet = sheet
	fall._body.shadow_at_origin = art.shadow_at_origin
	fall._body.bar_shown = false
	art.get_parent().get_parent().add_child(fall)
	fall.global_position = art.global_position


func _ready() -> void:
	_born_tick = Clock.tick
	add_child(_body)
	# Os estouros ficam por cima de tudo que está de pé na sala.
	_front.z_as_relative = false
	_front.z_index = 50
	_front.draw.connect(_draw_front)
	add_child(_front)
	_move_body(0)
	_blast(80.0, 1.6)


func _physics_process(_delta: float) -> void:
	var age := Clock.tick - _born_tick
	if age >= LAST_BLAST + BURST.duration(&"burst"):
		queue_free()
		return
	_move_body(age)
	match age:
		SECOND_BLAST:
			_blast(100.0, 2.0)
			var area := _area()
			BlockArt.raise_dust(self, area.size - Vector2(0.0, DUST_INSET), area.position)
		RAYS_TICK:
			var shine := Shine.new()
			shine.position = ArtTexture.pixel(_area().get_center())
			shine.lasts = LAST_BLAST - RAYS_TICK
			_front.add_child(shine)
		LAST_BLAST:
			_blast(190.0, 4.0)
			# A onda e os riscos correm rente ao chão, atrás de quem está de pé, logo depois
			# do clarão.
			var middle := global_position + _area().get_center()
			OneShot.spawn(self, BURST, &"wave", middle, false, BURST.pace(&"burst"))
	while _pops.size() < POPS.size() and age >= POPS[_pops.size()]:
		_pops.append(_pop_spot(_pops.size()))
	_front.queue_redraw()


## Clarão e tremor da tela de uma pancada.
func _blast(reach: float, force: float) -> void:
	Lighting.burst(global_position + _area().get_center(), reach, LIGHT_COLOR, 16)
	Shake.start(self, force)


## Parte pintada do corpo, a partir dos pés, na altura em que ele está.
func _area() -> Rect2:
	var rect := _body.bounds()
	rect.position.y -= _body.lift
	return rect


## Recua, tomba e fica no chão. O corpo treme cada vez mais e clareia, até o clarão
## do último estouro cobrir o lugar dele.
func _move_body(age: int) -> void:
	_body.visible = age < LAST_BLAST + 2
	_body.lift = _height_at(age)
	var side := 1.0 if posmod(age, 4) < 2 else -1.0
	_body.shake = Vector2(side * (1.0 + 2.0 * age / LAST_BLAST), 0.0)
	var white := WHITE
	if age % SECOND_BLAST >= WHITE_TICKS:
		white.a *= snappedf(smoothstep(GLOW_FROM, GLOW_FULL, age), GLOW_STEP)
	_body.flash(white)
	if age < REEL_TICKS:
		_body.play(&"reel", _look, age)
	else:
		_body.play(&"fallen", _look, age - REEL_TICKS)


## Quem levou o golpe no ar cai junto com o corpo, que quica uma vez no chão.
func _height_at(age: int) -> float:
	if age < SECOND_BLAST:
		var fallen := maxf(float(age - REEL_TICKS) / (SECOND_BLAST - REEL_TICKS), 0.0)
		return _height * (1.0 - fallen * fallen)
	var bounced := clampf(float(age - SECOND_BLAST) / BOUNCE_TICKS, 0.0, 1.0)
	return BOUNCE * sin(bounced * PI)


## Os estouros pequenos se espalham pelo corpo sem formar fila, e cada um fica onde
## nasceu. O último sai do meio dele.
func _draw_front() -> void:
	var age := Clock.tick - _born_tick
	for number: int in _pops.size():
		var life := age - POPS[number]
		var clip := POP_CLIPS[number % POP_CLIPS.size()]
		if life < POP.duration(clip):
			POP.draw(_front, POP.frame(clip, life), _pops[number])
	if age >= LAST_BLAST:
		var place := ArtTexture.pixel(_area().get_center())
		BURST.draw(_front, BURST.frame(&"burst", age - LAST_BLAST), place)


func _pop_spot(number: int) -> Vector2:
	var area := _area()
	var spread := Vector2(fposmod(0.5 + number * 0.7549, 1.0), fposmod(0.4 + number * 0.5698, 1.0))
	return ArtTexture.pixel(area.position + area.size * (Vector2(0.12, 0.10) + spread * 0.76))
