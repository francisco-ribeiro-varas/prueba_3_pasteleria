from django.contrib import admin
from django.utils.html import format_html, format_html_join

from .models import Encargo, Linea, Producto


@admin.display(description='Precio')
def precio_clp(obj):
    return obj.precio_formateado


@admin.display(description='Código de encargo')
def codigo_encargo(obj):
    return obj.codigo_legible


@admin.register(Linea)
class LineaAdmin(admin.ModelAdmin):
    search_fields = ('nombre',)


@admin.display(description='Imágenes')
def imagen_preview(obj):
    imagenes = [imagen for imagen in (obj.imagen, obj.imagen_2) if imagen]
    if imagenes:
        return format_html_join(
            '',
            '<img src="{}" alt="{}" style="width: 64px; height: 64px; object-fit: cover; margin-right: 4px;">',
            ((imagen.url, obj.nombre) for imagen in imagenes),
        )
    return 'Sin imagen'


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ('nombre', imagen_preview, precio_clp, 'stock', 'disponible')
    list_filter = ('disponible',)
    search_fields = ('nombre', 'descripcion')


@admin.register(Encargo)
class EncargoAdmin(admin.ModelAdmin):
    list_display = (
        codigo_encargo,
        'producto',
        'usuario',
        'nombre_cliente',
        'cantidad',
        'fecha_retiro',
        'fecha_creacion',
    )
    list_filter = ('fecha_retiro', 'fecha_creacion')
    search_fields = ('codigo', 'producto__nombre', 'nombre_cliente', 'correo')
    readonly_fields = (
        'producto',
        'codigo',
        'codigo_legible',
        'nombre_cliente',
        'correo',
        'fecha_retiro',
        'cantidad',
        'fecha_creacion',
        'usuario',
    )
