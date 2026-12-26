shader_type canvas_item;
render_mode blend_mul;
// A sombra que as luzes esticam no chão (world/lighting/cast_shadows.gd). Cada
// desenho é o quadro de alguém, com o pé no zero.
//
// O vértice soma o empurrão de todas as luzes e deita o quadro para o lado
// contrário. Entre duas tochas iguais, os empurrões se anulam e a sombra some.
// Perto de uma só, ela é forte e curta, e longe, comprida e fraca. A do sol tem
// sempre o mesmo lado, o mesmo tamanho e a mesma força.

#include "res://world/lighting/lamps.gdshaderinc"
#include "res://world/lighting/sun.gdshaderinc"
#include "res://ui/bayer.gdshaderinc"

// O que sobra da cor do chão na sombra mais forte. Puxa para o roxo, como a parte
// escura das rampas da paleta, e, na neve, para o azul.
const vec3 SHADE = vec3(0.42, 0.36, 0.50);
const vec3 SNOW_SHADE = vec3(0.49, 0.63, 0.80);
// A distância em que a sombra tem a altura do corpo, e o menor e o maior comprimento
// dela, em alturas.
const float EVEN = 80.0;
const float SHORT = 0.4;
const float LONG = 1.3;
// Quanto o chão, visto de cima e de frente, encolhe a largura de quem se deita de
// lado.
const float DEPTH = 0.62;
// A base de um móvel largo e a de um objeto parado não giram com a luz. Esta é a metade
// da fundura delas, em pixels do mundo.
const float THICK = 8.0;
// Que parte da luz do lugar tem de vir de um lado só para a sombra aparecer, e para
// ela ficar inteira.
const float FAINT = 0.02;
const float FULL = 0.24;
// Altura do corpo em que a sombra cai ao mínimo, e o mínimo.
const float TALL = 70.0;
const float TIP = 0.25;
// A de um corpo grande, escura e comprida como as outras, parecia um buraco no meio da
// sala. Ela tem esta parte da força, no máximo este comprimento, e a ponta se desfaz em
// pontos: na metade mais longe do pé, menos pontos quanto mais longe.
const float HEAVY = 0.6;
const float BRIEF = 0.7;
const float FRAY = 2.0;
// Quanto ela começa por baixo do corpo, em pixels do mundo, para nascer dele.
const float ROOT = 5.0;
// A de um objeto parado é só a da base dele e do corpo baixo, até esta altura: deitado
// inteiro, um baú aberto parecia uma laje solta ao lado dele. A base é uma oval, arrastada
// para longe da luz: a sombra sai do pé na largura toda, afina este tanto e acaba em curva,
// em dois degraus com pontos na passagem. Da mesma largura até o fim, ela era uma caixa atrás
// do fogareiro.
const float LOW = 17.0;
const float NARROW = 0.4;
const vec2 STEPS = vec2(0.68, 0.34);
const float BLEND = 0.3;
// Pixels de arte por pixel do mundo.
const float DENSITY = 1.5;

varying vec2 at;
varying float high;
varying flat float force;
varying flat float level;
// Se a peça é a base de um objeto parado ou um corpo grande.
varying flat float rests;
varying flat float heavy;
// Da base de um objeto parado, com ela valendo um círculo de raio 1 no zero: o ponto e até
// onde a sombra a leva.
varying vec2 spot;
varying flat vec2 drag;

// A força da sombra que as luzes em volta de foot fazem. way é para onde ela vai, e reach,
// o comprimento para cada pixel de altura. row é o lado para onde segue a fila de quem é uma
// peça dela.
float push_from(vec2 foot, vec2 row, out vec2 way, out float reach) {
	float lit = 0.0001;
	float stretch = 0.0;
	vec2 push = vec2(0.0);
	for (int i = 0; i < count; i++) {
		vec2 off = foot - lamps[i].xy;
		float far = max(length(off), 1.0);
		float power = power_at(i, far);
		lit += power;
		push += off / far * power * step(OWN, far);
		stretch += power * clamp(far / EVEN, SHORT, LONG);
	}
	float share = length(push) / (ambient + lit);
	way = share > 0.001 ? normalize(push) : vec2(0.0, 1.0);
	if (row != vec2(0.0)) {
		// A sombra que se deitaria ao longo da fila para na estaca vizinha. Só a parte que
		// sai da fila chega ao chão, e assim uma nunca cai em cima da outra.
		way = (way + 0.001) * row.yx;
		stretch *= length(way);
		way = normalize(way);
	}
	reach = stretch / lit;
	return smoothstep(FAINT, FULL, share);
}

