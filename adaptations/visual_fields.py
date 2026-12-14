import json
from django import forms
from pydantic import ValidationError as SchemaError
from .visual_schemas import VISUAL


class VisualWidget(forms.Widget):
    template_name="adaptations/visual_widget.html"

    def format_value(self,value):
        return json.dumps(value,ensure_ascii=False) if isinstance(value,(dict,list)) or value is None else value

    def render(self,name,value,attrs=None,renderer=None):
        from django.template.loader import render_to_string
        return render_to_string(self.template_name,self.get_context(name,value,attrs))


class VisualField(forms.JSONField):
    widget=VisualWidget

    def to_python(self,value):
        if isinstance(value,str) and len(value.encode())>16384:raise forms.ValidationError("La representación supera 16 KiB.")
        value=super().to_python(value)
        if value is None:return None
        try:return VISUAL.validate_python(value).model_dump(mode="json")
        except SchemaError:raise forms.ValidationError("Revisa cantidad, posiciones, etapas y descripción de la figura.") from None
