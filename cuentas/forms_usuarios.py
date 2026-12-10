from django import forms
from django.contrib.auth.password_validation import validate_password
from django.db.models import Q

from .models import Rol, Usuario


class UsuarioForm(forms.ModelForm):
    password1 = forms.CharField(
        required=False, widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}))
    password2 = forms.CharField(
        required=False, widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}))

    field_order = ['first_name', 'last_name', 'email', 'rol', 'password1', 'password2']

    class Meta:
        model = Usuario
        fields = ['first_name', 'last_name', 'email', 'rol']
        labels = {
            'first_name': 'Nombre',
            'last_name': 'Apellido',
            'email': 'Correo electrónico',
            'rol': 'Rol',
        }
        widgets = {
            'email': forms.EmailInput(attrs={'placeholder': 'cajero@correo.com'}),
        }

    def __init__(self, *args, es_propio=False, **kwargs):
        super().__init__(*args, **kwargs)
        self._email_anterior = self.instance.email
        self.fields['first_name'].required = True
        self.fields['rol'].required = True
        self.fields['rol'].queryset = Rol.objects.order_by('nombre')
        self.fields['rol'].empty_label = 'Selecciona un rol'
        if self.instance.pk:
            self.fields['password1'].label = 'Nueva contraseña (opcional)'
            self.fields['password2'].label = 'Confirmar nueva contraseña'
        else:
            self.fields['password1'].label = 'Contraseña *'
            self.fields['password2'].label = 'Confirmar contraseña *'
        if es_propio:
            self.fields['rol'].disabled = True

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        repetido = Usuario.objects.filter(Q(email__iexact=email) | Q(username__iexact=email))
        if self.instance.pk:
            repetido = repetido.exclude(pk=self.instance.pk)
        if repetido.exists():
            raise forms.ValidationError('Ya existe un usuario con ese correo.')
        return email

    def clean(self):
        datos = super().clean()
        p1 = datos.get('password1', '')
        p2 = datos.get('password2', '')
        if not self.instance.pk and not p1:
            self.add_error('password1', 'La contraseña es obligatoria.')
        elif p1 or p2:
            if p1 != p2:
                self.add_error('password2', 'Las contraseñas no coinciden.')
            else:
                try:
                    validate_password(p1)
                except forms.ValidationError as error:
                    self.add_error('password1', error)
        return datos

    def save(self, commit=True):
        usuario = super().save(commit=False)
        correo = self.cleaned_data['email']
        if not usuario.pk or usuario.username == self._email_anterior:
            usuario.username = correo
        if self.cleaned_data.get('password1'):
            usuario.set_password(self.cleaned_data['password1'])
        if commit:
            usuario.save()
        return usuario