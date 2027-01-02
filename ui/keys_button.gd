class_name KeysButton
## O botão Teclado das opções (ui/options_rows.gd), que abre a tela das teclas
## (ui/keys_screen.gd) por cima delas.


static func make() -> Button:
	var button := MenuKit.button("Teclado", func() -> void: pass, true)
	button.pressed.connect(_press.bind(button))
	return button


static func _press(button: Button) -> void:
	KeysScreen.open(button.get_viewport(), button)
