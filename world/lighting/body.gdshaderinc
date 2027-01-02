// Quem está de pé: a luz do lugar no corpo e o clarão dos golpes.
//
// Há dois jeitos de usar. Em body.gdshader (Lighting.BODY), cada um tem a sua cor, o seu pé e
// a sua transparência, em uniformes por instância. A placa só tem lugar para 256 donos deles
// ao mesmo tempo, contando a dungeon inteira, e quem fica sem lugar lê zero em todos. Por
// isso zero é sempre o corpo inteiro, sem clarão. Em still.gdshader (Lighting.STILL), o que
// existe às centenas e não se mexe: o pé é a origem do nó, e nada ocupa lugar.
//
// A borda virada para a luz mais forte, de tocha, chama ou explosão, acende na cor dela.
// A céu aberto, a sombra de uma parede ou de uma árvore passa pelo corpo de quem entra
// nela. Quem diz onde estão as luzes e o sol é o CastShadows, uma vez por tick.

#include "res://player/blade.gdshaderinc"
#include "res://world/lighting/lamps.gdshaderinc"
#include "res://world/lighting/sun.gdshaderinc"

// Quanto uma luz acende a borda, num lugar claro como o desenho. No escuro, mais.
const float GAIN = 1.6;
// A borda tem três pixels de arte: o contorno e dois degraus por dentro dele. O contorno
// guarda quase todo o escuro, senão o desenho some no piso da cor do fogo.
const float WIDTH = 3.0;
const float LINE = 0.34;
const float NEAR = 0.62;
const float DEEP = 0.28;
// Quanto do que uma luz clareia além da conta se tira de um tom claro, para o pelo
// branco guardar os tons dele ao lado do fogo.
const float SHIELD = 0.55;
// A largura da borda de um clarão, com o contorno, e quanto dele chega ao miolo.
const float WIDE = 4.0;
const float CORE = 0.36;
// De onde vem a luz dos desenhos.
const vec2 SKY = vec2(-0.7071, -0.7071);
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
//
// A transparência é a força. O que ela passa de 1 é a força de um clarão de borda
// (Hit.EDGE): o claro enche a borda por dentro do contorno, e só um pouco chega ao
// miolo. O escuro deixa de fora a borda que o céu ilumina.
#ifdef STILL
const vec4 flash = vec4(1.0, 1.0, 1.0, 0.0);
#else
instance uniform vec4 flash : source_color = vec4(1.0, 1.0, 1.0, 0.0);
#endif
// O ponto do chão em que ele pisa. Longe de tudo, nenhuma luz chega.
#ifdef STILL
varying flat vec2 foot;
// Falso para o que faz parte da parede (Lighting.BUILT), que não acende a borda.
uniform bool stands = true;
#else
instance uniform vec2 foot = vec2(-9999.0);
#endif
// Quanto some do corpo. O contorno aparece sempre.
#ifdef STILL
const float faded = 0.0;
#else
instance uniform float faded = 0.0;
#endif

#ifndef STILL
// O grau da espada na pata dele (Sword.grade). De zero a um, a lâmina é de aço, como na folha.
instance uniform int blade = 0;
// A água do mundo de fora em quem anda dentro dela (player/wading.gd): a altura dela no mundo,
// até onde o pelo está molhado, a partir da sola, quanto, e o tick. Zero em tudo é seco e em
// terra.
instance uniform vec4 soak = vec4(0.0);
// Da origem de quem anda à sola, e a oval em que a água o corta, em pixels do mundo.
const float SOLE = 8.0;
const vec2 WAIST = vec2(10.0, 3.6);
const float DENSITY = 1.5;
// A cor do fundo, quanto dela banha a parte coberta e quanto dessa parte aparece, em degraus de
// DEEP_STEP pixels.
const vec3 DEEP_WATER = vec3(0.110, 0.247, 0.471);
const float DROWNED = 0.55;
const vec4 SEEN = vec4(0.62, 0.44, 0.28, 0.14);
const float DEEP_STEP = 3.0;
// O pelo molhado: o que sobra da cor dele, a largura de cada mecha, em pixels de arte, e quanto
// umas escurecem mais que as outras. Em algumas a água brilha: em fios, logo abaixo da beira, e
// em gotas que escorrem até o pé.
const vec3 WET = vec3(0.58, 0.65, 0.77);
const float LOCK = 2.0;
const float LOCK_SHADE = 0.84;
const vec3 GLEAM = vec3(0.863, 0.973, 0.984);
const float SHEEN = 0.7;
const float RUNNING = 0.22;
varying vec2 own;

