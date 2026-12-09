class_name OverworldData
## Textos do mundo de chegada. O mapa e os objetos ficam em world_layout.gd,
## gerado por tools/art/overworld_bake.py. Desde 2026-12-09 o mundo voltou ao
## tamanho de antes (40 por 26 casas) e não tem inimigos: o personagem começa
## na beira sul, atravessa o rio pela ponte de pedra, a caverna da dungeon de
## teste fica a leste, e a escada do barranco sobe ao planalto, com a pedra,
## o lago e as entradas na linha de árvores. A mina fica cavada no barranco,
## a torre suspensa no canto leste do planalto, e o canil e o moinho na
## baixada, um de cada lado do início.

## Placas de mensagem no chão: o centro da placa, em casas, e o texto, que só
## aparece enquanto o personagem pisa nela (pedido de Marcelo em 2026-11-11:
## as lajes com o texto sempre à vista saíram). Só as regras que valem desde o
## primeiro passo. Os itens o jogador descobre sozinho, e os nomes dos botões
## seguem o controle do Super Nintendo. As três placas da corrida (toque
## duplo, invencibilidade e fôlego) passaram a ensinar a espada nova e o
## golpe carregado quando a corrida foi desligada (2026-12-04). A da pedra
## dizia que ela guarda o jogo, que não tem salvamento desde 2026-11-13: no
## jogo original ela cura e é onde se volta ao cair no mundo (2026-12-05).
## As quatro primeiras ficam no caminho
## do início até a escada, e a quinta no caminho da caverna de teste.
const MESSAGES := [
	[Vector2(20.0, 22.5), "Botão B: espada."],
	[Vector2(20.0, 21.5), "A espada varre a frente, de um lado ao outro."],
	[Vector2(20.0, 14.5), "Segure B e solte: um giro em volta, mais forte."],
	[Vector2(20.0, 13.5), "Encostar num inimigo não machuca. O ataque dele, sim."],
	[Vector2(29.0, 21.5), "Aprenda aqui dentro."],
	[Vector2(20.0, 9.5), "A pedra cura. Quem cai no mundo volta a ela."],
	[Vector2(20.0, 7.5), "Dungeons por todo o mundo. Em cada uma, um chefe."],
]
