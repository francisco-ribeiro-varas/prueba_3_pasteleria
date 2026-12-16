from io import BytesIO
from datetime import date, timedelta
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from .models import Encargo, Linea, Producto


class PaginasTest(TestCase):
    def setUp(self):
        self.linea = Linea.objects.create(nombre='Tortas')
        self.usuario = get_user_model().objects.create_user(
            username='cliente',
            first_name='Ana',
            email='ana@example.com',
            password='S4f!Qw9$zK2p',
        )

    def crear_producto(self, **campos):
        datos = {
            'linea': self.linea,
            'nombre': 'Torta de prueba',
            'descripcion': 'Torta para 10 personas',
            'precio': 15990,
            'porciones': 10,
            'apto_celiacos': False,
            'imagen': 'productos/prueba.png',
            'stock': 0,
            'disponible': True,
        }
        datos.update(campos)
        return Producto.objects.create(**datos)

    def crear_imagen(self, nombre='prueba.png'):
        imagen_buffer = BytesIO()
        Image.new('RGB', (1, 1), color='white').save(imagen_buffer, format='PNG')
        return SimpleUploadedFile(nombre, imagen_buffer.getvalue(), content_type='image/png')

    def iniciar_sesion_admin(self, usuario):
        response = self.client.post(
            '/admin/login/',
            {
                'username': usuario.username,
                'password': 'clave-de-prueba',
                'next': '/admin/',
            },
        )
        self.assertEqual(response.status_code, 302)

    def test_pagina_inicial(self):
        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'inicio.html')
        self.assertContains(response, 'Pastelería Dulce Hogar')

    def test_pagina_inicial_muestra_productos_disponibles_y_agotados(self):
        self.crear_producto(
            nombre='Torta de chocolate',
            descripcion='Torta artesanal',
            precio=15990,
            stock=5,
        )
        self.crear_producto(
            nombre='Galletas agotadas',
            descripcion='Galletas de temporada',
            precio=2500,
            disponible=False,
            stock=5,
        )

        response = self.client.get('/')

        self.assertContains(response, 'Torta de chocolate')
        self.assertContains(response, 'Galletas agotadas')
        self.assertContains(response, 'No disponible')

    def test_pagina_inicial_no_muestra_productos_eliminados(self):
        producto = self.crear_producto(
            nombre='Torta eliminada',
            descripcion='Ya no existe',
            precio=1000,
        )
        producto.delete()

        response = self.client.get('/')

        self.assertNotContains(response, 'Torta eliminada')

    def test_producto_disponible_muestra_formulario_de_compra(self):
        producto = self.crear_producto(
            nombre='Torta de chocolate',
            descripcion='Torta artesanal',
            precio=15990,
            porciones=14,
            apto_celiacos=True,
            imagen='productos/images.png',
            imagen_2='productos/images_2.png',
            stock=3,
        )

        response = self.client.get(reverse('detalle_producto', args=[producto.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Confirmar pedido')
        self.assertNotContains(response, 'name="nombre_cliente"')
        self.assertNotContains(response, 'name="correo"')
        self.assertContains(response, 'name="fecha_retiro"')
        self.assertContains(response, 'name="cantidad"')
        self.assertContains(response, f'min="{timezone.localdate().isoformat()}"')
        self.assertContains(response, 'max="3"')
        self.assertContains(response, '/media/productos/images.png')
        self.assertContains(response, '/media/productos/images_2.png')
        self.assertContains(response, 'Tortas')
        self.assertContains(response, '$ 15.990 CLP')
        self.assertContains(response, 'Porciones: 14')
        self.assertContains(response, 'Apto para celíacos: Sí')
        self.assertContains(response, 'Stock: 3')

    def test_catalogo_y_detalle_son_publicos(self):
        producto = self.crear_producto(stock=1)

        respuesta_catalogo = self.client.get(reverse('inicio'))
        respuesta_detalle = self.client.get(reverse('detalle_producto', args=[producto.pk]))

        self.assertEqual(respuesta_catalogo.status_code, 200)
        self.assertFalse(respuesta_catalogo.wsgi_request.user.is_authenticated)
        self.assertEqual(respuesta_detalle.status_code, 200)
        self.assertFalse(respuesta_detalle.wsgi_request.user.is_authenticated)

    def test_precio_se_muestra_formateado_a_pesos_chilenos(self):
        self.crear_producto(
            nombre='Torta de chocolate',
            descripcion='Torta artesanal',
            precio=15990,
            stock=3,
        )

        response = self.client.get('/')

        self.assertContains(response, '$ 15.990')

    def test_admin_muestra_precio_formateado_a_pesos_chilenos(self):
        self.crear_producto(
            nombre='Torta de chocolate',
            descripcion='Torta artesanal',
            precio=15990,
            stock=3,
        )

        usuario = get_user_model().objects.create_superuser(
            username='administrador',
            email='admin@example.com',
            password='clave-de-prueba',
        )
        self.iniciar_sesion_admin(usuario)

        response = self.client.get('/admin/pasteleria/producto/')

        self.assertContains(response, '$ 15.990')

    def test_admin_muestra_usuario_asociado_al_encargo(self):
        producto = self.crear_producto(stock=1)
        encargo = Encargo.objects.create(
            producto=producto,
            usuario=self.usuario,
            nombre_cliente=self.usuario.first_name,
            correo=self.usuario.email,
            fecha_retiro=timezone.localdate(),
            cantidad=1,
        )
        administrador = get_user_model().objects.create_superuser(
            username='administrador',
            email='admin@example.com',
            password='clave-de-prueba',
        )
        self.iniciar_sesion_admin(administrador)

        response = self.client.get(reverse('admin:pasteleria_encargo_changelist'))

        self.assertContains(response, self.usuario.username)
        self.assertContains(response, f'ENC-{encargo.pk:06d}')

    def test_admin_puede_agregar_producto(self):
        usuario = get_user_model().objects.create_superuser(
            username='administrador',
            email='admin@example.com',
            password='clave-de-prueba',
        )
        self.iniciar_sesion_admin(usuario)

        response = self.client.get(reverse('admin:pasteleria_producto_add'))
        self.assertContains(response, 'name="imagen"')
        self.assertContains(response, 'name="imagen_2"')
        self.assertNotContains(response, 'name="imagen_url"')

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            response = self.client.post(
                reverse('admin:pasteleria_producto_add'),
                {
                    'nombre': 'Cheesecake',
                    'descripcion': 'Cheesecake de frutilla',
                    'linea': str(self.linea.pk),
                    'precio': '8500',
                    'porciones': '8',
                    'apto_celiacos': 'on',
                    'imagen': self.crear_imagen('cheesecake.png'),
                    'stock': '5',
                    'disponible': 'on',
                },
            )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(Producto.objects.filter(nombre='Cheesecake').exists())
        Producto.objects.get(nombre='Cheesecake').imagen.delete(save=False)

    def test_imagen_cargada_en_admin_aparece_en_sitio_y_listado_admin(self):
        usuario = get_user_model().objects.create_superuser(
            username='administrador',
            email='admin@example.com',
            password='clave-de-prueba',
        )
        self.iniciar_sesion_admin(usuario)
        imagen_buffer = BytesIO()
        Image.new('RGB', (1, 1), color='white').save(imagen_buffer, format='PNG')
        imagen_png = imagen_buffer.getvalue()
        segunda_imagen_buffer = BytesIO()
        Image.new('RGB', (1, 1), color='pink').save(segunda_imagen_buffer, format='PNG')
        segunda_imagen_png = segunda_imagen_buffer.getvalue()

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            response = self.client.post(
                reverse('admin:pasteleria_producto_add'),
                {
                    'nombre': 'Cheesecake',
                    'descripcion': 'Cheesecake de frutilla',
                    'linea': str(self.linea.pk),
                    'precio': '8500',
                    'porciones': '8',
                    'apto_celiacos': '',
                    'imagen': SimpleUploadedFile('cheesecake.png', imagen_png, content_type='image/png'),
                    'imagen_2': SimpleUploadedFile(
                        'cheesecake-segunda.png',
                        segunda_imagen_png,
                        content_type='image/png',
                    ),
                    'stock': '1',
                    'disponible': 'on',
                },
            )

            self.assertEqual(response.status_code, 302)

            response = self.client.get('/')
            self.assertContains(response, '/media/productos/cheesecake.png')
            self.assertContains(response, '/media/productos/cheesecake-segunda.png')

            producto = Producto.objects.get(nombre='Cheesecake')
            response = self.client.get(reverse('detalle_producto', args=[producto.pk]))
            self.assertContains(response, '/media/productos/cheesecake.png')
            self.assertContains(response, '/media/productos/cheesecake-segunda.png')

            response = self.client.get('/admin/pasteleria/producto/')
            self.assertContains(response, '/media/productos/cheesecake.png')
            self.assertContains(response, '/media/productos/cheesecake-segunda.png')
            producto.imagen.delete(save=False)
            producto.imagen_2.delete(save=False)

    @override_settings(DEBUG=False)
    def test_pagina_404_para_producto_no_disponible(self):
        producto = self.crear_producto(
            nombre='Torta agotada',
            descripcion='Sin stock',
            precio=1000,
            disponible=False,
        )

        response = self.client.get(reverse('detalle_producto', args=[producto.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')
        self.assertContains(response, 'Producto no disponible', status_code=404)
        response = self.client.post(
            reverse('detalle_producto', args=[producto.pk]),
            {
                'nombre_cliente': 'Ana Pérez',
                'correo': 'ana@example.com',
                'fecha_retiro': '2026-12-20',
                'cantidad': '1',
            },
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(Encargo.objects.count(), 0)

    @override_settings(DEBUG=False)
    def test_pagina_404_para_producto_eliminado(self):
        producto = self.crear_producto(
            nombre='Torta eliminada',
            descripcion='Ya no existe',
            precio=1000,
        )
        producto_id = producto.pk
        producto.delete()

        response = self.client.get(reverse('detalle_producto', args=[producto_id]))

        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')

    def test_compra_se_guarda_y_recargar_confirmacion_no_duplica_pedido(self):
        producto = self.crear_producto(
            nombre='Torta de chocolate',
            descripcion='Torta artesanal',
            precio=15990,
            stock=2,
        )
        self.client.force_login(self.usuario)

        response = self.client.post(
            reverse('detalle_producto', args=[producto.pk]),
            {
                'fecha_retiro': (timezone.localdate() + timedelta(days=4)).isoformat(),
                'cantidad': '2',
            },
        )

        encargo = Encargo.objects.get()
        self.assertTrue(encargo.codigo)
        self.assertEqual(encargo.usuario, self.usuario)
        self.assertEqual(encargo.nombre_cliente, 'Ana')
        self.assertEqual(encargo.correo, 'ana@example.com')
        self.assertRedirects(response, reverse('comprobante', args=[encargo.codigo]))
        url_confirmacion = response.url
        producto.refresh_from_db()
        self.assertEqual(producto.stock, 0)
        self.assertEqual(producto.encargos.count(), 1)

        response = self.client.get(reverse('detalle_producto', args=[producto.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'producto.html')
        self.assertContains(response, 'Agotado por hoy')
        self.assertNotContains(response, 'Confirmar pedido')

        response = self.client.get(url_confirmacion)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Encargo recibido')
        self.assertContains(response, f'ENC-{encargo.pk:06d}')
        self.assertNotContains(response, encargo.codigo)
        self.assertContains(response, 'Torta de chocolate')
        self.assertContains(response, '2 unidad(es)')
        self.assertEqual(producto.encargos.count(), 1)

    def test_historial_muestra_solo_encargos_del_usuario_ordenados_y_con_total(self):
        anterior = self.crear_producto(nombre='Torta anterior', precio=15990, stock=5)
        reciente = self.crear_producto(nombre='Torta reciente', precio=8500, stock=5)
        usuario_ajeno = get_user_model().objects.create_user(
            username='otro_cliente',
            email='otro@example.com',
            password='S4f!Qw9$zK2p',
        )
        encargo_anterior = Encargo.objects.create(
            producto=anterior,
            usuario=self.usuario,
            nombre_cliente=self.usuario.first_name,
            correo=self.usuario.email,
            fecha_retiro=timezone.localdate(),
            cantidad=2,
        )
        encargo_reciente = Encargo.objects.create(
            producto=reciente,
            usuario=self.usuario,
            nombre_cliente=self.usuario.first_name,
            correo=self.usuario.email,
            fecha_retiro=timezone.localdate(),
            cantidad=1,
        )
        encargo_ajeno = Encargo.objects.create(
            producto=reciente,
            usuario=usuario_ajeno,
            nombre_cliente=usuario_ajeno.username,
            correo=usuario_ajeno.email,
            fecha_retiro=timezone.localdate(),
            cantidad=3,
        )
        Encargo.objects.filter(pk=encargo_anterior.pk).update(
            fecha_creacion=timezone.now() - timedelta(days=1),
        )
        Encargo.objects.filter(pk=encargo_reciente.pk).update(fecha_creacion=timezone.now())
        self.client.force_login(self.usuario)

        response = self.client.get(reverse('mis_encargos'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [encargo.pk for encargo in response.context['encargos']],
            [encargo_reciente.pk, encargo_anterior.pk],
        )
        self.assertContains(response, reverse('mis_encargos'))
        self.assertContains(response, f'ENC-{encargo_reciente.pk:06d}')
        self.assertContains(response, '$ 8.500 CLP')
        self.assertContains(response, '$ 31.980 CLP')
        self.assertNotContains(response, f'ENC-{encargo_ajeno.pk:06d}')

    def test_historial_requiere_sesion(self):
        response = self.client.get(reverse('mis_encargos'))

        self.assertRedirects(
            response,
            f'{reverse("login")}?next={reverse("mis_encargos")}',
            fetch_redirect_response=False,
        )

    def test_comprobante_requiere_sesion_y_pertenecer_al_usuario(self):
        producto = self.crear_producto(stock=1)
        encargo = Encargo.objects.create(
            producto=producto,
            usuario=self.usuario,
            nombre_cliente=self.usuario.first_name,
            correo=self.usuario.email,
            fecha_retiro=timezone.localdate(),
            cantidad=1,
        )
        usuario_ajeno = get_user_model().objects.create_user(
            username='otro_cliente',
            password='S4f!Qw9$zK2p',
        )
        url_comprobante = reverse('comprobante', args=[encargo.codigo])

        response = self.client.get(url_comprobante)
        self.assertRedirects(
            response,
            f'{reverse("login")}?next={url_comprobante}',
            fetch_redirect_response=False,
        )

        self.client.force_login(usuario_ajeno)
        response = self.client.get(url_comprobante)
        self.assertEqual(response.status_code, 404)

        self.client.force_login(self.usuario)
        response = self.client.get(url_comprobante)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'ENC-{encargo.pk:06d}')

    def test_compra_no_permite_cantidad_cero(self):
        producto = self.crear_producto(
            nombre='Torta de chocolate',
            descripcion='Torta artesanal',
            precio=15990,
            stock=5,
        )
        self.client.force_login(self.usuario)

        response = self.client.post(
            reverse('detalle_producto', args=[producto.pk]),
            {
                'fecha_retiro': (timezone.localdate() + timedelta(days=4)).isoformat(),
                'cantidad': '0',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(producto.encargos.count(), 0)

    def test_compra_sin_sesion_vuelve_al_producto_despues_de_iniciar_sesion(self):
        producto = self.crear_producto(stock=5)
        url_producto = reverse('detalle_producto', args=[producto.pk])

        response = self.client.post(
            url_producto,
            {
                'fecha_retiro': (timezone.localdate() + timedelta(days=4)).isoformat(),
                'cantidad': '1',
            },
        )

        self.assertRedirects(
            response,
            f'{reverse("login")}?next={url_producto}',
            fetch_redirect_response=False,
        )
        response = self.client.get(response.url)
        self.assertContains(response, f'name="next" value="{url_producto}"')

        response = self.client.post(
            reverse('login'),
            {
                'username': self.usuario.username,
                'password': 'S4f!Qw9$zK2p',
                'next': url_producto,
            },
        )

        self.assertRedirects(response, url_producto)
        response = self.client.get(url_producto)
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_compra_rechaza_fecha_anterior_a_hoy(self):
        producto = self.crear_producto(stock=5)
        self.client.force_login(self.usuario)

        response = self.client.post(
            reverse('detalle_producto', args=[producto.pk]),
            {
                'fecha_retiro': (timezone.localdate() - timedelta(days=1)).isoformat(),
                'cantidad': '1',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'La fecha de retiro no puede ser anterior a hoy.')
        self.assertEqual(producto.encargos.count(), 0)

    def test_compra_no_permite_cantidad_mayor_a_tres(self):
        producto = self.crear_producto(stock=5)
        self.client.force_login(self.usuario)

        response = self.client.post(
            reverse('detalle_producto', args=[producto.pk]),
            {
                'fecha_retiro': (timezone.localdate() + timedelta(days=4)).isoformat(),
                'cantidad': '4',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['formulario'].errors.get('cantidad'))
        self.assertEqual(producto.encargos.count(), 0)

    @override_settings(DEBUG=True)
    def test_producto_sin_stock_no_se_puede_comprar(self):
        producto = self.crear_producto(
            nombre='Torta agotada',
            descripcion='Sin stock',
            precio=1000,
            stock=0,
        )

        response = self.client.get('/')
        self.assertContains(response, 'Torta agotada')
        self.assertContains(response, 'Sin stock')

        response = self.client.get(reverse('detalle_producto', args=[producto.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'producto.html')
        self.assertContains(response, 'Agotado por hoy')
        self.assertContains(response, 'Stock: 0')
        self.assertNotContains(response, 'Confirmar pedido')
        self.client.force_login(self.usuario)

        response = self.client.post(
            reverse('detalle_producto', args=[producto.pk]),
            {
                'fecha_retiro': (timezone.localdate() + timedelta(days=4)).isoformat(),
                'cantidad': '1',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Agotado por hoy')
        self.assertEqual(Encargo.objects.count(), 0)

    def test_compra_de_cantidad_superior_al_stock_no_crea_pedido_ni_descuenta(self):
        producto = self.crear_producto(
            nombre='Torta de chocolate',
            descripcion='Torta artesanal',
            precio=15990,
            stock=2,
        )
        self.client.force_login(self.usuario)

        response = self.client.post(
            reverse('detalle_producto', args=[producto.pk]),
            {
                'fecha_retiro': (timezone.localdate() + timedelta(days=4)).isoformat(),
                'cantidad': '3',
            },
        )

        producto.refresh_from_db()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Solo quedan 2 unidades disponibles')
        self.assertEqual(producto.stock, 2)
        self.assertEqual(Encargo.objects.count(), 0)


class ApiEncargosPrivadaTest(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='S4f!Qw9$zK2p',
        )
        self.otro_usuario = user_model.objects.create_user(
            username='otro_usuario',
            email='otro@example.com',
            password='S4f!Qw9$zK2p',
        )
        linea = Linea.objects.create(nombre='Tortas API privadas')
        self.producto = Producto.objects.create(
            linea=linea,
            nombre='Torta privada',
            descripcion='Producto para probar encargos privados',
            precio=15990,
            porciones=8,
            apto_celiacos=False,
            imagen='productos/torta-privada.png',
            stock=5,
        )
        self.encargo_anterior = Encargo.objects.create(
            producto=self.producto,
            usuario=self.admin,
            nombre_cliente='Admin',
            correo=self.admin.email,
            fecha_retiro=timezone.localdate(),
            cantidad=2,
        )
        self.encargo_reciente = Encargo.objects.create(
            producto=self.producto,
            usuario=self.admin,
            nombre_cliente='Admin',
            correo=self.admin.email,
            fecha_retiro=timezone.localdate(),
            cantidad=1,
        )
        self.encargo_ajeno = Encargo.objects.create(
            producto=self.producto,
            usuario=self.otro_usuario,
            nombre_cliente='Otro usuario',
            correo=self.otro_usuario.email,
            fecha_retiro=timezone.localdate(),
            cantidad=3,
        )
        Encargo.objects.filter(pk=self.encargo_anterior.pk).update(
            fecha_creacion=timezone.now() - timedelta(days=1),
        )
        Encargo.objects.filter(pk=self.encargo_reciente.pk).update(
            fecha_creacion=timezone.now(),
        )

        self.api_client = APIClient()
        token_response = self.api_client.post(
            reverse('token_obtain_pair'),
            {'username': self.admin.username, 'password': 'S4f!Qw9$zK2p'},
            format='json',
        )
        self.assertEqual(token_response.status_code, 200)
        self.access_token = token_response.data['access']

    def autenticar_admin(self, cliente=None):
        cliente = cliente or APIClient()
        cliente.credentials(HTTP_AUTHORIZATION=f'Bearer {self.access_token}')
        return cliente

    def post_encargo(self, cliente=None, **datos):
        cliente = self.autenticar_admin(cliente)
        payload = {
            'producto': self.producto.pk,
            'fecha_retiro': timezone.localdate().isoformat(),
            'cantidad': 1,
        }
        payload.update(datos)
        return cliente.post(reverse('api_encargos'), payload, format='json')

    def test_api_encargos_sin_token_o_con_token_vencido_responde_401(self):
        response = self.api_client.get(reverse('api_encargos'))
        self.assertEqual(response.status_code, 401)

        response = self.api_client.post(
            reverse('api_encargos'),
            {
                'producto': self.producto.pk,
                'fecha_retiro': timezone.localdate().isoformat(),
                'cantidad': 1,
            },
            format='json',
        )
        self.assertEqual(response.status_code, 401)

        token_vencido = AccessToken.for_user(self.admin)
        token_vencido.set_exp(from_time=timezone.now(), lifetime=timedelta(seconds=-1))
        response = APIClient().get(
            reverse('api_encargos'),
            HTTP_AUTHORIZATION=f'Bearer {token_vencido}',
        )
        self.assertEqual(response.status_code, 401)

    def test_api_encargos_lista_solo_los_del_token_en_orden_reciente(self):
        cliente = self.autenticar_admin()

        response = cliente.get(reverse('api_encargos'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item['id'] for item in response.data],
            [self.encargo_reciente.pk, self.encargo_anterior.pk],
        )
        self.assertEqual(
            set(response.data[0]),
            {'id', 'codigo', 'producto', 'cantidad', 'fecha_retiro', 'total', 'fecha_creacion'},
        )
        self.assertEqual(response.data[0]['producto'], 'Torta privada')
        self.assertEqual(response.data[0]['total'], 15990)
        self.assertEqual(response.data[1]['total'], 31980)
        self.assertNotIn(self.encargo_ajeno.pk, [item['id'] for item in response.data])

    def test_api_post_crea_encargo_del_usuario_y_descuenta_stock(self):
        response = self.post_encargo(
            cantidad=1,
            usuario=self.otro_usuario.pk,
            nombre_cliente='Nombre manipulado',
            correo='manipulado@example.com',
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data['producto'], self.producto.nombre)
        self.assertEqual(response.data['total'], self.producto.precio)
        self.assertNotIn('usuario', response.data)

        encargo = Encargo.objects.get(codigo=response.data['codigo'])
        self.assertEqual(encargo.usuario, self.admin)
        self.assertEqual(encargo.nombre_cliente, self.admin.username)
        self.assertEqual(encargo.correo, self.admin.email)
        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 4)

    def test_api_post_rechaza_validaciones_sin_descontar_stock(self):
        agotado = Producto.objects.create(
            linea=self.producto.linea,
            nombre='Agotado',
            descripcion='Sin stock',
            precio=5000,
            porciones=4,
            apto_celiacos=False,
            imagen='productos/agotado.png',
            stock=0,
        )
        no_disponible = Producto.objects.create(
            linea=self.producto.linea,
            nombre='No disponible',
            descripcion='No disponible',
            precio=5000,
            porciones=4,
            apto_celiacos=False,
            imagen='productos/no-disponible.png',
            stock=2,
            disponible=False,
        )
        cliente = self.autenticar_admin()
        casos = (
            ({'cantidad': 0}, 'cantidad'),
            ({'cantidad': 4}, 'cantidad'),
            ({'cantidad': 6}, 'cantidad'),
            ({
                'fecha_retiro': (timezone.localdate() - timedelta(days=1)).isoformat(),
            }, 'fecha_retiro'),
            ({'producto': agotado.pk}, 'producto'),
            ({'producto': no_disponible.pk}, 'producto'),
        )

        for datos, campo_error in casos:
            with self.subTest(datos=datos):
                response = self.post_encargo(cliente, **datos)
                self.assertEqual(response.status_code, 400)
                self.assertIn(campo_error, response.data)

        self.producto.refresh_from_db()
        self.assertEqual(self.producto.stock, 5)

    def test_api_encargo_detalle_es_propietario_y_devuelve_404_para_ajenos(self):
        cliente = self.autenticar_admin()

        response = cliente.get(
            reverse('api_encargo_detalle', args=[self.encargo_reciente.pk]),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['codigo'], str(self.encargo_reciente.codigo))

        response = cliente.get(
            reverse('api_encargo_detalle', args=[self.encargo_ajeno.pk]),
        )
        self.assertEqual(response.status_code, 404)

        response = cliente.get(reverse('api_encargo_detalle', args=[99999]))
        self.assertEqual(response.status_code, 404)

    def test_api_encargos_rechaza_metodos_de_escritura(self):
        cliente = self.autenticar_admin()
        urls = (
            reverse('api_encargos'),
            reverse('api_encargo_detalle', args=[self.encargo_reciente.pk]),
        )

        for url in urls:
            for metodo in ('put', 'patch', 'delete'):
                with self.subTest(url=url, metodo=metodo):
                    response = getattr(cliente, metodo)(url, {}, format='json')
                    self.assertEqual(response.status_code, 405)


class ApiProductosDetalleTest(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.admin = user_model.objects.create_superuser(
            username='admin_productos',
            email='admin_productos@example.com',
            password='S4f!Qw9$zK2p',
        )
        self.usuario = user_model.objects.create_user(
            username='cliente_productos',
            email='cliente_productos@example.com',
            password='S4f!Qw9$zK2p',
        )
        linea = Linea.objects.create(nombre='Tortas API detalle')
        datos_producto = {
            'linea': linea,
            'descripcion': 'Producto para probar el detalle API',
            'precio': 5000,
            'porciones': 4,
            'apto_celiacos': False,
            'imagen': 'productos/detalle-api.png',
            'stock': 2,
        }
        self.disponible = Producto.objects.create(
            nombre='Disponible',
            disponible=True,
            **datos_producto,
        )
        self.no_disponible = Producto.objects.create(
            nombre='No disponible',
            disponible=False,
            **datos_producto,
        )
        self.api_client = APIClient()

    def cliente_con_token(self, usuario):
        response = self.api_client.post(
            reverse('token_obtain_pair'),
            {'username': usuario.username, 'password': 'S4f!Qw9$zK2p'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        cliente = APIClient()
        cliente.credentials(HTTP_AUTHORIZATION=f'Bearer {response.data["access"]}')
        return cliente

    def test_detalle_publico_y_usuario_normal_solo_ven_disponibles(self):
        response = self.api_client.get(
            reverse('api_producto_detalle', args=[self.disponible.pk]),
        )
        self.assertEqual(response.status_code, 200)

        response = self.api_client.get(
            reverse('api_producto_detalle', args=[self.no_disponible.pk]),
        )
        self.assertEqual(response.status_code, 404)

        cliente = self.cliente_con_token(self.usuario)
        response = cliente.get(
            reverse('api_producto_detalle', args=[self.disponible.pk]),
        )
        self.assertEqual(response.status_code, 200)

        response = cliente.get(
            reverse('api_producto_detalle', args=[self.no_disponible.pk]),
        )
        self.assertEqual(response.status_code, 404)

    def test_staff_con_jwt_puede_ver_productos_no_disponibles(self):
        cliente = self.cliente_con_token(self.admin)

        response = cliente.get(
            reverse('api_producto_detalle', args=[self.no_disponible.pk]),
        )

        self.assertEqual(response.status_code, 200)

    def test_patch_exige_staff_y_actualiza_solo_campos_permitidos(self):
        url = reverse('api_producto_detalle', args=[self.no_disponible.pk])
        response = self.api_client.patch(url, {'stock': 10}, format='json')
        self.assertEqual(response.status_code, 401)

        cliente = self.cliente_con_token(self.usuario)
        response = cliente.patch(url, {'stock': 10}, format='json')
        self.assertEqual(response.status_code, 403)

        cliente = self.cliente_con_token(self.admin)
        response = cliente.patch(
            url,
            {'precio': 7500, 'stock': 10, 'disponible': True, 'nombre': 'Alterado'},
            format='json',
        )
        self.assertEqual(response.status_code, 200)
        self.no_disponible.refresh_from_db()
        self.assertEqual(self.no_disponible.precio, 7500)
        self.assertEqual(self.no_disponible.stock, 10)
        self.assertTrue(self.no_disponible.disponible)
        self.assertEqual(self.no_disponible.nombre, 'No disponible')

        for campo in ('precio', 'stock'):
            with self.subTest(campo=campo):
                response = cliente.patch(url, {campo: -1}, format='json')
                self.assertEqual(response.status_code, 400)

    def test_producto_detalle_rechaza_put_y_delete(self):
        cliente = self.cliente_con_token(self.admin)
        url = reverse('api_producto_detalle', args=[self.disponible.pk])

        self.assertEqual(cliente.put(url, {}, format='json').status_code, 405)
        self.assertEqual(cliente.delete(url).status_code, 405)


class JwtTokenTest(TestCase):
    def test_usuario_admin_puede_obtener_y_refrescar_tokens(self):
        usuario = get_user_model().objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='S4f!Qw9$zK2p',
        )
        cliente_api = APIClient()

        response = cliente_api.post(
            reverse('token_obtain_pair'),
            {'username': usuario.username, 'password': 'S4f!Qw9$zK2p'},
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.data), {'access', 'refresh'})

        response = cliente_api.post(
            reverse('token_refresh'),
            {'refresh': response.data['refresh']},
            format='json',
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('access', response.data)


class ApiPublicaTest(TestCase):
    def setUp(self):
        self.linea = Linea.objects.create(nombre='Tortas')

    def crear_producto(self, **campos):
        datos = {
            'linea': self.linea,
            'nombre': 'Torta API',
            'descripcion': 'Producto de prueba',
            'precio': 15990,
            'porciones': 8,
            'apto_celiacos': False,
            'imagen': 'productos/torta-api.png',
            'stock': 2,
            'disponible': True,
        }
        datos.update(campos)
        return Producto.objects.create(**datos)

    def test_api_lineas_devuelve_id_y_nombre_sin_autenticacion(self):
        response = self.client.get(reverse('api_lineas'))

        self.assertEqual(response.status_code, 200)
        self.assertIn({'id': self.linea.pk, 'nombre': 'Tortas'}, response.json())
        self.assertEqual(len(response.json()), Linea.objects.count())

    def test_api_productos_lista_solo_disponibles_y_expone_urls_absolutas(self):
        producto = self.crear_producto(imagen_2='productos/torta-api-2.png')
        agotado = self.crear_producto(nombre='Torta agotada', stock=0)
        self.crear_producto(nombre='No disponible', disponible=False)

        response = self.client.get(reverse('api_productos'))

        self.assertEqual(response.status_code, 200)
        resultados = {item['id']: item for item in response.json()}
        self.assertEqual(set(resultados), {producto.pk, agotado.pk})
        self.assertEqual(resultados[producto.pk]['linea'], 'Tortas')
        self.assertEqual(resultados[producto.pk]['precio'], 15990)
        self.assertEqual(resultados[producto.pk]['stock'], 2)
        self.assertFalse(resultados[producto.pk]['agotado'])
        self.assertEqual(
            resultados[producto.pk]['imagen'],
            'http://testserver/media/productos/torta-api.png',
        )
        self.assertEqual(
            resultados[producto.pk]['imagen_2'],
            'http://testserver/media/productos/torta-api-2.png',
        )
        self.assertTrue(resultados[agotado.pk]['agotado'])
        self.assertNotIn('imagen_2', resultados[agotado.pk])

    def test_api_productos_filtra_por_linea_busqueda_y_combinacion(self):
        linea_brownies = Linea.objects.create(nombre='Brownies')
        torta_frutilla = self.crear_producto(nombre='Torta de frutilla')
        torta_chocolate = self.crear_producto(
            nombre='Torta de chocolate',
            linea=linea_brownies,
        )
        brownie = self.crear_producto(nombre='Brownie de nuez', linea=linea_brownies)
        self.crear_producto(
            nombre='Torta no disponible',
            linea=linea_brownies,
            disponible=False,
        )
        url = reverse('api_productos')

        por_linea = self.client.get(url, {'linea': linea_brownies.pk})
        por_busqueda = self.client.get(url, {'buscar': 'torta'})
        combinado = self.client.get(
            url,
            {'linea': linea_brownies.pk, 'buscar': 'torta'},
        )

        self.assertEqual(
            {producto['id'] for producto in por_linea.json()},
            {torta_chocolate.pk, brownie.pk},
        )
        self.assertEqual(
            {producto['id'] for producto in por_busqueda.json()},
            {torta_frutilla.pk, torta_chocolate.pk},
        )
        self.assertEqual(
            [producto['id'] for producto in combinado.json()],
            [torta_chocolate.pk],
        )

    def test_api_detalle_devuelve_producto_disponible_y_oculta_no_disponibles(self):
        producto = self.crear_producto()
        no_disponible = self.crear_producto(nombre='No disponible', disponible=False)

        response = self.client.get(reverse('api_producto_detalle', args=[producto.pk]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['id'], producto.pk)

        response = self.client.get(reverse('api_producto_detalle', args=[no_disponible.pk]))
        self.assertEqual(response.status_code, 404)

        response = self.client.get(reverse('api_producto_detalle', args=[99999]))
        self.assertEqual(response.status_code, 404)

    def test_api_publica_rechaza_escrituras(self):
        producto = self.crear_producto()

        urls = (
            reverse('api_lineas'),
            reverse('api_productos'),
            reverse('api_producto_detalle', args=[producto.pk]),
        )
        for url in urls:
            with self.subTest(url=url):
                response = self.client.post(url, {})
                self.assertEqual(response.status_code, 405)


class RegistroTest(TestCase):
    def setUp(self):
        self.datos_registro = {
            'username': 'usuario_nuevo',
            'first_name': 'Ana',
            'email': 'ana@example.com',
            'password1': 'S4f!Qw9$zK2p',
            'password2': 'S4f!Qw9$zK2p',
        }

    def test_registro_muestra_error_si_el_correo_ya_existe_sin_distinguir_mayusculas(self):
        get_user_model().objects.create_user(
            username='usuario_existente',
            email='Ana@example.com',
            password='S4f!Qw9$zK2p',
        )

        response = self.client.post(reverse('registro'), self.datos_registro)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Este correo electrónico ya está registrado.')
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_registro_rechaza_contrasena_debil(self):
        datos = {**self.datos_registro, 'password1': '1234', 'password2': '1234'}

        response = self.client.post(reverse('registro'), datos)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['formulario'].errors.get('password2'))
        self.assertEqual(get_user_model().objects.count(), 0)

    def test_registro_crea_usuario_e_inicia_sesion(self):
        response = self.client.post(reverse('registro'), self.datos_registro)

        self.assertRedirects(response, reverse('inicio'))
        self.assertTrue(get_user_model().objects.filter(username='usuario_nuevo').exists())
        response = self.client.get(reverse('inicio'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, 'Hola, Ana')
        self.assertContains(response, 'Cerrar sesión')
        self.assertNotContains(response, reverse('login'))


class InicioSesionTest(TestCase):
    def test_pagina_inicial_muestra_enlaces_de_registro_e_inicio_de_sesion(self):
        response = self.client.get(reverse('inicio'))

        self.assertEqual(reverse('login'), '/login/')
        self.assertEqual(reverse('logout'), '/logout/')
        self.assertContains(response, reverse('registro'))
        self.assertContains(response, reverse('login'))

    def test_pagina_login_hereda_base_y_muestra_navegacion_publica(self):
        response = self.client.get(reverse('login'))

        self.assertTemplateUsed(response, 'login.html')
        self.assertContains(response, 'Iniciar sesión')
        self.assertContains(response, reverse('registro'))

    def test_inicio_sesion_autentica_usuario_y_redirige_al_inicio(self):
        usuario = get_user_model().objects.create_user(
            username='usuario_existente',
            password='S4f!Qw9$zK2p',
        )

        response = self.client.post(
            reverse('login'),
            {'username': usuario.username, 'password': 'S4f!Qw9$zK2p'},
        )

        self.assertRedirects(response, reverse('inicio'))
        response = self.client.get(reverse('inicio'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        self.assertContains(response, 'Hola, usuario_existente')
        self.assertContains(response, 'Cerrar sesión')
        self.assertNotContains(response, reverse('registro'))

        response = self.client.get(reverse('login'))
        self.assertContains(response, 'Hola, usuario_existente')
        self.assertContains(response, reverse('logout'))

        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('inicio'))
        response = self.client.get(reverse('inicio'))
        self.assertFalse(response.wsgi_request.user.is_authenticated)


class SesionesAdminTest(TestCase):
    def setUp(self):
        self.administrador = get_user_model().objects.create_superuser(
            username='administrador',
            email='admin@example.com',
            password='S4f!Qw9$zK2p',
        )

    def test_sesion_de_tienda_no_autentica_en_admin(self):
        response = self.client.post(
            reverse('login'),
            {'username': self.administrador.username, 'password': 'S4f!Qw9$zK2p'},
        )
        self.assertRedirects(response, reverse('inicio'))
        self.assertIn('sessionid', self.client.cookies)
        self.assertNotIn('admin_sessionid', self.client.cookies)

        response = self.client.get('/admin/')
        self.assertRedirects(
            response,
            '/admin/login/?next=/admin/',
            fetch_redirect_response=False,
        )
        response = self.client.get(reverse('inicio'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_sesion_de_admin_no_autentica_en_tienda(self):
        response = self.client.post(
            '/admin/login/',
            {
                'username': self.administrador.username,
                'password': 'S4f!Qw9$zK2p',
                'next': '/admin/',
            },
        )

        self.assertRedirects(response, '/admin/')
        self.assertIn('admin_sessionid', self.client.cookies)
        self.assertNotIn('sessionid', self.client.cookies)
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 200)

        response = self.client.get(reverse('inicio'))
        self.assertFalse(response.wsgi_request.user.is_authenticated)


class ModelosTest(TestCase):
    def test_linea_no_permite_nombres_duplicados(self):
        Linea.objects.create(nombre='Tortas')

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Linea.objects.create(nombre='Tortas')

    def test_codigo_encargo_es_unico_y_eliminacion_cascada(self):
        linea = Linea.objects.create(nombre='Tortas')
        producto = Producto.objects.create(
            linea=linea,
            nombre='Torta de prueba',
            descripcion='Torta para 10 personas',
            precio=15990,
            porciones=10,
            apto_celiacos=False,
            imagen='productos/prueba.png',
        )
        usuario = get_user_model().objects.create_user(
            username='cliente',
            password='S4f!Qw9$zK2p',
        )
        Encargo.objects.create(
            producto=producto,
            usuario=usuario,
            codigo='ENC-UNICO',
            nombre_cliente='Ana Pérez',
            correo='ana@example.com',
            fecha_retiro=date(2026, 12, 20),
            cantidad=1,
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Encargo.objects.create(
                    producto=producto,
                    usuario=usuario,
                    codigo='ENC-UNICO',
                    nombre_cliente='Otra persona',
                    correo='otra@example.com',
                    fecha_retiro=date(2026, 12, 20),
                    cantidad=1,
                )

        linea.delete()

        self.assertFalse(Producto.objects.filter(pk=producto.pk).exists())
        self.assertEqual(Encargo.objects.count(), 0)
