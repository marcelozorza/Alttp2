// O fogo que arde no chão, num corpo só: o da parede de fogo (obstacles/fire_wall.gdshader) e
// o do anel do espantalho (enemies/fire_ring.gdshader). O leito é a faixa do chão que arde, e
// dele saem as línguas, de trás para a frente. A base de cada uma se funde com o que já queima
// ali, e a ponta cobre o que fica atrás dela. Cada pixel tem um calor, e o calor escolhe o tom
// da rampa. Quem usa diz onde é o leito e de onde sai cada língua. Tudo em pixels de arte.

#include "res://util/noise.gdshaderinc"

// Os tons do fogo, do escuro ao claro, em blocos iguais.
uniform sampler2D ramp : filter_nearest, repeat_disable;
// Segundos de jogo, para o fogo parar com ele.
instance uniform float seconds = 0.0;
// O vento que dobra as línguas. Com 1, a ponta deita tanto quanto a língua sobe.
instance uniform vec2 wind = vec2(0.0);
// O que muda o desenho de um fogo para o outro.
instance uniform float seed = 0.0;
// O tom mais escuro do piso, para o chão queimado, e quanto dele ainda se vê.
instance uniform vec4 soot : source_color = vec4(0.0);
// Segundos desde que o fogo apagou, para as brasas.
instance uniform float spent = 0.0;

const float DENSITY = 1.5;
const float TONES = 6.0;
// O calor em que cada tom começa, do vermelho ao creme. Abaixo do primeiro não há fogo.
const float CUTS[5] = {0.0, 0.2, 0.4, 0.64, 0.92};
// Faixa de calor em que dois corpos vizinhos se fundem.
const float MELT = 0.45;
// Até que altura a língua ainda é do corpo do fogo, e de onde em diante ela é só dela.
const vec2 OWN = vec2(0.28, 0.62);
// Lado da casa em que cabe uma brasa, e o dela.
const float EMBER_LOT = 6.0;
const float EMBER = 2.0;

varying vec2 world;

void vertex() {
	world = VERTEX * DENSITY;
}

// Os quatro números que fazem uma língua diferente das outras.
vec4 luck_of(vec2 place) {
	vec2 at = place * vec2(1.0, 3.0) + seed;
	return vec4(
		hash(at + vec2(7.0, 11.0)),
		hash(at + vec2(14.0, 22.0)),
		hash(at + vec2(21.0, 33.0)),
		hash(at + vec2(28.0, 44.0))
	);
}

// O ponto do balanço em que a língua está, em radianos. Cada uma tem o seu passo.
float turn_of(vec4 luck) {
	return (seconds * (1.05 + 0.5 * luck.x) + luck.y) * TAU;
}

// Quanto da altura dela uma língua tem agora: ela sobe e desce sem parar, e o vento que vem
// para perto de quem olha a encurta.
float height_now(vec4 luck, vec2 blown) {
	float beat = 0.86 + 0.14 * sin(turn_of(luck) + luck.z * 9.0);
	return beat * (1.0 - blown.y * (blown.y < 0.0 ? 0.2 : 0.5));
}

// Calor de uma língua num ponto, com a altura dele nela em up.
float tongue_heat(vec2 at, vec2 foot, vec2 size, float lean, vec4 luck, out float up) {
	float high = (foot.y - at.y) / size.y;
	up = clamp(high, 0.0, 1.0);
	if (high > 1.0 || at.y > foot.y + 5.0) {
		return -1.0;
	}
	float turn = turn_of(luck);
	float sway = sin(turn - up * 4.2 + luck.z * 6.0) * 0.45;
	sway += sin(turn * 2.0 - up * 7.0 + luck.x * 9.0) * 0.22;
	float middle = foot.x + sway * up * size.x + lean * pow(up, 1.5) * size.y;
	float wide;
	if (at.y > foot.y) {
		float below = (at.y - foot.y) / 5.0;
		wide = 0.92 * sqrt(1.0 - below * below);
	} else {
		float belly = (up - 0.22) / 0.8;
		wide = sqrt(max(1.0 - belly * belly, 0.0)) * pow(1.18 - up, 0.75);
		wide *= 1.0 + (0.08 + 0.8 * up * up * up) * sin(turn * 2.0 - up * 8.0 + luck.y * 9.0);
	}
	wide *= size.x;
	if (wide < 0.7) {
		return -1.0;
	}
	float off = (at.x - middle) / wide;
	return max((1.0 - off * off) * (0.88 - 0.56 * up), -1.0);
}

// O calor de um ponto com mais uma língua. As de trás entram primeiro. hot é o quanto ela
// queima: com menos de 1, ela não tem o miolo claro.
float with_tongue(float heat, vec2 at, vec2 foot, vec2 size, float lean, vec4 luck, float hot) {
	float up;
	float own = tongue_heat(at, foot, size, lean, luck, up);
	own *= own > 0.0 ? hot : 1.0;
	float both = max(MELT - abs(heat - own), 0.0);
	float melted = max(heat, own);
	if (melted > -0.5) {
		melted += both * both / (4.0 * MELT);
	}
	return own > 0.0 ? mix(melted, own, smoothstep(OWN.x, OWN.y, up)) : melted;
}

float tone_of(float heat) {
	float tone = 0.0;
	for (int i = 0; i < 5; i++) {
		tone += heat > CUTS[i] ? 1.0 : 0.0;
	}
	return tone;
}

// Uma fagulha: três números que mudam a cada volta, e a idade, de 0 a 1.
vec4 spark_of(float number) {
	float turn = seconds * 0.7 + hash(vec2(number + 5.0, seed));
	vec2 lot = vec2(number, floor(turn));
	return vec4(hash(lot + 3.0), hash(lot + 17.0), hash(lot + 31.0), fract(turn));
}

// Tom de uma fagulha no ponto, ou zero. Ela sobe do leito, encolhe e recomeça noutro lugar.
float spark_tone(vec2 at, vec2 foot, vec4 spark) {
	float age = spark.w;
	vec2 spot = foot - vec2(0.0, 16.0 + (46.0 + 34.0 * spark.z) * age);
	spot += vec2(sin(age * 7.0 + spark.z * 9.0) * 5.0, 0.0) + wind * age * 60.0;
	vec2 off = abs(at - floor(spot));
	return max(off.x, off.y) < (age < 0.55 ? 1.5 : 1.0) ? 5.0 - floor(age * 4.0) : 0.0;
}

// Tom de uma brasa no ponto, ou zero. As do meio, onde burn é maior, esfriam por último.
float ember_tone(vec2 at, float burn) {
	vec2 lot = floor(at / EMBER_LOT);
	vec2 corner = floor(vec2(hash(lot + seed), hash(lot + 9.0 + seed)) * (EMBER_LOT - EMBER + 1.0));
	vec2 off = at - lot * EMBER_LOT - corner;
	if (off.x < 0.0 || off.y < 0.0 || off.x > EMBER || off.y > EMBER) {
		return 0.0;
	}
	float luck = hash(lot + 21.0 + seed);
	return luck > 0.34 ? 0.0 : max(floor(2.0 + 4.0 * burn - spent * (1.4 + 7.0 * luck)), 0.0);
}

vec4 fire_color(float tone) {
	return texture(ramp, vec2((tone + 0.5) / TONES, 0.5));
}
