import re
import uuid
from decimal import Decimal, ROUND_HALF_UP

import django.db.models.deletion
from django.db import migrations, models
from django.utils import timezone


def backfill_productos_y_encargos(apps, schema_editor):
    Linea = apps.get_model('pasteleria', 'Linea')
    Producto = apps.get_model('pasteleria', 'Producto')
    Encargo = apps.get_model('pasteleria', 'Encargo')

    linea_general, _ = Linea.objects.get_or_create(nombre='General')

    for producto in Producto.objects.all().iterator():
        porciones = re.search(r'\d+', producto.descripcion or '')
        producto.linea_id = linea_general.pk
        producto.porciones = int(porciones.group()) if porciones else 0
        producto.precio = int(
            Decimal(str(producto.precio)).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
        )
        producto.save(update_fields=['linea', 'porciones', 'precio'])

    for encargo in Encargo.objects.all().iterator():
        encargo.codigo = f'ENC-{encargo.pk:06d}'
        fecha_creacion = encargo.fecha
        if timezone.is_aware(fecha_creacion):
            encargo.fecha_retiro = timezone.localtime(fecha_creacion).date()
        else:
            encargo.fecha_retiro = fecha_creacion.date()
        encargo.save(update_fields=['codigo', 'fecha_retiro'])


class Migration(migrations.Migration):

    dependencies = [
        ('pasteleria', '0005_producto_imagen_2'),
    ]

    operations = [
        migrations.CreateModel(
            name='Linea',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nombre', models.CharField(max_length=100, unique=True)),
            ],
            options={
                'verbose_name': 'línea',
                'verbose_name_plural': 'líneas',
                'ordering': ['nombre'],
            },
        ),
        migrations.RenameModel(
            old_name='Pedido',
            new_name='Encargo',
        ),
        migrations.AddField(
            model_name='producto',
            name='linea',
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='productos',
                to='pasteleria.linea',
            ),
        ),
        migrations.AddField(
            model_name='producto',
            name='porciones',
            field=models.PositiveIntegerField(default=0),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='producto',
            name='apto_celiacos',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='encargo',
            name='codigo',
            field=models.CharField(max_length=40, null=True, unique=True),
        ),
        migrations.AddField(
            model_name='encargo',
            name='fecha_retiro',
            field=models.DateField(null=True),
        ),
        migrations.RunPython(backfill_productos_y_encargos, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='producto',
            name='linea',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='productos',
                to='pasteleria.linea',
            ),
        ),
        migrations.AlterField(
            model_name='producto',
            name='precio',
            field=models.PositiveIntegerField(),
        ),
        migrations.AlterField(
            model_name='producto',
            name='imagen',
            field=models.ImageField(upload_to='productos/'),
        ),
        migrations.AlterField(
            model_name='producto',
            name='imagen_2',
            field=models.ImageField(
                blank=True,
                null=True,
                upload_to='productos/',
                verbose_name='imagen 2',
            ),
        ),
        migrations.RemoveField(
            model_name='producto',
            name='imagen_url',
        ),
        migrations.AlterField(
            model_name='encargo',
            name='producto',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='encargos',
                to='pasteleria.producto',
            ),
        ),
        migrations.RenameField(
            model_name='encargo',
            old_name='fecha',
            new_name='fecha_creacion',
        ),
        migrations.RemoveField(
            model_name='encargo',
            name='producto_nombre',
        ),
        migrations.RemoveField(
            model_name='encargo',
            name='precio_unitario',
        ),
        migrations.RemoveField(
            model_name='encargo',
            name='telefono',
        ),
        migrations.AlterField(
            model_name='encargo',
            name='codigo',
            field=models.CharField(default=uuid.uuid4, max_length=40, unique=True),
        ),
        migrations.AlterField(
            model_name='encargo',
            name='fecha_retiro',
            field=models.DateField(),
        ),
        migrations.AlterModelOptions(
            name='encargo',
            options={
                'ordering': ['-fecha_creacion'],
                'verbose_name': 'encargo',
                'verbose_name_plural': 'encargos',
            },
        ),
    ]
