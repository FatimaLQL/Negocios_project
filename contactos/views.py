from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import ClienteForm
from .models import Cliente


def _es_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


@login_required
def lista_clientes(request):
    todos = Cliente.objects.filter(negocio=request.user.negocio)
    clientes = todos.annotate(num_compras=Count('venta'))

    buscar = request.GET.get('q', '').strip()
    for palabra in buscar.split():
        clientes = clientes.filter(
            Q(nombre__icontains=palabra) | Q(apellido__icontains=palabra)
            | Q(telefono__icontains=palabra) | Q(correo__icontains=palabra))

    hoy = timezone.localdate()
    contexto = {
        'clientes': clientes.order_by('nombre', 'apellido'),
        'buscar': buscar,
        'total': todos.count(),
        'nuevos_mes': todos.filter(
            creado_en__year=hoy.year, creado_en__month=hoy.month).count(),
    }
    return render(request, 'contactos/lista_clientes.html', contexto)


@login_required
def nuevo_cliente(request):
    if request.method == 'GET' and not _es_ajax(request):
        return redirect('clientes')
    if request.method == 'POST':
        form = ClienteForm(request.POST)
        if form.is_valid():
            cliente = form.save(commit=False)
            cliente.negocio = request.user.negocio
            cliente.save()
            messages.success(request, 'Cliente agregado correctamente.')
            if _es_ajax(request):
                return JsonResponse({'ok': True})
            return redirect('clientes')
    else:
        form = ClienteForm()
    return render(request, 'contactos/_form_cliente.html',
                  {'form': form, 'titulo': 'Nuevo cliente'})


@login_required
def editar_cliente(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk, negocio=request.user.negocio)
    if request.method == 'GET' and not _es_ajax(request):
        return redirect('clientes')
    if request.method == 'POST':
        form = ClienteForm(request.POST, instance=cliente)
        if form.is_valid():
            form.save()
            messages.success(request, 'Cliente actualizado correctamente.')
            if _es_ajax(request):
                return JsonResponse({'ok': True})
            return redirect('clientes')
    else:
        form = ClienteForm(instance=cliente)
    return render(request, 'contactos/_form_cliente.html',
                  {'form': form, 'titulo': 'Editar cliente'})


@login_required
def eliminar_cliente(request, pk):
    cliente = get_object_or_404(Cliente, pk=pk, negocio=request.user.negocio)
    if request.method == 'POST':
        nombre = str(cliente)
        try:
            cliente.delete()
        except ProtectedError:
            messages.error(
                request,
                f'No se puede eliminar a «{nombre}» porque tiene ventas o cotizaciones registradas.')
        else:
            messages.success(request, f'Cliente «{nombre}» eliminado.')
        if _es_ajax(request):
            return JsonResponse({'ok': True})
        return redirect('clientes')
    if not _es_ajax(request):
        return redirect('clientes')
    return render(request, 'contactos/_confirmar_eliminar.html', {'cliente': cliente})