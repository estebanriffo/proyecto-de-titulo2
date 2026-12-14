"""Formularios docentes sobre la estructura validada; los identificadores son internos."""
from copy import deepcopy

from django import forms
from django.core.exceptions import ValidationError

from .forms import SUPPORT_LABELS
from .schemas import SUPPORT_KEYS, validate_activity_content


class DraftEditorForm(forms.Form):
    revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    title = forms.CharField(label="Título", max_length=100)
    description = forms.CharField(label="Descripción", max_length=300, required=False, widget=forms.Textarea(attrs={"rows": 2}))
    learning_objective = forms.CharField(label="Objetivo de aprendizaje de la propuesta", max_length=1000, widget=forms.Textarea(attrs={"rows": 3}))
    educational_level = forms.CharField(label="Nivel educativo", max_length=120)
    instructions = forms.CharField(label="Instrucciones generales", max_length=600, widget=forms.Textarea(attrs={"rows": 3}))
    worked_example = forms.CharField(label="Ejemplo resuelto con elementos distintos de los ejercicios", max_length=600, required=False, widget=forms.Textarea(attrs={"rows": 3}))
    supports = forms.MultipleChoiceField(label="Apoyos", choices=[(key, SUPPORT_LABELS[key]) for key in SUPPORT_KEYS], required=False, widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, draft, **kwargs):
        self.original = deepcopy(draft.content)
        self.draft=draft
        initial = {key: draft.content[key] for key in ("title", "description", "learning_objective", "instructions", "worked_example")}
        initial.update(revision=draft.revision, educational_level=draft.educational_level,
            supports=[key for key, value in draft.supports.items() if value])
        super().__init__(*args, initial=initial, **kwargs)
        self.top_fields = [self[key] for key in self.fields if key != "revision"]
        self.sections = []
        self.visual_fields={}
        from .visual_fields import VisualField
        self.fields["worked_example_visual"]=VisualField(label="Representación del ejemplo",required=False,initial=self.original.get("worked_example_visual"))
        self.top_fields.append(self["worked_example_visual"])
        for index, item in enumerate(self.original["items"]):
            names = []
            kind = self.original["activity_type"]
            def add(suffix, field, value):
                name = f"item_{index}_{suffix}"
                field.initial = value
                self.fields[name] = field
                names.append(name)
            add("prompt", self.text("Consigna del ejercicio", 600), item["prompt"])
            add("visual",VisualField(label="Figura de la consigna",required=False),item.get("visual"))
            for collection in ("left", "right", "elements", "categories", "options"):
                labels = {"left": "Elemento para relacionar", "right": "Destino de relación", "elements": "Elemento", "categories": "Categoría", "options": "Opción"}
                for position, element in enumerate(item.get(collection, [])):
                    field = self.text(f"{labels[collection]} {position + 1}", 120, rows=1)
                    if collection == {"relacionar": "right", "clasificar": "categories", "elegir": "options", "ordenar": "elements"}[kind]:
                        field.widget.attrs["data-solution-label"] = element["id"]
                    add(f"{collection}_{position}", field, element["label"])
                    add(f"{collection}_{position}_visual",VisualField(label=f"Figura de {labels[collection].lower()} {position+1}",required=False),element.get("visual"))
            if kind in ("relacionar", "clasificar"):
                elements = item["left"] if kind == "relacionar" else item["elements"]
                targets = item["right"] if kind == "relacionar" else item["categories"]
                solutions = item["solution_pairs"] if kind == "relacionar" else item["solution_categories"]
                source_key, target_key = ("left_id", "right_id") if kind == "relacionar" else ("element_id", "category_id")
                answers = {pair[source_key]: pair[target_key] for pair in solutions}
                for position, element in enumerate(elements):
                    add(f"solution_{position}", forms.ChoiceField(label=f"Solución del elemento {position + 1}", choices=[(target["id"], target["label"]) for target in targets]), answers[element["id"]])
            elif kind == "elegir":
                add("solution", forms.ChoiceField(label="Opción correcta", choices=[(option["id"], option["label"]) for option in item["options"]]), item["correct_option_id"])
            else:
                for position, identifier in enumerate(item["correct_order"]):
                    add(f"solution_{position}", forms.ChoiceField(label=f"Solución: posición {position + 1}", choices=[(element["id"], element["label"]) for element in item["elements"]]), identifier)
            for position in range(3):
                add(f"hint_{position}", self.text(f"Pista {position + 1}", 200, required=False), item["hints"][position] if position < len(item["hints"]) else "")
            add("feedback_correct", self.text("Mensaje al acertar", 600), item["feedback_correct"])
            add("feedback_incorrect", self.text("Orientación al volver a intentar", 600), item["feedback_incorrect"])
            self.sections.append({"number": index + 1, "fields": [self[name] for name in names]})

    @staticmethod
    def text(label, limit, *, required=True, rows=2):
        return forms.CharField(label=label, max_length=limit, required=required,
            widget=forms.Textarea(attrs={"rows": rows}) if rows > 1 else forms.TextInput())

    def clean(self):
        cleaned = super().clean()
        if self.errors:
            return cleaned
        content = deepcopy(self.original)
        has_visual=bool(cleaned.get("worked_example_visual"))
        for key in ("title", "description", "learning_objective", "instructions", "worked_example"):
            content[key] = cleaned[key]
        content["supports"] = {key: key in cleaned["supports"] for key in SUPPORT_KEYS}
        for index, item in enumerate(content["items"]):
            get = lambda suffix: cleaned[f"item_{index}_{suffix}"]
            for key in ("prompt", "feedback_correct", "feedback_incorrect"):
                item[key] = get(key)
            item["visual"]=get("visual")
            has_visual=has_visual or bool(item["visual"])
            item["hints"] = [value for position in range(3) if (value := get(f"hint_{position}"))]
            for collection in ("left", "right", "elements", "categories", "options"):
                for position, element in enumerate(item.get(collection, [])):
                    element["label"] = get(f"{collection}_{position}")
                    element["visual"] = get(f"{collection}_{position}_visual")
                    has_visual=has_visual or bool(element["visual"])
            kind = content["activity_type"]
            if kind in ("relacionar", "clasificar"):
                collection, solution_key, source_key, target_key = (("left", "solution_pairs", "left_id", "right_id") if kind == "relacionar"
                    else ("elements", "solution_categories", "element_id", "category_id"))
                item[solution_key] = [{source_key: element["id"], target_key: get(f"solution_{position}")} for position, element in enumerate(item[collection])]
            elif kind == "elegir":
                item["correct_option_id"] = get("solution")
            else:
                item["correct_order"] = [get(f"solution_{position}") for position in range(len(item["elements"]))]
        try:
            if has_visual or self.original["schema_version"]==2:
                content.update(schema_version=2,worked_example_visual=cleaned.get("worked_example_visual"))
                from .services.visual_assets import resolve_content_assets
                content,_=resolve_content_assets(self.draft,content)
            else:
                for item in content["items"]:
                    item.pop("visual",None)
                    for collection in ("left","right","elements","categories","options"):
                        for element in item.get(collection,[]):element.pop("visual",None)
            cleaned["content"] = validate_activity_content(content)
        except ValidationError as error:
            raise forms.ValidationError(error.messages) from None
        return cleaned
