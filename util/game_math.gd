class_name GameMath
## Utilitários compartilhados pelo personagem, pelas armas e pelos inimigos.


## Reduz um vetor a uma das 8 direções, com as diagonais normalizadas.
static func snap_8(vector: Vector2) -> Vector2:
	if vector == Vector2.ZERO:
		return vector
	var angle := snappedf(vector.angle(), PI / 4.0)
	return Vector2(roundf(cos(angle)), roundf(sin(angle))).normalized()


## A direção de um vetor, para empurrar quem apanha para longe. Sem vetor (os dois no mesmo
## ponto), vale a de fallback, para baixo se não for dada.
static func away(vector: Vector2, fallback := Vector2.DOWN) -> Vector2:
	return vector.normalized() if vector != Vector2.ZERO else fallback


## Reduz um vetor à direção reta mais perto dele, uma das 4.
static func snap_4(vector: Vector2) -> Vector2:
	if absf(vector.x) >= absf(vector.y):
		return Vector2(signf(vector.x), 0.0)
	return Vector2(0.0, signf(vector.y))


## Converte segundos em ticks de física. Todos os tempos de jogo são contados
## em ticks, para que o resultado não dependa da taxa de quadros.
static func ticks(seconds: float) -> int:
	return roundi(seconds * Engine.physics_ticks_per_second)


## Tempo de jogo no formato minutos:segundos.centésimos, a partir de ticks. Depois de uma hora
## as horas vêm na frente, como na pausa: 125 minutos eram "125:03.67", e agora "2:05:03.67".
static func time_text(elapsed: int) -> String:
	return "%s%02d" % [seconds_text(elapsed), hundredths(elapsed)]


## Tempo de jogo em horas, minutos e segundos, para a pausa.
static func played_text(elapsed: int) -> String:
	var seconds := elapsed / Engine.physics_ticks_per_second
	return "%d:%02d:%02d" % [seconds / 3600, seconds / 60 % 60, seconds % 60]


## A parte do tempo que só muda de segundo em segundo, até o ponto.
static func seconds_text(elapsed: int) -> String:
	var seconds := elapsed / Engine.physics_ticks_per_second
	if seconds >= 3600:
		return "%d:%02d:%02d." % [seconds / 3600, seconds / 60 % 60, seconds % 60]
	return "%02d:%02d." % [seconds / 60, seconds % 60]


static func hundredths(elapsed: int) -> int:
	var rate := Engine.physics_ticks_per_second
	return roundi(elapsed % rate * 100.0 / rate)
