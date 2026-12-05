class_name OverworldData
## Textos do mundo de chegada. O mapa e os objetos ficam em world_layout.gd,
## gerado por tools/art/overworld_bake.py (redesenho de 2026-12-04, pela
## referência de Marcelo): o personagem começa na beira sul, atravessa o rio
## pela ponte de pedra, a caverna da dungeon de teste fica a leste da
## encruzilhada, e a escada do barranco sobe ao planalto, com a pedra de
## salvamento, o lago e as três primeiras dungeons no norte. As outras ficam
## pelo mapa: o canil e a mina na baixada, o moinho no campo a leste do rio e
## a torre suspensa no planalto (2026-12-04).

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
## do início até a encruzilhada, e a quinta no caminho da caverna de teste.
const MESSAGES := [
	[Vector2(40.0, 42.5), "Botão B: espada."],
	[Vector2(40.0, 41.5), "A espada varre a frente, de um lado ao outro."],
	[Vector2(40.0, 33.5), "Segure B e solte: um giro em volta, mais forte."],
	[Vector2(40.0, 32.5), "Encostar num inimigo não machuca. O ataque dele, sim."],
	[Vector2(59.0, 25.5), "Aprenda aqui dentro."],
	[Vector2(40.0, 14.5), "A pedra cura. Quem cai no mundo volta a ela."],
	[Vector2(40.0, 10.5), "Dungeons por todo o mundo. Em cada uma, um chefe."],
]
