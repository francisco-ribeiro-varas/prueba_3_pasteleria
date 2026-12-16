from django.utils import timezone
from rest_framework import serializers

from .models import Encargo, Linea, Producto


class LineaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Linea
        fields = ('id', 'nombre')


class ProductoSerializer(serializers.ModelSerializer):
    linea = serializers.CharField(source='linea.nombre', read_only=True)
    agotado = serializers.SerializerMethodField()
    imagen = serializers.SerializerMethodField()
    imagen_2 = serializers.SerializerMethodField()

    class Meta:
        model = Producto
        fields = (
            'id',
            'nombre',
            'linea',
            'precio',
            'stock',
            'agotado',
            'imagen',
            'imagen_2',
        )

    def get_agotado(self, obj):
        return obj.stock == 0

    def _url_absoluta(self, imagen):
        if not imagen:
            return None
        return self.context['request'].build_absolute_uri(imagen.url)

    def get_imagen(self, obj):
        return self._url_absoluta(obj.imagen)

    def get_imagen_2(self, obj):
        return self._url_absoluta(obj.imagen_2)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not instance.imagen_2:
            data.pop('imagen_2')
        return data


class ProductoAdminUpdateSerializer(serializers.ModelSerializer):
    precio = serializers.IntegerField(min_value=0)
    stock = serializers.IntegerField(min_value=0)

    class Meta:
        model = Producto
        fields = ('precio', 'stock', 'disponible')


class EncargoSerializer(serializers.ModelSerializer):
    producto = serializers.PrimaryKeyRelatedField(queryset=Producto.objects.all())
    cantidad = serializers.IntegerField(
        min_value=1,
        max_value=3,
        error_messages={
            'min_value': 'La cantidad debe ser al menos 1 unidad.',
            'max_value': 'La cantidad no puede superar 3 unidades.',
            'invalid': 'Ingresa una cantidad válida.',
        },
    )
    fecha_retiro = serializers.DateField(
        error_messages={'invalid': 'Ingresa una fecha de retiro válida.'},
    )
    total = serializers.SerializerMethodField()

    class Meta:
        model = Encargo
        fields = (
            'id',
            'codigo',
            'producto',
            'cantidad',
            'fecha_retiro',
            'total',
            'fecha_creacion',
        )
        read_only_fields = ('id', 'codigo', 'total', 'fecha_creacion')

    def get_total(self, obj):
        return obj.producto.precio * obj.cantidad

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['producto'] = instance.producto.nombre
        return data

    def validate_fecha_retiro(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError(
                'La fecha de retiro no puede ser anterior a hoy.',
            )
        return value

    def validate_producto(self, producto):
        if not producto.disponible:
            raise serializers.ValidationError('El producto no está disponible.')
        if producto.stock == 0:
            raise serializers.ValidationError('El producto está agotado.')
        return producto

    def validate(self, attrs):
        producto = attrs['producto']
        cantidad = attrs['cantidad']
        if cantidad > producto.stock:
            raise serializers.ValidationError({
                'cantidad': f'Solo quedan {producto.stock} unidades disponibles.',
            })
        return attrs

    def create(self, validated_data):
        usuario = self.context['request'].user
        validated_data.update(
            usuario=usuario,
            nombre_cliente=usuario.first_name or usuario.username,
            correo=usuario.email,
        )
        return super().create(validated_data)
