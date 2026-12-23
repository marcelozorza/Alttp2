shader_type canvas_item;
render_mode blend_mul;
// A sombra que as luzes esticam no chão (world/lighting/cast_shadows.gd). Cada
// desenho é o quadro de alguém, com o pé no zero.
//
// O vértice soma o empurrão de todas as luzes e deita o quadro para o lado
// contrário. Entre duas tochas iguais, os empurrões se anulam e a sombra some.
// Perto de uma só, ela é forte e curta, e longe, comprida e fraca.

const int MOST = 40;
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
// A sombra vai além do clarão que se vê, e perde força como ele.
const float BEYOND = 1.5;
const float FALLOFF = 1.6;
// Quem está em cima da própria luz não faz sombra.
const float OWN = 6.0;
// Que parte da luz do lugar tem de vir de um lado só para a sombra aparecer, e para
// ela ficar inteira.
const float FAINT = 0.02;
const float FULL = 0.24;
// Altura do corpo em que a sombra cai ao mínimo, e o mínimo.
const float TALL = 70.0;
const float TIP = 0.25;

// Uma casa por ponto: a altura do chão no vermelho, zero onde não há chão, e no
// verde, quanto da sombra aparece.
uniform sampler2D ground : filter_nearest, repeat_disable;
uniform vec2 area = vec2(1.0);
// O ponto do chão embaixo de cada luz, o alcance e a força.
uniform vec4 lamps[MOST];
uniform int count = 0;
uniform float ambient = 1.0;

varying vec2 at;
varying float high;
varying flat float force;
varying flat float level;

void vertex() {
	vec2 foot = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy;
	float lit = 0.0001;
	float stretch = 0.0;
	vec2 push = vec2(0.0);
	for (int i = 0; i < count; i++) {
		vec2 off = foot - lamps[i].xy;
		float far = max(length(off), 1.0);
		float power = lamps[i].w * pow(max(1.0 - far / (lamps[i].z * BEYOND), 0.0), FALLOFF);
		lit += power;
		push += off / far * power * step(OWN, far);
		stretch += power * clamp(far / EVEN, SHORT, LONG);
	}
	float share = length(push) / (ambient + lit);
	vec2 way = share > 0.001 ? normalize(push) : vec2(0.0, 1.0);
	force = smoothstep(FAINT, FULL, share);
	level = textureLod(ground, (foot - vec2(0.0, 1.0)) / area, 0.0).r;
	high = -VERTEX.y;
	VERTEX = VERTEX.x * vec2(way.y, -way.x * DEPTH) + way * high * stretch / lit;
	at = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	// Quanto mais longe do pé, mais macia.
	vec2 blur = TEXTURE_PIXEL_SIZE * (0.4 + max(high, 0.0) * 0.04);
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
	float falls = level > 0.0 && abs(here.r - level) < 0.01 ? here.g : 0.0;
	float depth = shape * force * falls * clamp(1.0 - high / TALL, TIP, 1.0);
	COLOR = vec4(mix(vec3(1.0), SHADE, depth), 1.0);
}
