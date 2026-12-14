import os
from datetime import date, timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from pasteleria.models import Encargo, Linea, Producto


class Command(BaseCommand):
    help = 'Carga datos de muestra, permisos y usuarios iniciales de la pastelería.'

    def handle(self, *args, **options):
        password = os.environ.get('PASTELERIA_INITIAL_PASSWORD')
        if not password:
            raise CommandError(
                'Define la variable de entorno PASTELERIA_INITIAL_PASSWORD antes de ejecutar este comando.'
            )

        productos = [
            {
                'nombre': 'Torta de chocolate',
                'linea': 'Tortas',
                'descripcion': 'Torta de chocolate artesanal para compartir.',
                'precio': 18000,
                'porciones': 12,
                'apto_celiacos': False,
                'imagen': 'productos/images.png',
                'imagen_2': 'productos/images_2.png',
                'stock': 8,
                'disponible': True,
            },
            {
                'nombre': 'Torta mil hojas',
                'linea': 'Tortas',
                'descripcion': 'Torta mil hojas con relleno tradicional.',
                'precio': 22000,
                'porciones': 15,
                'apto_celiacos': False,
                'imagen': 'productos/images_2.png',
                'imagen_2': None,
                'stock': 4,
                'disponible': True,
            },
            {
                'nombre': 'Selva negra',
                'linea': 'Tortas',
                'descripcion': 'Torta Selva Negra con chocolate y cerezas.',
                'precio': 24000,
                'porciones': 20,
                'apto_celiacos': False,
                'imagen': 'productos/images_3.png',
                'imagen_2': None,
                'stock': 0,
                'disponible': True,
            },
            {
                'nombre': 'Cheesecake de frutilla',
                'linea': 'Pasteles',
                'descripcion': 'Cheesecake cubierto con frutillas.',
                'precio': 16000,
                'porciones': 10,
                'apto_celiacos': False,
                'imagen': 'productos/images.png',
                'imagen_2': None,
                'stock': 6,
                'disponible': True,
            },
            {
                'nombre': 'Pie de limón',
                'linea': 'Pasteles',
                'descripcion': 'Pie de limón con cubierta de merengue.',
                'precio': 12000,
                'porciones': 8,
                'apto_celiacos': False,
                'imagen': 'productos/images_2.png',
                'imagen_2': None,
                'stock': 3,
                'disponible': False,
            },
            {
                'nombre': 'Brownie de nuez',
                'linea': 'Especiales',
                'descripcion': 'Brownie de chocolate con nueces.',
                'precio': 9000,
                'porciones': 9,
                'apto_celiacos': False,
                'imagen': 'productos/images_3.png',
                'imagen_2': None,
                'stock': 5,
                'disponible': True,
            },
        ]
        lineas = ('Tortas', 'Pasteles', 'Especiales')
        imagenes = {
            producto[campo]
            for producto in productos
            for campo in ('imagen', 'imagen_2')
            if producto[campo]
        }
        imagenes_faltantes = [
            imagen for imagen in sorted(imagenes)
            if not (Path(settings.MEDIA_ROOT) / imagen).is_file()
        ]
        if imagenes_faltantes:
            raise CommandError(
                'No se encontraron estas imágenes en MEDIA_ROOT: '
                + ', '.join(imagenes_faltantes)
            )

        permisos = (
            (Linea, 'view_linea'),
            (Linea, 'add_linea'),
            (Linea, 'change_linea'),
            (Producto, 'view_producto'),
            (Producto, 'add_producto'),
            (Producto, 'change_producto'),
            (Encargo, 'view_encargo'),
        )

        with transaction.atomic():
            lineas_por_nombre = {
                nombre: Linea.objects.get_or_create(nombre=nombre)[0]
                for nombre in lineas
            }
            productos_por_nombre = {}
            for datos in productos:
                datos_producto = datos.copy()
                datos_producto['linea'] = lineas_por_nombre[datos_producto.pop('linea')]
                producto = Producto.objects.filter(
                    nombre__iexact=datos_producto['nombre'],
                ).first()
                if producto is None:
                    producto = Producto.objects.create(**datos_producto)
                else:
                    for campo, valor in datos_producto.items():
                        setattr(producto, campo, valor)
                    producto.save()
                productos_por_nombre[producto.nombre] = producto

            User = get_user_model()
            self._guardar_usuario(
                User,
                'admin',
                password,
                is_superuser=True,
            )
            cocina = self._guardar_usuario(
                User,
                'cocina',
                password,
                is_superuser=False,
            )

            grupo, _ = Group.objects.get_or_create(name='Cocina')
            permisos_grupo = []
            for modelo, codename in permisos:
                content_type = ContentType.objects.get_for_model(modelo)
                permission, _ = Permission.objects.get_or_create(
                    content_type=content_type,
                    codename=codename,
                    defaults={'name': codename.replace('_', ' ').capitalize()},
                )
                permisos_grupo.append(permission)
            grupo.permissions.set(permisos_grupo)
            cocina.groups.add(grupo)

            for indice, nombre_producto in enumerate(
                (
                    'Torta de chocolate',
                    'Torta mil hojas',
                    'Selva negra',
                    'Cheesecake de frutilla',
                ),
                start=1,
            ):
                Encargo.objects.get_or_create(
                    codigo=f'TEST-ENC-{indice:04d}',
                    defaults={
                        'producto': productos_por_nombre[nombre_producto],
                        'nombre_cliente': f'Cliente de prueba {indice}',
                        'correo': f'cliente{indice}@example.com',
                        'fecha_retiro': date.today() + timedelta(days=indice),
                        'cantidad': indice,
                    },
                )

        self.stdout.write(
            self.style.SUCCESS(
                'Datos cargados: 3 lineas, 6 productos, 4 encargos y usuarios admin/cocina.'
            )
        )

    @staticmethod
    def _guardar_usuario(User, username, password, is_superuser):
        user, _ = User.objects.get_or_create(username=username)
        user.set_password(password)
        user.is_staff = True
        user.is_superuser = is_superuser
        user.is_active = True
        user.save()
        return user