void vertex() {
	vec2 foot = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy;
	level = level_under(foot);
	high = -VERTEX.y;
	rests = step(COLOR.a, 0.65);
	heavy = step(COLOR.a, 0.9) - rests;
	if (sun == vec2(0.0)) {
		// A cor preta é a de um móvel largo.
		bool broad = COLOR.r < 0.5;
		vec2 way;
		float reach;
		force = push_from(foot, broad ? vec2(0.0) : 1.0 - COLOR.gb, way, reach);
		if (rests > 0.5) {
			// O retângulo que cobre a base e a sombra dela.
			vec2 base = vec2(abs(VERTEX.x), min(abs(VERTEX.x), THICK));
			vec2 corner = vec2(sign(VERTEX.x), high > 0.5 ? -1.0 : 1.0);
			drag = way * vec2(1.0, DEPTH) * reach * LOW / base;
			spot = corner * (1.0 + max(corner * drag, vec2(0.0)));
			VERTEX = spot * base - vec2(0.0, base.y);
		} else {
			vec2 base = VERTEX.x * vec2(way.y, -way.x * DEPTH);
			if (broad) {
				base = vec2(VERTEX.x, sign(VERTEX.x) * way.x * THICK);
			}
			VERTEX = base + way * high * (heavy > 0.5 ? min(reach, BRIEF) : reach);
			VERTEX.y -= heavy * ROOT;
		}
	} else {
		force = 1.0;
		VERTEX = vec2(VERTEX.x, 0.0) + sun * high;
	}
	at = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

// Quanto falta para a ponta da sombra de uma base: 1 ao pé dela, 0 na ponta e menos que isso
// fora. É a parte do caminho em que a beira da frente da base, arrastada, passa pelo ponto.
float left_of_base() {
	float whole = dot(drag, drag);
	float along = dot(spot, drag) / whole;
	vec2 off = (spot - along * drag) * (1.0 + NARROW * clamp(along, 0.0, 1.0));
	float inside = 1.0 - dot(off, off);
	if (inside < 0.0 || (along < 0.0 && dot(spot, spot) > 1.0)) {
		return -1.0;
	}
	return 1.0 - max(along - sqrt(inside / whole), 0.0);
}

void fragment() {
	bool sunny = sun != vec2(0.0);
	if (sunny && is_behind_wall(at, 0.0, 0.0)) {
		discard;
	}
	vec3 here = texture(ground, at / area).rgb;
	// A do chão alto não cai no de baixo, nem em parede ou buraco.
	float falls = level > 0.0 && abs(here.r - level) < 0.01 ? force : 0.0;
	float dots = bayer4(mod(at * DENSITY, 4.0));
	if (!sunny && rests > 0.5) {
		float left = left_of_base() + (dots - 0.47) * BLEND;
		falls *= here.g * (left > 0.5 ? STEPS.x : left > 0.0 ? STEPS.y : 0.0);
	} else {
		// Quanto do quadro de alguém cai neste ponto, com a beira mais macia quanto mais longe do
		// pé. A do sol é nítida como a pintada no chão.
		vec2 blur = TEXTURE_PIXEL_SIZE * (sunny ? 0.5 : 0.4 + max(high, 0.0) * 0.04);
		// Num quadro espelhado, o tamanho vem negativo.
		vec2 low = REGION_RECT.xy;
		vec2 top = low + abs(REGION_RECT.zw);
		float shape = 0.0;
		for (int y = -1; y <= 1; y++) {
			for (int x = -1; x <= 1; x++) {
				vec2 from = UV + vec2(float(x), float(y)) * blur;
				if (all(greaterThan(from, low)) && all(lessThan(from, top))) {
					shape += texture(TEXTURE, from).a / 9.0;
				}
			}
		}
		falls *= shape;
		if (sunny) {
			falls *= 1.0 - texture(shade, at / area).a;
		} else if (heavy > 0.5) {
			falls *= here.g * HEAVY * step(dots + 0.03, (UV.y - low.y) / (top.y - low.y) * FRAY);
		} else {
			falls *= here.g * clamp(1.0 - high / TALL, TIP, 1.0);
		}
	}
	vec3 dark = sunny ? sunless : mix(SHADE, SNOW_SHADE, here.b);
	COLOR = vec4(mix(vec3(1.0), dark, falls), 1.0);
}
