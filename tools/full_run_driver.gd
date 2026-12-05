extends "res://tools/route_test.gd"
## O piloto automático das dungeons (tools/route_test.gd) a serviço do teste
## do jogo inteiro (tools/full_run_test.gd). Não joga nada sozinho: o teste
## do jogo inteiro abre o capítulo pelo fluxo do jogo, entrando pela porta
## do mundo, e pede a este nó que siga a rota de tools/route_plans.gd naquele
## capítulo, com as ferramentas e a vida que o Giorgino trouxe das dungeons
## anteriores, e não com as dos dados do capítulo.
##
## Herda a busca do caminho e a condução do piloto. Como no piloto, os
## inimigos comuns saem do mapa e o Giorgino não perde vida: o que se procura
## aqui são as travas de mapa, de item e de fluxo.


## Só prepara a caixa da física. O piloto começaria a jogar sozinho.
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var shape := RectangleShape2D.new()
	shape.size = PROBE
	_query.shape = shape
	_query.collision_mask = Layers.SCENERY


## Segue a rota do capítulo aberto e devolve quantos trechos travaram.
func drive(chapter: Chapter, number: int) -> int:
	_chapter = chapter
	_player = chapter.player()
	_map = chapter.map
	_player.invulnerable = true
	_query.exclude = [_player.get_rid()]
	_clear_enemies()
	_legs = 0
	_stalls = 0
	_falls = 0
	for step: Array in RoutePlans.route(number):
		await _step(step)
	_release_all()
	print(
		"ROTA DO CAPÍTULO %d: %d trechos, %d travas, %d quedas" % [number, _legs, _stalls, _falls]
	)
	return _stalls


## Leva o Giorgino a uma das casas do capítulo aberto, pelos botões.
func walk_to(cells: Array[Vector2i]) -> bool:
	var reached: bool = await _travel(cells)
	_release_all()
	return reached


## Esquece o capítulo, que vai sair da árvore.
func forget() -> void:
	_release_all()
	_chapter = null
	_player = null
