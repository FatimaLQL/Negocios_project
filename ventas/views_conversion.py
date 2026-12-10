from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Cotizacion, MetodoPago
from .servicios import ErrorDeVenta, registrar_venta


def _es_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


def _renglones(cotizacion):
    renglones = []
    for d in cotizacion.detalles.select_related('producto', 'servicio'):
        nombre = d.producto.nombre if d.producto_id else d.servicio.nombre
        renglones.append({
            'nombre': nombre, 'cantidad': d.cantidad,
            'precio': d.precio_unitario, 'subtotal': d.cantidad * d.precio_unitario,
        })
    return renglones


@login_required
@require_POST
def cambiar_estado_cotizacion(request, pk):
    cotizacion = get_object_or_404(Cotizacion, pk=pk, negocio=request.user.negocio)
    permitidos = {
        Cotizacion.PENDIENTE: [Cotizacion.ACEPTADA, Cotizacion.RECHAZADA],
        Cotizacion.ACEPTADA: [Cotizacion.RECHAZADA],
    }
    nuevo = request.POST.get('estado')
    if nuevo not in permitidos.get(cotizacion.estado, []):
        messages.error(request, 'Ese cambio de estado no es posible.')
    else:
        cotizacion.estado = nuevo
        cotizacion.save(update_fields=['estado'])
        messages.success(
            request,
            f'Cotización #C{cotizacion.pk} marcada como {cotizacion.get_estado_display().lower()}.')
    return redirect('cotizaciones')


@login_required
def convertir_cotizacion(request, pk):
    negocio = request.user.negocio
    if negocio is None:
        return HttpResponseForbidden('Tu usuario no pertenece a ningún negocio.')

    cotizacion = get_object_or_404(
        Cotizacion.objects.select_related('cliente'),
        pk=pk, negocio=negocio,
        estado__in=[Cotizacion.PENDIENTE, Cotizacion.ACEPTADA])
    if request.method == 'GET' and not _es_ajax(request):
        return redirect('cotizaciones')

    error = ''
    metodo_sel = ''
    monto_texto = ''

    if request.method == 'POST':
        metodo_sel = request.POST.get('metodo_pago', '')
        monto_texto = request.POST.get('monto_recibido', '').strip()

        metodo = MetodoPago.objects.filter(pk=metodo_sel or None).first()
        monto = None
        if metodo is None:
            error = 'Elige un método de pago.'
        elif monto_texto:
            try:
                monto = Decimal(monto_texto)
            except InvalidOperation:
                error = 'El monto recibido no es válido.'
            else:
                if not monto.is_finite() or monto < 0:
                    error = 'El monto recibido no es válido.'
        elif 'efectivo' in metodo.nombre.lower():
            error = 'Captura el monto recibido en efectivo.'

        if not error:
            items = [
                {'producto_id': d.producto_id, 'servicio_id': d.servicio_id,
                 'cantidad': d.cantidad, 'precio': d.precio_unitario}
                for d in cotizacion.detalles.all()
            ]
            try:
                with transaction.atomic():
                    venta = registrar_venta(
                        negocio=negocio, usuario=request.user, metodo_pago=metodo,
                        items=items, cliente=cotizacion.cliente,
                        monto_recibido=monto, cotizacion=cotizacion)
                    cotizacion.estado = Cotizacion.CONVERTIDA
                    cotizacion.save(update_fields=['estado'])
            except ErrorDeVenta as e:
                error = str(e)
            else:
                mensaje = (f'Cotización #C{cotizacion.pk} convertida en la venta '
                           f'#V{venta.folio} por ${venta.total:.2f}.')
                if venta.cambio is not None:
                    mensaje += f' Cambio a devolver: ${venta.cambio:.2f}.'
                messages.success(request, mensaje)
                if _es_ajax(request):
                    return JsonResponse({'ok': True})
                return redirect('cotizaciones')

    return render(request, 'ventas/_convertir_cotizacion.html', {
        'c': cotizacion,
        'renglones': _renglones(cotizacion),
        'metodos': MetodoPago.objects.order_by('nombre'),
        'error': error,
        'metodo_sel': metodo_sel,
        'monto': monto_texto,
    })