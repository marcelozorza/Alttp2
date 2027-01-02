class_name OptionsRows
## As linhas das opções: os volumes, o teclado e Voltar. Na pausa, o botão Opções as põe no lugar
## dos outros, igual no mundo, na casa e ao lado do mapa da dungeon, onde tudo junto apertava a
## legenda até uma linha encostar na outra (Marcelo mandou fazer os pontos da lista em
## 2027-01-01). No título, elas têm uma tela (ui/options_screen.gd).

const TEXT := "Opções"
const BACK := "Voltar"


## As linhas, de cima para baixo. back volta aos botões de sempre.
static func make(back: Callable, width := 0.0) -> Array[Button]:
	var rows := VolumeRow.both()
	rows.append(KeysButton.make())
	rows.append(MenuKit.button(BACK, back, true))
	for row: Button in rows:
		row.custom_minimum_size.x = width
	return rows
