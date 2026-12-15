from django import forms

from .images import normalize_image
from .models import SupportSubmission


class ContactForm(forms.Form):
    category = forms.ChoiceField(label="Tema del mensaje", choices=[("", "Elige un tema"), *SupportSubmission.Category.choices])
    message = forms.CharField(label="Tu mensaje", min_length=10, max_length=3000,
        help_text="Explica en qué página estabas, qué intentaste hacer y qué ocurrió.",
        widget=forms.Textarea(attrs={"rows": 7}))
    image = forms.FileField(label="Imagen del problema", required=False,
        help_text="Una imagen PNG, JPG o WebP de hasta 5 MiB y 16 megapíxeles. Retira datos de otras personas.",
        widget=forms.ClearableFileInput(attrs={"accept": "image/png,image/jpeg,image/webp"}))
    request_token = forms.CharField(widget=forms.HiddenInput, max_length=500)

    def clean_image(self):
        files = self.files.getlist("image") if hasattr(self.files, "getlist") else ([self.files["image"]] if self.files.get("image") else [])
        if len(files) > 1 or set(self.files) - {"image"}:
            raise forms.ValidationError("Solo puedes adjuntar una imagen.")
        upload = self.cleaned_data.get("image")
        return normalize_image(upload) if upload else None
