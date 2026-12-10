"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from inventario.views import (
    desactivar_producto, editar_producto, lista_productos, nuevo_producto,
    productos_desactivados, reactivar_producto)
from ventas import views as ventas_views
from cuentas.views import inicio, registro
from contactos.views import (
    desactivar_proveedor, editar_cliente, editar_proveedor, eliminar_cliente,
    lista_clientes, lista_proveedores, nuevo_cliente, nuevo_proveedor,
    reactivar_proveedor)
from inventario.views_servicios import (
    desactivar_servicio, editar_servicio, lista_servicios, nuevo_servicio,
    reactivar_servicio)
from cuentas.views_usuarios import (
    desactivar_usuario, editar_usuario, lista_usuarios, nuevo_usuario,
    reactivar_usuario)


from cuentas.views import inicio

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(template_name='cuentas/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('', inicio, name='inicio'),
        path('productos/', lista_productos, name='productos'),
            path('ventas/nueva/', ventas_views.nueva_venta, name='nueva_venta'),
    path('ventas/carrito/agregar/', ventas_views.agregar_al_carrito, name='agregar_al_carrito'),
    path('ventas/carrito/quitar/<int:indice>/', ventas_views.quitar_del_carrito, name='quitar_del_carrito'),
    path('registro/', registro, name='registro'),
    path('productos/nuevo/', nuevo_producto, name='nuevo_producto'),
    path('productos/<int:pk>/editar/', editar_producto, name='editar_producto'),
    path('productos/<int:pk>/desactivar/', desactivar_producto, name='desactivar_producto'),
    path('productos/desactivados/', productos_desactivados, name='productos_desactivados'),
    path('productos/<int:pk>/reactivar/', reactivar_producto, name='reactivar_producto'),
    path('ventas/cobrar/', ventas_views.cobrar_venta, name='cobrar_venta'),
    path('clientes/', lista_clientes, name='clientes'),
    path('clientes/nuevo/', nuevo_cliente, name='nuevo_cliente'),
    path('clientes/<int:pk>/editar/', editar_cliente, name='editar_cliente'),
    path('clientes/<int:pk>/eliminar/', eliminar_cliente, name='eliminar_cliente'),
        path('proveedores/', lista_proveedores, name='proveedores'),
    path('proveedores/nuevo/', nuevo_proveedor, name='nuevo_proveedor'),
    path('proveedores/<int:pk>/editar/', editar_proveedor, name='editar_proveedor'),
    path('proveedores/<int:pk>/desactivar/', desactivar_proveedor, name='desactivar_proveedor'),
    path('proveedores/<int:pk>/reactivar/', reactivar_proveedor, name='reactivar_proveedor'),    path('servicios/', lista_servicios, name='servicios'),
    path('servicios/nuevo/', nuevo_servicio, name='nuevo_servicio'),
    path('servicios/<int:pk>/editar/', editar_servicio, name='editar_servicio'),
    path('servicios/<int:pk>/desactivar/', desactivar_servicio, name='desactivar_servicio'),
    path('servicios/<int:pk>/reactivar/', reactivar_servicio, name='reactivar_servicio'),
        path('usuarios/', lista_usuarios, name='usuarios'),
    path('usuarios/nuevo/', nuevo_usuario, name='nuevo_usuario'),
    path('usuarios/<int:pk>/editar/', editar_usuario, name='editar_usuario'),
    path('usuarios/<int:pk>/desactivar/', desactivar_usuario, name='desactivar_usuario'),
    path('usuarios/<int:pk>/reactivar/', reactivar_usuario, name='reactivar_usuario'),
    
]