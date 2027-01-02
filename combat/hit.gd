class_name Hit
## Tipos de golpe. Cada alvo decide como reage a cada tipo, e é isso que faz
## cada ferramenta servir para umas coisas e não para outras.
##
## A chama forte é um fogo mais quente: tudo o que o fogo comum afeta, ela
## afeta também, e ainda derrete o gelo grosso, que o fogo comum só faz tremer.
## A explosão forte, da bomba forte, segue a mesma regra: faz tudo o que a
## explosão comum faz e ainda abre a parede rachada com tábua.
##
## O fogo e a explosão de terceiro grau, do Fogo x3 e da Bomba x3 (2026-12-27), fazem tudo o
## que os de antes fazem. Só o fogo feroz derrete o gelo eterno, e só a explosão pesada, do
## foguete da Bomba x3, abre a muralha de ferro e parte a armadura do Rei de Ferro.

enum Kind { SWORD, FIRE, STRONG_FIRE, BLAST, SHOCKWAVE, STRONG_BLAST, HEAVY_BLAST, FIERCE_FIRE }

## Clarões sobre o desenho do personagem (world/lighting/body.gdshader), iguais para
## todos. A transparência é a força: 0 deixa o desenho como é, 1 troca todas
## as cores dele pelos tons do clarão.
const NO_FLASH := Color(1.0, 1.0, 1.0, 0.0)
## Somado à força, põe a cor na borda do desenho e só um pouco no miolo.
const EDGE := 1.0
## Amarelo piscando na preparação de um ataque, na borda, para a pose aparecer.
const WINDUP_FLASH := Color(1.0, 0.86, 0.25, EDGE + 0.95)
## Golpe recebido: vermelho (pedido de Marcelo em 2026-11-11).
const HURT_FLASH := Color(0.95, 0.16, 0.2, 0.8)
## Cinza quando o golpe não afeta o alvo.
const IMMUNE_FLASH := Color(0.6, 0.62, 0.7, 0.8)
## Azulado enquanto o frisbee segura o alvo parado.
const STUN_FLASH := Color(0.42, 0.62, 1.0, 0.6)
## Mais escuro, cansado depois de atacar: a hora de bater. A borda do alto segue clara.
const TIRED_FLASH := Color(0.1, 0.2, 0.49, EDGE + 0.28)
## Ticks do clarão de um golpe.
const FLASH_TICKS := 6


## O cansaço que ainda está chegando, de 0 a 1.
static func tiredness(share: float) -> Color:
	return Color(TIRED_FLASH, lerpf(EDGE, TIRED_FLASH.a, share)) if share > 0.0 else NO_FLASH


## Diz se o golpe é fogo, de qualquer grau.
static func is_fire(kind: Kind) -> bool:
	return kind == Kind.FIRE or is_strong_fire(kind)


## Diz se o golpe é fogo forte ou feroz: derrete o gelo grosso.
static func is_strong_fire(kind: Kind) -> bool:
	return kind == Kind.STRONG_FIRE or kind == Kind.FIERCE_FIRE


## Diz se o golpe é explosão, comum, forte ou pesada.
static func is_blast(kind: Kind) -> bool:
	return kind == Kind.BLAST or is_strong_blast(kind)


## Diz se o golpe é explosão forte ou pesada: abre a parede com tábua.
static func is_strong_blast(kind: Kind) -> bool:
	return kind == Kind.STRONG_BLAST or kind == Kind.HEAVY_BLAST


## Multiplicador de dano de um alvo para o tipo de golpe, a partir dos
## multiplicadores dele. A onda de choque nunca fere inimigos, a explosão forte causa o
## dobro da comum e a pesada, o quádruplo, e o fogo feroz soma o comum e o forte.
static func factor(kind: Kind, sword: int, fire: int, strong_fire: int, blast: int) -> int:
	var damage := {
		Kind.FIRE: fire,
		Kind.STRONG_FIRE: strong_fire,
		Kind.FIERCE_FIRE: fire + strong_fire,
		Kind.BLAST: blast,
		Kind.STRONG_BLAST: blast * 2,
		Kind.HEAVY_BLAST: blast * 4,
		Kind.SHOCKWAVE: 0,
	}
	return damage.get(kind, sword)
