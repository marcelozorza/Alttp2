shader_type canvas_item;
// Chão do mundo de chegada, com a água viva.
//
// A imagem do chão guarda na transparência onde há água
// (tools/pixel/world/terrain.py): de 1 a 127, água, com um quarto da
// distância da margem vezes 4 mais o quanto escurecer. De 140 a 143, a
// cachoeira. Tudo é calculado por pixel de arte e em passos de tempo curtos,
// para a água ter o mesmo grão do resto do desenho.

uniform sampler2D ramp : filter_nearest;
// Tick do jogo, para a água parar com ele.
uniform float ticks = 0.0;

const float TONES = 7.0;

float hash(vec2 p) {
	p = fract(p * vec2(0.1031, 0.1030));
	p += dot(p, p.yx + 33.33);
	return fract((p.x + p.y) * p.x);
}

float noise(vec2 p) {
	vec2 cell = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash(cell), hash(cell + vec2(1.0, 0.0)), f.x),
		mix(hash(cell + vec2(0.0, 1.0)), hash(cell + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

vec3 tone_color(float tone) {
	return texture(ramp, vec2((clamp(tone, 0.0, TONES - 1.0) + 0.5) / TONES, 0.5)).rgb;
}

float river(vec2 at, float shore, float time) {
	float tone = shore < 1.5 ? 4.0 : (shore < 8.0 ? 3.0 : 2.0);
	// Rede de luz: onde dois ruídos se cruzam, uma linha clara que serpenteia.
	vec2 drift = vec2(-time * 1.4, time * 0.6);
	float a = noise((at + drift) / vec2(17.0, 9.0));
	float b = noise((at - drift * 0.7 + 71.0) / vec2(13.0, 7.0));
	float web = abs(a - b);
	if (web < 0.035) {
		tone += 1.0;
	} else if (web > 0.52) {
		tone -= 1.0;
	}
	// Traços de brilho que nascem, correm e somem.
	vec2 cell = floor((at + vec2(-time * 2.0, 0.0)) / vec2(26.0, 11.0));
	vec2 inside = at + vec2(-time * 2.0, 0.0) - cell * vec2(26.0, 11.0);
	float luck = hash(cell + 7.0);
	float beat = fract(time * 0.05 + luck);
	if (luck > 0.72 && beat < 0.35) {
		float wide = 9.0 * sin(beat / 0.35 * 3.14);
		if (abs(inside.y - 4.0) < 0.6 && abs(inside.x - 12.0) < wide) {
			tone = 5.0;
		}
	}
	// Espuma que vai e volta na margem.
	float reach = 0.55 + 0.45 * sin(time * 0.35 + noise(at / 21.0) * 9.0);
	if (shore < reach) {
		tone = 6.0;
	} else if (shore < reach + 0.6) {
		tone = 5.0;
	}
	return tone;
}

float waterfall(vec2 at, float kind, float time) {
	float column = floor(at.x / 3.0);
	float speed = 5.0 + 3.0 * hash(vec2(column, 1.0));
	float streak = noise(vec2(column * 1.7, (at.y - time * speed) / 15.0));
	float tone = streak > 0.66 ? 6.0 : (streak > 0.42 ? 5.0 : (streak > 0.2 ? 4.0 : 3.0));
	return kind > 2.5 ? max(tone, 5.0) : tone - step(kind, 0.5) * 2.0;
}

void fragment() {
	vec4 ground = texture(TEXTURE, UV);
	float code = floor(ground.a * 255.0 + 0.5);
	if (code < 200.0) {
		vec2 at = floor(UV * vec2(textureSize(TEXTURE, 0)));
		float time = floor(ticks / 6.0);
		float tone;
		if (code >= 140.0) {
			tone = waterfall(at, code - 140.0, time);
		} else {
			float shore = floor((code - 1.0) / 4.0);
			tone = river(at, shore, time) - mod(code - 1.0, 4.0) * 0.5;
		}
		ground.rgb = tone_color(floor(tone + 0.5));
	}
	COLOR = vec4(ground.rgb, 1.0);
}
