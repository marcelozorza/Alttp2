# Sir Giorgino

Sir Giorgino (Giorgino, no código e nos documentos) é um cachorro, e este é o jogo dele: uma aventura vista de cima, original, inspirada na jogabilidade de A Link to the Past e nas dungeons dos Zelda 2D. Cada ferramenta é arma e chave. São oito dungeons ligadas por um mundo pequeno, cada uma com o seu mapa, o seu item e o seu chefe, e uma dungeon de treino antes delas. Um segundo modo, o randomizado, embaralha os itens entre as dungeons.

Visão, princípios e decisões estão em [docs/design.md](docs/design.md). O estudo das dungeons de referência e as regras tiradas dele estão em [docs/referencias.md](docs/referencias.md).

## Como abrir

1. Instale o [Godot 4.7](https://godotengine.org/download), na versão padrão (a versão .NET não é necessária).
2. No gerenciador de projetos do Godot, clique em **Importar** e selecione o arquivo `project.godot` desta pasta.
3. Pressione **F5** para rodar. O jogo abre no menu.

## Jogar sem o Godot

A cada push, o GitHub monta o jogo para Windows. Na aba **Actions** do repositório, abra a execução mais recente de **Verificar** com marca verde, desça até **Artifacts** e baixe `giorgino-windows`. Dentro do zip há um só arquivo, com o nome do jogo e a versão, como `sir_giorgino_v0.13.5.exe`: é abrir e jogar. A trilha e os efeitos sonoros vão junto.

## Menu

- **Continuar.** Aparece quando há uma partida salva. Salva-se pela pausa, em qualquer lugar, e na tela de fim de cada dungeon. Quem salva no mundo ou na casa do Giorgino volta ao ponto em que estava, e quem salva no meio de uma dungeon, à porta dela, com tudo o que já fez lá dentro.
- **Novo jogo.** Pergunta se é com ou sem as dicas do chão e começa no mundo, ao sul, ao lado da casa do Giorgino, em que ele pode entrar. A entrada de cada dungeon abre quando a anterior é vencida, tem o número dela em algarismo romano em cima da porta, com o nome na barra do alto quando ele chega perto, e, vencida, fica com a placa do número em ouro e a luz acesa lá dentro. Ferramentas, melhorias e vida máxima passam de uma à outra. Quem sai de uma dungeon no meio, pela porta ou pela pausa, a acha como deixou quando volta. A pausa mostra o tempo jogado, que não corre nela nem nos menus, e a tela de vitória, o total.
- **Randomizado.** As mesmas oito dungeons, com as ferramentas e as melhorias embaralhadas entre os baús delas por uma semente, um número de 1 a 999999. O mesmo número dá o mesmo jogo em qualquer cópia, então dá para compartilhar. As entradas abrem todas de início, as chaves ficam nas dungeons delas, e cada baú aberto fica gravado na hora. A primeira mola encontrada é a mola e a segunda é a mola forte, seja qual for a ordem dos baús, e o mesmo vale para a chama e a bomba. O número aparece na pausa e na tela de vitória. O cronômetro fica na tela o tempo todo, à esquerda das chaves.
- **Sair.** Fecha o jogo.

O jogo abre em tela cheia, e F11 ou Alt+Enter alternam entre a tela cheia e a janela. Sem vida, o Giorgino cai e aparece a tela de derrota: tentar de novo volta à entrada da dungeon, com os itens, as portas e os baús como estavam.

## As dungeons

| | Dungeon | Salas | O que ela dá | Chefe |
|---|---|---|---|---|
| I | Castelo | 12 | bomba, chama e mola | Sentinela |
| II | Geleira | 10 | chama forte | Guardião antigo |
| III | Ruínas | 10 | mola forte e espada forte | Gorila |
| IV | Canil | 13 | frisbee e bomba forte | Pantera |
| V | Moinho | 12 | ventarola | Espantalho em chamas |
| VI | Torre | 8 | orelhas de voo | Gárgula |
| VII | Mina | 11 | guia retrátil | Toupeira de broca |
| VIII | Castelo Final | 14 | Orelhas x2, Fogo x3 e Bomba x3 | Rei de Ferro |

Todas têm também corações, que aumentam a vida, chaves pequenas e a chave grande da porta do chefe. Nenhuma ordem de abrir as portas prende o jogador.

## Controles

O jogo é feito para o controle. No teclado, a mão esquerda anda no WASD e a direita tem o losango do controle de SNES na mesma posição: I em cima, J à esquerda, L à direita e K embaixo. Cada tecla se troca na tela Teclado, no menu principal e na pausa.

| Ação | Controle | Teclado (padrão) |
|---|---|---|
| Andar, em 8 direções | analógico esquerdo ou direcional | W, A, S, D |
| Espada, que também abre os baús | botão de baixo (A no Xbox, B no SNES) | K |
| Item da esquerda, no começo a chama | X no Xbox, Y no SNES | J |
| Item de cima, no começo a bomba | Y no Xbox, X no SNES | I |
| Item da direita, no começo a mola | B no Xbox, A no SNES | L |
| Item do L e do R, no começo vazios | LB e RB no Xbox, L e R no SNES | U e O |
| Manter a frente e andar de lado | gatilhos, onde há | Shift |
| Menu de itens, para trocar o que cada botão usa | Back no Xbox, Select no SNES | Tab |
| Pausa, com o mapa da dungeon | Start | Esc |
| Só o mapa | | M |
| Tela cheia | | F11 ou Alt+Enter |

Nos menus, as setas e as teclas de andar movem o cursor, e Enter e a tecla da espada confirmam.

Segurar o botão da espada por meio segundo e soltar dá um giro completo, que fere duas vezes e meia o golpe comum. No ar, só a espada funciona, e o Giorgino passa por cima dos inimigos comuns. Os chefes continuam sólidos.

## Na tela

- **Vida:** os corações no alto, de dois pontos cada um. O jogo começa com três. Cada inimigo vencido tem 30% de chance de deixar um ossinho, que enche um coração e some em 10 s. Com 3 pontos ou menos, todo inimigo deixa um. Com 4 pontos ou menos, um som discreto avisa.
- **Chaves:** no canto de cima, à direita, com a chave grande ao lado.
- **Botões:** no canto de baixo, à direita, um losango na posição dos quatro botões do controle, com o L e o R em cima, e o que cada um usa. Os traços ao lado são as cargas da bomba e da chama. O botão escurece quando elas acabam.
- **Minimapa:** no canto de baixo, à esquerda, com as salas já visitadas.
- **Mapa:** nas salas visitadas aparecem baús fechados e abertos, portas, paredes rachadas, gelo e degraus. As outras são um rascunho a lápis. A caveira marca o chefe desde o começo, e a cabeça do Giorgino, o lugar dele.

## Ferramentas

- **Bomba:** fica no chão e explode em 1,5 s. Abre paredes rachadas e também machuca o Giorgino. A espada a empurra. São 2 cargas, que voltam 3 s depois da última. A **bomba forte** abre a parede com tábuas e causa o dobro do dano. A **Bomba x3** é uma bazuca: o foguete voa 8 casas e abre tudo, até a muralha de ferro.
- **Chama:** bola de fogo reta. Derrete gelo, acende tochas e bombas. São 5 cargas, que voltam 3 s depois da última. A **chama forte** é maior e derrete o gelo grosso. O **Fogo x3** derrete até o gelo eterno.
- **Mola:** pulo vertical, sem limite. No alto do pulo, encostado num degrau e apertando para cima, o Giorgino sobe. Para descer, basta andar contra a face. A **mola forte** pula mais alto e sobe o degrau duplo.
- **Frisbee:** vai até 6 casas e volta. Aciona guizo e placa de longe, por cima de buraco, deixa tonto o inimigo comum e traz o ossinho de vida. Fica preso por alguns segundos nos encaixes da sala da pantera.
- **Ventarola:** sopra um cone de 4 casas por até 2 s. Apaga paredes de fogo, gira cata-ventos e empurra bombas e inimigos leves.
- **Orelhas de voo:** um aperto e o Giorgino voa por até 4 segundos. Outro aperto o faz descer, e em cima de um buraco ele cai. A medalha acima da cabeça mostra o tempo que resta. As **Orelhas x2** voam mais alto e atravessam o buraco negro, que suga quem passa com as comuns.
- **Guia retrátil:** um gancho de 7 casas. Presa numa estaca, puxa o Giorgino por cima dos buracos. Também puxa o bloco pesado, a caixa e os inimigos leves.
- **Espada forte:** cada golpe fere uma vez e meia o de antes.

As melhorias valem assim que são achadas e não ocupam botão.

## O que barra o caminho e o que abre

| Bloqueio | Como se reconhece | O que abre |
|---|---|---|
| Parede rachada | buraco no meio, fendas e pedras caídas ao pé | bomba |
| Parede com tábuas | a mesma, com tábuas pregadas em xis | bomba forte |
| Gelo | bloco azul-claro | chama |
| Gelo grosso | azul com capa de neve, duas casas de fundo | chama forte |
| Gelo eterno | quase preto, com veios acesos | Fogo x3 |
| Parede de fogo | labaredas de um lado ao outro | ventarola |
| Muralha de ferro | placas rebitadas | Bomba x3 |
| Degrau | face de pedra de uma casa, com sombra ao pé | mola |
| Degrau duplo | face de duas casas, com sombra mais longa | mola forte |
| Buraco | fundo escuro, ou o céu na torre | orelhas de voo ou guia |
| Buraco negro | vórtice que puxa para dentro | Orelhas x2 |
| Porta de madeira | cadeado dourado | chave pequena, que se gasta |
| Porta do chefe | vermelha, com a caveira | chave grande |
| Grade de ferro | fila de estacas com um bloco no alto | interruptor da sala: pisar abre enquanto se está em cima, e o bloco pesado abre de vez |
| Grade vermelha | fecha quando se entra na sala | vencer os inimigos |
| Grades azul e laranja | uma abre quando a outra fecha | golpe no guizo |
| Grade amarela | há tochas apagadas na sala | todas acesas ao mesmo tempo |
| Grade verde | há uma placa com mostrador no chão | pisar nela e correr, ou acertá-la com o frisbee |
| Grade roxa | há guizos roxos na sala | espada ou frisbee em todos |
| Grade verde-água | há cata-ventos na sala, um por lâmpada da grade | ventarola em todos, até cada um travar |

Um golpe errado só faz o bloqueio tremer. O bloco pesado anda dentro do trilho rebaixado no chão. Os adornos das salas são só enfeite: nada deles barra ou esconde um caminho.

## Inimigos

| Inimigo | O que faz | O que funciona |
|---|---|---|
| Gatinho laranja | se abaixa e dá o bote | tudo |
| Lobo | bote forte e, de longe, uma bola de gosma que trava a espada | tudo, e a bomba mais |
| Cubo de gelo | desliza de cabeça | só fogo |
| Pingo de gelo | o mesmo, com o dobro do dano | só fogo, e a chama forte mais |
| Macaco | parado, joga coco na casa marcada no chão | tudo |
| Tatu de pedra | avança devagar, sem parar, e machuca ao encostar | só bomba |
| Morcego | voa em ziguezague, com a sombra no chão | tudo, um golpe basta |
| Naja | não sai do lugar e morde quem chega perto | tudo, e o fogo mais |
| Bolha de lava | anda devagar e deixa uma trilha de fogo | tudo |

As cores dizem o que está acontecendo, nos inimigos e nos chefes:

- **Amarelo piscando:** vai atacar, com a direção já travada. Saia da linha.
- **Área marcada no chão:** onde a gosma, o coco ou a pedra vai cair.
- **Escuro:** cansado depois do ataque, vulnerável.
- **Vermelho:** acabou de levar um golpe.
- **Cinza:** o golpe não o afeta. Falta outra ferramenta.
- **Estrelas na cabeça:** tonto.

Cada chefe é o exame do item da dungeon dele:

- **Guardião de gelo:** a chama quebra a casca, e o corpo apanha da espada e da bomba. A mola pula a onda da pancada.
- **Sentinela:** a bomba quebra a pedra, a chama derrete o gelo de baixo, e só então ela apanha. A pedra e o gelo voltam.
- **Guardião antigo:** o de gelo, com uma casca que só a chama forte quebra.
- **Gorila:** joga pedras e cocos do alto de quatro pilares e só apanha cochilando. A mola forte sobe até ele. Acordado, ele empurra para fora quem sobe. Depois de apanhar ele acorda e dá um tapa: saia de perto.
- **Pantera:** eriçada, nada a fere. Com o frisbee preso num dos três encaixes das paredes, a música e a luz caem, ela fica lenta e a espada fere. Ela segue atacando, devagar. O encaixe usado só reabre depois de os três serem usados.
- **Espantalho:** a ventarola apaga o anel de fogo em volta dele. A chama o acende de novo.
- **Gárgula:** só apanha pousada, em outra plataforma. As orelhas levam até lá.
- **Toupeira:** a guia a arranca da parede, e a espada fere enquanto ela está tonta.
- **Colosso:** cão de três cabeças que guarda o tesouro do Castelo final. A bomba abre a casca, e só a mola forte pula a onda alta dele.
- **Rei de Ferro:** só o foguete da Bomba x3 parte a armadura, e a espada fere enquanto ele está de joelhos.

## Estrutura

- `player/` personagem do jogador e a espada.
- `physics/` física de massa e momento usada pelo personagem e pelos objetos.
- `combat/` tipos de golpe, que decidem o que cada ferramenta afeta.
- `items/` itens e ferramentas: baú, bomba, bola de fogo, frisbee, ventarola, orelhas, guia, o foguete da Bomba x3 e a relíquia do fim.
- `obstacles/` bloqueios: paredes, gelos, fogo, ferro, portas, grade e a face do degrau.
- `mechanics/` mecanismos de sala: arena, guizos, tochas, placa, cata-vento, ventilador e gelo liso, com as grades que eles abrem. A câmera que mostra a grade que abre fora da tela está em `world/chapter/door_reveal.gd`.
- `objects/` objetos do mundo: o bloco pesado, o interruptor, a estaca e a placa de mensagem.
- `enemies/` inimigos e chefes.
- `progression/` leitura dos dados de cada dungeon, o mapa em texto, a lógica que diz se ela tem saída, o sorteio das sementes, o progresso da sessão (`progress.gd`), a legenda dos atores do mapa (`map_legend.gd`) e o caminho entre as telas (`flow.gd`).
- `ui/` menus, HUD, mapa, telas de fim e a fonte.
- `util/` funções compartilhadas: o relógio que para na pausa, a folha de quadros, o tremor da tela.
- `world/` salas e mapas. `chapter/` tem a cena que monta qualquer dungeon e as partes dela. `tutorial/`, `chapter_one/`, `chapter_two/`, `chapter_three/`, `kennel/`, `windmill/`, `sky_tower/`, `mine/` e `keep/` têm os dados do tutorial e das oito, com o mapa em texto e as tabelas de bloqueios e de itens separadas dele. `overworld/` tem o mundo que as liga, `home/`, a casa do Giorgino por dentro, `gallery/`, a galeria com um exemplar de cada peça, e `test_dungeons/`, seis dungeons de teste. As duas últimas só os testes abrem. `map_view.gd` desenha o mapa, `room_decor.gd` compõe os enfeites da sala e `map_walls.gd` monta a colisão.
- `audio/` música e efeitos sonoros. `music.gd` e `sfx.gd` são os autoloads Music e Sfx. `sfx/` tem os efeitos gerados e `music/`, uma faixa para cada lugar do jogo.
- `stage/` o palco, que desenha o jogo em 960x540 e amplia para a tela.
- `art/` os desenhos prontos para o Godot. `art/source/` tem os PNGs de onde eles saem, gerados por `tools/pixel/`.
- `tools/` testes, conferidores e geradores.
- `docs/` as decisões (`design.md`), os pedidos de Marcelo sobre cada desenho (`pedidos.md`) e o estudo das dungeons de referência (`referencias.md`).

## Conferir uma dungeon sem o Godot

```
python3 tools/check_chapter.py world/kennel/kennel_data.gd
```

Confere a geometria das salas e das portas, as regras de leitura visual (bloqueio de porta num nicho uma casa para dentro da sala, gelo grosso com duas casas de fundo, degrau com chão alto logo ao norte, altura do chão que fecha em todo o mapa, grade com um interruptor na mesma sala) e garante que a dungeon é vencível em qualquer ordem de abrir as portas trancadas e que nenhuma combinação de ferramentas prende o jogador. Qualquer linha `ERRO` precisa ser corrigida antes de publicar.

## Verificação automática

A cada push e a cada pull request, o GitHub roda as conferências do projeto (`.github/workflows/verificar.yml`): formatação e lint dos scripts com o gdtoolkit, o conferidor de todas as dungeons, o conferidor da pixel art (`python3 tools/check_art.py`) e os testes do jogo no Godot 4.7.2 sem tela. O resultado aparece na aba **Actions** do repositório e na marca ao lado de cada commit: verde passou, vermelho falhou, e a página da falha mostra qual conferência quebrou e a linha do erro.

Para rodar os testes no seu computador, com o Godot no PATH ou com o caminho dele:

```
sh tools/run_smoke_test.sh
sh tools/run_smoke_test.sh "C:/caminho/do/Godot_v4.7.2-stable_win64_console.exe"
```

Ele importa o projeto e roda ao mesmo tempo o teste de fumaça, os de cada item, mecanismo e dungeon, o do jogo inteiro, em que um piloto automático joga do Novo jogo à vitória pelos botões, e o do jogo ao acaso, que aperta botões sorteados em cada dungeon e nos menus. Falha se aparecer `SCRIPT ERROR`, erro do motor, se um teste não chegar ao fim ou se algum valor impresso pelo de fumaça for diferente do esperado em `tools/smoke_expected.txt`. Quando uma mudança de propósito altera um valor, confira a diferença e grave o arquivo de novo com `sh tools/run_smoke_test.sh godot gravar`.

Para conferir o modo randomizado em lote, `godot --headless --path . res://tools/seed_batch.tscn -- 3000` gera 3000 sementes, confere se cada uma tem saída e resume onde os itens caem.

## Editor de dungeons

`python3 tools/editor/build_editor.py` gera `tools/editor/editor_de_dungeons.html`, um arquivo único que abre no Chrome sem instalar nada. Ele já traz as dungeons do jogo, lidas dos arquivos de dados, e usa os desenhos de `art/source/` como ícones. Serve para desenhar salas e ideias com o mouse e deixar notas sobre mecânicas novas. Exportar imagem baixa um PNG do mapa inteiro com as notas. Exportar dados baixa um JSON com o mapa na mesma legenda de `progression/chapter_map.gd` (`rows`, `blocks`, `items`, `messages`) e as notas, pronto para virar um arquivo de dados. O editor não muda o jogo sozinho. O GitHub o gera de novo a cada push (artefato `editor-de-dungeons` na aba Actions), então mapas e desenhos novos entram sem mexer nele.

## Editar a pixel art

O jogo é medido em 640x360 pixels e desenhado em 960x540, então cada casa do mapa tem 48 por 48 pixels de arte. Todo desenho sai dos scripts de `tools/pixel/`, em Python:

- `palette.py` é a paleta mestra. Toda cor do jogo vem dela.
- `models/` tem os personagens, inimigos, chefes, objetos e árvores, feitos de volumes simples. `sdf.py` ilumina o modelo, põe o contorno e reduz aos tons da paleta.
- `sprites/` diz que quadros cada desenho tem, com o tamanho e o tempo de cada animação.
- `themes.py` faz o chão e as paredes de cada dungeon, e `world/`, o mundo de chegada.
- `interface.py`, `title.py`, `font.py` e `app_icon.py` fazem os painéis, a tela de título, a fonte, o ícone do programa e a imagem que aparece enquanto ele abre.

Para mudar um desenho, edite o script e rode, na pasta do projeto:

```
pip install -r tools/pixel/requirements.txt
python3 -m tools.pixel.build giorgino --folha folha.png
godot --headless --path . -s res://tools/build_art.gd
python3 tools/check_art.py
```

O primeiro comando só é preciso uma vez. O segundo gera os desenhos cujo nome começa com `giorgino`, em `art/source/`, e monta uma folha com todos os quadros para olhar. Sem nome, gera tudo, em uns dez minutos. O terceiro monta os recursos que o jogo usa, em `art/`. O último confere a paleta, os tamanhos e se sobrou ou faltou algum desenho.

`sh tools/capture_all.sh saida/` fotografa o mundo, as dungeons inteiras e as telas com o próprio Godot, para comparar a arte antes e depois de uma mudança. Precisa do `xvfb-run` e roda numa cópia do projeto já importada. Para uma sala ou um momento específico, veja as opções no topo de `tools/shot.gd`.

## Som

**Música.** Cada lugar do jogo tem a faixa dele em `audio/music/`: abertura, mundo, uma por dungeon, três de chefe, vitória, fim e derrota. A lista, a ideia de cada uma e o passo a passo para trocar uma faixa estão em `docs/trilha.md`. O volume da música fica no barramento Music, na aba Áudio, embaixo no editor.

**Efeitos.** Todos os efeitos são originais, montados por receitas de ruído, osciladores e filtros em `tools/sfx.py`, a 32 kHz, como o chip de som do Super Nintendo. Para mudar um som, edite a receita e gere de novo:

```
python3 tools/sfx.py              todos os sons
python3 tools/sfx.py jump land    só os nomes dados
python3 tools/sfx.py --reel x.wav todos num arquivo só, para ouvir em sequência
```

O volume e a variação de tom de cada efeito ficam na tabela `SOUNDS` de `audio/sfx.gd`. O volume geral dos efeitos fica no barramento Sfx. Os sons tocam em 8 vozes, como no Super Nintendo, e com as 8 ocupadas o som novo corta o mais antigo. O que faz som no mundo sai do lado da tela em que está e enfraquece fora dela: quem toca se apresenta, `Sfx.play(&"nome", self)`.

## Ajustar a sensação do andar

Com o jogo rodando (F5), abra a aba **Remoto** no painel de cena do editor, selecione `Player` e altere os valores no Inspetor. O efeito é imediato. Para guardar um valor, altere também em `player/player.tscn`.
