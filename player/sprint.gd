class_name Sprint
extends Node
## A corrida do Giorgino, com dois toques na mesma direção, e o fôlego que a
## limita.
##
## Desligada por enquanto (pedido de Marcelo em 2026-12-04: "a corrida com dois
## toques não tem utilidade"). Desligada, o toque duplo não faz nada, e com ele
## somem o fôlego, o cansaço e a invencibilidade da corrida. O código fica para
## quando ela voltar, e a bancada dos mecanismos a liga só para conferir a placa
## de tempo.

@export var enabled := false
## Velocidade da corrida, em pixels por segundo.
@export_range(20.0, 800.0, 1.0) var speed := 300.0
## Tempo máximo, em segundos, entre os dois toques na mesma direção para
## começar a correr. A corrida dura enquanto a direção estiver pressionada.
@export_range(0.1, 0.5, 0.01) var double_tap_window := 0.3
## Ligado, dá para mudar de direção correndo, para os lados ou em diagonal.
## Desligado, a corrida é em linha reta e termina ao mudar de direção. Em
## qualquer caso, apertar uma direção com componente para trás cancela a
## corrida, como uma freada.
@export var can_steer := true
## Segundos de corrida contínua até cansar. Zero desliga o fôlego.
@export_range(0.0, 20.0, 0.5) var breath_time := 3.0
## Segundos andando ou parado para recuperar o fôlego todo. Sem fôlego, o duplo
## toque não faz nada, e nada aparece na tela de propósito (pedido de Marcelo em
## 2026-11-06): é só a sensação de ter de esperar.
@export_range(0.0, 20.0, 0.5) var rest_time := 4.0
## Segundos de cansaço depois que o fôlego acaba (pedido de Marcelo em
## 2026-11-11): ele anda a tired_speed, mais lento que o andar normal, e
## gotas de suor saltam da cabeça. Zero desliga o cansaço.
@export_range(0.0, 10.0, 0.5) var tired_time := 3.0
## Velocidade andando cansado, em pixels por segundo.
@export_range(20.0, 600.0, 1.0) var tired_speed := 100.0
## Correndo, nenhum ataque tira vida (decisão de Marcelo em 2026-11-06): a
## corrida é a esquiva, e o fôlego é o que a limita. A física da batida
## continua, então correr contra um inimigo ainda ricocheteia.
@export var invincible := true

## Direção da corrida, a do tick anterior e se ela acabou de ser apertada.
var _direction := Vector2.ZERO
var _previous := Vector2.ZERO
var _pressed := false
## O toque anterior: a direção que foi solta e quando.
var _last_direction := Vector2.ZERO
var _last_tick := 0
## Fôlego, de 0 (cansado) a 1 (cheio), e se falta enchê-lo para correr.
var _breath := 1.0
var _winded := false
var _tired_until_tick := -1000


## Lê a direção deste tick, correndo ou não.
func read(direction: Vector2) -> void:
	_pressed = _previous == Vector2.ZERO and direction != Vector2.ZERO
	if direction == Vector2.ZERO and _previous != Vector2.ZERO:
		_last_direction = _previous
		_last_tick = Clock.tick
	_previous = direction


## Diz se a direção apertada agora começa a corrida: a mesma que acabou de ser
## solta, dentro de double_tap_window. Quem já vinha andando para um lado só
## precisa soltar e apertar de novo, porque a andada conta como o primeiro toque
## (pedido de Marcelo em 2026-11-13). O toque duplo é consumido.
func starts() -> bool:
	if not enabled or not _pressed or _previous != _last_direction:
		return false
	if Clock.tick - _last_tick > GameMath.ticks(double_tap_window):
		return false
	_last_direction = Vector2.ZERO
	if _winded:
		return false
	_direction = _previous
	return true


## Diz se a corrida segue com a direção deste tick.
func goes_on() -> bool:
	if _previous == Vector2.ZERO or _previous.dot(_direction) < 0.0:
		return false
	if _previous != _direction and not can_steer:
		return false
	_direction = _previous
	return true


## Gasta o fôlego correndo e o recupera no resto do tempo. Devolve falso quando
## ele acaba: o Giorgino para de correr e só corre de novo com ele cheio.
func breathe(running: bool) -> bool:
	if not enabled or breath_time <= 0.0:
		return true
	if not running:
		_breath = minf(1.0, _breath + 1.0 / maxf(1.0, GameMath.ticks(rest_time)))
		_winded = _winded and _breath < 1.0
		return true
	_breath = maxf(0.0, _breath - 1.0 / GameMath.ticks(breath_time))
	if _breath > 0.0:
		return true
	_winded = true
	_tired_until_tick = Clock.tick + GameMath.ticks(tired_time)
	return false


## Verdadeiro nos segundos de cansaço depois que o fôlego acaba.
func is_tired() -> bool:
	return Clock.tick < _tired_until_tick