float chance(float n) {
	return fract(sin(n * 12.99) * 437.5);
}
#endif

// O mapa de luz (world/lighting/lighting.gd), dividido por headroom, e o canto e o tamanho
// da parte do mundo que ele cobre.
uniform sampler2D glow : hint_default_black, filter_linear, repeat_disable;
uniform float headroom = 3.0;
uniform vec4 covered = vec4(0.0, 0.0, 640.0, 360.0);

varying vec2 at;
// De que lado vem a luz mais forte, e a cor e a força dela.
varying flat vec2 toward;
varying flat vec3 flare;
varying flat float level;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
#ifdef STILL
	foot = stands ? (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xy : vec2(-9999.0);
#else
	own = VERTEX;
#endif
	level = level_under(foot);
	// Duas luzes iguais em lados opostos se anulam, e quem anda de uma para a outra vê a
	// borda apagar e acender do outro lado, sem salto.
	vec2 pull = vec2(0.0);
	vec3 tint = vec3(0.0);
	float whole = 0.0001;
	for (int i = 0; i < count; i++) {
		vec2 off = lamps[i].xy - foot;
		float far = max(length(off), 1.0);
		float power = power_at(i, far) * step(OWN, far);
		pull += off / far * power;
		tint += tints[i].rgb * power;
		whole += power;
	}
	float force = length(pull);
	toward = pull / max(force, 0.0001);
	flare = tint / whole * min(force * GAIN / ambient, 1.0);
}

