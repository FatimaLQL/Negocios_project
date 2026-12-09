from django import forms
from django.core.validators import MinValueValidator

from .models import Categoria, Servicio


class ServicioForm(forms.ModelForm):
    categoria_nombre = forms.CharField(
        label='Categoría', required=False, max_length=80,
        widget=forms.TextInput(attrs={
            'list': 'lista-categorias',
            'placeholder': 'Escribe o elige una categoría',
            'autocomplete': 'off',
        }))

    field_order = ['nombre', 'categoria_nombre', 'descripcion', 'precio']

    class Meta:
        model = Servicio
        fields = ['nombre', 'descripcion', 'precio']
        labels = {
            'nombre': 'Nombre del servicio',
            'descripcion': 'Descripción',
            'precio': 'Precio',
        }
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, negocio=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.negocio = negocio
        self.categorias = Categoria.objects.filter(negocio=negocio).order_by('nombre')
        self.fields['precio'].validators.append(MinValueValidator(0))
        self.fields['precio'].widget.attrs.update({'min': '0', 'step': '0.01'})
        if self.instance.pk and self.instance.categoria:
            self.initial['categoria_nombre'] = self.instance.categoria.nombre

    def clean_categoria_nombre(self):
        return ' '.join(self.cleaned_data.get('categoria_nombre', '').split())

    def save(self, commit=True):
        servicio = super().save(commit=False)
        nombre = self.cleaned_data.get('categoria_nombre')
        if nombre:
            categoria = Categoria.objects.filter(
                negocio=self.negocio, nombre__iexact=nombre).first()
            if categoria is None:
                categoria = Categoria.objects.create(negocio=self.negocio, nombre=nombre)
            servicio.categoria = categoria
        else:
            servicio.categoria = None
        if commit:
            servicio.save()
        return servicio