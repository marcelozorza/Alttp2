shader_type canvas_item;
render_mode blend_disabled;
// Ilumina o mundo já desenhado com o mapa de luz (world/lighting/lighting.gd) e
// escurece de leve os cantos da tela. Até 1, a luz multiplica a cor do desenho.
// O que passa de 1 clareia, tanto menos quanto mais claro o desenho já é: o
// buraco segue escuro ao lado da tocha, e a neve não estoura.
//
// O mapa guarda a soma das luzes, lisa. Aqui ela vira três tons, com um pontilhado
// estreito na passagem de um ao outro, preso ao mundo. Onde duas poças se tocam, a
// soma as emenda numa só.
//
// A luz do fogo também esquenta a pedra: somada ao azul, ela só o deixava cinza. Dentro da
// poça, a cor fria do desenho cede à da brasa, tanto mais quanto mais perto da chama. A
// água, o gelo e as cores vivas ficam como são, e o pelo branco também. A luz fria, do
// cristal e do luar, faz o contrário: a cor quente do desenho cede à da própria luz.

#include "res://ui/bayer.gdshaderinc"

uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_nearest;
uniform float headroom = 3.0;
// A cor do ambiente, que some na clareira em volta do Giorgino: o meio e o alcance
// dela, em pixels do mundo.
uniform vec3 ambient : source_color = vec3(1.0);
uniform vec2 clearing = vec2(-9999.0);
uniform float reach = 120.0;
// A penumbra, que cai por igual, também na clareira, e o que ela deixa da luz das chamas.
uniform vec3 dusk : source_color = vec3(1.0);
uniform float embers = 1.0;

const float VIGNETTE = 0.22;
// Pixels de arte por pixel do mundo.
const float DENSITY = 1.5;
// A força em que cada tom começa, em raiz, que cai quase em linha reta do meio até a
// beira da poça, e o quanto ele clareia e esquenta além do anterior.
const vec3 EDGES = vec3(0.25, 0.55, 0.79);
const vec3 TONES = vec3(0.22, 0.32, 0.46);
const vec3 HEATS = vec3(0.26, 0.16, 0.14);
// A cor da pedra ao lado do fogo, para um desenho claro como 1.
const vec3 EMBER = vec3(0.96, 0.76, 0.58);
// Quem esquenta: a cor que puxa para o azul, a pouco viva e a que não é quase branca. Cada
// uma é uma reta, cortada em 0 e 1. Quem esfria é a que puxa para o vermelho, com as outras
// duas iguais.
const vec3 COLD = vec3(7.0, -4.0, 4.0);
const vec3 COLD_FROM = vec3(0.3, 2.45, -0.5);
// Quanto da cor da luz fria passa para a pedra ao lado dela, e quantas vezes mais que o fogo
// ela a toma: o azul pesa menos que a brasa.
const float FROST = 0.75;
const float CHILL = 1.5;
// A largura do pontilhado, na mesma medida.
const float BLEND = 0.09;

varying vec2 at;

void vertex() {
	at = VERTEX;
}

void fragment() {
	vec3 light = texture(TEXTURE, UV).rgb * headroom;
	vec3 lamps = max(light - 1.0, vec3(0.0));
	float most = max(lamps.r, max(lamps.g, lamps.b));
	float force = sqrt(most) + (bayer4(mod(at * DENSITY, 4.0)) - 0.47) * BLEND;
	vec3 reached = step(EDGES, vec3(force));
	lamps /= max(most, 0.001);
	float warmth = clamp((lamps.r - lamps.b) * 1.25, -1.0, 1.0);
	bool is_cold = warmth < 0.0;
	float heat = dot(reached, HEATS) * abs(warmth) * (is_cold ? CHILL : 1.0);
	vec3 stone = is_cold ? mix(vec3(1.0), lamps, FROST) : EMBER;
	lamps *= dot(reached, TONES);
	float near = max(1.0 - distance(at, clearing) / reach, 0.0);
	light = min(light, vec3(1.0)) * mix(ambient, vec3(1.0), near * sqrt(near)) * dusk;
	light += lamps * embers;
	vec3 drawn = texture(screen, SCREEN_UV).rgb;
	float peak = max(drawn.r, max(drawn.g, drawn.b));
	float slack = 1.0 - peak;
	float low = min(drawn.r, min(drawn.g, drawn.b));
	float blue = is_cold ? drawn.r - drawn.b : drawn.b - drawn.r;
	vec3 trait = vec3(vec2(blue, peak - low) / max(peak, 0.02), slack);
	vec3 yields = clamp(trait * COLD + COLD_FROM, 0.0, 1.0);
	drawn = mix(drawn, stone * peak, heat * yields.x * yields.y * yields.z);
	vec3 lit = drawn * (min(light, vec3(1.0)) + slack * max(light - 1.0, vec3(0.0)));
	vec2 off = (SCREEN_UV - 0.5) * vec2(1.0, 0.8);
	lit *= 1.0 - VIGNETTE * smoothstep(0.32, 0.72, length(off));
	COLOR = vec4(lit, 1.0);
}
