"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from pasteleria import api_views, views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/encargos/', api_views.EncargoListAPIView.as_view(), name='api_encargos'),
    path(
        'api/encargos/<int:pk>/',
        api_views.EncargoDetailAPIView.as_view(),
        name='api_encargo_detalle',
    ),
    path('api/lineas/', api_views.LineaListAPIView.as_view(), name='api_lineas'),
    path('api/productos/', api_views.ProductoListAPIView.as_view(), name='api_productos'),
    path(
        'api/productos/<int:pk>/',
        api_views.ProductoDetailAPIView.as_view(),
        name='api_producto_detalle',
    ),
    path('', views.inicio, name='inicio'),
    path('registro/', views.registro, name='registro'),
    path(
        'login/',
        auth_views.LoginView.as_view(template_name='login.html'),
        name='login',
    ),
    path(
        'logout/',
        auth_views.LogoutView.as_view(),
        name='logout',
    ),
    path('productos/<int:pk>/', views.detalle_producto, name='detalle_producto'),
    path('mis-encargos/', views.mis_encargos, name='mis_encargos'),
    path('comprobante/<str:codigo>/', views.comprobante, name='comprobante'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = 'pasteleria.views.pagina_no_encontrada'
