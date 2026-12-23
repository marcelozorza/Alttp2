class_name Hit
## Tipos de golpe. Cada alvo decide como reage a cada tipo, e é isso que faz
## cada ferramenta servir para umas coisas e não para outras.
##
## A chama forte é um fogo mais quente: tudo o que o fogo comum afeta, ela
## afeta também, e ainda derrete o gelo grosso, que o fogo comum só faz tremer.
## A explosão forte, da bomba forte, segue a mesma regra: faz tudo o que a
## explosão comum faz e ainda abre a parede rachada com tábua.
##
## A explosão pesada, da bazuca da coleira de fusão (items/fusion.gd,
## 2026-12-04), faz tudo o que a explosão forte faz, causa 4 vezes o dano da
## bomba e é a única que abre a muralha de ferro.

enum Kind { SWORD, FIRE, STRONG_FIRE, BLAST, SHOCKWAVE, STRONG_BLAST, HEAVY_BLAST }

## Clarões sobre o desenho do personagem (world/lighting/body.gdshader), iguais para
## todos. A transparência é a força: 0 deixa o desenho como é, 1 troca todas
## as cores dele pelos tons do clarão.
const NO_FLASH := Color(1.0, 1.0, 1.0, 0.0)
## Amarelo piscando na preparação de um ataque.
const WINDUP_FLASH := Color(1.0, 0.86, 0.25, 0.8)
## Golpe recebido: vermelho (pedido de Marcelo em 2026-11-11).
const HURT_FLASH := Color(0.95, 0.16, 0.2, 0.8)
## Cinza quando o golpe não afeta o alvo.
const IMMUNE_FLASH := Color(0.6, 0.62, 0.7, 0.8)
## Azulado enquanto o osso bumerangue segura o alvo parado.
const STUN_FLASH := Color(0.42, 0.62, 1.0, 0.6)
## Mais escuro, cansado depois de atacar: a hora de bater.
const TIRED_FLASH := Color(0.1, 0.2, 0.49, 0.36)
## Ticks do clarão de um golpe.
const FLASH_TICKS := 6


## Diz se o golpe é fogo, comum ou forte.
static func is_fire(kind: Kind) -> bool:
	return kind == Kind.FIRE or kind == Kind.STRONG_FIRE


## Diz se o golpe é explosão, comum, forte ou pesada.
static func is_blast(kind: Kind) -> bool:
	return kind == Kind.BLAST or is_strong_blast(kind)


## Diz se o golpe é explosão forte ou pesada: abre a parede com tábua.
static func is_strong_blast(kind: Kind) -> bool:
	return kind == Kind.STRONG_BLAST or kind == Kind.HEAVY_BLAST


## Multiplicador de dano de um alvo para o tipo de golpe, a partir dos
## multiplicadores dele. A onda de choque nunca fere inimigos, a explosão
## forte causa o dobro da comum e a pesada, da bazuca, o quádruplo.
static func factor(kind: Kind, sword: int, fire: int, strong_fire: int, blast: int) -> int:
	var damage := {
		Kind.FIRE: fire,
		Kind.STRONG_FIRE: strong_fire,
		Kind.BLAST: blast,
		Kind.STRONG_BLAST: blast * 2,
		Kind.HEAVY_BLAST: blast * 4,
		Kind.SHOCKWAVE: 0,
	}
	return damage.get(kind, sword)


## Personagem dentro da área de ataque de um corpo, ou null: a base do corpo
## com uma margem de 4 px em volta. Serve para o bote dos inimigos e a
## investida dos chefes. Com dodged_in_air, o personagem no ar não conta: o
## bote de um inimigo comum passa por baixo dele. A investida de um chefe
## acerta de qualquer jeito.
static func player_in_reach(
	body: PhysicsBody2D, base: CollisionShape2D, reach: RectangleShape2D, dodged_in_air := true
) -> Player:
	var base_shape := base.shape as RectangleShape2D
	reach.size = base_shape.size + Vector2(8.0, 8.0)
	var query := PhysicsShapeQueryParameters2D.new()
	query.shape = reach
	query.transform = Transform2D(0.0, base.global_position)
	var excluded: Array[RID] = [body.get_rid()]
	query.exclude = excluded
	for result: Dictionary in body.get_world_2d().direct_space_state.intersect_shape(query):
		var target := result["collider"] as Player
		if target and not (dodged_in_air and target.is_airborne()):
			return target
	return null
