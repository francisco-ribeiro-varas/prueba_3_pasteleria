from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.permissions import AllowAny

from .models import Linea, Producto
from .serializers import LineaSerializer, ProductoSerializer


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


class ProductoDetailAPIView(RetrieveAPIView):
    queryset = Producto.objects.filter(disponible=True).select_related('linea')
    serializer_class = ProductoSerializer
    permission_classes = (AllowAny,)
    authentication_classes = ()
    http_method_names = ('get', 'head', 'options')
