from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render

from .forms import RegistroNegocioForm
from .models import Negocio, Rol, Usuario


@login_required
def inicio(request):
    return render(request, 'cuentas/inicio.html')


def registro(request):
    if request.method == 'POST':
        form = RegistroNegocioForm(request.POST)
        if form.is_valid():
            d = form.cleaned_data
            with transaction.atomic():
                negocio = Negocio.objects.create(
                    nombre=d['nombre_negocio'], giro=d['giro'],
                    telefono=d['telefono'])
                usuario = Usuario.objects.create_user(
                    username=d['email'], email=d['email'],
                    password=d['password1'], first_name=d['nombre'],
                    negocio=negocio,
                    rol=Rol.objects.get(nombre='Administrador'))
            login(request, usuario)
            return redirect('inicio')
    else:
        form = RegistroNegocioForm()
    return render(request, 'cuentas/registro.html', {'form': form})