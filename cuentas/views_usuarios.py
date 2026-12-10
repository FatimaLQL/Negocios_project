from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms_usuarios import UsuarioForm
from .models import Usuario
from .permisos import solo_administrador


def _es_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


@solo_administrador
def lista_usuarios(request):
    todos = Usuario.objects.filter(negocio=request.user.negocio).select_related('rol')
    usuarios = todos

    buscar = request.GET.get('q', '').strip()
    for palabra in buscar.split():
        usuarios = usuarios.filter(
            Q(first_name__icontains=palabra) | Q(last_name__icontains=palabra)
            | Q(email__icontains=palabra))

    contexto = {
        'usuarios': usuarios.order_by('-is_active', 'first_name', 'email'),
        'buscar': buscar,
        'total': todos.count(),
        'total_admins': todos.filter(rol__nombre='Administrador', is_active=True).count(),
        'total_cajeros': todos.filter(rol__nombre='Cajero', is_active=True).count(),
        'total_inactivos': todos.filter(is_active=False).count(),
    }
    return render(request, 'cuentas/lista_usuarios.html', contexto)


@solo_administrador
def nuevo_usuario(request):
    if request.method == 'GET' and not _es_ajax(request):
        return redirect('usuarios')
    if request.method == 'POST':
        form = UsuarioForm(request.POST)
        if form.is_valid():
            usuario = form.save(commit=False)
            usuario.negocio = request.user.negocio
            usuario.save()
            messages.success(request, 'Usuario creado correctamente.')
            if _es_ajax(request):
                return JsonResponse({'ok': True})
            return redirect('usuarios')
    else:
        form = UsuarioForm()
    return render(request, 'cuentas/_form_usuario.html',
                  {'form': form, 'titulo': 'Nuevo usuario', 'editando': False})


@solo_administrador
def editar_usuario(request, pk):
    usuario = get_object_or_404(Usuario, pk=pk, negocio=request.user.negocio)
    es_propio = usuario.pk == request.user.pk
    if request.method == 'GET' and not _es_ajax(request):
        return redirect('usuarios')
    if request.method == 'POST':
        form = UsuarioForm(request.POST, instance=usuario, es_propio=es_propio)
        if form.is_valid():
            form.save()
            messages.success(request, 'Usuario actualizado correctamente.')
            if _es_ajax(request):
                return JsonResponse({'ok': True})
            return redirect('usuarios')
    else:
        form = UsuarioForm(instance=usuario, es_propio=es_propio)
    return render(request, 'cuentas/_form_usuario.html',
                  {'form': form, 'titulo': 'Editar usuario',
                   'editando': True, 'es_propio': es_propio})


@solo_administrador
def desactivar_usuario(request, pk):
    usuario = get_object_or_404(
        Usuario, pk=pk, negocio=request.user.negocio, is_active=True)
    if request.method == 'POST':
        if usuario.pk == request.user.pk:
            messages.error(request, 'No puedes desactivar tu propia cuenta.')
        else:
            usuario.is_active = False
            usuario.save(update_fields=['is_active'])
            messages.success(
                request, f'Usuario «{usuario.get_full_name() or usuario.email}» desactivado.')
        if _es_ajax(request):
            return JsonResponse({'ok': True})
        return redirect('usuarios')
    if not _es_ajax(request):
        return redirect('usuarios')
    return render(request, 'cuentas/_confirmar_desactivar_usuario.html',
                  {'usuario': usuario})


@solo_administrador
@require_POST
def reactivar_usuario(request, pk):
    usuario = get_object_or_404(
        Usuario, pk=pk, negocio=request.user.negocio, is_active=False)
    usuario.is_active = True
    usuario.save(update_fields=['is_active'])
    messages.success(
        request, f'Usuario «{usuario.get_full_name() or usuario.email}» reactivado.')
    return redirect('usuarios')