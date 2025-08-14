from django import forms
from .models import ShortURL

class ShortenForm(forms.ModelForm):
    custom_alias = forms.CharField(max_length=20, required=False, help_text="Optional custom code (letters/numbers)")

    class Meta:
        model = ShortURL
        fields = ['long_url', 'expires_at']
        widgets = {
            'expires_at': forms.DateInput(attrs={'type': 'date'}),
        }

    def clean_custom_alias(self):
        alias = self.cleaned_data.get('custom_alias')
        if alias and not alias.isalnum():
            raise forms.ValidationError("Custom alias must be alphanumeric")
        if alias and ShortURL.objects.filter(code=alias).exists():
            raise forms.ValidationError("Alias already taken")
        return alias
