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


class EncargoSerializer(serializers.ModelSerializer):
    producto = serializers.CharField(source='producto.nombre', read_only=True)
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

    def get_total(self, obj):
        return obj.producto.precio * obj.cantidad
