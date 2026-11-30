from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from inventario.models import Producto, Servicio


def _carrito(request):
    return request.session.setdefault('carrito', [])


@login_required
def nueva_venta(request):
    negocio = request.user.negocio
    if negocio is None:
        return HttpResponseForbidden('Tu usuario no pertenece a ningún negocio.')

    busqueda = request.GET.get('q', '').strip()
    productos = Producto.objects.filter(negocio=negocio, activo=True)
    servicios = Servicio.objects.filter(negocio=negocio, disponible=True)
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

    return render(request, 'ventas/nueva_venta.html', {
        'busqueda': busqueda,
        'productos': productos,
        'servicios': servicios,
        'renglones': renglones,
        'total': total,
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