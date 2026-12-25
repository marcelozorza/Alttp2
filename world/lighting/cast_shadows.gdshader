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

// O que sobra da cor do chão na sombra mais forte. Puxa para o roxo, como a parte
// escura das rampas da paleta.
const vec3 SHADE = vec3(0.42, 0.36, 0.50);
// A distância em que a sombra tem a altura do corpo, e o menor e o maior comprimento
// dela, em alturas.
const float EVEN = 80.0;
const float SHORT = 0.4;
const float LONG = 1.3;
// Quanto o chão, visto de cima e de frente, encolhe a largura de quem se deita de
// lado.
const float DEPTH = 0.62;
// A base de um móvel largo não gira com a luz, e só a altura dele se deita. Esta é a
// metade da fundura dele, em pixels do mundo.
const float THICK = 8.0;
// Que parte da luz do lugar tem de vir de um lado só para a sombra aparecer, e para
// ela ficar inteira.
const float FAINT = 0.02;
const float FULL = 0.24;
// Altura do corpo em que a sombra cai ao mínimo, e o mínimo.
const float TALL = 70.0;
const float TIP = 0.25;
// A de um objeto parado é só a da base e do corpo baixo, até esta altura: deitado inteiro, um
// baú aberto parecia uma laje solta ao lado dele. Ela sai da base na largura toda e se fecha
// em curva, em dois degraus: até onde vai o miolo, e a força dele e a da beira.
const float LOW = 20.0;
const float CORE = 0.72;
const vec2 STEPS = vec2(0.68, 0.34);

varying vec2 at;
varying float high;
varying flat float force;
varying flat float level;
// De um objeto parado, o lugar na base, de -1 a 1.
varying float across;
varying flat float rests;

// Deita o ponto para longe das luzes em volta de foot, e devolve a força da sombra.
// broad é verdadeiro no desenho de um móvel largo, e row é o lado para onde segue a fila
// de quem é uma peça dela.
float lay_from_lamps(vec2 foot, bool broad, vec2 row, inout vec2 point) {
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
	vec2 way = share > 0.001 ? normalize(push) : vec2(0.0, 1.0);
	if (row != vec2(0.0)) {
		// A sombra que se deitaria ao longo da fila para na estaca vizinha. Só a parte que
		// sai da fila chega ao chão, e assim uma nunca cai em cima da outra.
		way = (way + 0.001) * row.yx;
		stretch *= length(way);
		way = normalize(way);
	}
	vec2 base = point.x * vec2(way.y, -way.x * DEPTH);
	if (broad) {
		base = vec2(point.x, sign(point.x) * way.x * THICK);
	}
	point = base - way * point.y * stretch / lit;
	return smoothstep(FAINT, FULL, share);
}

void vertex() {
	vec2 foot = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy;
	level = level_under(foot);
	high = -VERTEX.y;
	across = sign(VERTEX.x);
	rests = step(COLOR.a, 0.75);
	if (sun == vec2(0.0)) {
		bool broad = COLOR.r < 0.5;
		force = lay_from_lamps(foot, broad, broad ? vec2(0.0) : 1.0 - COLOR.gb, VERTEX);
	} else {
		force = 1.0;
		VERTEX = vec2(VERTEX.x, 0.0) + sun * high;
	}
	at = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	bool sunny = sun != vec2(0.0);
	if (sunny && is_behind_wall(at, 0.0, 0.0)) {
		discard;
	}
	// Quanto mais longe do pé, mais macia. A do sol é nítida como a pintada no chão.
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
	vec2 here = texture(ground, at / area).rg;
	// A do chão alto não cai no de baixo, nem em parede ou buraco.
	float falls = level > 0.0 && abs(here.r - level) < 0.01 ? force : 0.0;
	if (sunny) {
		falls *= 1.0 - texture(shade, at / area).a;
	} else {
		falls *= here.g;
		if (rests > 0.5) {
			float away = length(vec2(across, max(high, 0.0) / LOW));
			shape = step(0.5, shape) * (away < CORE ? STEPS.x : away < 1.0 ? STEPS.y : 0.0);
		} else {
			falls *= clamp(1.0 - high / TALL, TIP, 1.0);
		}
	}
	COLOR = vec4(mix(vec3(1.0), sunny ? sunless : SHADE, shape * falls), 1.0);
}
