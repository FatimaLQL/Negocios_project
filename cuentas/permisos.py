from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def es_administrador(usuario):
    if usuario.is_superuser:
        return True
    return bool(usuario.rol_id) and usuario.rol.nombre == 'Administrador'


def solo_administrador(vista):
    @wraps(vista)
    def envoltura(request, *args, **kwargs):
        if request.user.negocio_id is None or not es_administrador(request.user):
            raise PermissionDenied
        return vista(request, *args, **kwargs)
    return login_required(envoltura)