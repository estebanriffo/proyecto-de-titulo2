from django import forms


class CourseChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        if not obj.eligible_count:
            return f"{obj.name}: curso vacío, todavía no habilita alumnos"
        label = "alumno habilitado" if obj.eligible_count == 1 else "alumnos habilitados"
        return f"{obj.name}: {obj.eligible_count} {label}"


class CourseForm(forms.Form):
    name = forms.CharField(label="Nombre del curso", max_length=100)
    description = forms.CharField(label="Descripción", required=False, max_length=300, widget=forms.Textarea(attrs={"rows": 3}))
    revision = forms.IntegerField(min_value=1, required=False, widget=forms.HiddenInput)

    def clean(self):
        data = super().clean()
        for key in ("name", "description"):
            if any(c in data.get(key, "") for c in "<>"):
                self.add_error(key, "Escribe texto sin etiquetas HTML.")
        return data


class SearchForm(forms.Form):
    email = forms.EmailField(label="Correo completo del alumno", max_length=254,
        help_text="Busca una cuenta estudiantil ya registrada y verificada. Buscar no incorpora ni envía una invitación.")


class ActionForm(forms.Form):
    revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    confirm = forms.BooleanField(label="Confirmo este cambio y los accesos afectados.")
    student_id = forms.IntegerField(min_value=1, required=False, widget=forms.HiddenInput)
    activity_id = forms.UUIDField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, action, **kwargs):
        self.action = action
        super().__init__(*args, **kwargs)

    def clean(self):
        data = super().clean()
        if self.action in {"add_student", "remove_student"} and not data.get("student_id"):
            self.add_error(None, "Selecciona un alumno habilitado.")
        if self.action in {"assign_activity", "unassign_activity"} and not data.get("activity_id"):
            self.add_error(None, "Selecciona una actividad publicada.")
        return data
