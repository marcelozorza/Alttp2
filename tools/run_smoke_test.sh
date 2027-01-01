#!/bin/sh
# Roda os testes do jogo no Godot sem tela e falha se aparecer erro de script,
# erro do motor ou conferência que não passou. É o que a verificação do GitHub
# roda a cada push.
#
#     sh tools/run_smoke_test.sh                     usa o godot do PATH
#     sh tools/run_smoke_test.sh /caminho/do/godot
#     sh tools/run_smoke_test.sh godot gravar        grava os valores do teste de fumaça
#
# Cada teste é uma cena à parte (tools/*_test.tscn), e eles rodam ao mesmo
# tempo, um por núcleo:
#
# - smoke: o teste de fumaça (tools/smoke_test.gd). Os valores impressos são
#   comparados, linha a linha, com os de tools/smoke_expected.txt. A linha do
#   ossinho fica de fora, porque depende de sorteio. Quando uma mudança de
#   propósito altera um valor, confira a diferença e grave o arquivo de novo.
# - mechanics: os mecanismos de sala, na bancada (tools/bench/bench_data.gd).
# - music: a faixa de cada lugar do jogo e o ponto de repetição de cada uma.
# - plate: nas três salas de botão verde com ventilador, quem corre sem o vento não chega.
# - floors: as passagens que não são porta: escadaria, escada e queda entre andares.
# - map: nas oito dungeons, nada tapa nada no mapa da pausa, e os andares da torre.
# - sfx: cada efeito com receita, arquivo e quem o peça, o lado e o volume do que está
#   fora da tela, e o que se ouve em cada mecanismo.
# - boomerang, fan, ears, leash e upgrades: cada item, na bancada dele.
# - loadout: os cinco botões de item, com o L e o R, e para onde vai o item achado.
# - crate: cada caixote com osso das nove dungeons quebra com um golpe e tem um osso.
# - reveal: o que abre se vê abrir. Fora da tela, a câmera vai mostrar a grade e volta.
# - pursuit: por onde os inimigos comuns chegam ao Giorgino, na bancada deles.
# - guardians: os chefes das dungeons 0 a 2 e o colosso, na sala de cada um.
# - gorilla: os quatro pilares, que só a mola forte sobe, e a luta com o gorila das Ruínas.
# - cling: o golpe em quem cola no chefe, nos nove, na sala de cada um.
# - ice: o gelo do chão racha no primeiro pulo e quebra no segundo, e o banho gelado de quem
#   cai, em cada dungeon com gelo.
# - miniboss: o chefe que guarda uma sala do Castelo final tranca as portas vermelhas, só as abre
#   vencido e não volta.
# - boss_doors: a sala de todo chefe se tranca com o Giorgino lá dentro e abre quando ele cai.
# - kennel, windmill, gargoyle, mine e keep: as dungeons 4 a 8 e seus chefes.
# - route: o piloto automático joga as dungeons 1 a 8 de baú em baú, pelos
#   botões. full_run: o jogo inteiro, do Novo jogo à tela de vitória.
# - return: resolve cada dungeon, sai pela porta, pela pausa e pela derrota, passa por
#   outra, volta e confere que tudo ficou como estava, em silêncio. O mesmo ao cair no
#   chefe e tentar de novo.
# - reset: o botão da pausa que zera a dungeon, nas oito, e o que ele não pode levar junto.
# - save: salva no mundo, no meio de cada dungeon e depois de cada chefe, esvazia a
#   memória como quem fecha o jogo e continua. E os arquivos estragados ou velhos.
# - random: botões sorteados no mundo e em cada dungeon, com menus e telas.
# - menu: os menus, do título à derrota, com teclas e mouse de verdade.
# - slots: cada tela parada e a troca entre elas cabem nos 256 lugares que a placa de vídeo
#   tem para quem pisca, some ou acende sozinho.
# - wildlife: o lugar dos bichinhos em todas as salas, e o rato que foge e volta.
# - world: no mundo de fora, toda moita se atravessa e farfalha, e a câmera anda às casas
#   certas da borda.
# - railing: toda parede que não se pula tem grade de lanças, nenhum degrau tem, e a da
#   parede rachada some quando ela cai.
# - hurt_floor: o chão que machuca fere quem anda, não quem pula, o vento joga em cima dele
#   e quem cai no buraco não volta para ele.
#
# Os erros do driver de áudio, que não existe sem tela, são ignorados.
# Um teste que não carrega nunca chamaria o fim, então cada um tem um prazo.
set -u
GODOT="${1:-godot}"
MODE="${2:-}"
TESTS="$(ls tools/*_test.tscn | sed -e 's|^tools/||' -e 's|_test\.tscn$||')"
LOGS="$(mktemp -d)"
FAILED=0

