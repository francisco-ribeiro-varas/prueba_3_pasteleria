from django import forms

from .models import Encargo


class EncargoForm(forms.ModelForm):
    cantidad = forms.IntegerField(min_value=1, widget=forms.NumberInput(attrs={'min': 1}))

    class Meta:
        model = Encargo
        fields = ('nombre_cliente', 'correo', 'fecha_retiro', 'cantidad')
        widgets = {
            'fecha_retiro': forms.DateInput(attrs={'type': 'date'}),
        }
        labels = {
            'nombre_cliente': 'Nombre',
            'correo': 'Correo electrónico',
            'fecha_retiro': 'Fecha de retiro',
            'cantidad': 'Cantidad',
        }
