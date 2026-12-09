from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Q
from django.db.models.deletion import ProtectedError
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ClienteForm, ProveedorForm
from .models import Cliente, Proveedor


def _es_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


# ---------------------------------------------------------------- Clientes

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


# ------------------------------------------------------------- Proveedores

@login_required
def lista_proveedores(request):
    todos = Proveedor.objects.filter(negocio=request.user.negocio)
    proveedores = todos.annotate(num_productos=Count('producto'))

    buscar = request.GET.get('q', '').strip()
    for palabra in buscar.split():
        proveedores = proveedores.filter(
            Q(nombre__icontains=palabra) | Q(contacto__icontains=palabra)
            | Q(telefono__icontains=palabra) | Q(correo__icontains=palabra))

    contexto = {
        'proveedores': proveedores.order_by('-activo', 'nombre'),
        'buscar': buscar,
        'total': todos.count(),
        'total_activos': todos.filter(activo=True).count(),
        'total_inactivos': todos.filter(activo=False).count(),
    }
    return render(request, 'contactos/lista_proveedores.html', contexto)


@login_required
def nuevo_proveedor(request):
    if request.method == 'GET' and not _es_ajax(request):
        return redirect('proveedores')
    negocio = request.user.negocio
    if request.method == 'POST':
        form = ProveedorForm(request.POST, negocio=negocio)
        if form.is_valid():
            with transaction.atomic():
                proveedor = form.save(commit=False)
                proveedor.negocio = negocio
                proveedor.save()
                proveedor.producto_set.set(form.cleaned_data['productos'])
            messages.success(request, 'Proveedor agregado correctamente.')
            if _es_ajax(request):
                return JsonResponse({'ok': True})
            return redirect('proveedores')
    else:
        form = ProveedorForm(negocio=negocio)
    return render(request, 'contactos/_form_proveedor.html',
                  {'form': form, 'titulo': 'Nuevo proveedor'})


@login_required
def editar_proveedor(request, pk):
    negocio = request.user.negocio
    proveedor = get_object_or_404(Proveedor, pk=pk, negocio=negocio)
    if request.method == 'GET' and not _es_ajax(request):
        return redirect('proveedores')
    if request.method == 'POST':
        form = ProveedorForm(request.POST, instance=proveedor, negocio=negocio)
        if form.is_valid():
            with transaction.atomic():
                form.save()
                proveedor.producto_set.set(form.cleaned_data['productos'])
            messages.success(request, 'Proveedor actualizado correctamente.')
            if _es_ajax(request):
                return JsonResponse({'ok': True})
            return redirect('proveedores')
    else:
        form = ProveedorForm(instance=proveedor, negocio=negocio)
    return render(request, 'contactos/_form_proveedor.html',
                  {'form': form, 'titulo': 'Editar proveedor'})


@login_required
def desactivar_proveedor(request, pk):
    proveedor = get_object_or_404(
        Proveedor, pk=pk, negocio=request.user.negocio, activo=True)
    if request.method == 'POST':
        proveedor.activo = False
        proveedor.save(update_fields=['activo'])
        messages.success(request, f'Proveedor «{proveedor.nombre}» desactivado.')
        if _es_ajax(request):
            return JsonResponse({'ok': True})
        return redirect('proveedores')
    if not _es_ajax(request):
        return redirect('proveedores')
    return render(request, 'contactos/_confirmar_desactivar_proveedor.html',
                  {'proveedor': proveedor})


@login_required
@require_POST
def reactivar_proveedor(request, pk):
    proveedor = get_object_or_404(
        Proveedor, pk=pk, negocio=request.user.negocio, activo=False)
    proveedor.activo = True
    proveedor.save(update_fields=['activo'])
    messages.success(request, f'Proveedor «{proveedor.nombre}» reactivado.')
    return redirect('proveedores')