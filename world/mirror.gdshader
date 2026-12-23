shader_type canvas_item;
// O reflexo de quem está de pé (world/mirror.gd), só onde o chão brilha. A
// imagem do lugar diz onde: quanto mais transparente, mais o piso reflete. O
// piso perde o reflexo em faixas, do pé para longe. A água não perde: ondula e
// dá a cor dela, como faz com a margem (world/overworld/ground.gdshader).

uniform sampler2D ground : filter_nearest, repeat_disable;
// Tamanho do lugar, em pixels do mundo.
uniform vec2 area = vec2(1.0);
uniform bool water = false;
uniform float ticks = 0.0;

const float DENSITY = 1.5;
const vec3 WATER_TINT = vec3(0.50, 0.74, 0.92);
const float WATER_SHINE = 0.6;
// Altura de cada faixa e quanto do reflexo a seguinte perde.
const float BAND = 8.0;
const float FADE = 0.14;

varying vec2 at;
// Altura acima do pé, e a força do reflexo ali embaixo.
varying float high;
varying float shown;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	high = -VERTEX.y;
	shown = COLOR.a;
}

void fragment() {
	float matte = texture(ground, at / area).a;
	vec2 from = UV;
	vec4 tint = vec4(1.0);
	if (water) {
		float row = floor(at.y * DENSITY / 2.0);
		float time = floor(ticks / 6.0);
		float lean = sin(row * 1.9 + time * 0.55) * 1.5 + sin(row * 0.47 - time * 0.33) * 1.3;
		from.x += floor(lean + 0.5) / float(textureSize(TEXTURE, 0).x);
		tint = vec4(WATER_TINT, matte < 0.5 ? WATER_SHINE : 0.0);
	} else {
		tint.a = (1.0 - matte) * shown * max(1.0 - FADE * floor(max(high, 0.0) / BAND), 0.0);
	}
	COLOR = texture(TEXTURE, from) * tint;
}
