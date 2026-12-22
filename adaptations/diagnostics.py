"""Mensajes seguros: nunca interpolar contenido del documento o del proveedor."""
from .schemas import validate_diagnostics


def diagnostic_messages(diagnostics):
    validate_diagnostics(diagnostics)
    messages=[]
    for detail in diagnostics:
        parts=detail["path"].split(".")
        prefix="El ejemplo" if "worked_example_visual" in parts else "La propuesta"
        if "items" in parts:
            index=parts.index("items")+1
            if index<len(parts) and parts[index].isdigit():prefix=f"Ejercicio {int(parts[index])+1}"
        if "count" in parts:message="Revisa la cantidad: entre 0 y 64 fichas y hasta 16 en una fila."
        elif "positions" in parts:message="Revisa las celdas: posiciones distintas, dentro de la cuadrícula y con el mismo conteo."
        elif parts[-1]=="frames":message="Revisa la secuencia: entre 2 y 6 etapas, cada una con una figura válida."
        elif any(p in parts for p in ("visual","worked_example_visual","tokens","sequence","image")):
            message="Revisa la figura: cantidad, capacidad de la cuadrícula, posiciones, etapas y descripción."
        elif "visual_assets" in parts or "resource_key" in parts:message="Selecciona una imagen autorizada de este material."
        elif any(p in parts for p in ("solution_pairs","solution_categories","correct_option_id","correct_order")):
            message="Revisa que la solución use los elementos existentes y respete el formato seleccionado."
        elif "hints" in parts:message="Revisa las pistas: hasta tres, de 200 caracteres, sin indicar la respuesta."
        else:message="Revisa el formato, los campos obligatorios y los límites indicados antes de solicitar un reintento."
        rendered=f"{prefix}: {message}"
        if rendered not in messages:messages.append(rendered)
    return messages
