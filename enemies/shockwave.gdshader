shader_type canvas_item;
// Onda de choque (enemies/shockwave.gd): o próprio piso levanta numa crista que
// corre para fora. Cada pixel procura, do mais perto do jogador para o mais
// longe, o ponto do piso que a crista ergueu até ele, e mostra esse ponto com a
// luz da inclinação. Por cima vem a poeira que a crista solta. Tudo é medido em
// pixels de arte.

#include "res://util/noise.gdshaderinc"

uniform sampler2D screen : hint_screen_texture, filter_nearest;
// Casas por onde a onda passa: claro no chão, escuro na parede e no buraco.
uniform sampler2D ground : filter_nearest, repeat_disable;
// Tons do tema, do escuro ao claro: os do piso na linha de cima.
uniform sampler2D tones : filter_nearest, repeat_disable;
// Canto dessas casas e o centro da onda, em pixels do mundo.
uniform vec2 corner = vec2(0.0);
uniform vec2 center = vec2(0.0);
// Raio da frente e altura da crista, em pixels de arte.
uniform float radius = 0.0;
uniform float crest = 10.0;

const float DENSITY = 1.5;
const float TILE = 48.0;
// A frente sobe em FRONT pixels, e as costas descem em BACK.
const float FRONT = 5.0;
const float BACK = 26.0;
// De onde vem a luz, como no resto da arte: do alto, da esquerda e da frente.
const vec3 SUN = vec3(-0.46, 0.14, 0.88);

// Lado da casa de cada tufo de poeira e quanto a frente anda enquanto ele dura.
const float GRAIN = 12.0;
const float LINGER = 38.0;
const float TONES = 7.0;
// Os dois tons do piso de que a poeira é feita: o corpo e o alto, que pega a luz.
const float BODY = 4.0;
const float LIT = 5.0;

varying vec2 world;

float rough(vec2 at) {
	return noise((at + center) / 15.0);
}

// O mais alto que a crista chega num ponto do piso, quando passa por ele.
float peak(vec2 at) {
	return crest * (0.65 + 0.7 * rough(at));
}

// Altura do piso num ponto, a partir do centro da onda.
float height(vec2 at) {
	float behind = radius + (rough(at) - 0.5) * 5.0 - length(at);
	if (behind < 0.0 || behind > FRONT + BACK) {
		return 0.0;
	}
	float rise = behind < FRONT ? behind / FRONT : 1.0 - (behind - FRONT) / BACK;
	return peak(at) * rise * rise * (3.0 - 2.0 * rise);
}

bool is_ground(vec2 at) {
	vec2 cell = floor((at + floor(center * DENSITY) - corner * DENSITY) / TILE);
	return texelFetch(ground, ivec2(cell), 0).r > 0.5;
}

// Tom da poeira num ponto da tela, ou -1 sem poeira. Cada torrão fica preso ao chão, de
// base assentada e beira torta: incha quando a crista passa por ele e se abre por baixo, até
// sobrar o fio de cima, como a fumaça das bombas. Os vizinhos se fundem num tufo só.
float dust_tone(vec2 at) {
	float body = 0.0;
	vec2 lean = vec2(0.0);
	float bump = noise((at + center) / 3.5) - 0.5;
	vec2 base = floor((at + center) / GRAIN);
	for (int y = -1; y < 3; y++) {
		for (int x = -1; x < 2; x++) {
			vec2 cell = base + vec2(float(x), float(y));
			vec2 luck = vec2(hash(cell + 3.0), hash(cell + 17.0));
			vec2 spot = (cell + luck) * GRAIN - center;
			float age = (radius - FRONT - length(spot)) / LINGER;
			if (luck.y < 0.2 || age <= 0.0 || age >= 0.95) {
				continue;
			}
			float size = (6.0 + 6.5 * luck.x) * min(0.4 + age * 5.0, 1.0);
			float gone = smoothstep(0.25, 0.95, age);
			vec2 off = at - spot + vec2(0.0, size * 0.6 + 5.0 * age);
			// Embaixo ele é chato, porque o chão o segura.
			off.y *= off.y > 0.0 ? 1.5 : 0.95;
			off /= size;
			float hollow = length(off - vec2(0.1, 1.6 - 1.42 * gone)) - 0.5 - 0.7 * gone;
			float left = 1.0 - dot(off, off) + bump * 0.9;
			if (left > 0.0 && hollow > bump * 0.5 && is_ground(spot)) {
				body += left * left;
				lean += left * left * off;
			}
		}
	}
	if (body < 0.14) {
		return -1.0;
	}
	return dot(lean / body, vec2(-0.55, -0.80)) + bump * 0.25 > 0.22 ? LIT : BODY;
}

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy * DENSITY;
}

void fragment() {
	vec2 at = floor(world) + 0.5 - floor(center * DENSITY);
	float reach = length(at);
	float top = crest * 1.35;
	COLOR = vec4(0.0);
	if (reach < radius + top + 4.0 && reach > radius - FRONT - LINGER - top) {
		float lift = 0.0;
		for (float up = floor(top); up > 0.0; up -= 1.0) {
			if (height(at + vec2(0.0, up)) >= up) {
				lift = up;
				break;
			}
		}
		vec2 spot = at + vec2(0.0, lift);
		float here = height(spot);
		if (here > 0.0 && is_ground(spot)) {
			vec2 slope = vec2(
				height(spot - vec2(1.0, 0.0)) - height(spot + vec2(1.0, 0.0)),
				height(spot - vec2(0.0, 1.0)) - height(spot + vec2(0.0, 1.0))
			);
			float light = dot(normalize(vec3(slope, 1.4)), SUN) / SUN.z;
			float tone = 0.45 + 0.55 * max(light, 0.0);
			// A quina da crista pega a luz.
			tone += 0.55 * smoothstep(0.86, 0.97, here / peak(spot));
			tone = floor(tone * 6.0 + 0.5) / 6.0;
			vec3 floor_color = texture(screen, SCREEN_UV + vec2(0.0, lift) * SCREEN_PIXEL_SIZE).rgb;
			COLOR = vec4(floor_color * tone, 1.0);
		}
		float dust = dust_tone(at);
		if (dust >= 0.0) {
			COLOR = vec4(texture(tones, vec2((dust + 0.5) / TONES, 0.25)).rgb, 1.0);
		}
	}
}
