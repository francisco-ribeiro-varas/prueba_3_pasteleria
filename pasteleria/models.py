import uuid

from django.conf import settings
from django.db import models


class Linea(models.Model):
    nombre = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ['nombre']
        verbose_name = 'línea'
        verbose_name_plural = 'líneas'

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    linea = models.ForeignKey(Linea, on_delete=models.CASCADE, related_name='productos')
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField()
    precio = models.PositiveIntegerField()
    porciones = models.PositiveIntegerField()
    apto_celiacos = models.BooleanField(default=False)
    imagen = models.ImageField(upload_to='productos/')
    imagen_2 = models.ImageField(
        upload_to='productos/',
        blank=True,
        null=True,
        verbose_name='imagen 2',
    )
    stock = models.PositiveIntegerField(default=0, verbose_name='unidades en stock')
    disponible = models.BooleanField(default=True)

    class Meta:
        ordering = ['nombre']
        verbose_name = 'producto'
        verbose_name_plural = 'productos'

    @property
    def precio_formateado(self):
        return f'$ {self.precio:,}'.replace(',', '.')

    def __str__(self):
        return f'{self.nombre} ({self.linea.nombre})'


class Encargo(models.Model):
    producto = models.ForeignKey(
        Producto,
        on_delete=models.CASCADE,
        related_name='encargos',
    )
    codigo = models.CharField(max_length=40, unique=True, default=uuid.uuid4)
    nombre_cliente = models.CharField(max_length=150)
    correo = models.EmailField()
    fecha_retiro = models.DateField()
    cantidad = models.PositiveIntegerField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='encargos',
    )

    class Meta:
        ordering = ['-fecha_creacion']
        verbose_name = 'encargo'
        verbose_name_plural = 'encargos'

    @property
    def codigo_legible(self):
        return f'ENC-{self.pk:06d}' if self.pk is not None else 'Pendiente'

    def __str__(self):
        return f'Encargo {self.codigo_legible} - {self.nombre_cliente}'
