# Trilha

Cada lugar do jogo tem a faixa dele. Marcelo pediu em 2026-12-22, depois de jogar, para tirar as músicas que havia e compor uma trilha original no espírito das pequenas sinfonias do Super Nintendo (Zelda, Final Fantasy, Dragon Quest), com muita variação: uma faixa para cada dungeon, outra na sala do chefe e uma de abertura. O Google Lyria também foi escolha dele.

O que todas têm em comum: uma melodia que se canta depois de ouvir uma vez, orquestra de samples curtos com o agudo abafado do chip de som do console, eco curto e andamento constante. O que muda de uma para outra é o conjunto de instrumentos e o ritmo, para o jogador saber onde está de olhos fechados.

## Faixas

O tom e o andamento são os que foram pedidos ao Lyria.

| Arquivo | Onde toca | Tom e andamento | Ideia |
| --- | --- | --- | --- |
| `title` | Título, semente, treino e a casa do Giorgino | Ré maior, 92 | A cortina abre num vale ao amanhecer. Harpa, trompas e cordas, com o tema do herói. |
| `overworld` | Mundo | Ré mixolídio, 124 | Passo de caminhada. Flauta e violinos, trompas na segunda parte, pandeiro. |
| `stone` | O tutorial, a Caverna e a sala de teste, hoje fora do jogo | Sol dórico, 108 com suingue | Primeira aventura no escuro. Clarinete pergunta e flauta responde, sobre pizzicato e marimba. |
| `castle` | Capítulo 1, a Fortaleza e a Torre do menu | Ré menor, 116 | Barroco e ameaçador. Cravo que não para, trompa e um motivo de quatro notas que desce. |
| `ice` | Capítulo 2 e o Lago gelado do menu | Si menor para ré maior, 96 | Triste e bonita. Ocarina sobre sinos de vidro, e as cordas abrem depois. |
| `moss` | Capítulo 3, o Templo e o Jardim do menu | Mi menor pentatônico, 112 em 3+3+2 | Templo no meio do mato. Flauta de pã, tambores de mão, marimba. |
| `kennel` | Capítulo 4 | Dó menor, 116 com suingue | Na ponta dos pés entre cães enormes. Fagote, clarinete, trompete com surdina, tuba. |
| `windmill` | Capítulo 5 | Sol menor, valsa a 144 | Conto de aldeia com um segredo. Acordeão, caixa de música e estalos de engrenagem. |
| `sky` | Capítulo 6 | Lá lídio, 138 | Leveza acima das nuvens. Flauta e violinos em frases longas, harpa. |
| `mine` | Capítulo 7 | Mi menor, 125 | Baixo e bateria conduzem do começo ao fim. Um riff com pausas anda por Mi, Lá, Dó e Si, e a bigorna responde nelas. Sem metais. |
| `keep` | Capítulo 8 | Dó menor, marcha a 104 | O Rei de Ferro espera lá em cima. Órgão, metais graves, caixa e sinos. |
| `boss_early` | Chefes da dungeon de teste ao capítulo 3 | Ré menor, 164 | O medo vira coragem. Baixo acelerado, metais e órgão. |
| `boss_late` | Chefes dos capítulos 4 a 7 | Mi menor, 160 | Mais tensa. Um gancho de três notas no trompete e cordas em corrida. |
| `lullaby` | A luta da Pantera, enquanto o frisbee está preso no encaixe | Mi bemol maior, valsa lenta a 114 | A melodia da luta vira canção de ninar. Caixinha de música, com cordas ao longe. |
| `boss_final` | Rei de Ferro | Ré menor, 152 | Tocata de órgão, bateria e metais. No meio, a melodia vira esperança. |
| `victory` | Tela de dungeon vencida | Si bemol maior, 132 | Fanfarra curta e uma marcha tranquila enquanto o tempo aparece. |
| `ending` | Tela de jogo vencido | Ré maior, 76 | A volta para casa. Harpa e oboé, depois a orquestra. |
| `defeat` | Tela de derrota | Ré menor, 72 | Tristeza curta, com um fio de esperança para tentar de novo. |

## Quando cada uma entra

