shader_type canvas_item;
// Chão do mundo de chegada, com a água viva.
//
// A imagem do chão guarda na transparência onde há água
// (tools/pixel/world/terrain.py): de 1 a 127, água, com um quarto da
// distância da margem vezes 4 mais o quanto escurecer. De 140 a 143, as partes
// da cascata, e de 144 a 199, o poço dela. Tudo é calculado por pixel de arte e
// em passos de tempo curtos, para a água ter o mesmo grão do resto do desenho.
//
// A cor que a água esconde é o que ela reflete da margem de cima, e o preto é
// céu. O reflexo treme linha a linha e some onde a água clareia.

uniform sampler2D ramp : filter_nearest;
// Tick do jogo, para a água parar com ele.
uniform float ticks = 0.0;

const float TONES = 7.0;
// Quanto do reflexo aparece e a cor que a água dá a ele.
const float MIRROR = 0.55;
const vec3 MIRROR_TINT = vec3(0.50, 0.74, 0.92);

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

// A queda, por parte: a água dentro da boca, a crista, os fios que descem e a
// espuma. Véus largos e lentos por baixo, fios estreitos e rápidos por cima.
float waterfall(vec2 at, float part, float time) {
	if (part < 0.5) {
		return noise(vec2(at.x / 9.0, (at.y - time * 0.6) / 1.6)) > 0.66 ? 3.0 : 1.0;
	}
	if (part > 2.5) {
		return noise(vec2(at.x / 3.0, (at.y - time * 1.5) / 2.2)) > 0.36 ? 6.0 : 5.0;
	}
	float column = floor(at.x / 2.0);
	float speed = 6.0 + 3.0 * hash(vec2(column, 1.0));
	float veil = noise(vec2(at.x / 7.0, (at.y - time * 5.0) / 40.0));
	float thread = noise(vec2(column * 2.3, (at.y - time * speed) / 17.0));
	float tone = 3.2 + veil * 1.8 + (thread > 0.62 ? 1.5 : (thread < 0.24 ? -1.0 : 0.0));
	return part < 1.5 ? max(tone, 5.4) : tone;
}

// O poço: espuma que ferve ao pé da queda e ondas que se abrem dela.
float pool(vec2 at, float away, float time) {
	float reach = away / 28.0;
	float boil = 0.6 * noise(vec2(at.x / 6.0, (at.y - time * 0.9) / 3.0)) + 0.4 * noise(at / 2.5 + vec2(time * 0.5, -time * 0.7));
	if (boil > 0.30 + reach * 1.7) {
		return boil > 0.44 + reach * 1.7 ? 6.0 : 5.0;
	}
	float wave = fract(away / 6.0 - time * 0.12 + noise(at / vec2(16.0, 9.0)) * 0.6);
	return wave < 0.26 * (1.15 - reach) ? (reach < 0.4 ? 5.0 : 4.0) : 0.0;
}

void fragment() {
	vec4 ground = texture(TEXTURE, UV);
	float code = floor(ground.a * 255.0 + 0.5);
	if (code < 200.0) {
		vec2 at = floor(UV * vec2(textureSize(TEXTURE, 0)));
		float time = floor(ticks / 6.0);
		float fast = floor(ticks / 3.0) / 2.0;
		float tone;
		if (code > 143.5) {
			float away = floor((code - 144.0) / 2.0);
			tone = max(river(at, mod(code, 2.0) > 0.5 ? 20.0 : 5.0, time), pool(at, away, fast));
		} else if (code > 139.5) {
			tone = waterfall(at, code - 140.0, fast);
		} else {
			float shore = floor((code - 1.0) / 4.0);
			tone = river(at, shore, time) - mod(code - 1.0, 4.0) * 0.5;
		}
		vec3 color = tone_color(floor(tone + 0.5));
		float row = floor(at.y / 2.0);
		float lean = sin(row * 1.9 + time * 0.55) * 1.5 + sin(row * 0.47 - time * 0.33) * 1.3;
		vec4 seen = texelFetch(TEXTURE, ivec2(at + vec2(floor(lean + 0.5), 0.0)), 0);
		if (tone < 3.6 && seen.a < 0.5 && seen.r + seen.g + seen.b > 0.12) {
			color = mix(color, seen.rgb * MIRROR_TINT, MIRROR);
		}
		ground.rgb = color;
	}
	COLOR = vec4(ground.rgb, 1.0);
}
