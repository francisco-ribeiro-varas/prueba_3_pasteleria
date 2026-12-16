from django.contrib.auth.views import redirect_to_login
from django.db import transaction
from django.db.models import F
from django.contrib.auth import login
from django.shortcuts import get_object_or_404, redirect, render

from .forms import EncargoForm, RegistroForm
from .models import Encargo, Producto


def inicio(request):
    productos = Producto.objects.all()
    return render(request, 'inicio.html', {'productos': productos})


def registro(request):
    formulario = RegistroForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and formulario.is_valid():
        usuario = formulario.save()
        login(request, usuario)
        return redirect('inicio')

    return render(request, 'registro.html', {'formulario': formulario})


def detalle_producto(request, pk):
    producto = get_object_or_404(Producto, pk=pk, disponible=True)
    if request.method == 'POST' and not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path())

    if producto.stock == 0:
        return render(
            request,
            'producto.html',
            {'producto': producto, 'formulario': None},
        )

    formulario = EncargoForm(request.POST if request.method == 'POST' else None)
    formulario.fields['cantidad'].widget.attrs['max'] = min(3, producto.stock)

    if request.method == 'POST':
        if formulario.is_valid():
            cantidad = formulario.cleaned_data['cantidad']
            with transaction.atomic():
                stock_descontado = Producto.objects.filter(
                    pk=producto.pk,
                    disponible=True,
                    stock__gte=cantidad,
                ).update(stock=F('stock') - cantidad)

                if stock_descontado:
                    encargo = formulario.save(commit=False)
                    encargo.producto = producto
                    encargo.usuario = request.user
                    encargo.nombre_cliente = request.user.first_name or request.user.username
                    encargo.correo = request.user.email
                    encargo.save()
                    return redirect('pedido_confirmado', pedido_id=encargo.pk)

                try:
                    producto.refresh_from_db()
                except Producto.DoesNotExist:
                    return render(request, '404.html', status=404)

            if not producto.disponible:
                return render(request, '404.html', status=404)

            if producto.stock == 0:
                return render(
                    request,
                    'producto.html',
                    {'producto': producto, 'formulario': None},
                )

            formulario.add_error(
                'cantidad',
                f'Solo quedan {producto.stock} unidades disponibles.',
            )
            formulario.fields['cantidad'].widget.attrs['max'] = min(3, producto.stock)

    return render(
        request,
        'producto.html',
        {'producto': producto, 'formulario': formulario},
    )


def pedido_confirmado(request, pedido_id):
    encargo = get_object_or_404(Encargo, pk=pedido_id)
    return render(request, 'pedido_confirmado.html', {'encargo': encargo})


def pagina_no_encontrada(request, exception):
    return render(request, '404.html', status=404)
