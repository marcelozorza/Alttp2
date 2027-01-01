class_name OverworldData
## Textos do mundo de chegada. O mapa e os objetos ficam em world_layout.gd,
## gerado por tools/pixel/world/place.py. Desde 2026-12-09 o mundo voltou ao
## tamanho de antes (40 por 26 casas) e não tem inimigos: o personagem começa
## na beira sul, com a casa dele a oeste, atravessa o rio pela ponte de pedra,
## e a escada do barranco sobe ao planalto, com a praça, o lago e as entradas
## na linha de árvores. A mina fica cavada no barranco, a torre suspensa no
## canto leste do planalto, a casa de campo da dungeon 4 na outra margem do
## rio e o moinho a leste do início.

## Placas de mensagem no chão: o centro da placa, em casas, e o texto, que só
## aparece enquanto o personagem pisa nela (pedido de Marcelo em 2026-11-11:
## as lajes com o texto sempre à vista saíram). Só as regras que valem desde o
## primeiro passo. Os itens o jogador descobre sozinho, e os nomes dos botões
## seguem o controle do Super Nintendo. As três placas da corrida (toque
## duplo, invencibilidade e fôlego) passaram a ensinar a espada nova e o
## golpe carregado quando a corrida foi desligada (2026-12-04). A da praça
## ensina a salvar, no lugar em que ficava a pedra de salvamento (2026-12-26).
## As quatro primeiras ficam no caminho do início até a escada.
const MESSAGES := [
	[Vector2(20.0, 21.0), "Botão B: espada."],
	[Vector2(20.0, 20.0), "A espada varre a frente, de um lado ao outro."],
	[Vector2(20.0, 14.5), "Segure B e solte: um giro em volta, mais forte."],
	[Vector2(20.0, 13.5), "Encostar num inimigo não machuca. O ataque dele, sim."],
	[Vector2(20.0, 9.5), "Start: pausa. Ali se salva o jogo, em qualquer lugar."],
	[Vector2(20.0, 7.5), "Desafios por todo o mundo. Em cada um, um chefe."],
]

## As duas placas de madeira com seta, que já estão no desenho do mundo: o meio da casa delas,
## em casas, e o texto, que aparece enquanto o Giorgino encosta nela. Diz para onde a seta
## aponta (pedido de Marcelo em 2027-01-01: de pé e mudas, pareciam de ler). Não são dicas, e
## valem também no jogo sem elas.
const SIGNS := [
	[Vector2(22.5, 24.5), "Por aqui: V Moinho e IV Canil."],
	[Vector2(22.5, 5.5), "Por aqui: VIII Castelo Final,\nII Geleira e VI Torre."],
]
