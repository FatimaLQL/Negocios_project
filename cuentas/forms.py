from django import forms
from django.contrib.auth.password_validation import validate_password
from .models import Giro, Usuario


class RegistroNegocioForm(forms.Form):
    nombre_negocio = forms.CharField(max_length=120)
    giro = forms.ModelChoiceField(
        queryset=Giro.objects.all(), required=False,
        empty_label='Selecciona el tipo de negocio')
    telefono = forms.CharField(max_length=20, required=False)
    nombre = forms.CharField(max_length=150)
    email = forms.EmailField()
    password1 = forms.CharField(widget=forms.PasswordInput)
    password2 = forms.CharField(widget=forms.PasswordInput)

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if Usuario.objects.filter(email__iexact=email).exists() or \
           Usuario.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError('Ya existe una cuenta con ese correo.')
        return email

    def clean(self):
        datos = super().clean()
        p1, p2 = datos.get('password1'), datos.get('password2')
        if p1 and p2:
            if p1 != p2:
                self.add_error('password2', 'Las contraseñas no coinciden.')
            else:
                try:
                    validate_password(p1)
                except forms.ValidationError as e:
                    self.add_error('password1', e)
        return datos