- Quem escolhe a faixa é a cena, com `Music.play` (`audio/music.gd`). A faixa da dungeon tem o nome do tema visual da sala em que se começa (`DungeonTheme.name`), e a do chefe fica na cena dele (`music` em `enemies/boss.gd`).
- Cada dungeon tem uma faixa só, que atravessa portas, escadas e quedas sem recomeçar. Uma sala de outro tema não a troca: na adega do castelo, que é de pedra, segue a música do castelo.
- Na troca, a anterior some em 0,4 s e a nova entra do começo. Pedir a que já toca não muda nada, e a que ainda está sumindo volta de onde está.
- A do chefe entra quando o Giorgino entra na sala com o chefe vivo. Fora da sala ela leva 1,2 s para sumir, então quem é jogado para fora por um golpe e volta logo continua ouvindo a mesma luta.
- Na luta da Pantera, o frisbee que se prende no encaixe para a música como quem segura um disco: ela perde a rotação até parar, em 0,7 s, e entra a canção de ninar. O ronronado da Pantera espera a música parar, porque antes a cobria. Quando ele se solta, a da luta pega rotação em 0,4 s e segue de onde parou. A canção também guarda o lugar dela, e cada vez que o frisbee se prende toca a frase seguinte. São quatro frases de 4,3 s, o que sobra dos 5 s do encaixe. Quem pede é a cena do chefe, com `Music.interrupt` e `Music.resume`, e a derrota, a vitória e a saída da sala calam as duas.
- Vencido o chefe, a música some durante a queda dele, em 1,2 s, com as três pancadas do som por cima, e o silêncio chega quando a relíquia pousa. O toque da relíquia soa sozinho enquanto o Giorgino comemora, e a fanfarra entra com o retrato dele, 1,3 s depois. Vencida a última dungeon, a música do fim do jogo entra com a manhã.
- Na queda, a música some, e a da derrota entra junto com a tela.
- A introdução toca uma vez e o resto se repete sem emenda. A de abertura vai até o fim e recomeça. Só a do fim do jogo toca uma vez e termina.
- A pausa para a música, e ela volta de onde estava.

## Como foi feita

O Google Lyria 3 Pro gerou 40 tomadas, de duas a cinco por faixa, a partir de um texto com instrumentos, tom, andamento, clima e a forma da música, seção por seção. A escolha de cada uma partiu de notas automáticas de melodia, clima e fidelidade ao estilo. Nenhuma tomada escolhida é definitiva até Marcelo ouvir.

A da Mina é um arranjo, feito em 2026-12-27. Marcelo gostou do começo da faixa anterior, só de baixo e com ar industrial, e recusou a fanfarra de metais que vinha depois. Pediu uma evolução do baixo e bateria do submundo de Super Mario 1, com os acordes no próprio baixo e a volta ao começo. O Lyria não deu isso numa tomada só. Do que ele gerou saíram o som do baixo, a bateria, a marimba e a percussão da abertura, e a linha do baixo, a bigorna e os canos de ferro foram escritos por cima. O programa está em `audio/trilha/mina-nova/`, na pasta do projeto.

A canção de ninar da Pantera não passou pelo Lyria. `python3 -m tools.music.lullaby` a escreve nota por nota e grava o arquivo do jogo, sempre igual. A melodia é a de `boss_late`, que soa em dó menor: o gancho de três notas e a resposta dele ficam como estão, e os acordes por baixo passam para mi bemol maior, no compasso de uma valsa lenta. Ela fica em -17 LUFS, mais baixa que a luta, para a volta da agitada se sentir.

As tomadas e os textos ficam fora do repositório, na pasta do projeto, em `audio/trilha/tomadas/` e `audio/trilha/pedidos.md`. `tools/music/build.py` transforma as escolhidas nos arquivos do jogo:

- Aproxima o timbre delas, para soarem como um disco só, e abafa o agudo acima de 16 kHz.
- Levanta devagar os trechos fracos, para a introdução não sumir atrás dos efeitos. O console quase não tinha dinâmica.
- Iguala o volume: -14,5 LUFS nos lugares, o mesmo das músicas anteriores do mundo e das dungeons, -13,5 nas lutas e -15 na derrota.
- Emenda a repetição. O Lyria repete as seções quase amostra por amostra, então o programa procura o ataque de nota em que a música coincide melhor com ela mesma e corta ali.

## Trocar uma faixa

1. Ponha a tomada nova na pasta das tomadas e o nome dela em `tools/music/takes.py`. `period` é a distância, em segundos, entre uma seção e a repetição dela.
2. Rode `python3 -m tools.music.build PASTA nome`. Precisa do ffmpeg e do que está em `tools/pixel/requirements.txt`.
3. Abra o projeto no Godot, que completa o `.import` da faixa.
4. Rode `godot --headless --fixed-fps 60 --path . res://tools/music_test.tscn`. Ele confere se cada lugar tem a faixa dele e se a repetição passa sem estalo.

## Antes do lançamento

- Confirmar nos termos do Magnific, por onde o Lyria foi usado, que o plano cobre música dentro de um jogo vendido (magnific.com/legal/ai-products).
- Declarar na Steam a música gerada por IA. O [questionário de conteúdo](https://partner.steamgames.com/doc/gettingstarted/contentsurvey) pergunta sobre arte, som e texto gerados antes do lançamento.
- O Lyria põe em todo áudio uma marca que não se ouve, o SynthID, que o identifica como feito por IA.
