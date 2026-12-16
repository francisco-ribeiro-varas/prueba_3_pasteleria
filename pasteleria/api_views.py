from django.db import transaction
from django.db.models import F
from rest_framework import serializers, status
from rest_framework.generics import (
    ListAPIView,
    ListCreateAPIView,
    RetrieveAPIView,
    RetrieveUpdateAPIView,
)
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from .models import Encargo, Linea, Producto
from .serializers import (
    EncargoSerializer,
    LineaSerializer,
    ProductoAdminUpdateSerializer,
    ProductoSerializer,
)


class LineaListAPIView(ListAPIView):
    queryset = Linea.objects.all()
    serializer_class = LineaSerializer
    permission_classes = (AllowAny,)
    authentication_classes = ()
    http_method_names = ('get', 'head', 'options')


class ProductoListAPIView(ListAPIView):
    queryset = Producto.objects.filter(disponible=True).select_related('linea')
    serializer_class = ProductoSerializer
    permission_classes = (AllowAny,)
    authentication_classes = ()
    http_method_names = ('get', 'head', 'options')

    def get_queryset(self):
        queryset = super().get_queryset()
        linea = self.request.query_params.get('linea')
        buscar = self.request.query_params.get('buscar')

        if linea:
            queryset = queryset.filter(linea_id=linea)
        if buscar:
            queryset = queryset.filter(nombre__icontains=buscar)

        return queryset


class ProductoDetailAPIView(RetrieveUpdateAPIView):
    serializer_class = ProductoSerializer
    http_method_names = ('get', 'patch', 'head', 'options')

    def get_permissions(self):
        if self.request.method == 'PATCH':
            return (IsAdminUser(),)
        return (AllowAny(),)

    def get_serializer_class(self):
        if self.request.method == 'PATCH':
            return ProductoAdminUpdateSerializer
        return ProductoSerializer

    def get_queryset(self):
        queryset = Producto.objects.select_related('linea')
        if self.request.user.is_staff:
            return queryset
        return queryset.filter(disponible=True)


class EncargoListAPIView(ListCreateAPIView):
    serializer_class = EncargoSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ('get', 'post', 'head', 'options')

    def get_queryset(self):
        return (
            Encargo.objects.filter(usuario=self.request.user)
            .select_related('producto')
            .order_by('-fecha_creacion')
        )

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        producto = serializer.validated_data['producto']
        cantidad = serializer.validated_data['cantidad']

        with transaction.atomic():
            stock_descontado = Producto.objects.filter(
                pk=producto.pk,
                disponible=True,
                stock__gte=cantidad,
            ).update(stock=F('stock') - cantidad)

            if not stock_descontado:
                try:
                    producto.refresh_from_db(fields=('disponible', 'stock'))
                except Producto.DoesNotExist:
                    raise serializers.ValidationError({
                        'producto': 'El producto ya no está disponible.',
                    })
                if not producto.disponible:
                    raise serializers.ValidationError({
                        'producto': 'El producto no está disponible.',
                    })
                if producto.stock == 0:
                    raise serializers.ValidationError({
                        'producto': 'El producto está agotado.',
                    })
                raise serializers.ValidationError({
                    'cantidad': f'Solo quedan {producto.stock} unidades disponibles.',
                })

            serializer.save()

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
            headers=self.get_success_headers(serializer.data),
        )

class EncargoDetailAPIView(RetrieveAPIView):
    serializer_class = EncargoSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ('get', 'head', 'options')

    def get_queryset(self):
        return (
            Encargo.objects.filter(usuario=self.request.user)
            .select_related('producto')
            .order_by('-fecha_creacion')
        )
