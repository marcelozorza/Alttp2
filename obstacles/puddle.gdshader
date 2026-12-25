shader_type canvas_item;
// Poça do gelo que derreteu (obstacles/puddle.gd), do tamanho que ele tinha. O chão embaixo
// dela tem morros baixos e sobe na beirada, e a água chega a um nível. Secando, o nível
// desce, os morros aparecem, e a poça se parte em outras menores. Tudo é medido em pixels
// de arte, a partir do canto dela.

#include "res://util/noise.gdshaderinc"

// Os tons da água, do escuro ao claro, em blocos iguais.
uniform sampler2D ramp : filter_nearest, repeat_disable;
// Os lados da poça.
instance uniform vec2 area = vec2(48.0);
// Quanta água há, de 0, seca, a 1.
instance uniform float fill = 1.0;
// O que muda o desenho de uma poça para a outra.
instance uniform float seed = 0.0;

const float DENSITY = 1.5;
const float TONES = 7.0;
// O chão é visto de cima e de frente: tudo o que é redondo nele achata.
const float FLAT = 0.66;
// Faixa da beirada em que o chão sobe, em partes do lado menor, e a fundura da poça.
const float SHORE = 0.42;
const float DEEP = 18.0;
// Casa de um reflexo, que cabe inteiro nela, e a parte delas que não tem nenhum.
const vec2 LANE = vec2(38.0, 16.0);
const float CALM = 0.5;

varying vec2 world;

void vertex() {
	world = VERTEX * DENSITY;
}

// Profundidade da água num ponto. Fora dela, negativa.
float depth(vec2 at) {
	vec2 spot = vec2(at.x, at.y / FLAT);
	float hills = 0.62 * noise(spot / 23.0 + seed) + 0.38 * noise(spot / 9.0 + seed * 2.0);
	// A margem avança e recua, e o canto é redondo.
	float shore = SHORE * min(area.x, area.y) + 9.0 * noise(spot / 15.0 + seed * 3.0);
	vec2 past = max(abs(at - area / 2.0) - area / 2.0 + shore, 0.0) / shore;
	return (fill - 0.75 * hills - 0.9 * dot(past, past)) * DEEP;
}

// O reflexo deitado que passa pelo ponto: 0 sem nenhum, 1 na borda dele e 2 no meio.
int shine(vec2 at) {
	float row = floor(at.y / LANE.y);
	float along = at.x + 0.5 * LANE.x * row;
	vec2 cell = vec2(floor(along / LANE.x), row) + seed;
	if (hash(cell) < CALM) {
		return 0;
	}
	float luck = hash(cell + 13.0);
	float reach = 5.0 + 6.0 * luck;
	float off = (mod(along, LANE.x) - LANE.x / 2.0 - 6.0 * (hash(cell + 29.0) - 0.5)) / reach;
	float away = abs(mod(at.y, LANE.y) - LANE.y / 2.0 - 6.0 * (luck - 0.5)) / (0.9 + 0.8 * luck);
	if (away < 1.0 - off * off) {
		return 2;
	}
	return away < 1.35 * (1.0 - off * off / 1.8) ? 1 : 0;
}

vec4 water(float tone, float veil) {
	return vec4(texture(ramp, vec2((tone + 0.5) / TONES, 0.5)).rgb, veil);
}

void fragment() {
	vec2 at = floor(world) + 0.5;
	float here = depth(at);
	COLOR = vec4(0.0);
	if (here > 0.0) {
		COLOR = here > 4.0 ? water(3.0, 0.59) : water(4.0, 0.38);
		int light = here > 2.5 ? shine(at) : 0;
		if (light > 0) {
			COLOR = light > 1 ? water(6.0, 1.0) : water(4.0, 0.78);
		}
		// A margem de trás é escura, e a da frente pega a luz.
		if (depth(at - vec2(0.0, 1.0)) <= 0.0) {
			COLOR = water(1.0, 0.88);
		} else if (depth(at + vec2(0.0, 1.0)) <= 0.0) {
			COLOR = water(5.0, 1.0);
		}
	}
}
