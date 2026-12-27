# Giorgino

Jogo de aventura top-down em Godot 4.7 com GDScript. O herói e o jogo se chamam Sir Giorgino desde a v0.13.5 (Sir Giorgio, na v0.13.4). O Sir só aparece no que o jogador vê. O código, os arquivos e os documentos seguem com Giorgino, e o repositório, com o nome antigo, alttp2. Visão, princípios e decisões ficam em `docs/design.md`. Atualize esse documento quando uma decisão for tomada ou mudar.

## Convenções

- Identificadores de código em inglês. Comentários e documentação em português.
- GDScript com tipagem estática.
- Arquivos e pastas em snake_case, organizados por funcionalidade (`player/`, `world/`), com cena e script lado a lado.
- Movimento e física rodam em `_physics_process` (passo fixo). Nada que afete o resultado de uma ação pode depender da taxa de quadros.
- Uma sala tem o tamanho e o lugar que quiser, de 20 por 10 casas para cima, com lados pares. `ROOMS`, `WAVES`, `ROOM_THEMES`, `DROPS`, `WAYS_DOWN`, `PLATE_TIMES` e `TORCH_TIMES`, nos dados, contam em casas. `SAME_MAPS` diz os mapas de antes em que a partida salva ainda vale: mapa mexido sem isso recomeça a dungeon de quem a salvou no meio. `FLOORS` diz o andar de cada sala, para o nome no mapa e na barra do alto. `ONE_CRYSTAL` faz de todos os guizos da dungeon um só. A escadaria (`≡`), a escada entre andares (`①` a `⑨`) e o buraco que leva ao andar de baixo (`▽`) estão em `progression/map_legend.gd`.
- A partida salva fica em `progression/save_game.gd`, e o exe novo tem de abrir o arquivo do velho. Dado novo que precise ser salvo entra no `snapshot` e no `restore` de quem o guarda (`Progress`, `Loadout`), com um valor de jogo novo para quando faltar no arquivo.
- O nome do jogo e o número da versão estão só em `project.godot` (`application/config/name` e `version`), e deles saem a janela, a legenda do mapa, o canto da tela inicial, o nome do exe e as propriedades dele (`tools/export_windows.sh`). A versão sobe antes de cada exe entregue a Marcelo. `custom_user_dir_name` guarda a pasta das partidas de quando o jogo se chamava Giorgino, e não muda.
- Ferramentas, locais de item e bloqueios são dados separados do mapa. A versão linear do jogo é uma distribuição fixa desses dados.
- O mundo é medido em 640x360 pixels e desenhado em 960x540. Uma casa tem 32 pixels do mundo e 48 de arte, e todo desenho tem lados múltiplos de 3. O que se move passa por `ArtTexture.pixel` ou `ArtTexture.snap`.
- Antes de redesenhar uma peça, leia a linha dela em `docs/pedidos.md`, que guarda o que Marcelo pediu para cada desenho. Pedido novo entra lá no mesmo dia.
- A pixel art é gerada por `tools/pixel/`: `python3 -m tools.pixel.build nome` grava o PNG em `art/source/`, e `tools/build_art.gd` monta `art/*.res`. Nunca edite o PNG à mão. Toda cor vem da paleta mestra (`tools/pixel/palette.py`).
- A cor viva é do que se usa. Enfeite de sala se desenha com `behind` (`tools/pixel/sprites/__init__.py`), que o escurece e o aproxima da parede, e `tools/check_art.py` acusa o que ficar de fora.
- Cada lugar do jogo tem uma faixa em `audio/music/`, pedida pela cena com `Music.play`. As faixas saem de `python3 -m tools.music.build`, que também grava o ponto de repetição no `.import`. A canção de ninar da Pantera é a exceção: sai de `python3 -m tools.music.lullaby`. Lista, ideia de cada uma e como trocar em `docs/trilha.md`.
- Quem faz som no mundo toca com `Sfx.play(&"nome", self)`, para o som sair do lado certo da tela. A receita de cada efeito fica em `tools/sfx.py`, que grava o WAV (`python3 tools/sfx.py nome`), e o volume, na tabela de `audio/sfx.gd`. `tools/sfx_test.gd` acusa som sem receita, sem arquivo ou que ninguém pede.

## Verificação

- Rode `gdformat --check .` e `gdlint .` (pacote `gdtoolkit==4.5.0` no PyPI, a versão que o GitHub usa) em todo script alterado.
- Rode `python3 tools/check_chapter.py <arquivo de dados>` em todo capítulo alterado. Nenhuma linha `ERRO` pode aparecer.
- Os mecanismos de sala ficam em `mechanics/`. `tools/mechanics_test.gd` confere cada um na bancada `tools/bench/bench_data.gd`, que não faz parte do jogo, e roda dentro de `tools/run_smoke_test.sh`. Todo teste que joga herda de `tools/play_test.gd`, que abre a dungeon, põe o Giorgino numa casa e aperta os botões.
- Rode `python3 tools/check_art.py` em todo desenho alterado (precisa de `tools/pixel/requirements.txt`). Nenhuma linha `ERRO` pode aparecer.
- Com o Godot disponível, rode também `sh tools/run_smoke_test.sh godot`, que roda todos os testes ao mesmo tempo, numa cópia do projeto. Nenhuma linha com `FALHOU` pode aparecer. Os valores do teste de fumaça têm de bater com `tools/smoke_expected.txt`.
