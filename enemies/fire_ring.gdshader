shader_type canvas_item;
// Anel de fogo do espantalho (enemies/fire_ring.gd), com o corpo de util/fire.gdshaderinc. O
// leito dá a volta nele, sem emenda, e dele saem línguas de alturas diferentes. O sopro abre
// o anel pelo lado de onde vem: ali as línguas deitam e baixam primeiro, e a abertura corre a
// volta pelos dois lados até o leito todo ser brasa. Aceso de novo, o fogo corre do mesmo
// jeito e fecha do outro lado. Tudo é medido a partir do meio do anel.

#include "res://util/fire.gdshaderinc"

// A metade desenhada: 1 é a da frente, e -1, a de trás. Com 0, é o anel inteiro, já em brasa.
instance uniform float side = 0.0;
// Os raios do anel.
instance uniform vec2 radius = vec2(78.0, 39.0);
// Por que lado o fogo pega, quanto da volta ele já correu e o pulo que ele dá ao fechar.
instance uniform vec2 kindled = vec2(0.0, -1.0);
instance uniform float caught = 1.0;
instance uniform float surge = 0.0;
// Para onde vai o sopro da ventarola, e quanto da volta ele já abriu.
instance uniform vec2 blown = vec2(0.0);
instance uniform float opened = 0.0;

// Línguas e fagulhas de cada metade, e a meia largura e a altura da maior língua.
const int TONGUES = 13;
const int SPARKS = 3;
const vec2 TONGUE = vec2(9.5, 47.0);
// O pedaço da volta em que o fogo passa de inteiro a brasa.
const float EDGE = 0.4;
// A altura do fogo onde ele ainda não correu, assim que o anel volta a pegar.
const float LOW = 0.36;
// Quantas vezes por segundo cada língua vai da menor altura à maior e volta.
const float SWELL = 0.3;
// Quanto a mais o sopro deita a língua que ele está apagando.
const float FLATTENED = 1.2;

// Quanto uma frente que corre a volta pelos dois lados, a partir de um deles, já passou de um
// ponto dela.
float passed(vec2 way, vec2 from, float share) {
	float away = acos(clamp(dot(way, from), -1.0, 1.0)) / PI;
	return clamp((share * (1.0 + EDGE) - away) / EDGE, 0.0, 1.0);
}

// Quanto o sopro já apagou num ponto da volta, e quanto do fogo ainda queima ali.
float gone_at(vec2 way) {
	return opened > 0.0 ? passed(way, -blown, opened) : 0.0;
}

float left_at(vec2 way) {
	float low = LOW * smoothstep(0.0, 0.15, caught);
	return max(passed(way, kindled, caught), low) * (1.0 - gone_at(way));
}

// Calor do leito, com o quanto o ponto está dentro dele em inside. Onde o fogo se foi ficam as
// brasas, umas mais acesas que as outras.
float bed_heat(vec2 at, out float inside) {
	vec2 spot = (at + vec2(0.0, 2.0)) / radius;
	float far = length(spot);
	vec2 way = spot / far;
	float slow = noise(way * 6.0 + vec2(seed, seconds * 2.2)) * 2.0 - 1.0;
	float fast = noise(way * 11.0 + vec2(seed + 40.0, seconds * 4.0)) * 2.0 - 1.0;
	float coal = noise(at / 3.2 + seed);
	float left = left_at(way);
	float thick = mix(4.0 + 2.0 * coal, 5.0 + fast, left) * mix(1.0, 1.3, abs(way.x));
	float across = ((far - 1.0) * far / length(spot / radius) + 1.2 * slow * left) / thick;
	float glow = 1.0 + 0.4 * sin(seconds * 2.4 + 9.0 * noise(at / 14.0 + seed + 60.0));
	float ember = max((coal - 0.38) * 1.7 * glow - 0.6 * spent, min(0.1 + 0.45 * coal - 0.35 * spent, 0.12));
	float hot = mix(ember, 0.82 + 0.14 * slow, left);
	inside = max(1.0 - across * across, 0.0);
	return inside * hot;
}

// Tom da fagulha que passa pelo ponto, ou zero.
float any_spark(vec2 at) {
	for (int i = 0; i < SPARKS; i++) {
		vec4 spark = spark_of(float(i) + 9.0 * side);
		float turn = side * PI * spark.x;
		vec2 way = vec2(cos(turn), sin(turn));
		float tone = spark_tone(at, way * radius, spark);
		if (tone > 0.0 && spark.z < left_at(way)) {
			return tone;
		}
	}
	return 0.0;
}

void fragment() {
	vec2 at = floor(world) + 0.5;
	// Cada metade tem o leito dela, com uma folga para a emenda não aparecer.
	float inside;
	float heat = bed_heat(at, inside);
	heat = side * at.y > -8.0 ? heat : 0.0;
	for (int k = 0; k < TONGUES && side != 0.0; k++) {
		// Da mais longe para a mais perto: atrás, do meio para as pontas, e na frente, delas
		// para o meio.
		int place = side > 0.0 ? TONGUES - 1 - k : k;
		float number = float((place + 1) / 2) * (place % 2 == 0 ? 1.0 : -1.0);
		vec4 luck = luck_of(vec2(number, side));
		float turn = (number + (luck.x - 0.5) * 0.6) * PI / float(TONGUES);
		// Nas pontas a volta é vista de quina, e elas se afastam mais.
		turn = side * PI / 2.0 + turn - 0.15 * sin(2.0 * turn);
		vec2 way = vec2(cos(turn), sin(turn));
		vec2 foot = way * radius;
		float left = left_at(way);
		if (left <= 0.0 || at.y > foot.y + 5.0 || at.y < foot.y - 1.8 * TONGUE.y) {
			continue;
		}
		vec2 push = wind + blown * gone_at(way) * FLATTENED;
		// Pela razão áurea, vizinhas não têm a mesma altura, e a de cada uma muda devagar.
		float swell = abs(2.0 * fract(number * 0.618 + 0.3 * luck.z + seconds * SWELL) - 1.0);
		float tall = TONGUE.y * (0.45 + 0.55 * swell);
		tall *= left * height_now(luck, push) * (1.0 + 0.35 * surge) * mix(1.0, 0.7, max(-way.y, 0.0));
		float wide = TONGUE.x * (0.8 + 0.35 * luck.w) * min(0.6 + left, 1.0);
		// A baixa é toda cor de laranja: com o miolo claro, elas viravam um fio de contas.
		float hot = mix(0.45, 1.0, left);
		heat = with_tongue(heat, at, foot, vec2(wide, tall), push.x + 0.12 * way.x, luck, hot);
	}
	// A de trás é um tom mais escura.
	float tone = tone_of(heat * mix(1.0, 0.72, clamp(-at.y / radius.y, 0.0, 1.0)));
	if (tone == 0.0 && side != 0.0) {
		tone = any_spark(at);
	}
	COLOR = tone > 0.0 ? fire_color(tone) : vec4(soot.rgb, soot.a * step(0.1, inside));
}
