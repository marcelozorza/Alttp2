shader_type canvas_item;
// Fundo dos buracos (world/pit_canvas.gd): um padrão que se repete, preso ao
// mundo e correndo devagar, com uma segunda camada mais rápida por cima. Anda
// de pixel de arte em pixel de arte.

#include "res://ui/bayer.gdshaderinc"

uniform sampler2D clouds : filter_nearest, repeat_enable, hint_default_transparent;
uniform vec2 drift = vec2(0.0);
uniform vec2 cloud_drift = vec2(0.0);
// Segundos de jogo, para parar com ele.
uniform float seconds = 0.0;
// O buraco negro não tem fundo: cada camada acompanha uma parte do passo da câmera, a de longe
// mais que a de perto, e o chão passa por cima delas.
uniform bool endless = false;

// Pixels de arte por pixel do mundo (ArtTexture.DENSITY).
const float DENSITY = 1.5;
// Quanto do passo da câmera a camada de longe e a de perto acompanham.
const vec2 FOLLOW = vec2(0.5, 0.25);
// Os degraus da transparência da poeira do buraco negro (VEIL_STEPS em tools/pixel/pits.py).
const float VEIL_STEPS = 5.0;

varying vec2 world;
varying flat vec2 camera;

void vertex() {
	world = VERTEX;
	camera = endless ? (inverse(CANVAS_MATRIX) * vec4(0.0, 0.0, 0.0, 1.0)).xy : vec2(0.0);
}

void fragment() {
	vec2 point = floor(world * DENSITY) + 0.5;
	vec2 back = point - floor((drift * seconds + camera * FOLLOW.x) * DENSITY);
	vec2 front = point - floor((cloud_drift * seconds + camera * FOLLOW.y) * DENSITY);
	vec4 color = texture(TEXTURE, back / vec2(textureSize(TEXTURE, 0)));
	vec4 over = texture(clouds, front / vec2(textureSize(clouds, 0)));
	if (endless) {
		// O pontilhado da poeira fica preso ao fundo, que também é pontilhado: um andando
		// sobre o outro, os dois ferveriam.
		over.a = floor(over.a * VEIL_STEPS + bayer4(mod(back, 4.0)) + 0.03) / VEIL_STEPS;
	}
	COLOR = vec4(mix(color.rgb, over.rgb, over.a), 1.0);
}
