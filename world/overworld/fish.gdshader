shader_type canvas_item;
// Os peixes do mundo de chegada, por baixo da superfície: só aparecem onde o chão tem
// água, então passam por baixo da ponte, das folhas e da margem. As linhas de luz e a
// espuma ficam por cima deles, e o corpo ondula de leve com a água.

#include "res://util/noise.gdshaderinc"
#include "res://world/overworld/river.gdshaderinc"

uniform sampler2D ground : filter_nearest, repeat_disable;
// Tick do jogo, para a água parar com ele.
uniform float ticks = 0.0;

const float DENSITY = 1.5;

varying vec2 place;

void vertex() {
	place = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy * DENSITY;
}

void fragment() {
	vec2 at = floor(place);
	float code = floor(texelFetch(ground, ivec2(at), 0).a * 255.0 + 0.5);
	float time = floor(ticks / 6.0);
	float lean = sin(at.y * 0.2 - time * 0.35);
	COLOR = texture(TEXTURE, UV + vec2(floor(lean + 0.5) * TEXTURE_PIXEL_SIZE.x, 0.0));
	float shore = floor((code - 1.0) / 4.0);
	bool under = code < 139.5 && river(at, shore, time) <= still(shore);
	COLOR.a *= under ? 1.0 : 0.0;
}
