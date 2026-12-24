shader_type canvas_item;
// Quem está de pé: a luz do lugar no corpo e o clarão dos golpes. Todos usam o mesmo
// material (Lighting.BODY), e cada um tem a sua cor e o seu pé, então o desenho segue
// num lote só.
//
// A borda virada para uma tocha, uma chama ou uma explosão acende na cor dela. A céu
// aberto, a sombra de uma parede ou de uma árvore passa pelo corpo de quem entra nela.
// Quem diz onde estão as luzes e o sol é o CastShadows, uma vez por tick.

#include "res://world/lighting/lamps.gdshaderinc"
#include "res://world/lighting/sun.gdshaderinc"

// Quanto uma luz acende a borda, num lugar claro como o desenho. No escuro, mais.
const float GAIN = 1.6;
// A largura da borda, em pixels de arte. O contorno acende inteiro, e o resto, em
// parte.
const float WIDTH = 3.0;
const float SOFT = 0.35;
// As direções em volta de um pixel. As quatro primeiras são os lados.
const vec2 AROUND[8] = {
	vec2(0.0, -1.0), vec2(0.0, 1.0), vec2(-1.0, 0.0), vec2(1.0, 0.0),
	vec2(-0.7, -0.7), vec2(0.7, -0.7), vec2(-0.7, 0.7), vec2(0.7, 0.7)
};

// O vazio num ponto da folha, de 0 a 1. Fora do quadro não há mais desenho.
#define GAP(at) (any(lessThan(at, low)) || any(greaterThan(at, top)) ? 1.0 : 1.0 - textureLod(TEXTURE, at, 0.0).a)

// Clarão: banha o desenho numa cor sem apagar o volume. A luz de cada pixel escolhe o
// tom, da cor cheia e escura na sombra ao quase branco no brilho, e o contorno segue
// escuro. Uma cor escura faz sombra em vez de brilho: cada cor do desenho escurece e
// continua sendo ela mesma.
instance uniform vec4 flash : source_color = vec4(1.0, 1.0, 1.0, 0.0);
// O ponto do chão em que ele pisa. Longe de tudo, nenhuma luz chega.
instance uniform vec2 foot = vec2(-9999.0);

varying vec2 at;
// A luz que chega de cima, de baixo, da esquerda e da direita, em colunas.
varying flat mat4 sides;
varying flat float level;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	level = level_under(foot);
	sides = mat4(0.0);
	for (int i = 0; i < count; i++) {
		vec2 off = lamps[i].xy - foot;
		float far = max(length(off), 1.0);
		vec4 glow = tints[i] * power_at(i, far) * step(OWN, far) * GAIN / ambient;
		vec4 way = max(vec4(-off.y, off.y, -off.x, off.x) / far, vec4(0.0));
		sides += mat4(glow * way.x, glow * way.y, glow * way.z, glow * way.w);
	}
}

void fragment() {
	if (sun != vec2(0.0) && foot.y > 0.0) {
		float high = max(foot.y - at.y, 0.0);
		vec2 ray = vec2(at.x, foot.y) + sun * high;
		if (is_behind_wall(ray, high, level) || textureLod(shade, ray / area, 0.0).a > 0.5) {
			COLOR.rgb *= sunless;
		}
	}
	if (count > 0) {
		// Num quadro espelhado, o tamanho vem negativo.
		vec2 low = REGION_RECT.xy;
		vec2 top = low + abs(REGION_RECT.zw);
		vec2 texel = TEXTURE_PIXEL_SIZE * sign(REGION_RECT.zw);
		// O contorno, a faixa ao lado dele, e para que lado a borda olha.
		float line = 0.0;
		float band = 0.0;
		vec2 way = vec2(0.0);
		for (int i = 0; i < 8; i++) {
			float gap = GAP(UV + round(AROUND[i] * WIDTH) * texel);
			way += AROUND[i] * gap;
			if (i < 4) {
				band = max(band, gap);
				line = max(line, GAP(UV + AROUND[i] * texel));
			}
		}
		if (band > 0.5 && way != vec2(0.0)) {
			way = normalize(way);
			vec2 share = way * way;
			vec3 light = (way.y < 0.0 ? sides[0] : sides[1]).rgb * share.y;
			light += (way.x < 0.0 ? sides[2] : sides[3]).rgb * share.x;
			float power = max(light.r, max(light.g, light.b));
			light /= max(power, 1.0);
			if (line > 0.5) {
				COLOR.rgb = mix(COLOR.rgb, light, min(power, 1.0));
			} else {
				COLOR.rgb += light * SOFT * (1.0 - COLOR.rgb * 0.5);
			}
		}
	}

	float peak = max(max(flash.r, flash.g), flash.b);
	if (peak < 0.5) {
		COLOR.rgb *= mix(vec3(1.0), flash.rgb, flash.a);
	} else if (flash.a > 0.0) {
		float light = dot(COLOR.rgb, vec3(0.3, 0.59, 0.11));
		float tone = 0.15 + 1.6 * sqrt(max(light - 0.1, 0.0));
		float dark = min(tone, 1.0);
		vec3 color = peak * dark * pow(flash.rgb / peak, vec3(2.4 - 1.4 * dark));
		color = mix(color, vec3(peak), 0.5 * clamp(tone - 1.0, 0.0, 0.6));
		COLOR.rgb = mix(COLOR.rgb, color, flash.a);
	}
}
