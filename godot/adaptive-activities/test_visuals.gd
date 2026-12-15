extends SceneTree

func _initialize() -> void:
	call_deferred("verify")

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
	main.queue_free()
	print("Visuales nativos: compilación, posiciones y secuencia: OK")
	drawing.queue_free()
	visual.queue_free()
	quit()
