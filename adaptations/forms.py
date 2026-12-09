from django import forms

from .models import ActivityAdaptation
from .schemas import SUPPORT_KEYS

SUPPORT_LABELS = {
    "brief_instructions": "Instrucciones breves", "worked_examples": "Ejemplos",
    "graded_hints": "Pistas graduadas", "one_task_per_screen": "Una consigna por pantalla",
    "unlimited_retries": "Repetir sin cronómetro", "optional_read_aloud": "Lectura en voz alta opcional",
}


class SourceUploadForm(forms.Form):
    material = forms.FileField(label="Material educativo", widget=forms.ClearableFileInput(attrs={"accept": ".docx,.zip"}))

    def clean_material(self):
        material = self.cleaned_data["material"]
        limit = 10 * 1024 * 1024 if material.name.lower().endswith(".docx") else 150 * 1024 * 1024
        if not material.name.lower().endswith((".docx", ".zip")) or not 0 < material.size <= limit:
            raise forms.ValidationError("Selecciona un Word .docx de hasta 10 MiB o un ZIP adaptable de hasta 150 MiB.")
        return material


class SourceConfigurationForm(forms.Form):
    request_key = forms.UUIDField(widget=forms.HiddenInput, required=False)
    parent_id = forms.UUIDField(widget=forms.HiddenInput, required=False)
    reviewed_text = forms.CharField(label="Contenido educativo revisado", max_length=30000, widget=forms.Textarea(attrs={"rows": 12}))
    learning_objective = forms.CharField(label="Objetivo de aprendizaje", max_length=1000, widget=forms.Textarea(attrs={"rows": 2}))
    educational_level = forms.CharField(label="Nivel educativo", max_length=120)
    activity_type = forms.ChoiceField(label="Formato de actividad", choices=ActivityAdaptation.ActivityType.choices)
    supports = forms.MultipleChoiceField(label="Apoyos", choices=[(key, SUPPORT_LABELS[key]) for key in SUPPORT_KEYS],
                                         widget=forms.CheckboxSelectMultiple, required=False)


class PublicationPreparationForm(forms.Form):
    revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    image = forms.FileField(label="Portada de la copia", required=False, help_text="PNG, JPEG o WebP de hasta 8 MiB.")
    students = forms.ModelMultipleChoiceField(label="Estudiantes autorizados", queryset=None, widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, draft, **kwargs):
        from django.contrib.auth import get_user_model
        super().__init__(*args, initial={"revision": draft.revision, "students": draft.publication_settings.get("student_ids", [])}, **kwargs)
        self.fields["students"].queryset = get_user_model().objects.filter(is_active=True, groups__name="estudiante",
            emailaddress__primary=True, emailaddress__verified=True).exclude(groups__name__in=["docente", "administrador"]).distinct().order_by("email")

    def clean_image(self):
        from activities.forms import ActivityUploadForm
        image = self.cleaned_data.get("image")
        if image is None:
            return None
        validator = ActivityUploadForm()
        validator.cleaned_data = {"image": image}
        return validator.clean_image()


class PublicationReviewForm(forms.Form):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("auto_id", "review_%s")
        super().__init__(*args, **kwargs)

    revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    clarity = forms.BooleanField(label="Revisé la claridad de las instrucciones y las soluciones.")
    suitability = forms.BooleanField(label="Revisé la pertinencia pedagógica para estos estudiantes.")
    distractions = forms.BooleanField(label="Revisé los distractores, sonidos y animaciones.")
    supports = forms.BooleanField(label="Probé el funcionamiento de los apoyos seleccionados.")
