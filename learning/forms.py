from django import forms


class ReviewAnalysisForm(forms.Form):
    revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    confirmed = forms.BooleanField(label="He revisado la interpretación, sus evidencias y limitaciones.")


class RetryAnalysisForm(forms.Form):
    revision = forms.IntegerField(min_value=1, widget=forms.HiddenInput)
    request_key = forms.UUIDField(widget=forms.HiddenInput)
    confirmed = forms.BooleanField(label="Solicitar otro análisis; puede generar consumo adicional.")