void fragment() {
#ifndef STILL
	COLOR.rgb = forged(COLOR.rgb, blade);
#endif
	if (sun != vec2(0.0) && foot.y > 0.0) {
		float high = max(foot.y - at.y, 0.0);
		vec2 ray = vec2(at.x, foot.y) + sun * high;
		if (is_behind_wall(ray, high, level) || textureLod(shade, ray / area, 0.0).a > 0.5) {
			COLOR.rgb *= sunless;
		}
	}
	bool edged = flash.a > 1.0;
	// O contorno, os dois degraus por dentro dele, e para que lado a borda olha.
	float line = 0.0;
	float near = 0.0;
	float deep = 0.0;
	vec2 way = vec2(0.0);
	if (COLOR.a > 0.0 && (count > 0 || edged || faded > 0.0)) {
		// Num quadro espelhado, o tamanho vem negativo.
		vec2 low = REGION_RECT.xy;
		vec2 top = low + abs(REGION_RECT.zw);
		vec2 texel = TEXTURE_PIXEL_SIZE * sign(REGION_RECT.zw);
		float width = edged ? WIDE : WIDTH;
		for (int i = 0; i < 8; i++) {
			float gap = GAP(UV + round(AROUND[i] * width) * texel);
			way += AROUND[i] * gap;
			if (i < 4) {
				deep = max(deep, gap);
				line = max(line, GAP(UV + AROUND[i] * texel));
			} else {
				near = max(near, gap);
			}
		}
		way = deep > 0.5 && way != vec2(0.0) ? normalize(way) : vec2(0.0);
	}
	if (count > 0) {
		float pale = max(COLOR.r, max(COLOR.g, COLOR.b));
		vec3 lit = textureLod(glow, (at - covered.xy) / covered.zw, 0.0).rgb * headroom;
		float over = clamp(max(lit.r, max(lit.g, lit.b)) - 1.0, 0.0, 1.0);
		COLOR.rgb *= 1.0 - SHIELD * over * (1.0 - pale) * smoothstep(0.35, 0.7, pale);
		if (dot(way, toward) > 0.4) {
			// No pelo branco, a luz inteira viraria uma mancha laranja.
			float share = line > 0.5 ? LINE : (near > 0.5 ? NEAR : DEEP) * (1.0 - 0.55 * pale);
			float power = max(flare.r, max(flare.g, flare.b));
			COLOR.rgb = mix(COLOR.rgb, flare / max(power, 0.001), share * power);
		}
	}

	float force = edged ? flash.a - 1.0 : flash.a;
	float peak = max(max(flash.r, flash.g), flash.b);
	if (peak < 0.5) {
		bool skylit = edged && line < 0.5 && dot(way, SKY) > 0.3;
		COLOR.rgb *= mix(vec3(1.0), flash.rgb, skylit ? 0.0 : force);
	} else if (force > 0.0) {
		float tone = 0.15 + 1.6 * sqrt(max(dot(COLOR.rgb, vec3(0.3, 0.59, 0.11)) - 0.1, 0.0));
		if (edged) {
			tone = deep > 0.5 ? max(tone * 1.2, 1.0) : tone;
			force *= line > 0.5 ? 0.0 : (deep > 0.5 ? 1.0 : CORE);
		}
		float dark = min(tone, 1.0);
		vec3 color = peak * dark * pow(flash.rgb / peak, vec3(2.4 - 1.4 * dark));
		color = mix(color, vec3(peak), 0.5 * clamp(tone - 1.0, 0.0, 0.6));
		COLOR.rgb = mix(COLOR.rgb, color, force);
	}
#ifndef STILL
	if (soak.z > 0.0) {
		// Em pixels de arte: a mecha, e quanto deste pixel até a beira do molhado, que é
		// desigual, uma altura em cada mecha.
		vec2 pixel = floor(own * DENSITY);
		float lock_at = floor(pixel.x / LOCK);
		float edge = floor((SOLE - soak.y) * DENSITY + chance(lock_at) * 4.0);
		float down = pixel.y - edge;
		if (down >= 0.0) {
			vec3 wet = COLOR.rgb * WET * (chance(lock_at + 7.0) < 0.4 ? LOCK_SHADE : 1.0);
			// O brilho fica por cima do pelo claro, nunca do contorno.
			if (COLOR.g > 0.35 && mod(pixel.x, LOCK) < 1.0) {
				float trail = 26.0 + 14.0 * chance(lock_at + 3.0);
				float drop = floor(mod(soak.w * RUNNING + trail * chance(lock_at + 5.0), trail));
				bool runs = chance(lock_at + 1.0) < 0.36 && (down == drop || down == drop + 1.0);
				bool hangs = chance(lock_at + 9.0) < 0.45 && down < 3.0 + 2.0 * chance(lock_at + 4.0);
				wet = mix(wet, GLEAM, runs ? 1.0 : (hangs ? SHEEN : 0.0));
			}
			COLOR.rgb = mix(COLOR.rgb, wet, soak.z);
		}
	}
	if (soak.x > 0.0) {
		float side = clamp((at.x - foot.x) / WAIST.x, -1.0, 1.0);
		float below = at.y - soak.x - WAIST.y * sqrt(1.0 - side * side);
		if (below > 0.0) {
			// Embaixo da água, o corpo ondula, azula e some para o fundo.
			float lean = round(1.2 * sin(floor(at.y * DENSITY) * 0.8 - soak.w * 0.11));
			vec4 seen = texture(TEXTURE, UV + vec2(lean * TEXTURE_PIXEL_SIZE.x, 0.0));
			float depth = floor(below / DEEP_STEP);
			float shown = depth < 1.0 ? SEEN.x : (depth < 2.0 ? SEEN.y : (depth < 3.0 ? SEEN.z : SEEN.w));
			COLOR = vec4(mix(forged(seen.rgb, blade), DEEP_WATER, DROWNED), seen.a * shown);
		}
	}
#endif
	COLOR.a *= line > 0.5 ? 1.0 : 1.0 - faded;
}
