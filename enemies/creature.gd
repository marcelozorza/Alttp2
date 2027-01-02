class_name Creature
extends MomentumBody
## O que um inimigo e um chefe têm em comum: a vida, quanto cada golpe fere e o
## desenho, com o clarão que conta o que o golpe fez.
##
## Cada tipo de golpe tem um multiplicador de dano, que é a parte de pedra,
## papel e tesoura do combate. Multiplicador zero torna a criatura imune: o
## golpe só a empurra, e ela pisca em cinza. A chama forte tem o próprio
## multiplicador, para que o gelo grosso ceda só a ela.
##
## O que muda de uma para outra, como o ciclo de ataques e quando ela aceita
## dano, fica em enemy.gd, em boss.gd e em cada chefe.

## Escala de velocidade de todos os inimigos e chefes: andar, bote, investida,
## voo, túnel e a onda da pancada (pedido de Marcelo em 2026-12-05, 20% mais
## lentos). Aplicada onde a velocidade vira movimento, para valer também com os
## valores das cenas.
const SPEED_SCALE := 0.8
## Ticks de um pisca do aviso de ataque, quantos deles são em amarelo e o
## tremor, em pixels, que vai junto.
const WARNING_TICKS := 8
const WARNING_LIT_TICKS := 4
const WARNING_SHAKE := Vector2(1.4, 0.0)
## Quanto um ataque alcança além da base: 4 px de cada lado.
const REACH_MARGIN := Vector2(8.0, 8.0)
## Folga, em pixels, que quem encosta no Giorgino deixa para ele quando há algo sólido do
## outro lado. Sem ela, o aperto enfiava o corpo dele um décimo de pixel na parede, e o
## Godot não move quem começa o passo dentro de algo: ele ficava colado, apanhando, sem
## andar para lado nenhum, até o inimigo sair.
const ELBOW_ROOM := 0.25
## Quanto quem ela encara precisa passar da divisa entre duas das 8 direções para o
## desenho virar, em radianos. Quem anda na divisa vai de um lado ao outro dela a cada
## tick, e o desenho trocava de lado dezenas de vezes por segundo (2026-12-24).
const TURN_SLACK := 0.12

@export_group("Vida")
## Pontos de vida.
@export_range(1, 120, 1) var max_health := 3
## Multiplicador do dano da espada.
@export_range(0, 10, 1) var sword_factor := 1
## Multiplicador do dano do fogo.
@export_range(0, 10, 1) var fire_factor := 1
## Multiplicador do dano da chama forte. Em geral o dobro do fogo comum. Uma
## criatura de gelo grosso tem fogo comum zero e chama forte maior que zero.
@export_range(0, 20, 1) var strong_fire_factor := 2
## Multiplicador do dano da explosão.
@export_range(0, 10, 1) var blast_factor := 1

var health := 0

var _hit_tick := -1000
var _immune_tick := -1000
## Área em que um ataque dela procura o personagem.
var _reach := RectangleShape2D.new()

@onready var art: CreatureArt = $Art
@onready var _home := global_position
@onready var _base: CollisionShape2D = $Base


func move_with_impacts() -> void:
	super()
	_leave_room()


## Recua um triz de quem está encurralado entre ela e outra coisa.
func _leave_room() -> void:
	for i: int in get_slide_collision_count():
		var touch := get_slide_collision(i)
		var player := touch.get_collider() as Player
		if player:
			var back := touch.get_normal() * ELBOW_ROOM
			if player.test_move(player.global_transform, -back):
				move_and_collide(back)
			return


## Recebe um golpe. O empurrão vem separado, pela física. Quem herda decide
## quando o golpe vale.
func take_hit(_amount: int, _direction: Vector2, _kind := Hit.Kind.SWORD) -> void:
	pass


## Desconta o golpe da vida, conforme o multiplicador. Diz se ele feriu.
func _lose_health(amount: int, kind: Hit.Kind) -> bool:
	var factor := Hit.factor(kind, sword_factor, fire_factor, strong_fire_factor, blast_factor)
	if factor == 0:
		_refuse()
		return false
	health -= amount * factor
	_hit_tick = Clock.tick
	return true


## O golpe não a afeta: ela só pisca em cinza.
func _refuse() -> void:
	_immune_tick = Clock.tick
	Sfx.play(&"immune", self)


## Volta ao ponto inicial, parada e com a vida cheia.
func _restore() -> void:
	health = max_health
	art.life = 1.0
	art.settle()
	global_position = _home
	velocity = Vector2.ZERO


## Põe em jogo ou tira. Fora de jogo, ela não aparece nem bloqueia nada.
func _set_running(running: bool) -> void:
	visible = running
	process_mode = Node.PROCESS_MODE_INHERIT if running else Node.PROCESS_MODE_DISABLED
	_set_solid(running)


func _set_solid(solid: bool) -> void:
	_base.set_deferred("disabled", not solid)


## O personagem ao alcance do corpo dela, ou null: a base com uma margem de 4 px em
## volta. Serve para o bote dos inimigos e a investida dos chefes. Com dodged_in_air, o
## personagem no ar não conta: o bote de um inimigo comum passa por baixo dele. A
## investida de um chefe acerta de qualquer jeito.
func _player_in_reach(dodged_in_air := true) -> Player:
	_reach.size = (_base.shape as RectangleShape2D).size + REACH_MARGIN
	for target: Object in Probe.new(_reach, _base.global_position, [get_rid()]).touched(self, 32):
		var player := target as Player
		if player and not (dodged_in_air and player.is_airborne()):
			return player
	return null


## Para onde o desenho olha depois de ver toward: fica em look até ele passar bem da divisa.
static func turned(look: Vector2, toward: Vector2) -> Vector2:
	if absf(look.angle_to(toward)) <= PI / 8.0 + TURN_SLACK:
		return look
	return GameMath.snap_8(toward)


func _to_player() -> Vector2:
	var player := Player.find(get_tree())
	return (player.global_position - global_position) if player else Vector2.ZERO


## Diz se o aviso de ataque está aceso. Com o Giorgino no chão, não há mais a quem
## avisar, e ninguém fica amarelo na tela de derrota.
func _warns(elapsed: int) -> bool:
	if posmod(elapsed, WARNING_TICKS) >= WARNING_LIT_TICKS:
		return false
	var player := Player.find(get_tree())
	return player == null or not player.is_dead()


## Põe na tela o quadro, a vida e o clarão: vermelho ao levar dano, cinza
## quando o golpe não a afeta, amarelo piscando no aviso de um ataque e, fora
## isso, a cor pedida. O golpe vale mais que o aviso. elapsed são os ticks desde o
## começo da sequência, e left, os que faltam para ela dar lugar a outra.
func _show(
	clip: StringName,
	look: Vector2,
	elapsed: int,
	left := SpriteSheet.ENDLESS,
	color := Hit.NO_FLASH,
	warning := false
) -> void:
	var blinks := warning and _warns(elapsed)
	if Clock.tick - _hit_tick < Hit.FLASH_TICKS:
		color = Hit.HURT_FLASH
	elif Clock.tick - _immune_tick < Hit.FLASH_TICKS:
		color = Hit.IMMUNE_FLASH
	elif blinks:
		color = Hit.WINDUP_FLASH
	art.shake = WARNING_SHAKE if blinks else Vector2.ZERO
	art.life = float(health) / max_health
	art.flash(color)
	art.play(clip, look, elapsed, left)
