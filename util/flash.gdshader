shader_type canvas_item;
// Clarão: banha o desenho numa cor sem apagar o volume. A luz de cada pixel
// escolhe o tom, da cor cheia e escura na sombra ao quase branco no brilho, e
// o contorno segue escuro. Uma cor escura faz sombra em vez de brilho: cada
// cor do desenho escurece e continua sendo ela mesma. Todos os personagens usam
// o mesmo material, e cada um tem a sua cor, então o desenho segue num lote só.
instance uniform vec4 flash : source_color = vec4(1.0, 1.0, 1.0, 0.0);

void fragment() {
	float top = max(max(flash.r, flash.g), flash.b);
	if (top < 0.5) {
		COLOR.rgb *= mix(vec3(1.0), flash.rgb, flash.a);
	} else if (flash.a > 0.0) {
		float light = dot(COLOR.rgb, vec3(0.3, 0.59, 0.11));
		float tone = 0.15 + 1.6 * sqrt(max(light - 0.1, 0.0));
		float shade = min(tone, 1.0);
		vec3 color = top * shade * pow(flash.rgb / top, vec3(2.4 - 1.4 * shade));
		color = mix(color, vec3(top), 0.5 * clamp(tone - 1.0, 0.0, 0.6));
		COLOR.rgb = mix(COLOR.rgb, color, flash.a);
	}
}
