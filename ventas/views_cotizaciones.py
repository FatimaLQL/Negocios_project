from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from contactos.models import Cliente
from inventario.models import Producto, Servicio

from .models import Cotizacion, DetalleCotizacion

CLAVE = 'carrito_cotizacion'


def _carrito(request):
    return request.session.setdefault(CLAVE, [])


def _es_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


@login_required
def lista_cotizaciones(request):
    negocio = request.user.negocio
    if negocio is None:
        return HttpResponseForbidden('Tu usuario no pertenece a ningún negocio.')

    todas = Cotizacion.objects.filter(negocio=negocio)
    cotizaciones = (todas.select_related('cliente', 'usuario')
                    .annotate(num_items=Count('detalles')))

    estado = request.GET.get('estado', '')
    if estado not in dict(Cotizacion.ESTADOS):
        estado = ''
    if estado:
        cotizaciones = cotizaciones.filter(estado=estado)

    buscar = request.GET.get('q', '').strip()
    for palabra in buscar.split():
        filtro = (Q(cliente__nombre__icontains=palabra)
                  | Q(cliente__apellido__icontains=palabra))
        numero = palabra.lstrip('#cC')
        if numero.isdigit():
            filtro |= Q(pk=int(numero))
        cotizaciones = cotizaciones.filter(filtro)

    pendientes = todas.filter(estado=Cotizacion.PENDIENTE)
    contexto = {
        'cotizaciones': cotizaciones.order_by('-fecha'),
        'buscar': buscar,
        'estado': estado,
        'total': todas.count(),
        'total_pendientes': pendientes.count(),
        'total_aceptadas': todas.filter(estado=Cotizacion.ACEPTADA).count(),
        'monto_pendiente': pendientes.aggregate(t=Sum('total'))['t'] or 0,
    }
    return render(request, 'ventas/lista_cotizaciones.html', contexto)


@login_required
def nueva_cotizacion(request):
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

    return render(request, 'ventas/nueva_cotizacion.html', {
        'busqueda': busqueda,
        'productos': productos,
        'servicios': servicios,
        'renglones': renglones,
        'total': total,
        'clientes': Cliente.objects.filter(negocio=negocio).order_by('nombre'),
    })


@login_required
@require_POST
def agregar_a_cotizacion(request):
    negocio = request.user.negocio
    if negocio is None:
        return HttpResponseForbidden('Tu usuario no pertenece a ningún negocio.')

    tipo = request.POST.get('tipo')
    if tipo not in ('producto', 'servicio'):
        messages.error(request, 'Tipo de artículo no válido.')
        return redirect('nueva_cotizacion')

    try:
        objeto_id = int(request.POST.get('id'))
        cantidad = Decimal(request.POST.get('cantidad', '1'))
    except (TypeError, ValueError, InvalidOperation):
        messages.error(request, 'Los datos no son válidos.')
        return redirect('nueva_cotizacion')

    if not cantidad.is_finite() or cantidad <= 0:
        messages.error(request, 'La cantidad debe ser mayor que cero.')
        return redirect('nueva_cotizacion')

    modelo = Producto if tipo == 'producto' else Servicio
    if not modelo.objects.filter(pk=objeto_id, negocio=negocio).exists():
        messages.error(request, 'Ese artículo no existe en tu negocio.')
        return redirect('nueva_cotizacion')

    carrito = _carrito(request)
    for item in carrito:
        if item['tipo'] == tipo and item['id'] == objeto_id:
            item['cantidad'] = str(Decimal(item['cantidad']) + cantidad)
            break
    else:
        carrito.append({'tipo': tipo, 'id': objeto_id, 'cantidad': str(cantidad)})

    request.session.modified = True
    return redirect('nueva_cotizacion')


@login_required
@require_POST
def quitar_de_cotizacion(request, indice):
    carrito = _carrito(request)
    if 0 <= indice < len(carrito):
        carrito.pop(indice)
        request.session.modified = True
    return redirect('nueva_cotizacion')


@login_required
@require_POST
def guardar_cotizacion(request):
    negocio = request.user.negocio
    if negocio is None:
        return HttpResponseForbidden('Tu usuario no pertenece a ningún negocio.')

    carrito = _carrito(request)
    if not carrito:
        messages.error(request, 'Agrega al menos un artículo a la cotización.')
        return redirect('nueva_cotizacion')

    cliente = None
    cliente_id = request.POST.get('cliente')
    if cliente_id:
        cliente = Cliente.objects.filter(pk=cliente_id, negocio=negocio).first()
        if cliente is None:
            messages.error(request, 'Ese cliente no existe en tu negocio.')
            return redirect('nueva_cotizacion')

    lineas = []
    total = Decimal('0')
    for item in carrito:
        if item['tipo'] == 'producto':
            objeto = Producto.objects.filter(
                pk=item['id'], negocio=negocio, activo=True).first()
            precio = objeto.precio_venta if objeto else None
        else:
            objeto = Servicio.objects.filter(
                pk=item['id'], negocio=negocio, disponible=True).first()
            precio = objeto.precio if objeto else None
        if objeto is None:
            messages.error(
                request, 'Uno de los artículos ya no está disponible. Quítalo e inténtalo de nuevo.')
            return redirect('nueva_cotizacion')
        cantidad = Decimal(item['cantidad'])
        total += precio * cantidad
        lineas.append((item['tipo'], objeto, cantidad, precio))

    with transaction.atomic():
        cotizacion = Cotizacion.objects.create(
            negocio=negocio, usuario=request.user, cliente=cliente, total=total)
        DetalleCotizacion.objects.bulk_create([
            DetalleCotizacion(
                cotizacion=cotizacion,
                producto=objeto if tipo == 'producto' else None,
                servicio=objeto if tipo == 'servicio' else None,
                cantidad=cantidad, precio_unitario=precio)
            for tipo, objeto, cantidad, precio in lineas
        ])

    request.session[CLAVE] = []
    messages.success(
        request, f'Cotización #C{cotizacion.pk} guardada por ${total:.2f}.')
    return redirect('cotizaciones')


@login_required
def detalle_cotizacion(request, pk):
    cotizacion = get_object_or_404(
        Cotizacion.objects.select_related('cliente', 'usuario'),
        pk=pk, negocio=request.user.negocio)
    if not _es_ajax(request):
        return redirect('cotizaciones')

    renglones = []
    for d in cotizacion.detalles.select_related('producto', 'servicio'):
        nombre = d.producto.nombre if d.producto_id else d.servicio.nombre
        renglones.append({
            'nombre': nombre, 'cantidad': d.cantidad,
            'precio': d.precio_unitario, 'subtotal': d.cantidad * d.precio_unitario,
        })
    return render(request, 'ventas/_detalle_cotizacion.html',
                  {'c': cotizacion, 'renglones': renglones})