from decimal import Decimal

from django.db import transaction

from cuentas.models import Negocio
from inventario.models import MovimientoInventario, Producto, Servicio

from .models import DetalleVenta, Venta


class ErrorDeVenta(Exception):
    """Se usa para avisar que la venta no se puede registrar."""


@transaction.atomic
def registrar_venta(*, negocio, usuario, metodo_pago, items, cliente=None,
                    monto_recibido=None, cotizacion=None):  # NUEVO: cotizacion
    if not items:
        raise ErrorDeVenta('La venta no tiene productos ni servicios.')

    # Bloquea la fila del negocio: así dos ventas a la vez no obtienen el mismo folio
    negocio = Negocio.objects.select_for_update().get(pk=negocio.pk)
    ultima = Venta.objects.filter(negocio=negocio).order_by('-folio').first()
    folio = ultima.folio + 1 if ultima else 1

    total = Decimal('0')
    renglones = []
    salidas = []

    for item in items:
        cantidad = Decimal(str(item['cantidad']))
        if cantidad <= 0:
            raise ErrorDeVenta('La cantidad debe ser mayor que cero.')

        # NUEVO: si el artículo trae un precio (viene de una cotización), se respeta
        precio_pactado = item.get('precio')
        if precio_pactado is not None:
            precio_pactado = Decimal(str(precio_pactado))

        if item.get('producto_id'):
            producto = (
                Producto.objects.select_for_update()
                .filter(pk=item['producto_id'], negocio=negocio, activo=True)
                .first()
            )
            if producto is None:
                raise ErrorDeVenta('Uno de los productos no existe o no está activo.')
            if producto.existencias < cantidad:
                raise ErrorDeVenta(f'No hay existencias suficientes de {producto.nombre}.')

            precio = precio_pactado if precio_pactado is not None else producto.precio_venta
            producto.existencias -= cantidad
            producto.save(update_fields=['existencias'])
            salidas.append((producto, cantidad))
            renglones.append(
                DetalleVenta(producto=producto, cantidad=cantidad, precio_unitario=precio)
            )
            total += precio * cantidad

        else:
            servicio = Servicio.objects.filter(
                pk=item.get('servicio_id'), negocio=negocio, disponible=True
            ).first()
            if servicio is None:
                raise ErrorDeVenta('Uno de los servicios no existe o no está disponible.')

            precio = precio_pactado if precio_pactado is not None else servicio.precio
            renglones.append(
                DetalleVenta(servicio=servicio, cantidad=cantidad, precio_unitario=precio)
            )
            total += precio * cantidad

    cambio = None
    if monto_recibido is not None:
        monto_recibido = Decimal(str(monto_recibido))
        if monto_recibido < total:
            raise ErrorDeVenta('El monto recibido es menor al total.')
        cambio = monto_recibido - total

    venta = Venta.objects.create(
        negocio=negocio, folio=folio, usuario=usuario, cliente=cliente,
        cotizacion=cotizacion,  # NUEVO
        metodo_pago=metodo_pago, total=total, monto_recibido=monto_recibido, cambio=cambio,
    )
    for renglon in renglones:
        renglon.venta = venta
    DetalleVenta.objects.bulk_create(renglones)

    for producto, cantidad in salidas:
        MovimientoInventario.objects.create(
            negocio=negocio, producto=producto, usuario=usuario,
            tipo=MovimientoInventario.SALIDA, cantidad=cantidad, motivo=f'Venta {folio}',
        )

    return venta