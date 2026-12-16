import django.contrib.auth.hashers
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def asignar_encargos_anteriores(apps, schema_editor):
    Encargo = apps.get_model('pasteleria', 'Encargo')
    User = apps.get_model(*settings.AUTH_USER_MODEL.split('.'))
    db_alias = schema_editor.connection.alias
    encargos_sin_usuario = Encargo.objects.using(db_alias).filter(usuario__isnull=True)

    if not encargos_sin_usuario.exists():
        return

    username = 'legacy_encargos'
    suffix = 1
    while User.objects.using(db_alias).filter(username=username).exists():
        username = f'legacy_encargos_{suffix}'
        suffix += 1

    usuario_migracion = User.objects.using(db_alias).create(
        username=username,
        first_name='Cuenta de migración',
        password=django.contrib.auth.hashers.make_password(None),
        is_active=False,
    )
    encargos_sin_usuario.update(usuario=usuario_migracion)


class Migration(migrations.Migration):

    dependencies = [
        ('pasteleria', '0006_linea_producto_encargo'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='encargo',
            name='usuario',
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='encargos',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AlterField(
            model_name='encargo',
            name='nombre_cliente',
            field=models.CharField(max_length=150),
        ),
        migrations.RunPython(asignar_encargos_anteriores, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='encargo',
            name='usuario',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='encargos',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
