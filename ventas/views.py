from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from contactos.models import Cliente
from inventario.models import Producto, Servicio

from .models import DetalleVenta, MetodoPago, Venta
from .servicios import ErrorDeVenta, registrar_venta


def _carrito(request):
    return request.session.setdefault('carrito', [])


@login_required
def nueva_venta(request):
    negocio = request.user.negocio
    if negocio is None:
        return HttpResponseForbidden('Tu usuario no pertenece a ningún negocio.')

    busqueda = request.GET.get('q', '').strip()
    productos = Producto.objects.filter(negocio=negocio, activo=True).order_by('nombre')
    servicios = Servicio.objects.filter(negocio=negocio, disponible=True).order_by('nombre')
    if busqueda:
        productos = productos.filter(nombre__icontains=busqueda)
        servicios = servicios.filter(nombre__icontains=busqueda)

    renglones = []
    total = Decimal('0')
    for indice, item in enumerate(_carrito(request)):
        modelo = Producto if item['tipo'] == 'producto' else Servicio
        objeto = modelo.objects.filter(pk=item['id'], negocio=negocio).first()
        if objeto is None:
            continue
        cantidad = Decimal(item['cantidad'])
        precio = objeto.precio_venta if item['tipo'] == 'producto' else objeto.precio
        subtotal = precio * cantidad
        total += subtotal
        renglones.append({
            'indice': indice, 'nombre': objeto.nombre, 'cantidad': cantidad,
            'precio': precio, 'subtotal': subtotal,
        })

    ventas_hoy = Venta.objects.filter(
        negocio=negocio, estado=Venta.COMPLETADA, fecha__date=timezone.localdate())
    vendido_hoy = ventas_hoy.aggregate(t=Sum('total'))['t'] or 0
    productos_vendidos = DetalleVenta.objects.filter(
        venta__in=ventas_hoy, producto__isnull=False
    ).aggregate(c=Sum('cantidad'))['c'] or 0

    return render(request, 'ventas/nueva_venta.html', {
        'busqueda': busqueda,
        'productos': productos,
        'servicios': servicios,
        'renglones': renglones,
        'total': total,
        'vendido_hoy': vendido_hoy,
        'num_ventas_hoy': ventas_hoy.count(),
        'productos_vendidos': productos_vendidos,
        'clientes': Cliente.objects.filter(negocio=negocio).order_by('nombre'),
        'metodos': MetodoPago.objects.order_by('nombre'),
    })


@login_required
@require_POST
def agregar_al_carrito(request):
    negocio = request.user.negocio
    if negocio is None:
        return HttpResponseForbidden('Tu usuario no pertenece a ningún negocio.')

    tipo = request.POST.get('tipo')
    if tipo not in ('producto', 'servicio'):
        messages.error(request, 'Tipo de artículo no válido.')
        return redirect('nueva_venta')

    try:
        objeto_id = int(request.POST.get('id'))
        cantidad = Decimal(request.POST.get('cantidad', '1'))
    except (TypeError, ValueError, InvalidOperation):
        messages.error(request, 'Los datos no son válidos.')
        return redirect('nueva_venta')

    if not cantidad.is_finite() or cantidad <= 0:
        messages.error(request, 'La cantidad debe ser mayor que cero.')
        return redirect('nueva_venta')

    modelo = Producto if tipo == 'producto' else Servicio
    if not modelo.objects.filter(pk=objeto_id, negocio=negocio).exists():
        messages.error(request, 'Ese artículo no existe en tu negocio.')
        return redirect('nueva_venta')

    carrito = _carrito(request)
    for item in carrito:
        if item['tipo'] == tipo and item['id'] == objeto_id:
            item['cantidad'] = str(Decimal(item['cantidad']) + cantidad)
            break
    else:
        carrito.append({'tipo': tipo, 'id': objeto_id, 'cantidad': str(cantidad)})

    request.session.modified = True
    return redirect('nueva_venta')


@login_required
@require_POST
def quitar_del_carrito(request, indice):
    carrito = _carrito(request)
    if 0 <= indice < len(carrito):
        carrito.pop(indice)
        request.session.modified = True
    return redirect('nueva_venta')


@login_required
@require_POST
def cobrar_venta(request):
    negocio = request.user.negocio
    if negocio is None:
        return HttpResponseForbidden('Tu usuario no pertenece a ningún negocio.')

    items = []
    for item in _carrito(request):
        clave = 'producto_id' if item['tipo'] == 'producto' else 'servicio_id'
        items.append({clave: item['id'], 'cantidad': item['cantidad']})
    if not items:
        messages.error(request, 'Agrega al menos un artículo antes de cobrar.')
        return redirect('nueva_venta')

    metodo = MetodoPago.objects.filter(pk=request.POST.get('metodo_pago') or None).first()
    if metodo is None:
        messages.error(request, 'Elige un método de pago.')
        return redirect('nueva_venta')

    cliente = None
    cliente_id = request.POST.get('cliente')
    if cliente_id:
        cliente = Cliente.objects.filter(pk=cliente_id, negocio=negocio).first()
        if cliente is None:
            messages.error(request, 'Ese cliente no existe en tu negocio.')
            return redirect('nueva_venta')

    monto = None
    texto_monto = request.POST.get('monto_recibido', '').strip()
    if texto_monto:
        try:
            monto = Decimal(texto_monto)
        except InvalidOperation:
            messages.error(request, 'El monto recibido no es válido.')
            return redirect('nueva_venta')
        if not monto.is_finite() or monto < 0:
            messages.error(request, 'El monto recibido no es válido.')
            return redirect('nueva_venta')
    elif 'efectivo' in metodo.nombre.lower():
        messages.error(request, 'Captura el monto recibido en efectivo.')
        return redirect('nueva_venta')

    try:
        venta = registrar_venta(
            negocio=negocio, usuario=request.user, metodo_pago=metodo,
            items=items, cliente=cliente, monto_recibido=monto)
    except ErrorDeVenta as error:
        messages.error(request, str(error))
        return redirect('nueva_venta')

    request.session['carrito'] = []
    mensaje = f'Venta #V{venta.folio} registrada por ${venta.total:.2f}.'
    if venta.cambio is not None:
        mensaje += f' Cambio a devolver: ${venta.cambio:.2f}.'
    messages.success(request, mensaje)
    return redirect('nueva_venta')