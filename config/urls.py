from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path

from contactos.views import (
    desactivar_proveedor, editar_cliente, editar_proveedor, eliminar_cliente,
    lista_clientes, lista_proveedores, nuevo_cliente, nuevo_proveedor,
    reactivar_proveedor)
from cuentas.permisos import solo_administrador as solo_admin
from cuentas.views import inicio, registro
from cuentas.views_usuarios import (
    desactivar_usuario, editar_usuario, lista_usuarios, nuevo_usuario,
    reactivar_usuario)
from inventario.views import (
    desactivar_producto, editar_producto, lista_productos, nuevo_producto,
    productos_desactivados, reactivar_producto)
from inventario.views_servicios import (
    desactivar_servicio, editar_servicio, lista_servicios, nuevo_servicio,
    reactivar_servicio)
from ventas import views as ventas_views
from ventas import views_cotizaciones as cot_views
from ventas import views_conversion as conv_views
from inventario import views_inventario as inv_views



urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(template_name='cuentas/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('registro/', registro, name='registro'),
    path('', inicio, name='inicio'),

    # Productos: todos ven la lista, solo el administrador la modifica
    path('productos/', lista_productos, name='productos'),
    path('productos/nuevo/', solo_admin(nuevo_producto), name='nuevo_producto'),
    path('productos/<int:pk>/editar/', solo_admin(editar_producto), name='editar_producto'),
    path('productos/<int:pk>/desactivar/', solo_admin(desactivar_producto), name='desactivar_producto'),
    path('productos/desactivados/', solo_admin(productos_desactivados), name='productos_desactivados'),
    path('productos/<int:pk>/reactivar/', solo_admin(reactivar_producto), name='reactivar_producto'),

    # Punto de venta: ambos roles
    path('ventas/nueva/', ventas_views.nueva_venta, name='nueva_venta'),
    path('ventas/carrito/agregar/', ventas_views.agregar_al_carrito, name='agregar_al_carrito'),
    path('ventas/carrito/quitar/<int:indice>/', ventas_views.quitar_del_carrito, name='quitar_del_carrito'),
    path('ventas/cobrar/', ventas_views.cobrar_venta, name='cobrar_venta'),

    # Clientes: ambos roles, pero eliminar es solo del administrador
    path('clientes/', lista_clientes, name='clientes'),
    path('clientes/nuevo/', nuevo_cliente, name='nuevo_cliente'),
    path('clientes/<int:pk>/editar/', editar_cliente, name='editar_cliente'),
    path('clientes/<int:pk>/eliminar/', solo_admin(eliminar_cliente), name='eliminar_cliente'),

    # Proveedores: solo administrador
    path('proveedores/', solo_admin(lista_proveedores), name='proveedores'),
    path('proveedores/nuevo/', solo_admin(nuevo_proveedor), name='nuevo_proveedor'),
    path('proveedores/<int:pk>/editar/', solo_admin(editar_proveedor), name='editar_proveedor'),
    path('proveedores/<int:pk>/desactivar/', solo_admin(desactivar_proveedor), name='desactivar_proveedor'),
    path('proveedores/<int:pk>/reactivar/', solo_admin(reactivar_proveedor), name='reactivar_proveedor'),

    # Servicios: solo administrador
    path('servicios/', solo_admin(lista_servicios), name='servicios'),
    path('servicios/nuevo/', solo_admin(nuevo_servicio), name='nuevo_servicio'),
    path('servicios/<int:pk>/editar/', solo_admin(editar_servicio), name='editar_servicio'),
    path('servicios/<int:pk>/desactivar/', solo_admin(desactivar_servicio), name='desactivar_servicio'),
    path('servicios/<int:pk>/reactivar/', solo_admin(reactivar_servicio), name='reactivar_servicio'),

    # Usuarios: solo administrador (estas vistas ya traen su propio candado)
    path('usuarios/', lista_usuarios, name='usuarios'),
    path('usuarios/nuevo/', nuevo_usuario, name='nuevo_usuario'),
    path('usuarios/<int:pk>/editar/', editar_usuario, name='editar_usuario'),
    path('usuarios/<int:pk>/desactivar/', desactivar_usuario, name='desactivar_usuario'),
    path('usuarios/<int:pk>/reactivar/', reactivar_usuario, name='reactivar_usuario'),

        # Cotizaciones: ambos roles
    path('cotizaciones/', cot_views.lista_cotizaciones, name='cotizaciones'),
    path('cotizaciones/nueva/', cot_views.nueva_cotizacion, name='nueva_cotizacion'),
    path('cotizaciones/carrito/agregar/', cot_views.agregar_a_cotizacion, name='agregar_a_cotizacion'),
    path('cotizaciones/carrito/quitar/<int:indice>/', cot_views.quitar_de_cotizacion, name='quitar_de_cotizacion'),
    path('cotizaciones/guardar/', cot_views.guardar_cotizacion, name='guardar_cotizacion'),
    path('cotizaciones/<int:pk>/', cot_views.detalle_cotizacion, name='detalle_cotizacion'),
    path('cotizaciones/<int:pk>/estado/', conv_views.cambiar_estado_cotizacion, name='cambiar_estado_cotizacion'),
    path('cotizaciones/<int:pk>/convertir/', conv_views.convertir_cotizacion, name='convertir_cotizacion'),
        #inventario para ambos roles
    path('inventario/', inv_views.inventario, name='inventario'),
    path('inventario/movimientos/', inv_views.movimientos, name='movimientos_inventario'),
    path('inventario/<int:pk>/entrada/', inv_views.nuevo_movimiento, {'tipo': 'entrada'}, name='entrada_inventario'),
    path('inventario/<int:pk>/salida/', inv_views.nuevo_movimiento, {'tipo': 'salida'}, name='salida_inventario'),
]