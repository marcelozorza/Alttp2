shader_type canvas_item;
// Véu com uma poça de luz aberta em volta de um ponto (ui/spotlight.gd). Ela é achatada
// como a luz que cai num chão visto de cima, e a beira escurece em três tons, com um
// pontilhado na passagem de um ao outro. Tudo em pixels de arte.

#include "res://ui/bayer.gdshaderinc"

// Meio e meia largura da luz inteira.
uniform vec2 center = vec2(480.0, 270.0);
uniform float radius = 700.0;

const vec2 SCREEN = vec2(960.0, 540.0);
// Quanto a altura da poça tem da largura dela (Spotlight.FLAT).
const float FLAT = 0.8;
// A largura da beira, os tons dela e a do pontilhado entre dois.
const float SOFT = 72.0;
const float STEPS = 3.0;
const float DOTS = 12.0;
// Os grãos de poeira que sobem na luz parada, a cor deles, o quanto cobrem e quantos
// passos dão por segundo. A cortina passa rápido demais por este tamanho para eles
// aparecerem.
const int MOTES = 7;
const vec4 MOTE = vec4(1.0, 0.96, 0.72, 0.62);
const float BEAT = 12.0;
const float SMALL = 90.0;

// Verdadeiro no ponto em que há um grão. Cada um sobe balançando numa faixa só dele.
bool is_mote(vec2 off) {
	float clock = floor(TIME * BEAT) / BEAT;
	for (int i = 0; i < MOTES; i++) {
		float lane = fract(float(i) * 0.755 + 0.13);
		float rise = fract(clock * (0.07 + 0.05 * lane) + float(i) * 0.57);
		float sway = sin(clock * (0.8 + lane) + float(i) * 2.4) * 5.0;
		vec2 at = vec2((lane * 2.0 - 1.0) * radius * 0.85 + sway, radius * (0.75 - 1.7 * rise));
		// Nasce e some pequeno.
		float size = rise > 0.12 && rise < 0.8 ? 2.0 : 1.0;
		vec2 from = off - floor(at);
		if (min(from.x, from.y) >= 0.0 && max(from.x, from.y) < size) {
			return true;
		}
	}
	return false;
}

void fragment() {
	vec2 off = floor(UV * SCREEN) + 0.5 - center;
	float away = (length(off / vec2(1.0, FLAT)) - radius) / SOFT * STEPS;
	float grain = (bayer4(floor(UV * SCREEN)) - 0.47) * DOTS * STEPS / SOFT;
	COLOR.a *= clamp(ceil(away + grain) / STEPS, 0.0, 1.0);
	if (radius > 0.0 && radius < SMALL && away < 1.0 && is_mote(off)) {
		COLOR = MOTE;
	}
}
