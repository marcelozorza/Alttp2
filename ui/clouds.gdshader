shader_type canvas_item;
// Nuvens do título e da vitória (ui/vista.gd). O desenho guarda na transparência a
// luz que cada ponto tem sozinho (tools/pixel/title.py). A nuvem anda de lado, e a
// lua ou o sol fica onde está, então ela se acende ao passar perto dele.

#include "res://ui/bayer.gdshaderinc"

// As cores, da mais escura à mais clara, em blocos de 3 pixels.
uniform sampler2D tones : filter_nearest;
// Coluna da lua ou do sol, e quanto as nuvens de longe e as de perto já andaram,
// em pixels de arte.
uniform float glow = 480.0;
uniform vec2 drift = vec2(0.0);

const float TONES = 6.0;
// As linhas de cima são das nuvens de longe.
const float SPLIT = 84.0;
// A luz que vai na transparência começa em DARKEST e cobre SPAN tons.
const float DARKEST = -1.0;
const float SPAN = 4.0;
// Até onde a luz de trás chega, quanto ela clareia e quanto a passagem de um tom
// ao outro é pontilhada.
const float REACH = 460.0;
const float GAIN = 1.5;
const float DITHER = 0.8;

void fragment() {
	vec2 size = vec2(textureSize(TEXTURE, 0));
	vec2 at = floor(UV * size);
	float moved = at.y < SPLIT ? drift.x : drift.y;
	vec2 from = vec2(mod(at.x - moved, size.x), at.y);
	float kept = texelFetch(TEXTURE, ivec2(from), 0).a * 255.0;
	float light = DARKEST + (kept - 1.0) / 254.0 * SPAN;
	light += GAIN * clamp(1.0 - abs(at.x - glow) / REACH, 0.0, 1.0);
	float tone = clamp(floor(light + 0.5 + (bayer8(from) - 0.5) * DITHER), 0.0, TONES - 1.0);
	COLOR = vec4(texture(tones, vec2((tone + 0.5) / TONES, 0.5)).rgb, step(0.5, kept));
}
