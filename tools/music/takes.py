"""As faixas do jogo e a tomada de cada uma.

A música foi gerada no Google Lyria 3 Pro (dezembro de 2026) a partir da
direção de cada faixa, em docs/trilha.md. Cada pedido rendeu de duas a cinco
tomadas, e aqui está a escolhida. As tomadas em MP3 não ficam no repositório:
estão na pasta do projeto, em audio/trilha/tomadas/.
"""

from dataclasses import dataclass

# Volume de cada papel, em LUFS. A diferença entre eles é pequena de propósito:
# o jogador não mexe no volume entre uma sala e outra.
CALM = -15.0
PLACE = -14.5
FIGHT = -13.5


@dataclass(frozen=True)
class Take:
    """Uma faixa do jogo.

    period é a distância, em segundos, entre um trecho da música e a repetição
    dele, e seam é o intervalo em que a emenda é procurada. A faixa toca do
    começo até seam + period e volta para seam. Sem period, toca até o fim e
    recomeça do início, ou para, com once. start pula o começo da tomada, quando
    ela demora a engrenar. Todos os tempos são contados do começo da tomada.
    """

    name: str
    file: str
    loudness: float
    period: float = 0.0
    seam: tuple[float, float] = (0.0, 0.0)
    start: float = 0.0
    once: bool = False


TAKES = [
    Take("title", "title_02.mp3", PLACE),
    Take("overworld", "overworld_04.mp3", PLACE, 138.24, (17.0, 30.0)),
    Take("stone", "stone_03.mp3", PLACE, 87.27, (10.0, 45.0)),
    Take("castle", "castle_03.mp3", PLACE, 83.48, (20.0, 60.0)),
    Take("ice", "ice_02.mp3", PLACE, 80.84, (24.0, 90.0)),
    Take("moss", "moss_01.mp3", PLACE, 87.82, (12.0, 80.0)),
    Take("kennel", "kennel_02.mp3", PLACE, 89.79, (12.0, 80.0)),
    # A abertura são 10 s de engrenagens quase mudas: ficam só dois compassos.
    Take("windmill", "windmill_01.mp3", PLACE, 80.05, (12.0, 90.0), 7.5),
    Take("sky", "sky_01.mp3", PLACE, 69.57, (15.0, 62.0)),
    # Arranjo de baixo e bateria sobre três tomadas. O programa fica em audio/trilha/mina-nova/, na pasta do projeto.
    Take("mine", "mine_03.flac", PLACE, 122.88, (7.5, 26.0)),
    Take("keep", "keep_01.mp3", PLACE, 147.43, (12.0, 24.0)),
    Take("boss_early", "boss_04.mp3", FIGHT, 117.24, (12.0, 64.0)),
    Take("boss_late", "boss_03.mp3", FIGHT, 120.26, (7.0, 56.0)),
    Take("boss_final", "final_boss_01.mp3", FIGHT, 76.8, (60.0, 100.0)),
    Take("victory", "victory_01.mp3", PLACE, 60.0, (20.0, 41.0)),
    Take("ending", "ending_01.mp3", PLACE, once=True),
    Take("defeat", "defeat_01.mp3", CALM, 54.86, (6.0, 22.0)),
]
