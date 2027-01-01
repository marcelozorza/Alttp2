class_name Bomb
extends MomentumBody
## Bomba com pavio. Explode sozinha depois de fuse_time e atinge tudo num raio:
## causa dano, empurra os corpos pela física e abre paredes rachadas. Fogo e
## outras explosões acendem o pavio na hora. A espada só empurra a bomba, o que
## permite chutá-la para longe.
##
## O personagem atravessa as próprias bombas, para poder soltá-las aos pés.
##
## A bomba forte (strong) é a mesma bomba com a explosão forte, que abre a
## parede rachada com tábua e causa o dobro do dano nos inimigos. O raio e o
## dano no personagem são os mesmos. Ela e a explosão dela são vermelhas. A Bomba x3
## não fica no chão: é um foguete (items/rocket_bomb.gd).

const SHEET := preload("res://art/bomb.res")
const SIZE := Vector2(16.0, 12.0)
## Centro da explosão, a partir da origem na base.
const CENTER := Vector2(0.0, -8.0)
## Segundos finais do pavio em que a bomba pisca e chia mais alto, como aviso.
const WARNING_TIME := 0.5
## Até onde vai a luz do pavio, e a da bomba no clarão do aviso.
const FUSE_GLOW := 34.0
const HOT_GLOW := 62.0
## Segundos em que a bomba recém-solta ainda não sente o vento do ventilador (2027-01-01): o
## tempo de o Giorgino apertar a ventarola depois de soltá-la. Nas salas da bomba soprada, a
## bomba solta na fileira calma de baixo nasce 12 pixels à frente, já na faixa do vento, e era
## levada antes de qualquer sopro: só abria a parede quem soprava até 4 quadros depois de
## soltar. A bomba que o vento deve levar sai mesmo assim, só um instante depois.
const WIND_GRACE := 0.4

@export_group("Bomba")
## Segundos até explodir.
@export_range(0.2, 5.0, 0.05) var fuse_time := 1.5
## Raio da explosão, em pixels.
@export_range(8.0, 128.0, 1.0) var blast_radius := 52.0
## Dano em quem estiver no raio, inclusive o personagem.
@export_range(1, 10, 1) var damage := 1
## Empurrão da explosão, em pixels por segundo para massa 1.
@export_range(0.0, 1600.0, 10.0) var blast_impulse := 480.0

## Bomba forte: definido pelo personagem ao soltar a bomba.
var strong := false
## Tick do último sopro da ventarola nela. No mesmo tick o vento do ventilador não a leva: o
## sopro manda mais que o vento, qualquer que seja a ordem dos nós.
var blown_tick := -1

var _spawn_tick := 0
## Tick em que foi solta. O pavio aceso pelo fogo muda _spawn_tick, e este não.
var _placed_tick := 0
var _light: Lighting.Source


## Leve e pouco elástica: o golpe da espada a leva longe, e a parede a segura.
func _init() -> void:
	motion_mode = MOTION_MODE_FLOATING
	mass = 0.4
	restitution = 0.6
	bounce_threshold = 60.0
	friction = 600.0


func _ready() -> void:
	add_child(BoxShape.standing(SIZE))
	add_to_group("bombs")
	# Chutada, bate em paredes e em inimigos.
	collision_layer = Layers.SCENERY
	collision_mask = Layers.SCENERY | Layers.ENEMY
	_spawn_tick = Clock.tick
	_placed_tick = Clock.tick
	_light = Lighting.add(self, FUSE_GLOW, Lighting.FIRE, 0.4)


## Fogo e explosões acendem o pavio. A bomba explode no tick seguinte, fora da
## consulta de física que a atingiu.
func take_hit(_amount: int, _direction: Vector2, kind := Hit.Kind.SWORD) -> void:
	if Hit.is_fire(kind) or Hit.is_blast(kind):
		var lit := Clock.tick - GameMath.ticks(fuse_time) + 1
		_spawn_tick = mini(_spawn_tick, lit)


## Diz se o vento do ventilador a leva neste tick: não no tick em que o sopro a leva, que manda
## mais que ele, nem logo depois de solta (WIND_GRACE).
func feels_wind() -> bool:
	return blown_tick != Clock.tick and Clock.tick - _placed_tick >= GameMath.ticks(WIND_GRACE)


func _physics_process(delta: float) -> void:
	velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
	if velocity != Vector2.ZERO:
		move_with_impacts()
	var remaining := _remaining()
	if remaining == GameMath.ticks(WARNING_TIME):
		Sfx.play(&"bomb_hiss", self)
	elif remaining <= 0:
		_explode()
	if _light:
		_light.radius = HOT_GLOW if _is_hot() else FUSE_GLOW
	queue_redraw()


## Cai num buraco (world/hole_field.gd): some sem explodir.
func fall_into_hole() -> void:
	_let_go()
	PitFall.drop(self, SHEET, _frame())
	Sfx.play(&"fall", self)
	queue_free()


## Cai na água do mundo de fora: o pavio se apaga, e ela some num respingo.
func sink() -> void:
	_let_go()
	Wading.splash(self, global_position)
	queue_free()


func _explode() -> void:
	Sfx.play(&"explosion", self)
	_let_go()
	var kind := Hit.Kind.STRONG_BLAST if strong else Hit.Kind.BLAST
	Blast.new(blast_radius, damage, blast_impulse, kind).strike(self, global_position + CENTER)
	queue_free()


## Sai da conta das bombas e tira a exceção de choque do Giorgino, que não guarda mais a
## de uma bomba que já se foi. Antes só a explosão tirava.
func _let_go() -> void:
	for body: PhysicsBody2D in get_collision_exceptions():
		body.remove_collision_exception_with(self)
	remove_from_group("bombs")


## Ticks até explodir.
func _remaining() -> int:
	return GameMath.ticks(fuse_time) - (Clock.tick - _spawn_tick)


## No aviso a bola vira brasa e incha, de três em três ticks.
func _is_hot() -> bool:
	return _remaining() <= GameMath.ticks(WARNING_TIME) and posmod(_remaining(), 6) < 3


## O pavio queima com o tempo que falta: a faísca chega à tampa na hora de estourar. Quem o
## fogo acende antes da hora já aparece com o pavio no fim.
func _frame() -> int:
	if _is_hot():
		return SHEET.frame(&"hot", GameMath.ticks(WARNING_TIME) - _remaining())
	return SHEET.frame(&"strong" if strong else &"tick", Clock.tick - _spawn_tick)


func _draw() -> void:
	GroundShadow.draw(self, Vector2.ZERO, 20.0)
	Footing.paint(self, SHEET, _frame())
