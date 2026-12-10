from decimal import Decimal

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from cuentas.permisos import solo_administrador

from .forms_movimientos import MovimientoForm
from .models import MovimientoInventario, Producto


def _es_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


@solo_administrador
def inventario(request):
    activos = Producto.objects.filter(negocio=request.user.negocio, activo=True)
    productos = activos.select_related('categoria')

    filtro = request.GET.get('filtro', '')
    if filtro == 'bajo':
        productos = productos.filter(existencias__lt=F('stock_minimo'))
    elif filtro == 'agotado':
        productos = productos.filter(existencias__lte=0)
    else:
        filtro = ''

    buscar = request.GET.get('q', '').strip()
    for palabra in buscar.split():
        productos = productos.filter(
            Q(nombre__icontains=palabra) | Q(codigo__icontains=palabra))

    valor = sum(
        (p.existencias * (p.costo or Decimal('0'))
         for p in activos.only('existencias', 'costo')),
        Decimal('0'))

    contexto = {
        'productos': productos.order_by('nombre'),
        'buscar': buscar,
        'filtro': filtro,
        'total': activos.count(),
        'total_bajo': activos.filter(existencias__lt=F('stock_minimo')).count(),
        'total_agotados': activos.filter(existencias__lte=0).count(),
        'valor_inventario': valor,
    }
    return render(request, 'inventario/lista_inventario.html', contexto)


@solo_administrador
def movimientos(request):
    todos = MovimientoInventario.objects.filter(negocio=request.user.negocio)
    lista = todos.select_related('producto', 'usuario')

    tipo = request.GET.get('tipo', '')
    if tipo in (MovimientoInventario.ENTRADA, MovimientoInventario.SALIDA):
        lista = lista.filter(tipo=tipo)
    else:
        tipo = ''

    buscar = request.GET.get('q', '').strip()
    for palabra in buscar.split():
        lista = lista.filter(
            Q(producto__nombre__icontains=palabra)
            | Q(producto__codigo__icontains=palabra)
            | Q(motivo__icontains=palabra))

    pagina = Paginator(lista.order_by('-fecha', '-pk'), 20).get_page(
        request.GET.get('page'))

    contexto = {
        'pagina': pagina,
        'buscar': buscar,
        'tipo': tipo,
        'total': todos.count(),
        'total_entradas': todos.filter(tipo=MovimientoInventario.ENTRADA).count(),
        'total_salidas': todos.filter(tipo=MovimientoInventario.SALIDA).count(),
    }
    return render(request, 'inventario/lista_movimientos.html', contexto)


@solo_administrador
def nuevo_movimiento(request, pk, tipo):
    if tipo not in (MovimientoInventario.ENTRADA, MovimientoInventario.SALIDA):
        raise Http404
    producto = get_object_or_404(
        Producto, pk=pk, negocio=request.user.negocio, activo=True)
    if request.method == 'GET' and not _es_ajax(request):
        return redirect('inventario')

    if request.method == 'POST':
        form = MovimientoForm(request.POST, tipo=tipo, producto=producto)
        if form.is_valid():
            cantidad = form.cleaned_data['cantidad']
            motivo = form.cleaned_data['motivo']
            if not motivo and tipo == MovimientoInventario.ENTRADA:
                motivo = 'Entrada de mercancía'

            with transaction.atomic():
                actual = Producto.objects.select_for_update().get(pk=producto.pk)
                if tipo == MovimientoInventario.SALIDA and cantidad > actual.existencias:
                    form.add_error(
                        'cantidad', f'Solo hay {actual.existencias:.2f} en existencias.')
                else:
                    if tipo == MovimientoInventario.ENTRADA:
                        actual.existencias += cantidad
                    else:
                        actual.existencias -= cantidad
                    actual.save(update_fields=['existencias'])
                    MovimientoInventario.objects.create(
                        negocio=request.user.negocio, producto=actual,
                        usuario=request.user, tipo=tipo,
                        cantidad=cantidad, motivo=motivo)
                    etiqueta = 'Entrada' if tipo == MovimientoInventario.ENTRADA else 'Salida'
                    messages.success(
                        request,
                        f'{etiqueta} registrada: {cantidad:.2f} {actual.unidad_venta} de '
                        f'«{actual.nombre}». Existencias ahora: {actual.existencias:.2f}.')
                    if _es_ajax(request):
                        return JsonResponse({'ok': True})
                    return redirect('inventario')
    else:
        form = MovimientoForm(tipo=tipo, producto=producto)

    return render(request, 'inventario/_form_movimiento.html', {
        'form': form, 'producto': producto, 'tipo': tipo,
        'titulo': 'Entrada de mercancía' if tipo == 'entrada' else 'Salida de mercancía',
    })