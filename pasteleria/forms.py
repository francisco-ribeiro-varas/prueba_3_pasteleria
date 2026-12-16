from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError

from .models import Encargo


class RegistroForm(UserCreationForm):
    email = forms.EmailField(required=True, max_length=254, label='Correo electrónico')

    class Meta(UserCreationForm.Meta):
        fields = ('username', 'first_name', 'email')
        labels = {
            'username': 'Usuario',
            'first_name': 'Nombre',
        }

    def clean_email(self):
        email = self.cleaned_data['email']
        user_model = get_user_model()
        if user_model.objects.filter(email__iexact=email).exists():
            raise ValidationError('Este correo electrónico ya está registrado.')
        return email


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
