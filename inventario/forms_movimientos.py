from decimal import Decimal

from django import forms

UNIDADES_ENTERAS = ('unidad', 'pieza')


class MovimientoForm(forms.Form):
    cantidad = forms.DecimalField(
        label='Cantidad', max_digits=10, decimal_places=2,
        min_value=Decimal('0.01'),
        widget=forms.NumberInput(attrs={'autocomplete': 'off'}))
    motivo = forms.CharField(
        label='Motivo', max_length=200, required=False,
        widget=forms.TextInput(attrs={'autocomplete': 'off'}))

    def __init__(self, *args, tipo, producto, **kwargs):
        super().__init__(*args, **kwargs)
        self.tipo = tipo
        self.producto = producto
        self.entero = producto.unidad_venta.lower() in UNIDADES_ENTERAS

        if self.entero:
            self.fields['cantidad'].widget.attrs.update({'min': '1', 'step': '1'})

        if tipo == 'salida':
            self.fields['motivo'].required = True
            self.fields['motivo'].widget.attrs['placeholder'] = 'Merma, caducado, ajuste...'
        else:
            self.fields['motivo'].widget.attrs['placeholder'] = 'Compra a proveedor, devolución...'

    def clean_cantidad(self):
        cantidad = self.cleaned_data['cantidad']
        if self.entero and cantidad != cantidad.to_integral_value():
            raise forms.ValidationError('Este producto se cuenta en piezas enteras.')
        if self.tipo == 'salida' and cantidad > self.producto.existencias:
            raise forms.ValidationError(
                f'Solo hay {self.producto.existencias:.2f} en existencias.')
        return cantidad