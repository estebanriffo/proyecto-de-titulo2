extends SceneTree

func _initialize() -> void:
	call_deferred("verify")

func luminance(color: Color) -> float:
	var linear := color.srgb_to_linear()
	return 0.2126 * linear.r + 0.7152 * linear.g + 0.0722 * linear.b

func verify_option_contrast(main: Control) -> bool:
	var option := CheckBox.new()
	main.add_child(option)
	for state in ["normal", "hover", "pressed", "hover_pressed"]:
		var font_key: String = "font_color" if state == "normal" else "font_" + state + "_color"
		var foreground := option.get_theme_color(font_key)
		var surface := option.get_theme_stylebox(state) as StyleBoxFlat
		if surface == null or surface.bg_color.a < 1.0:
			push_error("La opción necesita un fondo opaco: " + state)
			quit(1)
			return false
		var light := maxf(luminance(foreground), luminance(surface.bg_color))
		var dark := minf(luminance(foreground), luminance(surface.bg_color))
		if (light + 0.05) / (dark + 0.05) < 4.5:
			push_error("Contraste insuficiente de la opción: " + state)
			quit(1)
			return false
	option.queue_free()
	return true

func verify() -> void:
	var canvas_script = load("res://tokens_canvas.gd")
	assert(canvas_script != null, "No se pudo compilar el dibujado de fichas")
	var visual_script = load("res://visual.gd")
	assert(visual_script != null, "No se pudo compilar la representación visual")
	var spec := {"kind":"tokens", "count":8, "layout":"positions", "shape":"circle", "rows":3, "columns":3, "fill":"#164F89", "description":"Contorno cuadrado", "positions":[]}
	for row in range(3):
		for column in range(3):
			if row != 1 or column != 1:
				spec.positions.append({"row":row, "column":column})
	var drawing := Control.new()
	drawing.set_script(canvas_script)
	root.add_child(drawing)
	drawing.configure(spec)
	drawing.size = Vector2(300, 300)
	assert(drawing.spec.count == 8 and drawing.spec.positions.size() == 8)
	var visual := VBoxContainer.new()
	visual.set_script(visual_script)
	root.add_child(visual)
	visual.configure({"kind":"sequence", "frames":[{"label":"Figura 1", "visual":spec}, {"label":"Figura 2", "visual":spec}], "description":"Secuencia de prueba"})
	await process_frame
	var main = load("res://main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	var scrolls = main.find_children("*", "ScrollContainer", true, false)
	assert(scrolls.size() == 1 and scrolls[0].follow_focus, "El foco debe permanecer visible al navegar")
	assert(main.theme.get_color("font_color", "CheckBox") == Color.WHITE, "Las opciones deben contrastar con el fondo del botón")
	if not verify_option_contrast(main):
		return
	main.queue_free()
	print("Visuales nativos: compilación, posiciones y secuencia: OK")
	drawing.queue_free()
	visual.queue_free()
	quit()
