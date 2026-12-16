from rest_framework.generics import ListAPIView, RetrieveAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated

from .models import Encargo, Linea, Producto
from .serializers import EncargoSerializer, LineaSerializer, ProductoSerializer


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


class ProductoDetailAPIView(RetrieveAPIView):
    queryset = Producto.objects.filter(disponible=True).select_related('linea')
    serializer_class = ProductoSerializer
    permission_classes = (AllowAny,)
    authentication_classes = ()
    http_method_names = ('get', 'head', 'options')


class EncargoListAPIView(ListAPIView):
    serializer_class = EncargoSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ('get', 'head', 'options')

    def get_queryset(self):
        return (
            Encargo.objects.filter(usuario=self.request.user)
            .select_related('producto')
            .order_by('-fecha_creacion')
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
