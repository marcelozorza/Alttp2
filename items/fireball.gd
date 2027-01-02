class_name Fireball
extends Node2D
## Bola de fogo da chama. Voa reto na direção da frente até bater em algo ou
## percorrer o alcance. Derrete gelo, acende bombas e queima inimigos.
##
## Com a chama forte, a bola é maior, com o miolo branco, e o golpe é de fogo
## forte: faz tudo o que o fogo comum faz e ainda derrete o gelo grosso. A do Fogo x3
## (2026-12-27) é maior ainda, com a cauda trançada em três línguas, que se desenrolam no
## estouro, e derrete o gelo eterno.
##
## A posição é a do chão. O desenho fica um pouco acima, com a sombra embaixo, e
## sai da palma de quem a lançou (from): só ele, a bola já nasce na linha do voo.

const SHEET := preload("res://art/fireball.res")
const STRONG_SHEET := preload("res://art/fireball_strong.res")
const FIERCE_SHEET := preload("res://art/fireball_fierce.res")
const SHEETS: Array[SpriteSheet] = [SHEET, STRONG_SHEET, FIERCE_SHEET]
## O golpe de cada grau, o lado do que ela acerta, até onde vai a luz e a largura da sombra.
const KINDS: Array[Hit.Kind] = [Hit.Kind.FIRE, Hit.Kind.STRONG_FIRE, Hit.Kind.FIERCE_FIRE]
const SIDES: Array[float] = [12.0, 16.0, 22.0]
const GLOWS: Array[float] = [84.0, 110.0, 140.0]
const SHADES: Array[float] = [16.0, 22.0, 28.0]
const BURST := preload("res://art/fire_burst.res")
const FIERCE_BURST := preload("res://art/fire_burst_fierce.res")
## O estouro de cada grau: a folha e o clipe.
const HITS: Array[Array] = [[BURST, &"hit"], [BURST, &"hit_strong"], [FIERCE_BURST, &"hit"]]
## Altura do desenho acima do chão, em pixels.
const DRAW_HEIGHT := 12.0

## Velocidade, em pixels por segundo.
@export_range(20.0, 800.0, 1.0) var speed := 340.0
## Distância máxima, em pixels.
@export_range(16.0, 640.0, 1.0) var max_distance := 240.0
## Dano por acerto. Os multiplicadores de cada alvo fazem o resto.
@export_range(1, 10, 1) var damage := 1

var direction := Vector2.RIGHT
var shooter: CollisionObject2D
## A que distância do lugar do desenho está a palma de onde ela saiu (PlayerArt.cast).
var from := Vector2.ZERO
## O grau da chama que a lançou, de 1 a 3.
var grade := 1
## Corpos que a bola atravessa sem acender: a bomba posta no mesmo tick em
## que ela saiu (player/toolbelt.gd, _spare_fresh_bomb).
var spared: Array[RID] = []

var _traveled := 0.0
var _shape := RectangleShape2D.new()
var _born := Clock.tick


func _ready() -> void:
	add_to_group("fireballs")
	_shape.size = Vector2.ONE * SIDES[grade - 1]
	Lighting.add(self, GLOWS[grade - 1], Lighting.FIRE, 0.2)


func _physics_process(delta: float) -> void:
	if _hit_something():
		Sfx.play(&"fire_hit", self)
		_burst(HITS[grade - 1][0], HITS[grade - 1][1])
		return
	if _traveled >= max_distance:
		_burst(BURST, &"fizzle")
		return
	var step := direction * speed * delta
	position += step
	_traveled += step.length()
	queue_redraw()


## Tipo do golpe desta bola.
func hit_kind() -> Hit.Kind:
	return KINDS[grade - 1]


## Procura o que estiver na posição atual. Qualquer coisa sólida apaga a bola,
## e quem tem take_hit recebe o fogo.
func _hit_something() -> bool:
	var excluded := spared.duplicate()
	if is_instance_valid(shooter):
		excluded.append(shooter.get_rid())
	var probe := Probe.new(_shape, global_position, excluded)
	# Sem a camada dos buracos: a bola passa por cima deles, como o frisbee.
	probe.collision_mask = Layers.SCENERY | Layers.ENEMY
	var touched := probe.touched(self, 8)
	for target: Object in touched:
		if target.has_method("take_hit"):
			target.call("take_hit", damage, direction, hit_kind())
	return not touched.is_empty()


func _burst(sheet: SpriteSheet, clip: StringName) -> void:
	OneShot.spawn(self, sheet, clip, global_position + Vector2(0.0, -DRAW_HEIGHT))
	queue_free()


func _draw() -> void:
	var sheet := SHEETS[grade - 1]
	var age := Clock.tick - _born
	var at := ArtTexture.pixel(Vector2(0.0, -DRAW_HEIGHT) + PlayerArt.drift(from, age))
	GroundShadow.draw(self, Vector2(at.x, 0.0), SHADES[grade - 1])
	var index := sheet.frame(sheet.clip_for(&"fly", direction), age)
	Footing.paint(self, sheet, index, at, direction.x < 0.0)
	# Fogo é luz: a tocha não estica a sombra dele.
	Footing.shade_apart(self)
