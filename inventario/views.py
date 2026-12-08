from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ProductoForm
from .models import MovimientoInventario, Producto


def _es_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


@login_required
def lista_productos(request):
    todos = Producto.objects.filter(negocio=request.user.negocio)
    activos = todos.filter(activo=True)

    buscar = request.GET.get('q', '').strip()
    productos = activos.select_related('categoria')
    if buscar:
        productos = productos.filter(
            Q(codigo__icontains=buscar) | Q(nombre__icontains=buscar)
        )

    contexto = {
        'productos': productos.order_by('nombre'),
        'buscar': buscar,
        'total': todos.count(),
        'total_activos': activos.count(),
        'total_stock_bajo': activos.filter(existencias__lt=F('stock_minimo')).count(),
        'total_desactivados': todos.filter(activo=False).count(),
    }
    return render(request, 'inventario/lista_productos.html', contexto)


@login_required
def nuevo_producto(request):
    negocio = request.user.negocio
    if request.method == 'POST':
        form = ProductoForm(request.POST, negocio=negocio)
        if form.is_valid():
            with transaction.atomic():
                producto = form.save(commit=False)
                producto.negocio = negocio
                producto.save()
                if producto.existencias > 0:
                    MovimientoInventario.objects.create(
                        negocio=negocio, producto=producto, usuario=request.user,
                        tipo=MovimientoInventario.ENTRADA,
                        cantidad=producto.existencias, motivo='Inventario inicial')
            messages.success(request, 'Producto agregado correctamente.')
            if _es_ajax(request):
                return JsonResponse({'ok': True})
            return redirect('productos')
    else:
        form = ProductoForm(negocio=negocio)

    plantilla = ('inventario/_form_producto.html' if _es_ajax(request)
                 else 'inventario/form_producto.html')
    return render(request, plantilla, {'form': form, 'titulo': 'Nuevo producto'})


@login_required
def editar_producto(request, pk):
    negocio = request.user.negocio
    producto = get_object_or_404(Producto, pk=pk, negocio=negocio)
    if request.method == 'POST':
        form = ProductoForm(request.POST, instance=producto, negocio=negocio)
        if form.is_valid():
            form.save()
            messages.success(request, 'Producto actualizado correctamente.')
            if _es_ajax(request):
                return JsonResponse({'ok': True})
            return redirect('productos')
    else:
        form = ProductoForm(instance=producto, negocio=negocio)

    plantilla = ('inventario/_form_producto.html' if _es_ajax(request)
                 else 'inventario/form_producto.html')
    return render(request, plantilla, {'form': form, 'titulo': 'Editar producto'})


@login_required
def desactivar_producto(request, pk):
    producto = get_object_or_404(
        Producto, pk=pk, negocio=request.user.negocio, activo=True)
    if request.method == 'POST':
        producto.activo = False
        producto.save(update_fields=['activo'])
        messages.success(request, f'Producto «{producto.nombre}» desactivado.')
        if _es_ajax(request):
            return JsonResponse({'ok': True})
        return redirect('productos')
    if not _es_ajax(request):
        return redirect('productos')
    return render(request, 'inventario/_confirmar_desactivar.html',
                  {'producto': producto})


@login_required
def productos_desactivados(request):
    productos = (Producto.objects
                 .filter(negocio=request.user.negocio, activo=False)
                 .select_related('categoria').order_by('nombre'))
    return render(request, 'inventario/productos_desactivados.html',
                  {'productos': productos})


@login_required
def reactivar_producto(request, pk):
    producto = get_object_or_404(
        Producto, pk=pk, negocio=request.user.negocio, activo=False)
    if request.method == 'POST':
        producto.activo = True
        producto.save(update_fields=['activo'])
        messages.success(request, f'Producto «{producto.nombre}» reactivado.')
    return redirect('productos_desactivados')