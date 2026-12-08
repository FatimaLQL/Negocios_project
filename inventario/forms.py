from django import forms
from django.core.validators import MinValueValidator

from .models import Categoria, Producto


class ProductoForm(forms.ModelForm):
    categoria_nombre = forms.CharField(
        label='Categoría', required=False, max_length=80,
        widget=forms.TextInput(attrs={
            'list': 'lista-categorias',
            'placeholder': 'Escribe o elige una categoría',
            'autocomplete': 'off',
        }))

    field_order = ['codigo', 'nombre', 'categoria_nombre', 'descripcion',
                   'unidad_venta', 'precio_venta', 'costo', 'existencias',
                   'stock_minimo']

    class Meta:
        model = Producto
        fields = ['codigo', 'nombre', 'descripcion', 'unidad_venta',
                  'precio_venta', 'costo', 'existencias', 'stock_minimo']
        labels = {
            'codigo': 'Código',
            'nombre': 'Nombre',
            'descripcion': 'Descripción',
            'unidad_venta': 'Unidad de venta',
            'precio_venta': 'Precio de venta',
            'costo': 'Costo',
            'existencias': 'Existencias iniciales',
            'stock_minimo': 'Stock mínimo',
        }
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 3}),
            'unidad_venta': forms.TextInput(attrs={'placeholder': 'Pieza, Kilogramo, Litro...'}),
        }

    def __init__(self, *args, negocio=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.negocio = negocio
        self.categorias = Categoria.objects.filter(negocio=negocio).order_by('nombre')
        for nombre in ('precio_venta', 'costo', 'existencias', 'stock_minimo'):
            self.fields[nombre].validators.append(MinValueValidator(0))
            self.fields[nombre].widget.attrs.update({'min': '0', 'step': '0.01'})
        if self.instance.pk:
            del self.fields['existencias']
            if self.instance.categoria:
                self.initial['categoria_nombre'] = self.instance.categoria.nombre

    def clean_codigo(self):
        codigo = self.cleaned_data.get('codigo')
        if codigo:
            repetido = Producto.objects.filter(negocio=self.negocio, codigo=codigo)
            if self.instance.pk:
                repetido = repetido.exclude(pk=self.instance.pk)
            if repetido.exists():
                raise forms.ValidationError('Ya tienes un producto con ese código.')
        return codigo

    def clean_categoria_nombre(self):
        return ' '.join(self.cleaned_data.get('categoria_nombre', '').split())

    def save(self, commit=True):
        producto = super().save(commit=False)
        nombre = self.cleaned_data.get('categoria_nombre')
        if nombre:
            categoria = Categoria.objects.filter(
                negocio=self.negocio, nombre__iexact=nombre).first()
            if categoria is None:
                categoria = Categoria.objects.create(negocio=self.negocio, nombre=nombre)
            producto.categoria = categoria
        else:
            producto.categoria = None
        if commit:
            producto.save()
        return producto