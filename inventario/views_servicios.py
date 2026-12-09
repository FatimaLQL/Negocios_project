from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms_servicios import ServicioForm
from .models import Servicio


def _es_ajax(request):
    return request.headers.get('x-requested-with') == 'XMLHttpRequest'


@login_required
def lista_servicios(request):
    todos = Servicio.objects.filter(negocio=request.user.negocio)
    servicios = todos.select_related('categoria')

    buscar = request.GET.get('q', '').strip()
    for palabra in buscar.split():
        servicios = servicios.filter(
            Q(nombre__icontains=palabra) | Q(descripcion__icontains=palabra)
            | Q(categoria__nombre__icontains=palabra))

    contexto = {
        'servicios': servicios.order_by('-disponible', 'nombre'),
        'buscar': buscar,
        'total': todos.count(),
        'total_disponibles': todos.filter(disponible=True).count(),
        'total_no_disponibles': todos.filter(disponible=False).count(),
        'precio_promedio': todos.aggregate(p=Avg('precio'))['p'] or 0,
    }
    return render(request, 'inventario/lista_servicios.html', contexto)


@login_required
def nuevo_servicio(request):
    if request.method == 'GET' and not _es_ajax(request):
        return redirect('servicios')
    negocio = request.user.negocio
    if request.method == 'POST':
        form = ServicioForm(request.POST, negocio=negocio)
        if form.is_valid():
            servicio = form.save(commit=False)
            servicio.negocio = negocio
            servicio.save()
            messages.success(request, 'Servicio agregado correctamente.')
            if _es_ajax(request):
                return JsonResponse({'ok': True})
            return redirect('servicios')
    else:
        form = ServicioForm(negocio=negocio)
    return render(request, 'inventario/_form_servicio.html',
                  {'form': form, 'titulo': 'Nuevo servicio'})


@login_required
def editar_servicio(request, pk):
    negocio = request.user.negocio
    servicio = get_object_or_404(Servicio, pk=pk, negocio=negocio)
    if request.method == 'GET' and not _es_ajax(request):
        return redirect('servicios')
    if request.method == 'POST':
        form = ServicioForm(request.POST, instance=servicio, negocio=negocio)
        if form.is_valid():
            form.save()
            messages.success(request, 'Servicio actualizado correctamente.')
            if _es_ajax(request):
                return JsonResponse({'ok': True})
            return redirect('servicios')
    else:
        form = ServicioForm(instance=servicio, negocio=negocio)
    return render(request, 'inventario/_form_servicio.html',
                  {'form': form, 'titulo': 'Editar servicio'})


@login_required
def desactivar_servicio(request, pk):
    servicio = get_object_or_404(
        Servicio, pk=pk, negocio=request.user.negocio, disponible=True)
    if request.method == 'POST':
        servicio.disponible = False
        servicio.save(update_fields=['disponible'])
        messages.success(request, f'Servicio «{servicio.nombre}» marcado como no disponible.')
        if _es_ajax(request):
            return JsonResponse({'ok': True})
        return redirect('servicios')
    if not _es_ajax(request):
        return redirect('servicios')
    return render(request, 'inventario/_confirmar_desactivar_servicio.html',
                  {'servicio': servicio})


@login_required
@require_POST
def reactivar_servicio(request, pk):
    servicio = get_object_or_404(
        Servicio, pk=pk, negocio=request.user.negocio, disponible=False)
    servicio.disponible = True
    servicio.save(update_fields=['disponible'])
    messages.success(request, f'Servicio «{servicio.nombre}» disponible de nuevo.')
    return redirect('servicios')