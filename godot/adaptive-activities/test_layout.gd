extends SceneTree

var failures := 0

func check(condition: bool, message: String) -> void:
	if not condition:
		failures += 1
		push_error(message)

func _initialize() -> void:
	call_deferred("verify")

func verify() -> void:
	root.gui_embed_subwindows = true
	root.size = Vector2i(320, 568)
	var main = load("res://main.tscn").instantiate()
	root.add_child(main)
	await process_frame
	check(main.get_viewport_rect().size == Vector2(320,568), "El juego no debe reducir una interfaz de 960 px dentro de 320 px")
	var visual = {"kind":"sequence","description":"Secuencia de prueba","frames":[]}
	for i in range(3):
		visual.frames.append({"label":"Figura "+str(i+1),"visual":{"kind":"tokens","count":i+1,"shape":"circle","layout":"row","rows":1,"columns":3,"description":"Grupo de fichas"}})
	var item = {"id":"uno","prompt":"Observa la figura", "visual":visual,"options":[{"id":"a","label":"Primera opción"},{"id":"b","label":"Segunda opción"}]}
	main._render({"title":"Actividad de prueba","activity_type":"elegir","item":item})
	await process_frame
	await process_frame
	for action in main.find_children("*","Button",true,false):
		if action.text == "Comprobar respuesta":
			action.pressed.emit()
	check(main.feedback.text == "Elige una opción antes de comprobar.", "Comprobar sin selección debe mostrar una orientación")
	for i in range(5):
		await process_frame
	var feedback_bottom = main.feedback.get_global_rect().end.y
	var scroll_bottom = main.layout.get_parent().get_global_rect().end.y
	check(feedback_bottom <= scroll_bottom + 1, "El aviso completo debe quedar visible después de ajustar sus líneas")
	var opener: Button
	for button in main.find_children("*","Button",true,false):
		if button.text == "Ampliar figura":
			opener=button
			break
	check(opener != null, "Debe existir la ampliación de la secuencia")
	if opener:
		opener.pressed.emit()
		await process_frame
		await process_frame
		for dialog in root.find_children("*","AcceptDialog",true,false):
			check(dialog.size.x <= 320 and dialog.size.y <= 568, "La figura ampliada no debe superar el recuadro del juego")
			check(dialog.theme == main.theme, "La ampliación debe conservar la tipografía y colores de la actividad")
			var scrolls = dialog.find_children("*","ScrollContainer",true,false)
			check(scrolls.size() == 1 and scrolls[0].follow_focus, "Una secuencia ampliada larga necesita desplazamiento y foco visible")
			if not scrolls.is_empty():
				var key := InputEventKey.new()
				key.pressed = true
				key.keycode = KEY_PAGEDOWN
				dialog.window_input.emit(key)
				await process_frame
				check(scrolls[0].scroll_vertical > 0, "AvPág debe desplazar la secuencia ampliada sin depender del ratón")
			dialog.confirmed.emit()
			await process_frame
		check(root.gui_get_focus_owner() == opener, "Cerrar la ampliación debe devolver el foco a su botón")
	for kind in ["relacionar","clasificar","ordenar"]:
		var content = JSON.parse_string(FileAccess.get_file_as_string("res://examples/"+kind+".json"))
		main._render({"title":content.title,"activity_type":kind,"item":content.items[0]})
		await process_frame
		await process_frame
		check(main.layout.get_combined_minimum_size().x <= 288, "Las filas de "+kind+" deben caber a 320 px sin reducir el texto")
		var focused = root.gui_get_focus_owner()
		check(focused is BaseButton and not focused.disabled, "El foco inicial de "+kind+" debe estar en un control habilitado")
		if kind == "ordenar":
			for action in main.find_children("*", "BaseButton", true, false):
				if action.disabled:
					check(action.focus_mode == Control.FOCUS_NONE, "Tab no debe detenerse en movimientos deshabilitados")
		if kind in ["relacionar","clasificar"]:
			for action in main.find_children("*","Button",true,false):
				if action.text == "Comprobar":
					action.pressed.emit()
					break
			check(main.feedback.text == "Elige un grupo antes de comprobar.", "Una agrupación incompleta debe orientar sin enviar una respuesta")
	main.queue_free()
	await process_frame
	root.size = Vector2i(200,568)
	var narrow = load("res://main.tscn").instantiate()
	root.add_child(narrow)
	await process_frame
	for kind in ["relacionar","clasificar","elegir","ordenar"]:
		var content = JSON.parse_string(FileAccess.get_file_as_string("res://examples/"+kind+".json"))
		narrow._render({"title":content.title,"activity_type":kind,"item":content.items[0]})
		await process_frame
		await process_frame
		check(narrow.layout.get_combined_minimum_size().x <= 168, "El recuadro estrecho de "+kind+" debe mostrar completos los botones")
	var image := Image.create(40,20,false,Image.FORMAT_RGBA8)
	image.fill(Color("#164f89"))
	var bytes := image.save_png_to_buffer()
	var digest := HashingContext.new()
	digest.start(HashingContext.HASH_SHA256)
	digest.update(bytes)
	var record = {"data":Marshalls.raw_to_base64(bytes),"sha256":digest.finish().hex_encode()}
	narrow.visual_resources = {"img_1":record}
	var image_item = {"id":"uno","prompt":"Observa la imagen","options":[{"id":"a","label":"Una opción"}],"visual":{"kind":"image","resource_key":"img_1","description":"Imagen ficticia"}}
	narrow._render({"title":"Imagen de prueba","activity_type":"elegir","item":image_item})
	await process_frame
	await process_frame
	check(narrow.layout.get_child(2).find_children("*","TextureRect",true,false).size() == 1, "La imagen con hash válido debe representarse")
	check(narrow.layout.get_combined_minimum_size().x <= 168, "Una imagen debe adaptarse al recuadro estrecho")
	narrow.visual_resources.img_1.sha256 = "incorrecto"
	narrow._render({"title":"Imagen de prueba","activity_type":"elegir","item":image_item})
	await process_frame
	await process_frame
	check(narrow.layout.get_child(2).find_children("*","TextureRect",true,false).is_empty(), "Una imagen con hash incorrecto no debe representarse")
	check(narrow.layout.get_combined_minimum_size().x <= 168, "El aviso de imagen no disponible también debe ajustarse")
	narrow.queue_free()
	print("LAYOUT_RESULT failures=",failures)
	quit(1 if failures else 0)
