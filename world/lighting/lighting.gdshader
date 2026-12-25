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

#include "res://ui/bayer.gdshaderinc"

uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_nearest;
uniform float headroom = 2.0;
// A cor do ambiente, que some na clareira em volta do Giorgino: o meio e o alcance
// dela, em pixels do mundo.
uniform vec3 ambient : source_color = vec3(1.0);
uniform vec2 clearing = vec2(-9999.0);
uniform float reach = 120.0;

const float VIGNETTE = 0.22;
// Pixels de arte por pixel do mundo.
const float DENSITY = 1.5;
// A força em que cada tom começa, em raiz, que cai quase em linha reta do meio até a
// beira da poça, e o quanto ele clareia além do anterior.
const vec3 EDGES = vec3(0.25, 0.55, 0.79);
const vec3 TONES = vec3(0.26, 0.40, 0.54);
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
	lamps *= dot(step(EDGES, vec3(force)), TONES) / max(most, 0.001);
	float near = max(1.0 - distance(at, clearing) / reach, 0.0);
	light = min(light, vec3(1.0)) * mix(ambient, vec3(1.0), near * sqrt(near)) + lamps;
	vec3 drawn = texture(screen, SCREEN_UV).rgb;
	float slack = 1.0 - max(drawn.r, max(drawn.g, drawn.b));
	vec3 lit = drawn * (min(light, vec3(1.0)) + slack * max(light - 1.0, vec3(0.0)));
	vec2 off = (SCREEN_UV - 0.5) * vec2(1.0, 0.8);
	lit *= 1.0 - VIGNETTE * smoothstep(0.32, 0.72, length(off));
	COLOR = vec4(lit, 1.0);
}
