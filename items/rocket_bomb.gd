class_name RocketBomb
extends Node2D
## O foguete da Bomba x3, que é a bazuca (Marcelo, 2026-12-27: "A bomba não precisa ficar
## parada em lugar nenhum"). Sai no botão da bomba e gasta uma carga dela. Voa reto na
## direção da frente, como a bola de fogo, com um rastro de fogo e de fumaça, e explode no
## impacto com algo sólido ou ao fim do alcance, 8 casas.
##
## A explosão é pesada (Hit.Kind.HEAVY_BLAST): raio de 2 casas, 4 vezes o
## dano da bomba nos inimigos, empurrão forte, abre tudo o que a bomba e a
## bomba forte abrem e é a única coisa que abre a muralha de ferro
## (obstacles/iron_wall.gd). O Giorgino perto da explosão perde o mesmo que
## na bomba.
##
## A posição é a do chão. O desenho fica um pouco acima, com a sombra embaixo, e
## sai da palma de quem a lançou, como o da bola de fogo.

const SHEET := preload("res://art/rocket.res")
const SMOKE := preload("res://art/smoke_puff.res")
const PUFFS: Array[StringName] = [&"puff_0", &"puff_1"]
## De quantos em quantos ticks ela larga um rolo de fumaça, um de cada lado do caminho, e a
## que distância do meio dela, em pixels: na ponta do fogo.
const SMOKE_TICKS := 2
const TAIL := Vector2(-26.0, 3.0)
## Altura do desenho acima do chão, em pixels.
const DRAW_HEIGHT := 12.0

## Velocidade, em pixels por segundo.
@export_range(20.0, 800.0, 1.0) var speed := 360.0
## Distância máxima, em pixels: 8 casas.
@export_range(16.0, 640.0, 1.0) var max_distance := 8.0 * ChapterMap.TILE
## Raio da explosão, em pixels: 2 casas.
@export_range(8.0, 160.0, 1.0) var blast_radius := 2.0 * ChapterMap.TILE
## Dano antes do multiplicador do alvo. A explosão pesada vale 4 vezes a
## explosão comum (Hit.factor).
@export_range(1, 10, 1) var damage := 1
## Empurrão, em pixels por segundo para massa 1: o dobro da bomba.
@export_range(0.0, 2400.0, 10.0) var blast_impulse := 960.0

var direction := Vector2.RIGHT
var shooter: CollisionObject2D
## A que distância do lugar do desenho está a palma de onde ela saiu (PlayerArt.cast).
var from := Vector2.ZERO

var _born := Clock.tick
var _traveled := 0.0
var _shape := RectangleShape2D.new()


func _ready() -> void:
	add_to_group("rockets")
	_shape.size = Vector2(12.0, 12.0)
	Lighting.add(self, 90.0, Lighting.FIRE, 0.2)


func _physics_process(delta: float) -> void:
	queue_redraw()
	if _touches_something() or _traveled >= max_distance:
		_explode()
		return
	var step := direction * speed * delta
	position += step
	_traveled += step.length()
	if _traveled > -TAIL.x and Clock.tick % SMOKE_TICKS == 0:
		var turn := Clock.tick / SMOKE_TICKS % 2
		var tail := direction * TAIL.x + direction.orthogonal() * TAIL.y * (turn * 2 - 1)
		var at := global_position + tail - Vector2(0.0, DRAW_HEIGHT)
		OneShot.spawn(self, SMOKE, PUFFS[turn], at, false)


## Diz se algo sólido, parede, bloqueio, bomba ou inimigo, toca a bomba.
func _touches_something() -> bool:
	var probe := Probe.new(_shape, global_position)
	probe.collision_mask = Layers.SCENERY | Layers.ENEMY
	if is_instance_valid(shooter):
		probe.exclude = [shooter.get_rid()]
	return not probe.is_clear(self)


func _explode() -> void:
	Sfx.play(&"big_explosion", self)
	Blast.new(blast_radius, damage, blast_impulse, Hit.Kind.HEAVY_BLAST).strike(
		self, global_position, direction
	)
	remove_from_group("rockets")
	queue_free()


func _draw() -> void:
	var age := Clock.tick - _born
	var at := ArtTexture.pixel(Vector2(0.0, -DRAW_HEIGHT) + PlayerArt.drift(from, age))
	GroundShadow.draw(self, Vector2(at.x, 0.0), 16.0)
	var index := SHEET.frame(SHEET.clip_for(&"fly", direction), age)
	Footing.paint(self, SHEET, index, at, direction.x < 0.0)
	# O fogo do rastro ilumina o chão em volta: a tocha não estica a sombra dela.
	Footing.shade_apart(self)
