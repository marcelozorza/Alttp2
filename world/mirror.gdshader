shader_type canvas_item;
// O reflexo de quem está de pé (world/mirror.gd), só onde o chão brilha. A
// imagem do lugar diz onde: quanto mais transparente, mais o piso reflete. Nas
// dungeons ela tem um ponto por casa, e o azul marca as poças, com a casa da
// folha delas no vermelho e no verde. O piso perde o reflexo em faixas, do pé
// para longe. A água do mundo não perde: ondula e dá a cor dela, como faz com a
// margem (world/overworld/ground.gdshader).

uniform sampler2D ground : filter_nearest, repeat_disable;
uniform sampler2D pools : filter_nearest, repeat_disable;
// Tamanho do lugar, em pixels do mundo.
uniform vec2 area = vec2(1.0);
uniform bool water = false;
uniform float ticks = 0.0;

const float DENSITY = 1.5;
const vec3 WATER_TINT = vec3(0.50, 0.74, 0.92);
const float WATER_SHINE = 0.6;
// Altura de cada faixa e quanto do reflexo a seguinte perde, de quem está de pé
// e da parede.
const float BAND = 8.0;
const float FADE = 0.14;
const float WALL_FADE = 0.24;
// Lado de uma casa na folha das poças e a opacidade mínima da água nela.
const float TILE = 48.0;
const float WATER = 0.4;

varying vec2 at;
// Altura acima do pé, e a força do reflexo ali embaixo.
varying float high;
varying float shown;
varying float fade;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	high = -VERTEX.y;
	shown = COLOR.a;
	fade = mix(WALL_FADE, FADE, COLOR.g);
}

// Quanto o piso reflete neste ponto.
float shine() {
	vec4 floor_here = texture(ground, at / area);
	float strength = 1.0 - floor_here.a;
	if (floor_here.b > 0.5) {
		vec2 cell = floor(floor_here.rg * 255.0 + 0.5);
		vec2 inside = fract(at / area * vec2(textureSize(ground, 0)));
		vec2 spot = (cell + inside) * TILE / vec2(textureSize(pools, 0));
		strength *= step(WATER, texture(pools, spot).a);
	}
	return strength;
}

void fragment() {
	vec2 from = UV;
	vec4 tint = vec4(1.0);
	if (water) {
		float row = floor(at.y * DENSITY / 2.0);
		float time = floor(ticks / 6.0);
		float lean = sin(row * 1.9 + time * 0.55) * 1.5 + sin(row * 0.47 - time * 0.33) * 1.3;
		from.x += floor(lean + 0.5) / float(textureSize(TEXTURE, 0).x);
		tint = vec4(WATER_TINT, texture(ground, at / area).a < 0.5 ? WATER_SHINE : 0.0);
	} else {
		tint.a = shine() * shown * max(1.0 - fade * floor(max(high, 0.0) / BAND), 0.0);
	}
	COLOR = texture(TEXTURE, from) * tint;
}