fail() {
	echo "FALHOU: $1"
	FAILED=1
}

"$GODOT" --headless --path . --import > /dev/null 2>&1

# Os recursos de art/ têm de ser os que saem dos PNGs de art/source.
if ! "$GODOT" --headless --path . -s res://tools/build_art.gd -- conferir > "$LOGS/art.log" 2>&1; then
	grep "^ARTE" "$LOGS/art.log"
	fail "art/ não acompanha art/source, rode tools/build_art.gd"
fi

# Nenhum script pode ter aviso do Godot, que só os escreve com o depurador ligado.
echo c | timeout 300 "$GODOT" --headless -d --path . res://tools/warnings.tscn > "$LOGS/warnings.log" 2>&1
if grep -B 1 "GDScript::reload" "$LOGS/warnings.log"; then
	fail "há aviso em algum script"
fi

CORES="$(nproc 2>/dev/null || echo 2)"
export GODOT LOGS
echo "$TESTS" | xargs -P "$CORES" -I{} sh -c \
	'timeout 900 "$GODOT" --headless --fixed-fps 60 --path . "res://tools/{}_test.tscn" > "$LOGS/{}.log" 2>&1'

for TEST in $TESTS; do
	LOG="$LOGS/$TEST.log"
	if grep -q "SCRIPT ERROR" "$LOG"; then
		grep -A 3 "SCRIPT ERROR" "$LOG" | head -20
		fail "erro de script em ${TEST}_test"
	fi
	if grep "ERROR" "$LOG" | grep -v -e "audio" -e "init_output_device" -e "status < 0" -e "still in use" -e "SCRIPT ERROR" | grep .; then
		fail "erro do motor em ${TEST}_test"
	fi
	if [ "$TEST" = "smoke" ]; then
		continue
	fi
	# Cada um termina com uma linha "NOME: N conferências, 0 falhas".
	grep -e "^FALHOU" "$LOG"
	if ! grep -E "^[A-ZÁÉÍÓÚÃÕÇ ]+: .* 0 falhas" "$LOG"; then
		tail -5 "$LOG"
		fail "o teste ${TEST}_test acusou erro ou não chegou ao fim"
	fi
done

LOG="$LOGS/smoke.log"
FOUND="$LOGS/smoke_found.txt"
grep -E "^[A-ZÁÉÍÓÚÃÕÇ ]+: " "$LOG" | grep -v -e "^OSSINHO" -e "^WARNING" -e "^ERROR" -e "^SCRIPT ERROR" > "$FOUND"
if ! grep -q "^CONTINUAR" "$LOG"; then
	fail "o teste de fumaça não chegou ao fim"
elif [ "$MODE" = "gravar" ]; then
	cp "$FOUND" tools/smoke_expected.txt
	echo "Valores esperados gravados em tools/smoke_expected.txt."
elif ! diff tools/smoke_expected.txt "$FOUND"; then
	fail "algum valor do teste de fumaça mudou (esperado < e encontrado >)"
fi

rm -rf "$LOGS"
[ "$FAILED" = 0 ] && echo "Todos os testes passaram."
exit "$FAILED"
