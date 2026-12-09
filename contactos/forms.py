from django import forms
from django.core.validators import RegexValidator

from inventario.models import Producto

from .models import Cliente, Proveedor

SOLO_TELEFONO = RegexValidator(
    r'^[0-9+\-\s()]*$', 'Usa solo números, espacios, guiones o paréntesis.')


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
        self.fields['telefono'].validators.append(SOLO_TELEFONO)


class ProveedorForm(forms.ModelForm):
    productos = forms.ModelMultipleChoiceField(
        queryset=Producto.objects.none(), required=False,
        widget=forms.CheckboxSelectMultiple, label='Productos que surte')

    field_order = ['nombre', 'contacto', 'telefono', 'correo', 'direccion', 'productos']

    class Meta:
        model = Proveedor
        fields = ['nombre', 'contacto', 'telefono', 'correo', 'direccion']
        labels = {
            'nombre': 'Nombre o empresa',
            'contacto': 'Persona de contacto',
            'telefono': 'Teléfono',
            'correo': 'Correo electrónico',
            'direccion': 'Dirección',
        }
        widgets = {
            'telefono': forms.TextInput(attrs={'placeholder': '2411234567', 'inputmode': 'tel'}),
            'correo': forms.EmailInput(attrs={'placeholder': 'proveedor@correo.com'}),
            'direccion': forms.TextInput(attrs={'placeholder': 'Calle, número y colonia'}),
        }

    def __init__(self, *args, negocio=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['telefono'].validators.append(SOLO_TELEFONO)
        self.fields['productos'].queryset = (
            Producto.objects.filter(negocio=negocio).order_by('nombre'))
        if self.instance.pk:
            self.initial['productos'] = list(
                self.instance.producto_set.values_list('pk', flat=True))