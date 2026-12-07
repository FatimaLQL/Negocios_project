from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F, Sum
from django.shortcuts import redirect, render
from django.utils import timezone

from contactos.models import Cliente
from inventario.models import Producto
from ventas.models import Venta

from .forms import RegistroNegocioForm
from .models import Negocio, Rol, Usuario


@login_required
def inicio(request):
    negocio = request.user.negocio
    hoy = timezone.localdate()

    ventas_hoy = Venta.objects.filter(
        negocio=negocio, estado=Venta.COMPLETADA, fecha__date=hoy
    ).aggregate(total=Sum('total'))['total'] or 0

    productos = Producto.objects.filter(negocio=negocio, activo=True)
    stock_bajo = productos.filter(existencias__lt=F('stock_minimo'))

    contexto = {
        'ventas_hoy': ventas_hoy,
        'total_productos': productos.count(),
        'total_clientes': Cliente.objects.filter(negocio=negocio).count(),
        'total_stock_bajo': stock_bajo.count(),
        'alertas': stock_bajo.order_by('nombre')[:5],
        'ventas_recientes': Venta.objects.filter(negocio=negocio)
                                .select_related('cliente').order_by('-fecha')[:5],
    }
    return render(request, 'cuentas/inicio.html', contexto)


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