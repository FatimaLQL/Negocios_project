from django import forms
from django.core.validators import RegexValidator

from .models import Cliente


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ['nombre', 'apellido', 'telefono', 'correo', 'direccion']
        labels = {
            'nombre': 'Nombre',
            'apellido': 'Apellido',
            'telefono': 'Teléfono',
            'correo': 'Correo electrónico',
            'direccion': 'Dirección',
        }
        widgets = {
            'telefono': forms.TextInput(attrs={'placeholder': '2411234567', 'inputmode': 'tel'}),
            'correo': forms.EmailInput(attrs={'placeholder': 'cliente@correo.com'}),
            'direccion': forms.TextInput(attrs={'placeholder': 'Calle, número y colonia'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['telefono'].validators.append(
            RegexValidator(r'^[0-9+\-\s()]*$',
                           'Usa solo números, espacios, guiones o paréntesis.'))